import hashlib
import os
import re
import uuid
from pathlib import Path
from typing import Tuple

from backend.config import settings


class StorageError(Exception):
    """Depolama ve dosya doğrulama hataları."""
    pass


class StorageService:
    """
    FAZ 4.2: Güvenli Dosya Depolama ve Doğrulama Servisi.
    Yüklenen evrak eklerini doğrular, izole dosya yolunda saklar ve SHA-256 özetini üretir.
    """

    ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".txt"}
    
    MIME_MAP = {
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".txt": "text/plain"
    }

    MAGIC_SIGNATURES = {
        ".pdf": [b"%PDF-"],
        ".png": [b"\x89PNG\r\n\x1a\n"],
        ".jpg": [b"\xff\xd8\xff"],
        ".jpeg": [b"\xff\xd8\xff"]
    }

    def __init__(self, storage_root: str | None = None):
        self.storage_root = Path(storage_root or settings.STORAGE_ROOT)
        self.storage_root.mkdir(parents=True, exist_ok=True)
        self.max_size_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    def sanitize_filename(self, filename: str) -> str:
        """Dosya adındaki zararlı karakterleri ve path traversal girişimlerini temizler."""
        if not filename or not filename.strip():
            return f"unnamed_{uuid.uuid4().hex[:8]}.dat"

        # Null byte, absolute path ve traversal kontrolü
        if "\x00" in filename or ".." in filename or filename.startswith("/") or filename.startswith("\\"):
            # Temiz bir fallback adı üret
            ext = Path(filename).suffix.lower()
            if ext in self.ALLOWED_EXTENSIONS:
                return f"sanitized_{uuid.uuid4().hex[:8]}{ext}"
            return f"sanitized_{uuid.uuid4().hex[:8]}.dat"

        base_name = os.path.basename(filename).strip()
        # Sadece harf, rakam, nokta, alt çizgi ve tireye izin ver
        clean_name = re.sub(r"[^\w\.\-]", "_", base_name, flags=re.UNICODE)
        if not clean_name or clean_name.startswith("."):
            clean_name = f"doc_{uuid.uuid4().hex[:8]}{clean_name}"
        return clean_name

    def validate_file_content(self, file_bytes: bytes, filename: str) -> Tuple[bool, str, str | None]:
        """
        Dosya boyutu, uzantı, MIME ve sihirli bayt (magic signature) kontrolü yapar.
        Dönüş: (is_valid, mime_type, error_message)
        """
        if "\x00" in filename:
            return False, "unknown", "Dosya adında geçersiz (null byte) karakter tespit edildi."

        if not file_bytes:
            return False, "unknown", "Yüklenen dosya boş olamaz."


        # 1. Boyut kontrolü
        if len(file_bytes) > self.max_size_bytes:
            return (
                False,
                "unknown",
                f"Dosya boyutu izin verilen sınırı aşıyor. Maksimum: {settings.MAX_UPLOAD_SIZE_MB} MB."
            )

        # 2. Uzantı kontrolü
        ext = Path(filename).suffix.lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            return (
                False,
                "unknown",
                f"Desteklenmeyen dosya uzantısı: '{ext}'. İzin verilen formatlar: {list(self.ALLOWED_EXTENSIONS)}"
            )

        expected_mime = self.MIME_MAP.get(ext, "application/octet-stream")

        # 3. Magic-Byte / File Signature Kontrolü
        if ext in self.MAGIC_SIGNATURES:
            signatures = self.MAGIC_SIGNATURES[ext]
            # PDF başlıkları ilk 1024 bayt içinde yer alabilir
            header_sample = file_bytes[:1024]
            has_valid_signature = any(sig in header_sample for sig in signatures)
            if not has_valid_signature:
                return (
                    False,
                    expected_mime,
                    f"Dosya içeriği '{ext}' dosya imzası (magic byte) ile uyuşmuyor. Sahte veya bozuk dosya."
                )
        elif ext == ".txt":
            # TXT dosyasında binary null bayt bulunmamalı
            if b"\x00" in file_bytes[:1024]:
                return False, expected_mime, "Metin dosyası ikili (binary) zararlı baytlar içeriyor."

        return True, expected_mime, None

    def save_file(
        self,
        file_bytes: bytes,
        original_filename: str,
        document_uuid: str | None = None
    ) -> Tuple[str, str, int, str, str]:
        """
        Dosyayı doğrular, izole depolama dizininde saklar ve SHA-256 özetini üretir.
        Dönüş: (storage_path, storage_key, file_size, checksum_sha256, mime_type)
        """
        is_valid, mime_type, err = self.validate_file_content(file_bytes, original_filename)
        if not is_valid:
            raise StorageError(err or "Dosya güvenlik doğrulamasından geçemedi.")

        clean_filename = self.sanitize_filename(original_filename)
        doc_id = document_uuid or f"doc_{uuid.uuid4().hex[:12]}"
        att_id = f"att_{uuid.uuid4().hex[:12]}"

        # İzole dizin yolu: storage_root/documents/<doc_id>/<att_id>/<clean_filename>
        target_dir = self.storage_root / "documents" / doc_id / att_id
        target_dir.mkdir(parents=True, exist_ok=True)

        target_file_path = target_dir / clean_filename
        with open(target_file_path, "wb") as f:
            f.write(file_bytes)

        file_size = len(file_bytes)
        checksum = hashlib.sha256(file_bytes).hexdigest()
        storage_key = f"documents/{doc_id}/{att_id}/{clean_filename}"

        return str(target_file_path), storage_key, file_size, checksum, mime_type

    def get_file(self, storage_path: str) -> bytes:
        """Saklanan dosyayı okur."""
        path = Path(storage_path)
        if not path.is_file():
            raise StorageError(f"Dosya bulunamadı: {storage_path}")
        with open(path, "rb") as f:
            return f.read()

    def delete_file(self, storage_path: str) -> bool:
        """Saklanan dosyayı siler."""
        try:
            path = Path(storage_path)
            if path.is_file():
                path.unlink()
                # Boş kalan ebeveyn dizinleri temizle
                parent = path.parent
                if parent.is_dir() and not any(parent.iterdir()):
                    parent.rmdir()
                return True
            return False
        except Exception:
            return False
