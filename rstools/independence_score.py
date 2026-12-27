"""Sales independence score: how well sales run without the founder.

Ten questions, each answered 0 to 3, where 0 means the founder does it and 3
means the team does it without the founder. The total is scaled to 0-100, so a
higher score means sales depend less on the founder. Optionally, a CRM export
is used to check the answers against what the data shows (share of won value
and open pipeline owned by the founder, and pipeline from the founder's network).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, timedelta

from .csvio import Deal, is_founder, is_founder_sourced

PILLARS = {
    "playbook": "Selling written down",
    "engine": "Pipeline that runs without you",
    "team": "People who sell without you",
}


@dataclass(frozen=True)
class Question:
    key: str
    pillar: str
    text: str
    options: tuple[str, str, str, str]
    fix: str


QUESTIONS: tuple[Question, ...] = (
    Question("pipeline_source", "engine", "Who starts most new sales conversations?",
             ("The founder starts almost all of them",
              "Mostly the founder, a few come from the team or marketing",
              "The team or marketing starts most of them",
              "A repeatable channel fills the pipeline without the founder"),
             "Build one outbound or inbound channel that a salesperson runs end to end."),
    Question("qualification", "playbook", "Who decides whether a lead is worth chasing?",
             ("Only the founder can tell",
              "The team decides but the founder re-checks most leads",
              "The team decides using written criteria",
              "Written ICP and criteria; the founder is rarely asked"),
             "Write the ICP and three disqualifiers so anyone can say no to a bad lead."),
    Question("discovery", "team", "Who runs first calls and demos?",
             ("The founder runs nearly all of them",
              "The founder joins most of them",
              "The team runs them; the founder joins key accounts",
              "The team runs them with a shared call guide"),
             "Turn the founder's best call into a written call guide and record practice calls."),
    Question("closing", "team", "Who closes deals?",
             ("The founder closes nearly every deal",
              "The founder joins every large deal",
              "The team closes most deals; the founder joins the largest",
              "The team closes without the founder on the call"),
             "Pick a deal size the team closes alone and raise it every quarter."),
    Question("pricing", "playbook", "Who can approve price and discounts?",
             ("Only the founder, case by case",
              "The founder approves most discounts",
              "Written discount rules; the founder handles exceptions",
              "Written rules with approval limits delegated to the team"),
             "Write discount bands with approval limits so pricing stops waiting on the founder."),
    Question("playbook_doc", "playbook", "Is your way of selling written down?",
             ("It lives in the founder's head",
              "Scattered notes and old decks",
              "A written playbook exists but is used unevenly",
              "Written, used in onboarding and in weekly reviews"),
             "Put who buys, why they buy, the deal stages and what to say on one page."),
    Question("crm", "engine", "Does the CRM show the real pipeline?",
             ("We don't really use a CRM",
              "Some deals are in it, often out of date",
              "Most deals are updated weekly",
              "Every open deal has an owner, amount, stage and next step"),
             "Make owner, amount, close date and next step required on every open deal."),
    Question("weekly_review", "engine", "Is there a weekly pipeline review?",
             ("No",
              "Now and then, when something goes wrong",
              "Weekly, but the founder runs it",
              "Weekly, run by a sales lead, on the same few numbers"),
             "Hold a 30 minute weekly review on five fixed numbers, run by someone other than the founder."),
    Question("hiring_ramp", "team", "Do new salespeople start with a hiring profile and ramp plan?",
             ("No salespeople yet, or hired on gut feel",
              "A hiring profile but no ramp plan",
              "Both exist but ramp progress isn't tracked",
              "Both exist and ramp targets are tracked monthly"),
             "Write the hiring profile and a month-by-month ramp target before the next hire starts."),
    Question("forecast", "engine", "Can someone other than the founder forecast next quarter?",
             ("No",
              "A rough guess",
              "A CRM-based forecast that the founder adjusts heavily",
              "The team's forecast landed within 20% last quarter"),
             "Forecast from CRM stages and win rates, then compare forecast to actual each month."),
)

QKEYS = tuple(q.key for q in QUESTIONS)


def band(score: float) -> str:
    if score < 40:
        return "Founder-run"
    if score < 70:
        return "In transition"
    return "Team-run"


def normalise_answers(answers: dict) -> dict[str, int]:
    """Accept 0-3 ints or a-d letters. Raise on missing or bad values."""
    out = {}
    letters = {"a": 0, "b": 1, "c": 2, "d": 3}
    for q in QUESTIONS:
        if q.key not in answers:
            raise ValueError(f"missing answer for '{q.key}'")
        v = answers[q.key]
        if isinstance(v, str) and v.strip().lower() in letters:
            v = letters[v.strip().lower()]
        try:
            v = int(v)
        except (TypeError, ValueError):
            raise ValueError(f"answer for '{q.key}' must be 0-3 or a-d, got {answers[q.key]!r}")
        if not 0 <= v <= 3:
            raise ValueError(f"answer for '{q.key}' must be 0-3, got {v}")
        out[q.key] = v
    extra = set(answers) - set(QKEYS)
    if extra:
        raise ValueError(f"unknown answer keys: {', '.join(sorted(extra))}")
    return out


def crm_evidence(deals: list[Deal], founders: list[str], as_of: date, days: int = 180,
                 has_source: bool = False, source_patterns: list[str] | None = None) -> dict:
    """Founder shares from the CRM. Shares are None when no founder is matched,
    so a missing --founder never shows up as 0%."""
    since = as_of - timedelta(days=days)
    won = [d for d in deals if d.status == "won" and d.close_date and since <= d.close_date <= as_of]
    open_ = [d for d in deals if d.is_open]

    def share(ds, pick):
        total = sum(d.amount or 0 for d in ds)
        if not ds or total <= 0:
            return None
        return sum(d.amount or 0 for d in ds if pick(d)) / total

    by_founder = (lambda d: is_founder(d.owner, founders)) if founders else None
    return {
        "window_days": days,
        "won_deals": len(won),
        "founder_share_won_value": share(won, by_founder) if by_founder else None,
        "open_deals": len(open_),
        "founder_share_open_value": share(open_, by_founder) if by_founder else None,
        "founder_sourced_share_open_value": (
            share(open_, lambda d: is_founder_sourced(d.source, source_patterns)) if has_source else None),
    }


def score(answers: dict, evidence: dict | None = None) -> dict:
    a = normalise_answers(answers)
    total = round(sum(a.values()) / (3 * len(QUESTIONS)) * 100)
    pillars = {}
    for p in PILLARS:
        qs = [q for q in QUESTIONS if q.pillar == p]
        pillars[p] = round(sum(a[q.key] for q in qs) / (3 * len(qs)) * 100)
    # Lowest answers first; ties keep question order so output is stable.
    gaps = sorted(QUESTIONS, key=lambda q: (a[q.key], QKEYS.index(q.key)))[:3]
    warnings = []
    if evidence:
        fs = evidence.get("founder_share_won_value")
        if fs is not None and fs >= 0.5 and a["closing"] >= 2:
            warnings.append(
                f"Answers say the team closes most deals, but the founder owns {fs:.0%} of won value "
                f"in the last {evidence['window_days']} days.")
        fo = evidence.get("founder_share_open_value")
        if fo is not None and fo >= 0.5 and a["pipeline_source"] >= 2:
            warnings.append(
                f"Answers say the team starts most conversations, but the founder owns {fo:.0%} "
                "of open pipeline value.")
        fsrc = evidence.get("founder_sourced_share_open_value")
        if fsrc is not None and fsrc >= 0.5 and a["pipeline_source"] >= 2:
            warnings.append(
                f"Answers say the team starts most conversations, but {fsrc:.0%} of open pipeline value "
                "came from the founder's network.")
    return {
        "score": total,
        "band": band(total),
        "pillars": pillars,
        "answers": a,
        "gaps": [{"key": q.key, "question": q.text, "answer": q.options[a[q.key]], "fix": q.fix}
                 for q in gaps],
        "evidence": evidence,
        "warnings": warnings,
    }


def template() -> str:
    return json.dumps({q.key: 0 for q in QUESTIONS}, indent=2)


def render(result: dict, currency: str = "", indian: bool = False) -> str:
    lines = [f"# Sales independence score: {result['score']}/100 ({result['band']})", ""]
    lines.append("0 means the founder does all the selling; 100 means the team sells without the founder.")
    if result.get("notes"):
        lines.append("")
        lines += [f"> {n}" for n in result["notes"]]
    lines.append("")
    for p, label in PILLARS.items():
        lines.append(f"- {label}: {result['pillars'][p]}/100")
    lines += ["", "## Three biggest gaps", ""]
    for i, g in enumerate(result["gaps"], 1):
        lines.append(f"{i}. **{g['question']}** Now: {g['answer']}. Next: {g['fix']}")
    ev = result.get("evidence")
    if ev:
        lines += ["", "## What the CRM shows", ""]
        fs, fo = ev.get("founder_share_won_value"), ev.get("founder_share_open_value")
        show = lambda x: "n/a (no founder matched)" if x is None else f"{x:.0%}"
        lines.append(f"- Won deals in the last {ev['window_days']} days: {ev['won_deals']}, "
                     f"founder-owned share of value: {show(fs)}")
        lines.append(f"- Open deals: {ev['open_deals']}, founder-owned share of value: {show(fo)}")
        fsrc = ev.get("founder_sourced_share_open_value")
        if fsrc is not None:
            lines.append(f"- Open pipeline value from the founder's network: {fsrc:.0%}")
    if result["warnings"]:
        lines += ["", "## Check these answers", ""]
        lines += [f"- {w}" for w in result["warnings"]]
    return "\n".join(lines) + "\n"


def ask_interactive(inp=input, out=print) -> dict[str, int]:
    answers = {}
    for i, q in enumerate(QUESTIONS, 1):
        out(f"\n{i}. {q.text}")
        for letter, opt in zip("abcd", q.options):
            out(f"   {letter}) {opt}")
        while True:
            v = inp("Answer a-d: ").strip().lower()
            if v in ("a", "b", "c", "d"):
                answers[q.key] = "abcd".index(v)
                break
            out("Please type a, b, c or d.")
    return answers
