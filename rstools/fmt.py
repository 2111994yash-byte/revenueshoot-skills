"""Small formatting helpers shared by the reports."""
from __future__ import annotations


def money(value: float | None, currency: str = "", indian: bool = False) -> str:
    if value is None:
        return "n/a"
    neg = value < 0
    n = int(round(abs(value)))
    if indian:
        s = str(n)
        if len(s) > 3:
            head, tail = s[:-3], s[-3:]
            groups = []
            while len(head) > 2:
                groups.insert(0, head[-2:])
                head = head[:-2]
            if head:
                groups.insert(0, head)
            s = ",".join(groups) + "," + tail
    else:
        s = f"{n:,}"
    return f"{'-' if neg else ''}{currency}{s}"


def pct(x: float | None, digits: int = 0) -> str:
    return "n/a" if x is None else f"{x * 100:.{digits}f}%"


def table(headers: list[str], rows: list[list[object]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(" --- " for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)
