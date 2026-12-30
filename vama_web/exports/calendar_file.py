"""Calendar files (.ics, RFC 5545), above all that of the Year Ahead Report.

Everything in that one is read from the saved report, so the calendar always
says the same as the report that was bought. It holds no name, no birth detail
and no address of the order, because people share their calendars. The entries
are for whole days, have no alarm and do not make a day look busy. The free
pages for Ekadashi, Purnima and Amavasya use calendar_bytes() too
(fast_pages.py).
"""

import re
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256

from vama.brand import SITE_NAME
from vama.reports.base import Report

LINE_BYTES = 73  # a line may have 75 bytes; the next ones start with a space
DATED = re.compile(r"(\d{1,2} [A-Z][a-z]+ \d{4}): (.+)")
BIRTHDAY = re.compile(r"Your personal new year: (\d{1,2} [A-Z][a-z]+ \d{4})")
NOTE = (f"From your Year Ahead Report by {SITE_NAME}. Astrology is a "
        "tradition, not a forecast that science has confirmed.")


def escape(text: str) -> str:
    """Takes a text. Gives it with the signs that the format reserves
    marked."""
    for sign in ("\\", ";", ","):
        text = text.replace(sign, "\\" + sign)
    return text.replace("\n", "\\n")


def fold(line: str) -> str:
    """Takes one line. Gives it in pieces that are short enough, without
    cutting a letter in two."""
    pieces = [""]
    for letter in line:
        if len((pieces[-1] + letter).encode()) > LINE_BYTES:
            pieces.append("")
        pieces[-1] += letter
    return "\r\n ".join(pieces)


def read_day(text: str) -> date:
    """Takes "5 January 2027". Gives the date."""
    return datetime.strptime(text, "%d %B %Y").date()


def find_section(report: Report, section_id: str) -> dict | None:
    """Gives the section of a report with this id, or None."""
    for item in report.sections:
        if item["id"] == section_id:
            return item
    return None


def month_entries(report: Report) -> list[tuple[date, str, str]]:
    """Gives one entry for the first day of each month: the support for love,
    work and money, the theme, and the plans that fit the month."""
    plans: dict[str, list[str]] = {}
    fits = find_section(report, "fits")
    for name, month, _ in fits["table"]["rows"] if fits else ():
        plans.setdefault(month, []).append(name)
    entries = []
    for month, love, work, money, theme in (
        find_section(report, "answer")["table"]["rows"]
    ):
        text = (f"Love: {love.lower()}. Work: {work.lower()}. "
                f"Money: {money.lower()}.\nTheme: {theme}.")
        for name in plans.get(month, ()):
            text += f"\nA good month for this plan: {name}."
        entries.append((read_day(f"1 {month}"), f"{month}: {theme}", text))
    return entries


def dated_entries(report: Report) -> list[tuple[date, str, str]]:
    """Gives an entry for each larger change in the sky or in the dashas, and
    for the birthday in the zodiac."""
    entries = []
    for item in report.sections:
        if not item["id"].startswith("quarter-"):
            continue
        for line in item["when"]:
            found = DATED.fullmatch(line)
            if found:
                words = found[2].rstrip(".")
                entries.append((
                    read_day(found[1]), words[0].upper() + words[1:],
                    "A larger change of your year.",
                ))
    birthday = find_section(report, "birthday")
    for line in birthday["when"] if birthday else ():
        found = BIRTHDAY.match(line)
        if found:
            entries.append((
                read_day(found[1]), "Your personal new year",
                "The Sun is back where it stood at your birth.",
            ))
    return entries


def calendar_bytes(
    name: str, product: str, ids: list[str],
    entries: list[tuple[date, str, str]], note: str, now: datetime,
) -> bytes:
    """Takes the name of a calendar, what made it, an id for each entry, the
    entries, a last line for each of them and the time. Gives the file."""
    stamp = now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0",
        f"PRODID:-//{SITE_NAME}//{product}//EN", "CALSCALE:GREGORIAN",
        f"X-WR-CALNAME:{escape(name)}",
    ]
    for own, (day, title, text) in zip(ids, entries, strict=True):
        lines += [
            "BEGIN:VEVENT", f"UID:{own}@unnay", f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
            f"DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}",
            f"SUMMARY:{escape(title)}",
            f"DESCRIPTION:{escape(text)}\\n{escape(note)}",
            "TRANSP:TRANSPARENT", "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return ("\r\n".join(fold(line) for line in lines) + "\r\n").encode()


def year_calendar(report: Report, now: datetime) -> bytes:
    """Takes a Year Ahead Report and the time. Gives the calendar file.

    The entries of one report always have the same ids, so a calendar that
    reads the file twice does not show them twice.
    """
    own = sha256(report.to_json().encode()).hexdigest()[:24]
    entries = sorted(month_entries(report) + dated_entries(report))
    ids = [f"{own}-{number}" for number in range(1, len(entries) + 1)]
    return calendar_bytes(
        "My year ahead", "Year Ahead Report", ids, entries, NOTE, now
    )
