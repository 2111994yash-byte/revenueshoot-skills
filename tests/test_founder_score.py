import json

import pytest

from rstools import founder_score as fs
from tests.conftest import AS_OF, FOUNDER, ROOT


def answers(v=0):
    return {k: v for k in fs.QKEYS}


def test_bounds_and_bands():
    assert fs.score(answers(0))["score"] == 0
    assert fs.score(answers(3))["score"] == 100
    assert fs.band(39) == "Founder-run" and fs.band(40) == "In transition" and fs.band(70) == "Team-run"


def test_letters_and_validation():
    a = {k: "b" for k in fs.QKEYS}
    assert fs.score(a)["score"] == 33
    bad = answers(1)
    bad["closing"] = 4
    with pytest.raises(ValueError):
        fs.score(bad)
    missing = answers(1)
    del missing["crm"]
    with pytest.raises(ValueError, match="missing"):
        fs.score(missing)
    extra = answers(1)
    extra["vibes"] = 2
    with pytest.raises(ValueError, match="unknown"):
        fs.score(extra)


def test_gaps_are_lowest_answers_in_stable_order():
    a = answers(3)
    a["pricing"] = 0
    a["forecast"] = 1
    gaps = [g["key"] for g in fs.score(a)["gaps"]]
    assert gaps == ["pricing", "forecast", "pipeline_source"]


def test_sample_answers_with_crm_evidence(deals):
    a = json.loads((ROOT / "data/sample/founder-answers.json").read_text())
    ev = fs.crm_evidence(deals, [FOUNDER], AS_OF)
    r = fs.score(a, ev)
    assert r["score"] == 37 and r["band"] == "Founder-run"
    assert 0 < ev["founder_share_won_value"] < 1
    text = fs.render(r)
    assert "Founder dependency score: 37/100" in text and "What the CRM shows" in text


def test_warning_when_answers_contradict_data():
    a = answers(2)
    ev = {"window_days": 180, "won_deals": 4, "founder_share_won_value": 0.8,
          "open_deals": 3, "founder_share_open_value": 0.6}
    r = fs.score(a, ev)
    assert len(r["warnings"]) == 2


def test_interactive_reprompts_on_bad_input():
    replies = iter(["z"] + ["a"] * 10)
    printed = []
    got = fs.ask_interactive(inp=lambda _: next(replies), out=printed.append)
    assert set(got.values()) == {0}
    assert "Please type a, b, c or d." in printed


def test_template_has_all_keys():
    assert set(json.loads(fs.template())) == set(fs.QKEYS)
