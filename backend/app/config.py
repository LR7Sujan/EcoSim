from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ECOSIM_", env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8", extra="ignore",
    )
    scenario_db_path: Path = PROJECT_ROOT / "backend" / "data" / "local" / "scenarios.sqlite3"
    baseline_area_partitions: Path | None = None
    environment_db_path: Path = PROJECT_ROOT / "backend" / "data" / "local" / "environment.sqlite3"
    geography_db_path: Path = PROJECT_ROOT / "backend" / "data" / "local" / "geography.sqlite3"
    import_path: Path = PROJECT_ROOT / "backend" / "data" / "local" / "imports.json"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]
