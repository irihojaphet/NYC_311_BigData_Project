from __future__ import annotations

import pytest

from src.assistant import strip_sql_fences, validate_select_sql


def test_strip_markdown_sql_fence():
    assert strip_sql_fences("```sql\nSELECT 1;\n```") == "SELECT 1"


def test_allows_read_only_analytics_query_and_adds_limit():
    sql = validate_select_sql(
        "SELECT borough, COUNT(*) AS requests FROM vw_311_analytics GROUP BY borough",
        max_rows=25,
    )
    assert "vw_311_analytics" in sql.lower()
    assert "limit 25" in sql.lower()


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM vw_311_analytics",
        "DROP VIEW vw_311_analytics",
        "SELECT * FROM raw_311_requests",
        "SELECT * FROM vw_311_analytics; SELECT 1",
    ],
)
def test_rejects_unsafe_or_unapproved_sql(sql):
    with pytest.raises(ValueError):
        validate_select_sql(sql)


def test_allows_cte_that_reads_only_the_approved_view():
    sql = validate_select_sql(
        "WITH x AS (SELECT borough FROM vw_311_analytics) SELECT borough FROM x",
        max_rows=10,
    )
    assert "WITH" in sql
    assert "LIMIT 10" in sql
