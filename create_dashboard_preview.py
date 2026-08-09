"""Generate the non-Tableau dashboard layout preview used in the report."""

from __future__ import annotations

import pandas as pd

from src.config import settings
from src.dashboard_preview import create_dashboard_preview


def main() -> None:
    export_path = settings.processed_dir / "tableau_311_export.csv"
    if not export_path.exists():
        raise FileNotFoundError("Run train_models.py before creating the dashboard preview")
    frame = pd.read_csv(export_path)
    output = create_dashboard_preview(frame, settings.figures_dir / "dashboard_preview.png")
    print(output)


if __name__ == "__main__":
    main()
