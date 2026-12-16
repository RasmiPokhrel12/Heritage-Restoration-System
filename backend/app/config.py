"""Central configuration. Every value can be overridden with an environment variable or backend/.env"""
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    app_name: str = "Heritage Vision API"
    environment: str = "development"
    api_prefix: str = "/api/v1"

    # --- Database (integration point #2: switch to PostgreSQL by changing this URL) ---
    database_url: str = f"sqlite:///{BASE_DIR / 'storage' / 'heritage.db'}"

    storage_dir: Path = BASE_DIR / "storage"
    cors_origins: list[str] = ["http://localhost:5173"]

    # --- Auth ---
    secret_key: str = "change-me"
    access_token_minutes: int = 120
    admin_username: str = "admin"
    admin_password: str = "admin12345"

    # --- Uploads / processing ---
    max_upload_mb: int = 10
    max_image_side: int = 1024      # inputs are downscaled to this before AI processing
    max_output_side: int = 2048     # outputs are capped to this before saving

    # --- AI integration (integration point #1) ---
    ai_provider: str = "real"       # "real" in application environments; mock is test-only
    ai_damage_detector: Optional[str] = None
    ai_restorer: Optional[str] = None
    ai_enhancer: Optional[str] = None
    ai_recognizer: Optional[str] = None
    ai_weights_dir: Path = BASE_DIR / "weights"

    seed_on_startup: bool = True
    auto_create_tables: bool = True   # set false when the schema is managed by Alembic (PostgreSQL)


@lru_cache
def get_settings() -> Settings:
    return Settings()
