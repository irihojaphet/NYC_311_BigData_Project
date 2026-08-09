"""Exploratory data analysis and reproducible chart generation."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

os.environ.setdefault("MPLCONFIGDIR", "/tmp/nyc311-matplotlib")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


LOGGER = logging.getLogger("nyc311.eda")
PALETTE = ["#17324D", "#167D9A", "#4FA7A0", "#EAA85C", "#D65A4A"]


def _style() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update({
        "figure.dpi": 130,
        "savefig.dpi": 180,
        "axes.titleweight": "bold",
        "axes.titlesize": 13,
        "axes.labelsize": 10,
        "font.size": 9,
    })


def _save(path: Path) -> None:
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close()


def run_eda(frame: pd.DataFrame, figures_dir: Path, processed_dir: Path) -> dict[str, Any]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    _style()
    data = frame.copy()
    data["created_at"] = pd.to_datetime(data["created_at"], errors="coerce")
    data["resolution_hours"] = pd.to_numeric(data["resolution_hours"], errors="coerce")

    row_count, column_count = data.shape
    duplicates = int(data.duplicated(subset=["request_id"]).sum())
    missing = data.isna().sum().sort_values(ascending=False)
    missing.rename("missing_values").to_csv(processed_dir / "eda_missing_values.csv")
    data.describe(include="all").transpose().to_csv(processed_dir / "eda_column_summary.csv")

    month_counts = data.groupby("created_month", observed=True).size().reindex(range(1, 13), fill_value=0)
    top_complaints = data["complaint_type"].value_counts().head(10).sort_values()
    borough_median = (
        data.loc[~data["borough"].isin(["UNKNOWN", "UNSPECIFIED"])]
        .groupby("borough", observed=True)["resolution_hours"]
        .median()
        .sort_values()
    )

    plt.figure(figsize=(8.2, 4.3))
    sns.lineplot(x=month_counts.index, y=month_counts.values, marker="o", color=PALETTE[1], linewidth=2.5)
    plt.xticks(range(1, 13), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    plt.title("Monthly NYC 311 Request Volume in the Selected Sample")
    plt.xlabel("Creation month")
    plt.ylabel("Number of requests")
    _save(figures_dir / "monthly_request_volume.png")

    plt.figure(figsize=(8.2, 5.1))
    sns.barplot(x=top_complaints.values, y=top_complaints.index, color=PALETTE[1])
    plt.title("Ten Most Frequent Complaint Types")
    plt.xlabel("Number of requests")
    plt.ylabel("")
    _save(figures_dir / "top_complaint_types.png")

    plt.figure(figsize=(8.2, 4.3))
    sns.barplot(x=borough_median.index, y=borough_median.values, color=PALETTE[3])
    plt.title("Median Resolution Time by Borough")
    plt.xlabel("")
    plt.ylabel("Median resolution time (hours)")
    plt.xticks(rotation=20)
    _save(figures_dir / "median_resolution_by_borough.png")

    positive = data.loc[data["resolution_hours"].gt(0), "resolution_hours"]
    upper = float(positive.quantile(0.99)) if len(positive) else 1.0
    plt.figure(figsize=(8.2, 4.3))
    sns.histplot(positive.clip(upper=upper), bins=50, color=PALETTE[0])
    plt.title("Resolution Time Distribution (Clipped at the 99th Percentile)")
    plt.xlabel("Resolution time (hours)")
    plt.ylabel("Requests")
    _save(figures_dir / "resolution_time_distribution.png")

    map_rows = data.loc[data["is_map_valid"].astype(bool)].copy()
    if len(map_rows) > 5000:
        map_rows = map_rows.sample(5000, random_state=42)
    plt.figure(figsize=(7.2, 6.0))
    sns.scatterplot(
        data=map_rows,
        x="longitude",
        y="latitude",
        hue="borough",
        s=10,
        alpha=0.45,
        linewidth=0,
        palette="tab10",
    )
    plt.title("Geographic Distribution of Mappable Requests")
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.legend(title="Borough", bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=7)
    _save(figures_dir / "request_map_preview.png")

    top_borough_counts = data.loc[~data["borough"].isin(["UNKNOWN", "UNSPECIFIED"]), "borough"].value_counts()
    top_borough = top_borough_counts.index[0] if len(top_borough_counts) else "Unavailable"
    top_borough_count = int(top_borough_counts.iloc[0]) if len(top_borough_counts) else 0
    top_complaint = data["complaint_type"].value_counts().index[0] if len(data) else "Unavailable"
    median_hours = float(data["resolution_hours"].median()) if len(data) else float("nan")
    peak_month_number = int(month_counts.idxmax()) if month_counts.sum() else 0
    slowest_borough = borough_median.index[-1] if len(borough_median) else "Unavailable"
    fastest_borough = borough_median.index[0] if len(borough_median) else "Unavailable"

    summary = {
        "row_count": int(row_count),
        "column_count": int(column_count),
        "duplicate_request_ids": duplicates,
        "total_missing_values": int(missing.sum()),
        "median_resolution_hours": round(median_hours, 2),
        "mean_resolution_hours": round(float(data["resolution_hours"].mean()), 2),
        "resolution_99th_percentile_hours": round(upper, 2),
        "top_borough": top_borough,
        "top_borough_request_count": top_borough_count,
        "top_complaint_type": top_complaint,
        "peak_month_number": peak_month_number,
        "fastest_median_borough": fastest_borough,
        "slowest_median_borough": slowest_borough,
    }
    with (processed_dir / "eda_summary.json").open("w", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2, allow_nan=False)

    findings = [
        f"The cleaned dataset contains {row_count:,} rows and {column_count} columns, with {duplicates} duplicate request IDs after cleaning.",
        f"{top_borough.title()} has the largest request count in this sample ({top_borough_count:,} records).",
        f"The most frequent complaint type is {top_complaint.title()}.",
        f"The median resolution time is {median_hours:,.2f} hours, while the 99th percentile is {upper:,.2f} hours, confirming a strongly right-skewed target.",
        f"Among named boroughs, {slowest_borough.title()} has the longest median resolution time and {fastest_borough.title()} the shortest in this sample.",
    ]
    (processed_dir / "eda_findings.md").write_text(
        "# EDA findings\n\n" + "\n".join(f"- {finding}" for finding in findings) + "\n",
        encoding="utf-8",
    )
    LOGGER.info("EDA finished - %s charts and summary files created", 5)
    return summary
