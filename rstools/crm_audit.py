"""CRM hygiene audit on a deal export.

Checks every open deal for the fields a pipeline review needs, flags stale and
overdue deals, finds duplicates, and measures how much of the open pipeline the
founder still owns. Read-only: it never writes back to the CRM.
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date

from .csvio import Deal, is_founder
from .fmt import money, pct, table

REQUIRED = ("amount", "close_date", "owner", "next_step")

# Weight of each issue type in the hygiene score (share of open deals affected).
WEIGHTS = {"missing_fields": 0.35, "stale": 0.25, "past_close_date": 0.25, "duplicates": 0.15}


def _company_key(name: str) -> str:
    n = name.lower()
    n = re.sub(r"\b(pvt|private|ltd|limited|llp|llc|inc|corp|co|gmbh|pte|plc|the)\b", " ", n)
    return re.sub(r"[^a-z0-9]+", "", n)


def audit(deals: list[Deal], as_of: date, founders: list[str] | None = None,
          stale_days: int = 14) -> dict:
    founders = founders or []
    open_ = [d for d in deals if d.is_open]
    missing = []
    for d in open_:
        gaps = [f for f in REQUIRED if (getattr(d, f) in (None, "")) or (f == "amount" and (d.amount or 0) <= 0)]
        if gaps:
            missing.append({"deal_id": d.deal_id, "deal_name": d.deal_name, "owner": d.owner, "missing": gaps})
    stale = []
    for d in open_:
        if d.last_activity_date is None:
            stale.append({"deal_id": d.deal_id, "deal_name": d.deal_name, "owner": d.owner,
                          "days_since_activity": None})
        else:
            age = (as_of - d.last_activity_date).days
            if age > stale_days:
                stale.append({"deal_id": d.deal_id, "deal_name": d.deal_name, "owner": d.owner,
                              "days_since_activity": age})
    overdue = [{"deal_id": d.deal_id, "deal_name": d.deal_name, "owner": d.owner,
                "close_date": d.close_date.isoformat(), "days_overdue": (as_of - d.close_date).days}
               for d in open_ if d.close_date and d.close_date < as_of]

    groups = defaultdict(list)
    for d in open_:
        key = _company_key(d.company) if d.company else ""
        if key:
            groups[key].append(d)
    dup_groups = [{"company": ds[0].company, "deal_ids": [d.deal_id for d in ds]}
                  for ds in groups.values() if len(ds) > 1]
    emails = defaultdict(list)
    for d in deals:
        if d.contact_email:
            emails[d.contact_email].append(d.deal_id)
    dup_emails = [{"email": e, "deal_ids": ids} for e, ids in emails.items() if len(ids) > 1]
    dup_deal_ids = {i for g in dup_groups for i in g["deal_ids"]}

    n = len(open_) or 1
    affected = {
        "missing_fields": len(missing) / n,
        "stale": len(stale) / n,
        "past_close_date": len(overdue) / n,
        "duplicates": len(dup_deal_ids) / n,
    }
    hygiene = round(100 * (1 - sum(WEIGHTS[k] * v for k, v in affected.items()))) if open_ else None

    open_value = sum(d.amount or 0 for d in open_)
    founder_value = sum(d.amount or 0 for d in open_ if is_founder(d.owner, founders))
    by_owner = defaultdict(lambda: {"deals": 0, "value": 0.0, "issues": 0})
    flagged = {m["deal_id"] for m in missing} | {s["deal_id"] for s in stale} | {o["deal_id"] for o in overdue}
    for d in open_:
        o = by_owner[d.owner or "(no owner)"]
        o["deals"] += 1
        o["value"] += d.amount or 0
        o["issues"] += d.deal_id in flagged
    return {
        "as_of": as_of.isoformat(),
        "deals_total": len(deals),
        "open_deals": len(open_),
        "open_value": open_value,
        "hygiene_score": hygiene,
        "affected_share": affected,
        "missing_fields": missing,
        "stale": stale,
        "past_close_date": overdue,
        "duplicate_companies": dup_groups,
        "duplicate_emails": dup_emails,
        "founder_share_open_value": (founder_value / open_value) if open_value and founders else None,
        "by_owner": dict(sorted(by_owner.items(), key=lambda kv: -kv[1]["value"])),
        "stale_days": stale_days,
    }


def render(r: dict, currency: str = "", indian: bool = False, limit: int = 10) -> str:
    L = [f"# CRM hygiene audit ({r['as_of']})", ""]
    if r["hygiene_score"] is None:
        return "\n".join(L + ["No open deals found."]) + "\n"
    L.append(f"Hygiene score: **{r['hygiene_score']}/100** across {r['open_deals']} open deals worth "
             f"{money(r['open_value'], currency, indian)}.")
    if r["founder_share_open_value"] is not None:
        L.append(f"The founder owns {pct(r['founder_share_open_value'])} of open pipeline value.")
    a = r["affected_share"]
    L += ["", table(["Check", "Open deals affected"], [
        ["Missing owner, amount, close date or next step", f"{len(r['missing_fields'])} ({pct(a['missing_fields'])})"],
        [f"No activity in {r['stale_days']}+ days", f"{len(r['stale'])} ({pct(a['stale'])})"],
        ["Close date already passed", f"{len(r['past_close_date'])} ({pct(a['past_close_date'])})"],
        ["Same company on more than one open deal", f"{len(r['duplicate_companies'])} {'company' if len(r['duplicate_companies']) == 1 else 'companies'} ({pct(a['duplicates'])})"],
    ])]
    L += ["", "## By owner", "", table(["Owner", "Open deals", "Value", "Deals with issues"], [
        [o, v["deals"], money(v["value"], currency, indian), v["issues"]] for o, v in r["by_owner"].items()])]
    if r["missing_fields"]:
        L += ["", "## Missing fields", ""]
        L += [f"- {m['deal_name']} ({m['owner'] or 'no owner'}): {', '.join(m['missing'])}"
              for m in r["missing_fields"][:limit]]
    if r["past_close_date"]:
        L += ["", "## Close date passed", ""]
        L += [f"- {o['deal_name']} ({o['owner']}): {o['days_overdue']} days past {o['close_date']}"
              for o in sorted(r["past_close_date"], key=lambda o: -o["days_overdue"])[:limit]]
    if r["duplicate_companies"]:
        L += ["", "## Possible duplicates", ""]
        L += [f"- {g['company']}: deals {', '.join(g['deal_ids'])}" for g in r["duplicate_companies"][:limit]]
    if r["duplicate_emails"]:
        L += [f"- Contact {g['email']} appears on deals {', '.join(g['deal_ids'])}" for g in r["duplicate_emails"][:limit]]
    return "\n".join(L) + "\n"
