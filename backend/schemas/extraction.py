from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class ExtractionResult(BaseModel):
    """
    FAZ 4.2: Evrak Metin Çıkarımı ve OCR Sonuç Modeli.
    PDF, taranmış belge, görsel veya metin dosyasından elde edilen metin ve metaveriler.
    """
    success: bool = Field(..., description="Metin çıkarımı başarılı mı?")
    text: str = Field(default="", description="Çıkarılan ham metin")
    source_type: Literal["pdf", "scanned_pdf", "image", "text", "unknown"] = Field(
        default="unknown", description="Dosya kaynak tipi"
    )
    extraction_method: Literal["pdf_text", "ocr", "direct_text", "fallback", "failed"] = Field(
        default="pdf_text", description="Kullanılan metin çıkarım yöntemi"
    )
    page_count: int = Field(default=1, description="Toplam sayfa sayısı")
    character_count: int = Field(default=0, description="Çıkarılan karakter sayısı")
    ocr_used: bool = Field(default=False, description="OCR motoru devreye girdi mi?")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Metin çıkarma güven skoru")
    warnings: List[str] = Field(default_factory=list, description="Çıkarım sırasında oluşan uyarılar")
    error: Optional[str] = Field(default=None, description="Hata mesajı (başarısız ise)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Ek dosya metaverileri")


class DocumentUploadResponse(BaseModel):
    """Evrak yükleme API yanıt modeli."""
    document_id: int = Field(..., description="Oluşturulan DocumentRecord ID")
    attachment_id: int = Field(..., description="Oluşturulan AttachmentRecord ID")
    correlation_id: str = Field(..., description="Korelasyon / Takip ID")
    filename: str = Field(..., description="Orijinal dosya adı")
    file_type: str = Field(..., description="Dosya MIME / uzantı tipi")
    file_size: int = Field(..., description="Dosya boyutu (bayt)")
    status: str = Field(..., description="Evrak iş akışı durumu (örn. RECEIVED, NEEDS_HUMAN_REVIEW)")
    extraction: ExtractionResult = Field(..., description="Metin çıkarma ve OCR sonucu")
    workflow_state: str = Field(..., description="Güncel workflow durumu")
    needs_human_review: bool = Field(default=False, description="İnsan incelemesi gerekiyor mu?")


class ProcessIngestedRequest(BaseModel):
    """Yüklenmiş evrakı işleme isteği."""
    sender_context: Optional[str] = Field(default=None, description="Evrakı ele alan idare bağlamı (örn. 'Ankara Valiliği')")
