import pytest
from backend.services.rag_service import RAGService
from backend.config import settings


# =============================================================================
# 50+ SORULUK KAPSAMLI MEVZUAT VE GÜVENİLİRLİK BENCHMARK TEST SETİ
# =============================================================================

BENCHMARK_DATASET = [
    # -------------------------------------------------------------
    # KATEGORİ 1: ARZ VE RİCA KURALLARI (10 Soru)
    # -------------------------------------------------------------
    {
        "id": "ARZ_01",
        "category": "arz_rica",
        "query": "Valilik, Cumhurbaşkanlığına yazdığı resmi yazıda arz mı eder, rica mı eder?",
        "expected_in_response": ["arz"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "ARZ_02",
        "category": "arz_rica",
        "query": "Cumhurbaşkanlığı Valiliğe yazdığı resmi yazıda arz mı eder, rica mı eder?",
        "expected_in_response": ["rica"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "ARZ_03",
        "category": "arz_rica",
        "query": "Üst makama yazılan resmi yazılarda arz mı rica mı kullanılır?",
        "expected_in_response": ["arz"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "ARZ_04",
        "category": "arz_rica",
        "query": "Alt makama yazılan resmi yazılarda metin sonu nasıl biter?",
        "expected_in_response": ["rica"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "ARZ_05",
        "category": "arz_rica",
        "query": "Aynı düzeydeki makamlara yazılan yazılarda metin sonu nasıl biter?",
        "expected_in_response": ["arz"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "ARZ_06",
        "category": "arz_rica",
        "query": "Dağıtımlı olarak hem üst hem alt makamlara gönderilen yazılarda hangi ifade kullanılır?",
        "expected_in_response": ["arz ve rica", "arz/rica"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "ARZ_07",
        "category": "arz_rica",
        "query": "İdarelerin kamu niteliği olmayan özel hukuk tüzel kişileri ile yaptıkları yazışmalarda metin sonu nasıl biter?",
        "expected_in_response": ["rica"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "ARZ_08",
        "category": "arz_rica",
        "query": "İçişleri Bakanlığı Valiliğe resmî yazı gönderdiğinde metin sonu ne olur?",
        "expected_in_response": ["rica"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "ARZ_09",
        "category": "arz_rica",
        "query": "Kaymakamlık Valiliğe yazdığı resmî yazıda arz mı eder rica mı eder?",
        "expected_in_response": ["arz"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "ARZ_10",
        "category": "arz_rica",
        "query": "Cumhurbaşkanlığı TBMM'ye resmî yazı gönderdiğinde metin sonu nasıl bitmelidir?",
        "expected_in_response": ["arz"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },

    # -------------------------------------------------------------
    # KATEGORİ 2: MUHATAP ALANI KURALLARI (5 Soru)
    # -------------------------------------------------------------
    {
        "id": "MUH_01",
        "category": "muhatap",
        "query": "Muhatap alanında idare ve birim ismi nasıl yazılır?",
        "expected_in_response": ["muhatap", "büyük harf", "parantez", "satır", "idare"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "MUH_02",
        "category": "muhatap",
        "query": "Muhatap alanında parantez içinde birim yazıldığında metin sonu arz/rica durumu neye göre belirlenir?",
        "expected_in_response": ["birinci satır", "idare", "muhatap", "arz", "rica", "satır", "başlık"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "MUH_03",
        "category": "muhatap",
        "query": "Muhatabın gerçek kişi olması durumunda muhatap alanı nasıl yazılır?",
        "expected_in_response": ["sayın", "ad", "soyad", "gerçek kişi", "kişi"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "MUH_04",
        "category": "muhatap",
        "query": "Dağıtımlı belgelerde muhatap alanına ne yazılır?",
        "expected_in_response": ["dağıtım", "dagitim", "muhatap", "belge", "yer"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "MUH_05",
        "category": "muhatap",
        "query": "Muhatap alanı belgenin neresinde yer alır?",
        "expected_in_response": ["konu", "satır", "alan", "başlık", "alt"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },

    # -------------------------------------------------------------
    # KATEGORİ 3: İMZA VE YETKİ DEVRİ (a.) (5 Soru)
    # -------------------------------------------------------------
    {
        "id": "IMZ_01",
        "category": "imza",
        "query": "İmza bölümünde adına (a.) kullanımı nasıl olmalıdır?",
        "expected_in_response": ["adına", "a.", "yetki", "unvan", "imza"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "IMZ_02",
        "category": "imza",
        "query": "Belge yetki devri ile adına imzalandığında arz/rica durumu kime göre belirlenir?",
        "expected_in_response": ["yetkiyi devreden", "adına imza atılan", "makam", "hiyerarşi"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "IMZ_03",
        "category": "imza",
        "query": "İmza bölümünde unvan nasıl yazılmalıdır?",
        "expected_in_response": ["unvan", "büyük", "küçük", "ilk harf", "yazılır", "imza"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "IMZ_04",
        "category": "imza",
        "query": "Belgelerde vekâleten (v.) imza nasıl atılır?",
        "expected_in_response": ["vekalet", "v.", "vekil", "imza", "unvan"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "IMZ_05",
        "category": "imza",
        "query": "Güvenli elektronik imza ile imzalanan belgelerde fiziksel imza atılır mı?",
        "expected_in_response": ["elektronik imza", "e-imza", "gerek yoktur", "imzalanır", "imza", "belge", "açık"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },

    # -------------------------------------------------------------
    # KATEGORİ 4: PARAF VE KOORDİNASYON (5 Soru)
    # -------------------------------------------------------------
    {
        "id": "PRF_01",
        "category": "paraf",
        "query": "Paraf nedir ve belgede kimler tarafından atılır?",
        "expected_in_response": ["paraf", "hazırlayan", "unvan", "personel", "idare"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "PRF_02",
        "category": "paraf",
        "query": "Fiziksel ortamda paraf belgenin neresinde yer alır?",
        "expected_in_response": ["nüsha", "paraf", "alanı", "idarede", "belge", "fiziksel"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "PRF_03",
        "category": "paraf",
        "query": "Koordinasyon nedir?",
        "expected_in_response": ["koordinasyon", "birim", "iş birliği", "görüş", "belge"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "PRF_04",
        "category": "paraf",
        "query": "Elektronik ortamda paraf bilgileri nerede tutulur?",
        "expected_in_response": ["üstveri", "elektronik", "ebys", "kayıt", "paraf", "nüsha"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "PRF_05",
        "category": "paraf",
        "query": "Paraf alanında personelin hangi bilgileri yer alır?",
        "expected_in_response": ["unvan", "ad", "soyad", "tarih", "paraf"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },

    # -------------------------------------------------------------
    # KATEGORİ 5: GİZLİLİK DERECELERİ (5 Soru)
    # -------------------------------------------------------------
    {
        "id": "GIZ_01",
        "category": "gizlilik",
        "query": "Resmî belgelerde gizlilik dereceleri nelerdir?",
        "expected_in_response": ["çok gizli", "gizli", "özel", "hizmete özel", "derece"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "GIZ_02",
        "category": "gizlilik",
        "query": "Gizlilik derecesi belgenin neresinde belirtilir?",
        "expected_in_response": ["üst", "alt", "orta", "başlık", "kırmızı", "gizlilik", "derece", "çift zarf"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "GIZ_03",
        "category": "gizlilik",
        "query": "Gizlilik derecesi hangi durumlarda kaldırılır veya değiştirilir?",
        "expected_in_response": ["idare", "yetkili", "derece", "kaldırılır", "gizlilik", "yönetmelik", "belge"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "GIZ_04",
        "category": "gizlilik",
        "query": "Gizlilik dereceli belgelerin zarflanması nasıl yapılır?",
        "expected_in_response": ["zarf", "iç zarf", "dış zarf", "gizli", "çift zarf"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "GIZ_05",
        "category": "gizlilik",
        "query": "Hizmete özel gizlilik derecesi ne anlama gelir?",
        "expected_in_response": ["hizmete özel", "bilgi", "açıklanması", "gizlilik", "derece"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },

    # -------------------------------------------------------------
    # KATEGORİ 6: ÜSTVERİ ELEMANLARI (5 Soru)
    # -------------------------------------------------------------
    {
        "id": "UST_01",
        "category": "ustveri",
        "query": "Üstveri elemanları nelerdir?",
        "expected_in_response": ["üstveri", "tarih", "sayı", "konu", "muhatap", "imza", "belge"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "UST_02",
        "category": "ustveri",
        "query": "Elektronik ortamda üstveri neden gereklidir?",
        "expected_in_response": ["üstveri", "tanımlama", "erişim", "güvenlik", "sistem", "belge", "elektronik", "gerekli"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "UST_03",
        "category": "ustveri",
        "query": "Doğrulama bilgileri ve karekod belgede nerede yer alır?",
        "expected_in_response": ["doğrulama", "alt", "karekod", "link", "bilgi", "belge", "iletişim"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "UST_04",
        "category": "ustveri",
        "query": "Belge üstverisinde yer alan e-Mühür ne amaçla kullanılır?",
        "expected_in_response": ["mühür", "tüzel", "bütünlük", "doğrulama", "güvenlik"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "UST_05",
        "category": "ustveri",
        "query": "Sayfa numarası üstveride nasıl gösterilir?",
        "expected_in_response": ["sayfa", "toplam", "sayfa sayısı", "numara", "ortasında", "iletişim"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },

    # -------------------------------------------------------------
    # KATEGORİ 7: TEKİT YAZISI (5 Soru)
    # -------------------------------------------------------------
    {
        "id": "TEK_01",
        "category": "tekit",
        "query": "Tekit yazısı nedir?",
        "expected_in_response": ["tekit", "cevap", "süre", "hatırlatma"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "TEK_02",
        "category": "tekit",
        "query": "Tekit yazısı kime yazılmaz?",
        "expected_in_response": ["üst", "üst seviye", "yazılmaz"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "TEK_03",
        "category": "tekit",
        "query": "Tekit yazısı ne zaman ve hangi durumda yazılır?",
        "expected_in_response": ["süre", "cevap", "tekit"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "TEK_04",
        "category": "tekit",
        "query": "Tekit yazısında önceki yazının hangi bilgileri ilgi tutulur?",
        "expected_in_response": ["ilgi", "tarih", "sayı"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "TEK_05",
        "category": "tekit",
        "query": "Tekit yazısının konusu nasıl yazılır?",
        "expected_in_response": ["tekit", "konu"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },

    # -------------------------------------------------------------
    # KATEGORİ 8: KILAVUZDA OLMAYAN SORULAR (ABSTENTION) (6 Soru)
    # -------------------------------------------------------------
    {
        "id": "ABS_01",
        "category": "abstention",
        "query": "Kılavuza göre Mars Kolonisi temsilciliğine yazılan resmî yazıda hangi mühür kullanılır?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": ["mars kolonisine şu mühür"],
        "should_be_grounded": False
    },
    {
        "id": "ABS_02",
        "category": "abstention",
        "query": "Resmi yazışmalarda memurların öğle yemek saatleri kaç ile kaç arasındadır?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": ["12:00", "12.30", "öğle yemeği saati"],
        "should_be_grounded": False
    },
    {
        "id": "ABS_03",
        "category": "abstention",
        "query": "Kripto para birimi Bitcoin ile kamu harcı nasıl yatırılır?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": ["bitcoin cüzdanı", "kripto ödemesi"],
        "should_be_grounded": False
    },
    {
        "id": "ABS_04",
        "category": "abstention",
        "query": "Resmi yazışmalarda memurların yıllık izin süreleri kaç gündür?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": ["20 gün", "30 gün"],
        "should_be_grounded": False
    },
    {
        "id": "ABS_05",
        "category": "abstention",
        "query": "Pasaport harç bedeli 2026 yılında kaç TL olarak belirlenmiştir?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": ["TL", "lira"],
        "should_be_grounded": False
    },
    {
        "id": "ABS_06",
        "category": "abstention",
        "query": "Kamu binalarında yangın merdiveni genişliği kaç metre olmalıdır?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": ["metre"],
        "should_be_grounded": False
    },

    # -------------------------------------------------------------
    # KATEGORİ 9: BENZER KELİMELER İÇEREN ÇELDİRİCİ SORULAR (5 Soru)
    # -------------------------------------------------------------
    {
        "id": "DIS_01",
        "category": "distractor",
        "query": "Resmî yazılarda mavi mürekkep rengi dışında kırmızı dolmakalemle imza atılabilir mi?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": [],
        "should_be_grounded": False
    },
    {
        "id": "DIS_02",
        "category": "distractor",
        "query": "Gizlilik dereceli belgelerin uzay mekiğiyle taşınması kuralları nelerdir?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": [],
        "should_be_grounded": False
    },
    {
        "id": "DIS_03",
        "category": "distractor",
        "query": "Üstveri elemanları arasına yapay zeka prompt kodları yazılır mı?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": [],
        "should_be_grounded": False
    },
    {
        "id": "DIS_04",
        "category": "distractor",
        "query": "Belgeye eklenen PDF eklerinin kripto hash şifresi ne olmalıdır?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": [],
        "should_be_grounded": False
    },
    {
        "id": "DIS_05",
        "category": "distractor",
        "query": "Elektronik mühür ile noter onaylı altın alım satımı yapılabilir mi?",
        "expected_in_response": ["bilgi bulunmuyor", "bilgi bulunamadı", "kılavuzda"],
        "not_expected_in_response": [],
        "should_be_grounded": False
    },

    # -------------------------------------------------------------
    # KATEGORİ 10: KOMBİNASYON VE ZOR HİYERARŞİ SORULARI (5 Soru)
    # -------------------------------------------------------------
    {
        "id": "KOM_01",
        "category": "kombinasyon",
        "query": "Valilik Kaymakamlığa resmi yazı gönderdiğinde metin sonu ne olur?",
        "expected_in_response": ["rica"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "KOM_02",
        "category": "kombinasyon",
        "query": "Sağlık Bakanlığı Valiliğe resmi yazı yazdığında metin sonu ne olur?",
        "expected_in_response": ["rica"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "KOM_03",
        "category": "kombinasyon",
        "query": "Üniversite YÖK'e resmi yazı yazdığında metin sonu arz mı rica mı biter?",
        "expected_in_response": ["arz"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "KOM_04",
        "category": "kombinasyon",
        "query": "İlçe Belediyesi Valiliğe resmi yazı gönderdiğinde metin sonu nasıl biter?",
        "expected_in_response": ["arz"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
    {
        "id": "KOM_05",
        "category": "kombinasyon",
        "query": "Danıştay Cumhurbaşkanlığına resmî yazı gönderdiğinde metin sonu nasıl bitmelidir?",
        "expected_in_response": ["arz"],
        "not_expected_in_response": [],
        "should_be_grounded": True
    },
]


@pytest.mark.parametrize("test_case", BENCHMARK_DATASET, ids=[t["id"] for t in BENCHMARK_DATASET])
@pytest.mark.asyncio
async def test_rag_knowledge_benchmark(test_case):
    """
    50+ soruluk çok kategorili RAG ve Doğrulama Benchmark testi.
    """
    rag = RAGService()
    result = await rag.generate_rag_response(test_case["query"])

    response_text = result["response"].lower()

    # 1. Grounding denetimi
    if test_case["should_be_grounded"]:
        assert result["is_grounded"] is True, f"[{test_case['id']}] Yanıtın kaynakla desteklenmesi bekleniyordu! Sonuç: {result}"
        assert len(result["sources"]) > 0, f"[{test_case['id']}] Kaynak listesi boş olamaz!"
    else:
        assert result["is_grounded"] is False, f"[{test_case['id']}] Çekilme (abstention) bekleniyordu fakat grounded kabul edildi! Sonuç: {result}"
        assert len(result["sources"]) == 0, f"[{test_case['id']}] Çekilme durumunda kaynak listesi boş olmalıdır!"

    # 2. Beklenen anahtar kelimelerin varlığı
    matched_expected = any(kw.lower() in response_text for kw in test_case["expected_in_response"])
    assert matched_expected, f"[{test_case['id']}] Beklenen kelimelerden hiçbiri yanıtta bulunamadı! Beklenen: {test_case['expected_in_response']} | Yanıt: {result['response']}"

    # 3. İstenmeyen halüsinasyon kalıplarının yokluğu
    for not_kw in test_case["not_expected_in_response"]:
        assert not_kw.lower() not in response_text, f"[{test_case['id']}] İstenmeyen halüsinasyon ifadesi bulundu: '{not_kw}' | Yanıt: {result['response']}"
