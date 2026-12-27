"""Generate the synthetic sample deal export in data/sample/.

All companies, people and numbers are made up. The file is shaped like a
HubSpot deal export and seeded so it is the same on every run.

    python scripts/make_sample.py
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

AS_OF = date(2026, 12, 27)
FOUNDER = "Aarav Mehta"
REPS = ["Neha Singh", "Daniel Cruz"]
WORDS_A = ["Blue", "North", "Bright", "Iron", "Silver", "Green", "Swift", "Clear", "Prime", "Urban",
           "Coral", "Summit", "Delta", "Maple", "Orbit", "Cedar", "Lotus", "Harbor", "Pixel", "Atlas"]
WORDS_B = ["Freight", "Foods", "Clinics", "Logistics", "Retail", "Labs", "Finance", "Textiles",
           "Motors", "Systems", "Pharma", "Learning", "Builders", "Travel", "Energy"]
SOURCES = ["Founder network", "Outbound", "Inbound", "Referral", "Event"]
OPEN_STAGES = ["Discovery", "Demo done", "Proposal sent", "Negotiation"]
NEXT_STEPS = ["Send proposal", "Book demo with ops head", "Security review call", "Pricing call",
              "Pilot kickoff", "Follow up on contract"]


def main() -> None:
    rnd = random.Random(42)
    names = set()
    rows = []
    for i in range(1, 91):
        while True:
            company = f"{rnd.choice(WORDS_A)} {rnd.choice(WORDS_B)}"
            if company not in names or i in (88, 89):
                break
        names.add(company)
        created = date(2026, 1, 5) + timedelta(days=rnd.randint(0, 350))
        months_in = (created - date(2026, 1, 1)).days / 30
        # The founder owns most early deals; the team takes more as the year goes on.
        owner = FOUNDER if rnd.random() < max(0.25, 0.85 - months_in * 0.06) else rnd.choice(REPS)
        amount = rnd.choice([3, 4, 5, 6, 8, 10, 12, 15, 20, 25]) * 100000
        cycle = rnd.randint(20, 75) + (15 if owner != FOUNDER else 0)
        close = created + timedelta(days=cycle)
        if close <= AS_OF and rnd.random() < 0.8:
            won_p = 0.38 if owner == FOUNDER else 0.22
            stage = "Closed won" if rnd.random() < won_p else "Closed lost"
            last = close
            nxt = ""
        else:
            stage = rnd.choice(OPEN_STAGES)
            last = min(AS_OF, created + timedelta(days=rnd.randint(0, 60)))
            nxt = rnd.choice(NEXT_STEPS) if rnd.random() < 0.7 else ""
        email = f"buyer{i}@{company.lower().replace(' ', '')}.example"
        rows.append({
            "Record ID": f"D{i:03d}",
            "Deal Name": f"{company} - annual plan",
            "Associated Company": company,
            "Contact Email": email,
            "Deal owner": owner,
            "Deal Stage": stage,
            "Amount": "" if (stage in OPEN_STAGES and rnd.random() < 0.1) else str(amount),
            "Create Date": created.isoformat(),
            "Close Date": "" if (stage in OPEN_STAGES and rnd.random() < 0.08) else close.isoformat(),
            "Last Activity Date": last.isoformat() if rnd.random() > 0.05 else "",
            "Next Step": nxt,
            "Original Source": "Founder network" if owner == FOUNDER and rnd.random() < 0.6 else rnd.choice(SOURCES),
        })
    # A live last week, so the weekly review has something to show.
    for idx, (owner, days_ago) in zip(range(78, 84), [(FOUNDER, 1), (REPS[0], 2), (FOUNDER, 3),
                                                       (REPS[1], 4), (FOUNDER, 5), (REPS[0], 6)]):
        created = AS_OF - timedelta(days=days_ago)
        rows[idx].update({"Deal owner": owner, "Deal Stage": "Discovery", "Create Date": created.isoformat(),
                          "Close Date": (created + timedelta(days=60)).isoformat(),
                          "Last Activity Date": created.isoformat(), "Next Step": "Book demo with ops head"})
    for idx, (owner, days_ago) in zip((70, 71), [(REPS[0], 2), (FOUNDER, 4)]):
        close = AS_OF - timedelta(days=days_ago)
        rows[idx].update({"Deal owner": owner, "Deal Stage": "Closed won", "Close Date": close.isoformat(),
                          "Create Date": (close - timedelta(days=50)).isoformat(),
                          "Last Activity Date": close.isoformat(), "Next Step": "",
                          "Amount": rows[idx]["Amount"] or "800000"})
    # One contact on two deals, to show the duplicate check.
    rows[-1]["Contact Email"] = rows[-2]["Contact Email"]
    out = Path(__file__).resolve().parent.parent / "data" / "sample" / "deals.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} deals to {out}")


if __name__ == "__main__":
    main()
