from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import Boolean, DateTime, Float, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class Document(Base):
    """Faz 1 geriye dönük uyumluluk tablosu (Legacy Document CRUD)."""
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text)
    document_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    target_unit: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class DocumentRecord(Base):
    """
    FAZ 4: Resmî Kamu Evrak Yaşam Döngüsü Ana Kaydı.
    Evrakın sisteme girişinden arşivlenmesine kadar tüm süreç durumunu tutar.
    """
    __tablename__ = "document_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    correlation_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    document_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    
    document_type: Mapped[str] = mapped_column(String(50), default="UNKNOWN", index=True)
    source: Mapped[str] = mapped_column(String(50), default="api")
    
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    sanitized_text: Mapped[str] = mapped_column(Text, nullable=False)
    
    subject: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    sender: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    recipient: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    current_workflow_state: Mapped[str] = mapped_column(String(50), default="RECEIVED", index=True)
    status: Mapped[str] = mapped_column(String(50), default="ACTIVE", index=True)
    
    needs_human_review: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    classification_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    urgency: Mapped[str] = mapped_column(String(20), default="normal")
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    retention_metadata: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)

    # İlişkiler (Cascade Delete ile)
    workflows: Mapped[List["WorkflowInstance"]] = relationship("WorkflowInstance", back_populates="document", cascade="all, delete-orphan")  # noqa: F821
    analyses: Mapped[List["AnalysisRecord"]] = relationship("AnalysisRecord", back_populates="document", cascade="all, delete-orphan")  # noqa: F821
    drafts: Mapped[List["DraftRecord"]] = relationship("DraftRecord", back_populates="document", cascade="all, delete-orphan")  # noqa: F821
    tasks: Mapped[List["HumanReviewTask"]] = relationship("HumanReviewTask", back_populates="document", cascade="all, delete-orphan")  # noqa: F821
    attachments: Mapped[List["AttachmentRecord"]] = relationship("AttachmentRecord", back_populates="document", cascade="all, delete-orphan")  # noqa: F821
