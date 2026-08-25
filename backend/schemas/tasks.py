from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    OPEN = "OPEN"
    IN_REVIEW = "IN_REVIEW"
    CLAIMED = "CLAIMED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    REVISION_REQUESTED = "REVISION_REQUESTED"
    CANCELLED = "CANCELLED"


class TaskSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskClaimRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    assigned_to: str = Field(..., min_length=2, description="Görevi üzerine alan memurun adı veya sicil no")


class TaskApproveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reviewer_id: str = Field(..., min_length=2, description="Onaylayan memur kimliği")
    reviewer_note: Optional[str] = Field(default=None, description="Onay notu veya idari açıklama")


class TaskRejectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reviewer_id: str = Field(..., min_length=2, description="Reddeden memur kimliği")
    reason: str = Field(..., min_length=3, description="Evrak ret gerekçesi (zorunludur)")


class TaskRevisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reviewer_id: str = Field(..., min_length=2, description="Revizyon talep eden memur kimliği")
    note: str = Field(..., min_length=3, description="Talep edilen düzeltmeler ve revizyon notu")
    requested_changes: Optional[Dict[str, Any]] = Field(default=None, description="Özel alan düzeltme talepleri")


class DraftEditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reviewer_id: str = Field(..., min_length=2, description="Düzenlemeyi yapan memur kimliği")
    subject: Optional[str] = Field(default=None, description="Güncellenmiş konu başlığı")
    body: Optional[str] = Field(default=None, description="Güncellenmiş resmî yazı metni")
    recipient: Optional[str] = Field(default=None, description="Güncellenmiş muhatap makam")
    recipient_department: Optional[str] = Field(default=None, description="Güncellenmiş muhatap birim")
    signatory_title: Optional[str] = Field(default=None, description="İmza yetkilisi unvanı")
    references: Optional[List[str]] = Field(default=None, description="İlgi yazılar listesi")
    attachments: Optional[List[str]] = Field(default=None, description="Ekler listesi")
    distribution: Optional[List[str]] = Field(default=None, description="Dağıtım listesi")


class TaskSummaryResponse(BaseModel):
    task_id: int
    document_id: int
    workflow_id: Optional[str] = None
    status: str
    reason: str
    severity: str
    assigned_to: Optional[str] = None
    reviewer_id: Optional[str] = None
    created_at: str
    claimed_at: Optional[str] = None
    resolved_at: Optional[str] = None


class TaskDetailResponse(BaseModel):
    task_id: int
    document_id: int
    workflow_id: Optional[str] = None
    status: str
    reason: str
    severity: str
    assigned_to: Optional[str] = None
    reviewer_id: Optional[str] = None
    resolution_note: Optional[str] = None
    created_at: str
    claimed_at: Optional[str] = None
    resolved_at: Optional[str] = None
    
    document: Dict[str, Any] = Field(default_factory=dict, description="Evrak temel bilgileri (maskeli)")
    attachments: List[Dict[str, Any]] = Field(default_factory=list, description="Ek dosyalar")
    analysis: Optional[Dict[str, Any]] = Field(default=None, description="Agent 1 analiz sonucu")
    routing: Optional[Dict[str, Any]] = Field(default=None, description="Birim yönlendirme önerisi")
    draft: Optional[Dict[str, Any]] = Field(default=None, description="Agent 2 resmî yazı taslağı")
    workflow: Optional[Dict[str, Any]] = Field(default=None, description="İş akışı durum ve adım geçmişi")
    audit_summary: List[Dict[str, Any]] = Field(default_factory=list, description="Denetim izi özeti")


class DocumentListItem(BaseModel):
    id: int
    correlation_id: str
    document_number: Optional[str] = None
    document_type: str
    source: str
    subject: Optional[str] = None
    sender: Optional[str] = None
    recipient: Optional[str] = None
    current_workflow_state: str
    status: str
    needs_human_review: bool
    classification_confidence: float
    created_at: str
    attachment_count: int = 0
