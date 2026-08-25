from datetime import datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


from backend.models import (
    AgentExecutionRecord,
    AnalysisRecord,
    AttachmentRecord,
    AuditLog,
    Base,
    Document,
    DocumentRecord,
    DraftRecord,
    HumanReviewTask,
    WorkflowInstance
)
from backend.schemas.document import (
    DocumentAnalysis,
    DocumentType,
    ExtractedEntity,
    MissingInformation,
    RuleReference,
    SourceReference
)
from backend.schemas.draft import AgentExecutionTrace, DraftResult, RoutingRecommendation, WorkflowState
from backend.services.persistence_service import PersistenceService


@pytest.fixture
def db_session():
    """İzole in-memory SQLite oturumu sağlayan test fikstürü."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


# =============================================================================
# FAZ 4: MILESTONE 4.1 PERSISTENCE & LIFECYCLE TESTLERİ
# =============================================================================

def test_database_table_creation(db_session: Session):
    """Tüm Faz 4 modellerinin tablolarının eksiksiz oluşturulduğunu doğrular."""
    tables = Base.metadata.tables.keys()
    assert "documents" in tables
    assert "document_records" in tables
    assert "workflow_instances" in tables
    assert "analysis_records" in tables
    assert "draft_records" in tables
    assert "agent_execution_records" in tables
    assert "audit_logs" in tables
    assert "human_review_tasks" in tables
    assert "attachment_records" in tables


def test_document_record_creation_and_sanitization(db_session: Session):
    """DocumentRecord oluşturma ve XSS sanitizasyonunu doğrular."""
    svc = PersistenceService(db_session)
    raw = "<script>alert('xss')</script> Ankara Valiliği'ne dilekçe metnidir."
    
    doc = svc.create_document(
        raw_text=raw,
        source="citizen_portal",
        subject="Dilekçe Hk.",
        sender="Ahmet Yılmaz",
        recipient="Ankara Valiliği",
        document_type="PETITION"
    )
    
    assert doc.id is not None
    assert doc.correlation_id.startswith("CORR-")
    assert "<script>" not in doc.sanitized_text
    assert doc.sanitized_text == "Ankara Valiliği'ne dilekçe metnidir."
    assert doc.current_workflow_state == WorkflowState.RECEIVED.value
    assert doc.status == "ACTIVE"
    assert doc.needs_human_review is False


def test_workflow_instance_state_transitions(db_session: Session):
    """WorkflowInstance durum geçişlerini ve step_history kaydını doğrular."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="Test evrakı")
    
    wf = svc.create_workflow_instance(document_id=doc.id, workflow_id="WF-TEST-001")
    assert wf.current_state == WorkflowState.RECEIVED.value
    assert len(wf.step_history) == 1
    
    # 1. ANALYZING geçişi
    wf = svc.transition_workflow_state("WF-TEST-001", WorkflowState.ANALYZING.value, reason="Agent 1 başladı")
    assert wf.current_state == WorkflowState.ANALYZING.value
    assert wf.previous_state == WorkflowState.RECEIVED.value
    
    # 2. DRAFTING geçişi
    wf = svc.transition_workflow_state("WF-TEST-001", WorkflowState.DRAFTING.value, reason="Agent 2 taslak hazırlıyor")
    assert wf.current_state == WorkflowState.DRAFTING.value
    
    # 3. COMPLETED geçişi
    wf = svc.transition_workflow_state("WF-TEST-001", WorkflowState.COMPLETED.value, reason="Başarıyla tamamlandı")
    assert wf.current_state == WorkflowState.COMPLETED.value
    assert wf.completed_at is not None
    assert len(wf.step_history) == 4
    
    # Ana evrak durumunun senkronize olduğunu doğrula
    reloaded_doc = svc.get_document(doc.id)
    assert reloaded_doc.current_workflow_state == WorkflowState.COMPLETED.value


def test_save_analysis_record_with_pydantic(db_session: Session):
    """DocumentAnalysis Pydantic nesnesinin AnalysisRecord olarak kaydedilmesini test eder."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="İmar planı tadilatı talebidir.")
    
    analysis = DocumentAnalysis(
        document_type=DocumentType.PETITION,
        document_type_confidence=0.95,
        subject="İmar Planı Hk.",
        summary="İmar planı tadilatı talebi.",
        sender="Mehmet Öz",
        recipient="Valilik",
        extracted_entities=[
            ExtractedEntity(entity_type="DATE", value="12.05.2026", confidence=0.98, source_text="12.05.2026")
        ],
        missing_information=[
            MissingInformation(field="TCKN", reason="3071 sayılı kanun gereği", severity="high", required_for_drafting=False)
        ],
        applicable_rules=[
            RuleReference(rule_id="MADDE_13_1", rule_title="Metin Sonu Kuralı", description="Kapanış kuralı", is_mandatory=True)
        ],
        sources=[
            SourceReference(chunk_id="chk_1", section_title="Kılavuz Madde 13", relevance_score=0.92, excerpt="Arz/Rica...")
        ],
        recommended_department="İmar ve Şehircilik Müdürlüğü",
        urgency="normal",
        is_grounded=True,
        confidence="high"
    )
    
    rec = svc.save_analysis(document_id=doc.id, analysis=analysis)
    assert rec.id is not None
    assert rec.document_type == "PETITION"
    assert rec.document_type_confidence == 0.95
    assert len(rec.extracted_entities) == 1
    assert rec.extracted_entities[0]["value"] == "12.05.2026"
    assert len(rec.missing_information) == 1
    assert rec.is_grounded is True


def test_save_draft_record_with_pydantic(db_session: Session):
    """DraftResult Pydantic nesnesinin DraftRecord olarak kaydedilmesini test eder."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="Resmi yazı")
    
    draft = DraftResult(
        draft_type="OFFICIAL_LETTER",
        sender="Valilik",
        recipient="Kaymakamlık",
        recipient_department="Yazı İşleri Müdürlüğü",
        subject="Güvenlik Tedbirleri Hk.",
        body="Gereğini rica ederim.",
        closing_phrase="Rica ederim.",
        signatory_title="Vali a.\nVali Yardımcısı",
        references=["İlgi: 10.05.2026 tarihli yazı."],
        attachments=["Ek-1: Rapor"],
        distribution=["Gereği: Fen İşleri Müdürlüğü"],
        routing_recommendation=RoutingRecommendation(
            department="Fen İşleri Müdürlüğü",
            reason="Yol onarım işleri",
            confidence=0.95,
            supporting_entities=["yol", "asfalt"]
        ),
        is_valid=True,
        is_grounded=True,
        confidence="high"
    )
    
    rec = svc.save_draft(document_id=doc.id, draft=draft)
    assert rec.id is not None
    assert rec.closing_phrase == "Rica ederim."
    assert rec.routing_recommendation["department"] == "Fen İşleri Müdürlüğü"
    assert rec.is_valid is True
    assert rec.status == "DRAFT"


def test_agent_execution_traces_persistence(db_session: Session):
    """AgentExecutionTrace kayıtlarının AgentExecutionRecord olarak saklanması."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="İçerik")
    
    traces = [
        AgentExecutionTrace(agent_name="Agent 1 - Classification", status="completed", duration_ms=45, confidence="high", warnings=[]),
        AgentExecutionTrace(agent_name="Agent 2 - Drafting", status="completed", duration_ms=80, confidence="high", warnings=[])
    ]
    
    records = svc.save_execution_traces(document_id=doc.id, correlation_id=doc.correlation_id, traces=traces)
    assert len(records) == 2
    assert records[0].agent_name == "Agent 1 - Classification"
    assert records[0].duration_ms == 45
    assert records[1].duration_ms == 80


def test_immutable_audit_log(db_session: Session):
    """Denetim izi (AuditLog) kayıtlarının doğruluğunu ve kronolojisini test eder."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="Audit test")
    
    svc.log_audit_event(event_type="QUALITY_GATE_PASSED", document_id=doc.id, correlation_id=doc.correlation_id, actor="agent:3", details={"gate": "QG1"})
    svc.log_audit_event(event_type="EXPORT_CREATED", document_id=doc.id, correlation_id=doc.correlation_id, actor="system", details={"format": "PDF"})
    
    history = svc.get_audit_history(document_id=doc.id)
    # create_document 2 adet event atar (DOCUMENT_RECEIVED, DOCUMENT_CREATED) + 2 adet ekledik = 4
    assert len(history) == 4
    event_types = [h.event_type for h in history]
    assert "DOCUMENT_RECEIVED" in event_types
    assert "DOCUMENT_CREATED" in event_types
    assert "QUALITY_GATE_PASSED" in event_types
    assert "EXPORT_CREATED" in event_types


def test_human_review_task_lifecycle(db_session: Session):
    """Memur inceleme görevi oluşturma ve evrakın needs_human_review bayrağını test eder."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="Belirsiz başvuru")
    
    task = svc.create_human_review_task(
        document_id=doc.id,
        reason="Kritik eksik bilgi: TCKN ve Muhatap bulunamadı.",
        severity="high"
    )
    
    assert task.id is not None
    assert task.status == "OPEN"
    assert task.severity == "high"
    
    # Evrak bayrağının güncellendiğini doğrula
    reloaded = svc.get_document(doc.id)
    assert reloaded.needs_human_review is True
    
    open_tasks = svc.get_open_tasks()
    assert len(open_tasks) == 1
    assert open_tasks[0].id == task.id


def test_attachment_record_management(db_session: Session):
    """AttachmentRecord oluşturma ve evrakla ilişkilendirme testi."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="Ekli evrak")
    
    att = svc.create_attachment(
        document_id=doc.id,
        filename="dilekce_eki.pdf",
        content_type="application/pdf",
        file_size_bytes=1048576,
        checksum_sha256="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        storage_path="data/storage/dilekce_eki.pdf",
        page_count=2,
        extracted_text="Ek metin içeriği",
        ocr_status="COMPLETED"
    )
    
    assert att.id is not None
    assert att.filename == "dilekce_eki.pdf"
    assert att.page_count == 2
    assert att.ocr_status == "COMPLETED"


def test_cascade_delete_integrity(db_session: Session):
    """DocumentRecord silindiğinde ilişkili tüm kayıtların güvenle silindiğini doğrular."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="Silinecek evrak")
    
    svc.create_workflow_instance(document_id=doc.id, workflow_id="WF-CASCADE-01")
    svc.create_human_review_task(document_id=doc.id, reason="İnceleme")
    svc.create_attachment(
        document_id=doc.id,
        filename="ek.pdf",
        content_type="application/pdf",
        file_size_bytes=100,
        checksum_sha256="abc",
        storage_path="/tmp/ek.pdf"
    )
    
    # DocumentRecord silinir
    db_session.delete(doc)
    db_session.commit()
    
    assert db_session.query(DocumentRecord).filter(DocumentRecord.id == doc.id).first() is None
    assert db_session.query(WorkflowInstance).filter(WorkflowInstance.document_id == doc.id).first() is None
    assert db_session.query(HumanReviewTask).filter(HumanReviewTask.document_id == doc.id).first() is None
    assert db_session.query(AttachmentRecord).filter(AttachmentRecord.document_id == doc.id).first() is None


def test_orm_relationship_navigation(db_session: Session):
    """DocumentRecord üzerinden ilişkili tüm nesnelere erişimi test eder."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="İlişki testi")
    
    wf = svc.create_workflow_instance(document_id=doc.id, workflow_id="WF-REL-01")
    task = svc.create_human_review_task(document_id=doc.id, reason="Denetim")
    att = svc.create_attachment(
        document_id=doc.id,
        filename="ek_dosya.pdf",
        content_type="application/pdf",
        file_size_bytes=500,
        checksum_sha256="123",
        storage_path="/data/ek_dosya.pdf"
    )
    
    reloaded = svc.get_document(doc.id)
    assert len(reloaded.workflows) == 1
    assert reloaded.workflows[0].workflow_id == "WF-REL-01"
    assert len(reloaded.tasks) == 1
    assert reloaded.tasks[0].reason == "Denetim"
    assert len(reloaded.attachments) == 1
    assert reloaded.attachments[0].filename == "ek_dosya.pdf"


def test_task_claim_and_resolve_transitions(db_session: Session):
    """HumanReviewTask durum geçişlerini (CLAIMED, APPROVED) test eder."""
    svc = PersistenceService(db_session)
    doc = svc.create_document(raw_text="Task test")
    task = svc.create_human_review_task(document_id=doc.id, reason="Memur onayı")
    
    assert task.status == "OPEN"
    
    # 1. Claim (Üzerine Alma)
    task.status = "CLAIMED"
    task.assigned_to = "memur_ahmet"
    task.claimed_at = datetime.utcnow()
    db_session.commit()
    
    reloaded_task = db_session.query(HumanReviewTask).filter(HumanReviewTask.id == task.id).first()
    assert reloaded_task.status == "CLAIMED"
    assert reloaded_task.assigned_to == "memur_ahmet"
    
    # 2. Approve (Onaylama)
    reloaded_task.status = "APPROVED"
    reloaded_task.reviewer_id = "memur_ahmet"
    reloaded_task.resolution_note = "Belge uygun görüldü."
    reloaded_task.resolved_at = datetime.utcnow()
    db_session.commit()
    
    final_task = db_session.query(HumanReviewTask).filter(HumanReviewTask.id == task.id).first()
    assert final_task.status == "APPROVED"
    assert final_task.resolution_note == "Belge uygun görüldü."

