import pytest

from rstools import ramp, weekly_review
from tests.conftest import AS_OF, FOUNDER


def test_linear_ramp():
    p = ramp.plan(1_200_000, ramp_months=3, win_rate=0.25, avg_deal=50_000, start="2027-11")
    t = [round(m["target"]) for m in p["months"]]
    assert t[:4] == [25_000, 50_000, 75_000, 100_000]
    assert p["months"][0]["pipeline_needed"] == 100_000
    assert p["months"][0]["deals_won_by_month_end"] == 1  # 25k of a 50k deal still needs one whole deal
    assert [m["month"] for m in p["months"][:3]] == ["2027-11", "2027-12", "2028-01"]
    assert p["period_vs_full_quota"] == pytest.approx(10.5 / 12)


def test_custom_curve_and_validation():
    p = ramp.plan(120, ramp_months=0, custom_curve=[0.5], ote=40)
    assert p["months"][0]["target"] == 5 and p["months"][1]["target"] == 10
    assert p["quota_to_ote"] == 3
    with pytest.raises(ValueError):
        ramp.plan(0)
    with pytest.raises(ValueError):
        ramp.plan(100, win_rate=0)
    with pytest.raises(ValueError):
        ramp.curve(2, [1.5])
    assert "Ramp plan" in ramp.render(p, "$")


def test_weekly_review_sample(deals):
    r = weekly_review.review(deals, AS_OF, [FOUNDER])
    n = r["numbers"]
    assert n["new_deals"] == 6 and n["won_deals"] == 2
    assert 0 < n["founder_share_new_pipeline"] < 1
    assert len(r["needs_attention"]) <= 5
    text = weekly_review.render(r, "$")
    assert "Five numbers" in text and "Won this week" in text
