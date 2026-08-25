from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class AnalysisRecord(Base):
    """
    FAZ 4: Agent 1 (Classification & Analysis) Çıktı Kaydı.
    Taksonomik sınıflandırma, çıkarılan varlıklar, eksik bilgiler ve RAG kurallarını saklar.
    """
    __tablename__ = "analysis_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("document_records.id", ondelete="CASCADE"), index=True, nullable=False)
    
    document_type: Mapped[str] = mapped_column(String(50), nullable=False)
    document_type_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    confidence_tier: Mapped[str] = mapped_column(String(20), default="unsupported")
    
    subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    sender: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    sender_tier: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    recipient: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    recipient_tier: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    extracted_entities: Mapped[Optional[List[dict[str, Any]]]] = mapped_column(JSON, default=list)
    missing_information: Mapped[Optional[List[dict[str, Any]]]] = mapped_column(JSON, default=list)
    detected_actions: Mapped[Optional[List[str]]] = mapped_column(JSON, default=list)
    applicable_rules: Mapped[Optional[List[dict[str, Any]]]] = mapped_column(JSON, default=list)
    sources: Mapped[Optional[List[dict[str, Any]]]] = mapped_column(JSON, default=list)
    
    recommended_department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    urgency: Mapped[str] = mapped_column(String(20), default="normal")
    is_grounded: Mapped[bool] = mapped_column(Boolean, default=False)
    warnings: Mapped[Optional[List[str]]] = mapped_column(JSON, default=list)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    document: Mapped["DocumentRecord"] = relationship("DocumentRecord", back_populates="analyses")  # noqa: F821
