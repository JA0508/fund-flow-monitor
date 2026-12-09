import pandas as pd
import pytest

from src.calendar_dates import available_calendar_dates


def row(day="2026-01-01", **changes):
    return dict(snapshot_date=day, is_readable=True, row_count=2,
                industry_rows=2, captured_time_count=1, **changes)


@pytest.mark.parametrize("field,value", [
    ("is_readable", False), ("is_readable", "False"),
    ("row_count", 0), ("industry_rows", 0),
    ("captured_time_count", 0), ("industry_rows", None),
    ("snapshot_date", "2026-02-30"), ("snapshot_date", "2027-01-01"),
    ("snapshot_date", "2026-1-1"),
])
def test_rejects_unusable_rows(field, value):
    record = {**row(), field: value}
    assert available_calendar_dates(pd.DataFrame([record]), "2026-12-10") == []


def test_sorted_unique_dates_without_mutation():
    catalog = pd.DataFrame([row(), row("2026-12-10"), row()])
    original = catalog.copy(deep=True)
    assert available_calendar_dates(catalog, "2026-12-10") == ["2026-12-10", "2026-01-01"]
    pd.testing.assert_frame_equal(catalog, original)


def test_missing_catalog_fields_fail_closed():
    assert available_calendar_dates(pd.DataFrame(), "2026-12-10") == []
    assert available_calendar_dates(pd.DataFrame([{"snapshot_date": "2026-01-01"}]), "2026-12-10") == []
