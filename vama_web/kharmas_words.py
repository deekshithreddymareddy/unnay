"""The times of Kharmas as words, for its own page and the date pages."""

from datetime import datetime
from zoneinfo import ZoneInfo

from vama.constants import RASHIS
from vama.kharmas import Kharmas, kharmas_between
from vama.planet_rules import join_words

from .year_dates import clock

INDIA = ZoneInfo("Asia/Kolkata")


def moment_text(moment: datetime) -> str:
    """Takes a moment. Gives "14 January 2027, 9:10 PM" in Indian time."""
    local = moment.astimezone(INDIA)
    return f"{local.day} {local:%B %Y}, {clock(local)}"


def day_name(moment: datetime) -> str:
    """Takes a moment. Gives "14 January" in Indian time."""
    local = moment.astimezone(INDIA)
    return f"{local.day} {local:%B}"


def kharmas_row(kharmas: Kharmas, now: datetime) -> dict:
    """Takes a time of Kharmas and the time now. Gives its texts."""
    return {
        "name": f"{RASHIS[kharmas.sign_index]} Kharmas",
        "sign": RASHIS[kharmas.sign_index],
        "start": moment_text(kharmas.start), "end": moment_text(kharmas.end),
        "days": f"{day_name(kharmas.start)} to {day_name(kharmas.end)}",
        "now": kharmas.start <= now < kharmas.end,
    }


def running_until(sunrise: datetime, sunset: datetime) -> str:
    """Takes the daylight of a day. Gives the last day of the Kharmas that
    runs in it, such as "14 January", or ""."""
    for kharmas in kharmas_between(sunrise, sunset):
        return day_name(kharmas.end)
    return ""


def spans_text(spans, first: datetime, last: datetime) -> str:
    """Takes times with "start" and "end" and the borders of a year. Gives
    them in words, such as "until 14 January, from 15 March to 14 April and
    from 16 December"."""
    parts = []
    for span in spans:
        if span.start < first and span.end > last:
            parts.append("all year")
        elif span.start < first:
            parts.append(f"until {day_name(span.end)}")
        elif span.end > last:
            parts.append(f"from {day_name(span.start)}")
        else:
            parts.append(
                f"from {day_name(span.start)} to {day_name(span.end)}"
            )
    return join_words(parts)


def year_text(year: int) -> str:
    """Takes a year. Gives when it has Kharmas, in words."""
    first = datetime(year, 1, 1, tzinfo=INDIA)
    last = datetime(year + 1, 1, 1, tzinfo=INDIA)
    return spans_text(kharmas_between(first, last), first, last)
