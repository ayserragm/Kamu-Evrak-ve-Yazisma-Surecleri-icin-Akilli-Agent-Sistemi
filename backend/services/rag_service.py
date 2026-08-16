from backend.config import settings
from backend.services.ai_service import AIService
from backend.services.retriever import KnowledgeRetriever, RetrievedChunk
from backend.services.rule_validator import RAGRuleValidator


class RAGService:
    """
    Kılavuz tabanlı RAG orkestrasyon servisi.
    Retriever ile ilgili kılavuz bölümlerini bulur, context oluşturur, AIService üzerinden
    LLM'e iletir ve kural doğrulamasından geçirir.
    """

    def __init__(
        self,
        ai_service: AIService | None = None,
        retriever: KnowledgeRetriever | None = None
    ):
        self.ai_service = ai_service or AIService()
        self.retriever = retriever or KnowledgeRetriever()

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

        # Eğer Top-1 çok güçlü bir kural başlığıysa (skor < -70) ve Top-2 zayıfsa
        if top1.score < -70.0 and (top2.score - top1.score) > 35.0:
            return [top1]

        return chunks

    def _format_context(self, chunks: list[RetrievedChunk]) -> str:
        formatted_blocks = []
        for idx, chunk in enumerate(chunks, 1):
            block = (
                f"[KAYNAK {idx}]\n"
                f"Bölüm: {chunk.section_title}\n"
                f"Sayfa: {chunk.page_start}-{chunk.page_end}\n\n"
                f"KAYNAK METNİ:\n"
                f"{chunk.content.strip()}"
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
        ve sadece kullanılan kaynakları ekler.
        """
        # 1. Kılavuzdan ilgili chunk'ları ara
        raw_chunks = self.retriever.search(prompt, top_k=settings.RAG_TOP_K)
        selected_chunks = self._filter_best_chunks(raw_chunks)

        if selected_chunks:
            # 2. Resmî bağlamı oluştur ve LLM'e gönder
            context = self._format_context(selected_chunks)
            result = await self.ai_service.generate_response_with_context(prompt, context)

            # 3. Kural doğrulayıcı ile zıtlık/çelişki denetimi yap
            validated_response = RAGRuleValidator.validate_and_correct(
                query=prompt,
                context=context,
                response=result["response"]
            )
            result["response"] = validated_response

            # 4. Sadece context'e dahil edilen kaynakları dön
            sources = self._extract_sources(selected_chunks)
            result["sources"] = sources
            return result

        # 5. Kılavuzda karşılığı yoksa (genel soru) standart çağrı yap
        result = await self.ai_service.generate_response(prompt)
        result["sources"] = []
        return result
