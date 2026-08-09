"""Cleaning, validation, and feature engineering for NYC 311 records."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


LOGGER = logging.getLogger("nyc311.transform")

SOURCE_COLUMNS = [
    "unique_key",
    "created_date",
    "closed_date",
    "agency",
    "agency_name",
    "complaint_type",
    "descriptor",
    "location_type",
    "incident_zip",
    "city",
    "borough",
    "open_data_channel_type",
    "latitude",
    "longitude",
    "status",
]

CLEAN_COLUMNS = [
    "request_id",
    "created_at",
    "closed_at",
    "agency",
    "complaint_type",
    "descriptor",
    "location_type",
    "incident_zip",
    "city",
    "borough",
    "channel",
    "latitude",
    "longitude",
    "created_year",
    "created_month",
    "month_name",
    "day_of_week",
    "created_hour",
    "resolution_hours",
    "is_map_valid",
    "modelling_eligible",
]


def _normalise_category(series: pd.Series) -> pd.Series:
    text = series.astype("string").str.strip().str.upper()
    return text.mask(text.isna() | text.eq(""), "UNKNOWN")


def clean_records(records: list[dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Return a validated analytics dataframe and a detailed quality report."""
    initial_rows = len(records)
    frame = pd.DataFrame(records)
    for column in SOURCE_COLUMNS:
        if column not in frame.columns:
            frame[column] = pd.NA
    frame = frame[SOURCE_COLUMNS].copy()

    frame["request_id"] = pd.to_numeric(frame["unique_key"], errors="coerce").astype("Int64")
    missing_request_id = int(frame["request_id"].isna().sum())
    frame = frame.dropna(subset=["request_id"])

    duplicate_rows = int(frame.duplicated(subset=["request_id"]).sum())
    frame = frame.drop_duplicates(subset=["request_id"], keep="last")

    frame["created_at"] = pd.to_datetime(frame["created_date"], errors="coerce")
    frame["closed_at"] = pd.to_datetime(frame["closed_date"], errors="coerce")
    invalid_dates = int(frame[["created_at", "closed_at"]].isna().any(axis=1).sum())
    frame = frame.dropna(subset=["created_at", "closed_at"])

    frame["agency"] = _normalise_category(frame["agency"])
    frame["complaint_type"] = _normalise_category(frame["complaint_type"])
    critical_missing = frame["agency"].eq("UNKNOWN") | frame["complaint_type"].eq("UNKNOWN")
    missing_critical_categories = int(critical_missing.sum())
    frame = frame.loc[~critical_missing].copy()

    for column in ("descriptor", "location_type", "city", "borough", "open_data_channel_type"):
        frame[column] = _normalise_category(frame[column])
    frame["incident_zip"] = frame["incident_zip"].astype("string").str.strip().fillna("UNKNOWN")

    frame["latitude"] = pd.to_numeric(frame["latitude"], errors="coerce")
    frame["longitude"] = pd.to_numeric(frame["longitude"], errors="coerce")
    frame["resolution_hours"] = (
        (frame["closed_at"] - frame["created_at"]).dt.total_seconds() / 3600.0
    )
    negative_duration = int(frame["resolution_hours"].lt(0).sum())
    frame = frame.loc[frame["resolution_hours"].ge(0)].copy()

    frame["created_year"] = frame["created_at"].dt.year.astype("int16")
    frame["created_month"] = frame["created_at"].dt.month.astype("int8")
    frame["month_name"] = frame["created_at"].dt.strftime("%b")
    frame["day_of_week"] = frame["created_at"].dt.day_name()
    frame["created_hour"] = frame["created_at"].dt.hour.astype("int8")
    frame["channel"] = frame["open_data_channel_type"]
    frame["is_map_valid"] = (
        frame["latitude"].between(40.40, 41.00)
        & frame["longitude"].between(-74.30, -73.60)
    )
    # The prediction question is intentionally scoped to closures within one year.
    frame["modelling_eligible"] = frame["resolution_hours"].between(0, 24 * 365)

    frame["request_id"] = frame["request_id"].astype("int64")
    clean = frame[CLEAN_COLUMNS].sort_values(["created_at", "request_id"]).reset_index(drop=True)
    clean["resolution_hours"] = clean["resolution_hours"].round(4)

    quality = {
        "initial_rows": initial_rows,
        "clean_rows": int(len(clean)),
        "dropped_rows": int(initial_rows - len(clean)),
        "missing_request_id": missing_request_id,
        "duplicate_request_id": duplicate_rows,
        "invalid_or_missing_dates": invalid_dates,
        "missing_critical_categories": missing_critical_categories,
        "negative_resolution_time": negative_duration,
        "missing_coordinates": int(clean[["latitude", "longitude"]].isna().any(axis=1).sum()),
        "valid_map_rows": int(clean["is_map_valid"].sum()),
        "modelling_eligible_rows": int(clean["modelling_eligible"].sum()),
        "columns": CLEAN_COLUMNS,
    }
    LOGGER.info(
        "Cleaning finished - %s clean rows, %s dropped, %s duplicate IDs removed",
        len(clean),
        initial_rows - len(clean),
        duplicate_rows,
    )
    return clean, quality


def save_clean_outputs(
    frame: pd.DataFrame,
    quality: dict[str, Any],
    processed_dir: Path,
) -> tuple[Path, Path]:
    processed_dir.mkdir(parents=True, exist_ok=True)
    csv_path = processed_dir / "clean_311_requests.csv"
    quality_path = processed_dir / "data_quality_report.json"
    frame.to_csv(csv_path, index=False)
    with quality_path.open("w", encoding="utf-8") as stream:
        json.dump(quality, stream, indent=2)
    LOGGER.info("Saved clean data to %s", csv_path)
    return csv_path, quality_path


def dataframe_for_database(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert pandas nulls and timestamps to values accepted by PostgreSQL."""
    records = frame.to_dict(orient="records")
    for record in records:
        for key, value in list(record.items()):
            if value is None or pd.isna(value):
                record[key] = None
            elif isinstance(value, pd.Timestamp):
                record[key] = value.to_pydatetime()
            elif isinstance(value, np.generic):
                record[key] = value.item()
    return records
