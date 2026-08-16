import pytest
from unittest.mock import AsyncMock, patch

from backend.services.rag_service import RAGService
from backend.services.rule_validator import RAGRuleValidator


# -------------------------------------------------------------
# 1. RULE VALIDATOR BİRİM TESTLERİ
# -------------------------------------------------------------

def test_rule_validator_corrects_alt_makam():
    """Model alt makam için yanlışlıkla 'Arz' dediyse validator 'Rica ederim' olarak düzeltmeli."""
    query = "Alt makama yazılan resmi yazılarda arz mı rica mı kullanılır?"
    context = "Hiyerarşi yönünden alt makamlarla yapılan yazışmalar 'Rica ederim.', üst makamlarla 'Arz ederim.' ile biter."
    wrong_response = "Kılavuza göre: Arz kullanılır."

    corrected = RAGRuleValidator.validate_and_correct(query, context, wrong_response)
    assert "Rica ederim" in corrected
    assert "13.1" in corrected


def test_rule_validator_preserves_correct_response():
    """Model zaten doğru yanıt vermişse değiştirilmeden korunmalı."""
    query = "Üst makama yazılan resmi yazılarda arz mı rica mı kullanılır?"
    context = "Hiyerarşi yönünden üst ve aynı düzeydeki makamlarla yapılan yazışmalar 'Arz ederim.' ile biter."
    correct_response = "Kılavuza göre: Üst makamlara yapılan yazışmalarda 'Arz ederim.' kullanılır."

    result = RAGRuleValidator.validate_and_correct(query, context, correct_response)
    assert result == correct_response


# -------------------------------------------------------------
# 2. RAG CEVAP GÜVENİLİRLİĞİ VE ENTEGRASYON TESTLERİ
# -------------------------------------------------------------

@pytest.mark.asyncio
async def test_faithfulness_valilik_to_cumhurbaskanligi():
    """Valilik -> Cumhurbaşkanlığı sorusunda 'Arz ederim' döndüğü doğrulanır."""
    rag_service = RAGService()
    result = await rag_service.generate_rag_response(
        "Valilik, Cumhurbaşkanlığına yazdığı resmi yazıda arz mı eder, rica mı eder?"
    )
    assert len(result["sources"]) > 0
    assert "arz" in result["response"].lower()


@pytest.mark.asyncio
async def test_faithfulness_ust_makam():
    """Üst makam sorusunda 'Arz' döndüğü doğrulanır."""
    rag_service = RAGService()
    result = await rag_service.generate_rag_response(
        "Üst makama yazılan resmi yazılarda arz mı rica mı kullanılır?"
    )
    assert len(result["sources"]) > 0
    assert "arz" in result["response"].lower()


@pytest.mark.asyncio
async def test_faithfulness_alt_makam():
    """Alt makam sorusunda 'Rica' döndüğü doğrulanır."""
    rag_service = RAGService()
    result = await rag_service.generate_rag_response(
        "Alt makama yazılan resmi yazılarda arz mı rica mı kullanılır?"
    )
    assert len(result["sources"]) > 0
    assert "rica" in result["response"].lower()


@pytest.mark.asyncio
async def test_faithfulness_unfound_specific_topic():
    """Kılavuzda bulunmayan spesifik bir kamu sorusunda uydurma yapılmadığı doğrulanır."""
    rag_service = RAGService()
    result = await rag_service.generate_rag_response(
        "Kılavuza göre Mars Kolonisi temsilciliğine yazılan resmî yazıda hangi mühür kullanılır?"
    )
    # Alakasız veya kılavuzda yoksa bilgi uydurmamalı
    assert any(k in result["response"].lower() for k in ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda", "yoktur"])
