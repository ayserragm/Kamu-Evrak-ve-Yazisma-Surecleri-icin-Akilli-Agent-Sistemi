from datetime import datetime
from typing import List, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class AgentExecutionRecord(Base):
    """
    FAZ 4: Ajan Yürütüm ve İzlenebilirlik (Execution Trace) Kaydı.
    Her ajanın çalışma süresini, güven derecesini ve uyarılarını mikro-saniye hassasiyetinde tutar.
    """
    __tablename__ = "agent_execution_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    document_id: Mapped[Optional[int]] = mapped_column(ForeignKey("document_records.id", ondelete="SET NULL"), nullable=True, index=True)
    correlation_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    confidence: Mapped[str] = mapped_column(String(20), default="medium")
    warnings: Mapped[Optional[List[str]]] = mapped_column(JSON, default=list)
    
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
