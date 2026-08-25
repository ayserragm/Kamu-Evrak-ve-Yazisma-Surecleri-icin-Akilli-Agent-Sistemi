import io
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.main import app
from backend.database import SessionLocal, init_db
from backend.models import (
    AttachmentRecord,
    AuditLog,
    DocumentRecord,
    WorkflowInstance
)
from backend.schemas.draft import WorkflowState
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


def create_sample_document_with_attachments(
    db: Session,
    raw_text: str = "Tarih: 20.05.2026. TCKN: 98765432109. İmar durumu hk.",
    doc_type: str = "PETITION",
    wf_state: str = "RECEIVED"
) -> DocumentRecord:
    persistence = PersistenceService(db)
    doc = persistence.create_document(
        raw_text=raw_text,
        document_type=doc_type,
        subject="İmar Durumu ve Parsel Bilgisi",
        sender="Vatandaş Ayşe Yılmaz"
    )
    doc.current_workflow_state = wf_state

    # Ek dosya ekle
    persistence.create_attachment(
        document_id=doc.id,
        filename="tapu_ornegi.pdf",
        content_type="application/pdf",
        file_size_bytes=1024,
        checksum_sha256="abc123sha256hashdummy",
        storage_path="documents/doc_1/att_1/tapu_ornegi.pdf"
    )

    # Workflow oluştur
    persistence.create_workflow_instance(
        document_id=doc.id,
        workflow_id=f"WF-{doc.correlation_id}",
        initial_state=wf_state
    )

    db.commit()
    db.refresh(doc)
    return doc


# =============================================================================
# FAZ 4.3 EVRAK YÖNETİMİ REST API TESTLERİ
# =============================================================================

def test_document_listing_and_filtering(db):
    """Evrak listeleme, sayfalama ve filtreleme endpoint testi."""
    doc1 = create_sample_document_with_attachments(db, doc_type="PETITION", wf_state="RECEIVED")
    doc2 = create_sample_document_with_attachments(db, doc_type="OFFICIAL_LETTER", wf_state="COMPLETED")

    # Tüm evrakları listele
    resp = client.get("/api/v1/documents/")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) >= 2

    # Tür filtresi
    resp_filter = client.get("/api/v1/documents/?document_type=PETITION")
    assert resp_filter.status_code == 200
    petitions = resp_filter.json()
    assert all(d["document_type"] == "PETITION" for d in petitions)


def test_document_detail_with_masking(db):
    """Evrak detayının KVKK maskeli olarak getirilmesi."""
    doc = create_sample_document_with_attachments(
        db,
        raw_text="TCKN: 98765432109, Tel: 05441234567 imar başvurusu."
    )

    resp = client.get(f"/api/v1/documents/{doc.id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == doc.id
    assert "98765432109" not in data["sanitized_text"]
    assert "987******09" in data["sanitized_text"]
    assert "05441234567" not in data["sanitized_text"]
    assert "0544*****67" in data["sanitized_text"]
    assert len(data["attachments"]) >= 1


def test_document_attachments_endpoint(db):
    """GET /api/v1/documents/{document_id}/attachments endpoint testi."""
    doc = create_sample_document_with_attachments(db)

    resp = client.get(f"/api/v1/documents/{doc.id}/attachments")
    assert resp.status_code == 200
    atts = resp.json()
    assert len(atts) == 1
    assert atts[0]["filename"] == "tapu_ornegi.pdf"
    assert atts[0]["checksum_sha256"] == "abc123sha256hashdummy"


def test_document_workflow_endpoint(db):
    """GET /api/v1/documents/{document_id}/workflow endpoint testi."""
    doc = create_sample_document_with_attachments(db)

    resp = client.get(f"/api/v1/documents/{doc.id}/workflow")
    assert resp.status_code == 200
    wfs = resp.json()
    assert len(wfs) >= 1
    assert wfs[0]["workflow_id"].startswith("WF-")


def test_document_audit_trail_endpoint(db):
    """GET /api/v1/documents/{document_id}/audit endpoint testi."""
    doc = create_sample_document_with_attachments(db)

    resp = client.get(f"/api/v1/documents/{doc.id}/audit")
    assert resp.status_code == 200
    logs = resp.json()
    assert len(logs) >= 1
    assert any(l["event_type"] == "DOCUMENT_RECEIVED" for l in logs)


def test_document_soft_delete_archive(db):
    """DELETE /api/v1/documents/{document_id} soft-archive testi."""
    doc = create_sample_document_with_attachments(db)

    del_resp = client.delete(f"/api/v1/documents/{doc.id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] == "ARCHIVED"

    # Veritabanında kaydın silinmediği, durumunun ARCHIVED yapıldığı doğrulanır
    db.expire_all()
    reloaded_doc = db.query(DocumentRecord).filter(DocumentRecord.id == doc.id).first()
    assert reloaded_doc is not None
    assert reloaded_doc.status == "ARCHIVED"

    # Audit log doğrulaması
    audit_logs = db.query(AuditLog).filter(AuditLog.document_id == doc.id).all()
    assert any(l.event_type == "DOCUMENT_ARCHIVED" for l in audit_logs)


def test_document_not_found_returns_404():
    """Var olmayan evrak ID sorgulandığında 404 dönmesi."""
    resp = client.get("/api/v1/documents/9999999")
    assert resp.status_code == 404
    assert "bulunamadı" in resp.json()["detail"].lower()
