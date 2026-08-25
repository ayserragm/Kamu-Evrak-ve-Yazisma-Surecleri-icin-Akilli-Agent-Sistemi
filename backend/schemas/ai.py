from pydantic import BaseModel, Field, field_validator


class SourceInfo(BaseModel):
    source: str = Field(default="kilavuz.pdf", description="Kaynak doküman adı")
    section_number: str | None = Field(default=None, description="Bölüm numarası (ör. '30')")
    section_title: str | None = Field(default=None, description="Bölüm başlığı (ör. 'Tekit Yazısı')")
    page_start: int | None = Field(default=None, description="Başlangıç sayfa numarası")
    page_end: int | None = Field(default=None, description="Bitiş sayfa numarası")


class AIRequest(BaseModel):
    prompt: str = Field(..., description="Kullanıcının sorduğu soru veya metin")

    @field_validator("prompt")
    @classmethod
    def validate_prompt_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Soru metni boş olamaz.")
        return v.strip()


class AIResponse(BaseModel):
    response: str = Field(..., description="Modelin ürettiği yanıt")
    sources: list[SourceInfo] = Field(default_factory=list, description="Cevap için yararlanılan resmî kaynaklar")
    model: str | None = Field(default=None, description="Yanıtı üreten LLM modeli")
    done_reason: str | None = Field(default=None, description="Üretimin tamamlanma sebebi")
    is_grounded: bool = Field(default=False, description="Yanıtın resmî kaynağa dayandığı doğrulandı mı?")
    confidence: str = Field(default="unsupported", description="Yanıt güven seviyesi ('high', 'medium', 'general', 'unsupported')")