from datetime import datetime
from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


# =============================================================================
# LEGACY CRUD MODELLERİ (Geriye Dönük Uyumluluk)
# =============================================================================

class DocumentBase(BaseModel):
    title: str = Field(..., max_length=255)
    content: str
    document_type: str | None = None
    target_unit: str | None = None


class DocumentCreate(DocumentBase):
    pass


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    content: str | None = None
    document_type: str | None = None
    target_unit: str | None = None


class DocumentResponse(DocumentBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# =============================================================================
# FAZ 3 AJAN VE ANALİZ MODELLERİ
# =============================================================================

class DocumentType(str, Enum):

    PETITION = "PETITION"                  # Dilekçe / Vatandaş Başvurusu
    OFFICIAL_LETTER = "OFFICIAL_LETTER"    # Resmî Yazı (Kurumlar Arası)
    REQUEST = "REQUEST"                    # Talep / İstek Yazısı
    RESPONSE = "RESPONSE"                  # Cevap Yazısı
    NOTIFICATION = "NOTIFICATION"          # Bildirim / Duyuru
    REFERRAL = "REFERRAL"                  # Havale / İntikal / Üst Yazı
    COMPLAINT = "COMPLAINT"                # Şikayet / İhbar
    INFORMATION_REQUEST = "INFORMATION_REQUEST"  # Bilgi Edinme Talebi
    REPORT = "REPORT"                      # Rapor / Tutanak
    INVITATION = "INVITATION"              # Davet / Çağrı
    OTHER = "OTHER"                        # Diğer
    UNKNOWN = "UNKNOWN"                    # Belirsiz / Sınıflandırılamadı


class ExtractedEntity(BaseModel):
    entity_type: Literal[
        "PERSON",
        "INSTITUTION",
        "DEPARTMENT",
        "DATE",
        "DOCUMENT_NUMBER",
        "SUBJECT",
        "LOCATION",
        "LEGAL_REFERENCE",
        "OTHER"
    ] = Field(..., description="Varlık kategorisi")
    value: str = Field(..., description="Çıkarılan varlık değeri")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Varlık çıkarım güven skoru")
    source_text: str | None = Field(default=None, description="Metindeki orijinal karşılığı")


class MissingInformation(BaseModel):
    field: str = Field(..., description="Eksik olan bilgi unsuru (örn. 'tarih', 'talep_konusu')")
    reason: str = Field(..., description="Bu bilginin neden eksik kabul edildiği ve önemi")
    severity: Literal["low", "medium", "high"] = Field(
        default="medium",
        description="Eksikliğin ciddiyet derecesi"
    )
    required_for_drafting: bool = Field(
        default=False,
        description="Bu eksiklik olmadan resmî taslak yazılabilir mi?"
    )


class RuleReference(BaseModel):
    rule_id: str = Field(..., description="Kural veya madde numarası (örn. 'MADDE_13_1')")
    rule_title: str = Field(..., description="Kural başlığı (örn. 'Metin Sonu Arz/Rica')")
    description: str = Field(..., description="Kuralın kısa açıklaması")
    is_mandatory: bool = Field(default=True, description="Kuralın zorunlu olup olmadığı")


class SourceReference(BaseModel):
    chunk_id: str = Field(..., description="RAG chunk kimliği")
    section_title: str = Field(..., description="Kılavuz bölüm başlığı")
    relevance_score: float = Field(default=0.0, description="Alaka skoru")
    excerpt: str | None = Field(default=None, description="Kaynak metin kesiti")


class DocumentAnalysis(BaseModel):
    document_type: DocumentType = Field(default=DocumentType.UNKNOWN, description="Tespit edilen evrak türü")
    document_type_confidence: float = Field(default=0.0, ge=0.0, le=1.0, description="Evrak türü güven puanı")
    
    subject: str | None = Field(default=None, description="Evrakın konusu")
    summary: str = Field(default="", description="Evrakın 1-2 cümlelik kısa özeti")
    
    sender: str | None = Field(default=None, description="Gönderen kişi veya kurum")
    sender_tier: str | None = Field(default=None, description="Gönderen idari kademesi")
    
    recipient: str | None = Field(default=None, description="Muhatap kişi veya kurum")
    recipient_tier: str | None = Field(default=None, description="Muhatap idari kademesi")
    
    referenced_institutions: list[str] = Field(default_factory=list, description="Metinde adı geçen diğer kurumlar")
    extracted_entities: list[ExtractedEntity] = Field(default_factory=list, description="Çıkarılan yapısal varlıklar")
    detected_actions: list[str] = Field(default_factory=list, description="Evrakta talep edilen eylemler")
    
    missing_information: list[MissingInformation] = Field(default_factory=list, description="Tespit edilen eksik bilgiler")
    applicable_rules: list[RuleReference] = Field(default_factory=list, description="Uygulanacak mevzuat kuralları")
    
    recommended_department: str | None = Field(default=None, description="Önerilen birim/müdürlük")
    urgency: Literal["normal", "urgent", "very_urgent"] = Field(default="normal", description="Aciliyet durumu")
    
    requires_official_reply: bool = Field(default=True, description="Resmî bir cevap yazılması gerekiyor mu?")
    requires_draft: bool = Field(default=True, description="Resmî yazı taslağı üretilmeli mi?")
    
    is_grounded: bool = Field(default=False, description="Kılavuz kaynağına dayandırıldı mı?")
    confidence: Literal["high", "medium", "general", "unsupported"] = Field(default="medium", description="Analiz güven seviyesi")
    
    sources: list[SourceReference] = Field(default_factory=list, description="Yararlanılan kılavuz kaynakları")
    warnings: list[str] = Field(default_factory=list, description="Varsa uyarı ve notlar")