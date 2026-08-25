import io
import logging
from typing import List, Optional, Tuple
from PIL import Image

from backend.config import settings

logger = logging.getLogger(__name__)


class OCRService:
    """
    FAZ 4.2: Görsel ve Taranmış Evraklar için OCR (Optik Karakter Tanıma) Servisi.
    Tesseract altyapısını güvenli şekilde sarar; motor kurulu olmadığında çökmek yerine
    kontrollü şekilde durum ve insan incelemesi bayrağı bildirir.
    """

    def __init__(self):
        self.enabled = settings.OCR_ENABLED
        self.default_lang = settings.OCR_LANGUAGE

    def is_ocr_available(self) -> bool:
        """Sistemde Tesseract OCR motorunun erişilebilir olup olmadığını denetler."""
        if not self.enabled:
            return False
        try:
            import pytesseract
            # Hızlı bir sürüm kontrolü çağrısı
            _ = pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    def extract_text_from_image(
        self,
        image_bytes: bytes,
        lang: Optional[str] = None
    ) -> Tuple[bool, str, float, List[str], Optional[str]]:
        """
        Görsel baytlarından metin çıkarır.
        Dönüş: (success, extracted_text, confidence, warnings, error_code)
        """
        if not self.enabled:
            return False, "", 0.0, ["OCR servisi sistem ayarlarında devre dışı."], "OCR_DISABLED"

        if not image_bytes:
            return False, "", 0.0, ["Görsel içeriği boş."], "EMPTY_IMAGE"

        try:
            import pytesseract
            image = Image.open(io.BytesIO(image_bytes))
            
            # RGB'ye dönüştür
            if image.mode not in ("RGB", "L"):
                image = image.convert("RGB")

            ocr_lang = lang or self.default_lang
            # Tesseract çağrısı (Türkçe/İngilizce desteği ile)
            try:
                extracted_text = pytesseract.image_to_string(image, lang=ocr_lang)
            except Exception as lang_err:
                logger.warning(f"Belirtilen dilde OCR başarısız ({ocr_lang}), varsayılan deneniyor: {lang_err}")
                extracted_text = pytesseract.image_to_string(image)

            cleaned_text = extracted_text.strip()
            if not cleaned_text:
                return True, "", 0.1, ["Görselden metin tespit edilemedi veya görsel boş."], None

            return True, cleaned_text, 0.85, [], None

        except ImportError:
            return False, "", 0.0, ["pytesseract kütüphanesi bulunamadı."], "OCR_MODULE_MISSING"
        except Exception as e:
            err_msg = str(e)
            logger.error(f"OCR işlemi sırasında hata: {err_msg}")
            # Tesseract binary bulunamadı hatası
            if "tesseract is not installed" in err_msg.lower() or "not found" in err_msg.lower():
                return False, "", 0.0, ["Tesseract OCR motoru kurulu değil."], "OCR_UNAVAILABLE"
            return False, "", 0.0, [f"OCR motoru hatası: {err_msg}"], "OCR_EXECUTION_ERROR"

    def extract_text_from_pdf_images(
        self,
        pdf_bytes: bytes,
        max_pages: int = 50,
        lang: Optional[str] = None
    ) -> Tuple[bool, str, int, float, List[str], Optional[str]]:
        """
        Taranmış PDF sayfalarından OCR ile metin çıkarır.
        Dönüş: (success, extracted_text, page_count, confidence, warnings, error_code)
        """
        if not self.enabled:
            return False, "", 0, 0.0, ["OCR servisi devre dışı."], "OCR_DISABLED"

        try:
            from pdf2image import convert_from_bytes
            images = convert_from_bytes(pdf_bytes, first_page=1, last_page=max_pages)
            if not images:
                return False, "", 0, 0.0, ["PDF sayfaları görsele dönüştürülemedi."], "PDF_RENDER_FAILED"

            full_text_parts = []
            warnings = []
            
            for i, page_img in enumerate(images):
                img_byte_arr = io.BytesIO()
                page_img.save(img_byte_arr, format='PNG')
                success, page_text, _, page_warnings, err = self.extract_text_from_image(
                    img_byte_arr.getvalue(), lang=lang
                )
                if success and page_text:
                    full_text_parts.append(f"--- Sayfa {i+1} ---\n{page_text}")
                if page_warnings:
                    warnings.extend(page_warnings)
                if err:
                    return False, "", len(images), 0.0, warnings, err

            combined_text = "\n\n".join(full_text_parts).strip()
            return True, combined_text, len(images), 0.80, warnings, None

        except ImportError:
            return False, "", 0, 0.0, ["pdf2image kütüphanesi bulunamadı."], "PDF2IMAGE_MISSING"
        except Exception as e:
            err_msg = str(e)
            logger.warning(f"PDF OCR dönüştürme hatası (Poppler eksik olabilir): {err_msg}")
            return False, "", 0, 0.0, [f"PDF OCR dönüştürme başarısız: {err_msg}"], "PDF_OCR_FAILED"
