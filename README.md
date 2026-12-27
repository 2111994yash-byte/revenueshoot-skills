# RevenueShoot Sales Kit

Skills and offline tools for B2B founders who still close most deals themselves and want a team that sells without them.

Most sales skill packs help an agent write copy. This one measures how much of your revenue still needs the founder, and gives you the numbers to change it. Every skill is backed by tested Python that runs on a CSV export from your CRM, with no API key and no data leaving your machine.

[![tests](https://github.com/2111994yash-byte/revenueshoot-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/2111994yash-byte/revenueshoot-skills/actions/workflows/ci.yml)
![license](https://img.shields.io/badge/license-MIT-blue)
![python](https://img.shields.io/badge/python-3.10%2B-blue)

## Try it in 60 seconds

```bash
git clone https://github.com/2111994yash-byte/revenueshoot-skills
cd revenueshoot-skills
python3 -m rstools crm-audit data/sample/deals.csv --founder "Aarav Mehta" --as-of 2026-12-27
python3 -m rstools founder-score --answers data/sample/founder-answers.json \
  --csv data/sample/deals.csv --founder "Aarav Mehta" --as-of 2026-12-27
```

The sample is a made-up company with 90 deals, shaped like a HubSpot export.

## Skills

<!-- catalog:start -->
| Job | Skill | What it does | Runs offline |
| --- | --- | --- | --- |
| Get deals off the founder's desk | [Founder dependency score](skills/founder-dependency-score/SKILL.md) | Scores from 0 to 100 how much a company's sales still depend on the founder, from ten questions and optionally a CRM export, and names the three biggest gaps. | Yes |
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

Dates are read day first (31/12/2026) unless you pass `--monthfirst`. Pass `--indian` to print amounts in lakh and crore, and `--currency 'INR '` or `--currency '$'` for a symbol. Every command takes `--json`.

Nothing here writes to your CRM.

## Models (optional)

The numbers never need a model. `rs explain report.json` turns any JSON report into five plain-language notes through [OpenRouter](https://openrouter.ai), if `OPENROUTER_API_KEY` is set. Pick a mode; if a run would cost more than the cap (default $0.25), it steps down to a cheaper mode.

| Mode | Model | Est. cost per run |
| --- | --- | --- |
| best | anthropic/claude-opus-5.6 | $0.108 |
| balanced | anthropic/claude-sonnet-5.6 | $0.054 |
| cheap | deepseek/deepseek-v4.1-flash-1214 | $0.0005 |
| free | z-ai/glm-5.3:free, then openrouter/free | $0 |

Estimates assume 12,000 input and 3,000 output tokens, at OpenRouter prices on 27 Dec 2026. Run `rs models` for the table and the reason behind each pick, and `rs explain report.json --dry-run` to see which models would be tried.

## Tests

```bash
pip install -e ".[test]"
python -m pytest
rs catalog --check   # catalog.json and this README match the skills
```

CI runs both on Python 3.10, 3.12 and 3.13.

## For websites

`catalog.json` lists every skill with its job, description and command. It is generated from the `SKILL.md` files by `rs catalog`, so a website can show the current list without copying it by hand.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). New skills need a deterministic tool, a test, and sample data that is made up.

## About

Built by [RevenueShoot](https://revenueshoot.com), which helps B2B founders hand sales to a team. If you want a second pair of eyes on your score, the site has a free sales check-up with a written read.

MIT licensed.
