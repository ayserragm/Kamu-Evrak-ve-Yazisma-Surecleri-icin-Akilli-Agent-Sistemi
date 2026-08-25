from fastapi import APIRouter, HTTPException

from backend.schemas.ai import AIRequest, AIResponse
from backend.services.ai_service import (
    AIService,
    OllamaConnectionError,
    OllamaModelNotFoundError,
    OllamaResponseError,
    OllamaTimeoutError,
)
from backend.services.rag_service import RAGService

router = APIRouter(
    prefix="/ai",
    tags=["AI"]
)

ai_service = AIService()
rag_service = RAGService(ai_service=ai_service)


@router.post("/chat", response_model=AIResponse)
async def chat(request: AIRequest):
    """
    Kullanıcının sorusunu alır, resmî kılavuz RAG bilgi tabanında arama yapar
    ve doğrulanmış kaynaklarla birlikte yerel Ollama yanıtı döner.
    """
    try:
        result = await rag_service.generate_rag_response(request.prompt)
        return AIResponse(
            response=result["response"],
            sources=result.get("sources", []),
            model=result.get("model"),
            done_reason=result.get("done_reason"),
            is_grounded=result.get("is_grounded", False),
            confidence=result.get("confidence", "unsupported"),
        )

    except OllamaConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except OllamaTimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc))
    except OllamaModelNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except OllamaResponseError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Beklenmeyen bir hata oluştu: {str(exc)}"
        )