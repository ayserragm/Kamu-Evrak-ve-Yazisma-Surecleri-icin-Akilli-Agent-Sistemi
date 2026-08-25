from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class HumanReviewTask(Base):
    """
    FAZ 4: Memur İnceleme ve Onay Görevi (Human-in-the-Loop Task).
    Kalite kapılarından geçemeyen veya memur teyidi gerektiren durumlar için görev kaydı.
    """
    __tablename__ = "human_review_tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("document_records.id", ondelete="CASCADE"), index=True, nullable=False)
    workflow_instance_id: Mapped[Optional[int]] = mapped_column(ForeignKey("workflow_instances.id", ondelete="SET NULL"), nullable=True, index=True)
    
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="medium", index=True)
    status: Mapped[str] = mapped_column(String(50), default="OPEN", index=True)  # OPEN, CLAIMED, APPROVED, REJECTED, RETURNED, CANCELLED
    
    assigned_to: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    claimed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    resolution_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewer_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    document: Mapped["DocumentRecord"] = relationship("DocumentRecord", back_populates="tasks")  # noqa: F821
