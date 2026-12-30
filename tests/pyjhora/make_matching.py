"""Works out the 36 points with PyJHora and saves them in matching.json.

PyJHora is only a test tool and lives in its own environment (see
make_reference.py). tests/test_matching.py reads matching.json and never
imports PyJHora.

Run again only after changing this file:
    .venv-pyjhora\\Scripts\\python tests/pyjhora/make_matching.py

What is saved:
- "pairs": all made-up people of make_reference.py with each other, with the
  Moon that PyJHora finds for them.
- "tables": for each koota the points of every pair of padas that can differ.
  The groom comes first in PyJHora. Here each table is [bride][groom].

tests/test_milan_websites.py also reads tables["gana"]: it checks that
WEBSITE_GANA_POINTS of vama/matching.py (PyJHora's gana_array) gives the
same points for all 11,664 pairs. That needs no new run of this file.
"""

import json
from datetime import datetime
from pathlib import Path

from make_reference import BIRTHS, load_pyjhora

FOLDER = Path(__file__).resolve().parent
MATCHING_FILE = FOLDER / "matching.json"

# The order in which PyJHora gives its eight results.
PYJHORA_ORDER = (
    "varna", "vashya", "gana", "tara", "yoni", "maitri", "bhakoot", "nadi",
)
OUR_ORDER = (
    "varna", "vashya", "tara", "yoni", "maitri", "gana", "bhakoot", "nadi",
)


def points_for(tools, bride: tuple[int, int], groom: tuple[int, int]) -> list:
    """Takes (star 0 to 26, pada 1 to 4) of two Moons. Gives PyJHora's points.

    They are in OUR_ORDER. PyJHora counts stars from 1 and wants the groom
    first. Without the method it uses the South Indian rules.
    """
    result = tools["class"](
        groom[0] + 1, groom[1], bride[0] + 1, bride[1],
        method=tools["const"].CHART_STYLE.NORTH_INDIAN,
    ).compatibility_score()
    by_name = dict(zip(PYJHORA_ORDER, result))
    points = []
    for name in OUR_ORDER:
        points.append(float(by_name[name]))
    return points


def moon_of(jhora, birth: dict) -> tuple[int, int]:
    """Takes one of BIRTHS. Gives (star 0 to 26, pada 1 to 4) of its Moon."""
    from zoneinfo import ZoneInfo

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
    sign, degree = rows[2][1]  # the lagna, the Sun, then the Moon
    star, pada, _ = jhora.drik.nakshatra_pada(sign * 30 + degree)
    return star - 1, pada


def main() -> None:
    """Saves the pairs and the points of all 108 x 108 padas."""
    jhora = load_pyjhora()
    from jhora.horoscope.match.compatibility import Ashtakoota

    tools = {"class": Ashtakoota, "const": jhora.const}
    moons = []
    for birth in BIRTHS:
        star, pada = moon_of(jhora, birth)
        moons.append({"name": birth["name"], "star": star, "pada": pada})

    pairs = []
    for bride in moons:
        for groom in moons:
            pairs.append({
                "bride": bride["name"], "groom": groom["name"],
                "points": points_for(
                    tools, (bride["star"], bride["pada"]),
                    (groom["star"], groom["pada"]),
                ),
            })

    # Every koota as one long text of points: bride's pada 0 to 107, and for
    # each of them the groom's pada 0 to 107. "h" is a half point, "a" 1.5.
    letters = {0.5: "h", 1.5: "a"}
    for whole in range(9):
        letters[float(whole)] = str(whole)
    tables = {}
    for name in OUR_ORDER:
        tables[name] = []
    for bride in range(108):
        rows = {}
        for name in OUR_ORDER:
            rows[name] = ""
        for groom in range(108):
            points = points_for(
                tools, (bride // 4, bride % 4 + 1), (groom // 4, groom % 4 + 1)
            )
            for name, value in zip(OUR_ORDER, points):
                rows[name] += letters[value]
        for name in OUR_ORDER:
            tables[name].append(rows[name])

    MATCHING_FILE.write_text(json.dumps({
        "made_with": "PyJHora 5.0.6, North Indian method",
        "order": OUR_ORDER, "moons": moons, "pairs": pairs, "tables": tables,
    }, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("saved", MATCHING_FILE, len(pairs), "pairs")


if __name__ == "__main__":
    main()
