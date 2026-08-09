"""Gemini-powered, read-only natural-language-to-SQL assistant."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict, dataclass
from typing import Any

from google import genai
import sqlglot
from sqlglot import expressions as exp
from sqlalchemy import text
from sqlalchemy.engine import Engine


LOGGER = logging.getLogger("nyc311.assistant")
ALLOWED_VIEW = "vw_311_analytics"
FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|copy|call|do|execute)\b",
    flags=re.IGNORECASE,
)

SCHEMA_DESCRIPTION = """
PostgreSQL view: vw_311_analytics
Columns:
- request_id BIGINT: unique service-request identifier
- created_at TIMESTAMP, closed_at TIMESTAMP
- agency TEXT, complaint_type TEXT, descriptor TEXT, location_type TEXT
- incident_zip TEXT, city TEXT, borough TEXT, channel TEXT
- latitude DOUBLE PRECISION, longitude DOUBLE PRECISION
- created_year INTEGER, created_month INTEGER, month_name TEXT
- day_of_week TEXT, created_hour INTEGER
- resolution_hours DOUBLE PRECISION
- is_map_valid BOOLEAN, modelling_eligible BOOLEAN
- actual_resolution_hours DOUBLE PRECISION (test rows only)
- predicted_resolution_hours DOUBLE PRECISION (test rows only)
- absolute_error_hours DOUBLE PRECISION (test rows only)
- model_name TEXT (test rows only)
""".strip()


@dataclass
class AssistantResult:
    question: str
    status: str
    answer: str
    sql: str | None = None
    rows: list[dict[str, Any]] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def strip_sql_fences(value: str) -> str:
    cleaned = value.strip()
    cleaned = re.sub(r"^```(?:sql|postgresql)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    cleaned = cleaned.strip()
    if cleaned.lower().startswith("sql:"):
        cleaned = cleaned[4:].strip()
    return cleaned.rstrip(";").strip()


def validate_select_sql(sql: str, max_rows: int = 50) -> str:
    """Validate one read-only statement and enforce a small result limit."""
    sql = strip_sql_fences(sql)
    if not sql or FORBIDDEN.search(sql) or ";" in sql:
        raise ValueError("Only one read-only SELECT statement is allowed")
    try:
        parsed = sqlglot.parse_one(sql, read="postgres")
    except sqlglot.errors.ParseError as exc:
        raise ValueError("The generated SQL could not be parsed") from exc

    if not isinstance(parsed, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        raise ValueError("The generated SQL is not a SELECT query")
    forbidden_nodes = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter)
    if any(isinstance(node, forbidden_nodes) for node in parsed.walk()):
        raise ValueError("The generated SQL contains a forbidden operation")

    table_names = {table.name.lower() for table in parsed.find_all(exp.Table)}
    cte_names = {cte.alias_or_name.lower() for cte in parsed.find_all(exp.CTE)}
    external_tables = table_names - cte_names
    if external_tables != {ALLOWED_VIEW}:
        raise ValueError(f"Queries may use only {ALLOWED_VIEW}")
    if parsed.args.get("limit") is None:
        parsed = parsed.limit(max_rows)
    return parsed.sql(dialect="postgres")


class DataAssistant:
    def __init__(
        self,
        engine: Engine,
        api_key: str,
        *,
        model: str = "gemini-flash-latest",
        max_rows: int = 50,
        statement_timeout_ms: int = 5000,
    ) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY is required")
        self.engine = engine
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.max_rows = max_rows
        self.statement_timeout_ms = statement_timeout_ms

    def _generate(self, prompt: str) -> str:
        response = self.client.models.generate_content(model=self.model, contents=prompt)
        text_value = getattr(response, "text", None)
        if not text_value:
            raise RuntimeError("Gemini returned an empty response")
        return text_value.strip()

    def question_to_sql(self, question: str, previous_error: str | None = None) -> str:
        error_instruction = ""
        if previous_error:
            error_instruction = (
                "\nThe previous query failed with this database error. Correct it once:\n"
                f"{previous_error[:800]}\n"
            )
        prompt = f"""
You translate data questions into PostgreSQL SQL.

{SCHEMA_DESCRIPTION}

Rules:
1. Return SQL only, with no Markdown and no explanation.
2. Query only {ALLOWED_VIEW}.
3. Generate exactly one SELECT statement. Never modify data.
4. Use PostgreSQL syntax and add LIMIT {self.max_rows} to detail queries.
5. Use ILIKE for user-provided category text when case may differ.
6. If the question cannot be answered from this schema, return exactly:
   SELECT 'QUESTION_NOT_ANSWERABLE' AS message
   FROM {ALLOWED_VIEW} LIMIT 1

Question: {question}
{error_instruction}
""".strip()
        return validate_select_sql(self._generate(prompt), self.max_rows)

    def execute(self, sql: str) -> list[dict[str, Any]]:
        with self.engine.connect() as connection:
            transaction = connection.begin()
            try:
                connection.execute(text("SET TRANSACTION READ ONLY"))
                connection.execute(text(f"SET LOCAL statement_timeout = '{self.statement_timeout_ms}ms'"))
                result = connection.exec_driver_sql(sql)
                rows = [dict(row._mapping) for row in result]
                transaction.commit()
                return rows
            except Exception:
                transaction.rollback()
                raise

    def summarise(self, question: str, sql: str, rows: list[dict[str, Any]]) -> str:
        if rows and rows[0].get("message") == "QUESTION_NOT_ANSWERABLE":
            return "That question cannot be answered using the available NYC 311 columns. Please ask about requests, agencies, complaint types, boroughs, dates, resolution time, or model predictions."
        prompt = f"""
Answer the user's question using only the database result below.
Use clear, concise English. Mention units where applicable. Do not invent values.
If the result is empty, say that no matching records were found.

Question: {question}
SQL: {sql}
Database result: {json.dumps(rows, default=str)[:12000]}
""".strip()
        return self._generate(prompt)

    def ask(self, question: str) -> AssistantResult:
        question = question.strip()
        if not question:
            return AssistantResult(question=question, status="error", answer="Please enter a question.")
        sql: str | None = None
        try:
            sql = self.question_to_sql(question)
            try:
                rows = self.execute(sql)
            except Exception as first_error:
                LOGGER.warning("First generated query failed; attempting one repair: %s", first_error)
                sql = self.question_to_sql(question, previous_error=str(first_error))
                rows = self.execute(sql)
            answer = self.summarise(question, sql, rows)
            return AssistantResult(question=question, status="ok", answer=answer, sql=sql, rows=rows)
        except Exception as exc:
            LOGGER.exception("Assistant request failed")
            return AssistantResult(
                question=question,
                status="error",
                answer="I could not answer that safely from the dataset. Try a simpler question using a borough, agency, complaint type, date, or resolution time.",
                sql=sql,
                error=str(exc),
            )
