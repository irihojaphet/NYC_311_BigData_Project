# Viva guide

## 60-second explanation

My project analyzes NYC 311 non-emergency service requests and predicts how
many hours a closed request takes to resolve. The Python extractor requests a
month-stratified 2025 sample, retries temporary failures and saves raw JSON
caches. PostgreSQL stores exact source records in a JSONB raw table and typed,
validated fields in a clean table. The pipeline is idempotent because request
ID is a primary key and repeated inserts use conflict handling. I performed
EDA, then compared Ridge Regression and Random Forest with a chronological
train-test split. I measured MAE, RMSE and R2 and compared train and test scores
at different tree depths to check overfitting. Tableau presents four charts and
interactive filters. The Gemini assistant generates SQL, but the application
parses it, allows only SELECT against a read-only view, runs it in PostgreSQL,
and asks Gemini to explain the returned result.

## Key questions

| Question | Answer to understand |
|---|---|
| Why raw and clean tables? | Raw JSONB provides traceability and lets cleaning be repeated. The clean table provides consistent types and derived fields. |
| Why sample by month? | It keeps execution practical while representing every month of the complete 2025 year. It is systematic rather than perfectly random, which is a limitation. |
| How is the target produced? | `resolution_hours` is the time difference between closure and creation. Negative durations are invalid. |
| What is leakage? | Using information only known after closure would make the test unrealistically easy. Closed date creates the target but is excluded from model features. |
| Why chronological split? | It imitates learning from older requests and predicting later ones. |
| Why log-transform the target? | Resolution times are strongly right-skewed. `log1p` reduces domination by unusually long requests. Predictions are converted back to hours. |
| Why Ridge? | It is a stable, regularized linear benchmark for many one-hot encoded categories. |
| Why Random Forest? | It captures nonlinear patterns and interactions without assuming a straight-line relationship. |
| What is MAE? | Average absolute error in hours; easiest metric to explain operationally. |
| What is RMSE? | Error in hours that penalizes large mistakes more strongly. |
| What is R2? | Fraction of target variation explained relative to predicting the mean. A negative value means worse than that baseline. |
| How is overfitting checked? | Compare train and test metrics and inspect the score gap at depths 5, 10 and unlimited. |
| How is the AI answer grounded? | The database, not Gemini, produces numeric results. Gemini writes validated SQL and summarizes returned rows. |
| How is generated SQL made safer? | SELECT-only parsing, view allowlist, row limit, read-only transaction, database timeout and preferably a read-only DB role. |
| Main limitations? | Systematic sample, source missingness, long-tailed target, changing agency procedures, and correlation rather than causation. |

Before the viva, memorize the actual clean row count, best model, test MAE, test
RMSE, test R2, and train-test gap from the generated output files.
