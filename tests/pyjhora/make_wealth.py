"""Works out the D2 (Hora) chart with PyJHora and saves it in wealth.json.

PyJHora is only a test tool and lives in its own environment (see
make_reference.py). tests/test_wealth_report.py reads wealth.json and never
imports PyJHora.

Run again only after changing this file:
    .venv-pyjhora\\Scripts\\python tests/pyjhora/make_wealth.py

PyJHora knows several ways to draw a D2. Method 2 is the one of Parashara, with
only Leo (the Sun's hora) and Cancer (the Moon's hora). Without a method it
uses number 1, which has other signs.

What is saved:
- "charts": the D2 signs of all made-up people of make_reference.py. 0 is Aries.
- "zodiac": one letter for each half degree of the zodiac from 0 Aries on, "S"
  for the Sun's hora and "M" for the Moon's.

The wealth rules of vama/wealth_rules.py are not compared. PyJHora has no such
list, and its Dhana yogas follow another author with partly other planets.
"""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from make_reference import BIRTHS, load_pyjhora, rows_by_name

WEALTH_FILE = Path(__file__).resolve().parent / "wealth.json"
PARASHARA = 2
LETTERS = {4: "S", 3: "M"}  # Leo and Cancer


def hora_signs(jhora, birth: dict) -> dict[str, int]:
    """Takes one of BIRTHS. Gives the D2 sign of the lagna and each planet."""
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
    rows = jhora.charts.divisional_chart(
        julian_day, place, divisional_chart_factor=2, chart_method=PARASHARA
    )
    signs = {}
    for name, (sign, _) in rows_by_name(rows).items():
        signs[name] = sign
    return signs


def whole_zodiac(jhora) -> str:
    """Gives the hora of all 720 half degrees as one text."""
    letters = ""
    for number in range(720):
        sign = number // 60
        degree = number % 60 / 2
        rows = jhora.charts.hora_chart(
            [["L", (sign, degree)]], chart_method=PARASHARA
        )
        letters += LETTERS[int(rows[0][1][0])]
    return letters


def main() -> None:
    """Saves the D2 charts of the six people and the whole zodiac."""
    jhora = load_pyjhora()
    charts = {}
    for birth in BIRTHS:
        charts[birth["name"]] = hora_signs(jhora, birth)
    WEALTH_FILE.write_text(json.dumps({
        "made_with": "PyJHora 5.0.6, D2 method 2 (Parashara)",
        "charts": charts, "zodiac": whole_zodiac(jhora),
    }, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("saved", WEALTH_FILE, len(charts), "charts")


if __name__ == "__main__":
    main()
