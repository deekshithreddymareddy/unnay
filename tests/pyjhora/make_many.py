"""Works out 400 random charts with PyJHora and saves them in many.json.

make_reference.py explains the environment. tests/test_many_charts.py reads
the file. Run again only after changing this file:
    .venv-pyjhora\\Scripts\\python tests/pyjhora/make_many.py

Each chart is one row, kept short because there are many:
    time, zone, latitude, longitude,
    the longitudes of the lagna and the nine planets in D1, in degrees,
    their signs in D9 and in D10, each as ten letters from a (Aries) to l,
    the ashtakavarga points of the seven planets, 12 digits each,
    the ends of the mahadashas, in days after the birth,
    and the Shadbala parts "place" and "aspects" of the seven planets.
"""

import contextlib
import io
import json
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import make_reference as reference

MANY_FILE = reference.FOLDER / "many.json"
HOW_MANY = 400
SEED = 20261229
# Zone, then the lowest and highest latitude and longitude. Two of three births
# are in India.
INDIA = ("Asia/Kolkata", 8, 33, 70, 92)
REGIONS = [INDIA] * 8 + [
    ("Europe/London", 50, 57, -5, 1),
    ("America/New_York", 33, 44, -80, -72),
    ("Asia/Dubai", 24, 25.5, 54, 56),
    ("Australia/Sydney", -37, -31, 145, 152),
]
NAMES = (
    "Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
    "Rahu", "Ketu",
)
PLACE_ROW, ASPECTS_ROW = 0, 5  # in PyJHora's Shadbala


def random_birth() -> tuple[datetime, str, float, float]:
    zone, south, north, west, east = random.choice(REGIONS)
    minutes = random.randrange(int(58 * 365.25 * 1440))
    moment = datetime(1950, 1, 1) + timedelta(minutes=minutes)
    latitude = round(random.uniform(south, north), 4)
    longitude = round(random.uniform(west, east), 4)
    return moment, zone, latitude, longitude


def letters(rows: dict) -> str:
    return "".join(chr(ord("a") + rows[name][0]) for name in NAMES)


def mahadasha_ends(rows: list, birth: datetime) -> list[float]:
    ends = {}
    for lord, _, _, end in rows:
        ends[lord] = max(ends.get(lord, ""), end)
    return sorted(
        round((datetime.fromisoformat(end) - birth) / timedelta(days=1), 2)
        for end in ends.values()
    )


def one_chart(pyjhora) -> list:
    birth, zone, latitude, longitude = random_birth()
    offset = birth.replace(tzinfo=ZoneInfo(zone)).utcoffset()
    place = pyjhora.drik.Place(
        "x", latitude, longitude, offset / timedelta(hours=1)
    )
    day = pyjhora.utils.julian_day_number(
        (birth.year, birth.month, birth.day),
        (birth.hour, birth.minute, birth.second),
    )
    d1 = pyjhora.charts.rasi_chart(day, place)
    rows = reference.rows_by_name(d1)
    divisions = [
        letters(reference.rows_by_name(pyjhora.charts.divisional_chart(
            day, place, divisional_chart_factor=number,
        )))
        for number in (9, 10)
    ]
    points = reference.ashtakavarga_facts(pyjhora, d1)["planets"]
    dashas = reference.dasha_rows(
        pyjhora, birth, place, reference.OUR_YEAR_DAYS
    )
    shadbala = pyjhora.strength.shad_bala(day, place)
    return [
        birth.isoformat(), zone, latitude, longitude,
        [round(rows[name][0] * 30 + rows[name][1], 4) for name in NAMES],
        *divisions,
        ["".join(map(str, points[name])) for name in NAMES[1:8]],
        mahadasha_ends(dashas, birth),
        *([round(float(value), 2) for value in shadbala[row]]
          for row in (PLACE_ROW, ASPECTS_ROW)),
    ]


def main() -> None:
    random.seed(SEED)
    with contextlib.redirect_stdout(io.StringIO()):
        pyjhora = reference.load_pyjhora()
        charts = [one_chart(pyjhora) for _ in range(HOW_MANY)]
    lines = ",\n".join(
        json.dumps(chart, separators=(",", ":")) for chart in charts
    )
    MANY_FILE.write_text(f"[\n{lines}\n]\n", encoding="utf-8", newline="\n")
    print(f"{len(charts)} charts saved in {MANY_FILE.name}")


if __name__ == "__main__":
    main()
