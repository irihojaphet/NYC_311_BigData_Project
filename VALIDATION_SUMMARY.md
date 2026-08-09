# Delivered-project validation summary

Validation date: 2026-08-08

## Real API validation run

The supplied artifacts were generated from 6,000 real closed NYC 311 records:
500 records from each month of 2025.

- Records received: 6,000
- Clean records: 6,000
- Duplicate request IDs after cleaning: 0
- Records with plausible NYC coordinates: 5,943
- Records eligible for the modelling scope: 5,996
- Median resolution time: 1.52 hours
- Mean resolution time: 98.48 hours
- 99th percentile: 2,865.90 hours
- Largest sampled borough: Brooklyn, 1,727 records
- Most frequent complaint type: Noise - Residential

## Model validation

Chronological split:

- Training rows: 4,996
- Test rows: 1,000

| Model | Train MAE | Test MAE | Train RMSE | Test RMSE | Train R2 | Test R2 |
|---|---:|---:|---:|---:|---:|---:|
| Random Forest | 43.97 | 104.48 | 296.53 | 450.84 | 0.5680 | 0.3167 |
| Ridge Regression | 66.27 | 109.55 | 405.64 | 498.16 | 0.1917 | 0.1657 |

Random Forest performed better on all three test metrics. The sizeable error
and train-test gap are reported honestly: rare long-running requests are hard
to predict using only creation-time categories.

## Automated tests

```text
..............                                                           [100%]
14 passed
```

Tests cover cleaning, derived values, invalid records, API month boundaries,
required PostgreSQL objects, SQL parsing, approved-view allowlisting, CTEs and
rejection of destructive or unapproved SQL.

## Credential-owned validation still required

The delivered environment did not use the student's PostgreSQL, Gemini,
Tableau, GitHub or Streamlit accounts. Complete `EVIDENCE_CHECKLIST.md` before
submission. The core local pipeline, analysis, model, report and tests have
already been executed successfully.
