"""CRM hygiene audit on a deal export.

Checks every open deal for the fields a pipeline review needs, flags stale and
overdue deals, finds duplicates, and measures how much of the open pipeline the
founder still owns or brought in. Read-only: it never writes back to the CRM.

A check that needs a column the export doesn't have is reported as
"not in export" and left out of the score, so a slim export isn't punished as
bad data.
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date

from .csvio import FIELDS, Deal, is_founder, is_founder_sourced
from .fmt import money, pct, table

REQUIRED = ("owner", "amount", "close_date", "next_step")
LABELS = {"owner": "owner", "amount": "amount", "close_date": "close date", "next_step": "next step",
          "last_activity_date": "last activity date", "company": "company", "source": "source"}

# Weight of each check in the hygiene score (share of open deals affected).
WEIGHTS = {"missing_fields": 0.35, "stale": 0.25, "past_close_date": 0.25, "duplicates": 0.15}
NEEDS = {"stale": ("last_activity_date",), "past_close_date": ("close_date",), "duplicates": ("company",)}


def _company_key(name: str) -> str:
    n = name.lower()
    n = re.sub(r"\b(pvt|private|ltd|limited|llp|llc|inc|corp|co|gmbh|pte|plc|the)\b", " ", n)
    return re.sub(r"[^a-z0-9]+", "", n)


def audit(deals: list[Deal], as_of: date, founders: list[str] | None = None, stale_days: int = 14,
          available: set[str] | None = None, source_patterns: list[str] | None = None,
          notes: list[str] | None = None) -> dict:
    founders = founders or []
    available = set(FIELDS) if available is None else set(available)
    open_ = [d for d in deals if d.is_open]
    required = [f for f in REQUIRED if f in available]
    not_in_export = [f for f in REQUIRED if f not in available]
    checks = {"missing_fields": bool(required)}
    for k, need in NEEDS.items():
        checks[k] = all(f in available for f in need)

    missing = []
    for d in open_:
        gaps = [LABELS[f] for f in required
                if (getattr(d, f) in (None, "")) or (f == "amount" and (d.amount or 0) <= 0)]
        if gaps:
            missing.append({"deal_id": d.deal_id, "deal_name": d.deal_name, "owner": d.owner,
                            "amount": d.amount, "missing": gaps})
    stale = []
    if checks["stale"]:
        for d in open_:
            age = None if d.last_activity_date is None else (as_of - d.last_activity_date).days
            if age is None or age > stale_days:
                stale.append({"deal_id": d.deal_id, "deal_name": d.deal_name, "owner": d.owner,
                              "amount": d.amount, "days_since_activity": age})
    overdue = []
    if checks["past_close_date"]:
        overdue = [{"deal_id": d.deal_id, "deal_name": d.deal_name, "owner": d.owner, "amount": d.amount,
                    "close_date": d.close_date.isoformat(), "days_overdue": (as_of - d.close_date).days}
                   for d in open_ if d.close_date and d.close_date < as_of]

    groups = defaultdict(list)
    if checks["duplicates"]:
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
    used = {k: w for k, w in WEIGHTS.items() if checks[k]}
    total_w = sum(used.values())
    hygiene = (round(100 * (1 - sum(w * affected[k] for k, w in used.items()) / total_w))
               if open_ and total_w else None)

    open_value = sum(d.amount or 0 for d in open_)
    founder_value = sum(d.amount or 0 for d in open_ if is_founder(d.owner, founders))
    sourced_value = sum(d.amount or 0 for d in open_ if is_founder_sourced(d.source, source_patterns))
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
        "checks_run": checks,
        "not_in_export": [LABELS[f] for f in not_in_export]
                         + [LABELS[NEEDS[k][0]] for k in NEEDS if not checks[k]],
        "affected_share": affected,
        "missing_fields": missing,
        "stale": stale,
        "past_close_date": overdue,
        "duplicate_companies": dup_groups,
        "duplicate_emails": dup_emails,
        "founder_share_open_value": (founder_value / open_value) if open_value and founders else None,
        "founder_sourced_share_open_value": (sourced_value / open_value)
                                            if open_value and "source" in available else None,
        "by_owner": dict(sorted(by_owner.items(), key=lambda kv: -kv[1]["value"])),
        "stale_days": stale_days,
        "notes": list(notes or []),
    }


def render(r: dict, currency: str = "", indian: bool = False, limit: int = 10) -> str:
    m = lambda v: money(v, currency, indian)
    L = [f"# CRM hygiene audit ({r['as_of']})", ""]
    L += [f"> {n}" for n in r.get("notes", [])]
    if r.get("notes"):
        L.append("")
    if r["hygiene_score"] is None:
        return "\n".join(L + ["No open deals found."]) + "\n"
    L.append(f"Hygiene score: **{r['hygiene_score']}/100** across {r['open_deals']} open deals worth "
             f"{m(r['open_value'])}.")
    if r["founder_share_open_value"] is not None:
        L.append(f"The founder owns {pct(r['founder_share_open_value'])} of open pipeline value.")
    if r.get("founder_sourced_share_open_value") is not None:
        L.append(f"{pct(r['founder_sourced_share_open_value'])} of open pipeline value came from the "
                 "founder's network.")
    a, c = r["affected_share"], r["checks_run"]
    skip = "not in export, left out of the score"
    dups = len(r["duplicate_companies"])
    L += ["", table(["Check", "Open deals affected"], [
        ["Missing " + ", ".join(x for x in ("owner", "amount", "close date", "next step")
                                if x not in r["not_in_export"]),
         f"{len(r['missing_fields'])} ({pct(a['missing_fields'])})" if c["missing_fields"] else skip],
        [f"No activity in {r['stale_days']}+ days",
         f"{len(r['stale'])} ({pct(a['stale'])})" if c["stale"] else skip],
        ["Close date already passed",
         f"{len(r['past_close_date'])} ({pct(a['past_close_date'])})" if c["past_close_date"] else skip],
        ["Same company on more than one open deal",
         f"{dups} {'company' if dups == 1 else 'companies'} ({pct(a['duplicates'])})" if c["duplicates"] else skip],
    ])]
    if r["not_in_export"]:
        L += ["", "Not in this export: " + ", ".join(dict.fromkeys(r["not_in_export"]))
              + ". Add these columns to the export to run every check."]
    L += ["", "## By owner", "", table(["Owner", "Open deals", "Value", "Deals with issues"], [
        [o, v["deals"], m(v["value"]), v["issues"]] for o, v in r["by_owner"].items()])]
    if r["missing_fields"]:
        L += ["", "## Missing fields", ""]
        L += [f"- {x['deal_name']} ({x['owner'] or 'no owner'}): {', '.join(x['missing'])}"
              for x in r["missing_fields"][:limit]]
        if len(r["missing_fields"]) > limit:
            L.append(f"- and {len(r['missing_fields']) - limit} more (use --json for all)")
    if r["stale"]:
        L += ["", f"## No activity in {r['stale_days']}+ days", ""]
        rows = sorted(r["stale"], key=lambda s: -(s["days_since_activity"] if s["days_since_activity"] is not None
                                                  else 10**6))
        L += [f"- {s['deal_name']} ({s['owner']}): {m(s['amount'])}, "
              + ("no activity logged" if s["days_since_activity"] is None
                 else f"last activity {s['days_since_activity']} days ago")
              for s in rows[:limit]]
        if len(rows) > limit:
            L.append(f"- and {len(rows) - limit} more (use --json for all)")
    if r["past_close_date"]:
        L += ["", "## Close date passed", ""]
        L += [f"- {o['deal_name']} ({o['owner']}): {o['days_overdue']} days past {o['close_date']}"
              for o in sorted(r["past_close_date"], key=lambda o: -o["days_overdue"])[:limit]]
        if len(r["past_close_date"]) > limit:
            L.append(f"- and {len(r['past_close_date']) - limit} more (use --json for all)")
    if r["duplicate_companies"] or r["duplicate_emails"]:
        L += ["", "## Possible duplicates", ""]
        L += [f"- {g['company']}: deals {', '.join(g['deal_ids'])}" for g in r["duplicate_companies"][:limit]]
        L += [f"- Contact {g['email']} appears on deals {', '.join(g['deal_ids'])}"
              for g in r["duplicate_emails"][:limit]]
    return "\n".join(L) + "\n"
