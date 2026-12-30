"""Works out how the planets see each other with PyJHora, for love.json.

PyJHora is only a test tool and lives in its own environment (see
make_reference.py). tests/test_love_book.py reads love.json and never imports
PyJHora.

Run again only after changing this file:
    .venv-pyjhora/Scripts/python tests/pyjhora/make_love.py

What is saved: for all made-up people of make_reference.py, how each of the
seven planets sees each other one. The friendship by nature and the one by
place are added, as in BPHS 3.55-58: 2 is a great friend, 0 is neutral and -2
is a great rival.

PyJHora has no meter for love and arranged marriage, no bridges and no kinds of
person. These are our own modern method, so there is nothing to compare.
"""

import importlib
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from make_reference import BIRTHS, load_pyjhora

LOVE_FILE = Path(__file__).resolve().parent / "love.json"
PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
# PyJHora counts from 0 (great rival) to 4 (great friend).
MIDDLE = 2


def friendships(jhora, house, birth: dict) -> dict[str, dict[str, int]]:
    """Takes one of BIRTHS. Gives how each planet sees the other ones."""
    local = datetime.fromisoformat(birth["local_time"])
    local = local.replace(tzinfo=ZoneInfo(birth["tz"]))
    offset = local.utcoffset().total_seconds() / 3600
    place = jhora.drik.Place(
        birth["name"], birth["latitude"], birth["longitude"], offset
    )
    julian_day = jhora.utils.julian_day_number(
        (local.year, local.month, local.day),
        (local.hour, local.minute, local.second),
    )
    rows = jhora.charts.rasi_chart(julian_day, place)
    signs = jhora.utils.get_house_planet_list_from_planet_positions(rows)
    table = house._get_compound_relationships_of_planets(signs)
    result = {}
    for number, planet in enumerate(PLANETS):
        result[planet] = {}
        for other_number, other in enumerate(PLANETS):
            if planet != other:
                value = int(table[number][other_number]) - MIDDLE
                result[planet][other] = value
    return result


def main() -> None:
    """Saves the friendships of the six people."""
    jhora = load_pyjhora()
    house = importlib.import_module("jhora.horoscope.chart.house")
    charts = {}
    for birth in BIRTHS:
        charts[birth["name"]] = friendships(jhora, house, birth)
    LOVE_FILE.write_text(json.dumps({
        "made_with": "PyJHora 5.0.6, compound friendship of the planets",
        "charts": charts,
    }, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("saved", LOVE_FILE, len(charts), "charts")


if __name__ == "__main__":
    main()
