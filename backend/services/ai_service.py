import httpx

from backend.config import settings


class OllamaConnectionError(Exception):
    """Ollama servisine bağlantı sağlanamadığında fırlatılır."""
    pass


class OllamaModelNotFoundError(Exception):
    """İstenen LLM modeli Ollama üzerinde bulunamadığında fırlatılır."""
    pass


class OllamaTimeoutError(Exception):
    """Ollama yanıt üretirken zaman aşımına uğradığında fırlatılır."""
    pass


class OllamaResponseError(Exception):
    """Ollama boş, hatalı veya beklenmeyen bir yanıt döndürdüğünde fırlatılır."""
    pass


class AIService:
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL.rstrip("/")
        self.generate_url = f"{self.base_url}/api/generate"
        self.model = settings.OLLAMA_MODEL

        # Standart genel asistan sistem promptu (RAG bağlamı olmadığında kullanılır)
        self.system_prompt = (
            "Sen Türkiye kamu hizmetleri ve genel sorular için yardımcı olan Türkçe konuşan bir yapay zeka asistanısın.\n"
            "Kurallar:\n"
            "1. Türkçe, kısa, net ve doğrudan cevap ver.\n"
            "2. 'Sen nesin?' veya 'Kimsin?' sorusuna doğrudan 'Ben bir yapay zeka asistanıyım.' şeklinde cevap ver.\n"
            "3. Basit sorulara doğrudan yanıt ver (Örnek: '2 + 2 kaç?' -> '2 + 2 = 4').\n"
            "4. 'LLM nedir?' sorulduğunda 'Büyük Dil Modeli' (Large Language Model) olarak açıkla.\n"
            "5. Kamu işlemlerinde doğrulanmamış mevzuat/ücret/süre uydurma.\n"
            "6. Genel bilgi sorularında gereksiz resmi kurum uyarısı yapma."
        )

        # RAG sistem promptu (Resmî kılavuz bağlamı mevcut olduğunda kullanılır)
        self.rag_system_prompt = (
            "Sen T.C. Resmî Yazışmalar Kılavuzu konusunda uzman resmî bir bilgi asistanısın.\n"
            "GÖREV: Aşağıda verilen [KAYNAK METİN]'i dikkatle incele ve kullanıcının sorusuna yalnızca bu kaynaktaki bilgilere dayanarak 1-2 cümlelik net ve doğrudan cevap ver.\n"
            "KURALLAR:\n"
            "1. Yalnızca kaynak metinde açıkça yer alan doğrulanmış bilgileri kullan.\n"
            "2. Kaynak metinde soruyla ilgili bilgi bulunmuyorsa uydurma yapma, doğrudan şunu söyle:\n"
            f"   '{settings.RAG_ABSTENTION_MESSAGE}'\n"
            "3. Yanıtı Türkçe, kısa (1-2 cümle) ve doğrudan ver. Başlık veya soru tekrarı yapma."
        )


    def _build_full_prompt(self, user_prompt: str) -> str:
        return f"{self.system_prompt}\n\nKullanıcı: {user_prompt}\nCevap:"

    def _build_rag_prompt(self, user_prompt: str, context: str) -> str:
        return (
            f"{self.rag_system_prompt}\n\n"
            f"{context}\n\n"
            f"KULLANICI SORUSU:\n{user_prompt}\n\n"
            f"CEVAP:"
        )



    async def _send_ollama_request(self, full_prompt: str) -> dict:
        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False,
            "think": False,
            "options": {
                "temperature": settings.OLLAMA_TEMPERATURE,
                "top_p": settings.OLLAMA_TOP_P,
                "num_predict": settings.OLLAMA_NUM_PREDICT,
                "num_ctx": settings.OLLAMA_NUM_CTX,
                "num_thread": settings.OLLAMA_NUM_THREAD,
            }
        }

        timeout = httpx.Timeout(
            connect=settings.OLLAMA_CONNECT_TIMEOUT,
            read=settings.OLLAMA_TIMEOUT_SECONDS,
            write=10.0,
            pool=10.0,
        )

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(self.generate_url, json=payload)

        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            raise OllamaConnectionError(
                "Ollama servisine ulaşılamıyor. Ollama'nın çalıştığından emin olun."
            ) from exc

        except httpx.ReadTimeout as exc:
            raise OllamaTimeoutError(
                "Yerel LLM yanıt üretirken zaman aşımına uğradı."
            ) from exc

        except httpx.RequestError as exc:
            raise OllamaConnectionError(
                f"Ollama ile iletişim kurulurken bir hata oluştu: {str(exc)}"
            ) from exc

        if response.status_code == 404:
            raise OllamaModelNotFoundError(
                f"İstenen yerel LLM modeli bulunamadı: {self.model}"
            )

        if response.status_code != 200:
            raise OllamaResponseError(
                f"Ollama servis hatası: HTTP {response.status_code} - {response.text}"
            )

        try:
            data = response.json()
        except Exception as exc:
            raise OllamaResponseError("Ollama yanıtı geçerli bir JSON formatında değil.") from exc

        answer = data.get("response", "").strip()
        done_reason = data.get("done_reason")
        returned_model = data.get("model", self.model)

        if not answer:
            raise OllamaResponseError(
                f"LLM boş yanıt döndürdü (Bitiş sebebi: {done_reason or 'bilinmiyor'})."
            )

        # Uzunluk sınırı nedeniyle kesilen yanıtları güvenli şekilde ele al
        if done_reason == "length":
            if not answer.endswith((".", "!", "?", '"', "”", "'", "’")):
                answer = f"{answer} ... [Yanıt uzunluk sınırına ulaştığı için tamamlanamadı]"

        return {
            "response": answer,
            "model": returned_model,
            "done_reason": done_reason,
        }


    async def generate_response(self, prompt: str) -> dict:
        """Genel bilgi soruları için standart LLM yanıtı üretir."""
        full_prompt = self._build_full_prompt(prompt)
        return await self._send_ollama_request(full_prompt)

    async def generate_response_with_context(self, prompt: str, context: str) -> dict:
        """Kılavuz RAG bağlamı ile zenginleştirilmiş resmî yanıt üretir."""
        rag_prompt = self._build_rag_prompt(prompt, context)
        return await self._send_ollama_request(rag_prompt)