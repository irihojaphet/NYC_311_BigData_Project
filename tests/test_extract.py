from __future__ import annotations

from src.extract import month_bounds


def test_month_bounds_normal_month():
    assert month_bounds(2025, 2) == (
        "2025-02-01T00:00:00.000",
        "2025-03-01T00:00:00.000",
    )


def test_month_bounds_december_rolls_year():
    assert month_bounds(2025, 12) == (
        "2025-12-01T00:00:00.000",
        "2026-01-01T00:00:00.000",
    )
