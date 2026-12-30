"""Where the planets go in the coming years: sign changes, turns and moons.

Everything here is the same for everyone, so each year is worked out once and
kept. All moments are in UTC and come from Swiss Ephemeris.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from . import ephemeris
from .sade_sati import Stay

ONE_SECOND = 1 / 86400  # in days

# How many days to jump ahead in the search. No planet can pass through a
# whole sign in that time. A planet that enters a sign and turns back within
# one step could be missed, so the steps are small.
STEP_DAYS = {
    "Sun": 5.0, "Moon": 0.5, "Mars": 2.0, "Mercury": 1.0, "Jupiter": 2.0,
    "Venus": 1.0, "Saturn": 2.0, "Rahu": 5.0, "Ketu": 5.0,
}
# The planets that seem to turn back in the sky. Rahu and Ketu always move
# backwards in our charts, so they have no turns.
TURNING = ("Mercury", "Venus", "Mars", "Jupiter", "Saturn")

NEW_MOON = "new moon"
FULL_MOON = "full moon"


@dataclass(frozen=True)
class SignChange:
    """The moment when a planet enters a sign."""

    planet: str
    moment: datetime
    sign_index: int  # the sign it enters, 0 = Aries


@dataclass(frozen=True)
class Turn:
    """The moment when a planet starts to move backwards or forwards."""

    planet: str
    moment: datetime
    backwards: bool
    sign_index: int


@dataclass(frozen=True)
class MoonDay:
    """A new moon or a full moon, with the sign of the Moon."""

    kind: str
    moment: datetime
    sign_index: int


def sign_at(julian_day: float, planet: str) -> int:
    """Takes a Julian day and a planet. Gives the planet's sign, 0 to 11."""
    longitude = ephemeris.sidereal_longitude(julian_day, planet)
    return int(longitude // 30) % 12


def year_limits(year: int) -> tuple[float, float]:
    """Takes a year. Gives its first moment and that of the next year.

    Both are Julian days in UTC.
    """
    start = ephemeris.julian_day(datetime(year, 1, 1))
    end = ephemeris.julian_day(datetime(year + 1, 1, 1))
    return start, end


# --- Sign changes ----------------------------------------------------------

def exact_sign_change(
    planet: str, before: float, after: float, old_sign: int
) -> float:
    """Takes a Julian day before and one after a planet leaves its old sign.

    Halves the time between them until it is less than a second, and gives the
    first moment in the new sign.
    """
    while after - before > ONE_SECOND:
        middle = (before + after) / 2
        if sign_at(middle, planet) == old_sign:
            before = middle
        else:
            after = middle
    return after


@lru_cache(maxsize=None)
def sign_changes_in_year(planet: str, year: int) -> tuple[SignChange, ...]:
    """Takes a planet and a year. Gives its sign changes in that year."""
    day, last_day = year_limits(year)
    changes = []
    sign = sign_at(day, planet)
    while day < last_day:
        next_day = min(day + STEP_DAYS[planet], last_day)
        next_sign = sign_at(next_day, planet)
        if next_sign != sign:
            change = exact_sign_change(planet, day, next_day, sign)
            changes.append(SignChange(
                planet, ephemeris.moment_from_julian_day(change), next_sign
            ))
        day = next_day
        sign = next_sign
    return tuple(changes)


def sign_changes(
    planet: str, start: datetime, end: datetime
) -> list[SignChange]:
    """Takes a planet and two moments. Gives its sign changes between them."""
    found = []
    for year in range(to_utc(start).year, to_utc(end).year + 1):
        for change in sign_changes_in_year(planet, year):
            if start <= change.moment < end:
                found.append(change)
    return found


def stays(planet: str, start: datetime, end: datetime) -> list[Stay]:
    """Takes a planet and two moments. Gives its stay in each sign.

    The first stay begins at "start" and the last one stops at "end", even if
    the planet was in that sign before or goes on after it.
    """
    sign = sign_at(ephemeris.julian_day(to_utc(start)), planet)
    result = []
    since = start
    for change in sign_changes(planet, start, end):
        if change.moment > since:
            result.append(Stay(sign, since, change.moment))
        since = change.moment
        sign = change.sign_index
    if since < end:
        result.append(Stay(sign, since, end))
    return result


def moves_back(planet: str, moment: datetime) -> bool:
    """Takes a planet and a moment. Gives True if it moves backwards then."""
    day = ephemeris.julian_day(to_utc(moment))
    return ephemeris.longitude_and_speed(day, planet)[1] < 0


def entry_words(planet: str, moment: datetime) -> str:
    """Takes a planet and the moment at which it changes its sign. Gives
    "enters", or "goes back into" for a planet that is moving backwards then.

    Rahu and Ketu always move backwards, so for them it is "enters".
    """
    if planet in TURNING and moves_back(planet, moment):
        return "goes back into"
    return "enters"


# --- Turns: retrograde and direct ------------------------------------------

@lru_cache(maxsize=None)
def turns_in_year(planet: str, year: int) -> tuple[Turn, ...]:
    """Takes a planet and a year. Gives when it turns back and turns forward."""
    day, last_day = year_limits(year)
    turns = []
    backwards = ephemeris.longitude_and_speed(day, planet)[1] < 0
    while day < last_day:
        next_day = min(day + 1.0, last_day)
        next_backwards = (
            ephemeris.longitude_and_speed(next_day, planet)[1] < 0
        )
        if next_backwards != backwards:
            before = day
            after = next_day
            while after - before > ONE_SECOND:
                middle = (before + after) / 2
                speed = ephemeris.longitude_and_speed(middle, planet)[1]
                if (speed < 0) == backwards:
                    before = middle
                else:
                    after = middle
            turns.append(Turn(
                planet, ephemeris.moment_from_julian_day(after),
                next_backwards, sign_at(after, planet),
            ))
        day = next_day
        backwards = next_backwards
    return tuple(turns)


def turns(planet: str, start: datetime, end: datetime) -> list[Turn]:
    """Takes a planet and two moments. Gives its turns between them."""
    found = []
    for year in range(to_utc(start).year, to_utc(end).year + 1):
        for turn in turns_in_year(planet, year):
            if start <= turn.moment < end:
                found.append(turn)
    return found


# --- New and full moons ----------------------------------------------------

def moon_ahead(julian_day: float) -> float:
    """Takes a Julian day. Gives how far the Moon is ahead of the Sun.

    0 degrees is a new moon and 180 degrees is a full moon.
    """
    moon = ephemeris.sidereal_longitude(julian_day, "Moon")
    sun = ephemeris.sidereal_longitude(julian_day, "Sun")
    return (moon - sun) % 360


@lru_cache(maxsize=None)
def moon_days_in_year(year: int) -> tuple[MoonDay, ...]:
    """Takes a year. Gives all its new moons and full moons in order."""
    day, last_day = year_limits(year)
    found = []
    # 0 while the Moon grows, 1 while it gets smaller.
    half = int(moon_ahead(day) // 180)
    while day < last_day:
        next_day = min(day + 1.0, last_day)
        next_half = int(moon_ahead(next_day) // 180)
        if next_half != half:
            before = day
            after = next_day
            while after - before > ONE_SECOND:
                middle = (before + after) / 2
                if int(moon_ahead(middle) // 180) == half:
                    before = middle
                else:
                    after = middle
            kind = NEW_MOON
            if next_half == 1:
                kind = FULL_MOON
            found.append(MoonDay(
                kind, ephemeris.moment_from_julian_day(after),
                sign_at(after, "Moon"),
            ))
        day = next_day
        half = next_half
    return tuple(found)


def moon_days(start: datetime, end: datetime) -> list[MoonDay]:
    """Takes two moments. Gives the new and full moons between them."""
    found = []
    for year in range(to_utc(start).year, to_utc(end).year + 1):
        for moon_day in moon_days_in_year(year):
            if start <= moon_day.moment < end:
                found.append(moon_day)
    return found


def to_utc(moment: datetime) -> datetime:
    """Takes a moment with any time zone. Gives the same moment in UTC."""
    return moment.astimezone(timezone.utc)


def days_between(first: datetime, second: datetime) -> float:
    """Takes two moments. Gives the days from the first to the second."""
    return (second - first) / timedelta(days=1)
