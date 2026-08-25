import re
from backend.config import settings
from backend.services.ai_service import AIService
from backend.services.knowledge_indexer import normalize_turkish_text
from backend.services.retriever import KnowledgeRetriever, RetrievedChunk
from backend.services.rule_validator import RAGRuleValidator


class RAGService:
    """
    Kılavuz tabanlı RAG orkestrasyon ve Bilgi Servisi (Knowledge Service).
    
    Bu servis:
    1. İlgili kılavuz bölümlerini bulur,
    2. qwen3:1.7b için hedefli bağlam dilimleme (targeted context slicing) yapar,
    3. LLM çıktısını kural ve hiyerarşi motorundan geçirir,
    4. Kaynak doğrulaması (grounding check) ve güven seviyesi hesaplar.
    
    İlerleyen aşamada Agent 1 ve Agent 2 tarafından mevzuat bilgi katmanı olarak kullanılacaktır.
    """

    def __init__(
        self,
        ai_service: AIService | None = None,
        retriever: KnowledgeRetriever | None = None
    ):
        self.ai_service = ai_service or AIService()
        self.retriever = retriever or KnowledgeRetriever()

    def _slice_relevant_content(self, content: str, query: str, max_chars: int = settings.RAG_MAX_CONTEXT_CHARS) -> str:
        """
        1.7B küçük modelin dikkatini dağıtmamak için chunk içerisinden
        yalnızca soruyla en çok örtüşen ilgili paragrafları/cümleleri tam olarak seçer.
        """
        stripped = content.strip()
        if len(stripped) <= max_chars:
            return stripped

        # Paragrafları böl (çift satır sonu veya tek satır sonu blokları)
        raw_paragraphs = [p.strip() for p in stripped.split("\n\n") if p.strip()]
        if not raw_paragraphs or len(raw_paragraphs) == 1:
            # Tek bir büyük bloksa satır bazında böl ama cümle bütünlüğünü koru
            lines = [l.strip() for l in stripped.split("\n") if l.strip()]
            raw_paragraphs = []
            curr = []
            for l in lines:
                curr.append(l)
                if l.endswith((".", ":", "!", "?")):
                    raw_paragraphs.append(" ".join(curr))
                    curr = []
            if curr:
                raw_paragraphs.append(" ".join(curr))

        query_tokens = [normalize_turkish_text(t) for t in re.findall(r"\w+", query.lower()) if len(t) > 2]

        scored_blocks = []
        for idx, p in enumerate(raw_paragraphs):
            p_norm = normalize_turkish_text(p)
            score = 0
            for token in query_tokens:
                if token in p_norm:
                    score += 2
            # İlk paragraf başlık/tanım içerdiği için hafif öncelik ver
            if idx == 0:
                score += 1
            scored_blocks.append((score, idx, p))

        # En yüksek skorlu blokları seç
        scored_blocks.sort(key=lambda x: (-x[0], x[1]))

        selected_indices = set()
        accumulated_chars = 0

        for score, idx, p in scored_blocks:
            if accumulated_chars + len(p) <= max_chars:
                selected_indices.add(idx)
                accumulated_chars += len(p) + 2
            elif not selected_indices:
                selected_indices.add(idx)
                break

        # Orijinal akış sırasında birleştir
        sorted_indices = sorted(list(selected_indices))
        selected_text = "\n\n".join([raw_paragraphs[i] for i in sorted_indices])
        return selected_text.strip()


    def _filter_best_chunks(self, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
        """
        Adaptive Top-K: Eğer Top-1 açık ara en alakalıysa ve Top-2 alakasız kalıyorsa
        küçük modelin context'ini kirletmemek için sadece en iyi chunk'ı seçer.
        """
        if not chunks:
            return []
        if len(chunks) == 1:
            return chunks

        top1 = chunks[0]
        top2 = chunks[1]

        # Eğer Top-1 çok güçlü bir kural başlığıysa ve Top-2 zayıfsa
        if top1.score < -60.0 and (top2.score - top1.score) > 30.0:
            return [top1]

        return chunks

    def _format_context(self, chunks: list[RetrievedChunk], query: str) -> str:
        formatted_blocks = []
        for idx, chunk in enumerate(chunks, 1):
            targeted_text = self._slice_relevant_content(chunk.content, query)
            block = (
                f"[KAYNAK {idx}]\n"
                f"Bölüm: {chunk.section_title}\n"
                f"Sayfa: {chunk.page_start}-{chunk.page_end}\n\n"
                f"KAYNAK METNİ:\n"
                f"{targeted_text}"
            )
            formatted_blocks.append(block)
        return "\n\n" + ("=" * 40) + "\n\n".join(formatted_blocks) + "\n" + ("=" * 40)

    def _extract_sources(self, chunks: list[RetrievedChunk]) -> list[dict]:
        sources = []
        seen_sections = set()
        for chunk in chunks:
            key = (chunk.section_number, chunk.page_start)
            if key not in seen_sections:
                seen_sections.add(key)
                sources.append({
                    "source": chunk.source,
                    "section_number": chunk.section_number,
                    "section_title": chunk.section_title,
                    "page_start": chunk.page_start,
                    "page_end": chunk.page_end,
                })
        return sources

    async def generate_rag_response(self, prompt: str) -> dict:
        """
        Kullanıcı sorusu için RAG araması yapar.
        İlgili kılavuz metni varsa bağlamla LLM çağrısı yapar, kural doğrulamasından geçirir
        ve kaynak doğruluk göstergeleriyle döner.
        """
        # 1. Kılavuzdan ilgili chunk'ları ara (Eşik ve Re-rank filtreli)
        raw_chunks = self.retriever.search(prompt, top_k=settings.RAG_TOP_K)
        selected_chunks = self._filter_best_chunks(raw_chunks)

        if selected_chunks:
            # 2. Resmî bağlamı oluştur ve LLM'e gönder
            context = self._format_context(selected_chunks, prompt)
            result = await self.ai_service.generate_response_with_context(prompt, context)

            # 3. Kural doğrulayıcı ile zıtlık / hiyerarşi / abstention denetimi yap
            validated_response = RAGRuleValidator.validate_and_correct(
                query=prompt,
                context=context,
                response=result["response"]
            )
            result["response"] = validated_response

            # 4. Kaynak Doğrulama (Faithfulness / Grounding):
            # Model çekilme (abstention) verdiyse kaynakları geçerli referans gibi sunma!
            if RAGRuleValidator.is_abstention_response(validated_response) or \
               validated_response == settings.RAG_ABSTENTION_MESSAGE:
                result["sources"] = []
                result["is_grounded"] = False
                result["confidence"] = "unsupported"
            else:
                result["sources"] = self._extract_sources(selected_chunks)
                result["is_grounded"] = True
                result["confidence"] = "high"

            return result

        # 5. Kılavuzda karşılığı yoksa:
        # Genel bilgi veya sohbet sorusu ise standart LLM yanıtı dön
        if self.retriever.is_general_or_irrelevant(prompt):
            result = await self.ai_service.generate_response(prompt)
            result["sources"] = []
            result["is_grounded"] = False
            result["confidence"] = "general"
            return result

        # Kamu sorusu ama kılavuzda bilgi bulunamadıysa (Abstention)
        return {
            "response": settings.RAG_ABSTENTION_MESSAGE,
            "sources": [],
            "model": self.ai_service.model,
            "done_reason": "stop",
            "is_grounded": False,
            "confidence": "unsupported"
        }
