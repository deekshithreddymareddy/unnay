"""The panchang of one day in one place, and how the day suits a birth star.

It uses the same sky, hours and tables as the Muhurat Report (muhurta.py), so
a free page and a paid report never name two different Rahu Kaals.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache

from .constants import NAKSHATRAS, SIGNS
from .muhurta import (
    DAY_PARTS, LUNAR_MONTHS, SECOND, WEDNESDAY, Day, Person, Place,
    abhijit_times, daylight, durmuhurtam_spans, local_time,
    lunar_month, moon_points, panchang_changes_between, panchang_state,
    part_times, tara_is_closed, tara_of, varjyam_spans,
)
from .panchang import YOGAS, karana_name, tithi_name
from .planet_rules import count_houses

# The seven kinds of Choghadiya, in the order in which they follow each other
# by day and by night. This is a custom of Gujarat, Rajasthan and the north;
# no classical verse was found. The order and the first part of each weekday
# were compared with the tables of drikpanchang.com and jagannathhora.com on
# 24 December 2026.
DAY_ORDER = ("Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog")
NIGHT_ORDER = ("Shubh", "Amrit", "Char", "Rog", "Kaal", "Labh", "Udveg")
# The first part for Monday to Sunday.
DAY_STARTS = ("Amrit", "Rog", "Labh", "Shubh", "Char", "Kaal", "Udveg")
NIGHT_STARTS = ("Char", "Kaal", "Udveg", "Amrit", "Rog", "Labh", "Shubh")
# What each kind is used for: (level, words).
CHOGHADIYA = {
    "Amrit": ("good", "any beginning"),
    "Shubh": ("good", "ceremonies and beginnings"),
    "Labh": ("good", "trade and learning"),
    "Char": ("fair", "travel and movement"),
    "Udveg": ("plain", "official work"),
    "Kaal": ("plain", "routine work"),
    "Rog": ("plain", "work already under way"),
}
PARTS = 8  # of the daylight, and again of the night

# The tithis that many people wait for, by their number from 1 to 30.
WAITED_FOR = {
    11: "Ekadashi, bright half", 15: "Purnima, the full Moon",
    19: "Sankashti Chaturthi", 26: "Ekadashi, dark half",
    30: "Amavasya, the new Moon",
}
# The list of them covers a little more than one lunar month.
DAYS_COMING = 31


@dataclass(frozen=True)
class Span:
    """Something that lasts from one moment to another, in local time."""

    name: str
    start: datetime
    end: datetime
    kind: int = 0  # the number of the tithi, star or karana, if it has one


@dataclass(frozen=True)
class DailyPanchang:
    """One day, from its sunrise to the next one."""

    day: date
    sunrise: datetime
    sunset: datetime
    next_sunrise: datetime
    lunar_month: str  # counted to the new Moon, as in the south and west
    lunar_month_north: str  # counted to the full Moon
    extra_month: bool
    bright_half: bool
    tithis: tuple[Span, ...]
    stars: tuple[Span, ...]
    yogas: tuple[Span, ...]
    karanas: tuple[Span, ...]
    moon_signs: tuple[Span, ...]
    rahu: Span
    yamaganda: Span
    gulika: Span
    abhijit: Span | None  # None on a Wednesday
    durmuhurtams: tuple[Span, ...]
    varjyams: tuple[Span, ...]
    day_choghadiya: tuple[Span, ...]
    night_choghadiya: tuple[Span, ...]


@dataclass(frozen=True)
class StarView:
    """How a part of the day stands to one birth star or Moon sign."""

    span: Span
    count: int  # the tara, 1 to 9, or the place of the Moon, 1 to 12
    suits: bool  # True if it is on the lists for a new beginning


# --- The parts of the day ----------------------------------------------------

def tithi_at(state: tuple) -> int:
    """Takes a panchang_state. Gives the tithi, 1 to 30."""
    return (state[0] + 1) // 2


def star_at(state: tuple) -> int:
    """Takes a panchang_state. Gives the Moon's star, 0 to 26."""
    return state[3] // 4


def sign_at(state: tuple) -> int:
    """Takes a panchang_state. Gives the Moon's sign, 0 to 11."""
    return state[3] // 9


def runs(
    start: float, end: float, read: Callable[[tuple], int],
    name: Callable[[int], str], zone: str,
) -> tuple[Span, ...]:
    """Takes two Julian days, what to read from the sky and how to name it.

    Gives everything that runs between them. The first span begins at "start",
    the last one ends when it really ends, which can be after "end".
    """
    spans = []
    since = start
    current = read(panchang_state(start + SECOND))
    for moment in panchang_changes_between(start, end + 3):
        found = read(panchang_state(moment + SECOND))
        if found == current:
            continue
        spans.append(Span(
            name(current), local_time(since, zone), local_time(moment, zone),
            current,
        ))
        since, current = moment, found
        if moment >= end:
            break
    return tuple(spans)


def choghadiya(
    order: tuple[str, ...], first: str, start: float, end: float, zone: str
) -> tuple[Span, ...]:
    """Takes an order, its first kind and the day or night. Gives 8 parts."""
    begin = order.index(first)
    length = (end - start) / PARTS
    spans = []
    for part in range(PARTS):
        spans.append(Span(
            order[(begin + part) % len(order)],
            local_time(start + part * length, zone),
            local_time(start + (part + 1) * length, zone),
        ))
    return tuple(spans)


@lru_cache(maxsize=200)
def daily_panchang(place: Place, day: date) -> DailyPanchang:
    """Takes a place and a date. Gives its panchang."""
    zone = place.zone
    sunrise, sunset, has_sun = daylight(place, day)
    next_sunrise, _, _ = daylight(place, day + timedelta(days=1))
    # The hours of muhurta.py need only these fields of a Day.
    hours = Day(
        day=day, weekday=day.weekday(), sunrise=sunrise, sunset=sunset,
        has_sun=has_sun, pieces=(), combust=(), jupiter_in_leo=False,
        eclipse="",
    )

    def span(name: str, times: tuple[float, float]) -> Span:
        """Takes a name and two Julian days. Gives them in local time."""
        start, end = times
        return Span(name, local_time(start, zone), local_time(end, zone))

    tithis = runs(sunrise, next_sunrise, tithi_at, tithi_name, zone)
    month, full_moon_month, extra = lunar_month(
        local_time(sunrise, zone), tithis[0].kind
    )
    abhijit = None
    if hours.weekday != WEDNESDAY:
        abhijit = span("Abhijit", abhijit_times(hours))
    parts = {
        name: span(name, part_times(hours, name)) for name in DAY_PARTS
    }
    return DailyPanchang(
        day=day, sunrise=local_time(sunrise, zone),
        sunset=local_time(sunset, zone),
        next_sunrise=local_time(next_sunrise, zone),
        lunar_month=LUNAR_MONTHS[month],
        lunar_month_north=LUNAR_MONTHS[full_moon_month], extra_month=extra,
        bright_half=tithis[0].kind <= 15, tithis=tithis,
        stars=runs(
            sunrise, next_sunrise, star_at, NAKSHATRAS.__getitem__, zone
        ),
        yogas=runs(
            sunrise, next_sunrise, lambda state: state[1],
            lambda number: YOGAS[number - 1], zone,
        ),
        karanas=runs(
            sunrise, next_sunrise, lambda state: state[0], karana_name, zone
        ),
        moon_signs=runs(
            sunrise, next_sunrise, sign_at, SIGNS.__getitem__, zone
        ),
        rahu=parts["rahu"], yamaganda=parts["yamaganda"],
        gulika=parts["gulika"], abhijit=abhijit,
        durmuhurtams=tuple(
            span("Durmuhurtam", times)
            for times in durmuhurtam_spans(place, hours)
        ),
        varjyams=tuple(
            span("Varjyam", (start, end))
            for _, start, end in varjyam_spans(sunrise, next_sunrise)
        ),
        day_choghadiya=choghadiya(
            DAY_ORDER, DAY_STARTS[hours.weekday], sunrise, sunset, zone
        ),
        night_choghadiya=choghadiya(
            NIGHT_ORDER, NIGHT_STARTS[hours.weekday], sunset, next_sunrise,
            zone,
        ),
    )


# --- For one birth star, and what comes next ---------------------------------

def star_views(person: Person, panchang: DailyPanchang) -> tuple:
    """Takes a person and a day. Gives the tara of each star of the day
    (MC 4.11-13) and the place of the Moon in each sign (MC 4.1-4)."""
    taras = []
    for span in panchang.stars:
        tara, cycle = tara_of(person.star, span.kind)
        # In the second round one quarter of the star is closed. Here the
        # whole star counts as closed then, to stay on the careful side.
        closed = any(tara_is_closed(tara, cycle, pada) for pada in range(1, 5))
        taras.append(StarView(span, tara, not closed))
    moons = []
    for span in panchang.moon_signs:
        house = count_houses(person.moon_sign, span.kind)
        points = moon_points(house, panchang.tithis[0].kind)
        moons.append(StarView(span, house, points > 0))
    return tuple(taras), tuple(moons)


@lru_cache(maxsize=60)
def coming_tithis(place: Place, day: date) -> tuple[Span, ...]:
    """Takes a place and a date. Gives the next tithis of WAITED_FOR, with
    the moments when they begin and end."""
    start, _, _ = daylight(place, day)
    found = []
    for span in runs(
        start, start + DAYS_COMING, tithi_at, tithi_name, place.zone
    )[1:]:
        if span.kind in WAITED_FOR:
            found.append(Span(
                WAITED_FOR[span.kind], span.start, span.end, span.kind
            ))
    return tuple(found)
