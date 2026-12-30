"""The eclipses in the twelve months of the Year Ahead Report.

The eclipses come from vama/eclipses.py. Each one is counted from the lagna, as
the other dates of this report are, and compared with the places of the nine
planets and the lagna at birth. Reading the house of an eclipse as a side of
life that comes up is how it is read today. We found no such rule in the old
books on birth charts that we use, and the section says so.
"""

from datetime import datetime

from ..chart import Chart
from ..constants import SIGNS
from ..eclipses import SOLAR, Eclipse, eclipses_between, seen_from
from ..planet_rules import count_houses, join_words, with_the
from ..spouse_timing import ordinal
from .base import section
from .book import area, sign_name
from .book_facts import day_text

BODY = {SOLAR: "Sun", "lunar": "Moon"}
CLOSE = 5.0  # degrees between an eclipse and a planet at birth


def close_to(chart: Chart, eclipse: Eclipse) -> list[str]:
    """Takes a chart and an eclipse. Gives the planets of the birth chart, and
    the lagna, that stand within CLOSE degrees of it."""
    points = {"lagna": chart.lagna.point.longitude}
    for name, planet in chart.planets.items():
        points[name] = planet.point.longitude
    names = []
    for name, longitude in points.items():
        apart = abs(longitude - eclipse.longitude) % 360
        if min(apart, 360 - apart) <= CLOSE:
            names.append(name)
    return names


def eclipse_facts(chart: Chart, start: datetime, end: datetime) -> list[dict]:
    """Takes a chart and two moments. Gives every eclipse between them, but
    not the faint penumbral ones, with its house in this chart."""
    rows = []
    for eclipse in eclipses_between(start, end):
        if not eclipse.counts:
            continue
        house = count_houses(
            chart.lagna.point.sign_index, eclipse.sign_index
        )
        rows.append({
            "date": day_text(chart, eclipse.middle),
            "body": BODY[eclipse.kind],
            "sign": sign_name(SIGNS[eclipse.sign_index]),
            "house": house,
            "seen": seen_from(
                eclipse, chart.latitude, chart.longitude
            ) is not None,
            "close": close_to(chart, eclipse),
        })
    return rows


def house_line(row: dict) -> str:
    """Takes a row. Says which side of life its house stands for."""
    return (
        f"{row['date']}, {with_the(row['body'])}: the {ordinal(row['house'])} "
        f"house, {area(row['house'])}."
    )


def close_line(row: dict) -> str:
    """Takes a row with planets nearby. Says which ones."""
    names = []
    for name in row["close"]:
        names.append(f"your {name}")
    return (
        f"The one of {row['date']} stands within five degrees of "
        f"{join_words(names)} at birth, so it counts as more personal for "
        "you than the others."
    )


def seen_text(rows: list[dict]) -> str:
    """Takes all rows. Says which eclipses the birth place can see."""
    dates = [row["date"] for row in rows if row["seen"]]
    if not dates:
        return (
            "From your birth place none of them can be seen. Custom counts "
            "an eclipse only where it is visible, so families there keep no "
            "special hours."
        )
    return (
        f"From your birth place you can see the one of {join_words(dates)}. "
        "Custom counts an eclipse only where it is visible. If you live "
        "elsewhere, a local almanac has the hours."
    )


def eclipse_section(rows: list[dict]) -> dict:
    """Takes the rows of eclipse_facts. Gives the section."""
    paragraphs = [
        "An eclipse is a new or a full moon close to Rahu or Ketu. Today it "
        "is often read as a light on one side of life: the house in which it "
        "falls comes up, and something there may be sorted or finished.",
    ]
    if not rows:
        paragraphs.append(
            "None falls into your twelve months, apart from the faint shade "
            "on the Moon that almanacs leave out."
        )
        return section(
            "year-eclipses", "The eclipses of your twelve months",
            paragraphs, rewrite=False,
        )
    for row in rows:
        if row["close"]:
            paragraphs.append(close_line(row))
    paragraphs.append(seen_text(rows))
    paragraphs.append(
        "We found no rule for this in the old books on birth charts, so take "
        "it as a modern note beside your dates. An eclipse is a shadow that "
        "passes within hours. It decides nothing."
    )
    table = {"head": ["Date", "Eclipse of", "In", "Your house"], "rows": [
        [row["date"], with_the(row["body"]), row["sign"],
         ordinal(row["house"])] for row in rows
    ]}
    return section(
        "year-eclipses", "The eclipses of your twelve months", paragraphs,
        table=table, rewrite=False,
        when=[house_line(row) for row in rows],
        helps=[
            "Use such a day to finish or tidy something in that part of "
            "life. New beginnings can wait for a day from your months above.",
            "Look at the Sun only through certified eclipse glasses, also "
            "when most of it is covered.",
        ],
        facts=["Eclipses from Swiss Ephemeris, without the faint penumbral "
               "ones"],
    )
