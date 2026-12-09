"""Read-only calendar eligibility, not provider or analytical qualification."""

from datetime import date

import pandas as pd


def available_calendar_dates(catalog: pd.DataFrame, today: str) -> list[str]:
    required = {"snapshot_date", "is_readable", "row_count",
                "industry_rows", "captured_time_count"}
    if catalog.empty or not required.issubset(catalog.columns):
        return []
    cutoff = date.fromisoformat(today)
    eligible = catalog["is_readable"].eq(True)
    for column in ("row_count", "industry_rows", "captured_time_count"):
        eligible = eligible & pd.to_numeric(catalog[column], errors="coerce").gt(0)
    dates = set()
    for value in catalog.loc[eligible, "snapshot_date"]:
        try:
            parsed = date.fromisoformat(str(value))
        except ValueError:
            continue
        if parsed.isoformat() == value and parsed <= cutoff:
            dates.add(value)
    return sorted(dates, reverse=True)
