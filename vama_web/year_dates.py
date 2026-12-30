"""The good dates of a year in one city, as finished rows for the pages.

The dates are the same for every visitor. Reading the sky of 365 days takes
more than a second, and the pages for weddings, homes, vehicles, shops and
property all need the same 365 days. So one city and year is worked out in
one go, only once, and only one at a time: fifty visitors who come together
wait for one calculation, not for fifty. serve.py makes all cities ready in
the background (see downloads.py). Only the rows are kept, because the full
results would take ten times the memory.
"""

import calendar
import threading
import time
from datetime import date, datetime

from vama.constants import NAKSHATRAS
from vama.good_days import GoodDay, good_days
from vama.muhurta import Place, Window
from vama.panchang import tithi_name
from vama.waiting_times import EARLY, LATER, leo_part
from vama.wedding_year import WEDDING, WeddingDay, month_reasons, wedding_year

# The occasions of vama/good_days.py that have pages (see muhurat_pages.py).
ACTIVITIES = ("home", "vehicle", "business", "property", "naming", "job")

# Why a month has no dates, in the words of the page.
REASON_WORDS = {
    "chaturmas": "Chaturmas runs",
    "sun_sign": "the Sun is in another sign",
    "lunar_month": "the lunar month is not on the list",
    "combust": "Jupiter or Venus is hidden by the Sun",
    "extra_month": "an extra lunar month is running",
    "near_eclipse": "an eclipse is near",
}
# The mark of a wedding date while Jupiter is in Leo (waiting_times.py).
LEO_NOTES = {
    EARLY: "Jupiter in early Leo", LATER: "Jupiter in Leo", "": "",
}
NO_DAY_TEXT = "no day keeps every rule between sunrise and sunset"

# Place and year to the months of each occasion.
kept_years: dict[tuple[Place, int], dict[str, list[dict]]] = {}
kept_lock = threading.Lock()
# Between two cities the background work lets waiting visitors go first.
PAUSE = 0.1


# --- Rows --------------------------------------------------------------------

def clock(moment: datetime) -> str:
    """Takes a moment. Gives "9:05 AM"."""
    return f"{moment:%I:%M %p}".lstrip("0")


def day_row(day: date, window: Window) -> dict:
    """Takes a date and its best hours. Gives the texts for its row."""
    piece = window.piece
    return {
        "iso": day.isoformat(),
        "date": f"{day.day} {day:%B %Y}",
        "short": f"{day.day} {day:%B}",
        "weekday": f"{day:%A}",
        "hours": f"{clock(window.start)} to {clock(window.end)}",
        "star": NAKSHATRAS[piece.star],
        "tithi": tithi_name(piece.tithi),
    }


def date_row(found: GoodDay) -> dict:
    """Takes a date. Gives the texts of its row, with a note if it also suits
    a newly built home, whose best hours can be others, or if it falls in
    Kharmas."""
    row = day_row(found.day, found.window)
    row["note"] = ""
    if found.in_kharmas:
        row["note"] = "In Kharmas"
    if found.new_home is not None:
        hours = day_row(found.day, found.new_home)["hours"]
        note = f"For a newly built home: {hours}"
        if hours == row["hours"]:
            note = "Also for a newly built home"
        row["note"] = f"{row['note']}. {note}" if row["note"] else note
    return row


def reason_texts(names: list[str]) -> list[str]:
    """Takes the season rules that close a month. Gives their words."""
    return [REASON_WORDS[name] for name in names] or [NO_DAY_TEXT]


def wedding_row(place: Place, found: WeddingDay) -> dict:
    """Takes a place and a wedding date. Gives the texts of its row, with a
    note while Jupiter is in Leo."""
    row = day_row(found.day, found.window)
    row["note"] = LEO_NOTES[leo_part(place, found.day)]
    return row


def wedding_months(
    place: Place,
    months: tuple[tuple[tuple[WeddingDay, ...], tuple[str, ...]], ...],
) -> list[dict]:
    """Takes a place and its result of wedding_year. Gives the twelve
    months."""
    return [
        {"name": calendar.month_name[number],
         "rows": [wedding_row(place, found) for found in dates],
         "why": reason_texts(list(reasons))}
        for number, (dates, reasons) in enumerate(months, 1)
    ]


def occasion_months(activity: str, place: Place, year: int) -> list[dict]:
    """Takes an occasion, a place and a year.

    Gives the twelve months: first the dates that are the first choice of the
    books, then the others. A date in Kharmas is always among the others,
    because many families wait then.
    """
    months = []
    days = good_days(activity, place, year)
    for number in range(1, 13):
        inside = [found for found in days if found.day.month == number]
        first = [
            found for found in inside
            if found.first_choice and not found.in_kharmas
        ]
        month = {
            "name": f"{calendar.month_name[number]} {year}",
            "first": [date_row(item) for item in first],
            "others": [
                date_row(item) for item in inside if item not in first
            ],
            "why": [],
        }
        if not inside:
            month["why"] = reason_texts(
                month_reasons(place, year, number, activity)
            )
        months.append(month)
    return months


# --- One calculation for everybody -------------------------------------------

def months_of(activity: str, place: Place, year: int) -> list[dict]:
    """Takes an occasion, a place and a year. Gives its twelve months, which
    nobody may change."""
    key = (place, year)
    kept = kept_years.get(key)
    if kept is None:
        with kept_lock:
            # Another visitor may have asked for it in the meantime.
            kept = kept_years.get(key)
            if kept is None:
                kept = {WEDDING: wedding_months(
                    place, wedding_year(place, year)
                )}
                for name in ACTIVITIES:
                    kept[name] = occasion_months(name, place, year)
                kept_years[key] = kept
    return kept[activity]


def kept_months(activity: str, place: Place, year: int) -> list[dict]:
    """Takes the same as months_of. Gives the months only if they are ready,
    without working anything out."""
    return kept_years.get((place, year), {}).get(activity, [])


def open_wedding_dates(place: Place, year: int) -> list[date]:
    """Takes a place and a year. Gives the wedding dates of that year."""
    return [
        date.fromisoformat(row["iso"])
        for month in months_of(WEDDING, place, year) for row in month["rows"]
    ]


def make_dates_ready(places: list[Place], year: int) -> int:
    """Takes the places with pages and this year. Works out this year and the
    next one, and forgets the years that are over. Gives how many years of a
    city are kept."""
    for shown in (year, year + 1):
        for place in places:
            if (place, shown) not in kept_years:
                months_of(WEDDING, place, shown)
                time.sleep(PAUSE)
    with kept_lock:
        for key in list(kept_years):
            if key[1] < year:
                del kept_years[key]
    return len(kept_years)
