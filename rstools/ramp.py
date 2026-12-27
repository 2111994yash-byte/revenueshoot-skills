"""Ramp plan for a new salesperson: monthly targets and the pipeline they need.

Targets ramp up over the first months, then hold at full quota. The pipeline
needed for a month's target is target / win rate, and because deals take a
sales cycle to close, that pipeline has to exist one cycle earlier. The plan
shows that month, so a gap before day one is visible up front.
"""
from __future__ import annotations

import math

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
        return f"Month {offset + 1}" if offset >= 0 else f"{-offset} month{'s' if offset < -1 else ''} before start"
    y, m = (int(x) for x in start.split("-")[:2])
    m0 = m - 1 + offset
    return f"{y + m0 // 12}-{m0 % 12 + 1:02d}"


def plan(annual_quota: float, ramp_months: int = 3, win_rate: float = 0.2, avg_deal: float | None = None,
         months: int = 12, start: str | None = None, custom_curve: list[float] | None = None,
         ote: float | None = None, role: str = "AE", cycle_days: int = 0) -> dict:
    if annual_quota <= 0:
        raise ValueError("quota must be positive")
    if not 0 < win_rate <= 1:
        raise ValueError("win rate must be between 0 and 1")
    if cycle_days < 0:
        raise ValueError("cycle days cannot be negative")
    full = annual_quota / 12
    lag = math.ceil(cycle_days / 30) if cycle_days else 0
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
            "pipeline_by": _month_label(start, i - lag),
            "pipeline_before_start": i - lag < 0,
            # Whole deals: how many must be won by the end of this month in total.
            "deals_won_by_month_end": math.ceil(round(cum / avg_deal, 6)) if avg_deal else None,
        })
    period_target = sum(r["target"] for r in rows)
    return {
        "role": role,
        "annual_quota": annual_quota,
        "monthly_full_quota": full,
        "ramp_months": len(c),
        "win_rate": win_rate,
        "avg_deal": avg_deal,
        "cycle_days": cycle_days,
        "lag_months": lag,
        "months": rows,
        "pipeline_needed_before_start": sum(r["pipeline_needed"] for r in rows if r["pipeline_before_start"]),
        "period_target": period_target,
        "period_vs_full_quota": period_target / (full * months),
        "quota_to_ote": (annual_quota / ote) if ote else None,
    }


def render(p: dict, currency: str = "", indian: bool = False) -> str:
    m = lambda v: money(v, currency, indian)
    head = ["Month", "Ramp", "Target", "Cumulative", "Pipeline needed"]
    if p["lag_months"]:
        head.append("Pipeline in place by")
    if p["avg_deal"]:
        head.append("Deals won (total)")
    rows = []
    for r in p["months"]:
        row = [r["month"], pct(r["ramp"]), m(r["target"]), m(r["cumulative"]), m(r["pipeline_needed"])]
        if p["lag_months"]:
            row.append(r["pipeline_by"] + (" (before start)" if r["pipeline_before_start"] else ""))
        if p["avg_deal"]:
            row.append(r["deals_won_by_month_end"])
        rows.append(row)
    L = [f"# Ramp plan: new {p['role']}", "",
         f"Full quota {m(p['annual_quota'])} a year ({m(p['monthly_full_quota'])} a month), "
         f"{p['ramp_months']} ramp months, win rate {pct(p['win_rate'])}"
         + (f", sales cycle {p['cycle_days']} days." if p["cycle_days"] else "."), "",
         table(head, rows), ""]
    if p["lag_months"]:
        L.append(f"Pipeline needed before day one: {m(p['pipeline_needed_before_start'])}. "
                 "Someone has to build it before the hire starts.")
    else:
        L.append("Pass --cycle-days to see when each month's pipeline has to be in place.")
    L.append(f"Target over these {len(p['months'])} months: {m(p['period_target'])}, "
             f"{pct(p['period_vs_full_quota'])} of what a fully ramped rep would carry.")
    if p["quota_to_ote"]:
        L.append(f"Quota is {p['quota_to_ote']:.1f}x on-target earnings.")
    return "\n".join(L) + "\n"
