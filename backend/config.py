from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Ollama Bağlantı Ayarları
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3:1.7b"
    OLLAMA_TIMEOUT_SECONDS: float = 120.0
    OLLAMA_CONNECT_TIMEOUT: float = 10.0
    
    # Model Üretim Parametreleri
    OLLAMA_NUM_PREDICT: int = 384
    OLLAMA_NUM_CTX: int = 2048
    OLLAMA_NUM_THREAD: int = 4
    OLLAMA_TEMPERATURE: float = 0.1
    OLLAMA_TOP_P: float = 0.9

    # RAG / Kılavuz Bilgi Tabanı Ayarları
    KNOWLEDGE_PDF_PATH: str = "data/knowledge/kilavuz.pdf"
    KNOWLEDGE_DB_PATH: str = "data/knowledge/kilavuz_index.db"
    RAG_TOP_K: int = 2
    RAG_SCORE_THRESHOLD: float = -12.0
    RAG_MAX_CONTEXT_CHARS: int = 900

    # Standart Çekilme (Abstention) Mesajı
    RAG_ABSTENTION_MESSAGE: str = "Resmî Yazışmalar Kılavuzu'nda bu konuya ilişkin bir bilgi bulunmuyor."

    # Faz 4: Veritabanı ve Kalıcılık (Persistence) Ayarları
    DATABASE_URL: str = "sqlite:///./data/kamu_agent.db"
    STORAGE_ROOT: str = "data/storage"
    MAX_UPLOAD_SIZE_MB: int = 25
    MAX_PDF_PAGES: int = 50
    OCR_ENABLED: bool = True
    OCR_LANGUAGE: str = "tur+eng"
    DOCUMENT_NUMBER_INSTITUTION_CODE: str = "E-74523910"
    DOCUMENT_NUMBER_FILE_PLAN_CODE: str = "805.01.01"


    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

