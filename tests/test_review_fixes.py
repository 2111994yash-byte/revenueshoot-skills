"""Tests for the fixes from the first public review."""
import csv
from datetime import date

import pytest

from rstools import crm_audit, pipeline_math, ramp, router, weekly_review
from rstools.csvio import classify_status, load_deals, parse_amount_detail, resolve_founders
from rstools.cli import main
from tests.conftest import AS_OF, FOUNDER, SAMPLE, write_csv


def _drop_column(tmp_path, column):
    rows = list(csv.DictReader(SAMPLE.open(encoding="utf-8")))
    out = tmp_path / f"no-{column}.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=[k for k in rows[0] if k != column], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return out


# 1. Amount units and unreadable amounts
@pytest.mark.parametrize("raw,amount,note", [
    ("5L", 500_000, "unit"), ("1.2 Cr", 12_000_000, "unit"), ("Rs. 3.5 lakh", 350_000, "unit"),
    ("INR5L", 500_000, "unit"), ("2 crores", 20_000_000, "unit"), ("12K", 12_000, "unit"),
    ("$1.5M", 1_500_000, "unit"), ("₹ 5,00,000", 500_000, None), ("5 apples", None, "unreadable"),
    ("abc", None, "unreadable"),
])
def test_amount_units(raw, amount, note):
    assert parse_amount_detail(raw) == (amount, note)


def test_loader_warns_about_units_and_unreadable(tmp_path):
    p = write_csv(tmp_path, ["Deal Name", "Deal owner", "Deal Stage", "Amount"],
                  [["A", "Sam", "Demo", "5L"], ["B", "Sam", "Demo", "call me"]])
    exp = load_deals(str(p))
    assert exp.deals[0].amount == 500_000 and exp.deals[1].amount is None
    assert any("units like L" in w for w in exp.warnings)
    assert any("could not be read" in w and "call me" in w for w in exp.warnings)


# 2. Windows Excel exports
@pytest.mark.parametrize("delim", [";", "\t"])
def test_cp1252_and_other_separators(tmp_path, delim):
    p = tmp_path / "excel.csv"
    p.write_bytes(delim.join(["Deal Name", "Deal owner", "Deal Stage", "Amount"]).encode("cp1252") + b"\r\n"
                  + delim.join(["Café Ltd", "José", "Demo", "1000"]).encode("cp1252") + b"\r\n")
    exp = load_deals(str(p))
    assert exp.deals[0].deal_name == "Café Ltd" and exp.deals[0].owner == "José"
    assert any("not UTF-8" in w for w in exp.warnings)


# 3. "Unsigned" is not a win
@pytest.mark.parametrize("stage,expected", [
    ("Unsigned proposal", "open"), ("Not signed yet", "open"), ("Contract signed", "won"),
])
def test_signed_status(stage, expected):
    assert classify_status(stage, "") == expected


# 4. Founder names
def test_resolve_founders(deals):
    names, notes = resolve_founders(deals, [])
    assert names == [] and "No --founder given" in notes[0] and "Aarav Mehta (" in notes[0]
    names, notes = resolve_founders(deals, ["aarav mehta"])
    assert names == [FOUNDER] and notes == []
    names, notes = resolve_founders(deals, ["Aarav"])
    assert names == [FOUNDER] and "Matched" in notes[0]
    names, notes = resolve_founders(deals, ["Zed"])
    assert names == [] and "matches no owner" in notes[0] and "Neha Singh" in notes[0]


def test_cli_without_founder_never_prints_zero_percent(capsys):
    assert main(["pipeline", str(SAMPLE), "--as-of", "2026-12-27"]) == 0
    out = capsys.readouterr().out
    assert "No --founder given" in out and "| Founder |" not in out and "founder closed" not in out
    assert main(["pipeline", str(SAMPLE), "--as-of", "2026-12-27", "--founder", "Nobody"]) == 0
    assert "matches no owner" in capsys.readouterr().out


# 5. Columns missing from the export are not punished
def test_missing_columns_left_out_of_score(tmp_path):
    full = load_deals(str(SAMPLE))
    base = crm_audit.audit(full.deals, AS_OF, [FOUNDER], available=set(full.columns))
    for column, label in (("Last Activity Date", "last activity date"), ("Next Step", "next step")):
        exp = load_deals(str(_drop_column(tmp_path, column)))
        r = crm_audit.audit(exp.deals, AS_OF, [FOUNDER], available=set(exp.columns))
        assert label in r["not_in_export"]
        assert r["hygiene_score"] >= base["hygiene_score"], column
        assert f"Not in this export: {label}" in crm_audit.render(r)
    exp = load_deals(str(_drop_column(tmp_path, "Last Activity Date")))
    r = crm_audit.audit(exp.deals, AS_OF, available=set(exp.columns))
    assert r["stale"] == [] and r["checks_run"]["stale"] is False


def test_weekly_review_skips_absent_columns(tmp_path):
    exp = load_deals(str(_drop_column(tmp_path, "Next Step")))
    r = weekly_review.review(exp.deals, AS_OF, [FOUNDER], available=set(exp.columns))
    assert all(x["reason"] != "no next step" for x in r["needs_attention"])


# 6. Stale deals are listed, with plain field names
def test_stale_listed_with_friendly_labels(deals):
    r = crm_audit.audit(deals, AS_OF, [FOUNDER])
    text = crm_audit.render(r, limit=100)
    assert "## No activity in 14+ days" in text
    assert text.count("last activity") + text.count("no activity logged") >= len(r["stale"])
    assert "next_step" not in text and "close_date" not in text


# 7. Founder's network from the Source column
def test_founder_network_share(tmp_path):
    p = write_csv(tmp_path, ["Deal Name", "Deal owner", "Deal Stage", "Amount", "Source", "Close Date"], [
        ["A", "Sam", "Demo", "300", "Founder network", "2027-01-10"],
        ["B", "Sam", "Demo", "100", "Outbound", "2027-01-10"],
        ["C", "Sam", "Closed won", "200", "Personal intro", "2026-12-01"],
        ["D", "Sam", "Closed won", "200", "Inbound", "2026-12-01"],
    ])
    exp = load_deals(str(p))
    r = crm_audit.audit(exp.deals, AS_OF, available=set(exp.columns))
    assert r["founder_sourced_share_open_value"] == 0.75
    pm = pipeline_math.split(exp.deals, [], AS_OF, has_source=True, source_patterns=["personal intro"])
    assert pm["founder_sourced_share_won_value"] == 0.5


# 8. Ramp: sales cycle lag and whole deals
def test_ramp_lag_and_whole_deals():
    p = ramp.plan(1_200_000, ramp_months=3, win_rate=0.25, avg_deal=40_000, start="2027-02", cycle_days=50)
    assert p["lag_months"] == 2
    first = p["months"][0]
    assert first["pipeline_by"] == "2026-12" and first["pipeline_before_start"]
    assert p["months"][2]["pipeline_by"] == "2027-02" and not p["months"][2]["pipeline_before_start"]
    assert p["pipeline_needed_before_start"] == pytest.approx((25_000 + 50_000) / 0.25)
    assert [m["deals_won_by_month_end"] for m in p["months"][:4]] == [1, 2, 4, 7]
    assert all(isinstance(m["deals_won_by_month_end"], int) for m in p["months"])
    text = ramp.render(p)
    assert "Pipeline needed before day one" in text and "(before start)" in text
    with pytest.raises(ValueError):
        ramp.plan(100, cycle_days=-1)


# 9. Explain removes emails
def test_redact():
    assert router.redact('{"e": "a.b+c@x-y.example.co"}') == '{"e": "[email]"}'
