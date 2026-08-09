"""Train models, export predictions and optionally load them into PostgreSQL."""

from __future__ import annotations

import argparse
import logging

import pandas as pd

from src.config import settings
from src.database import get_engine, load_predictions, read_clean_data
from src.logging_config import configure_logging
from src.modeling import train_and_evaluate


def main() -> None:
    parser = argparse.ArgumentParser(description="Train NYC 311 resolution-time models")
    parser.add_argument("--from-database", action="store_true")
    parser.add_argument("--load-predictions", action="store_true")
    args = parser.parse_args()
    settings.ensure_directories()
    configure_logging(settings.log_dir / "modeling.log")

    engine = None
    if args.from_database:
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is required with --from-database")
        engine = get_engine(settings.database_url)
        frame = read_clean_data(engine)
    else:
        path = settings.processed_dir / "clean_311_requests.csv"
        if not path.exists():
            raise FileNotFoundError("Run run_pipeline.py before training")
        frame = pd.read_csv(path)

    summary = train_and_evaluate(frame, settings.model_dir, settings.processed_dir, settings.figures_dir)
    if args.load_predictions:
        if not settings.database_url:
            raise RuntimeError("DATABASE_URL is required with --load-predictions")
        engine = engine or get_engine(settings.database_url)
        predictions = pd.read_csv(settings.processed_dir / "model_predictions.csv")
        load_predictions(engine, predictions)
    if engine is not None:
        engine.dispose()
    logging.getLogger("nyc311.model.command").info("Model summary: %s", summary)


if __name__ == "__main__":
    main()
