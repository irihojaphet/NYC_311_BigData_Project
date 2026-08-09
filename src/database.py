"""PostgreSQL schema, idempotent loading, exports, and query helpers."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from .transform import dataframe_for_database


LOGGER = logging.getLogger("nyc311.database")


def get_engine(database_url: str) -> Engine:
    if not database_url.lower().startswith(("postgresql://", "postgresql+psycopg2://")):
        raise ValueError("DATABASE_URL must point to PostgreSQL")
    return create_engine(database_url, pool_pre_ping=True, future=True)


def apply_schema(engine: Engine, schema_path: Path) -> None:
    """Create tables, indexes and the analytics view."""
    sql = schema_path.read_text(encoding="utf-8")
    with engine.begin() as connection:
        connection.exec_driver_sql(sql)
    LOGGER.info("PostgreSQL schema is ready")


def _chunks(values: list[Any], size: int = 1000) -> Iterable[list[Any]]:
    for start in range(0, len(values), size):
        yield values[start : start + size]


def load_raw_records(engine: Engine, records: list[dict[str, Any]]) -> int:
    """Insert exact source objects into JSONB without duplicating request IDs."""
    prepared = []
    for record in records:
        request_id = record.get("unique_key")
        if request_id is None:
            continue
        try:
            request_id = int(request_id)
        except (TypeError, ValueError):
            continue
        prepared.append(
            {
                "request_id": request_id,
                "payload": json.dumps(record, ensure_ascii=False),
                "extracted_at": datetime.now(UTC),
            }
        )

    statement = text(
        """
        INSERT INTO raw_311_requests (request_id, payload, extracted_at)
        VALUES (:request_id, CAST(:payload AS JSONB), :extracted_at)
        ON CONFLICT (request_id) DO NOTHING
        """
    )
    with engine.begin() as connection:
        for batch in _chunks(prepared):
            connection.execute(statement, batch)
    LOGGER.info("Processed %s raw records for idempotent loading", len(prepared))
    return len(prepared)


def load_clean_records(engine: Engine, frame: pd.DataFrame) -> int:
    """Upsert cleaned rows so corrected transformations replace old values."""
    records = dataframe_for_database(frame)
    columns = [
        "request_id", "created_at", "closed_at", "agency", "complaint_type",
        "descriptor", "location_type", "incident_zip", "city", "borough",
        "channel", "latitude", "longitude", "created_year", "created_month",
        "month_name", "day_of_week", "created_hour", "resolution_hours",
        "is_map_valid", "modelling_eligible",
    ]
    values = ", ".join(f":{column}" for column in columns)
    updates = ", ".join(
        f"{column} = EXCLUDED.{column}" for column in columns if column != "request_id"
    )
    statement = text(
        f"""
        INSERT INTO clean_311_requests ({', '.join(columns)})
        VALUES ({values})
        ON CONFLICT (request_id) DO UPDATE SET {updates}, loaded_at = CURRENT_TIMESTAMP
        """
    )
    with engine.begin() as connection:
        for batch in _chunks(records):
            connection.execute(statement, batch)
    LOGGER.info("Upserted %s clean records", len(records))
    return len(records)


def load_predictions(engine: Engine, predictions: pd.DataFrame) -> int:
    columns = [
        "request_id", "actual_resolution_hours", "predicted_resolution_hours",
        "absolute_error_hours", "model_name", "split_name",
    ]
    records = predictions[columns].where(pd.notna(predictions[columns]), None).to_dict("records")
    statement = text(
        """
        INSERT INTO model_predictions (
            request_id, actual_resolution_hours, predicted_resolution_hours,
            absolute_error_hours, model_name, split_name
        ) VALUES (
            :request_id, :actual_resolution_hours, :predicted_resolution_hours,
            :absolute_error_hours, :model_name, :split_name
        )
        ON CONFLICT (request_id) DO UPDATE SET
            actual_resolution_hours = EXCLUDED.actual_resolution_hours,
            predicted_resolution_hours = EXCLUDED.predicted_resolution_hours,
            absolute_error_hours = EXCLUDED.absolute_error_hours,
            model_name = EXCLUDED.model_name,
            split_name = EXCLUDED.split_name,
            generated_at = CURRENT_TIMESTAMP
        """
    )
    with engine.begin() as connection:
        for batch in _chunks(records):
            connection.execute(statement, batch)
    LOGGER.info("Upserted %s model predictions", len(records))
    return len(records)


def table_counts(engine: Engine) -> dict[str, int]:
    with engine.connect() as connection:
        return {
            table: int(connection.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one())
            for table in ("raw_311_requests", "clean_311_requests", "model_predictions")
        }


def read_clean_data(engine: Engine) -> pd.DataFrame:
    return pd.read_sql_query("SELECT * FROM clean_311_requests ORDER BY created_at", engine)
