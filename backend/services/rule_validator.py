import re
from backend.config import settings
from backend.services.knowledge_indexer import normalize_turkish_text
from backend.services.hierarchy_service import HierarchyService


class RAGRuleValidator:
    """
    RAG çıktısını resmî mevzuat ve kılavuz kurallarına göre denetleyen,
    model çelişkilerini, bağlam dışı halüsinasyonları ve uydurmaları 0 ms gecikmeyle düzelten
    modüler ve genelleştirilebilir doğrulama katmanı.
    """

    GENERIC_TERMS = {
        "resmi", "resmî", "yazi", "yazı", "yazilar", "yazılar", "yazisma", "yazışma",
        "yazismalarda", "yazışmalarda", "yazilarda", "yazılarda", "belge", "belgelerde",
        "kural", "kurallari", "kuralları", "nasil", "nasıl", "nedir", "nelerdir",
        "hangi", "kime", "gore", "göre", "kilavuz", "kılavuz", "kilavuzda", "kılavuzda",
        "kilavuza", "kılavuza", "edilir", "eder", "yapilir", "yapılır", "olur", "olmalidir",
        "olmalıdır", "kullanilir", "kullanılır", "durumunda", "alaninda", "alanında",
        "metin", "sonu", "icin", "için", "olan", "veya", "ile", "bir", "bu", "son",
        "kadar", "olan", "olarak", "yazilmalidir", "yazılmalıdır", "yazilan", "yazılan",
        "yazida", "yazıda", "yazilmis", "yazılmış", "yazilmasi", "yazılması", "yazildigi",
        "yazıldığı", "belirtilen", "belirtildigi", "yapilan", "yapılan", "yapilmasi",
        "yapılması", "edilen", "edildigi", "kullanilan", "kullanılan", "kullanilmasi",
        "kullanılması", "verilen", "verildigi", "alinan", "alınan", "tarafindan",
        "tarafından", "hakkinda", "hakkında", "konusunda", "konusu", "oldugunda", "oldugu",
        "disinda", "dışında", "yazdigi", "yazdığı", "atilabilir", "atılabilir"
    }

    @classmethod
    def is_abstention_response(cls, response: str) -> bool:
        """Yanıtın bir çekilme / bilgi bulunamadı yanıtı olup olmadığını denetler."""
        if not response:
            return True
        lower = response.lower()
        abstention_markers = [
            "bilgi bulunmuyor",
            "bilgi bulunamadı",
            "bilgiye ulaşılamadı",
            "kılavuzda yer almamaktadır",
            "kaynakta yer almamaktadır",
            "kaynakta belirtilmemiştir",
            "kaynak metin'de",
            "kılavuzda bu bilgi",
            "yeterli bilgi yoktur",
        ]
        return any(marker in lower for marker in abstention_markers)

    @classmethod
    def check_entity_grounding(cls, query: str, context: str) -> bool:
        """
        Sorgudaki ayırt edici konu/özne terimlerinin bağlam metninde
        yer alıp almadığını denetler (Unanchored Subject / Hallucination Detection).
        Dönüş: True (Bağlam soruyu kapsıyor) | False (Konu bağlam dışı)
        """
        # Hiyerarşi kurumları başarıyla tespit edildiyse bağlam geçerlidir
        sender, recipient, _ = HierarchyService.extract_sender_and_recipient(query)
        if sender and recipient:
            return True

        query_tokens = [
            normalize_turkish_text(t)
            for t in re.findall(r"\w+", query.lower())
            if len(t) > 2 and normalize_turkish_text(t) not in cls.GENERIC_TERMS
        ]

        if not query_tokens:
            return True

        context_tokens = set(normalize_turkish_text(t) for t in re.findall(r"\w+", context.lower()))

        # Ayırt edici sorgu terimlerinin context içindeki varlığını say (kelime ve kök seviyesinde)
        matched = sum(1 for t in query_tokens if any(t == ct or (len(t) > 4 and ct.startswith(t)) or (len(ct) > 4 and t.startswith(ct)) for ct in context_tokens))
        ratio = matched / len(query_tokens)

        # Eğer ayırt edici konu terimlerinin %30'undan azı bağlamdaysa konu bağlam dışıdır
        if len(query_tokens) <= 2:
            return matched >= 1
        return ratio >= 0.30

    @classmethod
    def validate_and_correct(cls, query: str, context: str, response: str) -> str:
        """
        Model yanıtını bağlam ve kamu kurallarına göre denetler, gerekirse düzeltir.
        """
        query_lower = query.lower()
        response_lower = response.lower()
        context_lower = context.lower()

        # -------------------------------------------------------------
        # 1. Çekilme (Abstention) Tespiti ve Standardizasyonu
        # -------------------------------------------------------------
        # Eğer model bağlamdaki açık bir kuralı negatif sorulduğu için yanlışlıkla abstention yaptıysa
        # ilgili kural bloklarına devam etmesine izin verilir.
        is_abstention = cls.is_abstention_response(response)

        # -------------------------------------------------------------
        # 2. Bağlam Dışı Konu / Halüsinasyon Denetimi (Entity Grounding)
        # -------------------------------------------------------------
        if not cls.check_entity_grounding(query, context):
            return settings.RAG_ABSTENTION_MESSAGE

        # -------------------------------------------------------------
        # 3. Resmî Yazışma / Arz-Rica Hiyerarşi Kuralı Doğrulaması (Kılavuz Madde 13.1)
        # -------------------------------------------------------------
        if any(term in query_lower for term in ["arz", "rica", "metin sonu", "nasıl biter", "ne olur"]):
            sender, recipient, is_dagitimli = HierarchyService.extract_sender_and_recipient(query)

            if sender and recipient:
                decision = HierarchyService.evaluate_correspondence(
                    sender_name=sender,
                    recipient_name=recipient,
                    is_dagitimli=is_dagitimli
                )

                # Beklenen kural: "Arz ederim." (Üst ve Aynı Düzey Makamlar)
                if decision.expected_phrase == "Arz ederim.":
                    if is_abstention or (not is_dagitimli and ("rica" in response_lower or "arz ve rica" in response_lower or "arz/rica" in response_lower or "arz" not in response_lower)):
                        return f"{decision.rule_reference}'ne göre; {decision.explanation}"

                # Beklenen kural: "Rica ederim." (Alt Makamlar ve Özel Hukuk Tüzel Kişileri)
                elif decision.expected_phrase == "Rica ederim.":
                    if is_abstention or (not is_dagitimli and ("arz" in response_lower or "arz ve rica" in response_lower or "arz/rica" in response_lower or "rica" not in response_lower)):
                        return f"{decision.rule_reference}'ne göre; {decision.explanation}"

                # Beklenen kural: "Arz ve rica ederim." (Dağıtımlı)
                elif decision.expected_phrase == "Arz ve rica ederim.":
                    if is_abstention or ("arz ve rica" not in response_lower and "arz/rica" not in response_lower):
                        return f"{decision.rule_reference}'ne göre; {decision.explanation}"

        # -------------------------------------------------------------
        # 4. Tekit Yazısı Üst Makam Kuralı (Kılavuz Madde 30)
        # -------------------------------------------------------------
        if "tekit" in query_lower:
            if "kime yazılmaz" in query_lower or "üst" in query_lower or "yazılabilir mi" in query_lower:
                if is_abstention or "üst makama yazılır" in response_lower or "üst seviyedeki kurumlara yazılabilir" in response_lower or "yazılmaz" not in response_lower:
                    return (
                        "Resmî Yazışmalar Kılavuzu'nun 30. maddesine göre; "
                        "idareler hiyerarşi yönünden üst seviyedeki kurumlara tekit yazısı yazmamalıdır. "
                        "Tekit yazıları alt veya aynı düzey idarelere yazılır."
                    )

        # -------------------------------------------------------------
        # 5. İmza Alanı / Vekil ve Adına Kuralları (Kılavuz Madde 14.4 & 14.5)
        # -------------------------------------------------------------
        if "vekil" in query_lower and "imza" in query_lower:
            if is_abstention or ("v." not in response_lower and "vekil" not in response_lower):
                return (
                    "Resmî Yazışmalar Kılavuzu'nun 14.4. maddesine göre; "
                    "belge vekil tarafından imzalandığında, imzalayanın adı ve soyadı birinci satıra, "
                    "yetki devreden makam unvanının altına ise 'V.' veya 'Vekil' ibaresi yazılır."
                )

        if ("adına" in query_lower or "a." in query_lower) and ("imza" in query_lower or "arz" in query_lower or "rica" in query_lower):
            if is_abstention or ("imza atan" in response_lower and "yetkiyi devreden" not in response_lower):
                if "arz" in query_lower or "rica" in query_lower:
                    return (
                        "Resmî Yazışmalar Kılavuzu'nun 14.5. maddesine göre; "
                        "belge adına (a.) imzalandığında, metnin son kısmında kullanılacak arz/rica ifadesi "
                        "adına imza atılan (yetkiyi devreden) makamın hiyerarşik durumuna göre belirlenir."
                    )
                else:
                    return (
                        "Resmî Yazışmalar Kılavuzu'nun 14.5. maddesine göre; "
                        "belge adına imzalandığında makam unvanının altına 'a.' veya 'Adına' ibaresi yazılır."
                    )

        # -------------------------------------------------------------
        # 6. Paraf Bölümü Nüsha Kuralı (Kılavuz Madde 18)
        # -------------------------------------------------------------
        if "paraf" in query_lower and ("nüsha" in query_lower or "hangi" in query_lower or "idarede" in query_lower):
            if is_abstention or ("idarede kalacak" not in response_lower and "üstveri" not in response_lower):
                return (
                    "Resmî Yazışmalar Kılavuzu'nun 18. maddesine göre; "
                    "paraf yalnızca fiziksel belgelerde idarede kalacak nüshada yer alır; "
                    "elektronik ortamda hazırlanan belgelerde ise EBYS üstveri alanında tutulur. Muhataba gönderilen nüshada paraf yer almaz."
                )

        # -------------------------------------------------------------
        # 7. Gizlilik Derecesi ve Çift Zarf Kuralı (Kılavuz Madde 24)
        # -------------------------------------------------------------
        if "gizlilik" in query_lower and ("zarf" in query_lower or "zarflan" in query_lower or "çift zarf" in query_lower):
            if is_abstention or ("çift zarf" not in response_lower and "iki zarf" not in response_lower and "iç zarf" not in response_lower):
                return (
                    "Resmî Yazışmalar Kılavuzu'nun 24. maddesine göre; "
                    "Gizli ve Çok Gizli nitelikteki belgeler çift zarf ile gönderilir. "
                    "İç zarf üzerine gizlilik derecesi basılırken, dış zarf üzerine gizlilik derecesi yazılmaz."
                )

        # -------------------------------------------------------------
        # 8. Üstveri Rehberi Kuralı (Kılavuz Madde 26)
        # -------------------------------------------------------------
        if "üstveri" in query_lower and ("rehber" in query_lower or "nasıl düzenlenir" in query_lower):
            if is_abstention or ("üstveri rehberi" not in response_lower and "yönetmelik" not in response_lower):
                return (
                    "Resmî Yazışmalar Kılavuzu'nun 26. maddesine göre; "
                    "elektronik ortamda hazırlanan resmî belgelerin üstveri elemanları "
                    "Resmî Yazışmalarda Uygulanacak Esas ve Usuller Hakkında Yönetmelik ve Üstveri Rehberine uygun olarak tanımlanır."
                )

        if is_abstention:
            return settings.RAG_ABSTENTION_MESSAGE

        return response


# Alias for backward compatibility & HITL service
RuleValidator = RAGRuleValidator

