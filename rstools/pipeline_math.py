"""Pipeline maths, split between founder-owned and team-owned deals.

Win rate, average won deal, median sales cycle, pipeline velocity and coverage
against a target. The split answers one question: if the founder stepped back,
what would the team's own numbers look like?
"""
from __future__ import annotations

from datetime import date, timedelta
from statistics import median

from .csvio import Deal, is_founder, is_founder_sourced
from .fmt import money, pct, table


def metrics(deals: list[Deal], as_of: date, window_days: int = 365) -> dict:
    since = as_of - timedelta(days=window_days)
    closed = [d for d in deals if d.status in ("won", "lost") and d.close_date and since <= d.close_date <= as_of]
    won = [d for d in closed if d.status == "won"]
    open_ = [d for d in deals if d.is_open]
    win_rate = len(won) / len(closed) if closed else None
    won_vals = [d.amount for d in won if d.amount]
    avg_won = sum(won_vals) / len(won_vals) if won_vals else None
    cycles = [(d.close_date - d.created_date).days for d in won if d.created_date and d.close_date
              and d.close_date >= d.created_date]
    cycle = median(cycles) if cycles else None
    open_value = sum(d.amount or 0 for d in open_)
    # Velocity = open deals x win rate x average deal / cycle length, per 30 days.
    velocity = (len(open_) * win_rate * avg_won / cycle * 30) if (win_rate and avg_won and cycle) else None
    return {
        "closed_deals": len(closed),
        "won_deals": len(won),
        "won_value": sum(won_vals),
        "win_rate": win_rate,
        "avg_won_deal": avg_won,
        "median_cycle_days": cycle,
        "open_deals": len(open_),
        "open_value": open_value,
        "velocity_per_30d": velocity,
    }


def split(deals: list[Deal], founders: list[str], as_of: date, window_days: int = 365,
          target: float | None = None, has_source: bool = False,
          source_patterns: list[str] | None = None, notes: list[str] | None = None) -> dict:
    f = [d for d in deals if is_founder(d.owner, founders)]
    t = [d for d in deals if not is_founder(d.owner, founders)]
    out = {
        "as_of": as_of.isoformat(),
        "window_days": window_days,
        "all": metrics(deals, as_of, window_days),
        "founder": metrics(f, as_of, window_days),
        "team": metrics(t, as_of, window_days),
        "target": target,
        "founder_set": bool(founders),
        "notes": list(notes or []),
    }
    if target:
        for k in ("all", "founder", "team"):
            out[k]["coverage"] = out[k]["open_value"] / target if target else None
    allwon = out["all"]["won_value"]
    out["founder_share_won_value"] = (out["founder"]["won_value"] / allwon) if allwon and founders else None
    out["founder_sourced_share_won_value"] = None
    if has_source and allwon:
        since = as_of - timedelta(days=window_days)
        sourced = sum(d.amount or 0 for d in deals if d.status == "won" and d.amount and d.close_date
                      and since <= d.close_date <= as_of and is_founder_sourced(d.source, source_patterns))
        out["founder_sourced_share_won_value"] = sourced / allwon
    return out


def render(r: dict, currency: str = "", indian: bool = False) -> str:
    m = lambda v: money(v, currency, indian)
    cols = ["all", "founder", "team"] if r.get("founder_set", True) else ["all"]
    rows = [
        ["Won deals", *[r[c]["won_deals"] for c in cols]],
        ["Won value", *[m(r[c]["won_value"]) for c in cols]],
        ["Win rate", *[pct(r[c]["win_rate"]) for c in cols]],
        ["Average won deal", *[m(r[c]["avg_won_deal"]) for c in cols]],
        ["Median cycle (days)", *[("n/a" if r[c]["median_cycle_days"] is None else round(r[c]["median_cycle_days"])) for c in cols]],
        ["Open deals", *[r[c]["open_deals"] for c in cols]],
        ["Open pipeline", *[m(r[c]["open_value"]) for c in cols]],
        ["Expected won per 30 days", *[m(r[c]["velocity_per_30d"]) for c in cols]],
    ]
    if r.get("target"):
        rows.append([f"Coverage of {m(r['target'])} target", *[f"{r[c]['coverage']:.1f}x" for c in cols]])
    heads = {"all": "All", "founder": "Founder", "team": "Team"}
    L = [f"# Pipeline maths ({r['as_of']}, last {r['window_days']} days)", ""]
    L += [f"> {n}" for n in r.get("notes", [])]
    if r.get("notes"):
        L.append("")
    L.append(table(["Metric", *[heads[c] for c in cols]], rows))
    if r.get("founder_share_won_value") is not None:
        L += ["", f"The founder closed {pct(r['founder_share_won_value'])} of won value in this window."]
    if r.get("founder_sourced_share_won_value") is not None:
        L.append(f"{pct(r['founder_sourced_share_won_value'])} of won value came from the founder's network.")
    t = r["team"]
    if r.get("founder_set", True) and t["velocity_per_30d"] is None:
        L.append("The team has too few closed deals to estimate its own velocity yet.")
    return "\n".join(L) + "\n"
