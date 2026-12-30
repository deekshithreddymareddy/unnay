"""The block about weddings on the first page.

Families look for a match and a date in the weeks before the weddings, and the
two dearest reports are about marriage. So the first page names the next good
wedding dates and leads to the free checks for two people.

The block shows real dates only: it is there while enough of them lie ahead,
and it goes away by itself when weddings wait (Chaturmas, or while Jupiter is
in Leo, when many families hold none). It has no countdown. From 15 November
to 14 January the first page is about the new year instead (rashifal.py).
"""

from datetime import date, timedelta

from vama.muhurta import Place
from vama.wedding_year import WEDDING

from .year_dates import kept_months

DAYS_AHEAD = 75
DATES_SHOWN = 6
# With fewer dates than this ahead, it is no season.
FEWEST = 4


def is_new_year_time(today: date) -> bool:
    """Takes the date in India. True from 15 November to 14 January."""
    return today >= date(today.year, 11, 15) or today < date(
        today.year, 1, 15
    )


def coming_dates(place: Place, today: date) -> list[dict]:
    """Takes a place and today. Gives the rows of the wedding dates of the
    next DAYS_AHEAD days, without those that many families leave out.

    The dates of a year take a second or two to work out, and nobody should
    wait for the first page. So it uses only what is ready, which serve.py
    sees to right after a start.
    """
    last = today + timedelta(days=DAYS_AHEAD)
    found = []
    for year in range(today.year, last.year + 1):
        for month in kept_months(WEDDING, place, year):
            for row in month["rows"]:
                day = date.fromisoformat(row["iso"])
                if today < day <= last and not row["note"]:
                    found.append(
                        row | {"year": year, "brief": f"{day.day} {day:%b}"}
                    )
    return found


def wedding_season(place: Place, today: date) -> list[dict]:
    """Takes a place and today. Gives the rows of the next few dates for the
    first page, or none outside the season."""
    if is_new_year_time(today):
        return []
    found = coming_dates(place, today)
    return found[:DATES_SHOWN] if len(found) >= FEWEST else []
