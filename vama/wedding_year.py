"""Wedding dates: every date of a longer stretch that keeps the old rules.

The rules, lists and hours are those of the wedding search in muhurta.py
(Muhurta Chintamani 6 and Kalaprakasika ch. 14). This file only asks them for
more than one person's 90 days:

- for nobody in particular: the rules of the sky, which are the same for all
  couples in one city;
- for two people: a time counts only if it is open for both birth stars and
  both Moon signs. Reading both people is what Muhurta Chintamani 6.12 asks.

Like muhurta.py it searches from sunrise to sunset only. Many weddings take
place in the evening, so a page that shows these dates has to say so.
"""

from collections import Counter
from dataclasses import dataclass, replace
from datetime import date, timedelta
from functools import lru_cache

from .matching import MoonPlace
from .muhurta import (
    Judgement, Person, Place, Window, find_windows, judge,
    offered_hours, part_spans, read_day, season_breaks, window_order,
    without_person,
)

WEDDING = "wedding"
# The rules about the season, in the order in which a page names them.
SEASON_RULES = (
    "chaturmas", "sun_sign", "lunar_month", "combust", "extra_month",
    "near_eclipse",
)
# A person whose own rules are taken out again (see without_person).
ANYBODY = Person(0, 0, 0)


@dataclass(frozen=True)
class WeddingDay:
    """One date that keeps every rule, with its best hours."""

    day: date
    window: Window


def person_of_moon(moon: MoonPlace) -> Person:
    """Takes the place of a birth Moon. Gives the person for the search.

    The lagna is not known here. For a wedding it only adds 3 points and
    never opens or closes a date, so the Moon sign stands in for it. Pages
    must not show the points of such a search.
    """
    return Person(moon.star, moon.sign, moon.sign)


def for_both(first: Judgement, second: Judgement) -> Judgement:
    """Takes what the rules say about one time for each of two people.

    Gives one answer: whatever speaks against it for one of them counts.
    """
    closed = first.closed
    for name in second.closed:
        if name not in closed:
            closed += (name,)
    breaks = first.breaks
    for name in second.breaks:
        if name not in breaks:
            breaks += (name,)
    return replace(
        first, closed=closed, breaks=breaks,
        score=min(first.score, second.score),
    )


def wedding_window(
    place: Place, day: date, people: tuple[Person, ...] = ()
) -> Window | None:
    """Takes a place, a date and nobody, one person or two people.

    Gives the best hours that keep every rule for all of them, or None.
    """
    read = read_day(place, day)
    judged = []
    for piece in read.pieces:
        if people:
            judgement = judge(WEDDING, people[0], read, piece)
            for person in people[1:]:
                judgement = for_both(
                    judgement, judge(WEDDING, person, read, piece)
                )
        else:
            judgement = without_person(judge(WEDDING, ANYBODY, read, piece))
        judged.append((piece, judgement))
    limits = offered_hours(WEDDING, place, day, False)
    good = []
    for window in find_windows(
        WEDDING, judged, limits, place.zone, part_spans(read)
    ):
        if not window.breaks:
            good.append(window)
    if not good:
        return None
    return min(good, key=window_order)


def wedding_days(
    place: Place, first: date, days: int, people: tuple[Person, ...] = ()
) -> list[WeddingDay]:
    """Takes a place, the first date, a number of days and the people.

    Gives every date that keeps all rules, in the order of the calendar.
    """
    dates = [first + timedelta(days=offset) for offset in range(days)]
    return wedding_days_among(place, dates, people)


def wedding_days_among(
    place: Place, dates: list[date], people: tuple[Person, ...] = ()
) -> list[WeddingDay]:
    """Takes a place, some dates and the people. Gives those of the dates
    that keep all rules."""
    found = []
    for day in dates:
        window = wedding_window(place, day, people)
        if window is not None:
            found.append(WeddingDay(day, window))
    return found


def month_reasons(
    place: Place, year: int, month: int, activity: str = WEDDING
) -> list[str]:
    """Takes a month. Gives the season rules that close at least half of its
    days, such as ["chaturmas", "sun_sign"], in the order of SEASON_RULES.
    """
    counted = Counter()
    day = date(year, month, 1)
    length = 0
    while day.month == month:
        read = read_day(place, day)
        middle = read.pieces[len(read.pieces) // 2]
        counted.update(season_breaks(activity, read, middle))
        length += 1
        day += timedelta(days=1)
    return [name for name in SEASON_RULES if counted[name] * 2 >= length]


@lru_cache(maxsize=2)
def wedding_year(
    place: Place, year: int
) -> tuple[tuple[tuple[WeddingDay, ...], tuple[str, ...]], ...]:
    """Takes a place and a year. Gives the twelve months, each with its dates
    and, for a month without any, the season rules that close it.

    The last ones are kept. The pages keep their own rows for longer (see
    vama_web/year_dates.py).
    """
    first = date(year, 1, 1)
    length = (date(year + 1, 1, 1) - first).days
    by_month = {month: [] for month in range(1, 13)}
    for found in wedding_days(place, first, length):
        by_month[found.day.month].append(found)
    months = []
    for month, dates in by_month.items():
        reasons = ()
        if not dates:
            reasons = tuple(month_reasons(place, year, month))
        months.append((tuple(dates), reasons))
    return tuple(months)
