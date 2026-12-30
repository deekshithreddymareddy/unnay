"""The year of one Moon sign: the four slow planets, counted from it.

This is the rashifal of the old books: Jupiter, Saturn, Rahu and Ketu in the
houses from the birth Moon (Phaladeepika 26, Brihat Samhita 104). It is the
same for everybody with this Moon sign, about one person in twelve.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from . import sky
from .constants import SIGNS
from .meanings import Meaning
from .meanings.transits import FROM_MOON
from .planet_rules import count_houses

ZONE = ZoneInfo("Asia/Kolkata")
SLOW_PLANETS = ("Jupiter", "Saturn", "Rahu", "Ketu")
# The helpful places from the Moon (Phaladeepika 26.2 and 26.18-24).
HELPFUL = {
    "Jupiter": (2, 5, 7, 9, 11), "Saturn": (3, 6, 11),
    "Rahu": (3, 6, 10, 11), "Ketu": (3, 6, 10, 11),
}
# Saturn in these places has a name of its own: (name, phase).
SATURN_NAMES = {
    12: ("Sade Sati", "first phase"), 1: ("Sade Sati", "middle phase"),
    2: ("Sade Sati", "last phase"), 4: ("Dhaiya", "Saturn in the 4th"),
    8: ("Dhaiya", "Saturn in the 8th"),
}


@dataclass(frozen=True)
class Visit:
    """A planet in one house from the Moon, with all its dates in the year."""

    planet: str
    house: int
    sign: str
    helpful: bool
    spans: tuple[tuple[date, date], ...]  # first and last day, in India
    meaning: Meaning


@dataclass(frozen=True)
class MonthSupport:
    """The planets that stand in a helpful place in the middle of a month."""

    first: date
    helpful: tuple[str, ...]


@dataclass(frozen=True)
class RashiYear:
    """Everything the page of one Moon sign and one year shows."""

    sign_index: int
    year: int
    visits: tuple[Visit, ...]
    months: tuple[MonthSupport, ...]
    saturn_names: tuple[tuple[str, str, tuple], ...]  # name, phase, spans


@lru_cache(maxsize=16)
def planet_spans(planet: str, year: int) -> tuple[tuple, ...]:
    """Takes a slow planet and a year. Gives (sign, first day, last day) for
    each stay in the year, in the calendar of India.

    The day on which a planet changes its sign counts for the new sign.
    """
    start = datetime(year, 1, 1, tzinfo=ZONE)
    end = datetime(year + 1, 1, 1, tzinfo=ZONE)
    sign = sky.sign_at(sky.ephemeris.julian_day(sky.to_utc(start)), planet)
    since = start.date()
    spans = []
    for change in sky.sign_changes(planet, start, end):
        day = change.moment.astimezone(ZONE).date()
        spans.append((sign, since, day - timedelta(days=1)))
        sign, since = change.sign_index, day
    spans.append((sign, since, date(year, 12, 31)))
    return tuple(span for span in spans if span[1] <= span[2])


def visits_of(planet: str, sign_index: int, year: int) -> list[Visit]:
    """Takes a planet, a Moon sign and a year. Gives its visits, in order. A
    house to which the planet comes back is one visit with two spans."""
    by_sign = {}
    for sign, first, last in planet_spans(planet, year):
        by_sign.setdefault(sign, []).append((first, last))
    found = []
    for sign, spans in by_sign.items():
        house = count_houses(sign_index, sign)
        found.append(Visit(
            planet, house, SIGNS[sign], house in HELPFUL[planet],
            tuple(spans), FROM_MOON[planet][house],
        ))
    return found


@lru_cache(maxsize=48)
def rashi_year(sign_index: int, year: int) -> RashiYear:
    """Takes a Moon sign, 0 = Aries, and a year. Gives its transits."""
    visits = []
    for planet in SLOW_PLANETS:
        visits.extend(visits_of(planet, sign_index, year))
    months = []
    for month in range(1, 13):
        middle = date(year, month, 15)
        helpful = [
            visit.planet for visit in visits if visit.helpful
            and any(first <= middle <= last for first, last in visit.spans)
        ]
        months.append(MonthSupport(date(year, month, 1), tuple(helpful)))
    names = []
    for visit in visits:
        if visit.planet == "Saturn" and visit.house in SATURN_NAMES:
            names.append((*SATURN_NAMES[visit.house], visit.spans))
    return RashiYear(
        sign_index, year, tuple(visits), tuple(months), tuple(names)
    )
