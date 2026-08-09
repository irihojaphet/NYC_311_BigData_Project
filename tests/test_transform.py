from __future__ import annotations

import pytest

from src.transform import clean_records


def record(
    request_id: str,
    created: str = "2025-01-01T10:00:00.000",
    closed: str = "2025-01-01T12:30:00.000",
    **updates,
):
    value = {
        "unique_key": request_id,
        "created_date": created,
        "closed_date": closed,
        "agency": "NYPD",
        "complaint_type": "Noise - Residential",
        "descriptor": None,
        "location_type": "Residential Building",
        "incident_zip": "10451",
        "city": "Bronx",
        "borough": "Bronx",
        "open_data_channel_type": "Phone",
        "latitude": "40.82",
        "longitude": "-73.91",
        "status": "Closed",
    }
    value.update(updates)
    return value


def test_resolution_time_and_derived_fields():
    clean, quality = clean_records([record("100")])
    assert len(clean) == 1
    assert clean.iloc[0]["resolution_hours"] == pytest.approx(2.5)
    assert clean.iloc[0]["created_hour"] == 10
    assert clean.iloc[0]["day_of_week"] == "Wednesday"
    assert clean.iloc[0]["descriptor"] == "UNKNOWN"
    assert bool(clean.iloc[0]["is_map_valid"]) is True
    assert quality["clean_rows"] == 1


def test_duplicate_and_negative_duration_are_removed():
    records = [
        record("100"),
        record("100", descriptor="Duplicate replacement"),
        record("101", created="2025-01-02T12:00:00.000", closed="2025-01-02T10:00:00.000"),
    ]
    clean, quality = clean_records(records)
    assert clean["request_id"].tolist() == [100]
    assert quality["duplicate_request_id"] == 1
    assert quality["negative_resolution_time"] == 1


def test_missing_critical_category_is_removed():
    clean, quality = clean_records([record("100", agency=None)])
    assert clean.empty
    assert quality["missing_critical_categories"] == 1


def test_non_numeric_coordinates_are_kept_but_not_mappable():
    clean, quality = clean_records([record("100", latitude="bad", longitude=None)])
    assert len(clean) == 1
    assert bool(clean.iloc[0]["is_map_valid"]) is False
    assert quality["missing_coordinates"] == 1
