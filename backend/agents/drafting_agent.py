import logging
import re
import time
from typing import Any

from backend.agents.base_agent import BaseAgent
from backend.schemas.document import DocumentAnalysis, DocumentType, RuleReference, SourceReference
from backend.schemas.draft import DraftResult, RoutingRecommendation
from backend.services.ai_service import AIService
from backend.services.hierarchy_service import HierarchyService, InstitutionTier
from backend.services.retriever import KnowledgeRetriever
from backend.services.routing_service import RoutingService
from backend.services.rule_validator import RAGRuleValidator

logger = logging.getLogger(__name__)


class DraftingAgent(BaseAgent):
    """
    AGENT 2: Resmî Yazı Taslaklama ve Birim Yönlendirme Ajanı.
    Agent 1'in ürettiği yapılandırılmış DocumentAnalysis verisini alarak;
    1. Hangi resmî yazının hazırlanması gerektiğini belirler,
    2. Yetkili birim/müdürlük yönlendirmesini yapar,
    3. HierarchyService ve Resmî Yazışmalar Kılavuzu kurallarına uygun taslak metin üretir,
    4. Kapanış ifadesi (Arz/Rica), Muhatap ve İmza kurallarını deterministik doğrular.
    """

    def __init__(
        self,
        ai_service: AIService | None = None,
        hierarchy_service: HierarchyService | None = None,
        routing_service: RoutingService | None = None,
        retriever: KnowledgeRetriever | None = None,
        rule_validator: RAGRuleValidator | None = None
    ):
        super().__init__(name="Agent 2 - Official Drafting & Routing")
        self.ai_service = ai_service or AIService()
        self.hierarchy_service = hierarchy_service or HierarchyService()
        self.routing_service = routing_service or RoutingService()
        self.retriever = retriever or KnowledgeRetriever()
        self.rule_validator = rule_validator or RAGRuleValidator()

    async def run(
        self,
        analysis: DocumentAnalysis,
        sender_context: str | None = None,
        context: dict[str, Any] | None = None
    ) -> DraftResult:
        """
        DocumentAnalysis girdisine göre resmî yazı taslağı ve birim yönlendirmesi üretir.
        """
        start_time = time.perf_counter()
        validation_errors: list[str] = []
        validation_warnings: list[str] = []
        applied_rules: list[RuleReference] = []
        sources: list[SourceReference] = []

        # 1. Bilinmeyen veya Taslak Gerektirmeyen Evrak Kontrolü (Abstention)
        if analysis.document_type == DocumentType.UNKNOWN:
            return DraftResult(
                draft_type="NONE",
                body="Evrak sınıflandırılamadığı veya kılavuz dışı olduğu için resmî yazı taslağı oluşturulamamıştır.",
                validation_errors=["Sınıflandırılamayan evrak için taslak üretilemez."],
                is_valid=False,
                is_grounded=False,
                confidence="unsupported"
            )

        # 2. Gönderen ve Muhatap Makamların Belirlenmesi
        if sender_context:
            current_sender = sender_context
            if analysis.sender and (current_sender.lower() in analysis.sender.lower() or analysis.sender.lower() in current_sender.lower()):
                draft_recipient = analysis.recipient or "İlgili Makam"
            else:
                draft_recipient = analysis.sender or analysis.recipient or "İlgili Makam"
        else:
            current_sender = analysis.recipient or "Valilik"
            draft_recipient = analysis.sender or "İlgili Makam / Başvuru Sahibi"
        
        # Eğer başvuran gerçek kişi/vatandaş ise muhatap formatı
        is_citizen = analysis.document_type in [DocumentType.PETITION, DocumentType.COMPLAINT, DocumentType.INFORMATION_REQUEST]
        if is_citizen and (not analysis.sender or "Sayın" in draft_recipient or "Vatandaş" in draft_recipient or "Başvuru Sahibi" in draft_recipient):
            person_entities = [e.value for e in analysis.extracted_entities if e.entity_type == "PERSON" and not e.value.startswith("TCKN")]
            draft_recipient = f"Sayın {person_entities[0]}" if person_entities else (draft_recipient if "Sayın" in draft_recipient else "Sayın Başvuru Sahibi")

        # 3. Kapanış İfadesi Belirleme (HierarchyService ile Deterministik Kural - Madde 13.1)
        if is_citizen or self.hierarchy_service.get_tier(draft_recipient) == InstitutionTier.OZEL_HUKUK:
            closing_phrase = "Rica ederim."
            applied_rules.append(RuleReference(
                rule_id="MADDE_13_1_OZEL",
                rule_title="Gerçek ve Tüzel Kişilere Yazışma Kuralı",
                description="İdarelerin gerçek kişilere ve kamu niteliği olmayan özel hukuk tüzel kişilerine yazdığı yazılar 'Rica ederim.' ile biter.",
                is_mandatory=True
            ))
        else:
            hierarchy_decision = self.hierarchy_service.evaluate_correspondence(current_sender, draft_recipient)
            closing_phrase = hierarchy_decision.expected_phrase
            applied_rules.append(RuleReference(
                rule_id="MADDE_13_1_HIYERARSI",
                rule_title="Hiyerarşik Kademeler Arası Metin Sonu Kuralı",
                description=f"{current_sender} ile {draft_recipient} arasındaki yazışmada Kılavuz Madde 13.1 uyarınca kapanış '{closing_phrase}' olmalıdır.",
                is_mandatory=True
            ))

        # 4. İlgi (References) Oluşturma
        references: list[str] = []
        doc_no = next((e.value for e in analysis.extracted_entities if e.entity_type == "DOCUMENT_NUMBER"), None)
        date_val = next((e.value for e in analysis.extracted_entities if e.entity_type == "DATE"), None)
        
        if doc_no and date_val:
            references.append(f"İlgi: {date_val} tarihli ve {doc_no} sayılı yazınız/başvurunuz.")
        elif date_val:
            references.append(f"İlgi: {date_val} tarihli başvurunuz.")
        elif doc_no:
            references.append(f"İlgi: {doc_no} kayıt numaralı başvurunuz.")

        # 5. Konu Başlığı (Subject)
        draft_subject = analysis.subject or f"{analysis.document_type.value} Konulu Başvuru Hk."
        if not draft_subject.upper().endswith("HK.") and not draft_subject.upper().endswith("HAKKINDA"):
            draft_subject = f"{draft_subject} Hk."

        # 6. Birim Yönlendirme (Routing)
        if analysis.recommended_department and analysis.recommended_department != "Yazı İşleri Müdürlüğü":
            routing_rec = RoutingRecommendation(
                department=analysis.recommended_department,
                reason=f"Evrak analizi kapsamında yetkili birim olarak {analysis.recommended_department} tespit edilmiştir.",
                confidence=0.95,
                supporting_entities=[e.value for e in analysis.extracted_entities],
                requires_human_confirmation=False
            )
        else:
            combined_text = f"{analysis.subject or ''} {analysis.summary} {' '.join(analysis.detected_actions)} {' '.join([e.value for e in analysis.extracted_entities])}"
            routing_rec = self.routing_service.recommend_department(
                document_text=combined_text,
                subject=analysis.subject,
                extracted_entities=analysis.extracted_entities
            )


        # 7. Resmî Yazı Gövdesi (Body) Üretimi
        body = self._generate_draft_body(
            analysis=analysis,
            current_sender=current_sender,
            draft_recipient=draft_recipient,
            routing_rec=routing_rec,
            references=references,
            closing_phrase=closing_phrase
        )

        # 8. İmza Sahibi Makam Unvanı
        signatory_title = self._determine_signatory_title(current_sender)

        # 9. Dağıtım ve Ekler
        attachments: list[str] = []
        if analysis.document_type in [DocumentType.REFERRAL, DocumentType.REPORT] or "ek" in (analysis.subject or "").lower() or "ek" in analysis.summary.lower():
            attachments.append("Ek-1: İlgili Evrak ve Belgeler (1 Adet)")

        distribution: list[str] = []
        if routing_rec.department:
            distribution.append(f"Gereği: {routing_rec.department}")
            distribution.append("Bilgi: Yazı İşleri Müdürlüğü")


        # 10. Kural ve Kalite Doğrulaması
        if not closing_phrase or closing_phrase not in ["Arz ederim.", "Rica ederim.", "Arz ve rica ederim."]:
            validation_errors.append("Geçersiz kapanış ifadesi tespit edildi.")

        # Eksik kritik bilgiler uyarısı
        high_missing = [m.field for m in analysis.missing_information if m.severity == "high"]
        if high_missing:
            validation_warnings.append(f"Gelen evrakta kritik eksik alanlar mevcuttur: {', '.join(high_missing)}")

        is_valid = len(validation_errors) == 0
        confidence = "high" if is_valid and analysis.is_grounded else ("medium" if is_valid else "unsupported")

        # RAG Kaynaklarını devral
        sources = analysis.sources

        return DraftResult(
            draft_type="OFFICIAL_LETTER" if not is_citizen else "CEVAP_YAZISI",
            sender=current_sender,
            recipient=draft_recipient,
            recipient_department=analysis.recommended_department,
            subject=draft_subject,
            body=body,
            closing_phrase=closing_phrase,
            signatory_title=signatory_title,
            attachments=attachments,
            references=references,
            distribution=distribution,
            routing_recommendation=routing_rec,
            applied_rules=applied_rules,
            validation_errors=validation_errors,
            validation_warnings=validation_warnings,
            is_valid=is_valid,
            is_grounded=analysis.is_grounded,
            confidence=confidence,
            sources=sources
        )

    def _generate_draft_body(
        self,
        analysis: DocumentAnalysis,
        current_sender: str,
        draft_recipient: str,
        routing_rec: RoutingRecommendation,
        references: list[str],
        closing_phrase: str
    ) -> str:
        """Kılavuz formatına uygun resmî yazı gövdesini oluşturur."""
        paragraphs: list[str] = []

        # 1. Giriş Paragrafı (İlgi referansı ve konu)
        if references:
            paragraphs.append(f"{references[0]}\n")
            paragraphs.append("İlgi kayıtlı başvurunuz/yazınız incelenmiştir.")
        else:
            paragraphs.append("Makamımıza intikal eden başvurunuz incelenmiştir.")

        # 2. Gelişme Paragrafı (Yapılan işlem ve birim sevki)
        if routing_rec.department:
            paragraphs.append(
                f"Bahse konu talep/işlem hakkında gerekli teknik ve idari incelemelerin yürütülmesi amacıyla evrak, "
                f"yetkili birim olan {routing_rec.department}'ne sevk edilmiştir."
            )

        if analysis.detected_actions:
            actions_text = ", ".join(analysis.detected_actions)
            paragraphs.append(f"İşlem kapsamında öngörülen hususlar ({actions_text}) mevzuat çerçevesinde değerlendirilmektedir.")

        # 3. Sonuç ve Kapanış
        paragraphs.append(f"Bilgilerinizi ve gereğini {closing_phrase.lower()}")

        return "\n\n".join(paragraphs)

    def _determine_signatory_title(self, sender: str) -> str:
        """Gönderen makama göre yetkili imza unvanını belirler."""
        sender_lower = sender.lower()
        if "valilik" in sender_lower or "valiliği" in sender_lower:
            return "Vali a.\nVali Yardımcısı"
        if "bakanlık" in sender_lower or "bakanlığı" in sender_lower:
            return "Bakan a.\nGenel Müdür"
        if "kaymakamlık" in sender_lower or "kaymakamlığı" in sender_lower:
            return "Kaymakam"
        if "belediye" in sender_lower:
            return "Belediye Başkanı a.\nBaşkan Yardımcısı"
        if "cumhurbaşkan" in sender_lower:
            return "Cumhurbaşkanı a.\nİdari İşler Başkanı"
        return "Yetkili Makam"
