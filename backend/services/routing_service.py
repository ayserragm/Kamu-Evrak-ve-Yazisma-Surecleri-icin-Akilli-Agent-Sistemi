import re
from typing import Any
from backend.schemas.draft import RoutingRecommendation


class RoutingService:
    """
    T.C. Kamu İdareleri ve Yerel Yönetimler Birim Yönlendirme Servisi (Routing Engine).
    Evrakın konusu, çıkarılan varlıklar, anahtar kelimeler ve talep edilen eylemlere
    göre en yetkili birimi/müdürlüğü deterministik ve kural tabanlı olarak belirler.
    """

    DEPARTMENT_RULES: list[dict[str, Any]] = [
        {
            "department": "İmar ve Şehircilik Müdürlüğü",
            "keywords": [
                "imar", "yapı ruhsatı", "yapı kullanım", "iskan", "plan tadilatı",
                "kentsel dönüşüm", "parsel", "ada", "kat mülkiyeti", "kaçak yapı",
                "yıkım", "mimari proje", "zemin etüdü", "harita"
            ],
            "reason": "Evrak konusu imar, ruhsatlandırma, yapı denetimi veya şehir planlama iş ve işlemlerini içermektedir."
        },
        {
            "department": "Fen İşleri Müdürlüğü",
            "keywords": [
                "yol", "asfalt", "kaldırım", "altyapı", "kazı", "kanalizasyon",
                "yağmur suyu", "menfez", "istinat duvarı", "parke taşı", "bordür",
                "bakım onarım", "köprü", "inşaat", "aydınlatma", "park", "lamba"
            ],
            "reason": "Evrak içeriği yol, altyapı, asfaltlama, aydınlatma, park veya fen işleri teknik uygulamalarını kapsamaktadır."
        },
        {
            "department": "Hukuk İşleri Müdürlüğü",
            "keywords": [
                "dava", "mahkeme", "hukuki görüş", "icra", "müzekkere", "savcılık",
                "tazminat", "vekaletname", "arabuluculuk", "ihtarname", "tebligat",
                "hâkimlik", "duruşma", "adli"
            ],
            "reason": "Evrak adli/idari yargı süreci, mahkeme yazışması veya hukuki mütalaa gerektiren bir konudur."
        },
        {
            "department": "Mali Hizmetler Müdürlüğü",
            "keywords": [
                "bütçe", "vergi", "harç", "ödeme", "muhasebe", "fatura", "tahsilat",
                "tahakkuk", "emlak vergisi", "çtv", "kesin hesap", "maliye", "ödenek",
                "banka hesabı", "teminat"
            ],
            "reason": "Evrak mali işlemler, vergi/harç tarhı, ödeme, fatura veya muhasebe kaydı içermektedir."
        },
        {
            "department": "Zabıta Müdürlüğü",
            "keywords": [
                "zabıta", "denetim", "pazar yeri", "işyeri açma", "ruhsat denetimi",
                "seyyar satıcı", "kaldırım işgali", "gürültü kirliliği", "fahiş fiyat",
                "etiket denetimi", "mühürleme", "men cezası"
            ],
            "reason": "Evrak kamusal alan düzeni, iş yeri/fiyat denetimi veya zabıta yaptırımı kapsamındadır."
        },
        {
            "department": "İnsan Kaynakları ve Eğitim Müdürlüğü",
            "keywords": [
                "personel", "özlük", "izin", "atama", "tayin", "terfi", "sicil",
                "emeklilik", "staj", "hizmet içi eğitim", "sendika", "kadro", "disiplin"
            ],
            "reason": "Evrak personel özlük hakları, staj, izin, atama veya insan kaynakları sürecine ilişkindir."
        },
        {
            "department": "Basın Yayın ve Halkla İlişkiler Müdürlüğü",
            "keywords": [
                "bilgi edinme", "cimer", "açık kapı", "basın", "duyuru", "halkla ilişkiler",
                "anket", "haber", "sosyal medya", "bülten"
            ],
            "reason": "Evrak vatandaş başvurusu (CİMER/Açık Kapı), bilgi edinme veya halkla ilişkiler koordinasyonuna tabidir."
        },
        {
            "department": "Çevre Koruma ve Kontrol Müdürlüğü",
            "keywords": [
                "çevre", "atık", "geri dönüşüm", "çöp", "katı atık", "hava kirliliği",
                "su kirliliği", "haşere", "ilaçlama", "moloz", "budama atığı"
            ],
            "reason": "Evrak çevre sağlığı, atık yönetimi, ilaçlama veya kirlilik denetimini konu almaktadır."
        },
        {
            "department": "Sosyal Yardım İşleri Müdürlüğü",
            "keywords": [
                "sosyal yardım", "gıda yardımı", "burs", "yakacak yardımı", "ihtiyaç sahibi",
                "engelli hizmeti", "yaşlı destek", "aşevi", "maddi yardım"
            ],
            "reason": "Evrak sosyal destek, ayni/nakdi yardım veya dezavantajlı vatandaş başvurusudur."
        },
        {
            "department": "Sağlık İşleri Müdürlüğü",
            "keywords": [
                "sağlık", "poliklinik", "cenaze", "defin", "mezarlık", "veteriner",
                "sokak hayvanı", "hayvan", "kısırlaştırma", "aşı", "hasta nakil", "ambulans"
            ],
            "reason": "Evrak halk sağlığı, defin/mezarlık hizmeti veya veterinerlik işlerini ilgilendirmektedir."
        },
        {
            "department": "Yazı İşleri Müdürlüğü",
            "keywords": [
                "genel evrak", "arşiv", "dağıtım", "kayıt", "encümen kararı",
                "meclis kararı", "yazışma", "havale", "intikal", "resmî yazı"
            ],
            "reason": "Evrak genel idari yazışma, meclis/encümen kararı veya kurumlar arası koordinasyon kapsamındadır."
        }
    ]

    def recommend_department(
        self,
        document_text: str,
        subject: str | None = None,
        extracted_entities: list[Any] | None = None
    ) -> RoutingRecommendation:
        """
        Evrak içeriğini ve çıkarılan varlıkları analiz ederek en uygun birimi önerir.
        """
        combined_text = f"{subject or ''} {document_text}".lower()
        entity_values = [getattr(e, 'value', str(e)).lower() for e in (extracted_entities or [])]
        all_text = f"{combined_text} {' '.join(entity_values)}"

        best_dept = "Yazı İşleri Müdürlüğü"
        best_reason = "Genel evrak ve idari koordinasyon birimi."
        best_score = 0
        supporting_entities: list[str] = []

        for rule in self.DEPARTMENT_RULES:
            matches = [kw for kw in rule["keywords"] if re.search(r"\b" + re.escape(kw) + r"\w*", all_text, re.IGNORECASE)]
            score = len(matches)
            if score > best_score:
                best_score = score
                best_dept = rule["department"]
                best_reason = rule["reason"]
                supporting_entities = matches


        # Güven skoru hesaplama
        if best_score >= 3:
            confidence = 0.95
            requires_confirmation = False
        elif best_score >= 1:
            confidence = 0.85
            requires_confirmation = False
        else:
            # Eşleşme yoksa Yazı İşleri Müdürlüğü fallback
            confidence = 0.60
            requires_confirmation = True
            best_dept = "Yazı İşleri Müdürlüğü"
            best_reason = "Konuyla doğrudan eşleşen özel birim bulunamadığından genel koordinasyon için Yazı İşleri Müdürlüğü önerilmiştir."

        return RoutingRecommendation(
            department=best_dept,
            reason=best_reason,
            confidence=confidence,
            supporting_entities=supporting_entities,
            requires_human_confirmation=requires_confirmation
        )
