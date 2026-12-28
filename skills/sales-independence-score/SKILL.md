---
name: sales-independence-score
description: Scores from 0 to 100 how well a company's sales run without the founder (0 means the founder does all the selling, 100 means the team sells without them), from ten questions and optionally a CRM export, and names the three biggest gaps. Use when a founder asks "do sales still depend on me", "am I ready to hand off sales", "founder-led sales score", "how independent is our sales team" or wants a sales check-up before hiring a first salesperson.
metadata:
  title: Sales independence score
  job: Get deals off the founder's desk
  command: rs independence-score
  needs_model: false
  tested: true
  order: 1
---

# Sales independence score

Measures how much of the sales motion would keep going if the founder stepped away. Ten questions, each answered from "the founder does it" (0) to "the team does it without the founder" (3). The total is scaled to 0-100, so **higher is better**:

- 0-39: Founder-run
- 40-69: In transition
- 70-100: Team-run

The score also breaks into three parts: selling written down, a pipeline that runs without the founder, and people who sell without the founder.

## Steps

1. Ask the ten questions. Print the template to see them: `python3 scripts/rs.py independence-score --template`, or let the user answer in a terminal with `--interactive`. Ask one question at a time in chat and record each answer as 0-3 or a-d.
2. Save the answers to `answers.json`.
3. If the user has a deal export from their CRM, ask which owner name the founder uses in it. Then run:

   ```
   python3 scripts/rs.py independence-score --answers answers.json --csv deals.csv --founder "Founder Name"
   ```

   Without a CRM export, drop `--csv` and `--founder`. If the founder's network shows up in the Source column under another name, add `--founder-source "Personal network"`.
4. Read any lines starting with `>` first. They say when the founder name matched no owner (and list the owners found) or when the file needed special handling.
5. Show the score, the three parts and the three gaps. If the report has a "Check these answers" section, raise it next: the CRM disagrees with what the user said.
6. Offer the next step that matches the weakest part: `crm-hygiene-audit` for a messy CRM, `first-hire-ramp` before a hire, `weekly-pipeline-review` when there is no weekly rhythm.

## Rules

- Always say which way the score runs: higher means less dependent on the founder.
- Use the numbers the tool prints. Do not estimate or round them differently.
- The CRM check only covers the last 180 days and deals with an amount. Say so if the user leans on it.
- Never edit the user's CRM. This skill only reads an export.
