from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas.tasks import (
    DraftEditRequest,
    TaskApproveRequest,
    TaskClaimRequest,
    TaskDetailResponse,
    TaskRejectRequest,
    TaskRevisionRequest,
    TaskSummaryResponse
)
from backend.services.hitl_service import (
    HITLConflictError,
    HITLInvalidStateError,
    HITLService
)

router = APIRouter(
    prefix="/api/v1/tasks",
    tags=["Tasks"]
)

hitl_service = HITLService()


# =============================================================================
# FAZ 4.3: MEMUR HUMAN-IN-THE-LOOP (HITL) GÖREV VE ONAY ENDPOINT'LERİ
# =============================================================================

@router.get("/", response_model=List[TaskSummaryResponse])
def list_tasks(
    status: Optional[str] = Query(None, description="Görev durumu filtresi (PENDING, IN_REVIEW, APPROVED vb.)"),
    severity: Optional[str] = Query(None, description="Öncelik/Önem derecesi (low, medium, high, critical)"),
    document_id: Optional[int] = Query(None, description="İlişkili evrak ID filtresi"),
    assigned_to: Optional[str] = Query(None, description="Atanan memur kimliği"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """Memur inceleme görevlerini listeler."""
    tasks = hitl_service.list_tasks(
        db=db,
        status=status,
        severity=severity,
        document_id=document_id,
        assigned_to=assigned_to,
        skip=skip,
        limit=limit
    )
    return [
        TaskSummaryResponse(
            task_id=t.id,
            document_id=t.document_id,
            status=t.status,
            reason=t.reason,
            severity=t.severity,
            assigned_to=t.assigned_to,
            reviewer_id=t.reviewer_id,
            created_at=t.created_at.isoformat(),
            claimed_at=t.claimed_at.isoformat() if t.claimed_at else None,
            resolved_at=t.resolved_at.isoformat() if t.resolved_at else None
        )
        for t in tasks
    ]


@router.get("/{task_id}", response_model=TaskDetailResponse)
def get_task_detail(
    task_id: int,
    db: Session = Depends(get_db)
):
    """Memur karar arayüzü için görev ve evrak detaylarını getirir (KVKK maskeli)."""
    try:
        detail = hitl_service.get_task_detail(db, task_id)
        return TaskDetailResponse(**detail)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Görev detay hatası: {str(e)}")


@router.post("/{task_id}/claim", response_model=TaskSummaryResponse)
def claim_task(
    task_id: int,
    req: TaskClaimRequest,
    db: Session = Depends(get_db)
):
    """Görevi bir memurun üzerine atar (409 Conflict korumalı)."""
    try:
        task = hitl_service.claim_task(db, task_id, assigned_to=req.assigned_to)
        return TaskSummaryResponse(
            task_id=task.id,
            document_id=task.document_id,
            status=task.status,
            reason=task.reason,
            severity=task.severity,
            assigned_to=task.assigned_to,
            reviewer_id=task.reviewer_id,
            created_at=task.created_at.isoformat(),
            claimed_at=task.claimed_at.isoformat() if task.claimed_at else None,
            resolved_at=task.resolved_at.isoformat() if task.resolved_at else None
        )
    except HITLConflictError as ce:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(ce))
    except HITLInvalidStateError as ie:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ie))
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Görev sahiplenme hatası: {str(e)}")


@router.post("/{task_id}/approve", response_model=TaskSummaryResponse)
def approve_task(
    task_id: int,
    req: TaskApproveRequest,
    db: Session = Depends(get_db)
):
    """Memurun evrakı onaylaması ve iş akışını tamamlaması."""
    try:
        task = hitl_service.approve_task(
            db=db,
            task_id=task_id,
            reviewer_id=req.reviewer_id,
            reviewer_note=req.reviewer_note
        )
        return TaskSummaryResponse(
            task_id=task.id,
            document_id=task.document_id,
            status=task.status,
            reason=task.reason,
            severity=task.severity,
            assigned_to=task.assigned_to,
            reviewer_id=task.reviewer_id,
            created_at=task.created_at.isoformat(),
            claimed_at=task.claimed_at.isoformat() if task.claimed_at else None,
            resolved_at=task.resolved_at.isoformat() if task.resolved_at else None
        )
    except HITLInvalidStateError as ie:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ie))
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Onaylama hatası: {str(e)}")


@router.post("/{task_id}/reject", response_model=TaskSummaryResponse)
def reject_task(
    task_id: int,
    req: TaskRejectRequest,
    db: Session = Depends(get_db)
):
    """Memurun evrakı gerekçe belirterek reddetmesi."""
    try:
        task = hitl_service.reject_task(
            db=db,
            task_id=task_id,
            reviewer_id=req.reviewer_id,
            reason=req.reason
        )
        return TaskSummaryResponse(
            task_id=task.id,
            document_id=task.document_id,
            status=task.status,
            reason=task.reason,
            severity=task.severity,
            assigned_to=task.assigned_to,
            reviewer_id=task.reviewer_id,
            created_at=task.created_at.isoformat(),
            claimed_at=task.claimed_at.isoformat() if task.claimed_at else None,
            resolved_at=task.resolved_at.isoformat() if task.resolved_at else None
        )
    except HITLInvalidStateError as ie:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ie))
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ret hatası: {str(e)}")


@router.post("/{task_id}/request-revision", response_model=TaskSummaryResponse)
def request_revision(
    task_id: int,
    req: TaskRevisionRequest,
    db: Session = Depends(get_db)
):
    """Memurun taslak veya analiz için düzeltme / revizyon talep etmesi."""
    try:
        task = hitl_service.request_revision(
            db=db,
            task_id=task_id,
            reviewer_id=req.reviewer_id,
            note=req.note,
            requested_changes=req.requested_changes
        )
        return TaskSummaryResponse(
            task_id=task.id,
            document_id=task.document_id,
            status=task.status,
            reason=task.reason,
            severity=task.severity,
            assigned_to=task.assigned_to,
            reviewer_id=task.reviewer_id,
            created_at=task.created_at.isoformat(),
            claimed_at=task.claimed_at.isoformat() if task.claimed_at else None,
            resolved_at=task.resolved_at.isoformat() if task.resolved_at else None
        )
    except HITLInvalidStateError as ie:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ie))
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Revizyon talebi hatası: {str(e)}")


@router.post("/{task_id}/edit-draft")
def edit_draft(
    task_id: int,
    req: DraftEditRequest,
    db: Session = Depends(get_db)
):
    """
    Memurun taslak alanlarını düzenlemesi ve deterministik kuralları (Hierarchy & Routing) yeniden işletmesi.
    """
    try:
        draft = hitl_service.edit_draft_and_revalidate(
            db=db,
            task_id=task_id,
            edit_req=req
        )
        return {
            "success": True,
            "message": "Taslak başarıyla güncellendi ve mevzuat kuralları ile yeniden doğrulandı.",
            "draft_id": draft.id,
            "subject": draft.subject,
            "closing_phrase": draft.closing_phrase,
            "recipient": draft.recipient,
            "updated_at": draft.updated_at.isoformat() if draft.updated_at else None
        }
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Taslak düzenleme hatası: {str(e)}")
