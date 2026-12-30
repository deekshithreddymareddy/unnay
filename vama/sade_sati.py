"""Sade Sati: Saturn's walk through the three signs around the birth Moon.

It starts when Saturn enters the sign before the Moon's sign, and ends when it
leaves the sign after it. That takes about seven and a half years and comes
back about every 30 years.

Old books describe Saturn in each of these signs, for example Phaladeepika
26.22-23. The name Sade Sati, for the three together, is later tradition.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, tzinfo
from functools import lru_cache

from . import ephemeris
from .chart import Chart
from .constants import SIGNS
from .dasha import exact_date

LAST_AGE = 100
YEAR = timedelta(days=365.25)

# No cycle is this long, so a cycle that runs at birth began after birth minus
# this time.
LONGEST_CYCLE = 10 * YEAR
# Saturn turns back once a year and can leave the three signs for some months.
# The time between two cycles is more than 20 years.
LONGEST_TURN = 2 * YEAR

# Saturn never moves faster than this, seen from the Earth.
FASTEST = 0.14  # degrees in a day
SHORTEST_STEP = 1.0  # days
ONE_SECOND = 1 / 86400  # in days

# How far the sign is from the Moon's sign, the name and a short meaning.
PHASES = (
    (-1, "Rising", "Saturn is in the sign before your Moon sign. It is read "
                   "as a time to finish old duties and to plan quietly."),
    (0, "Peak", "Saturn is in your Moon sign. It is read as the busiest part, "
                "with more responsibility and slower results."),
    (1, "Setting", "Saturn is in the sign after your Moon sign. It is read as "
                   "a time when things settle step by step."),
)

NOT_NOW = "Not now"
BREAK_NOW = "Short break now"

NOTE = (
    "It comes back about every 30 years, so about a quarter of a long life "
    "falls in it. Many people do well in it. Traditionally it is read as a "
    "time of duty, patience and slower results."
)
BACKGROUND = (
    "Old books such as Phaladeepika (chapter 26) describe Saturn in the 12th, "
    "1st and 2nd sign from the birth Moon one by one. The name Sade Sati, "
    "which means seven and a half, came later. Some astrologers count by "
    "degrees from the Moon instead of whole signs, which gives other dates."
)


@dataclass(frozen=True)
class Stay:
    """One unbroken stay of Saturn in a sign."""

    sign_index: int
    start: datetime
    end: datetime

    def contains(self, moment: datetime) -> bool:
        """Takes a moment. Gives True if Saturn is in the sign then."""
        return self.start <= moment < self.end


@dataclass(frozen=True)
class Cycle:
    """One Sade Sati, with every stay of Saturn in the three signs."""

    start: datetime
    end: datetime
    stays: tuple[Stay, ...]


# --- Where Saturn is -------------------------------------------------------

def sign_of(longitude: float) -> int:
    """Takes a longitude. Gives its sign, 0 to 11."""
    return int(longitude // 30) % 12


def safe_step(longitude: float) -> float:
    """Takes Saturn's longitude. Gives a number of days to jump ahead.

    Even at its fastest Saturn cannot leave its sign in that time. Close to the
    edge of a sign it is SHORTEST_STEP, and then it can.
    """
    inside = longitude % 30
    to_edge = min(inside, 30 - inside)
    return max(to_edge / FASTEST, SHORTEST_STEP)


def exact_change(before: float, after: float, old_sign: int) -> float:
    """Takes a Julian day before and one after Saturn leaves its old sign.

    Halves the time between them until it is less than a second, and gives the
    first moment in the new sign.
    """
    while after - before > ONE_SECOND:
        middle = (before + after) / 2
        longitude = ephemeris.sidereal_longitude(middle, "Saturn")
        if sign_of(longitude) == old_sign:
            before = middle
        else:
            after = middle
    return after


# The table is the same for everyone, so it is kept. It holds 60 decades at
# most. lru_cache is safe when several pages are made at the same time.
@lru_cache(maxsize=None)
def changes_in_decade(first_year: int) -> tuple[tuple[datetime, int], ...]:
    """Takes a year such as 2010. Gives Saturn's sign changes in ten years.

    Each one is the moment in UTC and the sign that Saturn enters.
    """
    # The planet data does not reach further than these two years.
    start_year = max(first_year, ephemeris.FIRST_YEAR)
    end_year = min(first_year + 10, ephemeris.LAST_YEAR + 1)
    day = ephemeris.julian_day(datetime(start_year, 1, 1))
    last_day = ephemeris.julian_day(datetime(end_year, 1, 1))

    changes = []
    longitude = ephemeris.sidereal_longitude(day, "Saturn")
    while day < last_day:
        sign = sign_of(longitude)
        next_day = min(day + safe_step(longitude), last_day)
        longitude = ephemeris.sidereal_longitude(next_day, "Saturn")
        next_sign = sign_of(longitude)
        if next_sign != sign:
            change = exact_change(day, next_day, sign)
            moment = ephemeris.moment_from_julian_day(change)
            changes.append((moment, next_sign))
        day = next_day
    return tuple(changes)


def saturn_stays(start: datetime, end: datetime) -> list[Stay]:
    """Takes two moments. Gives Saturn's stays in all signs.

    Whole decades are used, so the list can be longer than asked for. A stay
    that goes on at either end of the list is left out, so ask for at least
    three years more on both sides.
    """
    first_decade = max(start.year, ephemeris.FIRST_YEAR) // 10 * 10
    last_decade = min(end.year, ephemeris.LAST_YEAR) // 10 * 10
    changes = []
    for decade in range(first_decade, last_decade + 1, 10):
        changes.extend(changes_in_decade(decade))

    stays = []
    for (moment, sign), (next_moment, _) in zip(changes, changes[1:]):
        stays.append(Stay(sign, moment, next_moment))
    return stays


# --- The cycles of one person ----------------------------------------------

def signs_around(moon_sign: int) -> list[int]:
    """Takes a Moon sign, 0 to 11. Gives the sign before it, the sign itself
    and the sign after it."""
    return [(moon_sign + distance) % 12 for distance, _, _ in PHASES]


def three_signs(chart: Chart) -> list[int]:
    """Takes a chart. Gives the signs before, of and after the birth Moon."""
    return signs_around(chart.planets["Moon"].point.sign_index)


def group_stays(stays: list[Stay], signs: list[int]) -> list[Cycle]:
    """Takes stays of Saturn in order, and some signs next to each other.

    Gives the stays in these signs, those of one round of Saturn together.
    The first and the last group can lack some stays at the end of the list.
    """
    groups = []
    for stay in stays:
        if stay.sign_index not in signs:
            continue
        # After a short turn outside the signs the cycle goes on.
        if groups and stay.start - groups[-1][-1].end < LONGEST_TURN:
            groups[-1].append(stay)
        else:
            groups.append([stay])
    return [
        Cycle(group[0].start, group[-1].end, tuple(group)) for group in groups
    ]


def find_cycles(chart: Chart, now: datetime | None = None) -> list[Cycle]:
    """Takes a chart. Gives every Sade Sati from birth to age 100.

    For someone who is older than that at the moment "now", it goes on until
    then.

    A cycle that was running at birth is given in full, with its start before
    birth. Our planet data begins in 1801 and ends in 2398, so cycles near
    those years can be missing.
    """
    birth = chart.utc_time
    last_start = birth + LAST_AGE * YEAR
    if now is not None and now > last_start:
        last_start = now
    all_stays = saturn_stays(
        birth - LONGEST_CYCLE, last_start + LONGEST_CYCLE
    )
    return [
        cycle for cycle in group_stays(all_stays, three_signs(chart))
        if cycle.end > birth and cycle.start < last_start
    ]


def cycle_state(cycle: Cycle, now: datetime) -> str:
    """Takes a cycle and the current time. Gives "past", "now" or "future"."""
    if cycle.end <= now:
        return "past"
    if cycle.start <= now:
        return "now"
    return "future"


# --- Texts for the page ----------------------------------------------------

def phase_rows(
    chart: Chart, cycle: Cycle, now: datetime, zone: tzinfo
) -> list[dict]:
    """Takes a cycle. Gives its three phases, each with all its stays."""
    rows = []
    for (_, name, meaning), sign in zip(PHASES, three_signs(chart)):
        stays = []
        for stay in cycle.stays:
            if stay.sign_index == sign:
                stays.append({
                    "start": exact_date(stay.start, zone),
                    "end": exact_date(stay.end, zone),
                    "current": stay.contains(now),
                    "before_birth": stay.end <= chart.utc_time,
                })
        rows.append({
            "phase": name,
            "sign": SIGNS[sign],
            "meaning": meaning,
            "stays": stays,
        })
    return rows


def cycle_row(chart: Chart, number: int, cycle: Cycle, now: datetime) -> dict:
    """Takes a cycle and its number. Gives everything the page shows of it."""
    zone = chart.local_time.tzinfo
    start_year = cycle.start.astimezone(zone).year
    end_year = cycle.end.astimezone(zone).year
    return {
        "number": number,
        "start": exact_date(cycle.start, zone),
        "end": exact_date(cycle.end, zone),
        "state": cycle_state(cycle, now),
        "at_birth": cycle.start <= chart.utc_time,
        "years": f"{start_year} to {end_year}",
        "phases": phase_rows(chart, cycle, now, zone),
    }


def running_answer(chart: Chart, cycle: Cycle, now: datetime) -> dict:
    """Takes the cycle that runs now. Gives the short label and the text."""
    zone = chart.local_time.tzinfo
    cycle_end = exact_date(cycle.end, zone)
    signs = three_signs(chart)

    for stay in cycle.stays:
        if stay.contains(now):
            phase = PHASES[signs.index(stay.sign_index)][1]
            return {
                "result": f"{phase} phase now",
                "now_text": (
                    f"You are in the {phase.lower()} phase of Sade Sati. "
                    f"Saturn is in {SIGNS[stay.sign_index]} until "
                    f"{exact_date(stay.end, zone)}, and this Sade Sati ends "
                    f"on {cycle_end}."
                ),
            }

    # Saturn turned back, or went ahead, and is outside for some months.
    for stay in cycle.stays:
        if stay.start > now:
            return {
                "result": BREAK_NOW,
                "now_text": (
                    "You are in a short break of Sade Sati. Saturn comes back "
                    f"to {SIGNS[stay.sign_index]} on "
                    f"{exact_date(stay.start, zone)}, and this Sade Sati ends "
                    f"on {cycle_end}."
                ),
            }
    raise ValueError("This cycle is not running now")


def answer_now(chart: Chart, cycles: list[Cycle], now: datetime) -> dict:
    """Takes all cycles. Gives where the person is now: label and text."""
    zone = chart.local_time.tzinfo
    last_past = None
    for cycle in cycles:
        state = cycle_state(cycle, now)
        if state == "now":
            return running_answer(chart, cycle, now)
        if state == "future":
            return {
                "result": NOT_NOW,
                "now_text": (
                    "You are not in Sade Sati now. The next one starts on "
                    f"{exact_date(cycle.start, zone)} and ends on "
                    f"{exact_date(cycle.end, zone)}."
                ),
            }
        last_past = cycle

    if last_past is None:
        return {"result": NOT_NOW, "now_text": "You are not in Sade Sati now."}
    # The list ends at age 100 or today. Never call this the last of a life.
    return {
        "result": NOT_NOW,
        "now_text": (
            "You are not in Sade Sati now. The most recent one ended on "
            f"{exact_date(last_past.end, zone)}."
        ),
    }


def answer_sade_sati(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the current time. Gives the whole answer."""
    cycles = find_cycles(chart, now)
    rows = []
    for number, cycle in enumerate(cycles, start=1):
        rows.append(cycle_row(chart, number, cycle, now))
    signs = []
    for sign in three_signs(chart):
        signs.append(SIGNS[sign])

    answer = answer_now(chart, cycles, now)
    return {
        "result": answer["result"],
        "now_text": answer["now_text"],
        "cycles": rows,
        "moon_sign": chart.planets["Moon"].point.sign,
        "signs": signs,
        "note": NOTE,
        "background": BACKGROUND,
    }
