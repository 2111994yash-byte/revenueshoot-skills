import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rstools.csvio import load_deals  # noqa: E402

AS_OF = date(2026, 12, 27)
FOUNDER = "Aarav Mehta"
SAMPLE = ROOT / "data" / "sample" / "deals.csv"


@pytest.fixture(scope="session")
def deals():
    d, _ = load_deals(str(SAMPLE))
    return d


def write_csv(tmp_path, header, rows, name="deals.csv"):
    import csv
    p = tmp_path / name
    with p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    return p
