---
name: first-hire-ramp
description: Builds a month-by-month ramp plan for a new salesperson (targets, pipeline needed, deals to win) and a one-page hiring profile for the role. Use when a founder is "hiring my first salesperson", "first AE", "first SDR", asks "what quota should a new rep have", "ramp plan" or "how long until a new hire pays off".
metadata:
  title: First sales hire ramp
  job: Hire and ramp
  command: rs ramp
  needs_model: false
  tested: true
  order: 4
---

# First sales hire ramp

Two parts: numbers from the tool, and a hiring profile you write with the user.

## Part 1: ramp numbers

1. Ask for the full annual quota, the expected ramp in months, the win rate, the average deal size and the sales cycle in days. If the user has a CRM export, take win rate and average deal from `pipeline-math` (team column) rather than guessing.
2. Run:

   ```
   python3 scripts/rs.py ramp --quota 6000000 --ramp-months 3 --win-rate 0.2 --avg-deal 500000 --cycle-days 50 --start 2027-02
   ```

   `--cycle-days` is the typical time from new deal to close. Take it from `pipeline-math` (median cycle). With it, the plan shows the month each month's pipeline has to be in place, and how much is needed before day one.

   `--curve 20,40,70` sets custom ramp percentages. `--ote 1500000` adds the quota-to-OTE ratio.
3. Point at "Pipeline needed before day one". If nobody can hand the new hire that much pipeline, the plan fails before day one. Say who will build it.

## Part 2: hiring profile

Write one page with the user, in this order:

1. What this person must have done by day 90, in numbers from the ramp plan.
2. Three must-haves, each tied to how the company actually sells (deal size, buyer, cycle length).
3. Three disqualifiers.
4. The interview loop, with one work sample that mirrors a real deal.
5. Who coaches them in the first 30 days and how often.

## Rules

- Use the tool's numbers in the profile. Do not invent benchmarks.
- Write the profile in plain language the founder could post as is.
