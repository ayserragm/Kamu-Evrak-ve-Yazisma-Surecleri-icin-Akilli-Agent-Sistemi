from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field, field_validator

from backend.schemas.document import (
    DocumentAnalysis,
    RuleReference,
    SourceReference
)


class WorkflowState(str, Enum):
    RECEIVED = "RECEIVED"
    ANALYZING = "ANALYZING"
    ANALYZED = "ANALYZED"
    VALIDATING_ANALYSIS = "VALIDATING_ANALYSIS"
    ROUTING = "ROUTING"
    DRAFTING = "DRAFTING"
    VALIDATING_DRAFT = "VALIDATING_DRAFT"
    COMPLETED = "COMPLETED"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"
    NEEDS_HUMAN_REVIEW = "NEEDS_HUMAN_REVIEW"
    ABSTAINED = "ABSTAINED"
    FAILED = "FAILED"


class RoutingRecommendation(BaseModel):
    department: str = Field(..., description="Yönlendirilecek birim veya müdürlük")
    reason: str = Field(..., description="Yönlendirme gerekçesi ve mevzuat dayanağı")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Yönlendirme güven skoru")
    supporting_entities: list[str] = Field(default_factory=list, description="Kararı destekleyen anahtar varlıklar")
    requires_human_confirmation: bool = Field(default=False, description="Personel onayı gerektiriyor mu?")


class DraftResult(BaseModel):
    draft_type: str = Field(default="OFFICIAL_LETTER", description="Oluşturulan taslak türü")
    
    sender: str | None = Field(default=None, description="Yazıyı yazan kurum/makam")
    recipient: str | None = Field(default=None, description="Muhatap kurum/makam")
    recipient_department: str | None = Field(default=None, description="Muhatap alt birimi")
    
    subject: str | None = Field(default=None, description="Yazının konusu")
    body: str = Field(default="", description="Resmî yazı metin gövdesi")
    
    closing_phrase: str | None = Field(default=None, description="Kapanış ifadesi ('Arz ederim.', 'Rica ederim.', 'Arz ve rica ederim.')")
    signatory_title: str | None = Field(default=None, description="İmzalayacak makam unvanı")
    
    attachments: list[str] = Field(default_factory=list, description="Ekler listesi (Ek-1, Ek-2 vb.)")
    references: list[str] = Field(default_factory=list, description="İlgi tutulan belgeler")
    distribution: list[str] = Field(default_factory=list, description="Dağıtım yerleri (Gereği / Bilgi)")
    
    routing_recommendation: RoutingRecommendation | None = Field(default=None, description="Birim yönlendirme bilgisi")
    applied_rules: list[RuleReference] = Field(default_factory=list, description="Uygulanan resmî yazışma kuralları")
    
    validation_errors: list[str] = Field(default_factory=list, description="Doğrulama hataları")
    validation_warnings: list[str] = Field(default_factory=list, description="Doğrulama uyarıları")
    
    is_valid: bool = Field(default=True, description="Taslak mevzuata ve formata uygun mu?")
    is_grounded: bool = Field(default=True, description="Kılavuz kaynağına dayalı mı?")
    confidence: Literal["high", "medium", "general", "unsupported"] = Field(default="high", description="Taslak güven seviyesi")
    
    sources: list[SourceReference] = Field(default_factory=list, description="Yararlanılan kaynaklar")


class AgentExecutionTrace(BaseModel):
    agent_name: str = Field(..., description="Çalışan ajan adı ('Agent 1 - Classification', 'Agent 2 - Drafting', vb.)")
    status: str = Field(..., description="Çalışma durumu ('completed', 'failed', 'retried')")
    duration_ms: int = Field(default=0, description="Çalışma süresi (milisaniye)")
    confidence: str = Field(default="medium", description="Ajanın kendi güven derecesi")
    warnings: list[str] = Field(default_factory=list, description="Ajan uyarıları")


from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProcessRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_text: str = Field(..., description="İşlenecek evrak metni")
    document_id: str | None = Field(default=None, description="Evrak referans / ID numarası")
    mode: Literal["full", "analysis_only", "draft_only"] = Field(default="full", description="Çalışma modu")
    sender_context: str | None = Field(default=None, description="Evrakı ele alan idarenin adı (örn. 'Valilik')")

    @field_validator("document_text")
    @classmethod
    def validate_text_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Evrak metni boş olamaz.")
        return v.strip()



class ProcessResponse(BaseModel):
    workflow_id: str = Field(..., description="İş akışı benzersiz kimliği")
    status: WorkflowState = Field(..., description="Nihai iş akışı durumu")
    
    analysis: DocumentAnalysis | None = Field(default=None, description="Agent 1 analiz çıktısı")
    routing: RoutingRecommendation | None = Field(default=None, description="Birim yönlendirme önerisi")
    draft: DraftResult | None = Field(default=None, description="Agent 2 taslak çıktısı")
    
    validation_passed: bool = Field(default=True, description="Tüm kural ve kalite kapılarından geçti mi?")
    is_grounded: bool = Field(default=True, description="Karar ve taslak resmî kılavuza dayalı mı?")
    confidence: Literal["high", "medium", "general", "unsupported"] = Field(default="high", description="Genel sistem güven skoru")
    
    needs_human_review: bool = Field(default=False, description="Personel / memur incelemesi gerekiyor mu?")
    review_reasons: list[str] = Field(default_factory=list, description="İnceleme gerekçeleri")
    
    sources: list[SourceReference] = Field(default_factory=list, description="Kullanılan kılavuz kaynakları")
    execution_traces: list[AgentExecutionTrace] = Field(default_factory=list, description="İş akışı ajan metrikleri")
    duration_total_ms: int = Field(default=0, description="Toplam işlem süresi (ms)")
