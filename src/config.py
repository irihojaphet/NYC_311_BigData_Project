"""Configuration loaded from environment variables or a local .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def _as_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, received {value!r}") from exc


@dataclass(frozen=True)
class Settings:
    project_root: Path = PROJECT_ROOT
    api_url: str = os.getenv(
        "NYC_311_API_URL",
        "https://data.cityofnewyork.us/resource/erm2-nwe9.json",
    )
    socrata_app_token: str | None = os.getenv("SOCRATA_APP_TOKEN") or None
    database_url: str | None = os.getenv("DATABASE_URL") or None
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY") or None
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    data_year: int = _as_int("DATA_YEAR", 2025)
    records_per_month: int = _as_int("RECORDS_PER_MONTH", 2500)
    request_timeout_seconds: int = _as_int("REQUEST_TIMEOUT_SECONDS", 30)
    max_query_rows: int = _as_int("MAX_QUERY_ROWS", 50)
    statement_timeout_ms: int = _as_int("STATEMENT_TIMEOUT_MS", 5000)

    @property
    def raw_dir(self) -> Path:
        return self.project_root / "data" / "raw"

    @property
    def processed_dir(self) -> Path:
        return self.project_root / "data" / "processed"

    @property
    def figures_dir(self) -> Path:
        return self.project_root / "reports" / "figures"

    @property
    def output_dir(self) -> Path:
        return self.project_root / "reports" / "output"

    @property
    def model_dir(self) -> Path:
        return self.project_root / "models"

    @property
    def log_dir(self) -> Path:
        return self.project_root / "logs"

    def ensure_directories(self) -> None:
        for directory in (
            self.raw_dir,
            self.processed_dir,
            self.figures_dir,
            self.output_dir,
            self.model_dir,
            self.log_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


settings = Settings()
