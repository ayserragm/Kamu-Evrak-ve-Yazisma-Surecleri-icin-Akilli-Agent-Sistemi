import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
import httpx

from backend.main import app
from backend.config import settings
from backend.services.ai_service import (
    AIService,
    OllamaConnectionError,
    OllamaModelNotFoundError,
    OllamaResponseError,
    OllamaTimeoutError,
)

client = TestClient(app)


# -------------------------------------------------------------
# 1. TEMEL SAĞLIK VE GENEL ENDPOINT TESTLERİ
# -------------------------------------------------------------

def test_health_endpoint():
    """GET /health endpoint'i 200 ve {'status': 'ok'} dönmeli."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_endpoint():
    """GET / endpoint'i 200 dönmeli."""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


# -------------------------------------------------------------
# 2. PROMPT DOĞRULAMA (VALIDATION) TESTLERİ
# -------------------------------------------------------------

def test_empty_prompt_validation():
    """Boş prompt gönderildiğinde 422 Unprocessable Entity dönmeli."""
    response = client.post("/ai/chat", json={"prompt": ""})
    assert response.status_code == 422


def test_whitespace_prompt_validation():
    """Sadece boşluklardan oluşan prompt gönderildiğinde 422 dönmeli."""
    response = client.post("/ai/chat", json={"prompt": "   \n\t  "})
    assert response.status_code == 422


def test_missing_prompt_field():
    """Prompt alanı hiç verilmediğinde 422 dönmeli."""
    response = client.post("/ai/chat", json={})
    assert response.status_code == 422


# -------------------------------------------------------------
# 3. BAŞARILI AI SORU-CEVAP MOCK TESTLERİ
# -------------------------------------------------------------

@patch("backend.routers.ai.rag_service.generate_rag_response")
def test_two_plus_two_chat(mock_generate):
    """'2 + 2 kaç?' sorusuna yanıt dolu gelmeli."""
    mock_generate.return_value = {
        "response": "4",
        "model": "qwen3:1.7b",
        "done_reason": "stop",
        "sources": []
    }

    response = client.post("/ai/chat", json={"prompt": "2 + 2 kaçtır?"})
    assert response.status_code == 200
    data = response.json()
    assert data["response"] == "4"
    assert data["model"] == "qwen3:1.7b"
    assert data["done_reason"] == "stop"


@patch("backend.routers.ai.rag_service.generate_rag_response")
def test_capital_of_turkey_chat(mock_generate):
    """'Türkiye'nin başkenti neresidir?' sorusuna yanıt dolu gelmeli."""
    mock_generate.return_value = {
        "response": "Türkiye'nin başkenti Ankara'dır.",
        "model": "qwen3:1.7b",
        "done_reason": "stop",
        "sources": []
    }

    response = client.post("/ai/chat", json={"prompt": "Türkiye'nin başkenti neresidir?"})
    assert response.status_code == 200
    data = response.json()
    assert "Ankara" in data["response"]


@patch("backend.routers.ai.rag_service.generate_rag_response")
def test_what_is_llm_chat(mock_generate):
    """'LLM nedir?' sorusuna yanıt dolu gelmeli."""
    mock_generate.return_value = {
        "response": "LLM (Büyük Dil Modeli), metin anlama ve üretme yeteneğine sahip yapay zeka modelidir.",
        "model": "qwen3:1.7b",
        "done_reason": "stop",
        "sources": []
    }

    response = client.post("/ai/chat", json={"prompt": "LLM nedir?"})
    assert response.status_code == 200
    assert len(response.json()["response"]) > 0


@patch("backend.routers.ai.rag_service.generate_rag_response")
def test_who_are_you_chat(mock_generate):
    """'Sen nesin?' sorusuna yanıt dolu gelmeli."""
    mock_generate.return_value = {
        "response": "Ben Türkiye kamu hizmetleri için tasarlanmış bir yapay zeka asistanıyım.",
        "model": "qwen3:1.7b",
        "done_reason": "stop",
        "sources": []
    }

    response = client.post("/ai/chat", json={"prompt": "Sen nesin?"})
    assert response.status_code == 200
    assert "yapay zeka asistanı" in response.json()["response"]


# -------------------------------------------------------------
# 4. HATA VE EDGE-CASE YÖNETİMİ TESTLERİ
# -------------------------------------------------------------

@patch("backend.routers.ai.rag_service.generate_rag_response")
def test_ollama_connection_error_returns_503(mock_generate):
    """Ollama bağlantı hatasında HTTP 503 dönmeli."""
    mock_generate.side_effect = OllamaConnectionError("Ollama servisine ulaşılamıyor. Ollama'nın çalıştığından emin olun.")

    response = client.post("/ai/chat", json={"prompt": "Merhaba"})
    assert response.status_code == 503
    assert "Ollama servisine ulaşılamıyor" in response.json()["detail"]


@patch("backend.routers.ai.rag_service.generate_rag_response")
def test_ollama_timeout_error_returns_504(mock_generate):
    """Ollama zaman aşımında HTTP 504 dönmeli."""
    mock_generate.side_effect = OllamaTimeoutError("Yerel LLM yanıt üretirken zaman aşımına uğradı.")

    response = client.post("/ai/chat", json={"prompt": "Merhaba"})
    assert response.status_code == 504
    assert "zaman aşımı" in response.json()["detail"]


@patch("backend.routers.ai.rag_service.generate_rag_response")
def test_ollama_model_not_found_returns_404(mock_generate):
    """Model bulunamadığında HTTP 404 dönmeli."""
    mock_generate.side_effect = OllamaModelNotFoundError("İstenen yerel LLM modeli bulunamadı: qwen3:1.7b")

    response = client.post("/ai/chat", json={"prompt": "Merhaba"})
    assert response.status_code == 404
    assert "bulunamadı" in response.json()["detail"]


@patch("backend.routers.ai.rag_service.generate_rag_response")
def test_ollama_empty_response_returns_502(mock_generate):
    """LLM boş yanıt döndürdüğünde HTTP 502 dönmeli."""
    mock_generate.side_effect = OllamaResponseError("LLM boş yanıt döndürdü (Bitiş sebebi: length).")

    response = client.post("/ai/chat", json={"prompt": "Merhaba"})
    assert response.status_code == 502
    assert "boş yanıt" in response.json()["detail"]


# -------------------------------------------------------------
# 5. AI SERVICE PAYLOAD, THINKING VE PARAMETRE TESTLERİ
# -------------------------------------------------------------

@pytest.mark.asyncio
async def test_ai_service_payload_and_thinking_exclusion():
    """
    AIService'in think=false gönderdiğini, doğru config değerlerini kullandığını
    ve thinking alanını yanıta katmadığını doğrular.
    """
    service = AIService()

    mock_ollama_response = {
        "model": "qwen3:1.7b",
        "response": "Ankara",
        "thinking": "Türkiye'nin başkenti soruldu. Ankara olduğunu düşünüyorum...",
        "done": True,
        "done_reason": "stop"
    }

    mock_http_response = MagicMock()
    mock_http_response.status_code = 200
    mock_http_response.json.return_value = mock_ollama_response

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_http_response

        result = await service.generate_response("Türkiye'nin başkenti neresidir?")

        # 1. HTTP isteğinin parametrelerini denetle
        assert mock_post.called
        call_kwargs = mock_post.call_args.kwargs
        json_payload = call_kwargs["json"]

        # think: False kontrolü
        assert json_payload["think"] is False
        assert json_payload["model"] == settings.OLLAMA_MODEL
        assert json_payload["options"]["num_predict"] == settings.OLLAMA_NUM_PREDICT
        assert json_payload["options"]["temperature"] == settings.OLLAMA_TEMPERATURE
        assert json_payload["options"]["num_ctx"] == settings.OLLAMA_NUM_CTX
        assert json_payload["options"]["num_thread"] == settings.OLLAMA_NUM_THREAD

        # 2. Çıktı denetimi: thinking kesinlikle dahil edilmemeli
        assert result["response"] == "Ankara"
        assert "thinking" not in result
        assert "Ankara olduğunu düşünüyorum" not in result["response"]
        assert result["done_reason"] == "stop"


@pytest.mark.asyncio
async def test_ai_service_empty_response_raises_error():
    """Ollama response alanı boş geldiğinde AIService'in OllamaResponseError fırlattığını doğrular."""
    service = AIService()

    mock_ollama_response = {
        "model": "qwen3:1.7b",
        "response": "",
        "thinking": "Uzun uzun düşündüm ama bütçe bitti...",
        "done": True,
        "done_reason": "length"
    }

    mock_http_response = MagicMock()
    mock_http_response.status_code = 200
    mock_http_response.json.return_value = mock_ollama_response

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_http_response

        with pytest.raises(OllamaResponseError) as exc_info:
            await service.generate_response("Zor bir soru")

        assert "LLM boş yanıt döndürdü" in str(exc_info.value)
