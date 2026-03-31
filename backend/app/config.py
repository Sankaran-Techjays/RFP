# backend/app/config.py
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database (SQLite for development, PostgreSQL for production)
    database_url: str = "sqlite:///./rfp_optimizer.db"

    # JWT
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440  # 24 hours

    # Gemini
    gemini_api_key: str = ""

    # File uploads
    upload_dir: str = "uploads"
    max_file_size_mb: int = 25

    model_config = {"env_file": ".env"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
