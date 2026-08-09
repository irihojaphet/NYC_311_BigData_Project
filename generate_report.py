"""Generate the project PDF report from real pipeline outputs."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.config import settings
from src.dashboard_preview import create_dashboard_preview


NAVY = colors.HexColor("#17324D")
TEAL = colors.HexColor("#167D9A")
LIGHT = colors.HexColor("#EDF3F5")
GOLD = colors.HexColor("#EAA85C")
GREY = colors.HexColor("#53677A")


def read_json(path: Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not path.exists():
        return default or {}
    with path.open("r", encoding="utf-8") as stream:
        return json.load(stream)


def fmt(value: Any, digits: int = 2) -> str:
    if value is None or pd.isna(value):
        return "N/A"
    if isinstance(value, (int,)):
        return f"{value:,}"
    if isinstance(value, float):
        return f"{value:,.{digits}f}"
    return str(value)


def add_page_number(canvas, doc) -> None:
    canvas.saveState()
    if doc.page > 1:
        canvas.setStrokeColor(colors.HexColor("#D7E0E5"))
        canvas.line(0.65 * inch, 0.52 * inch, 7.85 * inch, 0.52 * inch)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(GREY)
        canvas.drawString(0.68 * inch, 0.33 * inch, "NYC 311 Big Data Final Project")
        canvas.drawRightString(7.82 * inch, 0.33 * inch, f"Page {doc.page}")
    canvas.restoreState()


def image_if_exists(path: Path, width: float = 6.9 * inch, height: float | None = None):
    if not path.exists():
        return Paragraph(f"[Figure not generated: {path.name}]", STYLES["Note"])
    if height is None:
        from PIL import Image as PILImage

        with PILImage.open(path) as image:
            ratio = image.height / image.width
        height = width * ratio
    return Image(str(path), width=width, height=min(height, 5.9 * inch))


def report_table(data: list[list[Any]], widths=None, header: bool = True) -> Table:
    converted = [[Paragraph(str(cell), STYLES["TableText"]) for cell in row] for row in data]
    table = Table(converted, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD7DE")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        style.extend([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ])
    for row in range(1 if header else 0, len(data)):
        if row % 2 == 0:
            style.append(("BACKGROUND", (0, row), (-1, row), colors.HexColor("#F6F9FA")))
    table.setStyle(TableStyle(style))
    return table


SAMPLE_STYLES = getSampleStyleSheet()
STYLES = {
    "Title": ParagraphStyle("Title", parent=SAMPLE_STYLES["Title"], fontName="Helvetica-Bold", fontSize=25, leading=30, textColor=NAVY, alignment=TA_LEFT, spaceAfter=14),
    "Subtitle": ParagraphStyle("Subtitle", parent=SAMPLE_STYLES["Normal"], fontSize=12, leading=17, textColor=GREY, spaceAfter=18),
    "H1": ParagraphStyle("H1", parent=SAMPLE_STYLES["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=NAVY, spaceBefore=10, spaceAfter=8),
    "H2": ParagraphStyle("H2", parent=SAMPLE_STYLES["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=TEAL, spaceBefore=8, spaceAfter=5),
    "Body": ParagraphStyle("Body", parent=SAMPLE_STYLES["BodyText"], fontSize=9.5, leading=14.2, textColor=colors.HexColor("#243746"), spaceAfter=7),
    "Bullet": ParagraphStyle("Bullet", parent=SAMPLE_STYLES["BodyText"], fontSize=9.2, leading=13.5, leftIndent=14, firstLineIndent=-8, bulletIndent=0, spaceAfter=4),
    "Note": ParagraphStyle("Note", parent=SAMPLE_STYLES["BodyText"], fontSize=8.5, leading=12, textColor=GREY, backColor=LIGHT, borderPadding=7, spaceAfter=8),
    "Caption": ParagraphStyle("Caption", parent=SAMPLE_STYLES["BodyText"], fontSize=7.8, leading=10.5, textColor=GREY, alignment=TA_CENTER, spaceBefore=3, spaceAfter=8),
    "TableText": ParagraphStyle("TableText", parent=SAMPLE_STYLES["BodyText"], fontSize=7.8, leading=10.5, textColor=colors.HexColor("#243746")),
    "CoverMeta": ParagraphStyle("CoverMeta", parent=SAMPLE_STYLES["BodyText"], fontSize=10.5, leading=17, textColor=GREY),
}


def p(text_value: str, style: str = "Body") -> Paragraph:
    return Paragraph(text_value, STYLES[style])


def bullet(text_value: str) -> Paragraph:
    return Paragraph(f"- {text_value}", STYLES["Bullet"])


def generate_report(output_path: Path) -> Path:
    settings.ensure_directories()
    info_path = settings.project_root / "project_info.json"
    if not info_path.exists():
        info_path = settings.project_root / "project_info.example.json"
    info = read_json(info_path)
    quality = read_json(settings.processed_dir / "data_quality_report.json")
    eda = read_json(settings.processed_dir / "eda_summary.json")
    models = read_json(settings.processed_dir / "model_summary.json")

    tableau_path = settings.processed_dir / "tableau_311_export.csv"
    dashboard_preview = settings.figures_dir / "dashboard_preview.png"
    if tableau_path.exists():
        create_dashboard_preview(pd.read_csv(tableau_path), dashboard_preview)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.68 * inch,
        rightMargin=0.68 * inch,
        topMargin=0.62 * inch,
        bottomMargin=0.7 * inch,
        title="NYC 311 Big Data Final Project Report",
        author=str(info.get("student_name", "Student")),
    )
    story = []

    story.extend([
        Spacer(1, 0.55 * inch),
        p(str(info.get("institution", "Adventist University of Central Africa")).upper(), "CoverMeta"),
        p(str(info.get("course", "Introduction to Big Data")), "CoverMeta"),
        Spacer(1, 0.42 * inch),
        p("NYC 311 Service Request Analytics, Resolution-Time Prediction and AI Assistant", "Title"),
        p("An end-to-end API, PostgreSQL, machine-learning, Tableau and natural-language SQL project", "Subtitle"),
        HRFlowable(width="100%", thickness=3, color=TEAL, spaceBefore=4, spaceAfter=22),
        report_table([
            ["Student", info.get("student_name", "ADD YOUR FULL NAME")],
            ["Student ID", info.get("student_id", "ADD YOUR STUDENT ID")],
            ["Dataset year", "2025"],
            ["Report date", date.today().isoformat()],
        ], widths=[1.35 * inch, 5.45 * inch], header=False),
        Spacer(1, 0.26 * inch),
        p(str(info.get("report_note", "")), "Note"),
        Spacer(1, 0.3 * inch),
        p("Research question", "H2"),
        p("Using information available when an NYC 311 request is created, how accurately can machine-learning models predict the number of hours required to close it?"),
        PageBreak(),
    ])

    story.extend([
        p("Executive summary", "H1"),
        p(
            "This project implements a complete analytical pipeline using the public NYC 311 Service Requests API. "
            "It preserves source records in PostgreSQL JSONB, creates a validated relational analytics layer, "
            "explores volume and resolution patterns, compares Ridge Regression with Random Forest, exports a "
            "Tableau-ready dataset, and provides a Gemini assistant that converts natural-language questions into "
            "validated read-only PostgreSQL queries."
        ),
        p(
            f"The validated run contains <b>{fmt(eda.get('row_count', quality.get('clean_rows', 0)), 0)}</b> clean records. "
            f"The median resolution time is <b>{fmt(eda.get('median_resolution_hours'))} hours</b>. "
            f"The best tested model is <b>{models.get('best_model', 'not yet generated')}</b>, with test "
            f"MAE {fmt(models.get('best_test_mae'))}, RMSE {fmt(models.get('best_test_rmse'))}, and R2 {fmt(models.get('best_test_r2'), 4)}."
        ),
        p("Project outputs", "H2"),
        bullet("Restart-safe API extraction with caching, retry and structured logging."),
        bullet("Separate raw, clean and prediction structures in PostgreSQL."),
        bullet("Reproducible EDA charts and observations calculated from the data."),
        bullet("Two regression models, three metrics and explicit overfitting evidence."),
        bullet("Four-chart Tableau design and a deployable Streamlit assistant workflow."),
        p("1. Dataset and analytical question", "H1"),
        p(
            "NYC 311 provides non-emergency public service-request records. The source contains request times, "
            "responsible agencies, complaint categories, submission channels and geographic fields. These characteristics "
            "support both operational analysis and a meaningful numeric target: resolution time in hours."
        ),
        p(
            "The extraction uses 2025 because it is a completed year. The pipeline requests the same maximum number of "
            "closed records from each month. This creates a manageable, month-stratified systematic sample. It provides "
            "coverage of the whole year, although it is not a perfectly random sample of every NYC request."
        ),
        p("2. Data engineering: Extract, Transform and Load", "H1"),
        p("Extraction", "H2"),
        bullet("Python sends parameterized requests to the NYC Open Data Socrata endpoint."),
        bullet("HTTP 429 and temporary server errors are retried three times with exponential backoff."),
        bullet("Every successful monthly response is cached as JSON, allowing a failed database load to resume without a second download."),
        bullet("Logging reports timestamps, levels, row counts, rejected records and cache recovery."),
        p("Raw and clean storage", "H2"),
        p(
            "The raw table stores each original API object in a JSONB payload keyed by request ID. The clean table stores "
            "typed and validated columns. A separate prediction table contains test outputs, while `vw_311_analytics` "
            "joins clean records with predictions for Tableau and the AI assistant. Primary keys and conflict handling "
            "make repeat runs idempotent."
        ),
    ])

    quality_rows = [["Quality check", "Count"]]
    for label, key in [
        ("Records received", "initial_rows"),
        ("Clean records", "clean_rows"),
        ("Rows dropped", "dropped_rows"),
        ("Duplicate request IDs", "duplicate_request_id"),
        ("Invalid/missing dates", "invalid_or_missing_dates"),
        ("Negative durations", "negative_resolution_time"),
        ("Rows with valid map coordinates", "valid_map_rows"),
        ("Rows eligible for modelling", "modelling_eligible_rows"),
    ]:
        quality_rows.append([label, fmt(quality.get(key, 0), 0)])
    story.extend([
        p("Cleaning and validation results", "H2"),
        report_table(quality_rows, widths=[4.5 * inch, 1.5 * inch]),
        Spacer(1, 8),
        p(
            "Critical IDs, dates, agency and complaint type are required. Optional categories become UNKNOWN. "
            "Durations below zero are rejected. Geographic fields are retained, but only plausible NYC coordinates are "
            "marked for maps. Requests resolved within one year define the modelling scope."
        ),
        p("3. Exploratory data analysis", "H1"),
        p(
            f"The cleaned data has {fmt(eda.get('row_count', 0), 0)} rows and {fmt(eda.get('column_count', 0), 0)} columns. "
            f"{str(eda.get('top_borough', 'Unavailable')).title()} has the highest sampled request count. The most frequent "
            f"complaint type is {str(eda.get('top_complaint_type', 'Unavailable')).title()}. The median resolution time is "
            f"{fmt(eda.get('median_resolution_hours'))} hours and the 99th percentile is {fmt(eda.get('resolution_99th_percentile_hours'))} hours, "
            "showing that resolution time is strongly right-skewed."
        ),
        KeepTogether([
            image_if_exists(settings.figures_dir / "monthly_request_volume.png", width=6.6 * inch),
            p("Figure 1. Monthly record volume in the selected systematic sample.", "Caption"),
        ]),
        KeepTogether([
            image_if_exists(settings.figures_dir / "top_complaint_types.png", width=6.6 * inch),
            p("Figure 2. Most frequent complaint types.", "Caption"),
        ]),
        KeepTogether([
            image_if_exists(settings.figures_dir / "median_resolution_by_borough.png", width=6.6 * inch),
            p("Figure 3. Median resolution time provides a robust comparison for the skewed target.", "Caption"),
        ]),
        p("Interpretation", "H2"),
        p(
            "Request volume and resolution speed describe different operational questions. A borough or agency may "
            "receive many requests without having the longest typical resolution time. The large distance between the "
            "median and upper tail also means that average values alone can be misleading. This motivated use of the "
            "log1p target transformation and MAE alongside RMSE."
        ),
        p("4. Machine learning", "H1"),
        p(
            "The target is resolution_hours. Features are restricted to information available when a request is created: "
            "agency, complaint type, descriptor, location type, borough, channel, day, month, hour and coordinates. "
            "Closure date creates the target but is not a feature. Status, due date and resolution descriptions are also "
            "excluded to prevent target leakage."
        ),
        p(
            "Categorical fields are imputed and one-hot encoded; numeric fields are median-imputed and scaled. Models learn "
            "log1p(resolution_hours) and their outputs are returned to hours with expm1. Earlier months train the models and "
            "the final two months test them, approximating a future-prediction situation."
        ),
    ])

    comparison = models.get("model_comparison", [])
    comparison_rows = [["Model", "Train MAE", "Test MAE", "Train RMSE", "Test RMSE", "Train R2", "Test R2"]]
    for row in comparison:
        comparison_rows.append([
            row.get("model", ""), fmt(row.get("train_mae")), fmt(row.get("test_mae")),
            fmt(row.get("train_rmse")), fmt(row.get("test_rmse")),
            fmt(row.get("train_r2"), 4), fmt(row.get("test_r2"), 4),
        ])
    if len(comparison_rows) == 1:
        comparison_rows.append(["Run train_models.py", "-", "-", "-", "-", "-", "-"])

    overfitting_rows = [["Max depth", "Train R2", "Test R2", "R2 gap", "Test RMSE"]]
    for row in models.get("overfitting_check", []):
        overfitting_rows.append([
            row.get("max_depth", ""), fmt(row.get("train_r2"), 4), fmt(row.get("test_r2"), 4),
            fmt(row.get("r2_gap"), 4), fmt(row.get("test_rmse")),
        ])
    if len(overfitting_rows) == 1:
        overfitting_rows.append(["Run train_models.py", "-", "-", "-", "-"])

    story.extend([
        p("Model comparison", "H2"),
        report_table(comparison_rows, widths=[1.15 * inch, 0.82 * inch, 0.82 * inch, 0.87 * inch, 0.87 * inch, 0.72 * inch, 0.72 * inch]),
        Spacer(1, 8),
        p(
            f"The selected model is {models.get('best_model', 'not yet generated')} because it has the lowest test RMSE "
            f"in this run. Its test MAE is {fmt(models.get('best_test_mae'))} hours, test RMSE is "
            f"{fmt(models.get('best_test_rmse'))} hours, and test R2 is {fmt(models.get('best_test_r2'), 4)}. "
            "MAE expresses typical absolute error, RMSE emphasizes large mistakes, and R2 compares the model with a mean baseline."
        ),
        KeepTogether([
            image_if_exists(settings.figures_dir / "model_comparison.png", width=6.5 * inch),
            p("Figure 4. Training and test RMSE for the two candidate models.", "Caption"),
        ]),
        p("Overfitting and underfitting check", "H2"),
        report_table(overfitting_rows, widths=[1.15 * inch, 1.1 * inch, 1.1 * inch, 1.1 * inch, 1.25 * inch]),
        Spacer(1, 7),
        p(
            "The train-test gap shows model generalization. A shallow forest can underfit when both scores are weak. An "
            "unlimited forest can overfit when training R2 rises while test R2 stagnates or declines. The production "
            "candidate uses limited depth and minimum leaf size to control this gap."
        ),
        KeepTogether([
            image_if_exists(settings.figures_dir / "actual_vs_predicted.png", width=4.7 * inch),
            p("Figure 5. Actual versus predicted resolution time on chronological test data.", "Caption"),
        ]),
        p("What the model gets wrong", "H2"),
        p(
            "The test MAE and RMSE remain substantial because a small group of requests stays open much longer than the "
            "typical request. The available creation-time fields do not describe later operational events such as staffing, "
            "inspection outcomes or reassignment. The moderate test R2 therefore represents useful but incomplete predictive "
            "power. The unlimited forest produces a slightly lower test RMSE in the depth experiment, but its much larger "
            "train-test R2 gap indicates greater overfitting risk; the limited production forest is the more defensible choice."
        ),
        PageBreak(),
        p("5. Tableau dashboard", "H1"),
        p(
            "The Tableau-ready export combines clean request fields with test predictions. The required dashboard contains "
            "a request map, monthly trend, top complaint types, and actual-versus-predicted model chart. Borough, agency "
            "and complaint type are interactive filters applied across worksheets."
        ),
        image_if_exists(dashboard_preview, width=7.0 * inch),
        p("Figure 6. Supplied dashboard layout preview. The final submission must contain a screenshot and link from Tableau Public.", "Caption"),
        report_table([
            ["Submission item", "Value"],
            ["Tableau Public URL", info.get("tableau_public_url", "ADD AFTER PUBLISHING")],
        ], widths=[1.7 * inch, 5.0 * inch]),
        p("6. AI assistant", "H1"),
        p(
            "The Streamlit assistant performs two grounded LLM tasks. First, Gemini receives the user question and a "
            "strict schema description and produces PostgreSQL SQL. The application parses this SQL, permits one SELECT "
            "statement against vw_311_analytics, adds a row limit, and runs it in a read-only transaction with a timeout. "
            "Second, Gemini receives the original question, validated SQL and database rows and turns the result into a "
            "plain-English answer. One failed SQL query may be corrected once; otherwise the application returns a helpful error."
        ),
        p("Example expected interaction", "H2"),
        p("<b>User:</b> Which borough had the highest median resolution time?"),
        p("<b>System:</b> Generates a grouped PostgreSQL query using percentile_cont, validates it, runs it against the view, and reports the borough and median returned by PostgreSQL."),
        p("<b>Unanswerable example:</b> Which football team won the most matches? The schema contains no football data, so the assistant explains what questions the project can answer instead of guessing."),
        p("7. Testing", "H1"),
        p(
            "Pytest covers duration calculation, derived dates, duplicate removal, missing critical fields, invalid "
            "coordinates, monthly date boundaries, required schema objects, SQL fence removal, SELECT allowlisting, CTE "
            "handling and rejection of destructive or unapproved queries. The manual test plan also reruns the ETL to "
            "confirm stable counts and tests the deployed links in an incognito browser."
        ),
        p("8. Deployment", "H1"),
        p(
            "The intended free deployment uses Neon PostgreSQL, GitHub, Streamlit Community Cloud, Google AI Studio and "
            "Tableau Public. Secrets are excluded from Git and supplied through local .env or Streamlit Secrets. Tableau "
            "uses an extract of public data; the Streamlit application uses a read-only PostgreSQL connection where possible."
        ),
        report_table([
            ["Deployment item", "Value"],
            ["Streamlit URL", info.get("streamlit_url", "ADD AFTER DEPLOYING")],
            ["GitHub URL", info.get("github_url", "ADD AFTER PUSHING")],
        ], widths=[1.7 * inch, 5.0 * inch]),
        p("9. Limitations and future improvements", "H1"),
        bullet("The systematic month-stratified sample is practical but not perfectly random."),
        bullet("Missing location and category values can influence subgroup comparisons."),
        bullet("Closure time measures administrative completion, not citizen satisfaction or service quality."),
        bullet("The long-tailed target remains difficult even after log transformation."),
        bullet("Predictive relationships are associations and should not be interpreted as causal effects."),
        bullet("With more time, the project would add cross-validation, time-aware hyperparameter tuning, model explanation with permutation importance, scheduled incremental extraction and dashboard refresh automation."),
        p("10. Conclusion", "H1"),
        p(
            "The project satisfies the full technical path from a real API to auditable raw data, validated PostgreSQL "
            "analytics, EDA, comparative machine learning, interactive visualization and a grounded AI interface. Its most "
            "important strength is reproducibility: caches, primary keys, logged validation rules, fixed evaluation periods "
            "and generated evidence make each result traceable and explainable during a viva."
        ),
        p("References", "H1"),
        p("NYC Open Data. 311 Service Requests from 2020 to Present. https://data.cityofnewyork.us/d/erm2-nwe9"),
        p("Scikit-learn documentation. https://scikit-learn.org/stable/"),
        p("Tableau Public documentation. https://public.tableau.com/"),
        p("Google Gemini API documentation. https://ai.google.dev/gemini-api/docs"),
        p("Streamlit Community Cloud documentation. https://docs.streamlit.io/deploy/streamlit-community-cloud"),
        p("Neon PostgreSQL documentation. https://neon.com/docs"),
    ])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return output_path


def main() -> None:
    output = settings.output_dir / "NYC_311_Final_Project_Report.pdf"
    print(generate_report(output))


if __name__ == "__main__":
    main()
