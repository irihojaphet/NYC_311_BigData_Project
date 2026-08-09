"""Reliable extraction from the NYC Open Data Socrata API."""

from __future__ import annotations

import calendar
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import Settings


LOGGER = logging.getLogger("nyc311.extract")

SELECTED_FIELDS = (
    "unique_key,created_date,closed_date,agency,agency_name,complaint_type,"
    "descriptor,location_type,incident_zip,city,borough,open_data_channel_type,"
    "latitude,longitude,status"
)


def build_session(app_token: str | None = None) -> requests.Session:
    """Return a session that retries rate limits and temporary server failures."""
    retry = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": "AUCA-NYC311-BigData-Project/1.0"})
    if app_token:
        session.headers.update({"X-App-Token": app_token})
    return session


def month_bounds(year: int, month: int) -> tuple[str, str]:
    """Return inclusive start and exclusive end timestamps for one month."""
    start = f"{year:04d}-{month:02d}-01T00:00:00.000"
    if month == 12:
        end = f"{year + 1:04d}-01-01T00:00:00.000"
    else:
        end = f"{year:04d}-{month + 1:02d}-01T00:00:00.000"
    return start, end


def cache_path(raw_dir: Path, year: int, month: int, limit: int) -> Path:
    return raw_dir / f"nyc311_{year}_{month:02d}_limit{limit}.json"


def _read_cache(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as stream:
        cached = json.load(stream)
    if isinstance(cached, dict) and "records" in cached:
        records = cached["records"]
    else:
        records = cached
    if not isinstance(records, list):
        raise ValueError(f"Cache {path} does not contain a list of API records")
    return records


def _write_cache(
    path: Path,
    records: list[dict[str, Any]],
    *,
    url: str,
    params: dict[str, Any],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "metadata": {
            "source_url": url,
            "extracted_at_utc": datetime.now(UTC).isoformat(),
            "query": params,
            "record_count": len(records),
        },
        "records": records,
    }
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(payload, stream, ensure_ascii=False)
    temporary.replace(path)


def extract_month(
    settings: Settings,
    *,
    year: int,
    month: int,
    limit: int,
    force: bool = False,
    session: requests.Session | None = None,
) -> list[dict[str, Any]]:
    """Extract one month, reading a previously successful cache when possible."""
    path = cache_path(settings.raw_dir, year, month, limit)
    if path.exists() and not force:
        records = _read_cache(path)
        LOGGER.info("Using cache %s - %s rows", path.name, len(records))
        return records

    start, end = month_bounds(year, month)
    params = {
        "$select": SELECTED_FIELDS,
        "$where": (
            f"created_date >= '{start}' AND created_date < '{end}' "
            "AND closed_date IS NOT NULL"
        ),
        "$order": "created_date ASC, unique_key ASC",
        "$limit": limit,
    }
    own_session = session is None
    session = session or build_session(settings.socrata_app_token)
    LOGGER.info("Requesting %s %s (maximum %s rows)", calendar.month_name[month], year, limit)
    try:
        response = session.get(
            settings.api_url,
            params=params,
            timeout=settings.request_timeout_seconds,
        )
        response.raise_for_status()
        records = response.json()
        if not isinstance(records, list):
            raise ValueError("NYC API response was not a JSON list")
        if not records:
            LOGGER.warning("The API returned no records for %s-%02d", year, month)
        _write_cache(path, records, url=settings.api_url, params=params)
        LOGGER.info("Saved %s records to %s", len(records), path.name)
        return records
    except (requests.RequestException, ValueError, json.JSONDecodeError):
        if path.exists():
            LOGGER.exception("Live request failed; recovering from %s", path.name)
            return _read_cache(path)
        LOGGER.exception("Extraction failed and no cache is available for %s-%02d", year, month)
        raise
    finally:
        if own_session:
            session.close()


def extract_year(
    settings: Settings,
    *,
    year: int | None = None,
    records_per_month: int | None = None,
    force: bool = False,
) -> list[dict[str, Any]]:
    """Extract a reproducible month-stratified sample for a complete year."""
    year = year or settings.data_year
    limit = records_per_month or settings.records_per_month
    if limit < 1 or limit > 50_000:
        raise ValueError("records_per_month must be between 1 and 50,000")

    session = build_session(settings.socrata_app_token)
    all_records: list[dict[str, Any]] = []
    try:
        for month in range(1, 13):
            all_records.extend(
                extract_month(
                    settings,
                    year=year,
                    month=month,
                    limit=limit,
                    force=force,
                    session=session,
                )
            )
    finally:
        session.close()

    LOGGER.info("Extraction finished - %s records received", len(all_records))
    return all_records
