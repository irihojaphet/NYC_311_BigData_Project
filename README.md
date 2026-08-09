# NYC 311 Service Request Analytics, Resolution-Time Prediction and AI Assistant

An end-to-end Introduction to Big Data final project using real public NYC 311
service-request data. The project extracts API records, preserves raw JSON in
PostgreSQL, creates a validated analytics table, performs EDA, compares two
machine-learning models, exports a Tableau-ready dataset, and provides a safe
natural-language SQL assistant.

## Research question

**Using information available when a request is created, how accurately can we
predict the number of hours required to close it?**

## Deliverables implemented

- Reliable API extraction with retries, timeouts, monthly caches and recovery
- PostgreSQL JSONB raw table, typed clean table, predictions table and view
- Missing-value, duplicate, date, duration and coordinate checks
- Restart-safe loading using primary keys and PostgreSQL conflict handling
- Structured console and file logging
- Reproducible EDA tables, five charts and generated written findings
- Ridge Regression and Random Forest Regressor comparison
- MAE, RMSE and R2 on chronological training and test partitions
- Train/test and tree-depth checks for overfitting and underfitting
- Tableau-ready CSV plus an exact four-chart dashboard build guide
- Gemini question-to-SQL assistant with SQL parsing and read-only controls
- Streamlit deployment application
- Automated data-cleaning, extraction, schema and assistant-security tests
- Data dictionary, run guide, deployment guide, viva guide and PDF report

## Data flow

```text
NYC Open Data API
    -> local raw JSON cache
    -> PostgreSQL raw_311_requests (JSONB)
    -> validated clean_311_requests
    -> vw_311_analytics
       -> EDA charts and findings
       -> Ridge / Random Forest -> model_predictions
       -> Tableau CSV and Tableau Public dashboard
       -> Gemini SQL assistant -> Streamlit application
```

## Important design decisions

1. **Complete year:** 2025 is used instead of incomplete 2026 data.
2. **Month-stratified extraction:** the same maximum number of rows is requested
   from every month, keeping the project manageable while covering the year.
3. **Raw before clean:** exact API objects remain available for auditing and
   reprocessing.
4. **No target leakage:** closure date creates the target but is never a model
   feature. Status, due date and resolution description are also excluded.
5. **Chronological evaluation:** earlier months train the models; the final two
   months test them.
6. **Right-skew handling:** models learn `log1p(resolution_hours)` and predictions
   are converted back to hours before evaluation.
7. **Grounded assistant:** Gemini does not calculate the answer. PostgreSQL
   returns the data and Gemini explains those returned rows.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add DATABASE_URL and GEMINI_API_KEY to .env

python run_pipeline.py --year 2025 --records-per-month 2500
python run_eda.py --from-database
python train_models.py --from-database --load-predictions
pytest -q
streamlit run app.py
python generate_report.py
```

For detailed explanations and troubleshooting, read [RUN_GUIDE.md](RUN_GUIDE.md).

## Generated evidence

After running the project, important evidence is stored in:

- `logs/pipeline.log`
- `data/processed/data_quality_report.json`
- `data/processed/eda_summary.json`
- `data/processed/model_comparison.csv`
- `data/processed/overfitting_check.csv`
- `data/processed/model_predictions.csv`
- `data/processed/tableau_311_export.csv`
- `reports/figures/`
- `reports/output/NYC_311_Final_Project_Report.pdf`

## Documentation

- [Exact test and run instructions](RUN_GUIDE.md)
- [Free cloud deployment](DEPLOYMENT_GUIDE.md)
- [Data dictionary](DATA_DICTIONARY.md)
- [Tableau dashboard instructions](tableau/TABLEAU_BUILD_GUIDE.md)
- [Viva preparation](VIVA_GUIDE.md)

## Public links to add after publishing

- Tableau Public: `ADD_YOUR_TABLEAU_PUBLIC_URL`
- Streamlit: `ADD_YOUR_STREAMLIT_APP_URL`
- GitHub: `ADD_YOUR_GITHUB_REPOSITORY_URL`

## Ethical and analytical limitations

- The selected records are a systematic month-stratified sample, not a perfect
  random sample of every request.
- Missing categories and coordinates can affect subgroup comparisons.
- Resolution time is not the same as service quality or citizen satisfaction.
- Agency processes may change after the training period.
- Model relationships are predictive associations, not proof of causation.
- The AI assistant must remain restricted to public, aggregate project data.

Data source: NYC Open Data, **311 Service Requests from 2020 to Present**,
dataset identifier `erm2-nwe9`.
