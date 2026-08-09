# Exact testing and run guide

Follow the stages in order. Commands assume Ubuntu/Linux. On Windows, use
`.venv\Scripts\activate` instead of `source .venv/bin/activate`.

## 1. Install prerequisites

Install:

- Python 3.11 or newer
- PostgreSQL locally, or a free Neon PostgreSQL database
- Git
- Tableau Public Desktop

From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 2. Configure secrets

```bash
cp .env.example .env
```

Open `.env` and replace `DATABASE_URL` with the connection string from Neon or
your local PostgreSQL database. Create a Gemini API key in Google AI Studio and
replace `GEMINI_API_KEY`.

Do not upload `.env` to GitHub or include it in screenshots.

## 3. Run the ETL pipeline

Full marking dataset, up to 30,000 rows:

```bash
python run_pipeline.py --year 2025 --records-per-month 2500
```

Fast test, up to 1,200 rows:

```bash
python run_pipeline.py --year 2025 --records-per-month 100
```

Credential-free local validation:

```bash
python run_pipeline.py --year 2025 --records-per-month 100 --skip-database
```

Run the full command a second time. Confirm the PostgreSQL raw and clean table
counts do not increase because of duplicate records. This demonstrates
idempotency.

Expected outputs:

- `data/raw/nyc311_*.json`
- `data/processed/clean_311_requests.csv`
- `data/processed/data_quality_report.json`
- `logs/pipeline.log`
- PostgreSQL tables and `vw_311_analytics`

## 4. Inspect PostgreSQL

Run these in pgAdmin or `psql`:

```sql
SELECT COUNT(*) FROM raw_311_requests;
SELECT COUNT(*) FROM clean_311_requests;
SELECT COUNT(DISTINCT request_id) FROM clean_311_requests;
SELECT * FROM vw_311_analytics LIMIT 10;

SELECT borough,
       COUNT(*) AS requests,
       ROUND(AVG(resolution_hours)::numeric, 2) AS average_hours
FROM vw_311_analytics
GROUP BY borough
ORDER BY requests DESC;
```

Take screenshots of the counts and sample rows for the report.

## 5. Run EDA

From the local CSV:

```bash
python run_eda.py
```

Directly from PostgreSQL:

```bash
python run_eda.py --from-database
```

Inspect all files in `reports/figures/`, `eda_summary.json`, and
`eda_findings.md`. The written findings are calculated from the actual data.

## 6. Train and compare models

```bash
python train_models.py --from-database --load-predictions
```

This trains Ridge Regression and Random Forest, checks three Random Forest
depths, saves the best model, exports test predictions, and loads the
predictions into PostgreSQL.

Review:

```bash
cat data/processed/model_comparison.csv
cat data/processed/overfitting_check.csv
```

Do not claim a model is best until you read the generated metrics.

## 7. Run automated tests

```bash
pytest -q
```

All tests must pass. Take a screenshot of the terminal output.

## 8. Test the AI assistant locally

```bash
streamlit run app.py
```

Open the displayed local URL and test:

1. `Which borough had the most requests?`
2. `Which complaint type had the highest average resolution time in Brooklyn?`
3. `What was the average predicted resolution time?`
4. `Which football team won the most matches?`

The fourth question should be rejected as unanswerable from this schema.

## 9. Build Tableau

Follow `tableau/TABLEAU_BUILD_GUIDE.md` using
`data/processed/tableau_311_export.csv`. Publish the result to Tableau Public
and add the URL to `.env`, `README.md`, and the report submission copy.

## 10. Generate the final report

After running every previous step:

```bash
python generate_report.py
```

The report is written to `reports/output/NYC_311_Final_Project_Report.pdf`.
Add your name, student ID, PostgreSQL screenshots, Tableau screenshot and public
URLs before submission if they are not already present.

## 11. Final submission checklist

- `pytest -q` passes.
- Pipeline succeeds twice without duplicate IDs.
- Raw and clean PostgreSQL tables contain records.
- Model comparison contains MAE, RMSE and R2 for train and test data.
- Overfitting table contains different tree depths.
- Tableau has four charts and at least two working filters.
- Tableau and Streamlit links work in an incognito browser.
- `.env` is absent from GitHub and the submitted ZIP.
- PDF contains only actual results, screenshots and URLs.
