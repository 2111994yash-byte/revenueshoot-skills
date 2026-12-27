from datetime import date

import pytest

from rstools.csvio import load_deals
from rstools.pipeline_math import metrics, render, split
from tests.conftest import AS_OF, FOUNDER, write_csv


def test_known_numbers(tmp_path):
    header = ["Deal Name", "Deal owner", "Deal Stage", "Amount", "Create Date", "Close Date"]
    rows = [
        ["W1", "F", "Closed won", "100", "2026-01-01", "2026-01-31"],   # 30 days
        ["W2", "T", "Closed won", "300", "2026-02-01", "2026-04-02"],   # 60 days
        ["L1", "T", "Closed lost", "200", "2026-02-01", "2026-03-01"],
        ["L2", "T", "Closed lost", "200", "2026-02-01", "2026-03-01"],
        ["O1", "T", "Demo", "1000", "2026-11-01", "2027-01-15"],
        ["Old", "F", "Closed won", "999", "2024-01-01", "2024-02-01"],  # outside window
    ]
    deals, _ = load_deals(str(write_csv(tmp_path, header, rows)))
    m = metrics(deals, date(2026, 12, 27))
    assert m["win_rate"] == 0.5
    assert m["avg_won_deal"] == 200
    assert m["median_cycle_days"] == 45
    assert m["velocity_per_30d"] == pytest.approx(1 * 0.5 * 200 / 45 * 30)
    r = split(deals, ["F"], date(2026, 12, 27), target=500)
    assert r["founder"]["win_rate"] == 1.0 and r["team"]["win_rate"] == pytest.approx(1 / 3)
    assert r["team"]["coverage"] == 2.0
    assert r["founder_share_won_value"] == 0.25
    assert "Coverage of 500 target" in render(r)


def test_empty_is_safe():
    m = metrics([], date(2026, 12, 27))
    assert m["win_rate"] is None and m["velocity_per_30d"] is None


def test_sample_split(deals):
    r = split(deals, [FOUNDER], AS_OF)
    assert r["all"]["won_deals"] == r["founder"]["won_deals"] + r["team"]["won_deals"]
    assert r["all"]["open_value"] == r["founder"]["open_value"] + r["team"]["open_value"]
