from fastapi import APIRouter

from backend.schemas.ai import AIRequest, AIResponse
from backend.services.ai_service import AIService


router = APIRouter(
    prefix="/ai",
    tags=["AI"]
)

ai_service = AIService()


@router.post("/chat", response_model=AIResponse)
def chat(request: AIRequest):
    response = ai_service.generate_response(request.prompt)

    return AIResponse(
        response=response
    )