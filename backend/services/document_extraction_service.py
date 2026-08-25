import io
import logging
from pathlib import Path
from typing import Optional
from pypdf import PdfReader

from backend.config import settings
from backend.schemas.extraction import ExtractionResult
from backend.services.ocr_service import OCRService

logger = logging.getLogger(__name__)


class DocumentExtractionService:
    """
    FAZ 4.2: Çok Modlu Evrak Metin Çıkarım Servisi (PDF / Görsel / Metin).
    Dijital PDF'lerden doğrudan metin katmanını okur; taranmış evrak ve görsellerde
    kontrollü olarak OCR motoruna yönlendirir.
    """

    def __init__(self, ocr_service: Optional[OCRService] = None):
        self.ocr_service = ocr_service or OCRService()
        self.max_pdf_pages = settings.MAX_PDF_PAGES

    def extract_text_from_txt(self, file_bytes: bytes) -> ExtractionResult:
        """TXT dosyasından güvenli metin çıkarımı."""
        encodings = ["utf-8", "utf-8-sig", "iso-8859-9", "windows-1254", "latin-1"]
        decoded_text = ""
        used_encoding = "utf-8"

        for enc in encodings:
            try:
                decoded_text = file_bytes.decode(enc)
                used_encoding = enc
                break
            except (UnicodeDecodeError, LookupError):
                continue

        if not decoded_text and file_bytes:
            # Fallback ignore
            decoded_text = file_bytes.decode("utf-8", errors="ignore")
            used_encoding = "utf-8-lossy"

        cleaned = decoded_text.strip()
        return ExtractionResult(
            success=True,
            text=cleaned,
            source_type="text",
            extraction_method="direct_text",
            page_count=1,
            character_count=len(cleaned),
            ocr_used=False,
            confidence=1.0,
            warnings=[],
            metadata={"encoding": used_encoding}
        )

    def extract_text_from_pdf(self, file_bytes: bytes) -> ExtractionResult:
        """PDF dosyasından doğrudan metin katmanı veya taranmış ise OCR ile metin çıkarır."""
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            total_pages = len(reader.pages)
            warnings = []

            if total_pages == 0:
                return ExtractionResult(
                    success=False,
                    text="",
                    source_type="pdf",
                    extraction_method="failed",
                    page_count=0,
                    error="PDF dosyası hiç sayfa içermiyor."
                )

            if total_pages > self.max_pdf_pages:
                warnings.append(
                    f"PDF sayfa sayısı ({total_pages}) izin verilen limiti ({self.max_pdf_pages}) aşıyor. "
                    f"İlk {self.max_pdf_pages} sayfa işlenecektir."
                )

            pages_to_process = min(total_pages, self.max_pdf_pages)
            extracted_pages = []

            for i in range(pages_to_process):
                try:
                    page = reader.pages[i]
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        extracted_pages.append(page_text.strip())
                except Exception as p_err:
                    warnings.append(f"Sayfa {i+1} metin çıkarımında uyarı: {str(p_err)}")

            combined_text = "\n\n".join(extracted_pages).strip()

            # 1. Yeterli metin katmanı varsa doğrudan döndür (OCR'a gerek yok)
            if len(combined_text) >= 20:
                return ExtractionResult(
                    success=True,
                    text=combined_text,
                    source_type="pdf",
                    extraction_method="pdf_text",
                    page_count=total_pages,
                    character_count=len(combined_text),
                    ocr_used=False,
                    confidence=0.98,
                    warnings=warnings,
                    metadata={"processed_pages": pages_to_process}
                )

            # 2. Metin katmanı yoksa veya boşsa -> Taranmış PDF (OCR dene)
            logger.info("PDF metin katmanı içermiyor veya yetersiz, OCR motoruna yönlendiriliyor.")
            warnings.append("PDF dijital metin katmanı içermiyor, OCR uygulandı.")

            ocr_success, ocr_text, ocr_pages, ocr_conf, ocr_warn, ocr_err = (
                self.ocr_service.extract_text_from_pdf_images(
                    file_bytes, max_pages=pages_to_process
                )
            )
            warnings.extend(ocr_warn)

            if ocr_success and ocr_text:
                return ExtractionResult(
                    success=True,
                    text=ocr_text,
                    source_type="scanned_pdf",
                    extraction_method="ocr",
                    page_count=ocr_pages or total_pages,
                    character_count=len(ocr_text),
                    ocr_used=True,
                    confidence=ocr_conf,
                    warnings=warnings
                )

            return ExtractionResult(
                success=False,
                text="",
                source_type="scanned_pdf",
                extraction_method="failed",
                page_count=total_pages,
                ocr_used=True,
                error=ocr_err or "PDF taranmış belge formatında fakat OCR ile metin çıkarılamadı.",
                warnings=warnings
            )

        except Exception as e:
            return ExtractionResult(
                success=False,
                text="",
                source_type="pdf",
                extraction_method="failed",
                error=f"PDF okuma hatası: {str(e)}"
            )

    def extract_text_from_image(self, file_bytes: bytes) -> ExtractionResult:
        """Görsel dosyasından (PNG/JPG) OCR ile metin çıkarır."""
        success, text, conf, warnings, err = self.ocr_service.extract_text_from_image(file_bytes)
        
        if success:
            return ExtractionResult(
                success=True,
                text=text,
                source_type="image",
                extraction_method="ocr",
                page_count=1,
                character_count=len(text),
                ocr_used=True,
                confidence=conf,
                warnings=warnings
            )
        
        return ExtractionResult(
            success=False,
            text="",
            source_type="image",
            extraction_method="failed",
            page_count=1,
            ocr_used=True,
            confidence=0.0,
            warnings=warnings,
            error=err or "Görselden metin çıkarılamadı."
        )

    def extract(self, file_bytes: bytes, filename: str, mime_type: Optional[str] = None) -> ExtractionResult:
        """
        Dosya tipine göre en uygun metin çıkarım yöntemini (PDF, Metin, OCR) işletir.
        """
        ext = Path(filename).suffix.lower()

        if ext == ".txt":
            return self.extract_text_from_txt(file_bytes)
        elif ext == ".pdf":
            return self.extract_text_from_pdf(file_bytes)
        elif ext in {".png", ".jpg", ".jpeg"}:
            return self.extract_text_from_image(file_bytes)
        else:
            return ExtractionResult(
                success=False,
                text="",
                source_type="unknown",
                extraction_method="failed",
                error=f"Desteklenmeyen dosya formatı: {ext}"
            )
