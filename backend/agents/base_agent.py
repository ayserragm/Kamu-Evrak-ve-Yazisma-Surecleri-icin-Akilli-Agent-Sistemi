import json
import logging
import re
import time
from abc import ABC, abstractmethod
from typing import Any

from backend.schemas.draft import AgentExecutionTrace

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Tüm Kamu Ajanları (Agent 1, Agent 2, Orchestrator) için temel soyut sınıf.
    Ortak yaşam döngüsü, JSON ayrıştırma, hata yönetimi ve metrik izleme sağlar.
    """

    def __init__(self, name: str, max_retries: int = 1):
        self.name = name
        self.max_retries = max_retries
        self.logger = logging.getLogger(f"agent.{name}")

    @abstractmethod
    async def run(self, input_data: Any, context: dict[str, Any] | None = None) -> Any:
        """Ajanın birincil görev yürütme metodu."""
        pass

    def extract_json(self, raw_text: str) -> dict[str, Any] | None:
        """
        LLM yanıtından JSON nesnesini güvenli şekilde çıkarır.
        Markdown bloklarını (```json ... ```), baştaki/sondaki metinleri temizler.
        """
        if not raw_text or not raw_text.strip():
            return None

        text = raw_text.strip()

        # 1. Doğrudan JSON parse denemesi
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 2. Markdown bloklarını ayıkla (```json ... ``` veya ``` ... ```)
        md_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if md_match:
            try:
                return json.loads(md_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # 3. İlk '{' ile son '}' arasındaki bloğu bul
        brace_match = re.search(r"(\{.*\})", text, re.DOTALL)
        if brace_match:
            try:
                return json.loads(brace_match.group(1).strip())
            except json.JSONDecodeError:
                pass

        # 4. Regex ile temel key-value onarımı (gevşek format)
        return None

    def create_trace(
        self,
        status: str,
        start_time: float,
        confidence: str = "medium",
        warnings: list[str] | None = None
    ) -> AgentExecutionTrace:
        """Ajanın çalışma süresi ve durum metriğini oluşturur."""
        duration_ms = int((time.perf_counter() - start_time) * 1000)
        return AgentExecutionTrace(
            agent_name=self.name,
            status=status,
            duration_ms=duration_ms,
            confidence=confidence,
            warnings=warnings or []
        )
