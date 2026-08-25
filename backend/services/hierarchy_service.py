import re
from dataclasses import dataclass
from enum import Enum


class InstitutionTier(Enum):
    CUMHURBASKANLIGI = 100
    TBMM_YARGI = 90
    BAKANLIK = 80
    VALILIK = 60
    BAGLI_KURULUS_MERKEZ = 60
    UNIVERSITE = 60
    BELEDIYE_BUYUKSEHIR = 55
    KAYMAKAMLIK = 40
    BELEDIYE_ILCE = 35
    ALT_BIRIM = 20
    OZEL_HUKUK = 10
    UNKNOWN = 0


@dataclass
class HierarchyDecision:
    sender: str
    recipient: str
    sender_tier: InstitutionTier
    recipient_tier: InstitutionTier
    expected_phrase: str  # "Arz ederim." | "Rica ederim." | "Arz ve rica ederim."
    rule_reference: str
    explanation: str


class HierarchyService:
    """
    Türkiye Cumhuriyeti kamu kurumları arasındaki idari hiyerarşiyi ve
    Resmî Yazışmalar Kılavuzu (Madde 13.1) arz/rica kurallarını modelleyen domain servisi.
    
    Bu servis:
    1. RAG yanıtlarının doğrulanmasında,
    2. İlerleyen fazlarda Agent 1 (Sınıflandırma) ve Agent 2 (Taslaklama & Yönlendirme)
       tarafından ortak mevzuat kural çözümleyicisi olarak kullanılacaktır.
    """

    # Kurum adı kalıpları ve Hiyerarşik Seviyeleri
    TIER_PATTERNS: list[tuple[re.Pattern, InstitutionTier]] = [
        (re.compile(r"\b(cumhurbaşkan|cumhurbaskan)\w*", re.IGNORECASE), InstitutionTier.CUMHURBASKANLIGI),
        (re.compile(r"\b(tbmm|türkiye büyük millet meclisi|yargıtay|danıştay|sayıştay|anayasa mahkemesi|mahkeme\w*|başsavcılık\w*)\b", re.IGNORECASE), InstitutionTier.TBMM_YARGI),
        (re.compile(r"\b(\w+ bakanlığı|\w+ bakanlıgı|bakanlık\w*|bakanlıgı)\b", re.IGNORECASE), InstitutionTier.BAKANLIK),
        (re.compile(r"\b(\w+ valiliği|\w+ valiligi|valilik\w*)\b", re.IGNORECASE), InstitutionTier.VALILIK),
        (re.compile(r"\b(yök|yükseköğretim kurulu|üniversite\w*|rektörlük\w*)\b", re.IGNORECASE), InstitutionTier.UNIVERSITE),
        (re.compile(r"\b(büyükşehir belediyesi|buyuksehir belediyesi)\b", re.IGNORECASE), InstitutionTier.BELEDIYE_BUYUKSEHIR),
        (re.compile(r"\b(\w+ kaymakamlığı|\w+ kaymakamlıgı|kaymakamlık\w*)\b", re.IGNORECASE), InstitutionTier.KAYMAKAMLIK),
        (re.compile(r"\b(\w+ belediyesi|belediye\w*)\b", re.IGNORECASE), InstitutionTier.BELEDIYE_ILCE),
        (re.compile(r"\b(şube müdürlüğü|sube mudurlugu|ilçe müdürlüğü|ilce mudurlugu|servis\w*|şeflik\w*)\b", re.IGNORECASE), InstitutionTier.ALT_BIRIM),
        (re.compile(r"\b(şirket\w*|holding\w*|limited\w*|anonim şirket\w*|dernek\w*|vakıf\w*|tüzel kişi\w*|özel sektör|vatandaş\w*)\b", re.IGNORECASE), InstitutionTier.OZEL_HUKUK),
    ]

    @classmethod
    def get_tier(cls, name: str) -> InstitutionTier:
        """Verilen kurum/birim ismine göre hiyerarşi kademesini belirler."""
        if not name:
            return InstitutionTier.UNKNOWN
        for pattern, tier in cls.TIER_PATTERNS:
            if pattern.search(name):
                return tier
        return InstitutionTier.UNKNOWN

    @classmethod
    def extract_sender_and_recipient(cls, query: str) -> tuple[str | None, str | None, bool]:
        """
        Sorgu içerisinden gönderen ve muhatap kurumları ve dağıtımlı olup olmadığını tespit eder.
        Örnek: 'Valilik Cumhurbaşkanlığına arz mı eder rica mı eder?' -> ('Valilik', 'Cumhurbaşkanlığı', False)
        """
        is_dagitimli = bool(re.search(r"\b(dağıtımlı|dagitimli|birden fazla|üst ve alt)\b", query, re.IGNORECASE))
        cleaned = query.strip()
        lower_query = cleaned.replace("İ", "i").replace("I", "ı").lower()

        # Temel kamu kurum terimlerini bul (Türkçe ses olayları: k -> ğ uyumlu)
        keywords = [
            (r"\bcumhurbaşkan\w*|\bcumhurbaskan\w*", "Cumhurbaşkanlığı"),
            (r"\b(tbmm|türkiye büyük millet meclisi)\b", "TBMM"),
            (r"\b(yargıtay|danıştay|sayıştay|anayasa mahkemesi|mahkeme\w*|başsavcılık\w*|başsavcılığ\w*)\b", "TBMM / Yargı"),
            (r"\biçişleri bakanlığ\w*|\biçişleri bakanlık\w*|\bicisleri bakanlig\w*", "İçişleri Bakanlığı"),
            (r"\bmill[iî] eğitim bakanlığ\w*|\bmeb\b", "Millî Eğitim Bakanlığı"),
            (r"\bsağlık bakanlığ\w*|\bsaglik bakanlig\w*", "Sağlık Bakanlığı"),
            (r"\badalet bakanlığ\w*", "Adalet Bakanlığı"),
            (r"\bdışişleri bakanlığ\w*|\bdisisleri bakanlig\w*", "Dışişleri Bakanlığı"),
            (r"\bbakanlık\w*|\bbakanlığ\w*|\bbakanlik\w*|\bbakanlig\w*", "Bakanlık"),
            (r"\bvalilik\w*|\bvaliliğ\w*|\bvalilig\w*", "Valilik"),
            (r"\bkaymakamlık\w*|\bkaymakamlığ\w*|\bkaymakamlik\w*|\bkaymakamlig\w*", "Kaymakamlık"),
            (r"\byök\b|\byükseköğretim kurulu\b|\byuksekogretim kurulu\b", "YÖK"),
            (r"\büniversite\w*|\buniversite\w*|\brektörlük\w*|\brektörlüğ\w*|\brektorluk\w*", "Üniversite"),
            (r"\bbüyükşehir belediye\w*|\bbuyuksehir belediye\w*", "Büyükşehir Belediyesi"),
            (r"\bbelediye\w*", "Belediye"),
            (r"\bşube müdürlüğ\w*|\bşube müdürlük\w*|\bsube mudurlug\w*", "Şube Müdürlüğü"),
            (r"\bözel sektör|\bözel hukuk|\bşirket\w*|\bholding\w*|\btüzel kişi\w*|\bvatandaş\w*", "Özel Sektör / Tüzel Kişi"),
            (r"\büst makam\w*|\büst idare\w*|\bust makam\w*", "Üst Makam"),
            (r"\balt makam\w*|\balt idare\w*", "Alt Makam"),
            (r"\baynı düzey\w*|\baynı seviye\w*|\bayni duzey\w*", "Aynı Düzey Makam"),
        ]

        # Sorgudaki pozisyonlara göre kurumları sırala
        term_positions = []
        for pat_str, canonical in keywords:
            for match in re.finditer(pat_str, lower_query, re.IGNORECASE):
                # Çakışmaları önlemek için pozisyonu kaydet
                term_positions.append((match.start(), match.end(), canonical))

        # Başlangıç pozisyonuna göre sırala, uzun eşleşmeleri önceliklendir
        term_positions.sort(key=lambda x: (x[0], -(x[1] - x[0])))
        filtered_terms = []
        last_end = -1
        for start, end, canonical in term_positions:
            if start >= last_end:
                filtered_terms.append(canonical)
                last_end = end

        if len(filtered_terms) >= 2:
            sender = filtered_terms[0]
            recipient = filtered_terms[1]
            return sender, recipient, is_dagitimli
        elif len(filtered_terms) == 1:
            canonical = filtered_terms[0]
            if canonical in ["Üst Makam", "Aynı Düzey Makam"]:
                return "Alt/Aynı Makam", canonical, is_dagitimli
            elif canonical == "Alt Makam":
                return "Üst Makam", canonical, is_dagitimli
            
            # Tek kurum geçtiğinde yönelme eki (-e, -a, 'ne, 'na, makamına) varsa muhatap kabul et
            if any(k in lower_query for k in ["'ne", "'na", "ne,", "na,", "makamına", "valiliğine", "kaymakamlığına", "bakanlığına", "belediyesine"]):
                return None, canonical, is_dagitimli
            return canonical, None, is_dagitimli

        return None, None, is_dagitimli



    @classmethod
    def evaluate_correspondence(
        cls,
        sender_name: str,
        recipient_name: str,
        is_dagitimli: bool = False
    ) -> HierarchyDecision:
        """
        Gönderen ve muhatap arasındaki hiyerarşi ilişkisine göre
        Resmî Yazışmalar Kılavuzu'na uygun bitiş ifadesini ve açıklamasını üretir.
        """
        sender_tier = cls.get_tier(sender_name)
        recipient_tier = cls.get_tier(recipient_name)

        # 1. Dağıtımlı Yazılar (Üst, Aynı ve Alt makamlara ortak dağıtım)
        if is_dagitimli:
            return HierarchyDecision(
                sender=sender_name,
                recipient=recipient_name,
                sender_tier=sender_tier,
                recipient_tier=recipient_tier,
                expected_phrase="Arz ve rica ederim.",
                rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                explanation="Üst, aynı düzey ve alt makamlara birlikte dağıtımlı olarak yapılan yazışmalar 'Arz ve rica ederim.' veya 'Arz/rica ederim.' ibaresiyle bitirilmelidir."
            )

        # 2. Özel Hukuk Tüzel Kişileri (Şirketler, Dernekler, Vatandaşlar)
        if recipient_tier == InstitutionTier.OZEL_HUKUK:
            return HierarchyDecision(
                sender=sender_name,
                recipient=recipient_name,
                sender_tier=sender_tier,
                recipient_tier=recipient_tier,
                expected_phrase="Rica ederim.",
                rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                explanation="İdarelerin kamu niteliği olmayan gerçek ve tüzel kişiler ile yaptıkları resmî yazışmalar 'Rica ederim.' ibaresiyle bitirilmelidir."
            )

        # 3. Doğrudan "Üst Makam" / "Alt Makam" / "Aynı Düzey" ifadeleri
        if recipient_name == "Üst Makam" or (sender_name == "Alt/Aynı Makam" and recipient_name == "Üst Makam"):
            return HierarchyDecision(
                sender=sender_name,
                recipient=recipient_name,
                sender_tier=InstitutionTier.ALT_BIRIM,
                recipient_tier=InstitutionTier.BAKANLIK,
                expected_phrase="Arz ederim.",
                rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                explanation="Hiyerarşi yönünden üst ve aynı düzeydeki makamlarla yapılan yazışmalar 'Arz ederim.' ibaresiyle bitirilmelidir."
            )

        if recipient_name == "Alt Makam":
            return HierarchyDecision(
                sender=sender_name,
                recipient=recipient_name,
                sender_tier=InstitutionTier.BAKANLIK,
                recipient_tier=InstitutionTier.ALT_BIRIM,
                expected_phrase="Rica ederim.",
                rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                explanation="Hiyerarşi yönünden alt makamlarla yapılan yazışmalar 'Rica ederim.' ibaresiyle bitirilmelidir."
            )

        if recipient_name == "Aynı Düzey Makam":
            return HierarchyDecision(
                sender=sender_name,
                recipient=recipient_name,
                sender_tier=InstitutionTier.VALILIK,
                recipient_tier=InstitutionTier.VALILIK,
                expected_phrase="Arz ederim.",
                rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                explanation="İdare içinde veya idareler arasında aynı düzeydeki makamlarla yapılan yazışmalar 'Arz ederim.' ibaresiyle bitirilmelidir."
            )

        # 4. Cumhurbaşkanlığı Özel Durumları
        if sender_tier == InstitutionTier.CUMHURBASKANLIGI:
            if recipient_tier == InstitutionTier.TBMM_YARGI:
                return HierarchyDecision(
                    sender=sender_name,
                    recipient=recipient_name,
                    sender_tier=sender_tier,
                    recipient_tier=recipient_tier,
                    expected_phrase="Arz ederim.",
                    rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                    explanation="Cumhurbaşkanlığı tarafından Üst Yargı Kuruluşları, Mahkemeler ve TBMM'ye gönderilen yazılarda 'Arz ederim.' kullanılır."
                )
            else:
                return HierarchyDecision(
                    sender=sender_name,
                    recipient=recipient_name,
                    sender_tier=sender_tier,
                    recipient_tier=recipient_tier,
                    expected_phrase="Rica ederim.",
                    rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                    explanation="Cumhurbaşkanlığı tarafından (Üst Yargı Kuruluşları, Mahkemeler ve TBMM hariç) idarelere gönderilen belgelerde metnin sonu 'Rica ederim.' ifadesi ile bitirilir."
                )

        # 5. Cumhurbaşkanlığına bağlı kurumlar ile Bakanlıklar arası (Karşılıklı Arz)
        if (sender_tier == InstitutionTier.BAKANLIK and recipient_tier == InstitutionTier.CUMHURBASKANLIGI) or \
           (sender_tier == InstitutionTier.BAGLI_KURULUS_MERKEZ and recipient_tier == InstitutionTier.BAKANLIK):
            return HierarchyDecision(
                sender=sender_name,
                recipient=recipient_name,
                sender_tier=sender_tier,
                recipient_tier=recipient_tier,
                expected_phrase="Arz ederim.",
                rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                explanation="Mevzuatla hiyerarşi yönünden ast-üst ilişkisinin tanımlanmadığı durumlarda ve Cumhurbaşkanlığına bağlı kurumlar ile bakanlıklar arasında yapılan yazışmalarda metin sonu karşılıklı olarak 'Arz ederim.' ile bitirilmelidir."
            )

        # 6. Genel Kademeler Arası Karşılaştırma
        if sender_tier.value < recipient_tier.value:
            return HierarchyDecision(
                sender=sender_name,
                recipient=recipient_name,
                sender_tier=sender_tier,
                recipient_tier=recipient_tier,
                expected_phrase="Arz ederim.",
                rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                explanation=f"{sender_name}, üst makamı olan {recipient_name} muhatabına yazdığı resmî yazıyı 'Arz ederim.' ibaresiyle bitirmelidir."
            )
        elif sender_tier.value > recipient_tier.value:
            return HierarchyDecision(
                sender=sender_name,
                recipient=recipient_name,
                sender_tier=sender_tier,
                recipient_tier=recipient_tier,
                expected_phrase="Rica ederim.",
                rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                explanation=f"{sender_name}, hiyerarşik olarak alt makamı olan {recipient_name} muhatabına yazdığı resmî yazıyı 'Rica ederim.' ibaresiyle bitirmelidir."
            )
        else:
            return HierarchyDecision(
                sender=sender_name,
                recipient=recipient_name,
                sender_tier=sender_tier,
                recipient_tier=recipient_tier,
                expected_phrase="Arz ederim.",
                rule_reference="Resmî Yazışmalar Kılavuzu 13.1. Maddesi",
                explanation=f"Aynı düzeydeki makamlar ({sender_name} - {recipient_name}) arasındaki resmî yazışmalar 'Arz ederim.' ibaresiyle bitirilmelidir."
            )

    @classmethod
    def determine_closing_phrase(cls, sender: str, recipient: str, is_dagitimli: bool = False) -> str:
        """Gönderen ve muhataba göre deterministik resmî kapanış ifadesini döndürür."""
        decision = cls.evaluate_correspondence(sender_name=sender, recipient_name=recipient, is_dagitimli=is_dagitimli)
        return decision.expected_phrase

