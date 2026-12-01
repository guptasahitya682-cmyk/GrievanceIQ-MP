"""Application configuration with safe defaults and no hardcoded secrets."""

from functools import lru_cache
import os
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or defaults."""

    app_name: str = "GrievanceIQ MP"
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = f"sqlite:///{(DATA_DIR / 'grievanceiq.db').as_posix()}"
    max_csv_size_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_csv_rows: int = 5000
    similarity_threshold: float = 0.32
    allowed_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://[::1]:5173,"
        "http://localhost:8000,http://127.0.0.1:8000"
    )
    synthetic_label: str = "SYNTHETIC DEMO DATA — Not actual CM Helpline 181 or official government statistics"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> List[str]:
        origins = [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]
        render_url = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
        if render_url and render_url not in origins:
            origins.append(render_url)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
