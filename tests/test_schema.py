from pathlib import Path


def test_schema_contains_required_raw_clean_prediction_and_view_objects():
    sql = (Path(__file__).resolve().parents[1] / "sql" / "schema.sql").read_text().lower()
    assert "create table if not exists raw_311_requests" in sql
    assert "payload jsonb" in sql
    assert "create table if not exists clean_311_requests" in sql
    assert "create table if not exists model_predictions" in sql
    assert "create or replace view vw_311_analytics" in sql
