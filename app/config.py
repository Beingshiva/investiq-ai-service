from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    Values can be overridden in a .env file.
    """
    # Service info
    app_name: str = "INVESTIQ AI Service"
    app_version: str = "0.1.0"
    debug: bool = True

    # Ollama (local LLM)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:1.7b"

    # Spring Boot backend URL (used later to fetch report metadata)
    backend_base_url: str = "http://localhost:8080"

    # Uploads path — Spring Boot saves PDFs here, we read them
    uploads_dir: str = "../backend/uploads"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()