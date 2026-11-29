from __future__ import annotations

from pydantic_settings import BaseSettings


class LLMSettingsMixin(BaseSettings):
    """Konfigurasi mesin AI, embedding, dan gateway LLM."""

    # AI & Embedding Engine Parameters
    SENTENCE_TRANSFORMER_MODEL: str = "paraphrase-multilingual-MiniLM-L12-v2"
    EMBEDDING_DIMENSION: int = 384
    HNSW_EF_SEARCH: int = 64
    RERANKER_ENABLED: bool = True
    RERANKER_MODEL: str = "BAAI/bge-reranker-v2-m3"
    RERANKER_THRESHOLD: float = 0.5
    INDOBERT_ENABLED: bool = True
    INDOBERT_MODEL: str = "LazarusNLP/all-indobert-base-v4"
    INDOBERT_MIN_SIM: float = 0.45
    WINNOWING_K_GRAM: int = 5
    WINNOWING_WINDOW_SIZE: int = 4
    LEXICAL_MIN_RATIO: float = 0.65
    LEXICAL_MIN_HASHES: int = 4
    SIMILARITY_LEXICAL_WEIGHT: float = 0.50
    SIMILARITY_SEMANTIC_WEIGHT: float = 0.35
    SIMILARITY_STYLO_WEIGHT: float = 0.15
    SIMILARITY_THRESHOLD: float = 0.78
    STYLO_BURSTINESS_THRESHOLD: float = 0.35

    # Gemini AI & Web Plagiarism Scanner (Jalur 1)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.8-flash"
    WEB_SCAN_ENABLED: bool = True
    WEB_SCAN_MAX_SENTENCES: int = 120
    WEB_SCAN_TIMEOUT_S: int = 25

    # 9Router DeepSeek Gateway (Dual-Engine LLM)
    ROUTER9_BASE_URL: str = "http://localhost:20128/v1"
    ROUTER9_API_KEY: str = ""
    ROUTER9_MODEL: str = "deepseek/deepseek-v4.1-flash"
    LLM_FAILOVER_STRATEGY: str = "gemini_first"
    LLM_BATCH_MAX_SENTENCES: int = 15
    LLM_MAX_OUTPUT_TOKENS: int = 6000

    # OpenRouter dan Ollama lokal (cadangan)
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "openai/gpt-4o-mini"

    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "qwen2.5:7b"
    LOCAL_PARAPHRASE_MODEL: str = "Wikidepia/IndoT5-base-paraphrase"
