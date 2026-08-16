import requests


class AIService:

    def __init__(self):
        self.url = "http://localhost:11434/api/generate"
        self.model = "qwen3:1.7b"

        self.system_prompt = """
Sen Türkiye'deki kamu hizmetleri hakkında yardımcı olan bir asistansın.

Kurallar:
- Türkçe cevap ver.
- Kısa ve doğrudan cevap ver.
- Bilmediğin bilgiyi uydurma.
- Emin olmadığın bilgiyi kesin gerçek gibi sunma.
- Resmî işlem ve belge konularında dikkatli ol.
- Kullanıcı kısa cevap istiyorsa en fazla birkaç cümle yaz.
"""

    def generate_response(self, prompt: str) -> str:

        full_prompt = f"""
{self.system_prompt}

Kullanıcı:
{prompt}

Cevap:
"""

        response = requests.post(
            self.url,
            json={
                "model": self.model,
                "prompt": full_prompt,
                "stream": False,
                "think": False,
                "options": {
                    "temperature": 0.2,
                    "num_predict": 150
                }
            },
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        answer = data.get("response", "").strip()

        if not answer:
            return "Üzgünüm, şu anda bu soruya cevap oluşturamadım."

        return answer