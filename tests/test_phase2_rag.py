import os
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

from backend.main import app
from backend.config import settings
from backend.services.pdf_loader import PDFLoader
from backend.services.knowledge_indexer import KnowledgeIndexer
from backend.services.retriever import KnowledgeRetriever
from backend.services.rag_service import RAGService

client = TestClient(app)


# -------------------------------------------------------------
# 1. PDF OKUMA VE METADATA TESTLERİ
# -------------------------------------------------------------

def test_pdf_exists_and_readable():
    """Kılavuz PDF dosyasının mevcut olduğunu ve 102 sayfa içerdiğini doğrular."""
    assert os.path.exists(settings.KNOWLEDGE_PDF_PATH), "kilavuz.pdf dosyası bulunamadı!"
    loader = PDFLoader(pdf_path=settings.KNOWLEDGE_PDF_PATH)
    result = loader.load_and_chunk()
    assert result.total_pages == 102
    assert len(result.chunks) > 0
    assert len(result.unextracted_pages) == 0


def test_chunk_metadata_structure():
    """Chunk'ların gerekli tüm metadata alanlarını içerdiğini doğrular."""
    loader = PDFLoader(pdf_path=settings.KNOWLEDGE_PDF_PATH)
    result = loader.load_and_chunk()
    sample_chunk = result.chunks[0]

    assert hasattr(sample_chunk, "chunk_id")
    assert hasattr(sample_chunk, "source")
    assert hasattr(sample_chunk, "section_number")
    assert hasattr(sample_chunk, "section_title")
    assert hasattr(sample_chunk, "page_start")
    assert hasattr(sample_chunk, "page_end")
    assert hasattr(sample_chunk, "content")
    assert len(sample_chunk.content) > 0
    assert sample_chunk.source == "kilavuz.pdf"


# -------------------------------------------------------------
# 2. İNDEKSLEME VE HASH TAKİBİ TESTLERİ
# -------------------------------------------------------------

def test_indexer_creates_and_reuses_index():
    """İndeksin başarıyla oluşturulduğunu ve dosya değişmediğinde yeniden üretilmediğini doğrular."""
    indexer = KnowledgeIndexer()
    
    # 1. İlk çağrı (veya mevcut indeks doğrulaması)
    result1 = indexer.ensure_indexed(force_reindex=False)
    assert result1["chunks_count"] > 0
    assert result1["status"] in ["already_indexed", "indexed_now"]

    # 2. İkinci çağrı: Kesinlikle 'already_indexed' olmalı ve 0.0 saniye sürmeli
    result2 = indexer.ensure_indexed(force_reindex=False)
    assert result2["status"] == "already_indexed"
    assert result2["chunks_count"] == result1["chunks_count"]
    assert result2["duration_sec"] == 0.0


# -------------------------------------------------------------
# 3. NOKTA ATIŞI RETRIEVAL DOĞRULUK TESTLERİ
# -------------------------------------------------------------

def test_retrieval_tekit_yazisi():
    """'Tekit yazısı nedir?' sorusunda Bölüm 30 (Sayfa 99) bulunmalı."""
    retriever = KnowledgeRetriever()
    results = retriever.search("Tekit yazısı nedir?", top_k=1)
    assert len(results) >= 1
    assert "TEKİT" in results[0].section_title.upper()
    assert results[0].page_start == 99


def test_retrieval_gizlilik_dereceleri():
    """'Gizlilik dereceleri nelerdir?' sorusunda Bölüm 22 (Sayfa 84) bulunmalı."""
    retriever = KnowledgeRetriever()
    results = retriever.search("Gizlilik dereceleri nelerdir?", top_k=1)
    assert len(results) >= 1
    assert "GİZLİLİK" in results[0].section_title.upper()
    assert results[0].page_start == 84


def test_retrieval_ustveri_elemanlari():
    """'Üstveri elemanları nelerdir?' sorusunda Bölüm 25 (Sayfa 88) bulunmalı."""
    retriever = KnowledgeRetriever()
    results = retriever.search("Üstveri elemanları nelerdir?", top_k=1)
    assert len(results) >= 1
    assert "ÜSTVERİ" in results[0].section_title.upper() or "USTVERI" in results[0].section_title.upper()
    assert results[0].page_start == 88


def test_retrieval_paraf():
    """'Paraf nedir?' sorusunda Bölüm 18 (Sayfa 78) bulunmalı."""
    retriever = KnowledgeRetriever()
    results = retriever.search("Paraf nedir?", top_k=1)
    assert len(results) >= 1
    assert "PARAF" in results[0].section_title.upper()
    assert results[0].page_start == 78


def test_retrieval_e_muhur():
    """'e-Mühür nedir?' sorusunda Elektronik İmza / e-Mühür bölümü bulunmalı."""
    retriever = KnowledgeRetriever()
    results = retriever.search("e-Mühür nedir?", top_k=1)
    assert len(results) >= 1
    assert any(k in results[0].content.upper() for k in ["E-MÜHÜR", "E-MUHUR", "SERTİFİKA"])


# -------------------------------------------------------------
# 4. ALAKASIZ SORU FİLTRELEME TESTLERİ
# -------------------------------------------------------------

def test_irrelevant_math_query_filtered():
    """'2 + 2 kaç?' gibi matematik sorularında kılavuz araması filtrelenmeli."""
    retriever = KnowledgeRetriever()
    assert retriever.search("2 + 2 kaç?", top_k=2) == []
    assert retriever.search("2 + 2 kaçtır?", top_k=2) == []


def test_irrelevant_identity_and_chat_filtered():
    """'Sen nesin?', 'LLM nedir?' veya selamlaşma sorguları filtrelenmeli."""
    retriever = KnowledgeRetriever()
    assert retriever.search("Sen nesin?", top_k=2) == []
    assert retriever.search("LLM nedir?", top_k=2) == []
    assert retriever.search("Bugün hava nasıl?", top_k=2) == []


# -------------------------------------------------------------
# 5. RAG SERVICE VE SOURCES ENTEGRASYON TESTLERİ
# -------------------------------------------------------------

@pytest.mark.asyncio
async def test_rag_service_attaches_sources_on_match():
    """Kılavuz eşleşmesi olduğunda response içinde sources listesi dönmeli."""
    rag_service = RAGService()

    with patch("backend.services.ai_service.AIService.generate_response_with_context", new_callable=AsyncMock) as mock_ai:
        mock_ai.return_value = {
            "response": "Belgeye süresi içinde cevap verilmemesi durumunda tekit yazısı yazılır.",
            "model": "qwen3:1.7b",
            "done_reason": "stop"
        }

        result = await rag_service.generate_rag_response("Tekit yazısı ne zaman yazılır?")

        assert mock_ai.called
        assert len(result["sources"]) > 0
        assert result["sources"][0]["source"] == "kilavuz.pdf"
        assert result["sources"][0]["page_start"] == 99
        assert "TEKİT" in result["sources"][0]["section_title"].upper()


@pytest.mark.asyncio
async def test_rag_service_empty_sources_on_irrelevant():
    """Alakasız sorularda sources listesi boş dönmeli ve standart generate_response çağrılmalı."""
    rag_service = RAGService()

    with patch("backend.services.ai_service.AIService.generate_response", new_callable=AsyncMock) as mock_ai:
        mock_ai.return_value = {
            "response": "4",
            "model": "qwen3:1.7b",
            "done_reason": "stop"
        }

        result = await rag_service.generate_rag_response("2 + 2 kaç?")

        assert mock_ai.called
        assert result["sources"] == []
        assert result["response"] == "4"


def test_api_chat_endpoint_with_rag_sources():
    """POST /ai/chat üzerinden sources alanının API yanıtında döndüğü doğrulanır."""
    with patch("backend.services.ai_service.AIService.generate_response_with_context", new_callable=AsyncMock) as mock_ai:
        mock_ai.return_value = {
            "response": "Gizlilik dereceleri gizli ve çok gizli olarak belirlenir.",
            "model": "qwen3:1.7b",
            "done_reason": "stop"
        }

        response = client.post("/ai/chat", json={"prompt": "Gizlilik dereceleri nelerdir?"})
        assert response.status_code == 200
        data = response.json()
        assert "sources" in data
        assert len(data["sources"]) > 0
        assert data["sources"][0]["source"] == "kilavuz.pdf"
