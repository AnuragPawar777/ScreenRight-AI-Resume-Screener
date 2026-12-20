"""Application settings, overridable via environment variables prefixed with SCREENRIGHT_."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="SCREENRIGHT_", extra="ignore"
    )

    database_url: str = f"sqlite:///{(BASE_DIR / 'screenright.db').as_posix()}"
    upload_dir: Path = BASE_DIR / "uploads"
    max_upload_mb: int = 10
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # "auto" uses sentence-transformers when installed, else TF-IDF.
    embedding_backend: str = "auto"  # auto | transformer | tfidf
    embedding_model: str = "all-MiniLM-L6-v2"

    strong_match_threshold: float = 75.0
    moderate_match_threshold: float = 50.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
