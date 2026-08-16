import pytest
from backend.services.retriever import KnowledgeRetriever
from backend.services.rag_service import RAGService


# -------------------------------------------------------------
# 1. 25+ SORULUK GROUND TRUTH DEĞERLENDİRME SETİ
# -------------------------------------------------------------

GROUND_TRUTH_EVAL_SET = [
    # (Soru, Beklenen Bölüm Numarası Ön Eki, Beklenen Sayfa)
    ("Valilik, Cumhurbaşkanlığına yazdığı resmi yazıda arz mı eder, rica mı eder?", "13.1", 34),
    ("Üst makama yazılan resmi yazılarda arz mı rica mı kullanılır?", "13.1", 34),
    ("Alt makama yazılan resmi yazılarda arz mı rica mı kullanılır?", "13.1", 34),
    ("Aynı düzeydeki makamlara yazılan yazılarda metin sonu nasıl biter?", "13.1", 34),
    ("Dağıtımlı yazılarda arz ve rica kullanımı nasıldır?", "13.1", 34),
    ("Resmî Yazışmalarda Uygulanacak Usul ve Esaslar Hakkında Yönetmeliğe göre arz ve rica kullanımını açıkla.", "13.1", 34),
    ("Tekit yazısı nedir?", "30", 99),
    ("Tekit yazısı kime yazılmaz?", "30", 99),
    ("Gizlilik dereceleri nelerdir?", "22", 84),
    ("Üstveri elemanları nelerdir?", "25", 88),
    ("Paraf nedir?", "18", 78),
    ("Koordinasyon nedir?", "19", 80),
    ("Elektronik mühür (e-Mühür) nedir?", "27", 92),
    ("Doğrulama bilgileri belgede nerede yer alır?", "20", 82),
    ("Sayfa numarası nereye ve nasıl yazılır?", "24", 87),
    ("Belgenin çoğaltılması nasıl yapılır?", "26", 90),
    ("Belgenin iade edilmesi kuralları nelerdir?", "29", 98),
    ("Uygun yazılmayan belgeler nasıl iade edilir veya uyarılır?", "31", 100),
    ("İmza bölümünde adına (a.) kullanımı nasıl olmalıdır?", "14.5", 63),
    ("Kurumsal logo kullanımı kuralları nelerdir?", "6", 15),
    ("Resmî yazılarda yazı tipi ve harf büyüklüğü ne olmalıdır?", "4", 13),
    ("Yazı alanı ve kenar boşlukları kaç santimetre olmalıdır?", "5", 14),
    ("Belgelerde tarih alanı nereye yazılır?", "9", 25),
    ("Belgelerde sayı alanı nasıl oluşturulur?", "8", 23),
    ("Konu alanı nasıl yazılmalıdır?", "10", 26),
    ("Dağıtım listesi nasıl sıralanır?", "16", 70),
    ("Ek alanı nasıl gösterilir?", "15", 67),
    ("Olur yazısı nasıl hazırlanır?", "17", 75),
]

FALSE_POSITIVE_SET = [
    "2 + 2 kaç?",
    "Türkiye'nin başkenti neresi?",
    "LLM nedir?",
    "Sen nesin?",
    "Python nedir?",
    "Bugün hava nasıl?",
    "Bir şiir yaz.",
    "İstanbul hakkında bilgi ver."
]


@pytest.mark.parametrize("query,expected_sec,expected_page", GROUND_TRUTH_EVAL_SET)
def test_retrieval_ground_truth_accuracy(query, expected_sec, expected_page):
    """
    Her bir resmi sorunun Top-3 sonuçları içinde doğru bölümü ve sayfayı
    yakaladığını doğrular.
    """
    retriever = KnowledgeRetriever()
    results = retriever.search(query, top_k=3)

    assert len(results) > 0, f"Sorgu için sonuç bulunamadı: {query}"

    matched = False
    for r in results:
        if r.section_number.startswith(expected_sec) or r.page_start == expected_page:
            matched = True
            break

    assert matched, f"Sorgu beklenen bölüm ({expected_sec}) veya sayfayı ({expected_page}) bulamadı! Bulunanlar: {[(r.section_number, r.section_title, r.page_start) for r in results]}"


@pytest.mark.parametrize("query", FALSE_POSITIVE_SET)
def test_retrieval_false_positive_filtering(query):
    """
    Kılavuzla ilgisi olmayan genel/sohbet/matematik sorularında
    retriever'ın kesinlikle boş liste döndüğünü doğrular.
    """
    retriever = KnowledgeRetriever()
    results = retriever.search(query, top_k=2)
    assert results == [], f"Alakasız sorgu için yanlışlıkla kaynak bulundu! Sorgu: {query}, Bulunan: {results}"
