from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class WorkflowInstance(Base):
    """
    FAZ 4: İş Akışı Örneği ve Durum Makinesi Geçiş Geçmişi.
    Orchestrator'ın yönettiği evrak yaşam döngüsü durumlarını ve adımlarını kaydeder.
    """
    __tablename__ = "workflow_instances"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("document_records.id", ondelete="CASCADE"), index=True, nullable=False)
    
    workflow_id: Mapped[str] = mapped_column(String(64), index=True, unique=True, nullable=False)
    current_state: Mapped[str] = mapped_column(String(50), default="RECEIVED", index=True)
    previous_state: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    failure_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    review_required: Mapped[bool] = mapped_column(Boolean, default=False)
    
    step_history: Mapped[Optional[List[dict[str, Any]]]] = mapped_column(JSON, default=list)

    document: Mapped["DocumentRecord"] = relationship("DocumentRecord", back_populates="workflows")  # noqa: F821
