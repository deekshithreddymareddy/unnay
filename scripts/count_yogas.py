"""Counts how common each yoga is, for the "found in about X% of charts" lines.

It makes 1,500 random births in India from 1965 to 2009. The random numbers
always start from the same seed, so every run gives the same answer. Copy the
results into YOGA_TYPES in vama/yogas.py after a rule has changed.

Run it with:  python scripts/count_yogas.py
"""

import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vama import calculate_chart  # noqa: E402
from vama.yogas import YOGA_TYPES, find_yogas  # noqa: E402

CHARTS = 1500
SEED = 12
FIRST_BIRTH = datetime(1965, 1, 1)
MINUTES = 45 * 365 * 24 * 60  # 45 years


def random_charts(how_many: int) -> list:
    """Takes a number. Gives that many charts of made-up people in India."""
    numbers = random.Random(SEED)
    charts = []
    for _ in range(how_many):
        birth = FIRST_BIRTH + timedelta(minutes=numbers.randrange(MINUTES))
        latitude = numbers.uniform(9, 32)
        longitude = numbers.uniform(70, 92)
        charts.append(
            calculate_chart(birth, latitude, longitude, tz="Asia/Kolkata")
        )
    return charts


def count_shares(charts: list) -> dict[str, float]:
    """Takes charts. Gives the percentage of them that has each yoga."""
    counts = {}
    for yoga_id in YOGA_TYPES:
        counts[yoga_id] = 0
    for chart in charts:
        ids = set()
        for yoga in find_yogas(chart):
            ids.add(yoga["id"])
        for yoga_id in ids:
            counts[yoga_id] += 1

    shares = {}
    for yoga_id, count in counts.items():
        shares[yoga_id] = 100 * count / len(charts)
    return shares


if __name__ == "__main__":
    for yoga_id, share in count_shares(random_charts(CHARTS)).items():
        saved = YOGA_TYPES[yoga_id]["share"]
        print(f"{yoga_id:16} {share:5.1f}%   saved as {saved}")
