---
name: weekly-pipeline-review
description: Produces a one-page weekly pipeline review from a CRM deal export on five fixed numbers (new pipeline, won value, 90-day win rate, overdue deals, founder share of new pipeline) plus the biggest open deals that need attention. Use when asked to "prep the weekly pipeline review", "sales review agenda", "what happened in the pipeline this week" or to set up a weekly sales meeting run by someone other than the founder.
metadata:
  title: Weekly pipeline review
  job: Run the weekly rhythm
  command: rs weekly-review
  needs_model: false
  tested: true
  order: 5
---

# Weekly pipeline review

A 30-minute weekly review on the same five numbers every week, so problems show up early and the meeting does not need the founder to run it.

1. New pipeline created this week
2. Value won this week
3. Win rate over the last 90 days
4. Open deals with a close date that has passed
5. Founder share of new pipeline

## Steps

1. Get a fresh CSV export and the founder's owner name.
2. Run:

   ```
   python3 scripts/rs.py weekly-review deals.csv --founder "Founder Name"
   ```

   The week ends on `--as-of` (default today) and covers the seven days before it.
3. Turn the "Biggest open deals that need attention" list into the meeting agenda: each deal, its owner, and the next step to agree.
4. Keep last week's five numbers if the user shares them and show the change.

## Rules

- Same five numbers every week. Do not swap metrics to make a week look better.
- If the founder share of new pipeline stays above half for three weeks, say so plainly. That is the main sign the handover is stalling.
