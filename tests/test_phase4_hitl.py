import io
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.main import app
from backend.database import SessionLocal, init_db
from backend.models import (
    AnalysisRecord,
    AuditLog,
    DocumentRecord,
    DraftRecord,
    HumanReviewTask,
    WorkflowInstance
)
from backend.schemas.draft import WorkflowState
from backend.schemas.tasks import DraftEditRequest
from backend.services.hitl_service import HITLService
from backend.services.persistence_service import PersistenceService

client = TestClient(app)


@pytest.fixture
def db():
    init_db()
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def create_sample_task_with_context(
    db: Session,
    raw_text: str = "Tarih: 12.05.2026. TCKN: 12345678901, Tel: 05321234567, E-posta: ahmet.yilmaz@kamu.gov.tr. Ankara Valiliği'ne asfalt talebi.",
    sender: str = "Valilik",
    recipient: str = "T.C. Cumhurbaşkanlığı",
    reason: str = "Eksik muhatap bilgisi veya düşük güvenilirlik derecesi.",
    severity: str = "high",
    initial_status: str = "PENDING"
) -> tuple[DocumentRecord, HumanReviewTask]:
    persistence = PersistenceService(db)
    doc = persistence.create_document(
        raw_text=raw_text,
        source="upload",
        document_type="OFFICIAL_LETTER",
        subject="Asfaltlama ve Yol Bakımı Talebi",
        sender=sender,
        recipient=recipient
    )

    wf = persistence.create_workflow_instance(
        document_id=doc.id,
        workflow_id=f"WF-{doc.correlation_id}",
        initial_state=WorkflowState.NEEDS_HUMAN_REVIEW.value
    )

    # Analiz kaydı
    analysis = AnalysisRecord(
        document_id=doc.id,
        document_type="OFFICIAL_LETTER",
        confidence_tier="medium",
        subject=doc.subject,
        summary="Yol bakım onarım başvurusu.",
        sender=sender,
        recipient=recipient,
        extracted_entities={"tckn": "12345678901", "tel": "05321234567"},
        missing_information=["Başvuru no eksik"],
        recommended_department="Fen İşleri Dairesi Başkanlığı",
        is_grounded=True,
        warnings=[]
    )
    db.add(analysis)

    # Taslak kaydı
    draft = DraftRecord(
        document_id=doc.id,
        draft_type="OFFICIAL_LETTER",
        sender=sender,
        recipient=recipient,
        subject=doc.subject,
        body="Valiliğimiz sorumluluk alanındaki yol bakım ve asfaltlama çalışmalarının yürütülmesi hususunu arz ederim.",
        closing_phrase="Arz ederim.",
        routing_recommendation={"department": "Fen İşleri Dairesi Başkanlığı", "confidence": 0.95},
        is_valid=True,
        confidence="high"
    )
    db.add(draft)

    task = HumanReviewTask(
        document_id=doc.id,
        workflow_instance_id=wf.id,
        reason=reason,
        severity=severity,
        status=initial_status
    )
    db.add(task)
    doc.needs_human_review = True
    db.commit()
    db.refresh(task)
    db.refresh(doc)
    return doc, task


# =============================================================================
# FAZ 4.3 HUMAN-IN-THE-LOOP STATE MACHINE & GÖREV TESTLERİ
# =============================================================================

def test_hitl_task_listing_and_filtering(db):
    """Görev listeleme ve durum/öncelik filtrelerinin doğrulanması."""
    _, task1 = create_sample_task_with_context(db, reason="Görev 1", severity="high", initial_status="PENDING")
    _, task2 = create_sample_task_with_context(db, reason="Görev 2", severity="low", initial_status="IN_REVIEW")

    # Tüm açık görevler
    resp = client.get("/api/v1/tasks?status=PENDING")
    assert resp.status_code == 200
    data = resp.json()
    assert any(t["task_id"] == task1.id for t in data)

    # Severity filtresi
    resp_sev = client.get("/api/v1/tasks?severity=high")
    assert resp_sev.status_code == 200
    data_sev = resp_sev.json()
    assert all(t["severity"] == "high" for t in data_sev)


def test_hitl_task_detail_with_kvkk_masking(db):
    """Görev detayında TCKN, telefon ve e-postanın KVKK gereği maskelenmesi."""
    raw_text = "Vatandaş Ahmet Yılmaz, TCKN: 12345678901, Tel: 05321234567, E-posta: ahmet.yilmaz@kamu.gov.tr başvurusudur."
    doc, task = create_sample_task_with_context(db, raw_text=raw_text)

    resp = client.get(f"/api/v1/tasks/{task.id}")
    assert resp.status_code == 200
    data = resp.json()

    assert data["task_id"] == task.id
    assert data["document"]["id"] == doc.id
    
    # KVKK Maskeleme Kontrolleri
    doc_text = data["document"]["sanitized_text"]
    assert "12345678901" not in doc_text
    assert "123******01" in doc_text
    assert "05321234567" not in doc_text
    assert "0532*****67" in doc_text
    assert "ahmet.yilmaz@kamu.gov.tr" not in doc_text
    assert "@kamu.gov.tr" in doc_text


def test_hitl_task_claim_success(db):
    """PENDING durumundaki görevin bir memur tarafından sahiplenilmesi (IN_REVIEW)."""
    _, task = create_sample_task_with_context(db, initial_status="PENDING")

    claim_resp = client.post(
        f"/api/v1/tasks/{task.id}/claim",
        json={"assigned_to": "Memur_Ali"}
    )
    assert claim_resp.status_code == 200
    data = claim_resp.json()
    assert data["status"] == "IN_REVIEW"
    assert data["assigned_to"] == "Memur_Ali"
    assert data["claimed_at"] is not None

    # Audit log doğrulaması
    db.expire_all()
    logs = db.query(AuditLog).filter(AuditLog.document_id == task.document_id).all()
    assert any(l.event_type == "TASK_CLAIMED" and l.actor == "Memur_Ali" for l in logs)


def test_hitl_task_double_claim_conflict(db):
    """Zaten başka bir memur tarafından alınmış görevin 409 Conflict vermesi."""
    _, task = create_sample_task_with_context(db, initial_status="PENDING")

    # 1. Memur görevi sahiplenir
    resp1 = client.post(f"/api/v1/tasks/{task.id}/claim", json={"assigned_to": "Memur_Ali"})
    assert resp1.status_code == 200

    # 2. Memur aynı görevi almaya çalışır -> 409 CONFLICT
    resp2 = client.post(f"/api/v1/tasks/{task.id}/claim", json={"assigned_to": "Memur_Veli"})
    assert resp2.status_code == 409
    assert "başka bir memur" in resp2.json()["detail"]


def test_hitl_task_approve_success(db):
    """İncelemedeki görevin onaylanarak iş akışının COMPLETED yapılması."""
    doc, task = create_sample_task_with_context(db, initial_status="PENDING")

    # Sahiplen
    client.post(f"/api/v1/tasks/{task.id}/claim", json={"assigned_to": "Memur_Ali"})

    # Onayla
    app_resp = client.post(
        f"/api/v1/tasks/{task.id}/approve",
        json={"reviewer_id": "Memur_Ali", "reviewer_note": "Evrak mevzuata uygun bulunmuştur."}
    )
    assert app_resp.status_code == 200
    data = app_resp.json()
    assert data["status"] == "APPROVED"
    assert data["reviewer_id"] == "Memur_Ali"
    assert data["resolved_at"] is not None

    # Doküman ve Workflow State Doğrulaması
    db.expire_all()
    reloaded_doc = db.query(DocumentRecord).filter(DocumentRecord.id == doc.id).first()
    assert reloaded_doc.needs_human_review is False
    assert reloaded_doc.status == "APPROVED"
    assert reloaded_doc.current_workflow_state == WorkflowState.COMPLETED.value

    # Audit log doğrulaması
    logs = db.query(AuditLog).filter(AuditLog.document_id == doc.id).all()
    event_types = [l.event_type for l in logs]
    assert "TASK_APPROVED" in event_types
    assert "WORKFLOW_RESUMED" in event_types


def test_hitl_task_double_approve_or_invalid_transition_rejected(db):
    """PENDING durumundaki (claim edilmemiş) görevin doğrudan onaylanamaması (400 Bad Request)."""
    _, task = create_sample_task_with_context(db, initial_status="PENDING")

    # Claim edilmeden doğrudan onayla
    resp = client.post(
        f"/api/v1/tasks/{task.id}/approve",
        json={"reviewer_id": "Memur_Ali", "reviewer_note": "Erken onay"}
    )
    assert resp.status_code == 400
    assert "IN_REVIEW" in resp.json()["detail"]


def test_hitl_task_reject_success(db):
    """Görevin gerekçe belirtilerek reddedilmesi ve FAILED durumuna geçmesi."""
    doc, task = create_sample_task_with_context(db, initial_status="PENDING")
    client.post(f"/api/v1/tasks/{task.id}/claim", json={"assigned_to": "Memur_Ali"})

    # Reddet
    rej_resp = client.post(
        f"/api/v1/tasks/{task.id}/reject",
        json={"reviewer_id": "Memur_Ali", "reason": "Muhatap birim yetki alanında değildir."}
    )
    assert rej_resp.status_code == 200
    data = rej_resp.json()
    assert data["status"] == "REJECTED"

    db.expire_all()
    reloaded_doc = db.query(DocumentRecord).filter(DocumentRecord.id == doc.id).first()
    assert reloaded_doc.status == "REJECTED"
    assert reloaded_doc.current_workflow_state == WorkflowState.FAILED.value


def test_hitl_task_reject_without_reason_rejected(db):
    """Gerekçe olmadan ret işleminin engellenmesi."""
    _, task = create_sample_task_with_context(db, initial_status="PENDING")
    client.post(f"/api/v1/tasks/{task.id}/claim", json={"assigned_to": "Memur_Ali"})

    # Boş gerekçe ile dene
    resp = client.post(
        f"/api/v1/tasks/{task.id}/reject",
        json={"reviewer_id": "Memur_Ali", "reason": "   "}
    )
    assert resp.status_code in [400, 422]


def test_hitl_task_request_revision(db):
    """Görevin revizyon talebiyle DRAFTING aşamasına geri gönderilmesi."""
    doc, task = create_sample_task_with_context(db, initial_status="PENDING")
    client.post(f"/api/v1/tasks/{task.id}/claim", json={"assigned_to": "Memur_Ali"})

    rev_resp = client.post(
        f"/api/v1/tasks/{task.id}/request-revision",
        json={
            "reviewer_id": "Memur_Ali",
            "note": "İlgi tutulan yazı sayısı eksik, lütfen ekleyiniz.",
            "requested_changes": {"references": "E-98765432"}
        }
    )
    assert rev_resp.status_code == 200
    assert rev_resp.json()["status"] == "REVISION_REQUESTED"

    db.expire_all()
    reloaded_doc = db.query(DocumentRecord).filter(DocumentRecord.id == doc.id).first()
    assert reloaded_doc.current_workflow_state == WorkflowState.DRAFTING.value


# =============================================================================
# FAZ 4.3 KRİTİK INVARIANT: MEMUR TASLAK DÜZENLEME & DETERMINISTIK REVALIDATION
# =============================================================================

def test_hitl_draft_edit_and_hierarchy_revalidation(db):
    """
    Memur taslağı düzenlese bile hiyerarşi kuralları (Madde 13.1) bypass edilemez.
    Valilikten Cumhurbaşkanlığına yazılan bir yazıda kapanış daima 'Arz ederim.' kalır.
    """
    doc, task = create_sample_task_with_context(
        db,
        sender="Valilik",
        recipient="T.C. Cumhurbaşkanlığı",
        initial_status="PENDING"
    )
    client.post(f"/api/v1/tasks/{task.id}/claim", json={"assigned_to": "Memur_Ali"})

    # Memur taslak gövdesini ve konusunu günceller
    edit_resp = client.post(
        f"/api/v1/tasks/{task.id}/edit-draft",
        json={
            "reviewer_id": "Memur_Ali",
            "subject": "Güncellenmiş İdari Tedbirler Konusu",
            "body": "Gerekli güvenlik ve idari tedbirlerin alınması hususunu rica ederim.",
            "recipient": "T.C. Cumhurbaşkanlığı"
        }
    )
    assert edit_resp.status_code == 200
    data = edit_resp.json()
    assert data["success"] is True
    assert data["subject"] == "Güncellenmiş İdari Tedbirler Konusu"
    # Memur metne 'rica ederim' yazmış olsa dahi HierarchyService asttan üste 'Arz ederim.' kuralını uygular
    assert data["closing_phrase"] == "Arz ederim."

    # Audit log doğrulaması
    db.expire_all()
    logs = db.query(AuditLog).filter(AuditLog.document_id == doc.id).all()
    assert any(l.event_type == "DRAFT_EDITED" and l.actor == "Memur_Ali" for l in logs)
