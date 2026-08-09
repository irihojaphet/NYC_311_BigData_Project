"""Command-line entry point for extract, transform and PostgreSQL load."""

from __future__ import annotations

import argparse
import logging

from src.config import Settings, settings
from src.database import apply_schema, get_engine, load_clean_records, load_raw_records, table_counts
from src.extract import extract_year
from src.logging_config import configure_logging
from src.transform import clean_records, save_clean_outputs


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the NYC 311 ETL pipeline")
    parser.add_argument("--year", type=int, default=settings.data_year)
    parser.add_argument("--records-per-month", type=int, default=settings.records_per_month)
    parser.add_argument("--force", action="store_true", help="Ignore local JSON caches")
    parser.add_argument("--skip-database", action="store_true", help="Generate local outputs without PostgreSQL")
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    settings.ensure_directories()
    configure_logging(settings.log_dir / "pipeline.log", args.verbose)
    logger = logging.getLogger("nyc311.pipeline")
    logger.info("Starting NYC 311 ETL for year %s", args.year)

    records = extract_year(
        settings,
        year=args.year,
        records_per_month=args.records_per_month,
        force=args.force,
    )
    clean, quality = clean_records(records)
    save_clean_outputs(clean, quality, settings.processed_dir)

    if args.skip_database:
        logger.warning("PostgreSQL load was skipped by command-line option")
    elif not settings.database_url:
        raise RuntimeError("DATABASE_URL is missing. Add it to .env or use --skip-database for local validation.")
    else:
        engine = get_engine(settings.database_url)
        apply_schema(engine, settings.project_root / "sql" / "schema.sql")
        load_raw_records(engine, records)
        load_clean_records(engine, clean)
        logger.info("Database counts after load: %s", table_counts(engine))
        engine.dispose()

    logger.info("Pipeline completed successfully")


if __name__ == "__main__":
    main()
