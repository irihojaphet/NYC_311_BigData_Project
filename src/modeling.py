"""Regression models, comparison metrics, overfitting checks and exports."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/nyc311-matplotlib")

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


LOGGER = logging.getLogger("nyc311.modeling")

CATEGORICAL_FEATURES = [
    "agency", "complaint_type", "descriptor", "location_type", "borough",
    "channel", "day_of_week",
]
NUMERIC_FEATURES = ["created_month", "created_hour", "latitude", "longitude"]
MODEL_FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES


def _preprocessor() -> ColumnTransformer:
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("one_hot", OneHotEncoder(handle_unknown="ignore", min_frequency=10)),
    ])
    numeric = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
    ])
    return ColumnTransformer([
        ("categorical", categorical, CATEGORICAL_FEATURES),
        ("numeric", numeric, NUMERIC_FEATURES),
    ])


def _metrics(y_true: np.ndarray, prediction: np.ndarray) -> dict[str, float]:
    return {
        "mae": float(mean_absolute_error(y_true, prediction)),
        "rmse": float(mean_squared_error(y_true, prediction) ** 0.5),
        "r2": float(r2_score(y_true, prediction)),
    }


def _original_scale_prediction(model: Pipeline, features: pd.DataFrame) -> np.ndarray:
    return np.maximum(0, np.expm1(model.predict(features)))


def _split(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    ordered = data.sort_values("created_at").copy()
    year = int(pd.to_datetime(ordered["created_at"]).dt.year.mode().iloc[0])
    november = pd.Timestamp(year=year, month=11, day=1)
    train = ordered.loc[pd.to_datetime(ordered["created_at"]) < november]
    test = ordered.loc[pd.to_datetime(ordered["created_at"]) >= november]
    if len(train) < 100 or len(test) < 50:
        cutoff = max(1, int(len(ordered) * 0.8))
        train, test = ordered.iloc[:cutoff], ordered.iloc[cutoff:]
    return train, test


def train_and_evaluate(
    frame: pd.DataFrame,
    model_dir: Path,
    processed_dir: Path,
    figures_dir: Path,
) -> dict[str, Any]:
    model_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    data = frame.copy()
    data["created_at"] = pd.to_datetime(data["created_at"], errors="coerce")
    data["resolution_hours"] = pd.to_numeric(data["resolution_hours"], errors="coerce")
    eligible = data["modelling_eligible"].astype(str).str.lower().isin(["true", "1"])
    data = data.loc[eligible & data["resolution_hours"].notna() & data["created_at"].notna()].copy()
    if len(data) < 200:
        raise ValueError("At least 200 modelling-eligible rows are required")

    train, test = _split(data)
    x_train, x_test = train[MODEL_FEATURES], test[MODEL_FEATURES]
    y_train = train["resolution_hours"].to_numpy(dtype=float)
    y_test = test["resolution_hours"].to_numpy(dtype=float)
    y_train_log = np.log1p(y_train)

    candidates: dict[str, Any] = {
        "Ridge Regression": Ridge(alpha=10.0, solver="lsqr"),
        "Random Forest": RandomForestRegressor(
            n_estimators=120,
            max_depth=12,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1,
        ),
    }
    trained: dict[str, Pipeline] = {}
    rows: list[dict[str, Any]] = []
    for name, estimator in candidates.items():
        pipeline = Pipeline([("preprocess", _preprocessor()), ("model", estimator)])
        LOGGER.info("Training %s on %s rows", name, len(train))
        pipeline.fit(x_train, y_train_log)
        train_prediction = _original_scale_prediction(pipeline, x_train)
        test_prediction = _original_scale_prediction(pipeline, x_test)
        train_metrics = _metrics(y_train, train_prediction)
        test_metrics = _metrics(y_test, test_prediction)
        rows.append({
            "model": name,
            **{f"train_{key}": value for key, value in train_metrics.items()},
            **{f"test_{key}": value for key, value in test_metrics.items()},
            "r2_gap": train_metrics["r2"] - test_metrics["r2"],
        })
        trained[name] = pipeline

    comparison = pd.DataFrame(rows).sort_values("test_rmse").reset_index(drop=True)
    comparison.to_csv(processed_dir / "model_comparison.csv", index=False)
    best_name = str(comparison.iloc[0]["model"])
    best_model = trained[best_name]
    joblib.dump(best_model, model_dir / "best_resolution_model.joblib")

    overfitting_rows = []
    for depth in (5, 10, None):
        label = "None" if depth is None else str(depth)
        pipeline = Pipeline([
            ("preprocess", _preprocessor()),
            ("model", RandomForestRegressor(
                n_estimators=70,
                max_depth=depth,
                min_samples_leaf=3,
                random_state=42,
                n_jobs=-1,
            )),
        ])
        pipeline.fit(x_train, y_train_log)
        train_prediction = _original_scale_prediction(pipeline, x_train)
        test_prediction = _original_scale_prediction(pipeline, x_test)
        train_metrics = _metrics(y_train, train_prediction)
        test_metrics = _metrics(y_test, test_prediction)
        overfitting_rows.append({
            "max_depth": label,
            "train_r2": train_metrics["r2"],
            "test_r2": test_metrics["r2"],
            "r2_gap": train_metrics["r2"] - test_metrics["r2"],
            "train_rmse": train_metrics["rmse"],
            "test_rmse": test_metrics["rmse"],
        })
    overfitting = pd.DataFrame(overfitting_rows)
    overfitting.to_csv(processed_dir / "overfitting_check.csv", index=False)

    best_prediction = _original_scale_prediction(best_model, x_test)
    predictions = pd.DataFrame({
        "request_id": test["request_id"].astype("int64").to_numpy(),
        "actual_resolution_hours": y_test,
        "predicted_resolution_hours": best_prediction,
        "absolute_error_hours": np.abs(y_test - best_prediction),
        "model_name": best_name,
        "split_name": "test",
    })
    predictions.to_csv(processed_dir / "model_predictions.csv", index=False)

    tableau = frame.copy()
    tableau = tableau.merge(predictions, how="left", on="request_id")
    tableau.to_csv(processed_dir / "tableau_311_export.csv", index=False)

    sns.set_theme(style="whitegrid")
    plot_comparison = comparison.melt(
        id_vars="model",
        value_vars=["train_rmse", "test_rmse"],
        var_name="dataset",
        value_name="RMSE",
    )
    plt.figure(figsize=(7.6, 4.5))
    sns.barplot(data=plot_comparison, x="model", y="RMSE", hue="dataset", palette=["#4FA7A0", "#D65A4A"])
    plt.title("Model RMSE: Training vs Test Data", weight="bold")
    plt.xlabel("")
    plt.ylabel("RMSE (hours)")
    plt.tight_layout()
    plt.savefig(figures_dir / "model_comparison.png", dpi=180, bbox_inches="tight")
    plt.close()

    plot_sample = predictions.sample(min(3000, len(predictions)), random_state=42)
    upper = float(np.quantile(np.concatenate([y_test, best_prediction]), 0.98))
    plt.figure(figsize=(6.2, 5.4))
    sns.scatterplot(
        data=plot_sample,
        x="actual_resolution_hours",
        y="predicted_resolution_hours",
        alpha=0.35,
        s=20,
        color="#167D9A",
    )
    plt.plot([0, upper], [0, upper], "--", color="#D65A4A", label="Perfect prediction")
    plt.xlim(0, upper)
    plt.ylim(0, upper)
    plt.title(f"Actual vs Predicted Resolution Time - {best_name}", weight="bold")
    plt.xlabel("Actual hours")
    plt.ylabel("Predicted hours")
    plt.legend()
    plt.tight_layout()
    plt.savefig(figures_dir / "actual_vs_predicted.png", dpi=180, bbox_inches="tight")
    plt.close()

    summary = {
        "training_rows": int(len(train)),
        "test_rows": int(len(test)),
        "split_method": "chronological; final two months used for testing when available",
        "target_transform": "log1p during training; predictions returned to hours with expm1",
        "best_model": best_name,
        "best_test_mae": round(float(comparison.iloc[0]["test_mae"]), 4),
        "best_test_rmse": round(float(comparison.iloc[0]["test_rmse"]), 4),
        "best_test_r2": round(float(comparison.iloc[0]["test_r2"]), 4),
        "model_comparison": comparison.round(4).to_dict(orient="records"),
        "overfitting_check": overfitting.round(4).to_dict(orient="records"),
    }
    with (processed_dir / "model_summary.json").open("w", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2)
    LOGGER.info("Modeling finished - best test RMSE: %.2f (%s)", comparison.iloc[0]["test_rmse"], best_name)
    return summary
