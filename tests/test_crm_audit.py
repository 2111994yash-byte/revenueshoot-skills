from datetime import date

from rstools.crm_audit import audit, render
from rstools.csvio import load_deals
from tests.conftest import AS_OF, FOUNDER, write_csv


def test_sample_audit(deals):
    r = audit(deals, AS_OF, [FOUNDER])
    assert r["open_deals"] == 30
    assert 0 <= r["hygiene_score"] <= 100
    assert r["duplicate_emails"] and r["duplicate_companies"]
    assert 0 < r["founder_share_open_value"] < 1
    assert "Hygiene score" in render(r, "$")


def test_each_check_on_a_tiny_file(tmp_path):
    header = ["Deal Name", "Associated Company", "Contact Email", "Deal owner", "Deal Stage", "Amount",
              "Close Date", "Last Activity Date", "Next Step"]
    rows = [
        ["Clean", "Acme", "a@x.example", "Sam", "Demo", "1000", "2027-01-31", "2026-12-20", "Call"],
        ["No amount", "Beta Pvt Ltd", "b@x.example", "Sam", "Demo", "", "2027-01-31", "2026-12-20", "Call"],
        ["Stale", "Gamma", "c@x.example", "Sam", "Demo", "500", "2027-01-31", "2026-11-01", "Call"],
        ["Overdue", "Beta Private Limited", "d@x.example", "Ana", "Demo", "500", "2026-12-01", "2026-12-20", "Call"],
        ["Won old", "Acme", "a@x.example", "Ana", "Closed won", "900", "2026-06-01", "2026-06-01", ""],
    ]
    deals, _ = load_deals(str(write_csv(tmp_path, header, rows)))
    r = audit(deals, date(2026, 12, 27), ["Ana"])
    assert [m["deal_name"] for m in r["missing_fields"]] == ["No amount"]
    assert [s["deal_name"] for s in r["stale"]] == ["Stale"]
    assert [o["deal_name"] for o in r["past_close_date"]] == ["Overdue"]
    # "Beta Pvt Ltd" and "Beta Private Limited" are the same company.
    assert len(r["duplicate_companies"]) == 1
    assert r["duplicate_emails"][0]["email"] == "a@x.example"
    assert round(r["founder_share_open_value"], 3) == round(500 / 2000, 3)
    # 1 of 4 missing (.35), 1 stale (.25), 1 overdue (.25), 2 duplicates (.15)
    assert r["hygiene_score"] == round(100 * (1 - (0.35 * .25 + 0.25 * .25 + 0.25 * .25 + 0.15 * .5)))


def test_no_open_deals(tmp_path):
    p = write_csv(tmp_path, ["Deal Name", "Deal owner", "Deal Stage"], [["A", "Sam", "Closed won"]])
    deals, _ = load_deals(str(p))
    r = audit(deals, date(2026, 12, 27))
    assert r["hygiene_score"] is None
    assert "No open deals" in render(r)
