import hashlib
import os
import sqlite3
import time
from datetime import datetime

from backend.config import settings
from backend.services.pdf_loader import PDFLoader


def normalize_turkish_text(text: str) -> str:
    """
    Türkçe karakterler için arama uyumluluğu sağlayan normalizasyon fonksiyonu.
    Orijinal metin korunurken arama alanı için kullanılır.
    """
    if not text:
        return ""
    mapping = {
        "İ": "i", "I": "ı", "ı": "i", "Ş": "s", "ş": "s",
        "Ğ": "g", "ğ": "g", "Ü": "u", "ü": "u", "Ö": "o",
        "ö": "o", "Ç": "c", "ç": "c"
    }
    lowered = text.lower()
    for tr_char, target_char in mapping.items():
        lowered = lowered.replace(tr_char.lower(), target_char)
    return lowered


class KnowledgeIndexer:
    """
    Kılavuz PDF içeriğini SQLite FTS5 tablosunda indeksleyen ve hash takibi yapan servis.
    """

    def __init__(
        self,
        pdf_path: str = settings.KNOWLEDGE_PDF_PATH,
        db_path: str = settings.KNOWLEDGE_DB_PATH
    ):
        self.pdf_path = pdf_path
        self.db_path = db_path

    def compute_pdf_hash(self) -> str:
        if not os.path.exists(self.pdf_path):
            return ""
        hasher = hashlib.sha256()
        with open(self.pdf_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

    def _get_connection(self) -> sqlite3.Connection:
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self, conn: sqlite3.Connection):
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS index_meta (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                chunk_id INTEGER PRIMARY KEY,
                source TEXT,
                section_number TEXT,
                section_title TEXT,
                page_start INTEGER,
                page_end INTEGER,
                content TEXT,
                normalized_text TEXT
            )
        """)
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                chunk_id UNINDEXED,
                section_title,
                content,
                normalized_text,
                tokenize='unicode61'
            )
        """)
        conn.commit()

    def ensure_indexed(self, force_reindex: bool = False) -> dict:
        """
        İndeksin güncel olup olmadığını denetler. Gerekiyorsa sıfırdan oluşturur.
        Dönüş: {"status": "already_indexed" | "indexed_now", "chunks_count": int, "duration_sec": float}
        """
        current_hash = self.compute_pdf_hash()
        if not current_hash:
            return {"status": "pdf_not_found", "chunks_count": 0, "duration_sec": 0.0}

        conn = self._get_connection()
        self._init_db(conn)
        cursor = conn.cursor()

        if not force_reindex:
            cursor.execute("SELECT value FROM index_meta WHERE key = 'pdf_hash'")
            row = cursor.fetchone()
            if row and row["value"] == current_hash:
                cursor.execute("SELECT COUNT(*) as cnt FROM chunks")
                count = cursor.fetchone()["cnt"]
                if count > 0:
                    conn.close()
                    return {
                        "status": "already_indexed",
                        "chunks_count": count,
                        "duration_sec": 0.0
                    }

        # İndeksleme süreci
        start_time = time.perf_counter()
        loader = PDFLoader(pdf_path=self.pdf_path)
        load_result = loader.load_and_chunk()

        # Tabloları temizle
        cursor.execute("DELETE FROM chunks")
        cursor.execute("DELETE FROM chunks_fts")
        cursor.execute("DELETE FROM index_meta")

        # Chunk'ları ekle
        for chunk in load_result.chunks:
            norm_content = normalize_turkish_text(f"{chunk.section_title} {chunk.content}")
            cursor.execute("""
                INSERT INTO chunks (chunk_id, source, section_number, section_title, page_start, page_end, content, normalized_text)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                chunk.chunk_id,
                chunk.source,
                chunk.section_number,
                chunk.section_title,
                chunk.page_start,
                chunk.page_end,
                chunk.content,
                norm_content
            ))

            cursor.execute("""
                INSERT INTO chunks_fts (chunk_id, section_title, content, normalized_text)
                VALUES (?, ?, ?, ?)
            """, (
                chunk.chunk_id,
                chunk.section_title,
                chunk.content,
                norm_content
            ))

        # Metadata güncelle
        cursor.execute("INSERT OR REPLACE INTO index_meta (key, value) VALUES ('pdf_hash', ?)", (current_hash,))
        cursor.execute("INSERT OR REPLACE INTO index_meta (key, value) VALUES ('indexed_at', ?)", (datetime.utcnow().isoformat(),))
        cursor.execute("INSERT OR REPLACE INTO index_meta (key, value) VALUES ('total_pages', ?)", (str(load_result.total_pages),))
        cursor.execute("INSERT OR REPLACE INTO index_meta (key, value) VALUES ('chunks_count', ?)", (str(len(load_result.chunks)),))

        conn.commit()
        conn.close()

        duration = time.perf_counter() - start_time
        return {
            "status": "indexed_now",
            "chunks_count": len(load_result.chunks),
            "duration_sec": round(duration, 3),
            "unextracted_pages": load_result.unextracted_pages
        }
