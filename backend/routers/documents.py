from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.attachment import AttachmentRecord
from backend.models.audit_log import AuditLog
from backend.models.document import Document
from backend.models.document_record import DocumentRecord
from backend.models.workflow import WorkflowInstance
from backend.schemas.document import (
    DocumentCreate,
    DocumentResponse,
    DocumentUpdate,
)
from backend.schemas.draft import ProcessResponse
from backend.schemas.extraction import DocumentUploadResponse, ProcessIngestedRequest
from backend.schemas.tasks import DocumentListItem
from backend.services.document_ingestion_service import DocumentIngestionService
from backend.services.masking_service import MaskingService
from backend.services.persistence_service import PersistenceService
from backend.services.storage_service import StorageError

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"]
)


# =============================================================================
# FAZ 4.2: ÇOK MODLU EVRAK YÜKLEME VE İŞLEME ENDPOINT'LERİ
# =============================================================================

@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Çok modlu evrak yükleme (PDF, Görsel, Metin).
    Dosyayı izole depoya kaydeder, metin çıkarımı ve gerekirse OCR uygular.
    """
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Yüklenen dosya boş olamaz.")

        ingestion_svc = DocumentIngestionService()
        doc_rec, att_rec, extraction = ingestion_svc.ingest_file(
            db=db,
            file_bytes=content,
            filename=file.filename or "unnamed_document.dat",
            source="upload"
        )

        return DocumentUploadResponse(
            document_id=doc_rec.id,
            attachment_id=att_rec.id,
            correlation_id=doc_rec.correlation_id,
            filename=att_rec.filename,
            file_type=att_rec.content_type,
            file_size=att_rec.file_size_bytes,
            status=doc_rec.current_workflow_state,
            extraction=extraction,
            workflow_state=doc_rec.current_workflow_state,
            needs_human_review=doc_rec.needs_human_review
        )
    except StorageError as se:
        raise HTTPException(status_code=400, detail=str(se))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Evrak yükleme hatası: {str(e)}")


@router.post("/{document_id}/process", response_model=ProcessResponse)
async def process_document(
    document_id: int,
    req: Optional[ProcessIngestedRequest] = None,
    db: Session = Depends(get_db)
):
    """
    Yüklenmiş ve metni çıkarılmış evrakı 3 ajanlı iş akışına (Orchestrator) gönderir.
    """
    ingestion_svc = DocumentIngestionService()
    try:
        sender_ctx = req.sender_context if req else None
        result = await ingestion_svc.process_ingested_document(
            db=db,
            document_id=document_id,
            sender_context=sender_ctx
        )
        return result
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Evrak işleme hatası: {str(e)}")


# =============================================================================
# FAZ 4.3: EVRAK YÖNETİMİ, LİSTELEME, EK VE DENETİM İZİ API'LERİ
# =============================================================================

@router.get("/", response_model=List[DocumentListItem])
def list_documents(
    status: Optional[str] = Query(None, description="Evrak durumu (ACTIVE, ARCHIVED, APPROVED, REJECTED)"),
    workflow_state: Optional[str] = Query(None, description="İş akışı durumu (RECEIVED, COMPLETED, NEEDS_HUMAN_REVIEW)"),
    document_type: Optional[str] = Query(None, description="Evrak türü filtresi"),
    needs_human_review: Optional[bool] = Query(None, description="İnsan incelemesi gerekiyor mu filtresi"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Filtrelere göre evrak kayıtlarını listeler (Frontend-ready)."""
    query = db.query(DocumentRecord)

    if status:
        query = query.filter(DocumentRecord.status == status.upper())
    if workflow_state:
        query = query.filter(DocumentRecord.current_workflow_state == workflow_state.upper())
    if document_type:
        query = query.filter(DocumentRecord.document_type == document_type.upper())
    if needs_human_review is not None:
        query = query.filter(DocumentRecord.needs_human_review == needs_human_review)

    docs = query.order_by(desc(DocumentRecord.created_at)).offset(skip).limit(limit).all()

    return [
        DocumentListItem(
            id=d.id,
            correlation_id=d.correlation_id,
            document_number=d.document_number,
            document_type=d.document_type,
            source=d.source,
            subject=MaskingService.mask_pii(d.subject) if d.subject else None,
            sender=MaskingService.mask_pii(d.sender) if d.sender else None,
            recipient=d.recipient,
            current_workflow_state=d.current_workflow_state,
            status=d.status,
            needs_human_review=d.needs_human_review,
            classification_confidence=d.classification_confidence,
            created_at=d.created_at.isoformat(),
            attachment_count=len(d.attachments)
        )
        for d in docs
    ]


@router.get("/{document_id}")
def get_document_detail(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Evrak detayını, ilişkili analiz, taslak ve ekleri ile birlikte getirir (KVKK maskeli)."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if not doc:
        # Geriye dönük legacy kontrol
        legacy_doc = db.query(Document).filter(Document.id == document_id).first()
        if legacy_doc:
            return legacy_doc
        raise HTTPException(status_code=404, detail="Belge bulunamadı.")

    return {
        "id": doc.id,
        "correlation_id": doc.correlation_id,
        "document_number": doc.document_number,
        "document_type": doc.document_type,
        "source": doc.source,
        "subject": MaskingService.mask_pii(doc.subject),
        "sender": MaskingService.mask_pii(doc.sender),
        "recipient": doc.recipient,
        "sanitized_text": MaskingService.mask_pii(doc.sanitized_text),
        "current_workflow_state": doc.current_workflow_state,
        "status": doc.status,
        "needs_human_review": doc.needs_human_review,
        "classification_confidence": doc.classification_confidence,
        "created_at": doc.created_at.isoformat(),
        "attachments": [
            {
                "id": a.id,
                "filename": a.filename,
                "content_type": a.content_type,
                "file_size_bytes": a.file_size_bytes,
                "checksum_sha256": a.checksum_sha256,
                "ocr_status": a.ocr_status,
                "page_count": a.page_count
            }
            for a in doc.attachments
        ]
    }


@router.get("/{document_id}/attachments")
def get_document_attachments(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Evraka ait ek dosyaları ve metaverilerini listeler."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Belge bulunamadı.")

    return [
        {
            "id": a.id,
            "document_id": a.document_id,
            "filename": a.filename,
            "content_type": a.content_type,
            "file_size_bytes": a.file_size_bytes,
            "checksum_sha256": a.checksum_sha256,
            "ocr_status": a.ocr_status,
            "page_count": a.page_count,
            "uploaded_at": a.uploaded_at.isoformat()
        }
        for a in doc.attachments
    ]


@router.get("/{document_id}/workflow")
def get_document_workflow(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Evrakın iş akışı adımlarını ve geçmiş durum geçişlerini listeler."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Belge bulunamadı.")

    workflows = db.query(WorkflowInstance).filter(WorkflowInstance.document_id == document_id).order_by(desc(WorkflowInstance.started_at)).all()
    return [
        {
            "workflow_id": wf.workflow_id,
            "current_state": wf.current_state,
            "previous_state": wf.previous_state,
            "started_at": wf.started_at.isoformat(),
            "completed_at": wf.completed_at.isoformat() if wf.completed_at else None,
            "failure_reason": wf.failure_reason,
            "step_history": wf.step_history
        }
        for wf in workflows
    ]


@router.get("/{document_id}/audit")
def get_document_audit_trail(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Evrakın oluşturulmasından itibaren tüm denetim izini kronolojik olarak döndürür."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Belge bulunamadı.")

    audit_logs = db.query(AuditLog).filter(AuditLog.document_id == document_id).order_by(AuditLog.created_at.asc()).all()
    return [
        {
            "id": log.id,
            "event_type": log.event_type,
            "actor": log.actor,
            "details": MaskingService.mask_data(log.details),
            "created_at": log.created_at.isoformat()
        }
        for log in audit_logs
    ]


@router.delete("/{document_id}")
def archive_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """
    Güvenli Arşivleme (Soft-Delete):
    Denetim kayıtlarını yok etmeden evrak durumunu ARCHIVED olarak günceller.
    """
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == document_id).first()
    if doc:
        doc.status = "ARCHIVED"
        persistence = PersistenceService(db)
        persistence.log_audit_event(
            event_type="DOCUMENT_ARCHIVED",
            document_id=doc.id,
            actor="system",
            details={"action": "soft_delete", "new_status": "ARCHIVED"}
        )
        db.commit()
        return {"message": "Belge başarıyla arşivlendi.", "status": "ARCHIVED"}

    # Legacy fallback
    legacy_doc = db.query(Document).filter(Document.id == document_id).first()
    if legacy_doc is None:
        raise HTTPException(status_code=404, detail="Belge bulunamadı.")
    db.delete(legacy_doc)
    db.commit()
    return {"message": "Belge başarıyla silindi."}


# =============================================================================
# FAZ 1 GERİYE DÖNÜK UYUMLULUK CRUD ENDPOINT'LERİ
# =============================================================================

@router.post("/legacy", response_model=DocumentResponse)
def create_legacy_document(
    document: DocumentCreate,
    db: Session = Depends(get_db)
):
    new_document = Document(
        title=document.title,
        content=document.content
    )
    db.add(new_document)
    db.commit()
    db.refresh(new_document)
    return new_document


@router.put("/{document_id}", response_model=DocumentResponse)
def update_legacy_document(
    document_id: int,
    document_data: DocumentUpdate,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if document is None:
        raise HTTPException(status_code=404, detail="Belge bulunamadı.")
    document.title = document_data.title
    document.content = document_data.content
    document.document_type = document_data.document_type
    document.target_unit = document_data.target_unit
    db.commit()
    db.refresh(document)
    return document