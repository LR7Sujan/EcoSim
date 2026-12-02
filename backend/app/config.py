import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IS_SERVERLESS = os.environ.get("VERCEL") == "1" or bool(os.environ.get("VERCEL_ENV"))
DEFAULT_DATA_DIR = Path("/tmp/ecosim") if IS_SERVERLESS else PROJECT_ROOT / "backend" / "data" / "local"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ECOSIM_", env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8", extra="ignore",
    )
    scenario_db_path: Path = DEFAULT_DATA_DIR / "scenarios.sqlite3"
    baseline_area_partitions: Path | None = None
    environment_db_path: Path = DEFAULT_DATA_DIR / "environment.sqlite3"
    geography_db_path: Path = DEFAULT_DATA_DIR / "geography.sqlite3"
    import_path: Path = DEFAULT_DATA_DIR / "imports.json"
    database_url: str | None = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    admin_token: str | None = None
    cors_origin_regex: str | None = None
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]
