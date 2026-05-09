import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
    API_KEY = os.getenv("LLM_API_KEY", "")

    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-20241022")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:latest")

    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "1024"))
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))

    SECRET_KEY = os.getenv("SECRET_KEY", "datasorter-dev-secret-key-change-in-production")
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"

    RATE_LIMIT_RPM = int(os.getenv("RATE_LIMIT_RPM", "60"))
    SESSION_TTL_MINUTES = int(os.getenv("SESSION_TTL_MINUTES", "30"))
    MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(100 * 1024 * 1024)))

    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    LOG_DIR = os.getenv("LOG_DIR", "logs")

    # Provider timeouts (seconds)
    OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "180"))
    CLOUD_TIMEOUT = int(os.getenv("CLOUD_TIMEOUT", "30"))

    @classmethod
    def validate(cls):
        if cls.LLM_PROVIDER != "ollama" and not cls.API_KEY:
            raise ValueError(
                f"LLM_API_KEY is required for {cls.LLM_PROVIDER}. "
                "Set it in .env file or use LLM_PROVIDER=ollama"
            )
        if cls.TEMPERATURE < 0 or cls.TEMPERATURE > 1:
            raise ValueError("TEMPERATURE must be between 0 and 1.")
        if cls.MAX_TOKENS < 1:
            raise ValueError("MAX_TOKENS must be positive.")
        return True
