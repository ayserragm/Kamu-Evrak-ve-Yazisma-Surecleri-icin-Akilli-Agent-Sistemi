from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Ollama Bağlantı Ayarları
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3:1.7b"
    OLLAMA_TIMEOUT_SECONDS: float = 120.0
    OLLAMA_CONNECT_TIMEOUT: float = 10.0
    
    # Model Üretim Parametreleri
    OLLAMA_NUM_PREDICT: int = 320
    OLLAMA_NUM_CTX: int = 2048
    OLLAMA_NUM_THREAD: int = 4
    OLLAMA_TEMPERATURE: float = 0.1
    OLLAMA_TOP_P: float = 0.9

    # RAG / Kılavuz Bilgi Tabanı Ayarları
    KNOWLEDGE_PDF_PATH: str = "data/knowledge/kilavuz.pdf"
    KNOWLEDGE_DB_PATH: str = "data/knowledge/kilavuz_index.db"
    RAG_TOP_K: int = 2
    RAG_SCORE_THRESHOLD: float = -10.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
