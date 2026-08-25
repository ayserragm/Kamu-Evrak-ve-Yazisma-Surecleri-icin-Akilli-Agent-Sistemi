import os
import re
import sqlite3
from dataclasses import dataclass

from backend.config import settings
from backend.services.knowledge_indexer import KnowledgeIndexer, normalize_turkish_text


@dataclass
class RetrievedChunk:
    chunk_id: int
    source: str
    section_number: str
    section_title: str
    page_start: int
    page_end: int
    content: str
    score: float


class KnowledgeRetriever:
    """
    SQLite FTS5 + BM25 ve Başlık/Kavram Ağırlıklı Re-ranking ile çalışan yerel arama motoru.
    """

    # Kılavuzla ilgisi olmayan genel asistan, sohbet, matematik ve genel kültür kalıpları
    GENERAL_INTENTS_PATTERN = re.compile(
        r"(merhaba|selam|günaydın|iyi günler|nasılsın|sen nesin|sen kimsin|kimsin|adın ne|adınız ne|"
        r"llm nedir|yapay zeka nedir|hava nasıl|hava durumu|bugün hava|saat kaç|"
        r"türkiye'nin başkenti|başkent neresi|bir şiir yaz|şiir yaz|istanbul hakkında bilgi|python nedir)",
        re.IGNORECASE
    )

    STOP_WORDS = {
        "nedir", "nelerdir", "nasıl", "ne", "zaman", "kim", "hangi", "için",
        "ile", "ve", "veya", "bir", "bu", "şu", "o", "mı", "mi", "mu", "mü",
        "alınır", "yapılır", "yazılır", "var", "yok", "kadar", "olan", "kaç",
        "kaçtır", "eder", "etmektedir", "hakkında", "bilgi", "ver", "açıkla", "kısa",
        "sen", "ben", "biz", "siz", "onlar", "bugün", "şimdi", "göre", "gösterilir",
        "yazılmalıdır", "alanı", "alan", "bölümü", "kısmı"
    }

    # Kılavuzdaki temel resmî başlıklar ve kritik kural öbekleri
    SECTION_KEYWORDS = [
        "konu", "ek", "sayı", "sayi", "tarih", "muhatap", "ilgi", "metin", "imza",
        "dağıtım", "dagitim", "olur", "onay", "paraf", "koordinasyon", "doğrulama",
        "dogrulama", "iletişim", "iletisim", "gizlilik", "süreli", "sureli",
        "sayfa numarası", "sayfa", "üstveri", "ustveri", "çoğaltılması", "cogaltilmasi",
        "elektronik ortam", "fiziksel ortam", "iade", "tekit", "uygun yazılmayan",
        "logo", "yazı tipi", "yazi tipi", "yazı alanı", "yazi alani", "başlık", "baslik",
        "e-mühür", "e-muhur", "arz", "rica", "adına", "adina", "yetki devri"
    ]

    CRITICAL_PHRASES = [
        "arz ederim", "rica ederim", "arz ve rica", "arz/rica",
        "tekit yazısı", "gizlilik derecesi", "gizlilik dereceleri",
        "üstveri elemanları", "elektronik mühür", "e-mühür",
        "imza yetkisi", "yetki devri", "uygun yazılmayan",
        "dağıtım listesi", "sayfa numarası", "kurumsal logo",
        "yazı tipi", "harf büyüklüğü", "yazı alanı", "olur yazısı",
        "konu alanı", "ek alanı", "adına imza", "koordinasyon",
        "doğrulama bilgileri", "belgenin iadesi", "belgenin çoğaltılması"
    ]

    def __init__(
        self,
        db_path: str = settings.KNOWLEDGE_DB_PATH,
        indexer: KnowledgeIndexer | None = None
    ):
        self.db_path = db_path
        self.indexer = indexer or KnowledgeIndexer()
        self.indexer.ensure_indexed()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def is_general_or_irrelevant(self, query: str) -> bool:
        """
        Sorgunun kılavuzla alakasız genel bir soru (matematik, selamlaşma, kimlik)
        olup olmadığını denetler.
        """
        trimmed = query.strip()

        # 1. Genel niyet kalıpları
        if self.GENERAL_INTENTS_PATTERN.search(trimmed):
            return True

        # 2. Matematik işlemleri (Örn: "2 + 2", "2+2 kaç?", "5 * 10 kaçtır?")
        if re.search(r"^[\d\s\+\-\*\/\=\(\)\,\.\?]+(kaç|kaçtır|eder)?\s*\??$", trimmed, re.IGNORECASE):
            return True

        # 3. Anlamlı kamu terimi içermeyen çok kısa veya salt rakam ifadeleri
        has_kamu_term = any(k in trimmed.lower() for k in self.SECTION_KEYWORDS)
        if not has_kamu_term:
            no_symbols = re.sub(r"[^\w\s]", "", trimmed).strip()
            words = no_symbols.split()
            if len(words) <= 2 and not any(w.lower() in self.SECTION_KEYWORDS for w in words):
                return True

        return False

    def _extract_meaningful_tokens(self, query: str) -> list[str]:
        cleaned = re.sub(r"[^\w\s]", " ", query)
        raw_tokens = [t.strip() for t in cleaned.split() if len(t.strip()) > 1]
        tokens = []
        for t in raw_tokens:
            lower_t = t.lower()
            if lower_t in self.STOP_WORDS or t.isdigit():
                continue
            tokens.append(t)

        # Eğer tüm token'lar stop word yüzünden elendiyse raw token'lardan en anlamlısını geri al
        if not tokens and raw_tokens:
            tokens = [t for t in raw_tokens if not t.isdigit()]

        return tokens

    def _build_fts_query(self, meaningful_tokens: list[str]) -> str | None:
        if not meaningful_tokens:
            return None

        query_terms = []
        for token in meaningful_tokens:
            norm_token = normalize_turkish_text(token)
            if norm_token != token.lower():
                query_terms.append(f'"{token}"* OR "{norm_token}"*')
            else:
                query_terms.append(f'"{token}"*')

        return " OR ".join(query_terms)

    def _rerank_chunk(
        self,
        row: sqlite3.Row,
        query: str,
        meaningful_tokens: list[str]
    ) -> float:
        """
        FTS5 BM25 skorunu başlık ve kritik öbek eşleşmeleriyle zenginleştirir.
        BM25 skoru negatif olduğu için daha düşük skor daha iyi demektir.
        """
        base_rank = float(row["rank"])
        title_norm = normalize_turkish_text(row["section_title"])
        content_norm = normalize_turkish_text(row["content"])
        query_norm = normalize_turkish_text(query)

        boost = 0.0

        # 1. Başlıkta sorgu terimi geçme oranı (+8 puan / terim)
        for token in meaningful_tokens:
            token_norm = normalize_turkish_text(token)
            if re.search(r'\b' + re.escape(token_norm) + r'\b', title_norm):
                boost += 14.0
            elif token_norm in title_norm:
                boost += 8.0

        # 2. Doğrudan Kılavuz Ana Başlık Eşleşmesi (Örn: "konu", "ek", "paraf", "olur", "sayı", "tarih")
        for sec_kw in self.SECTION_KEYWORDS:
            if re.search(r'\b' + re.escape(sec_kw) + r'\b', query_norm):
                if re.search(r'\b' + re.escape(sec_kw) + r'\b', title_norm):
                    boost += 18.0

        # 3. Kritik kural öbekleri sorguda ve içerikte/başlıkta birlikte geçiyor mu?
        for phrase in self.CRITICAL_PHRASES:
            phrase_norm = normalize_turkish_text(phrase)
            if phrase_norm in query_norm:
                if phrase_norm in title_norm:
                    boost += 16.0
                elif phrase_norm in content_norm:
                    boost += 8.0

        # 4. İki veya daha fazla kelimelik doğrudan alt başlık örtüşmesi
        if "arz" in query_norm and "rica" in query_norm:
            if "arz" in title_norm and "rica" in title_norm:
                boost += 25.0

        return base_rank - boost

    def search(
        self,
        query: str,
        top_k: int = settings.RAG_TOP_K,
        candidate_limit: int = 15,
        threshold: float = settings.RAG_SCORE_THRESHOLD
    ) -> list[RetrievedChunk]:
        """
        Kullanıcı sorusuna en uygun kılavuz chunk'larını 2 aşamalı (FTS5 + ReRank + Eşik Filtresi) döner.
        """
        if not query or not query.strip():
            return []

        # 1. Alakasız genel sorgu filtresi
        if self.is_general_or_irrelevant(query):
            return []

        # 2. Anlamlı token'ları çıkar
        meaningful_tokens = self._extract_meaningful_tokens(query)
        if not meaningful_tokens:
            return []

        fts_query = self._build_fts_query(meaningful_tokens)
        if not fts_query:
            return []

        if not os.path.exists(self.db_path):
            return []

        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            sql = """
                SELECT 
                    c.chunk_id,
                    c.source,
                    c.section_number,
                    c.section_title,
                    c.page_start,
                    c.page_end,
                    c.content,
                    bm25(chunks_fts, 5.0, 2.0, 1.0) AS rank
                FROM chunks_fts f
                JOIN chunks c ON c.chunk_id = f.chunk_id
                WHERE chunks_fts MATCH ?
                ORDER BY rank
                LIMIT ?
            """
            cursor.execute(sql, (fts_query, candidate_limit))
            rows = cursor.fetchall()
        except sqlite3.OperationalError:
            conn.close()
            return []

        if not rows:
            conn.close()
            return []

        # 3. Re-ranking ve Eşik Filtresi
        scored_candidates = []
        for row in rows:
            final_score = self._rerank_chunk(row, query, meaningful_tokens)
            # Eşik kontrolü: Sadece skoru eşikten daha iyi (daha düşük) olanları kabul et
            if final_score <= threshold:
                scored_candidates.append((
                    final_score,
                    RetrievedChunk(
                        chunk_id=row["chunk_id"],
                        source=row["source"],
                        section_number=row["section_number"],
                        section_title=row["section_title"],
                        page_start=row["page_start"],
                        page_end=row["page_end"],
                        content=row["content"],
                        score=final_score
                    )
                ))

        conn.close()

        if not scored_candidates:
            return []

        # En iyi skora göre sırala (en düşük değer en iyi)
        scored_candidates.sort(key=lambda x: x[0])
        return [chunk for _, chunk in scored_candidates[:top_k]]

