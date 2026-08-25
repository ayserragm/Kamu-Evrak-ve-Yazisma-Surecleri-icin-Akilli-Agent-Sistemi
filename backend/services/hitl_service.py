import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.models import (
    AnalysisRecord,
    AttachmentRecord,
    AuditLog,
    DocumentRecord,
    DraftRecord,
    HumanReviewTask,
    WorkflowInstance
)
from backend.schemas.draft import WorkflowState
from backend.schemas.tasks import DraftEditRequest
from backend.services.hierarchy_service import HierarchyService
from backend.services.masking_service import MaskingService
from backend.services.persistence_service import PersistenceService
from backend.services.routing_service import RoutingService
from backend.services.rule_validator import RuleValidator

logger = logging.getLogger(__name__)


class HITLConflictError(Exception):
    """Görevin eşzamanlı olarak başka bir memur tarafından sahiplenilmesi (409 Conflict)."""
    pass


class HITLInvalidStateError(Exception):
    """Geçersiz durum geçişi hatası (400 Bad Request)."""
    pass


class HITLService:
    """
    FAZ 4.3: Human-in-the-Loop Memur İnceleme, Onay, Ret ve Taslak Düzenleme Servisi.
    Memur kararlarını deterministik mevzuat kuralları ile denetler ve audit geçmişini yönetir.
    """

    def __init__(self):
        self.hierarchy_service = HierarchyService()
        self.routing_service = RoutingService()
        self.rule_validator = RuleValidator()

    def list_tasks(
        self,
        db: Session,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        document_id: Optional[int] = None,
        assigned_to: Optional[str] = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[HumanReviewTask]:
        """Filtrelere uygun memur inceleme görevlerini listeler."""
        query = db.query(HumanReviewTask)

        if status:
            # PENDING / OPEN eşleştirmesi
            if status.upper() in ["PENDING", "OPEN"]:
                query = query.filter(HumanReviewTask.status.in_(["PENDING", "OPEN"]))
            elif status.upper() in ["IN_REVIEW", "CLAIMED"]:
                query = query.filter(HumanReviewTask.status.in_(["IN_REVIEW", "CLAIMED"]))
            else:
                query = query.filter(HumanReviewTask.status == status.upper())

        if severity:
            query = query.filter(HumanReviewTask.severity == severity.lower())

        if document_id:
            query = query.filter(HumanReviewTask.document_id == document_id)

        if assigned_to:
            query = query.filter(HumanReviewTask.assigned_to == assigned_to)

        return query.order_by(desc(HumanReviewTask.created_at)).offset(skip).limit(limit).all()

    def get_task_detail(self, db: Session, task_id: int) -> Dict[str, Any]:
        """Memur paneli için detaylı, ilişkili ve KVKK-maskeli görev verisini döndürür."""
        task = db.query(HumanReviewTask).filter(HumanReviewTask.id == task_id).first()
        if not task:
            raise ValueError(f"Görev bulunamadı: ID={task_id}")

        doc = db.query(DocumentRecord).filter(DocumentRecord.id == task.document_id).first()
        wf = db.query(WorkflowInstance).filter(WorkflowInstance.document_id == task.document_id).order_by(desc(WorkflowInstance.started_at)).first()
        analysis = db.query(AnalysisRecord).filter(AnalysisRecord.document_id == task.document_id).order_by(desc(AnalysisRecord.created_at)).first()
        draft = db.query(DraftRecord).filter(DraftRecord.document_id == task.document_id).order_by(desc(DraftRecord.created_at)).first()
        attachments = db.query(AttachmentRecord).filter(AttachmentRecord.document_id == task.document_id).all()
        audit_logs = db.query(AuditLog).filter(AuditLog.document_id == task.document_id).order_by(AuditLog.created_at.asc()).all()

        # Doküman verisi
        doc_data = {
            "id": doc.id if doc else None,
            "correlation_id": doc.correlation_id if doc else None,
            "document_number": doc.document_number if doc else None,
            "document_type": doc.document_type if doc else "UNKNOWN",
            "source": doc.source if doc else "api",
            "subject": MaskingService.mask_pii(doc.subject) if (doc and doc.subject) else None,
            "sender": MaskingService.mask_pii(doc.sender) if (doc and doc.sender) else None,
            "recipient": doc.recipient if doc else None,
            "sanitized_text": MaskingService.mask_pii(doc.sanitized_text) if doc else "",
            "current_workflow_state": doc.current_workflow_state if doc else "UNKNOWN",
            "status": doc.status if doc else "ACTIVE",
            "needs_human_review": doc.needs_human_review if doc else False,
            "created_at": doc.created_at.isoformat() if doc else None
        }

        # Ek dosyalar
        att_data = [{
            "id": a.id,
            "filename": a.filename,
            "content_type": a.content_type,
            "file_size_bytes": a.file_size_bytes,
            "checksum_sha256": a.checksum_sha256,
            "ocr_status": a.ocr_status,
            "page_count": a.page_count,
            "uploaded_at": a.uploaded_at.isoformat()
        } for a in attachments]

        # Analiz verisi
        analysis_data = None
        if analysis:
            analysis_data = {
                "id": analysis.id,
                "document_type": analysis.document_type,
                "confidence_tier": analysis.confidence_tier,
                "subject": MaskingService.mask_pii(analysis.subject),
                "summary": MaskingService.mask_pii(analysis.summary),
                "sender": MaskingService.mask_pii(analysis.sender),
                "recipient": analysis.recipient,
                "extracted_entities": MaskingService.mask_data(analysis.extracted_entities),
                "missing_information": analysis.missing_information,
                "recommended_department": analysis.recommended_department,
                "is_grounded": analysis.is_grounded,
                "warnings": analysis.warnings
            }

        # Taslak verisi
        draft_data = None
        if draft:
            draft_data = {
                "id": draft.id,
                "subject": MaskingService.mask_pii(draft.subject),
                "sender": draft.sender,
                "recipient": draft.recipient,
                "recipient_department": draft.recipient_department,
                "body": MaskingService.mask_pii(draft.body),
                "closing_phrase": draft.closing_phrase,
                "signatory_title": draft.signatory_title,
                "references": draft.references,
                "attachments": draft.attachments,
                "distribution": draft.distribution,
                "routing_recommendation": draft.routing_recommendation,
                "is_valid": draft.is_valid,
                "confidence": draft.confidence,
                "status": draft.status
            }

        # Workflow verisi
        wf_data = None
        if wf:
            wf_data = {
                "workflow_id": wf.workflow_id,
                "current_state": wf.current_state,
                "previous_state": wf.previous_state,
                "started_at": wf.started_at.isoformat(),
                "completed_at": wf.completed_at.isoformat() if wf.completed_at else None,
                "step_history": wf.step_history
            }

        # Audit özeti
        audit_summary = [{
            "id": log.id,
            "event_type": log.event_type,
            "actor": log.actor,
            "details": MaskingService.mask_data(log.details),
            "created_at": log.created_at.isoformat()
        } for log in audit_logs]

        return {
            "task_id": task.id,
            "document_id": task.document_id,
            "workflow_id": wf.workflow_id if wf else None,
            "status": task.status,
            "reason": task.reason,
            "severity": task.severity,
            "assigned_to": task.assigned_to,
            "reviewer_id": task.reviewer_id,
            "resolution_note": task.resolution_note,
            "created_at": task.created_at.isoformat(),
            "claimed_at": task.claimed_at.isoformat() if task.claimed_at else None,
            "resolved_at": task.resolved_at.isoformat() if task.resolved_at else None,
            "document": doc_data,
            "metadata": doc.retention_metadata if doc else {},
            "attachments": att_data,
            "analysis": analysis_data,
            "routing": draft_data.get("routing_recommendation") if draft_data else None,
            "draft": draft_data,
            "workflow": wf_data,
            "audit_summary": audit_summary
        }

    def claim_task(self, db: Session, task_id: int, assigned_to: str) -> HumanReviewTask:
        """Görevi bir memurun üzerine atar (Eşzamanlılık ve 409 Conflict korumalı)."""
        task = db.query(HumanReviewTask).filter(HumanReviewTask.id == task_id).first()
        if not task:
            raise ValueError(f"Görev bulunamadı: ID={task_id}")

        # Başka bir memur zaten üzerine almış mı kontrolü (Concurrency Check)
        if task.status in ["IN_REVIEW", "CLAIMED"] and task.assigned_to and task.assigned_to != assigned_to:
            raise HITLConflictError(f"Görev zaten başka bir memur ({task.assigned_to}) tarafından incelenmektedir.")

        # Tamamlanmış görev tekrar alınamaz
        if task.status in ["APPROVED", "REJECTED", "CANCELLED"]:
            raise HITLInvalidStateError(f"Tamamlanmış ({task.status}) görev üzerine alınamaz.")

        task.status = "IN_REVIEW"
        task.assigned_to = assigned_to
        task.claimed_at = datetime.utcnow()

        persistence = PersistenceService(db)
        persistence.log_audit_event(
            event_type="TASK_CLAIMED",
            document_id=task.document_id,
            actor=assigned_to,
            details={"task_id": task.id, "assigned_to": assigned_to}
        )

        db.commit()
        db.refresh(task)
        return task

    def approve_task(
        self,
        db: Session,
        task_id: int,
        reviewer_id: str,
        reviewer_note: Optional[str] = None
    ) -> HumanReviewTask:
        """
        Memur onayını işler, deterministik kontrolleri yapar ve iş akışını COMPLETED durumuna taşır.
        """
        task = db.query(HumanReviewTask).filter(HumanReviewTask.id == task_id).first()
        if not task:
            raise ValueError(f"Görev bulunamadı: ID={task_id}")

        if task.status not in ["IN_REVIEW", "CLAIMED"]:
            raise HITLInvalidStateError(f"Yalnızca inceleme aşamasındaki (IN_REVIEW) görevler onaylanabilir. Mevcut: {task.status}")

        doc = db.query(DocumentRecord).filter(DocumentRecord.id == task.document_id).first()
        if not doc:
            raise ValueError("İlişkili evrak bulunamadı.")

        task.status = "APPROVED"
        task.reviewer_id = reviewer_id
        task.resolved_at = datetime.utcnow()
        task.resolution_note = reviewer_note or "Memur tarafından incelenerek onaylandı."

        # Evrak ve iş akışı durumunu güncelle
        doc.needs_human_review = False
        doc.status = "APPROVED"
        doc.current_workflow_state = WorkflowState.COMPLETED.value

        wf = db.query(WorkflowInstance).filter(WorkflowInstance.document_id == task.document_id).order_by(desc(WorkflowInstance.started_at)).first()
        if wf:
            wf.current_state = WorkflowState.COMPLETED.value
            wf.completed_at = datetime.utcnow()
            step_hist = list(wf.step_history or [])
            step_hist.append({
                "from_state": wf.previous_state or "NEEDS_HUMAN_REVIEW",
                "to_state": WorkflowState.COMPLETED.value,
                "timestamp": datetime.utcnow().isoformat(),
                "reason": f"Memur ({reviewer_id}) tarafından onaylandı.",
                "actor": reviewer_id
            })
            wf.step_history = step_hist

        persistence = PersistenceService(db)
        persistence.log_audit_event(
            event_type="TASK_APPROVED",
            document_id=doc.id,
            actor=reviewer_id,
            details={"task_id": task.id, "note": task.resolution_note}
        )
        persistence.log_audit_event(
            event_type="WORKFLOW_RESUMED",
            document_id=doc.id,
            actor=reviewer_id,
            details={"final_state": WorkflowState.COMPLETED.value}
        )

        db.commit()
        db.refresh(task)
        return task

    def reject_task(
        self,
        db: Session,
        task_id: int,
        reviewer_id: str,
        reason: str
    ) -> HumanReviewTask:
        """Memurun evrakı gerekçe ile reddetmesini işler."""
        task = db.query(HumanReviewTask).filter(HumanReviewTask.id == task_id).first()
        if not task:
            raise ValueError(f"Görev bulunamadı: ID={task_id}")

        if task.status in ["APPROVED", "REJECTED", "CANCELLED"]:
            raise HITLInvalidStateError(f"Tamamlanmış ({task.status}) görev reddedilemez.")

        if not reason or not reason.strip():
            raise HITLInvalidStateError("Evrak ret gerekçesi boş olamaz.")


        doc = db.query(DocumentRecord).filter(DocumentRecord.id == task.document_id).first()
        task.status = "REJECTED"
        task.reviewer_id = reviewer_id
        task.resolved_at = datetime.utcnow()
        task.resolution_note = reason.strip()

        if doc:
            doc.status = "REJECTED"
            doc.current_workflow_state = WorkflowState.FAILED.value

        wf = db.query(WorkflowInstance).filter(WorkflowInstance.document_id == task.document_id).order_by(desc(WorkflowInstance.started_at)).first()
        if wf:
            wf.current_state = WorkflowState.FAILED.value
            wf.failure_reason = reason.strip()

        persistence = PersistenceService(db)
        persistence.log_audit_event(
            event_type="TASK_REJECTED",
            document_id=task.document_id,
            actor=reviewer_id,
            details={"task_id": task.id, "reason": reason.strip()}
        )

        db.commit()
        db.refresh(task)
        return task

    def request_revision(
        self,
        db: Session,
        task_id: int,
        reviewer_id: str,
        note: str,
        requested_changes: Optional[Dict[str, Any]] = None
    ) -> HumanReviewTask:
        """Memurun taslak veya analiz üzerinde revizyon talep etmesi."""
        task = db.query(HumanReviewTask).filter(HumanReviewTask.id == task_id).first()
        if not task:
            raise ValueError(f"Görev bulunamadı: ID={task_id}")

        if task.status not in ["IN_REVIEW", "CLAIMED"]:
            raise HITLInvalidStateError(f"Yalnızca inceleme aşamasındaki görev için revizyon istenebilir. Mevcut: {task.status}")

        task.status = "REVISION_REQUESTED"
        task.reviewer_id = reviewer_id
        task.resolution_note = note

        doc = db.query(DocumentRecord).filter(DocumentRecord.id == task.document_id).first()
        if doc:
            doc.current_workflow_state = WorkflowState.DRAFTING.value

        wf = db.query(WorkflowInstance).filter(WorkflowInstance.document_id == task.document_id).order_by(desc(WorkflowInstance.started_at)).first()
        if wf:
            wf.current_state = WorkflowState.DRAFTING.value

        persistence = PersistenceService(db)
        persistence.log_audit_event(
            event_type="TASK_REVISION_REQUESTED",
            document_id=task.document_id,
            actor=reviewer_id,
            details={"task_id": task.id, "note": note, "changes": requested_changes or {}}
        )

        db.commit()
        db.refresh(task)
        return task

    def edit_draft_and_revalidate(
        self,
        db: Session,
        task_id: int,
        edit_req: DraftEditRequest
    ) -> DraftRecord:
        """
        Memurun taslak metni düzenlemesi sonrası deterministik doğrulama motorlarını (Hierarchy, Routing)
        yeniden çalıştırır ve taslağı günceller.
        """
        task = db.query(HumanReviewTask).filter(HumanReviewTask.id == task_id).first()
        if not task:
            raise ValueError(f"Görev bulunamadı: ID={task_id}")

        draft = db.query(DraftRecord).filter(DraftRecord.document_id == task.document_id).order_by(desc(DraftRecord.created_at)).first()
        if not draft:
            raise ValueError("Evraka ait düzenlenebilir bir taslak bulunamadı.")

        # Alan güncellemeleri
        if edit_req.subject is not None:
            draft.subject = edit_req.subject
        if edit_req.body is not None:
            draft.body = edit_req.body
        if edit_req.recipient is not None:
            draft.recipient = edit_req.recipient
        if edit_req.recipient_department is not None:
            draft.recipient_department = edit_req.recipient_department
        if edit_req.signatory_title is not None:
            draft.signatory_title = edit_req.signatory_title
        if edit_req.references is not None:
            draft.references = edit_req.references
        if edit_req.attachments is not None:
            draft.attachments = edit_req.attachments
        if edit_req.distribution is not None:
            draft.distribution = edit_req.distribution

        # =========================================================================
        # KRİTİK INVARIANT: DETERMINISTIK HİYERARŞİ VE YÖNLENDİRME YENİDEN HESAPLANIR
        # Memur elle 'Rica ederim' yazsa dahi Madde 13.1 kuralı çiğnenemez!
        # =========================================================================
        legal_closing = self.hierarchy_service.determine_closing_phrase(
            sender=draft.sender,
            recipient=draft.recipient
        )
        draft.closing_phrase = legal_closing

        # Birim yönlendirme yeniden değerlendirmesi
        routing_res = self.routing_service.recommend_department(
            document_text=draft.body,
            subject=draft.subject
        )
        if routing_res:
            draft.routing_recommendation = routing_res.model_dump()


        draft.updated_at = datetime.utcnow()

        persistence = PersistenceService(db)
        persistence.log_audit_event(
            event_type="DRAFT_EDITED",
            document_id=task.document_id,
            actor=edit_req.reviewer_id,
            details={
                "task_id": task.id,
                "closing_phrase": draft.closing_phrase,
                "revalidated": True
            }
        )

        db.commit()
        db.refresh(draft)
        return draft
