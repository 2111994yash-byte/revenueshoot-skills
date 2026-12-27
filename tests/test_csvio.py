from datetime import date

import pytest

from rstools.csvio import classify_status, is_founder, load_deals, parse_amount, parse_date, parse_mapping
from tests.conftest import write_csv


def test_sample_loads(deals):
    assert len(deals) == 90
    assert {d.status for d in deals} == {"open", "won", "lost"}


@pytest.mark.parametrize("raw,expected", [
    ("1,20,000", 120000), ("$12,500.50", 12500.5), ("INR 5,00,000", 500000),
    ("", None), ("n/a", None), ("(2,000)", -2000), ("1.200.000", 1200000),
])
def test_parse_amount(raw, expected):
    assert parse_amount(raw) == expected


def test_parse_date_formats():
    assert parse_date("2026-03-04") == date(2026, 3, 4)
    assert parse_date("2026-03-04T10:00:00Z") == date(2026, 3, 4)
    assert parse_date("2026-03-04 10:00:00.123+05:30") == date(2026, 3, 4)
    assert parse_date("04/03/2026") == date(2026, 3, 4)
    assert parse_date("04/03/2026", dayfirst=False) == date(2026, 4, 3)
    assert parse_date("garbage") is None


@pytest.mark.parametrize("stage,status,expected", [
    ("Closed won", "", "won"), ("Closed Lost", "", "lost"), ("Negotiation", "", "open"),
    ("Proposal", "won", "won"), ("Demo", "Lost", "lost"),
])
def test_classify_status(stage, status, expected):
    assert classify_status(stage, status) == expected


def test_pipedrive_style_columns(tmp_path):
    p = write_csv(tmp_path, ["Deal - Title", "Deal - Owner", "Deal - Stage", "Deal - Status", "Deal - Value",
                             "Deal - Organization", "Deal - Deal created", "Deal - Expected close date"],
                  [["Big deal", "Sam", "Proposal", "won", "1000", "Acme", "2026-01-01", "2026-02-01"]])
    deals, cols = load_deals(str(p))
    d = deals[0]
    assert (d.deal_name, d.owner, d.status, d.amount, d.company) == ("Big deal", "Sam", "won", 1000, "Acme")
    assert cols["close_date"] == "Deal - Expected close date"


def test_explicit_mapping_and_missing_columns(tmp_path):
    p = write_csv(tmp_path, ["Opp", "AM", "Phase"], [["X", "Sam", "Demo"]])
    with pytest.raises(ValueError, match="could not find"):
        load_deals(str(p))
    deals, _ = load_deals(str(p), parse_mapping(["deal_name=Opp", "owner=AM", "stage=Phase"]))
    assert deals[0].owner == "Sam"
    with pytest.raises(ValueError):
        parse_mapping(["no-equals"])
    with pytest.raises(ValueError, match="unknown field"):
        load_deals(str(p), {"nope": "Opp"})


def test_is_founder_ignores_case_and_spacing():
    assert is_founder("aarav  MEHTA", ["Aarav Mehta"])
    assert not is_founder("", ["Aarav Mehta"])
    assert not is_founder("Neha Singh", ["Aarav Mehta"])
