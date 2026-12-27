---
name: pipeline-math
description: Calculates win rate, average won deal, median sales cycle, pipeline velocity and coverage against a target from a CRM deal export, split between founder-owned and team-owned deals. Use when asked "what's our win rate", "can the team hit the number without me", "pipeline coverage", "sales velocity" or "how do my reps compare to me" from deal data.
metadata:
  title: Pipeline maths, founder vs team
  job: Get deals off the founder's desk
  command: rs pipeline
  needs_model: false
  tested: true
  order: 3
---

# Pipeline maths, founder vs team

Most founders know their overall win rate. Few know what the team's numbers look like without them. This skill computes the standard pipeline metrics three times: all deals, founder-owned deals and team-owned deals.

- Win rate: won / (won + lost), by count, closed in the window
- Average won deal and median sales cycle (create date to close date)
- Velocity: open deals x win rate x average won deal / cycle days, shown per 30 days
- Coverage: open pipeline / target, when a target is given

## Steps

1. Get the CSV export and the founder's owner name, as in `crm-hygiene-audit`.
2. Run:

   ```
   python3 scripts/rs.py pipeline deals.csv --founder "Founder Name" --target 10000000
   ```

   `--window-days 180` narrows the period. Add `--currency` and `--indian` for display.
3. Lead with the gap between the founder column and the team column. That gap is what has to close before the founder can step back.
4. If the team has too few closed deals, say the team numbers are not reliable yet instead of drawing conclusions.

## Rules

- Small samples swing hard. With fewer than 10 closed deals in a column, call the number an early signal.
- Velocity assumes the past win rate and deal size hold. Say that when you use it.
