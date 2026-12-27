"""Load a CRM deal export (HubSpot, Zoho, Pipedrive or plain CSV) into one shape.

Column names differ between CRMs and between export settings, so matching is
done by a list of aliases per field, case and punctuation insensitive. Any
field can be pinned with an explicit mapping, e.g. {"owner": "Deal Owner"}.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Iterable

FIELDS = (
    "deal_id", "deal_name", "company", "contact_email", "owner", "stage",
    "status", "amount", "created_date", "close_date", "last_activity_date",
    "next_step", "source",
)

# Best-effort aliases seen in common exports. Override with --map when a
# column is named differently in your account.
ALIASES = {
    "deal_id": ["deal id", "record id", "id", "deal - id", "deal_id"],
    "deal_name": ["deal name", "deal - title", "title", "opportunity name", "name", "deal_name"],
    "company": ["company", "account name", "associated company", "deal - organization",
                "organization", "organisation", "company name", "account"],
    "contact_email": ["contact email", "email", "person - email", "primary contact email", "contact_email"],
    "owner": ["deal owner", "owner", "deal - owner", "opportunity owner", "assigned to", "sales rep"],
    "stage": ["deal stage", "stage", "deal - stage", "pipeline stage"],
    "status": ["status", "deal - status", "deal status", "won/lost", "outcome"],
    "amount": ["amount", "deal - value", "value", "deal value", "deal amount", "expected revenue"],
    "created_date": ["create date", "created date", "deal - deal created", "created time",
                     "created", "created at", "created_date"],
    "close_date": ["close date", "closing date", "deal - expected close date", "expected close date",
                   "deal - won time", "closed date", "close_date"],
    "last_activity_date": ["last activity date", "last activity time", "deal - last activity date",
                           "last activity", "last contacted", "last_activity_date"],
    "next_step": ["next step", "next steps", "deal - next activity subject", "next activity", "next_step"],
    "source": ["source", "lead source", "deal - source", "original source", "channel"],
}

DATE_FORMATS_ISO = ("%Y-%m-%d", "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S",
                    "%Y-%m-%dT%H:%M:%SZ", "%Y/%m/%d")
DATE_FORMATS_DAYFIRST = ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%Y %H:%M", "%d-%b-%Y", "%d %b %Y")
DATE_FORMATS_MONTHFIRST = ("%m/%d/%Y", "%m-%d-%Y", "%m/%d/%Y %H:%M", "%b %d, %Y", "%b %d %Y")


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


@dataclass
class Deal:
    deal_id: str = ""
    deal_name: str = ""
    company: str = ""
    contact_email: str = ""
    owner: str = ""
    stage: str = ""
    status: str = "open"  # open | won | lost
    amount: float | None = None
    created_date: date | None = None
    close_date: date | None = None
    last_activity_date: date | None = None
    next_step: str = ""
    source: str = ""
    row: int = 0
    raw: dict = field(default_factory=dict, repr=False)

    @property
    def is_open(self) -> bool:
        return self.status == "open"


def parse_date(value: str, dayfirst: bool = True) -> date | None:
    value = (value or "").strip()
    if not value:
        return None
    # Cut fractional seconds and timezone suffixes such as "+05:30" or ".000Z".
    value = re.sub(r"\.\d+", "", value)
    value = re.sub(r"([+-]\d{2}:?\d{2}|Z)$", "", value) if "T" in value or ":" in value else value
    order = DATE_FORMATS_ISO + (DATE_FORMATS_DAYFIRST + DATE_FORMATS_MONTHFIRST if dayfirst
                                else DATE_FORMATS_MONTHFIRST + DATE_FORMATS_DAYFIRST)
    for fmt in order:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def parse_amount(value: str) -> float | None:
    value = (value or "").strip()
    if not value:
        return None
    neg = value.startswith("-") or (value.startswith("(") and value.endswith(")"))
    cleaned = re.sub(r"[^0-9.]", "", value)
    if cleaned.count(".") > 1:  # e.g. "1.200.000" used as thousands separator
        cleaned = cleaned.replace(".", "")
    if not cleaned:
        return None
    try:
        num = float(cleaned)
    except ValueError:
        return None
    return -num if neg else num


def classify_status(stage: str, status: str) -> str:
    text = f"{status} {stage}".lower()
    if re.search(r"\blost\b|closed lost|disqualified|dead", text):
        return "lost"
    if re.search(r"\bwon\b|closed won|signed", text):
        return "won"
    return "open"


def resolve_columns(header: Iterable[str], mapping: dict[str, str] | None = None) -> dict[str, str]:
    """Return {field: column_name} for every field that could be matched."""
    header = list(header)
    by_norm = {_norm(h): h for h in header}
    resolved: dict[str, str] = {}
    for fld, col in (mapping or {}).items():
        if fld not in FIELDS:
            raise ValueError(f"unknown field '{fld}'. Known fields: {', '.join(FIELDS)}")
        if col not in header:
            raise ValueError(f"column '{col}' not found in CSV header")
        resolved[fld] = col
    taken = set(resolved.values())
    for fld in FIELDS:
        if fld in resolved:
            continue
        for alias in ALIASES[fld]:
            col = by_norm.get(_norm(alias))
            if col and col not in taken:
                resolved[fld] = col
                taken.add(col)
                break
    return resolved


def load_deals(path: str, mapping: dict[str, str] | None = None, dayfirst: bool = True,
               encoding: str = "utf-8-sig") -> tuple[list[Deal], dict[str, str]]:
    with open(path, newline="", encoding=encoding) as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError("CSV has no header row")
        cols = resolve_columns(reader.fieldnames, mapping)
        missing = [f for f in ("deal_name", "owner", "stage") if f not in cols]
        if missing:
            raise ValueError(
                "could not find column(s) for: " + ", ".join(missing)
                + ". Use --map field=Column to point at them. Header was: " + ", ".join(reader.fieldnames))
        deals = []
        for i, row in enumerate(reader, start=2):
            get = lambda f: (row.get(cols[f]) or "").strip() if f in cols else ""
            d = Deal(
                deal_id=get("deal_id") or str(i - 1),
                deal_name=get("deal_name"),
                company=get("company"),
                contact_email=get("contact_email").lower(),
                owner=get("owner"),
                stage=get("stage"),
                amount=parse_amount(get("amount")),
                created_date=parse_date(get("created_date"), dayfirst),
                close_date=parse_date(get("close_date"), dayfirst),
                last_activity_date=parse_date(get("last_activity_date"), dayfirst),
                next_step=get("next_step"),
                source=get("source"),
                row=i,
                raw=dict(row),
            )
            d.status = classify_status(d.stage, get("status"))
            deals.append(d)
    return deals, cols


def parse_mapping(items: list[str] | None) -> dict[str, str]:
    mapping = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"--map expects field=Column, got '{item}'")
        k, v = item.split("=", 1)
        mapping[k.strip()] = v.strip()
    return mapping


def is_founder(owner: str, founders: Iterable[str]) -> bool:
    o = _norm(owner)
    return bool(o) and any(o == _norm(f) for f in founders if f)
