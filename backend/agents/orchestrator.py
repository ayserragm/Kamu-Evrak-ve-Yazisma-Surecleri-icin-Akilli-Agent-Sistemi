import logging
import time
import uuid
from typing import Any

from backend.agents.base_agent import BaseAgent
from backend.agents.classification_agent import ClassificationAgent
from backend.agents.drafting_agent import DraftingAgent
from backend.schemas.document import DocumentAnalysis, DocumentType, SourceReference
from backend.schemas.draft import (
    AgentExecutionTrace,
    DraftResult,
    ProcessRequest,
    ProcessResponse,
    RoutingRecommendation,
    WorkflowState
)
from backend.services.hierarchy_service import HierarchyService
from backend.services.rule_validator import RAGRuleValidator

logger = logging.getLogger(__name__)


class OrchestratorAgent(BaseAgent):
    """
    AGENT 3: Orkestrasyon ve Kalite Kapısı Süpervizör Ajanı (Supervisor & State Machine).
    Uçtan uca kamu evrak akışını yönetir:
    1. Giriş denetimi ve güvenlik izolasyonu (State: RECEIVED -> ANALYZING),
    2. Agent 1 (Sınıflandırma ve İçerik Analizi) yürütümü,
    3. Quality Gate 1: Analiz kalitesi, eksik bilgi ve çekilme (Abstention) denetimi,
    4. Agent 2 (Resmî Yazı Taslaklama ve Birim Yönlendirme) yürütümü,
    5. Quality Gate 2: Hiyerarşi (Madde 13.1), 11 kamu birimi ve Pydantic validasyonu,
    6. Human-in-the-Loop (İnsan inceleme) bayraklarının belirlenmesi,
    7. Nihai yapılandırılmış ProcessResponse çıktısının üretilmesi (State: COMPLETED).
    """

    ALLOWED_DEPARTMENTS: set[str] = {
        "İmar ve Şehircilik Müdürlüğü",
        "Fen İşleri Müdürlüğü",
        "Hukuk İşleri Müdürlüğü",
        "Mali Hizmetler Müdürlüğü",
        "Zabıta Müdürlüğü",
        "İnsan Kaynakları ve Eğitim Müdürlüğü",
        "Basın Yayın ve Halkla İlişkiler Müdürlüğü",
        "Çevre Koruma ve Kontrol Müdürlüğü",
        "Sosyal Yardım İşleri Müdürlüğü",
        "Sağlık İşleri Müdürlüğü",
        "Yazı İşleri Müdürlüğü"
    }

    VALID_CLOSING_PHRASES: set[str] = {
        "Arz ederim.",
        "Rica ederim.",
        "Arz ve rica ederim."
    }

    def __init__(
        self,
        classification_agent: ClassificationAgent | None = None,
        drafting_agent: DraftingAgent | None = None,
        hierarchy_service: HierarchyService | None = None,
        rule_validator: RAGRuleValidator | None = None,
        max_retries: int = 2
    ):
        super().__init__(name="Agent 3 - Orchestrator Supervisor", max_retries=max_retries)
        self.classification_agent = classification_agent or ClassificationAgent()
        self.drafting_agent = drafting_agent or DraftingAgent()
        self.hierarchy_service = hierarchy_service or HierarchyService()
        self.rule_validator = rule_validator or RAGRuleValidator()

    async def run(
        self,
        request: ProcessRequest | str,
        sender_context: str | None = None,
        context: dict[str, Any] | None = None
    ) -> ProcessResponse:
        """
        Gelen evrakı uçtan uca işler ve eksiksiz ProcessResponse döner.
        """
        start_total = time.perf_counter()
        workflow_id = f"WF-{uuid.uuid4().hex[:8].upper()}"
        execution_traces: list[AgentExecutionTrace] = []
        review_reasons: list[str] = []
        needs_human_review = False

        # 1. İstek Nesnesini Standardize Et (STATE: RECEIVED)
        current_state = WorkflowState.RECEIVED
        if isinstance(request, str):
            doc_text = request.strip()
            mode = "full"
            effective_sender = sender_context
        else:
            doc_text = request.document_text.strip()
            mode = request.mode
            effective_sender = request.sender_context or sender_context

        # Girdi Doğrulama (Input Quality Gate)
        if not doc_text or len(doc_text) < 5:
            duration_ms = int((time.perf_counter() - start_total) * 1000)
            return ProcessResponse(
                workflow_id=workflow_id,
                status=WorkflowState.ABSTAINED,
                analysis=None,
                routing=None,
                draft=None,
                validation_passed=False,
                is_grounded=False,
                confidence="unsupported",
                needs_human_review=False,
                review_reasons=["Girdi metni boş veya anlamsız derecede kısadır."],
                sources=[],
                execution_traces=[],
                duration_total_ms=duration_ms
            )

        # 2. Agent 1: Sınıflandırma ve İçerik Analizi (STATE: ANALYZING -> ANALYZED)
        current_state = WorkflowState.ANALYZING
        t1_start = time.perf_counter()
        try:
            analysis: DocumentAnalysis = await self.classification_agent.run(
                document_text=doc_text,
                context=context
            )
            t1_duration = int((time.perf_counter() - t1_start) * 1000)
            execution_traces.append(AgentExecutionTrace(
                agent_name=self.classification_agent.name,
                status="completed",
                duration_ms=t1_duration,
                confidence=analysis.confidence,
                warnings=analysis.warnings
            ))
            current_state = WorkflowState.ANALYZED
        except Exception as e:
            logger.exception("Agent 1 execution failed")
            t1_duration = int((time.perf_counter() - t1_start) * 1000)
            execution_traces.append(AgentExecutionTrace(
                agent_name=self.classification_agent.name,
                status="failed",
                duration_ms=t1_duration,
                confidence="unsupported",
                warnings=[f"Agent 1 hatası: {str(e)}"]
            ))
            duration_ms = int((time.perf_counter() - start_total) * 1000)
            return ProcessResponse(
                workflow_id=workflow_id,
                status=WorkflowState.FAILED,
                analysis=None,
                routing=None,
                draft=None,
                validation_passed=False,
                is_grounded=False,
                confidence="unsupported",
                needs_human_review=True,
                review_reasons=[f"Evrak analizi sırasında teknik hata oluştu: {str(e)}"],
                sources=[],
                execution_traces=execution_traces,
                duration_total_ms=duration_ms
            )

        # 3. QUALITY GATE 1 (Analiz Kalite Kapısı - STATE: VALIDATING_ANALYSIS)
        current_state = WorkflowState.VALIDATING_ANALYSIS
        should_abstain, qg1_needs_review, qg1_reasons = self._apply_quality_gate_1(analysis)
        review_reasons.extend(qg1_reasons)
        if qg1_needs_review:
            needs_human_review = True

        # 3a. Bilinmeyen / Kılavuz Dışı / Çeldirici Evrak (Abstention Gate)
        if should_abstain:
            duration_ms = int((time.perf_counter() - start_total) * 1000)
            return ProcessResponse(
                workflow_id=workflow_id,
                status=WorkflowState.ABSTAINED,
                analysis=analysis,
                routing=None,
                draft=None,
                validation_passed=False,
                is_grounded=False,
                confidence="unsupported",
                needs_human_review=True,
                review_reasons=review_reasons or ["Evrak türü resmî taksonomi kapsamında tespit edilemedi veya kılavuz dışıdır."],
                sources=analysis.sources,
                execution_traces=execution_traces,
                duration_total_ms=duration_ms
            )

        # Eğer sadece analiz modu istendiyse burada dön
        if mode == "analysis_only":
            duration_ms = int((time.perf_counter() - start_total) * 1000)
            return ProcessResponse(
                workflow_id=workflow_id,
                status=WorkflowState.COMPLETED if not needs_human_review else WorkflowState.NEEDS_HUMAN_REVIEW,
                analysis=analysis,
                routing=None,
                draft=None,
                validation_passed=True,
                is_grounded=analysis.is_grounded,
                confidence=analysis.confidence,
                needs_human_review=needs_human_review,
                review_reasons=review_reasons,
                sources=analysis.sources,
                execution_traces=execution_traces,
                duration_total_ms=duration_ms
            )

        # 4. Agent 2: Birim Yönlendirme ve Resmî Yazı Taslaklama (STATE: ROUTING -> DRAFTING)
        current_state = WorkflowState.DRAFTING
        t2_start = time.perf_counter()
        try:
            draft: DraftResult = await self.drafting_agent.run(
                analysis=analysis,
                sender_context=effective_sender,
                context=context
            )
            t2_duration = int((time.perf_counter() - t2_start) * 1000)
            execution_traces.append(AgentExecutionTrace(
                agent_name=self.drafting_agent.name,
                status="completed",
                duration_ms=t2_duration,
                confidence=draft.confidence,
                warnings=draft.validation_warnings
            ))
        except Exception as e:
            logger.exception("Agent 2 execution failed")
            t2_duration = int((time.perf_counter() - t2_start) * 1000)
            execution_traces.append(AgentExecutionTrace(
                agent_name=self.drafting_agent.name,
                status="failed",
                duration_ms=t2_duration,
                confidence="unsupported",
                warnings=[f"Agent 2 hatası: {str(e)}"]
            ))
            duration_ms = int((time.perf_counter() - start_total) * 1000)
            return ProcessResponse(
                workflow_id=workflow_id,
                status=WorkflowState.FAILED,
                analysis=analysis,
                routing=None,
                draft=None,
                validation_passed=False,
                is_grounded=False,
                confidence="unsupported",
                needs_human_review=True,
                review_reasons=[f"Resmî yazı taslağı üretilirken hata oluştu: {str(e)}"],
                sources=analysis.sources,
                execution_traces=execution_traces,
                duration_total_ms=duration_ms
            )

        # 5. QUALITY GATE 2 (Taslak Kalite Kapısı - STATE: VALIDATING_DRAFT)
        current_state = WorkflowState.VALIDATING_DRAFT
        validation_passed, qg2_needs_review, qg2_reasons = self._apply_quality_gate_2(draft, analysis)
        review_reasons.extend(qg2_reasons)
        if qg2_needs_review:
            needs_human_review = True

        # 6. Nihai Güven Seviyesi ve Durum Belirleme (STATE: COMPLETED / NEEDS_HUMAN_REVIEW)
        all_sources: list[SourceReference] = []
        seen_chunks: set[str] = set()
        for src in analysis.sources + draft.sources:
            if src.chunk_id not in seen_chunks:
                seen_chunks.add(src.chunk_id)
                all_sources.append(src)

        is_overall_grounded = analysis.is_grounded and draft.is_grounded

        if not is_overall_grounded:
            final_confidence = "medium" if validation_passed else "unsupported"
        elif needs_human_review:
            final_confidence = "medium"
        else:
            final_confidence = "high"

        final_status = WorkflowState.NEEDS_HUMAN_REVIEW if needs_human_review else WorkflowState.COMPLETED
        duration_total_ms = int((time.perf_counter() - start_total) * 1000)

        return ProcessResponse(
            workflow_id=workflow_id,
            status=final_status,
            analysis=analysis,
            routing=draft.routing_recommendation,
            draft=draft,
            validation_passed=validation_passed,
            is_grounded=is_overall_grounded,
            confidence=final_confidence,
            needs_human_review=needs_human_review,
            review_reasons=review_reasons,
            sources=all_sources,
            execution_traces=execution_traces,
            duration_total_ms=duration_total_ms
        )

    def _apply_quality_gate_1(self, analysis: DocumentAnalysis) -> tuple[bool, bool, list[str]]:
        """
        Quality Gate 1: Agent 1 çıktısını denetler.
        Döner: (should_abstain, needs_human_review, reasons)
        """
        reasons: list[str] = []
        should_abstain = False
        needs_review = False

        # 1. Bilinmeyen veya Kılavuz Dışı Evrak
        if analysis.document_type == DocumentType.UNKNOWN:
            should_abstain = True
            reasons.append("Evrak türü resmî taksonomi kapsamında tespit edilemedi veya kılavuz dışıdır.")

        # 2. Kritik Eksik Bilgiler
        high_severity_missing = [m for m in analysis.missing_information if m.severity == "high"]
        if high_severity_missing:
            needs_review = True
            for m in high_severity_missing:
                reasons.append(f"Kritik eksik bilgi: '{m.field}' ({m.reason})")

        # 3. Düşük Sınıflandırma Güveni
        if analysis.document_type_confidence < 0.60:
            needs_review = True
            reasons.append(f"Evrak türü sınıflandırma güven puanı düşük ({analysis.document_type_confidence:.2f}).")

        return should_abstain, needs_review, reasons

    def _apply_quality_gate_2(self, draft: DraftResult, analysis: DocumentAnalysis) -> tuple[bool, bool, list[str]]:
        """
        Quality Gate 2: Agent 2 taslağını ve birim yönlendirmesini denetler.
        Döner: (validation_passed, needs_human_review, reasons)
        """
        reasons: list[str] = []
        validation_passed = True
        needs_review = False

        # 1. Taslak Genel Geçerlilik Denetimi
        if not draft.is_valid or len(draft.validation_errors) > 0:
            validation_passed = False
            needs_review = True
            reasons.extend(draft.validation_errors)

        # 2. Birim Yönlendirmesi (11 kamu birimi kontrolü)
        if draft.routing_recommendation:
            dept = draft.routing_recommendation.department
            if dept not in self.ALLOWED_DEPARTMENTS:
                validation_passed = False
                needs_review = True
                reasons.append(f"Geçersiz birim yönlendirmesi tespit edildi: '{dept}'.")
            if draft.routing_recommendation.requires_human_confirmation:
                needs_review = True
                reasons.append("Birim yönlendirme önerisi memur teyidi gerektirmektedir.")

        # 3. Kapanış İfadesi (Madde 13.1 Hiyerarşi Kuralı Denetimi)
        if draft.closing_phrase not in self.VALID_CLOSING_PHRASES:
            validation_passed = False
            needs_review = True
            reasons.append(f"Geçersiz resmî metin sonu kapanış ifadesi: '{draft.closing_phrase}'.")

        # 4. Gerekli Alanların Doluluk Kontrolü
        if not draft.subject or len(draft.subject.strip()) == 0:
            validation_passed = False
            needs_review = True
            reasons.append("Taslakta konu başlığı boş olamaz.")

        if not draft.recipient or len(draft.recipient.strip()) == 0:
            validation_passed = False
            needs_review = True
            reasons.append("Taslakta muhatap makam boş olamaz.")

        if not draft.body or len(draft.body.strip()) == 0:
            validation_passed = False
            needs_review = True
            reasons.append("Taslakta resmî metin gövdesi boş olamaz.")

        return validation_passed, needs_review, reasons
