from __future__ import annotations

from typing import Optional

from pydantic import model_validator
from pydantic_settings import SettingsConfigDict

from app.core.config_llm import LLMSettingsMixin
from app.core.config_security import SecuritySettingsMixin


class Settings(SecuritySettingsMixin, LLMSettingsMixin):
    # App Information (default aman untuk production; dev wajib set ENVIRONMENT=development)
    APP_NAME: str = "VeriText AI API"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    FRONTEND_URL: str = "http://localhost:5173"

    # Database (PostgreSQL + pgvector)
    POSTGRES_USER: str = "veritext"
    POSTGRES_PASSWORD: str = "veritext_secure_pass"
    POSTGRES_DB: str = "veritext_ai"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: str = "postgresql+asyncpg://veritext:veritext_secure_pass@localhost:5432/veritext_ai"
    SYNC_DATABASE_URL: str = "postgresql://veritext:veritext_secure_pass@localhost:5432/veritext_ai"

    # Redis & Celery
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0
    REDIS_URL: Optional[str] = None  # noqa: UP045
    CELERY_BROKER_URL: Optional[str] = None  # noqa: UP045
    CELERY_RESULT_BACKEND: Optional[str] = None  # noqa: UP045

    @model_validator(mode="after")
    def assemble_redis_urls(self):
        auth_part = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        default_url = f"redis://{auth_part}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        if not self.REDIS_URL or self.REDIS_URL == "redis://localhost:6379/0":
            self.REDIS_URL = default_url
        if not self.CELERY_BROKER_URL or self.CELERY_BROKER_URL == "redis://localhost:6379/0":
            self.CELERY_BROKER_URL = self.REDIS_URL
        if not self.CELERY_RESULT_BACKEND or self.CELERY_RESULT_BACKEND == "redis://localhost:6379/0":
            self.CELERY_RESULT_BACKEND = self.REDIS_URL
        return self

    # File Storage
    UPLOAD_DIR: str = "./uploads"
    STORAGE_BACKEND: str = "local"
    MAX_FILE_SIZE_MB: int = 15
    ALLOWED_EXTENSIONS: str = "pdf,docx,txt"

    # Pembatas beban unggahan
    MIN_DOCUMENT_WORDS: int = 50
    MAX_PDF_PAGES: int = 400
    MAX_DOCX_UNCOMPRESSED_MB: int = 50
    MAX_DOCX_COMPRESSION_RATIO: int = 100
    EXTRACTION_TIMEOUT_SECONDS: int = 30
    MAX_ACTIVE_AUDITS_PER_USER: int = 3
    UPLOAD_RATE_LIMIT_PER_MINUTE: int = 10

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
