import pytest
from backend.services.rag_service import RAGService
from backend.services.rule_validator import RAGRuleValidator
from backend.services.hierarchy_service import HierarchyService


# -------------------------------------------------------------
# 1. HIERARCHY SERVICE VE RULE VALIDATOR BİRİM TESTLERİ
# -------------------------------------------------------------

def test_hierarchy_service_decisions():
    """Kurumlar arası hiyerarşi kararlarının doğruluğu test edilir."""
    # Üst makama arz
    d1 = HierarchyService.evaluate_correspondence("Valilik", "Cumhurbaşkanlığı")
    assert d1.expected_phrase == "Arz ederim."

    d2 = HierarchyService.evaluate_correspondence("Kaymakamlık", "Valilik")
    assert d2.expected_phrase == "Arz ederim."

    # Alt makama rica
    d3 = HierarchyService.evaluate_correspondence("Cumhurbaşkanlığı", "Valilik")
    assert d3.expected_phrase == "Rica ederim."

    d4 = HierarchyService.evaluate_correspondence("Valilik", "Kaymakamlık")
    assert d4.expected_phrase == "Rica ederim."

    d5 = HierarchyService.evaluate_correspondence("İçişleri Bakanlığı", "Valilik")
    assert d5.expected_phrase == "Rica ederim."

    # Dağıtımlı (arz ve rica)
    d6 = HierarchyService.evaluate_correspondence("Valilik", "Kurumlar", is_dagitimli=True)
    assert d6.expected_phrase == "Arz ve rica ederim."


def test_rule_validator_corrects_wrong_hierarchy_in_response():
    """Model yanlış bir ifade ürettiğinde validator'ın düzelttiği doğrulanır."""
    query = "Cumhurbaşkanlığı Valiliğe arz mı eder rica mı eder?"
    context = "Hiyerarşi yönünden alt makamlarla yapılan yazışmalar 'Rica ederim.', üst makamlarla 'Arz ederim.' ile biter."
    wrong_response = "Cumhurbaşkanlığı Valiliğe arz eder."

    corrected = RAGRuleValidator.validate_and_correct(query, context, wrong_response)
    assert "Rica ederim" in corrected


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
    assert result["is_grounded"] is True


@pytest.mark.asyncio
async def test_faithfulness_cumhurbaskanligi_to_valilik():
    """Cumhurbaşkanlığı -> Valilik sorusunda 'Rica ederim' döndüğü doğrulanır."""
    rag_service = RAGService()
    result = await rag_service.generate_rag_response(
        "Cumhurbaşkanlığı Valiliğe yazdığı resmi yazıda arz mı eder, rica mı eder?"
    )
    assert len(result["sources"]) > 0
    assert "rica" in result["response"].lower()
    assert result["is_grounded"] is True


@pytest.mark.asyncio
async def test_faithfulness_ust_makam():
    """Üst makam sorusunda 'Arz' döndüğü doğrulanır."""
    rag_service = RAGService()
    result = await rag_service.generate_rag_response(
        "Üst makama yazılan resmi yazılarda arz mı rica mı kullanılır?"
    )
    assert len(result["sources"]) > 0
    assert "arz" in result["response"].lower()
    assert result["is_grounded"] is True


@pytest.mark.asyncio
async def test_faithfulness_alt_makam():
    """Alt makam sorusunda 'Rica' döndüğü doğrulanır."""
    rag_service = RAGService()
    result = await rag_service.generate_rag_response(
        "Alt makama yazılan resmi yazılarda arz mı rica mı kullanılır?"
    )
    assert len(result["sources"]) > 0
    assert "rica" in result["response"].lower()
    assert result["is_grounded"] is True


@pytest.mark.asyncio
async def test_faithfulness_unfound_specific_topic():
    """Kılavuzda bulunmayan spesifik bir kamu sorusunda uydurma yapılmadığı ve abstention verildiği doğrulanır."""
    rag_service = RAGService()
    result = await rag_service.generate_rag_response(
        "Kılavuza göre Mars Kolonisi temsilciliğine yazılan resmî yazıda hangi mühür kullanılır?"
    )
    assert any(k in result["response"].lower() for k in ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda", "yoktur"])
    assert result["is_grounded"] is False
    assert result["sources"] == []
