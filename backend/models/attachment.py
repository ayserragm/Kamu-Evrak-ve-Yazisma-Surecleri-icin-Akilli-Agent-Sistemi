from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class AttachmentRecord(Base):
    """
    FAZ 4: Evrak Ekleri ve Taranmış Belge Kaydı (Attachment Metadata & OCR).
    Resmî yazı ve dilekçelere eklenen taranmış belgeler ve ek dosyaların durumunu saklar.
    """
    __tablename__ = "attachment_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("document_records.id", ondelete="CASCADE"), index=True, nullable=False)
    
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    
    page_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ocr_status: Mapped[str] = mapped_column(String(50), default="NONE")  # NONE, PENDING, COMPLETED, FAILED
    
    classification_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, default=dict)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    document: Mapped["DocumentRecord"] = relationship("DocumentRecord", back_populates="attachments")  # noqa: F821
