from dataclasses import dataclass, field

from backend.services.ai_service import AIService


@dataclass
class DocumentAnalysisResult:
    document_type: str
    summary: str
    important_information: list[str] = field(default_factory=list)
    missing_information: list[str] = field(default_factory=list)


class DocumentAnalysisAgent:
    """
    Kamu AI Agent için evrak analiz agent'ı.

    Sorumlulukları:
    - Evrak türünü belirlemek
    - Önemli bilgileri çıkarmak
    - Eksik bilgileri belirlemek
    - Evrakı özetlemek
    """

    def __init__(self, ai_service: AIService | None = None):
        self.ai_service = ai_service or AIService()

    def analyze(self, text: str) -> DocumentAnalysisResult:
        """
        Verilen evrak metnini analiz eder.
        """

        if not text.strip():
            raise ValueError("Analiz edilecek evrak metni boş olamaz.")

        prompt = f"""
Aşağıdaki kamu evrakını analiz et.

Evrak:
{text}

Şunları belirle:
1. Evrak türü
2. Kısa özet
3. Önemli bilgiler
4. Eksik bilgiler
"""

        response = self.ai_service.generate_response(prompt)

        return DocumentAnalysisResult(
            document_type="Belirsiz",
            summary=response,
            important_information=[],
            missing_information=[],
        )