import logging
import re
import uuid
from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.models import (
    AgentExecutionRecord,
    AnalysisRecord,
    AttachmentRecord,
    AuditLog,
    DocumentRecord,
    DraftRecord,
    HumanReviewTask,
    WorkflowInstance
)
from backend.schemas.document import DocumentAnalysis
from backend.schemas.draft import AgentExecutionTrace, DraftResult, WorkflowState

logger = logging.getLogger(__name__)


class PersistenceService:
    """
    FAZ 4: Evrak Yaşam Döngüsü ve Veritabanı Kalıcılık Servisi (Persistence & Audit Engine).
    Tüm evrak, iş akışı, analiz, taslak, izlenebilirlik ve denetim loglarını yönetir.
    """

    def __init__(self, db: Session):
        self.db = db

    def create_document(
        self,
        raw_text: str,
        correlation_id: Optional[str] = None,
        source: str = "api",
        subject: Optional[str] = None,
        sender: Optional[str] = None,
        recipient: Optional[str] = None,
        document_type: str = "UNKNOWN",
        retention_metadata: Optional[dict[str, Any]] = None
    ) -> DocumentRecord:
        """Yeni bir evrak ana kaydı oluşturur ve denetim logunu yazar."""
        cid = correlation_id or f"CORR-{uuid.uuid4().hex[:12].upper()}"
        
        # HTML/Script/SVG/Iframe sanitizasyonu
        cleaned = re.sub(r"(?i)<script.*?>.*?</script>", "", raw_text, flags=re.DOTALL)
        cleaned = re.sub(r"(?i)<iframe.*?>.*?</iframe>", "", cleaned, flags=re.DOTALL)
        cleaned = re.sub(r"(?i)<style.*?>.*?</style>", "", cleaned, flags=re.DOTALL)
        cleaned = re.sub(r"(?i)<svg.*?>.*?</svg>", "", cleaned, flags=re.DOTALL)
        cleaned = re.sub(r"<[^>]*>", "", cleaned)
        cleaned = re.sub(r"(?i)\b(javascript|vbscript|data):", "", cleaned)
        cleaned = re.sub(r"(?i)\b(onerror|onload|onclick|onmouseover)\s*=", "", cleaned)
        sanitized_text = cleaned.strip()

        doc_record = DocumentRecord(
            correlation_id=cid,
            document_type=document_type,
            source=source,
            raw_text=raw_text,
            sanitized_text=sanitized_text,
            subject=subject,
            sender=sender,
            recipient=recipient,
            current_workflow_state=WorkflowState.RECEIVED.value,
            status="ACTIVE",
            needs_human_review=False,
            classification_confidence=0.0,
            urgency="normal",
            retention_metadata=retention_metadata or {}
        )
        self.db.add(doc_record)
        self.db.flush()

        self.log_audit_event(
            event_type="DOCUMENT_RECEIVED",
            document_id=doc_record.id,
            correlation_id=cid,
            actor="system",
            details={"source": source, "text_length": len(sanitized_text)}
        )
        self.log_audit_event(
            event_type="DOCUMENT_CREATED",
            document_id=doc_record.id,
            correlation_id=cid,
            actor="system",
            details={"document_id": doc_record.id, "state": doc_record.current_workflow_state}
        )

        self.db.commit()
        self.db.refresh(doc_record)
        return doc_record

    def create_workflow_instance(
        self,
        document_id: int,
        workflow_id: str,
        initial_state: str = WorkflowState.RECEIVED.value
    ) -> WorkflowInstance:
        """Evraka bağlı yeni bir iş akışı örneği başlatır."""
        wf = WorkflowInstance(
            document_id=document_id,
            workflow_id=workflow_id,
            current_state=initial_state,
            previous_state=None,
            started_at=datetime.utcnow(),
            review_required=False,
            step_history=[{
                "from_state": None,
                "to_state": initial_state,
                "timestamp": datetime.utcnow().isoformat(),
                "reason": "İş akışı başlatıldı."
            }]
        )
        self.db.add(wf)
        self.db.commit()
        self.db.refresh(wf)
        return wf

    def transition_workflow_state(
        self,
        workflow_id: str,
        target_state: str,
        reason: Optional[str] = None,
        actor: str = "system",
        failure_reason: Optional[str] = None
    ) -> WorkflowInstance:
        """İş akışı durumunu güvenli şekilde günceller ve adım geçmişine kaydeder."""
        wf = self.db.query(WorkflowInstance).filter(WorkflowInstance.workflow_id == workflow_id).first()
        if not wf:
            raise ValueError(f"İş akışı bulunamadı: {workflow_id}")

        old_state = wf.current_state
        wf.previous_state = old_state
        wf.current_state = target_state
        wf.updated_at = datetime.utcnow()

        if target_state == WorkflowState.COMPLETED.value:
            wf.completed_at = datetime.utcnow()
        elif target_state == WorkflowState.FAILED.value:
            wf.failure_reason = failure_reason or reason

        # Adım geçmişine ekle
        history = list(wf.step_history or [])
        history.append({
            "from_state": old_state,
            "to_state": target_state,
            "timestamp": datetime.utcnow().isoformat(),
            "reason": reason or "Durum geçişi gerçekleştirildi.",
            "actor": actor
        })
        wf.step_history = history

        # DocumentRecord durumunu senkronize et
        doc = self.db.query(DocumentRecord).filter(DocumentRecord.id == wf.document_id).first()
        if doc:
            doc.current_workflow_state = target_state
            if target_state == WorkflowState.NEEDS_HUMAN_REVIEW.value:
                doc.needs_human_review = True

        self.log_audit_event(
            event_type="STATE_CHANGED",
            document_id=wf.document_id,
            correlation_id=wf.workflow_id,
            actor=actor,
            details={"from_state": old_state, "to_state": target_state, "reason": reason}
        )

        self.db.commit()
        self.db.refresh(wf)
        return wf

    def save_analysis(
        self,
        document_id: int,
        analysis: DocumentAnalysis
    ) -> AnalysisRecord:
        """Agent 1 analiz çıktısını yapılandırılmış olarak veritabanına kaydeder."""
        # Pydantic modellerini JSON uyumlu sözlüklere dönüştür
        entities_data = [e.model_dump() if hasattr(e, 'model_dump') else dict(e) for e in analysis.extracted_entities]
        missing_data = [m.model_dump() if hasattr(m, 'model_dump') else dict(m) for m in analysis.missing_information]
        rules_data = [r.model_dump() if hasattr(r, 'model_dump') else dict(r) for r in analysis.applicable_rules]
        sources_data = [s.model_dump() if hasattr(s, 'model_dump') else dict(s) for s in analysis.sources]

        rec = AnalysisRecord(
            document_id=document_id,
            document_type=analysis.document_type.value if hasattr(analysis.document_type, 'value') else str(analysis.document_type),
            document_type_confidence=analysis.document_type_confidence,
            confidence_tier=analysis.confidence,
            subject=analysis.subject,
            summary=analysis.summary,
            sender=analysis.sender,
            sender_tier=analysis.sender_tier,
            recipient=analysis.recipient,
            recipient_tier=analysis.recipient_tier,
            extracted_entities=entities_data,
            missing_information=missing_data,
            detected_actions=analysis.detected_actions,
            applicable_rules=rules_data,
            sources=sources_data,
            recommended_department=analysis.recommended_department,
            urgency=analysis.urgency,
            is_grounded=analysis.is_grounded,
            warnings=analysis.warnings
        )
        self.db.add(rec)

        # DocumentRecord özet bilgilerini güncelle
        doc = self.db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
        if doc:
            doc.document_type = rec.document_type
            doc.classification_confidence = rec.document_type_confidence
            doc.subject = rec.subject or doc.subject
            doc.sender = rec.sender or doc.sender
            doc.recipient = rec.recipient or doc.recipient
            doc.urgency = rec.urgency

        self.log_audit_event(
            event_type="ANALYSIS_COMPLETED",
            document_id=document_id,
            correlation_id=doc.correlation_id if doc else None,
            actor="agent:1",
            details={
                "document_type": rec.document_type,
                "confidence": rec.document_type_confidence,
                "is_grounded": rec.is_grounded
            }
        )

        self.db.commit()
        self.db.refresh(rec)
        return rec

    def save_draft(
        self,
        document_id: int,
        draft: DraftResult,
        status: str = "DRAFT"
    ) -> DraftRecord:
        """Agent 2 taslak çıktısını veritabanına kaydeder."""
        routing_data = draft.routing_recommendation.model_dump() if draft.routing_recommendation and hasattr(draft.routing_recommendation, 'model_dump') else None
        applied_rules_data = [r.model_dump() if hasattr(r, 'model_dump') else dict(r) for r in draft.applied_rules]

        rec = DraftRecord(
            document_id=document_id,
            draft_type=draft.draft_type,
            sender=draft.sender or "Valilik",
            recipient=draft.recipient or "İlgili Makam",
            recipient_department=draft.recipient_department,
            subject=draft.subject or "Konu Belirtilmemiş",
            body=draft.body,
            closing_phrase=draft.closing_phrase or "Arz ederim.",
            signatory_title=draft.signatory_title,
            references=draft.references,
            attachments=draft.attachments,
            distribution=draft.distribution,
            routing_recommendation=routing_data,
            applied_rules=applied_rules_data,
            validation_errors=draft.validation_errors,
            validation_warnings=draft.validation_warnings,
            is_valid=draft.is_valid,
            is_grounded=draft.is_grounded,
            confidence=draft.confidence,
            status=status
        )
        self.db.add(rec)

        self.log_audit_event(
            event_type="DRAFT_CREATED",
            document_id=document_id,
            actor="agent:2",
            details={
                "draft_type": rec.draft_type,
                "closing_phrase": rec.closing_phrase,
                "is_valid": rec.is_valid
            }
        )

        self.db.commit()
        self.db.refresh(rec)
        return rec

    def save_execution_traces(
        self,
        document_id: Optional[int],
        correlation_id: str,
        traces: List[AgentExecutionTrace]
    ) -> List[AgentExecutionRecord]:
        """Ajan çalışma metriklerini kaydeder."""
        records = []
        for trace in traces:
            rec = AgentExecutionRecord(
                document_id=document_id,
                correlation_id=correlation_id,
                agent_name=trace.agent_name,
                status=trace.status,
                duration_ms=trace.duration_ms,
                confidence=trace.confidence,
                warnings=trace.warnings,
                timestamp=datetime.utcnow()
            )
            self.db.add(rec)
            records.append(rec)
        self.db.commit()
        return records

    def log_audit_event(
        self,
        event_type: str,
        document_id: Optional[int] = None,
        correlation_id: Optional[str] = None,
        actor: str = "system",
        details: Optional[dict[str, Any]] = None
    ) -> AuditLog:
        """Değiştirilemez denetim izi kaydı oluşturur."""
        log = AuditLog(
            document_id=document_id,
            correlation_id=correlation_id,
            event_type=event_type,
            actor=actor,
            details=details or {},
            created_at=datetime.utcnow()
        )
        self.db.add(log)
        self.db.flush()
        return log

    def create_human_review_task(
        self,
        document_id: int,
        reason: str,
        severity: str = "medium",
        workflow_instance_id: Optional[int] = None
    ) -> HumanReviewTask:
        """Memur inceleme görevi oluşturur ve evrakı işaretler."""
        task = HumanReviewTask(
            document_id=document_id,
            workflow_instance_id=workflow_instance_id,
            reason=reason,
            severity=severity,
            status="OPEN"
        )
        self.db.add(task)

        doc = self.db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
        if doc:
            doc.needs_human_review = True

        self.log_audit_event(
            event_type="HUMAN_REVIEW_REQUIRED",
            document_id=document_id,
            actor="system",
            details={"severity": severity, "reason": reason}
        )

        self.db.commit()
        self.db.refresh(task)
        return task

    def create_attachment(
        self,
        document_id: int,
        filename: str,
        content_type: str,
        file_size_bytes: int,
        checksum_sha256: str,
        storage_path: str,
        page_count: Optional[int] = None,
        extracted_text: Optional[str] = None,
        ocr_status: str = "NONE",
        classification_metadata: Optional[dict[str, Any]] = None
    ) -> AttachmentRecord:
        """Evraka bağlı ek dosya kaydı oluşturur."""
        att = AttachmentRecord(
            document_id=document_id,
            filename=filename,
            content_type=content_type,
            file_size_bytes=file_size_bytes,
            checksum_sha256=checksum_sha256,
            storage_path=storage_path,
            page_count=page_count,
            extracted_text=extracted_text,
            ocr_status=ocr_status,
            classification_metadata=classification_metadata or {}
        )
        self.db.add(att)
        self.db.commit()
        self.db.refresh(att)
        return att

    def get_document(self, document_id: int) -> Optional[DocumentRecord]:
        """Evrak ana kaydını getirir."""
        return self.db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()

    def get_document_by_correlation_id(self, correlation_id: str) -> Optional[DocumentRecord]:
        """Korelasyon kimliğine göre evrak ana kaydını getirir."""
        return self.db.query(DocumentRecord).filter(DocumentRecord.correlation_id == correlation_id).first()

    def get_audit_history(self, document_id: Optional[int] = None, correlation_id: Optional[str] = None) -> List[AuditLog]:
        """Evrak veya korelasyon kimliğine ait denetim loglarını kronolojik sırada getirir."""
        query = self.db.query(AuditLog)
        if document_id is not None:
            query = query.filter(AuditLog.document_id == document_id)
        if correlation_id is not None:
            query = query.filter(AuditLog.correlation_id == correlation_id)
        return query.order_by(AuditLog.created_at.asc()).all()

    def get_open_tasks(self) -> List[HumanReviewTask]:
        """Bekleyen tüm memur inceleme görevlerini listeler."""
        return self.db.query(HumanReviewTask).filter(HumanReviewTask.status == "OPEN").order_by(desc(HumanReviewTask.created_at)).all()
