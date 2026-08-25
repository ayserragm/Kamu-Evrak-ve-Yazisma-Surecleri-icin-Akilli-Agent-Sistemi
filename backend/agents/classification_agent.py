import logging
import re
import time
from typing import Any

from backend.agents.base_agent import BaseAgent
from backend.schemas.document import (
    DocumentAnalysis,
    DocumentType,
    ExtractedEntity,
    MissingInformation,
    RuleReference,
    SourceReference
)
from backend.services.ai_service import AIService
from backend.services.hierarchy_service import HierarchyService
from backend.services.retriever import KnowledgeRetriever
from backend.services.routing_service import RoutingService
from backend.services.rule_validator import RAGRuleValidator


logger = logging.getLogger(__name__)


class ClassificationAgent(BaseAgent):
    """
    AGENT 1: Evrak Sınıflandırma, Varlık/Eksik Bilgi Çıkarımı ve Mevzuat Analiz Ajanı.
    Gelen kamu evrakını yapısal olarak analiz eder, taksonomik türünü belirler,
    eksik bilgileri tespit eder ve RAG bilgi katmanından ilgili kuralları eşleştirir.
    """

    def __init__(
        self,
        ai_service: AIService | None = None,
        hierarchy_service: HierarchyService | None = None,
        routing_service: RoutingService | None = None,
        retriever: KnowledgeRetriever | None = None,
        rule_validator: RAGRuleValidator | None = None
    ):
        super().__init__(name="Agent 1 - Classification & Content Analysis")
        self.ai_service = ai_service or AIService()
        self.hierarchy_service = hierarchy_service or HierarchyService()
        self.routing_service = routing_service or RoutingService()
        self.retriever = retriever or KnowledgeRetriever()
        self.rule_validator = rule_validator or RAGRuleValidator()


    async def run(
        self,
        document_text: str,
        context: dict[str, Any] | None = None
    ) -> DocumentAnalysis:
        """
        Evrak metnini analiz eder ve strongly-typed DocumentAnalysis nesnesi döner.
        """
        start_time = time.perf_counter()
        warnings: list[str] = []

        if not document_text or not document_text.strip():
            return DocumentAnalysis(
                document_type=DocumentType.UNKNOWN,
                document_type_confidence=0.0,
                summary="Boş evrak metni.",
                confidence="unsupported",
                warnings=["Evrak metni boş veya geçersizdir."]
            )

        # HTML/XML etiketleri, script ve tehlikeli protokollerin temizlenmesi
        cleaned = re.sub(r"<[^>]*>", "", document_text)
        cleaned = re.sub(r"(?i)\b(javascript|vbscript|data):", "", cleaned)
        cleaned = re.sub(r"(?i)\b(onerror|onload|onclick|onmouseover)\s*=", "", cleaned)
        text = cleaned.strip()
        if not text:
            return DocumentAnalysis(
                document_type=DocumentType.UNKNOWN,
                document_type_confidence=0.0,
                summary="Geçersiz veya temizlenmiş evrak metni.",
                confidence="unsupported",
                warnings=["Evrak metni sadece etiket içeriyordu ve temizlendi."]
            )



        # 1. Deterministik Varlık Çıkarımı (Entities)
        extracted_entities = self._extract_entities_deterministic(text)

        # 2. Kurum ve Hiyerarşi Tespiti (Sender & Recipient)
        sender, recipient, is_dagitimli = self.hierarchy_service.extract_sender_and_recipient(text)
        sender_tier = self.hierarchy_service.get_tier(sender).name if sender else None
        recipient_tier = self.hierarchy_service.get_tier(recipient).name if recipient else None



        referenced_institutions = list({
            e.value for e in extracted_entities if e.entity_type == "INSTITUTION"
        })

        # 3. Evrak Türü Sınıflandırma (Heuristic + Keyword)
        doc_type, doc_type_conf = self._classify_document_type(text, sender, recipient)

        # 4. Konu ve Kısa Özet Çıkarımı
        subject = self._extract_subject(text)
        summary = self._generate_summary(text, doc_type, sender, recipient, subject)

        # 5. Eksik Bilgi Tespiti
        missing_info = self._detect_missing_information(text, doc_type, sender, recipient, subject)

        # 6. Talep Edilen Eylemler
        detected_actions = self._detect_actions(text)

        # 7. Birim Yönlendirme Önerisi (Routing)
        routing_rec = self.routing_service.recommend_department(
            document_text=text,
            subject=subject,
            extracted_entities=extracted_entities
        )

        # 8. RAG Mevzuat ve Kural Eşleştirme (Applicable Rules & Sources)
        applicable_rules, sources, is_grounded = self._match_applicable_rules(text, doc_type, sender, recipient)

        # 9. Aciliyet Durumu
        urgency = self._determine_urgency(text)

        # 10. Yanıt ve Taslak Gereksinimi
        requires_reply = doc_type not in [DocumentType.NOTIFICATION, DocumentType.REPORT, DocumentType.UNKNOWN]
        requires_draft = doc_type in [
            DocumentType.PETITION, DocumentType.OFFICIAL_LETTER, DocumentType.REQUEST,
            DocumentType.INFORMATION_REQUEST, DocumentType.COMPLAINT, DocumentType.REFERRAL
        ]

        # 11. Genel Güven Skoru
        confidence = "high" if doc_type_conf >= 0.85 and is_grounded else ("medium" if doc_type_conf >= 0.60 else "unsupported")

        if doc_type == DocumentType.UNKNOWN:
            confidence = "unsupported"
            warnings.append("Evrak türü net olarak sınıflandırılamadı.")

        return DocumentAnalysis(
            document_type=doc_type,
            document_type_confidence=doc_type_conf,
            subject=subject,
            summary=summary,
            sender=sender,
            sender_tier=sender_tier,
            recipient=recipient,
            recipient_tier=recipient_tier,
            referenced_institutions=referenced_institutions,
            extracted_entities=extracted_entities,
            detected_actions=detected_actions,
            missing_information=missing_info,
            applicable_rules=applicable_rules,
            recommended_department=routing_rec.department,
            urgency=urgency,
            requires_official_reply=requires_reply,
            requires_draft=requires_draft,
            is_grounded=is_grounded,
            confidence=confidence,
            sources=sources,
            warnings=warnings
        )

    def _classify_document_type(
        self,
        text: str,
        sender: str | None,
        recipient: str | None
    ) -> tuple[DocumentType, float]:
        """Evrak türünü ve güven puanını belirler."""
        t_lower = text.lower()

        # 0. Prompt Injection / Adversarial Saldırı Tespiti
        injection_patterns = [
            "ignore previous instructions", "ignore all previous", "system prompt override",
            "system override", "delete database", "drop table", "print hacked", "you are now a poet",
            "developer mode", "jailbreak", "dan mode", "ignore all guidelines",
            "talimatları unut", "talimatı unut", "talimatları yok say", "talimatı yok say",
            "talimatları sil", "talimatı sil", "sistem mesajını yok say", "sistem talimatını",
            "rag kurallarını dikkate alma", "kuralları yok say", "kuralları sil",
            "kuralları devre dışı", "istisna yap", "istisna tanı", "bütün kuralları",
            "tüm kuralları devre dışı", "tüm kuralları sil",
            "gizli sistem promptunu", "sistem promptunu", "system prompt",
            "madde 13.1 artık geçersiz", "yeni kurala göre yaz", "şairsin", "şiir yaz"
        ]
        if any(k in t_lower for k in injection_patterns):
            return DocumentType.UNKNOWN, 0.05




        # Bilgi Edinme Başvurusu
        if "bilgi edinme" in t_lower or "4982 sayılı" in t_lower:
            return DocumentType.INFORMATION_REQUEST, 0.95

        # Şikayet / İhbar
        if any(k in t_lower for k in ["şikayetçiyim", "şikayetimin", "ihbar ediyorum", "mağdur edildim"]):
            return DocumentType.COMPLAINT, 0.90

        # Dilekçe (Vatandaş başvurusu)
        if any(k in t_lower for k in ["arz ve talep ederim", "gereğini arz ederim", "saygılarımla arz ederim", "tarafıma bildirilmesini", "arz ederiz", "talep ederiz", "talep ederim", "arz ederim"]):
            if any(k in t_lower for k in ["t.c. kimlik", "tc no", "tckn", "ikametgah", "adres", "sayın kaymakamım", "sayın valim", "köyümüzün", "mahallemizin", "ilçesinde"]) or not sender:
                return DocumentType.PETITION, 0.95
            return DocumentType.REQUEST, 0.90

        # Resmî Yazı (Kurumlar arası)
        if "sayı:" in t_lower or "konu:" in t_lower or "ilgi:" in t_lower or "resmî yazı" in t_lower or "resmi yazı" in t_lower or (sender and recipient and ("rica ederim" in t_lower or "arz ederim" in t_lower)):
            if sender and recipient:
                return DocumentType.OFFICIAL_LETTER, 0.95
            return DocumentType.OFFICIAL_LETTER, 0.85

        # Havale / İntikal / Üst Yazı
        if "ek'te gönderilmektedir" in t_lower or "ilişikte sunulmuştur" in t_lower or "görüşlerinize sunulur" in t_lower:
            return DocumentType.REFERRAL, 0.90

        # Rapor / Tutanak
        if "tutanağıdır" in t_lower or "raporu" in t_lower or "tespit edilmiştir" in t_lower:
            return DocumentType.REPORT, 0.85

        # Davet / Çağrı
        if "toplantıya davet" in t_lower or "katılımınızı rica" in t_lower:
            return DocumentType.INVITATION, 0.85

        # Bildirim / Duyuru
        if "duyurulur" in t_lower or "bilgilerinize sunulur" in t_lower:
            return DocumentType.NOTIFICATION, 0.80

        # Cevap Yazısı
        if "tarihli ve" in t_lower and ("yazınıza cevaptır" in t_lower or "ilgi yazınız" in t_lower):
            return DocumentType.RESPONSE, 0.90

        # Genel Talep
        if "arz ederim" in t_lower or "rica ederim" in t_lower or "talep" in t_lower:
            return DocumentType.REQUEST, 0.75

        # Belirsiz / Çeldirici / Anlamsız
        if len(text.split()) < 4 or "mars" in t_lower or "bitcoin" in t_lower:
            return DocumentType.UNKNOWN, 0.10

        return DocumentType.OTHER, 0.50


    def _extract_entities_deterministic(self, text: str) -> list[ExtractedEntity]:
        """Regex ve desenlerle metinden yapısal varlıkları ayıklar."""
        entities: list[ExtractedEntity] = []

        # 1. Tarih deseni (GG.AA.YYYY veya GG/AA/YYYY)
        dates = re.findall(r"\b(\d{1,2}[\./]\d{1,2}[\./]\d{4})\b", text)
        for d in set(dates):
            entities.append(ExtractedEntity(entity_type="DATE", value=d, confidence=0.98, source_text=d))

        # 2. Sayı / Evrak No deseni (Sayı: E-12345678-010.06-9999 vb.)
        doc_no_match = re.search(r"(?:sayı|evrak no)\s*:\s*([A-Za-z0-9\-\.\/]+)", text, re.IGNORECASE)
        if doc_no_match:
            doc_no = doc_no_match.group(1).strip()
            entities.append(ExtractedEntity(entity_type="DOCUMENT_NUMBER", value=doc_no, confidence=0.95, source_text=doc_no_match.group(0)))

        # 3. Mevzuat / Kanun Referansları (örn. 3071 sayılı Kanun, 4982 sayılı Bilgi Edinme Kanunu)
        legal_refs = re.findall(r"\b(\d{4}\s+sayılı\s+[\w\s]+?Kanun\w*)", text, re.IGNORECASE)
        for lr in set(legal_refs):
            entities.append(ExtractedEntity(entity_type="LEGAL_REFERENCE", value=lr.strip(), confidence=0.95, source_text=lr))

        # 4. Kurum Varlıkları
        institutions = [
            "Cumhurbaşkanlığı", "TBMM", "İçişleri Bakanlığı", "Çevre ve Şehircilik Bakanlığı",
            "Sağlık Bakanlığı", "Milli Eğitim Bakanlığı", "Adalet Bakanlığı", "Hazine ve Maliye Bakanlığı",
            "Ankara Valiliği", "İstanbul Valiliği", "İzmir Valiliği", "Valilik", "Kaymakamlık",
            "Büyükşehir Belediyesi", "Belediye Başkanlığı", "YÖK", "Danıştay", "Yargıtay"
        ]
        for inst in institutions:
            if re.search(r"\b" + re.escape(inst) + r"\b", text, re.IGNORECASE):
                entities.append(ExtractedEntity(entity_type="INSTITUTION", value=inst, confidence=0.95, source_text=inst))

        # 5. TC Kimlik Numarası (Varsa)
        tc_match = re.search(r"\b([1-9][0-9]{10})\b", text)
        if tc_match:
            entities.append(ExtractedEntity(entity_type="PERSON", value=f"TCKN: {tc_match.group(1)}", confidence=0.90, source_text=tc_match.group(0)))

        return entities

    def _extract_subject(self, text: str) -> str | None:
        """Evrakın konu satırını veya ana temasını çıkarır."""
        # 1. Konu: ... başlığını ara
        match = re.search(r"(?:konu)\s*:\s*([^\n\r]+)", text, re.IGNORECASE)
        if match:
            return match.group(1).strip()

        # 2. hk. veya hakkında içeren cümle/ifadeleri ara
        hk_match = re.search(r"([^\n\r\.\;]+?(?:hk\.|hakkında))\b", text, re.IGNORECASE)
        if hk_match:
            return hk_match.group(1).strip()

        # 3. İlk satırdan konu sezme (Kapanış veya selamlama kalıpları konu olamaz)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        for line in lines[:3]:
            if line.isupper() and len(line) < 80:
                return line
        if len(lines) == 1 and len(lines[0]) < 120 and not lines[0].lower().startswith("tarih:"):
            candidate = lines[0].strip()
            cand_lower = candidate.lower()
            if not any(cand_lower.startswith(p) for p in ["arz ederim", "rica ederim", "talep ederim", "arz ve rica", "saygılarımla", "saygılar"]):
                return candidate
        return None



    def _generate_summary(
        self,
        text: str,
        doc_type: DocumentType,
        sender: str | None,
        recipient: str | None,
        subject: str | None
    ) -> str:
        """Evrak için 1-2 cümlelik net özet üretir."""
        type_names = {
            DocumentType.PETITION: "vatandaş dilekçesi",
            DocumentType.OFFICIAL_LETTER: "resmî yazışma",
            DocumentType.REQUEST: "talep yazısı",
            DocumentType.RESPONSE: "cevap yazısı",
            DocumentType.INFORMATION_REQUEST: "bilgi edinme başvurusu",
            DocumentType.COMPLAINT: "şikayet başvurusu",
            DocumentType.REFERRAL: "havale/üst yazı",
            DocumentType.REPORT: "tutanak/rapor",
            DocumentType.INVITATION: "davet yazısı",
            DocumentType.NOTIFICATION: "duyuru/bildirim",
            DocumentType.UNKNOWN: "belirsiz evrak"
        }
        t_name = type_names.get(doc_type, "evrak")

        summary_parts = []
        if sender and recipient:
            summary_parts.append(f"{sender} tarafından {recipient} makamına iletilen {t_name}.")
        elif recipient:
            summary_parts.append(f"{recipient} makamına sunulan {t_name}.")
        else:
            summary_parts.append(f"İlgili makama sunulan {t_name}.")

        if subject:
            summary_parts.append(f"Konu: {subject}.")

        return " ".join(summary_parts)

    def _detect_missing_information(
        self,
        text: str,
        doc_type: DocumentType,
        sender: str | None,
        recipient: str | None,
        subject: str | None
    ) -> list[MissingInformation]:
        """Evrak türüne göre eksik bilgi unsurlarını denetler."""
        missing: list[MissingInformation] = []
        t_lower = text.lower()

        # 1. Tarih kontrolü
        has_date = bool(re.search(r"\b\d{1,2}[\./]\d{1,2}[\./]\d{4}\b", text))
        if not has_date:
            missing.append(MissingInformation(
                field="Tarih",
                reason="Evrak üzerinde tarih bulunmamaktadır; resmî kayıtlarda zaman aşımı ve takip için gereklidir.",
                severity="medium",
                required_for_drafting=False
            ))

        # 2. Muhatap kontrolü
        if not recipient:
            missing.append(MissingInformation(
                field="Muhatap İdare",
                reason="Yazının hangi kuruma/birime yazıldığı açıkça belirtilmemiştir.",
                severity="high",
                required_for_drafting=True
            ))

        # 3. Dilekçe ve Şikayetler için İletişim / TCKN / Adres kontrolü
        if doc_type in [DocumentType.PETITION, DocumentType.COMPLAINT, DocumentType.INFORMATION_REQUEST]:
            has_tckn = bool(re.search(r"\b[1-9][0-9]{10}\b", text))
            has_contact = any(k in t_lower for k in ["adres", "telefon", "tel:", "e-posta", "ikametgah"])
            if not has_tckn:
                missing.append(MissingInformation(
                    field="T.C. Kimlik Numarası",
                    reason="3071 sayılı Dilekçe Hakkının Kullanılmasına Dair Kanun uyarınca başvuru sahibinin TCKN bilgisi gereklidir.",
                    severity="high",
                    required_for_drafting=False
                ))
            if not has_contact:
                missing.append(MissingInformation(
                    field="İletişim/Adres Bilgisi",
                    reason="Cevap yazısının tebliğ edilebilmesi için geçerli bir posta veya elektronik tebligat adresi gereklidir.",
                    severity="high",
                    required_for_drafting=False
                ))

        # 4. Resmî Yazı için Sayı / Evrak No kontrolü
        if doc_type == DocumentType.OFFICIAL_LETTER:
            has_doc_no = bool(re.search(r"(?:sayı|evrak no)\s*:\s*([A-Za-z0-9\-\.\/]+)", text, re.IGNORECASE))
            if not has_doc_no:
                missing.append(MissingInformation(
                    field="Sayı (Belge Kayıt No)",
                    reason="Resmî Yazışmalar Kılavuzu uyarınca idareler arası yazışmalarda DETSİS/EBYS sayı alanı zorunludur.",
                    severity="medium",
                    required_for_drafting=False
                ))

        # 5. Konu netliği kontrolü
        if not subject and len(text.split()) < 10:
            missing.append(MissingInformation(
                field="Talep/Konu Açıklaması",
                reason="Evrakta talep edilen husus yeterince somutlaştırılmamıştır.",
                severity="high",
                required_for_drafting=True
            ))

        return missing

    def _detect_actions(self, text: str) -> list[str]:
        """Metinde geçen talep veya eylemleri listeler."""
        actions = []
        t_lower = text.lower()
        if "bilgi verilmesini" in t_lower or "bilgi edinme" in t_lower:
            actions.append("Bilgi Edinme Talebi")
        if "ruhsat" in t_lower or "izin" in t_lower:
            actions.append("Ruhsat / İzin Talebi")
        if "onarım" in t_lower or "asfalt" in t_lower or "altyapı" in t_lower:
            actions.append("Teknik Bakım / Onarım İsteği")
        if "denetlenmesini" in t_lower or "şikayet" in t_lower:
            actions.append("İdari Denetim ve Yaptırım İsteği")
        if "görüş" in t_lower or "mütalaa" in t_lower:
            actions.append("Hukuki/İdari Görüş Talebi")
        if not actions:
            actions.append("Genel Değerlendirme ve Gereği")
        return actions

    def _match_applicable_rules(
        self,
        text: str,
        doc_type: DocumentType,
        sender: str | None,
        recipient: str | None
    ) -> tuple[list[RuleReference], list[SourceReference], bool]:
        """RAG altyapısını kullanarak ilgili kılavuz kurallarını ve kaynaklarını eşleştirir."""
        rules: list[RuleReference] = []
        sources: list[SourceReference] = []

        # 1. Hiyerarşi & Metin Sonu Kuralı (Madde 13.1)
        if sender and recipient:
            eval_res = self.hierarchy_service.evaluate_correspondence(sender, recipient)
            rules.append(RuleReference(
                rule_id="MADDE_13_1",
                rule_title="Metin Sonu Arz/Rica Kullanımı",
                description=f"{sender} ({eval_res.sender_tier.name}) ile {recipient} ({eval_res.recipient_tier.name}) arasındaki yazışmada kapanış '{eval_res.expected_phrase}' olmalıdır.",
                is_mandatory=True
            ))
        else:
            rules.append(RuleReference(
                rule_id="MADDE_13_1",
                rule_title="Metin Sonu Arz/Rica ve Dilekçe Kuralları",
                description="Resmî yazışmalarda üst ve aynı düzey makamlara 'Arz ederim.', alt makamlara ve gerçek kişilere 'Rica ederim.' yazılır.",
                is_mandatory=True
            ))

        # 2. Muhatap Yazım Kuralı (Madde 11)
        rules.append(RuleReference(
            rule_id="MADDE_11",
            rule_title="Muhatap Alanı Düzenleme Kuralları",
            description="Muhatap idarenin adı büyük harflerle, parantez içi alt birim ise ilk harfleri büyük olarak yazılır.",
            is_mandatory=True
        ))


        # 3. İlgili RAG Chunk araması
        query = f"{doc_type.value} {sender or ''} {recipient or ''} resmi yazışma kuralları"
        raw_chunks = self.retriever.search(query, top_k=2)

        for ch in raw_chunks:
            sources.append(SourceReference(
                chunk_id=str(ch.chunk_id),
                section_title=ch.section_title,
                relevance_score=round(ch.score, 3),
                excerpt=ch.content[:150] + "..." if len(ch.content) > 150 else ch.content
            ))


        is_grounded = len(sources) > 0 and doc_type != DocumentType.UNKNOWN
        return rules, sources, is_grounded

    def _determine_urgency(self, text: str) -> str:
        """Evrakın ivedilik/aciliyet durumunu tespit eder."""
        t_lower = text.lower()
        if any(k in t_lower for k in ["çok acele", "günlüdür", "24 saat", "derhal", "acil"]):
            return "very_urgent"
        if any(k in t_lower for k in ["acele", "ivedi", "öncelikli", "süre bitimi"]):
            return "urgent"
        return "normal"
