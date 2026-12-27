---
name: crm-hygiene-audit
description: Audits a CRM deal export (HubSpot, Zoho, Pipedrive or any CSV) for missing owner, amount, close date and next step, stale and overdue deals, duplicate companies and contacts, and the share of open pipeline the founder owns. Use when asked to "audit my CRM", "clean up the pipeline", "why can't I trust my CRM", "check deal hygiene" or "find stale deals" from an exported file.
metadata:
  title: CRM hygiene audit
  job: Get deals off the founder's desk
  command: rs crm-audit
  needs_model: false
  tested: true
  order: 2
---

# CRM hygiene audit

A pipeline review is only as good as the CRM behind it. This audit reads a deal export and scores it 0-100 on the four things that break reviews most: missing fields, stale deals, close dates that have already passed, and duplicates. It also shows how much open pipeline value the founder still owns, and how much came from the founder's network (from the Source column).

It works on a CSV export, so it runs the same on any CRM and never writes back.

## Steps

1. Ask the user to export open and closed deals as CSV. Columns are matched by common names (Deal Name, Deal owner, Deal Stage, Amount, Close Date, Create Date, Last Activity Date, Next Step and the Zoho and Pipedrive equivalents).
2. Ask which owner name the founder uses in the CRM.
3. Run:

   ```
   python3 scripts/rs.py crm-audit deals.csv --founder "Founder Name"
   ```

   Useful options: `--stale-days 21`, `--as-of 2026-12-31`, `--currency '$'`, `--indian` for lakh and crore grouping, `--monthfirst` for US dates, `--json` for the raw result.
4. Read any lines starting with `>` first. They say if the founder name matched no owner (with the owners found), if amounts used units like 5L or 1.2 Cr, or if the file was not UTF-8. If the tool says a required column is missing, map it from the header it printed, e.g. `--map owner="Account Manager"`.
5. Checks that need a column the export doesn't have show as "not in export" and are left out of the score. Tell the user which columns to add for a full audit.
6. Report the hygiene score, then the three fixes that would raise it most, with the owner of each. Use the "By owner" table to say who needs to clean up what.

## Rules

- Never change records in the CRM from this skill. Hand the list to the deal owners.
- Duplicate companies are a prompt to check, not proof. Two open deals at one company can be real.
- Use only the numbers the tool prints.
