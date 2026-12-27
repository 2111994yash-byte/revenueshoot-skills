"""Build catalog.json and the README skills table from each SKILL.md.

The catalog is what revenueshoot.com (or anyone) can read to list the skills.
`rs catalog --check` fails when catalog.json or the README table is stale,
which keeps the website, README and skills in step.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

START, END = "<!-- catalog:start -->", "<!-- catalog:end -->"


def parse_frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError("SKILL.md must start with --- frontmatter ---")
    data: dict = {}
    current = None
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        if line.startswith("  ") and current is not None:
            k, _, v = line.strip().partition(":")
            data[current][k.strip()] = _val(v)
            continue
        k, _, v = line.partition(":")
        k, v = k.strip(), v.strip()
        if v == "":
            data[k] = {}
            current = k
        else:
            data[k] = _val(v)
            current = None
    return data


def _val(v: str):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v.lower() in ("true", "false"):
        return v.lower() == "true"
    return v


def build(root: Path) -> list[dict]:
    items = []
    for p in sorted((root / "skills").glob("*/SKILL.md")):
        fm = parse_frontmatter(p.read_text(encoding="utf-8"))
        if fm.get("name") != p.parent.name:
            raise ValueError(f"{p}: name '{fm.get('name')}' must match folder '{p.parent.name}'")
        meta = fm.get("metadata", {})
        items.append({
            "name": fm["name"],
            "title": meta.get("title", fm["name"]),
            "job": meta.get("job", ""),
            "description": fm.get("description", ""),
            "command": meta.get("command", ""),
            "needs_model": bool(meta.get("needs_model", False)),
            "tested": bool(meta.get("tested", False)),
            "path": f"skills/{fm['name']}",
            "order": int(meta.get("order", 99)),
        })
    items.sort(key=lambda i: (i["order"], i["name"]))
    return items


def readme_table(items: list[dict]) -> str:
    rows = ["| Job | Skill | What it does | Runs offline |", "| --- | --- | --- | --- |"]
    for i in items:
        what = i["description"].split(". Use when")[0].rstrip(".")
        rows.append(f"| {i['job']} | [{i['title']}]({i['path']}/SKILL.md) | {what}. | "
                    f"{'Yes' if not i['needs_model'] else 'No'} |")
    return "\n".join(rows)


def sync(root: Path, check: bool = False) -> list[str]:
    """Write catalog.json and the README table. Return a list of stale files."""
    items = build(root)
    catalog = json.dumps({"name": "revenueshoot-skills", "skills": items}, indent=2) + "\n"
    stale = []
    cat_path = root / "catalog.json"
    if not cat_path.exists() or cat_path.read_text(encoding="utf-8") != catalog:
        stale.append("catalog.json")
        if not check:
            cat_path.write_text(catalog, encoding="utf-8")
    readme = root / "README.md"
    text = readme.read_text(encoding="utf-8")
    if START not in text or END not in text:
        raise ValueError("README.md needs catalog markers")
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), START + "\n" + readme_table(items) + "\n" + END,
                 text, flags=re.S)
    if new != text:
        stale.append("README.md")
        if not check:
            readme.write_text(new, encoding="utf-8")
    return stale
