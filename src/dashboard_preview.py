"""Create a visual dashboard plan from the Tableau-ready export."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/nyc311-matplotlib")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


def create_dashboard_preview(frame: pd.DataFrame, output_path: Path) -> Path:
    data = frame.copy()
    data["created_at"] = pd.to_datetime(data["created_at"], errors="coerce")
    sns.set_theme(style="whitegrid")
    fig = plt.figure(figsize=(14, 8.5), facecolor="#F5F7F9")
    grid = fig.add_gridspec(2, 2, left=0.055, right=0.97, top=0.87, bottom=0.08, wspace=0.22, hspace=0.34)
    fig.suptitle("NYC 311 Service Requests: Volume, Resolution Time and ML Predictions", x=0.055, ha="left", fontsize=20, fontweight="bold", color="#17324D")
    fig.text(0.055, 0.895, "Tableau dashboard layout preview - filters: Borough | Agency | Complaint Type", fontsize=10, color="#53677A")

    ax1 = fig.add_subplot(grid[0, 0])
    map_rows = data.loc[data["is_map_valid"].astype(str).str.lower().isin(["true", "1"])].copy()
    if len(map_rows) > 4000:
        map_rows = map_rows.sample(4000, random_state=42)
    for borough, group in map_rows.groupby("borough"):
        ax1.scatter(group["longitude"], group["latitude"], s=7, alpha=0.45, label=str(borough))
    ax1.set_title("Request map", loc="left", fontweight="bold")
    ax1.set_xlabel("Longitude")
    ax1.set_ylabel("Latitude")
    ax1.legend(fontsize=6, ncol=2, loc="lower left")

    ax2 = fig.add_subplot(grid[0, 1])
    month_counts = data.groupby(data["created_at"].dt.month).size().reindex(range(1, 13), fill_value=0)
    ax2.plot(month_counts.index, month_counts.values, marker="o", linewidth=2.5, color="#167D9A")
    ax2.set_title("Monthly request trend", loc="left", fontweight="bold")
    ax2.set_xticks(range(1, 13), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax2.set_ylabel("Requests")

    ax3 = fig.add_subplot(grid[1, 0])
    top = data["complaint_type"].value_counts().head(8).sort_values()
    ax3.barh(top.index, top.values, color="#4FA7A0")
    ax3.set_title("Top complaint types", loc="left", fontweight="bold")
    ax3.set_xlabel("Requests")
    ax3.tick_params(axis="y", labelsize=7)

    ax4 = fig.add_subplot(grid[1, 1])
    predicted = data.dropna(subset=["actual_resolution_hours", "predicted_resolution_hours"]).copy()
    if len(predicted):
        if len(predicted) > 2500:
            predicted = predicted.sample(2500, random_state=42)
        upper = float(np.quantile(np.r_[predicted["actual_resolution_hours"], predicted["predicted_resolution_hours"]], 0.98))
        ax4.scatter(predicted["actual_resolution_hours"], predicted["predicted_resolution_hours"], s=10, alpha=0.35, color="#167D9A")
        ax4.plot([0, upper], [0, upper], "--", color="#D65A4A")
        ax4.set_xlim(0, upper)
        ax4.set_ylim(0, upper)
    else:
        ax4.text(0.5, 0.5, "Run train_models.py to populate predictions", ha="center", va="center", transform=ax4.transAxes)
    ax4.set_title("Actual vs predicted resolution time", loc="left", fontweight="bold")
    ax4.set_xlabel("Actual hours")
    ax4.set_ylabel("Predicted hours")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return output_path
