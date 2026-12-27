"""One-page weekly pipeline review built on five numbers.

1. New pipeline created this week
2. Value won this week
3. Win rate over the last 90 days
4. Open deals with a close date that has passed
5. Founder share of new pipeline
"""
from __future__ import annotations

from datetime import date, timedelta

from .csvio import Deal, is_founder
from .fmt import money, pct


def review(deals: list[Deal], as_of: date, founders: list[str] | None = None, stale_days: int = 14) -> dict:
    founders = founders or []
    start = as_of - timedelta(days=6)
    in_week = lambda d: d is not None and start <= d <= as_of
    new = [d for d in deals if in_week(d.created_date)]
    won = [d for d in deals if d.status == "won" and in_week(d.close_date)]
    lost = [d for d in deals if d.status == "lost" and in_week(d.close_date)]
    since90 = as_of - timedelta(days=89)
    closed90 = [d for d in deals if d.status in ("won", "lost") and d.close_date and since90 <= d.close_date <= as_of]
    won90 = [d for d in closed90 if d.status == "won"]
    open_ = [d for d in deals if d.is_open]
    overdue = [d for d in open_ if d.close_date and d.close_date < as_of]
    new_value = sum(d.amount or 0 for d in new)
    founder_new = sum(d.amount or 0 for d in new if is_founder(d.owner, founders))
    attention = [d for d in open_ if not d.next_step or d.last_activity_date is None
                 or (as_of - d.last_activity_date).days > stale_days]
    attention.sort(key=lambda d: -(d.amount or 0))
    return {
        "week": f"{start.isoformat()} to {as_of.isoformat()}",
        "numbers": {
            "new_pipeline_value": new_value,
            "new_deals": len(new),
            "won_value": sum(d.amount or 0 for d in won),
            "won_deals": len(won),
            "lost_deals": len(lost),
            "win_rate_90d": (len(won90) / len(closed90)) if closed90 else None,
            "overdue_open_deals": len(overdue),
            "founder_share_new_pipeline": (founder_new / new_value) if new_value and founders else None,
        },
        "won": [{"deal_name": d.deal_name, "owner": d.owner, "amount": d.amount} for d in won],
        "lost": [{"deal_name": d.deal_name, "owner": d.owner, "amount": d.amount} for d in lost],
        "needs_attention": [{"deal_name": d.deal_name, "owner": d.owner, "amount": d.amount,
                             "reason": "no next step" if not d.next_step else "no recent activity"}
                            for d in attention[:5]],
        "open_deals": len(open_),
    }


def render(r: dict, currency: str = "", indian: bool = False) -> str:
    m = lambda v: money(v, currency, indian)
    n = r["numbers"]
    L = [f"# Weekly pipeline review ({r['week']})", "",
         "## Five numbers", "",
         f"1. New pipeline: {m(n['new_pipeline_value'])} from {n['new_deals']} deals",
         f"2. Won: {m(n['won_value'])} from {n['won_deals']} deals ({n['lost_deals']} lost)",
         f"3. Win rate, last 90 days: {pct(n['win_rate_90d'])}",
         f"4. Open deals past their close date: {n['overdue_open_deals']} of {r['open_deals']}",
         f"5. Founder share of new pipeline: {pct(n['founder_share_new_pipeline'])}"]
    if r["won"]:
        L += ["", "## Won this week", ""] + [f"- {d['deal_name']} ({d['owner']}): {m(d['amount'])}" for d in r["won"]]
    if r["needs_attention"]:
        L += ["", "## Biggest open deals that need attention", ""]
        L += [f"- {d['deal_name']} ({d['owner']}): {m(d['amount'])}, {d['reason']}" for d in r["needs_attention"]]
    L += ["", "## For the meeting", "",
          "- Move or close every deal past its close date.",
          "- Give each deal above a next step with a date.",
          "- If the founder share of new pipeline is above half, agree who owns the next three new deals."]
    return "\n".join(L) + "\n"
