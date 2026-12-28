"""Load a CRM deal export (HubSpot, Zoho, Pipedrive or plain CSV) into one shape.

Column names differ between CRMs and between export settings, so matching is
done by a list of aliases per field, case and punctuation insensitive. Any
field can be pinned with an explicit mapping, e.g. {"owner": "Deal Owner"}.
"""
from __future__ import annotations

import csv
import io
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


UNITS = {
    "k": 1e3, "thousand": 1e3,
    "l": 1e5, "lac": 1e5, "lacs": 1e5, "lakh": 1e5, "lakhs": 1e5,
    "cr": 1e7, "crs": 1e7, "crore": 1e7, "crores": 1e7,
    "m": 1e6, "mn": 1e6, "mm": 1e6, "million": 1e6,
    "b": 1e9, "bn": 1e9, "billion": 1e9,
}
CURRENCY = re.compile(r"((?<![a-z])(?:rs|inr|usd|eur|gbp|sgd|aed|aud|myr|idr)(?![a-z])\.?|\$|₹|€|£)", re.I)


def parse_amount_detail(value: str) -> tuple[float | None, str | None]:
    """Return (amount, note). note is None, "unit" (a unit like 5L was applied)
    or "unreadable" (text that is not a number, returned as None)."""
    value = (value or "").strip()
    if not value:
        return None, None
    neg = value.startswith("-") or (value.startswith("(") and value.endswith(")"))
    text = CURRENCY.sub(" ", value.lower()).strip(" ()-")
    m = re.fullmatch(r"([0-9][0-9,]*(?:\.[0-9]+)?|[0-9][0-9.]*)\s*([a-z]+)?\.?", text)
    if not m:
        return None, "unreadable"
    number, unit = m.group(1), m.group(2)
    digits = number.replace(",", "")
    if digits.count(".") > 1:  # e.g. "1.200.000" used as thousands separator
        digits = digits.replace(".", "")
    try:
        num = float(digits)
    except ValueError:
        return None, "unreadable"
    note = None
    if unit:
        if unit not in UNITS:
            return None, "unreadable"
        num *= UNITS[unit]
        note = "unit"
    return (-num if neg else num), note


def parse_amount(value: str) -> float | None:
    return parse_amount_detail(value)[0]


def classify_status(stage: str, status: str) -> str:
    text = f"{status} {stage}".lower()
    if re.search(r"\blost\b|closed lost|disqualified|dead", text):
        return "lost"
    if re.search(r"\bwon\b|closed won|(?<!not )\bsigned\b", text):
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


@dataclass
class Export:
    """A loaded deal export: the deals, which columns were matched, and notes."""
    deals: list
    columns: dict
    warnings: list

    def has(self, fld: str) -> bool:
        return fld in self.columns

    def __iter__(self):  # allows: deals, cols = load_deals(...)
        return iter((self.deals, self.columns))


ENCODINGS = ("utf-8-sig", "cp1252", "latin-1")


def _read_text(path: str, encoding: str | None) -> tuple[str, str]:
    raw = open(path, "rb").read()
    for enc in ((encoding,) if encoding else ENCODINGS):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise ValueError(f"could not read {path} as text; try --encoding")


def _delimiter(text: str) -> str:
    first = text.splitlines()[0] if text else ""
    counts = {d: first.count(d) for d in (",", ";", "\t", "|")}
    best = max(counts, key=counts.get)
    return best if counts[best] else ","


def load_deals(path: str, mapping: dict[str, str] | None = None, dayfirst: bool = True,
               encoding: str | None = None) -> Export:
    text, used = _read_text(path, encoding)
    warnings = []
    if used not in ("utf-8-sig", encoding):
        warnings.append(f"File is not UTF-8; read it as {used}. Check accented names look right.")
    delim = _delimiter(text)
    if delim != ",":
        warnings.append(f"Columns are separated by {'tab' if delim == chr(9) else repr(delim)}.")
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delim)
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")
    cols = resolve_columns(reader.fieldnames, mapping)
    missing = [f for f in ("deal_name", "owner", "stage") if f not in cols]
    if missing:
        raise ValueError(
            "could not find column(s) for: " + ", ".join(missing)
            + ". Use --map field=Column to point at them. Header was: " + ", ".join(reader.fieldnames))
    deals, unit_rows, bad_amounts = [], 0, []
    for i, row in enumerate(reader, start=2):
        get = lambda f: (row.get(cols[f]) or "").strip() if f in cols else ""
        amount, note = parse_amount_detail(get("amount"))
        if note == "unit":
            unit_rows += 1
        elif note == "unreadable":
            bad_amounts.append(f"row {i}: {get('amount')!r}")
        d = Deal(
            deal_id=get("deal_id") or str(i - 1),
            deal_name=get("deal_name"),
            company=get("company"),
            contact_email=get("contact_email").lower(),
            owner=get("owner"),
            stage=get("stage"),
            amount=amount,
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
    if unit_rows:
        warnings.append(f"{unit_rows} amounts used units like L, Cr, K or M and were converted to full numbers.")
    if bad_amounts:
        warnings.append(f"{len(bad_amounts)} amounts could not be read and count as missing: "
                        + ", ".join(bad_amounts[:5]) + (" ..." if len(bad_amounts) > 5 else ""))
    return Export(deals, cols, warnings)


def parse_mapping(items: list[str] | None) -> dict[str, str]:
    mapping = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"--map expects field=Column, got '{item}'")
        k, v = item.split("=", 1)
        mapping[k.strip()] = v.strip()
    return mapping


def owner_counts(deals) -> list[tuple[str, int]]:
    counts: dict[str, int] = {}
    for d in deals:
        if d.owner:
            counts[d.owner] = counts.get(d.owner, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


def resolve_founders(deals, founders: Iterable[str]) -> tuple[list[str], list[str]]:
    """Match --founder names to owner names in the export.

    An exact match (ignoring case and spacing) wins. A name that matches the
    words of exactly one owner, like "Aarav" for "Aarav Mehta", is accepted with
    a note. Anything else gets a warning that lists the owners found.
    """
    owners = owner_counts(deals)
    listing = ", ".join(f"{o} ({n} deal{'' if n == 1 else 's'})" for o, n in owners[:10]) or "none"
    founders = [f for f in founders if f and f.strip()]
    if not founders:
        return [], ["No --founder given, so founder and team numbers are not split. "
                    f"Owners in this export: {listing}."]
    resolved, notes = [], []
    by_norm = {_norm(o): o for o, _ in owners}
    for f in founders:
        if _norm(f) in by_norm:
            resolved.append(by_norm[_norm(f)])
            continue
        words = set(_norm(f).split())
        hits = [o for o, _ in owners if words and words <= set(_norm(o).split())]
        if len(hits) == 1:
            resolved.append(hits[0])
            notes.append(f"Matched --founder \"{f}\" to owner \"{hits[0]}\".")
        else:
            notes.append(f"--founder \"{f}\" matches {'no' if not hits else 'more than one'} owner. "
                         f"Owners in this export: {listing}.")
    return resolved, notes


def is_founder_sourced(source: str, patterns: Iterable[str] | None = None) -> bool:
    s = _norm(source)
    pats = [_norm(p) for p in (patterns or ["founder"]) if p]
    return bool(s) and any(p and p in s for p in pats)


def is_founder(owner: str, founders: Iterable[str]) -> bool:
    o = _norm(owner)
    return bool(o) and any(o == _norm(f) for f in founders if f)
