"""Jupiter in Leo (Simhastha Guru) as words, for the pages of wedding dates.

The rule and its times are in vama/waiting_times.py. The pages keep the dates
in the list and mark them (year_dates.py), because families and almanacs
differ on it.
"""

from datetime import datetime
from functools import lru_cache

from vama.waiting_times import Span, early_leo_times, leo_times

from .kharmas_words import INDIA, day_name, spans_text


@lru_cache(maxsize=8)
def leo_year(year: int) -> dict | None:
    """Takes a year. Gives when Jupiter is in Leo in it, when in the first
    part of Leo, and the longest time without it. None for a year without
    Jupiter in Leo."""
    first = datetime(year, 1, 1, tzinfo=INDIA)
    last = datetime(year + 1, 1, 1, tzinfo=INDIA)
    times = leo_times(first, last)
    if not times:
        return None
    return {
        "times": spans_text(times, first, last),
        "early": spans_text(early_leo_times(first, last), first, last),
        "free": free_text(times, first, last),
    }


def free_text(times: tuple[Span, ...], first: datetime, last: datetime) -> str:
    """Takes the times with Jupiter in Leo and the borders of a year. Gives
    the longest time of the year without it, such as "between 25 January and
    26 June"."""
    free = []
    since = first
    for span in times:
        if span.start > since:
            free.append((since, span.start))
        since = max(since, span.end)
    if since < last:
        free.append((since, last))
    begins, ends = max(free, key=lambda item: item[1] - item[0])
    if begins == first:
        return f"until {day_name(ends)}"
    if ends == last:
        return f"from {day_name(begins)}"
    return f"between {day_name(begins)} and {day_name(ends)}"
