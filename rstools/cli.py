"""Command line entry point: `rs <command>` or `python -m rstools <command>`."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import __version__, catalog, crm_audit, independence_score, pipeline_math, ramp, router, weekly_review
from .csvio import load_deals, parse_mapping, resolve_founders
from .fmt import table


def _as_of(s: str | None) -> date:
    return date.fromisoformat(s) if s else date.today()


def _out_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--currency", default="", help="symbol to print before amounts, e.g. '₹' or '$'")
    p.add_argument("--indian", action="store_true", help="group digits as lakh and crore (12,34,567)")
    p.add_argument("--json", action="store_true", help="print JSON instead of Markdown")


def _crm_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--founder", action="append", default=[], metavar="NAME",
                   help="owner name the founder uses in the CRM (repeat for co-founders)")
    p.add_argument("--founder-source", action="append", default=[], metavar="TEXT",
                   help="source values that mean the founder's network (default: any source containing 'founder')")
    p.add_argument("--map", action="append", default=[], metavar="FIELD=COLUMN",
                   help="point a field at a column, e.g. --map owner='Deal Owner'")
    p.add_argument("--as-of", help="report date, YYYY-MM-DD (default: today)")
    p.add_argument("--monthfirst", action="store_true", help="read 03/04/2026 as 4 March (US style)")
    p.add_argument("--encoding", help="file encoding if not UTF-8 or Windows-1252, e.g. latin-1")


def _csv_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("csv", help="deal export from your CRM (CSV)")
    _crm_args(p)
    _out_args(p)


def _load(args, path: str | None = None):
    """Load the export, match founder names, and collect notes for the report."""
    exp = load_deals(path or args.csv, parse_mapping(args.map), dayfirst=not args.monthfirst,
                     encoding=args.encoding)
    founders, founder_notes = resolve_founders(exp.deals, args.founder)
    notes = exp.warnings + founder_notes
    return exp, founders, notes


def _emit(args, result: dict, render) -> None:
    if args.json:
        print(json.dumps(result, indent=2, default=str))
    else:
        print(render(result, args.currency, args.indian), end="")


def cmd_score(args) -> int:
    if args.template:
        print(independence_score.template())
        return 0
    if args.answers:
        answers = json.loads(Path(args.answers).read_text(encoding="utf-8"))
    elif args.interactive:
        answers = independence_score.ask_interactive()
    else:
        print("Give --answers answers.json, --interactive, or --template to start.", file=sys.stderr)
        return 2
    evidence, notes = None, []
    if args.csv:
        exp, founders, notes = _load(args, args.csv)
        evidence = independence_score.crm_evidence(exp.deals, founders, _as_of(args.as_of),
                                                   has_source=exp.has("source"),
                                                   source_patterns=args.founder_source or None)
    result = independence_score.score(answers, evidence)
    result["notes"] = notes
    _emit(args, result, independence_score.render)
    return 0


def cmd_crm_audit(args) -> int:
    exp, founders, notes = _load(args)
    r = crm_audit.audit(exp.deals, _as_of(args.as_of), founders, args.stale_days, set(exp.columns),
                        args.founder_source or None, notes)
    _emit(args, r, crm_audit.render)
    return 0


def cmd_pipeline(args) -> int:
    exp, founders, notes = _load(args)
    r = pipeline_math.split(exp.deals, founders, _as_of(args.as_of), args.window_days, args.target,
                            exp.has("source"), args.founder_source or None, notes)
    _emit(args, r, pipeline_math.render)
    return 0


def cmd_ramp(args) -> int:
    custom = [float(x) / 100 for x in args.curve.split(",")] if args.curve else None
    p = ramp.plan(args.quota, args.ramp_months, args.win_rate, args.avg_deal, args.months, args.start,
                  custom, args.ote, args.role, args.cycle_days)
    _emit(args, p, ramp.render)
    return 0


def cmd_weekly(args) -> int:
    exp, founders, notes = _load(args)
    r = weekly_review.review(exp.deals, _as_of(args.as_of), founders, args.stale_days, set(exp.columns), notes)
    _emit(args, r, weekly_review.render)
    return 0


def cmd_models(args) -> int:
    cfg = router.load_models()
    print(f"Model routing snapshot {cfg['snapshot_date']}, per run = "
          f"{cfg['assumed_tokens']['input']:,} input + {cfg['assumed_tokens']['output']:,} output tokens, "
          f"cap ${cfg['default_cap_usd']}\n")
    print(table(["Mode", "Model", "$ per M in / out", "Per run", "Why"], router.table_rows(cfg)))
    return 0


def cmd_explain(args) -> int:
    report = router.redact(Path(args.report).read_text(encoding="utf-8"))
    if args.dry_run:
        for m, c in router.chain(args.mode, args.cap):
            print(f"{m}\t${c:.4f}")
        return 0
    print("Sending the report to OpenRouter with email addresses removed. "
          "Deal names, owner names and amounts are sent.", file=sys.stderr)
    out = router.complete(router.EXPLAIN_PROMPT.format(report=report), args.mode, args.cap)
    print(out["text"])
    print(f"\n(model: {out['model']}, estimated cost ${out['estimated_cost_usd']:.4f})", file=sys.stderr)
    return 0


def cmd_catalog(args) -> int:
    root = Path(args.root)
    stale = catalog.sync(root, check=args.check)
    if args.check and stale:
        print("Out of date: " + ", ".join(stale) + ". Run: rs catalog", file=sys.stderr)
        return 1
    print("catalog.json and README table are up to date" if not stale else "Updated: " + ", ".join(stale))
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="rs", description="RevenueShoot founder-to-team sales kit")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("independence-score", aliases=["founder-score"],
                       help="score 0-100 how well sales run without the founder")
    p.add_argument("--answers", help="JSON file with the ten answers (0-3 or a-d)")
    p.add_argument("--interactive", action="store_true", help="answer the ten questions in the terminal")
    p.add_argument("--template", action="store_true", help="print an answers.json template")
    p.add_argument("--csv", help="optional CRM export to check the answers against")
    _crm_args(p)
    _out_args(p)
    p.set_defaults(func=cmd_score)

    p = sub.add_parser("crm-audit", help="find gaps, stale deals and duplicates in a deal export")
    _csv_args(p)
    p.add_argument("--stale-days", type=int, default=14)
    p.set_defaults(func=cmd_crm_audit)

    p = sub.add_parser("pipeline", help="win rate, cycle, velocity and coverage, founder vs team")
    _csv_args(p)
    p.add_argument("--window-days", type=int, default=365)
    p.add_argument("--target", type=float, help="pipeline target for coverage, e.g. next quarter's number")
    p.set_defaults(func=cmd_pipeline)

    p = sub.add_parser("ramp", help="monthly ramp targets and pipeline needed for a new hire")
    p.add_argument("--quota", type=float, required=True, help="full annual quota")
    p.add_argument("--ramp-months", type=int, default=3)
    p.add_argument("--curve", help="custom ramp percentages, e.g. 20,40,70")
    p.add_argument("--win-rate", type=float, default=0.2, help="as a fraction, e.g. 0.2")
    p.add_argument("--avg-deal", type=float)
    p.add_argument("--cycle-days", type=int, default=0, help="typical sales cycle, to show when pipeline must exist")
    p.add_argument("--months", type=int, default=12)
    p.add_argument("--start", help="first month, YYYY-MM")
    p.add_argument("--ote", type=float, help="on-target earnings, to show quota-to-OTE")
    p.add_argument("--role", default="AE")
    _out_args(p)
    p.set_defaults(func=cmd_ramp)

    p = sub.add_parser("weekly-review", help="one-page weekly review on five numbers")
    _csv_args(p)
    p.add_argument("--stale-days", type=int, default=14)
    p.set_defaults(func=cmd_weekly)

    p = sub.add_parser("models", help="show the model routing table")
    p.set_defaults(func=cmd_models)

    p = sub.add_parser("explain", help="plain-language notes on a JSON report via OpenRouter (sends the report)")
    p.add_argument("report", help="JSON file written with --json")
    p.add_argument("--mode", default="balanced", choices=router.ORDER)
    p.add_argument("--cap", type=float, help="max estimated cost per run in USD")
    p.add_argument("--dry-run", action="store_true", help="show which models would be tried, call nothing")
    p.set_defaults(func=cmd_explain)

    p = sub.add_parser("catalog", help="rebuild catalog.json and the README skills table")
    p.add_argument("--root", default=".")
    p.add_argument("--check", action="store_true")
    p.set_defaults(func=cmd_catalog)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
