"""The good dates of a year for one occasion, the same for everybody in a city.

The rules, lists and hours are those of the Muhurat Report (muhurta.py). Only
the rules about a person's own birth star, Moon and lagna are left out here,
because a public page does not know them. The report checks them.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache

from .kharmas import is_kharmas
from .muhurta import (
    HOME_KINDS, LISTS, Place, Window, window_without_person,
)
from .wedding_year import ANYBODY

HOME, NEW_HOME = HOME_KINDS


@dataclass(frozen=True)
class GoodDay:
    """One date that keeps every rule for the occasion."""

    day: date
    window: Window  # the best hours of the day
    first_choice: bool  # on the first list of the books for all four things
    # For moving into a home: the best hours by the stricter rules for a new
    # building, or None.
    new_home: Window | None
    # True in Kharmas, if many families wait with this occasion then.
    in_kharmas: bool = False


def is_first_choice(activity: str, window: Window) -> bool:
    """Takes an occasion and some hours. True if the star, tithi, weekday and
    rising sign are all on the books' first lists, not on the second ones."""
    lists = LISTS[activity]
    if window.start.weekday() not in lists.good_weekdays:
        return False
    return all(
        piece.star in lists.good_stars and piece.tithi in lists.good_tithis
        and piece.lagna in lists.good_lagnas
        for piece in window.pieces
    )


@lru_cache(maxsize=8)
def good_days(activity: str, place: Place, year: int) -> tuple[GoodDay, ...]:
    """Takes an occasion, a place and a year. Gives the dates, in order.

    The last ones are kept. The pages keep their own rows for longer (see
    vama_web/year_dates.py).
    """
    found = []
    day = date(year, 1, 1)
    while day.year == year:
        window = window_without_person(activity, ANYBODY, place, day)
        if window is not None:
            new_home = None
            if activity == HOME:
                new_home = window_without_person(
                    NEW_HOME, ANYBODY, place, day
                )
            found.append(GoodDay(
                day, window, is_first_choice(activity, window), new_home,
                is_kharmas(activity, window.piece.sun_sign),
            ))
        day += timedelta(days=1)
    return tuple(found)
