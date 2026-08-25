from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class DraftRecord(Base):
    """
    FAZ 4: Agent 2 (Official Drafting & Routing) Çıktı Kaydı.
    Mevzuata uygun resmî yazı taslağı, hiyerarşi kapanışı ve birim yönlendirme detaylarını saklar.
    """
    __tablename__ = "draft_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("document_records.id", ondelete="CASCADE"), index=True, nullable=False)
    
    draft_type: Mapped[str] = mapped_column(String(50), default="OFFICIAL_LETTER")
    sender: Mapped[str] = mapped_column(String(255), nullable=False)
    recipient: Mapped[str] = mapped_column(String(255), nullable=False)
    recipient_department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    closing_phrase: Mapped[str] = mapped_column(String(50), nullable=False)
    signatory_title: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    references: Mapped[Optional[List[str]]] = mapped_column(JSON, default=list)
    attachments: Mapped[Optional[List[str]]] = mapped_column(JSON, default=list)
    distribution: Mapped[Optional[List[str]]] = mapped_column(JSON, default=list)
    
    routing_recommendation: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    applied_rules: Mapped[Optional[List[dict[str, Any]]]] = mapped_column(JSON, default=list)
    validation_errors: Mapped[Optional[List[str]]] = mapped_column(JSON, default=list)
    validation_warnings: Mapped[Optional[List[str]]] = mapped_column(JSON, default=list)
    
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    is_grounded: Mapped[bool] = mapped_column(Boolean, default=True)
    confidence: Mapped[str] = mapped_column(String(20), default="high")
    status: Mapped[str] = mapped_column(String(50), default="DRAFT", index=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    document: Mapped["DocumentRecord"] = relationship("DocumentRecord", back_populates="drafts")  # noqa: F821
