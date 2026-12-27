# RevenueShoot Sales Kit

Skills and offline tools for B2B founders who still close most deals themselves and want a team that sells without them.

Most sales skill packs help an agent write copy. This one measures how well your sales run without the founder, and gives you the numbers to change that. Every number comes from tested Python that runs on a CSV export from your CRM, with no API key. Nothing leaves your machine unless you choose to run `rs explain`.

Want a person to read your numbers? [RevenueShoot](https://revenueshoot.com) offers a free sales check-up with a written read.

[![tests](https://github.com/2111994yash-byte/revenueshoot-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/2111994yash-byte/revenueshoot-skills/actions/workflows/ci.yml)
![license](https://img.shields.io/badge/license-MIT-blue)
![python](https://img.shields.io/badge/python-3.10%2B-blue)

## Try it in 60 seconds

```bash
git clone https://github.com/2111994yash-byte/revenueshoot-skills
cd revenueshoot-skills
python3 -m rstools crm-audit data/sample/deals.csv --founder "Aarav Mehta" --indian --currency "₹"
python3 -m rstools independence-score --answers data/sample/founder-answers.json \
  --csv data/sample/deals.csv --founder "Aarav Mehta"
```

The sample is a made-up company with 90 deals in lakh and crore, shaped like a HubSpot export. Drop `--indian --currency "₹"` for plain digits, or use `--currency '$'`.

## What you get

Real output from the sample data, regenerated on every change (dated 27 Dec 2026 so it stays the same).

**Sales independence score.** 0 means the founder does all the selling, 100 means the team sells without them.

<!-- example:independence-score:start -->
```text
$ rs independence-score --answers data/sample/founder-answers.json --csv data/sample/deals.csv --founder "Aarav Mehta" --as-of 2026-12-27

# Sales independence score: 37/100 (Founder-run)

0 means the founder does all the selling; 100 means the team sells without the founder.

- Selling written down: 22/100
- Pipeline that runs without you: 42/100
- People who sell without you: 44/100

## Three biggest gaps

1. **Who can approve price and discounts?** Now: Only the founder, case by case. Next: Write discount bands with approval limits so pricing stops waiting on the founder.
2. **Who starts most new sales conversations?** Now: Mostly the founder, a few come from the team or marketing. Next: Build one outbound or inbound channel that a salesperson runs end to end.
3. **Who decides whether a lead is worth chasing?** Now: The team decides but the founder re-checks most leads. Next: Write the ICP and three disqualifiers so anyone can say no to a bad lead.

## What the CRM shows

- Won deals in the last 180 days: 6, founder-owned share of value: 36%
- Open deals: 30, founder-owned share of value: 31%
- Open pipeline value from the founder's network: 33%
```
<!-- example:independence-score:end -->

**CRM hygiene audit**

<!-- example:crm-audit:start -->
```text
$ rs crm-audit data/sample/deals.csv --founder "Aarav Mehta" --as-of 2026-12-27 --indian --currency "₹"

# CRM hygiene audit (2026-12-27)

Hygiene score: **63/100** across 30 open deals worth ₹2,83,00,000.
The founder owns 31% of open pipeline value.
33% of open pipeline value came from the founder's network.

| Check | Open deals affected |
| --- | --- |
| Missing owner, amount, close date, next step | 12 (40%) |
| No activity in 14+ days | 16 (53%) |
| Close date already passed | 10 (33%) |
| Same company on more than one open deal | 1 company (7%) |

## By owner

| Owner | Open deals | Value | Deals with issues |
| --- | --- | --- | --- |
| Neha Singh | 10 | ₹1,32,00,000 | 8 |
| Aarav Mehta | 13 | ₹89,00,000 | 7 |
| Daniel Cruz | 7 | ₹62,00,000 | 7 |

## Missing fields

- Maple Energy - annual plan (Neha Singh): next step
- Silver Pharma - annual plan (Neha Singh): next step
- Summit Logistics - annual plan (Aarav Mehta): next step
...
```
<!-- example:crm-audit:end -->

**Pipeline maths, founder vs team**

<!-- example:pipeline:start -->
```text
$ rs pipeline data/sample/deals.csv --founder "Aarav Mehta" --as-of 2026-12-27 --target 10000000 --indian --currency "₹"

# Pipeline maths (2026-12-27, last 365 days)

| Metric | All | Founder | Team |
| --- | --- | --- | --- |
| Won deals | 14 | 9 | 5 |
| Won value | ₹1,79,00,000 | ₹82,00,000 | ₹97,00,000 |
| Win rate | 23% | 28% | 18% |
| Average won deal | ₹12,78,571 | ₹9,11,111 | ₹19,40,000 |
| Median cycle (days) | 50 | 50 | 50 |
| Open deals | 30 | 13 | 17 |
| Open pipeline | ₹2,83,00,000 | ₹89,00,000 | ₹1,94,00,000 |
| Expected won per 30 days | ₹53,70,000 | ₹19,98,750 | ₹35,33,571 |
| Coverage of ₹1,00,00,000 target | 2.8x | 0.9x | 1.9x |

The founder closed 46% of won value in this window.
44% of won value came from the founder's network.
```
<!-- example:pipeline:end -->

## Skills

<!-- catalog:start -->
| Job | Skill | What it does | Runs offline |
| --- | --- | --- | --- |
| Get deals off the founder's desk | [Sales independence score](skills/sales-independence-score/SKILL.md) | Scores from 0 to 100 how well a company's sales run without the founder (0 means the founder does all the selling, 100 means the team sells without them), from ten questions and optionally a CRM export, and names the three biggest gaps. | Yes |
| Get deals off the founder's desk | [CRM hygiene audit](skills/crm-hygiene-audit/SKILL.md) | Audits a CRM deal export (HubSpot, Zoho, Pipedrive or any CSV) for missing owner, amount, close date and next step, stale and overdue deals, duplicate companies and contacts, and the share of open pipeline the founder owns. | Yes |
| Get deals off the founder's desk | [Pipeline maths, founder vs team](skills/pipeline-math/SKILL.md) | Calculates win rate, average won deal, median sales cycle, pipeline velocity and coverage against a target from a CRM deal export, split between founder-owned and team-owned deals. | Yes |
| Hire and ramp | [First sales hire ramp](skills/first-hire-ramp/SKILL.md) | Builds a month-by-month ramp plan for a new salesperson (targets, pipeline needed, deals to win) and a one-page hiring profile for the role. | Yes |
| Run the weekly rhythm | [Weekly pipeline review](skills/weekly-pipeline-review/SKILL.md) | Produces a one-page weekly pipeline review from a CRM deal export on five fixed numbers (new pipeline, won value, 90-day win rate, overdue deals, founder share of new pipeline) plus the biggest open deals that need attention. | Yes |
<!-- catalog:end -->

Each skill is a folder with a `SKILL.md`, so it works in Claude Code, Codex, Cursor and other agents that read the Agent Skills format.

## Install

**With the skills CLI**

```bash
npx skills add 2111994yash-byte/revenueshoot-skills --skill crm-hygiene-audit
pip install git+https://github.com/2111994yash-byte/revenueshoot-skills   # the tools the skills call
```

**With the bundled installer** (copies the tools into each skill, no pip needed)

```bash
python3 install.py --list
python3 install.py --all                         # ~/.claude/skills
python3 install.py crm-hygiene-audit --project   # ./.claude/skills
python3 install.py --all --dest ~/.codex/skills
```

**As a command line tool**

```bash
pip install git+https://github.com/2111994yash-byte/revenueshoot-skills
rs --help
```

## Your CRM export

The tools read one CSV of deals, open and closed. Column names from HubSpot, Zoho and Pipedrive exports are matched automatically. If yours differ, point at them:

```bash
rs crm-audit deals.csv --map owner="Account Manager" --map amount="Contract Value"
```

- **Founder name:** pass the owner name the founder uses with `--founder`. A first name works if it matches one owner. If it matches none, the report says so and lists the owners it found, instead of showing 0%.
- **Missing columns:** if your export has no Last Activity Date or Next Step, those checks show as "not in export" and are left out of the score.
- **Amounts:** `5,00,000`, `₹5L`, `1.2 Cr`, `12K` and `$1.5M` are all read as full numbers. Anything unreadable is counted as missing and listed.
- **Files from Excel on Windows:** Windows-1252 and Latin-1 files, and semicolon or tab separated files, are read as is.
- **Dates:** read day first (31/12/2026) unless you pass `--monthfirst`.
- **Founder's network:** deals whose Source contains "founder" count as founder-sourced. Change that with `--founder-source "Personal network"`.

Every command takes `--json`. Nothing here writes to your CRM.

## Models (optional)

The numbers never need a model. `rs explain report.json` turns a JSON report into five plain-language notes through [OpenRouter](https://openrouter.ai), if `OPENROUTER_API_KEY` is set.

This sends the report to OpenRouter and the model's provider. Email addresses are removed first, but deal names, company names, owner names and amounts are sent. Use `--dry-run` to see which models would be tried without sending anything.

| Mode | Model | Est. cost per run |
| --- | --- | --- |
| best | anthropic/claude-opus-5.6 | $0.108 |
| balanced | anthropic/claude-sonnet-5.6 | $0.054 |
| cheap | deepseek/deepseek-v4.1-flash-1214 | $0.0005 |
| free | z-ai/glm-5.3:free, then openrouter/free | $0 |

If a run would cost more than the cap (default $0.25), it steps down to a cheaper mode. Estimates assume 12,000 input and 3,000 output tokens, at OpenRouter prices on 27 Dec 2026. Run `rs models` for the reason behind each pick.

## Tests

```bash
pip install -e ".[test]"
python -m pytest
rs catalog --check   # catalog.json, the skills table and the examples above match the code
```

CI runs both on Python 3.10, 3.12 and 3.13.

## For websites

`catalog.json` lists every skill with its job, description and command. It is generated from the `SKILL.md` files by `rs catalog`, so a website can show the current list without copying it by hand.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). New skills need a deterministic tool, a test, and sample data that is made up.

## About

Built by [RevenueShoot](https://revenueshoot.com), which helps B2B founders hand sales to a team. MIT licensed.
