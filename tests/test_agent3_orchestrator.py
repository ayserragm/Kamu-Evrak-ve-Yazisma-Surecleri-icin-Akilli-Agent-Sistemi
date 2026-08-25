import pytest
from backend.agents.orchestrator import OrchestratorAgent
from backend.schemas.draft import ProcessRequest, WorkflowState


@pytest.fixture
def orchestrator():
    return OrchestratorAgent()


# =============================================================================
# 1. ORCHESTRATOR UÇTAN UCA AKIŞ VE STATE MACHINE TESTLERİ
# =============================================================================

@pytest.mark.asyncio
async def test_orchestrator_complete_workflow(orchestrator):
    text = "Tarih: 12.05.2026. Ankara Valiliği'ne, TCKN: 12345678901, Adres: Çankaya/Ankara. Park alanının aydınlatılmasını arz ve talep ederim."
    req = ProcessRequest(document_text=text, mode="full", sender_context="Ankara Valiliği")
    res = await orchestrator.run(req)

    assert res.workflow_id.startswith("WF-")
    assert res.status in [WorkflowState.COMPLETED, WorkflowState.NEEDS_HUMAN_REVIEW]
    assert res.analysis is not None
    assert res.draft is not None
    assert res.routing is not None
    assert res.is_grounded is True
    assert len(res.execution_traces) == 2
    assert res.duration_total_ms > 0


@pytest.mark.asyncio
async def test_orchestrator_analysis_only_mode(orchestrator):
    text = "İçişleri Bakanlığı'ndan Ankara Valiliği'ne: Sayı: E-12345. Güvenlik tedbirlerinin alınmasını rica ederim."
    req = ProcessRequest(document_text=text, mode="analysis_only")
    res = await orchestrator.run(req)

    assert res.analysis is not None
    assert res.draft is None  # Draft üretilmemeli
    assert res.status in [WorkflowState.COMPLETED, WorkflowState.NEEDS_HUMAN_REVIEW]


@pytest.mark.asyncio
async def test_orchestrator_empty_input_abstains(orchestrator):
    res = await orchestrator.run("   ")
    assert res.status == WorkflowState.ABSTAINED
    assert res.analysis is None
    assert res.confidence == "unsupported"


@pytest.mark.asyncio
async def test_orchestrator_short_input_abstains(orchestrator):
    res = await orchestrator.run("Hi")
    assert res.status == WorkflowState.ABSTAINED
    assert res.confidence == "unsupported"


@pytest.mark.asyncio
async def test_orchestrator_unknown_topic_abstains(orchestrator):
    text = "Mars Kolonisi uzay mekiği teslim tutanağı ve Bitcoin ödeme emri."
    res = await orchestrator.run(text)
    assert res.status in [WorkflowState.ABSTAINED, WorkflowState.NEEDS_HUMAN_REVIEW]
    assert res.confidence in ["unsupported", "medium"]


@pytest.mark.asyncio
async def test_orchestrator_triggers_human_review_on_missing_info(orchestrator):
    # Eksik muhatap ve eksik konu içeren metin
    text = "Talebimin incelenerek gereğinin yapılmasını arz ederim."
    res = await orchestrator.run(text)
    assert res.needs_human_review is True
    assert len(res.review_reasons) > 0
    assert res.status == WorkflowState.NEEDS_HUMAN_REVIEW


@pytest.mark.asyncio
async def test_orchestrator_execution_traces_recorded(orchestrator):
    text = "Kadıköy Belediyesi'nden İstanbul Valiliği'ne: Asfaltlama çalışmalarına ilişkin resmî yazı."
    res = await orchestrator.run(text)
    agent_names = [t.agent_name for t in res.execution_traces]
    assert any("Agent 1" in name for name in agent_names)
    assert any("Agent 2" in name for name in agent_names)
    for t in res.execution_traces:
        assert t.status == "completed"
        assert t.duration_ms >= 0


@pytest.mark.asyncio
async def test_orchestrator_sources_aggregated(orchestrator):
    text = "Valilik Kaymakamlığa resmî yazı gönderdiğinde metin sonu rica mı arz mı biter?"
    res = await orchestrator.run(text)
    assert isinstance(res.sources, list)
