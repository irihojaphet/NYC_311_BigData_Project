"""Generate EDA tables, findings and charts from clean CSV or PostgreSQL."""

from __future__ import annotations

import argparse
import logging

import pandas as pd

from src.config import settings
from src.database import get_engine, read_clean_data
from src.eda import run_eda
from src.logging_config import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser(description="Run NYC 311 exploratory data analysis")
    parser.add_argument("--from-database", action="store_true")
    args = parser.parse_args()
    settings.ensure_directories()
    configure_logging(settings.log_dir / "eda.log")

    if args.from_database:
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is required with --from-database")
        engine = get_engine(settings.database_url)
        frame = read_clean_data(engine)
        engine.dispose()
    else:
        path = settings.processed_dir / "clean_311_requests.csv"
        if not path.exists():
            raise FileNotFoundError("Run run_pipeline.py before EDA")
        frame = pd.read_csv(path)

    summary = run_eda(frame, settings.figures_dir, settings.processed_dir)
    logging.getLogger("nyc311.eda.command").info("EDA summary: %s", summary)


if __name__ == "__main__":
    main()
