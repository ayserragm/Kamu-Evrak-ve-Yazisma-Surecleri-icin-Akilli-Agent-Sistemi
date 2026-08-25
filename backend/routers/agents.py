import logging
from fastapi import APIRouter, HTTPException, Query

from backend.agents.classification_agent import ClassificationAgent
from backend.agents.drafting_agent import DraftingAgent
from backend.agents.orchestrator import OrchestratorAgent
from backend.schemas.document import DocumentAnalysis
from backend.schemas.draft import DraftResult, ProcessRequest, ProcessResponse

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/agents",
    tags=["Multi-Agent System"]
)

# Servis ve Ajan Instance'ları (Dependency Injection ile genişletilebilir)
_classification_agent = ClassificationAgent()
_drafting_agent = DraftingAgent()
_orchestrator_agent = OrchestratorAgent(
    classification_agent=_classification_agent,
    drafting_agent=_drafting_agent
)


@router.post("/analyze", response_model=DocumentAnalysis, summary="Agent 1: Evrak Sınıflandırma ve İçerik Analizi")
async def analyze_document(request: ProcessRequest) -> DocumentAnalysis:
    """
    Gelen evrak metnini analiz eder, türünü belirler, varlık ve eksik bilgileri çıkarır.
    """
    try:
        analysis = await _classification_agent.run(document_text=request.document_text)
        return analysis
    except Exception as e:
        logger.exception("Agent 1 analizi başarısız oldu.")
        raise HTTPException(status_code=500, detail=f"Evrak analizi başarısız: {str(e)}")


@router.post("/draft", response_model=DraftResult, summary="Agent 2: Resmî Yazı Taslaklama ve Birim Yönlendirme")
async def generate_draft(
    analysis: DocumentAnalysis,
    sender_context: str | None = Query(default=None, description="Evrakı ele alan idarenin adı (örn. 'Ankara Valiliği')")
) -> DraftResult:
    """
    Agent 1'in ürettiği DocumentAnalysis verisine dayanarak mevzuata uygun resmî yazı taslağı üretir.
    """
    try:
        draft = await _drafting_agent.run(analysis=analysis, sender_context=sender_context)
        return draft
    except Exception as e:
        logger.exception("Agent 2 taslak üretimi başarısız oldu.")
        raise HTTPException(status_code=500, detail=f"Taslak üretimi başarısız: {str(e)}")


@router.post("/process", response_model=ProcessResponse, summary="Agent 3: Uçtan Uca Çok Ajanlı İş Akışı ve Kalite Kapısı")
async def process_document_e2e(request: ProcessRequest) -> ProcessResponse:
    """
    Gelen evrakı Agent 1 -> Kalite Kapısı -> Agent 2 -> Kural Doğrulaması pipeline'ında
    tamamen uçtan uca işler ve yapılandırılmış yanıt döner.
    """
    try:
        response = await _orchestrator_agent.run(request=request)
        return response
    except Exception as e:
        logger.exception("Orkestrasyon iş akışı başarısız oldu.")
        raise HTTPException(status_code=500, detail=f"İş akışı yürütümü başarısız: {str(e)}")
