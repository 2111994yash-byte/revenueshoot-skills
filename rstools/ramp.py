"""Ramp plan for a new salesperson: monthly targets and the pipeline they need.

Targets ramp up over the first months, then hold at full quota. The pipeline
needed each month is target / win rate, so the plan shows early whether the
new hire will have enough to work on.
"""
from __future__ import annotations

from .fmt import money, pct, table


def curve(ramp_months: int, custom: list[float] | None = None) -> list[float]:
    if custom:
        if any(not 0 < c <= 1 for c in custom):
            raise ValueError("ramp percentages must be between 0 and 100")
        return list(custom)
    if ramp_months < 0:
        raise ValueError("ramp months cannot be negative")
    return [i / (ramp_months + 1) for i in range(1, ramp_months + 1)]


def _month_label(start: str | None, offset: int) -> str:
    if not start:
        return f"Month {offset + 1}"
    y, m = (int(x) for x in start.split("-")[:2])
    m0 = m - 1 + offset
    return f"{y + m0 // 12}-{m0 % 12 + 1:02d}"


def plan(annual_quota: float, ramp_months: int = 3, win_rate: float = 0.2, avg_deal: float | None = None,
         months: int = 12, start: str | None = None, custom_curve: list[float] | None = None,
         ote: float | None = None, role: str = "AE") -> dict:
    if annual_quota <= 0:
        raise ValueError("quota must be positive")
    if not 0 < win_rate <= 1:
        raise ValueError("win rate must be between 0 and 1")
    full = annual_quota / 12
    c = curve(ramp_months, custom_curve)
    rows, cum = [], 0.0
    for i in range(months):
        f = c[i] if i < len(c) else 1.0
        t = full * f
        cum += t
        rows.append({
            "month": _month_label(start, i),
            "ramp": f,
            "target": t,
            "cumulative": cum,
            "pipeline_needed": t / win_rate,
            "deals_needed": (t / avg_deal) if avg_deal else None,
        })
    period_target = sum(r["target"] for r in rows)
    return {
        "role": role,
        "annual_quota": annual_quota,
        "monthly_full_quota": full,
        "ramp_months": len(c),
        "win_rate": win_rate,
        "avg_deal": avg_deal,
        "months": rows,
        "period_target": period_target,
        "period_vs_full_quota": period_target / (full * months),
        "quota_to_ote": (annual_quota / ote) if ote else None,
    }


def render(p: dict, currency: str = "", indian: bool = False) -> str:
    m = lambda v: money(v, currency, indian)
    head = ["Month", "Ramp", "Target", "Cumulative", "Pipeline needed"]
    if p["avg_deal"]:
        head.append("Deals to win")
    rows = []
    for r in p["months"]:
        row = [r["month"], pct(r["ramp"]), m(r["target"]), m(r["cumulative"]), m(r["pipeline_needed"])]
        if p["avg_deal"]:
            row.append(f"{r['deals_needed']:.1f}")
        rows.append(row)
    L = [f"# Ramp plan: new {p['role']}", "",
         f"Full quota {m(p['annual_quota'])} a year ({m(p['monthly_full_quota'])} a month), "
         f"{p['ramp_months']} ramp months, win rate {pct(p['win_rate'])}.", "",
         table(head, rows), "",
         f"Target over these {len(p['months'])} months: {m(p['period_target'])}, "
         f"{pct(p['period_vs_full_quota'])} of what a fully ramped rep would carry."]
    if p["quota_to_ote"]:
        L.append(f"Quota is {p['quota_to_ote']:.1f}x on-target earnings.")
    return "\n".join(L) + "\n"
