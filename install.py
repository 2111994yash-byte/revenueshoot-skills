#!/usr/bin/env python3
"""Install the RevenueShoot skills into an agent's skills folder.

Copies each chosen skill and bundles the rstools package inside it, so the
skill's scripts run without pip. Safe to re-run: existing skills are left alone
unless you pass --force.

    python3 install.py --list
    python3 install.py --all                      # ~/.claude/skills
    python3 install.py crm-hygiene-audit --project # ./.claude/skills
    python3 install.py --all --dest ~/.codex/skills
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS = ROOT / "skills"


def available() -> list[str]:
    return sorted(p.parent.name for p in SKILLS.glob("*/SKILL.md"))


def install(names: list[str], dest: Path, force: bool = False, dry_run: bool = False, out=print) -> list[str]:
    done = []
    for name in names:
        src = SKILLS / name
        target = dest / name
        if target.exists() and not force:
            out(f"skip  {name} (already installed, use --force to replace)")
            continue
        out(f"{'would install' if dry_run else 'install'}  {name} -> {target}")
        if dry_run:
            continue
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(src, target, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(ROOT / "rstools", target / "scripts" / "rstools",
                        ignore=shutil.ignore_patterns("__pycache__"))
        done.append(name)
    return done


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("skills", nargs="*", help="skill names to install")
    ap.add_argument("--all", action="store_true", help="install every skill")
    ap.add_argument("--list", action="store_true", help="list skills and exit")
    ap.add_argument("--project", action="store_true", help="install into ./.claude/skills")
    ap.add_argument("--dest", help="install into this folder instead")
    ap.add_argument("--force", action="store_true", help="replace skills that are already installed")
    ap.add_argument("--dry-run", action="store_true", help="show what would happen")
    a = ap.parse_args(argv)
    names = available()
    if a.list or (not a.all and not a.skills):
        print("Skills:\n" + "\n".join(f"  {n}" for n in names))
        if not a.list:
            print("\nPick skills by name or pass --all.")
        return 0
    unknown = [s for s in a.skills if s not in names]
    if unknown:
        print(f"Unknown skill(s): {', '.join(unknown)}", file=sys.stderr)
        return 1
    if a.dest:
        dest = Path(a.dest).expanduser()
    elif a.project:
        dest = Path.cwd() / ".claude" / "skills"
    else:
        dest = Path.home() / ".claude" / "skills"
    if not a.dry_run:
        dest.mkdir(parents=True, exist_ok=True)
    install(names if a.all else a.skills, dest, a.force, a.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
