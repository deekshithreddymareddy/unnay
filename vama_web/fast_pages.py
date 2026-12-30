# SPDX-License-Identifier: AGPL-3.0-or-later
"""Five free pages of days: /ekadashi, /pradosh, /sankashti, /purnima and
/amavasya.

Each lists the days to come for one of 20 cities, with the hours of the tithi:
for Ekadashi the time to break the fast, for Pradosh the hours of the evening
worship, for Sankashti and Purnima the moonrise, for Amavasya the day for the
ancestors. The rules are in vama/fast_days.py and vama/evening_fasts.py. All
days can be taken along as a calendar file, which holds nothing personal.

Until September a page shows the days of this year, and from October also
those of the next one, because then families look for the new dates.
"""

from dataclasses import dataclass
from datetime import date, datetime
from functools import lru_cache

from flask import Flask, Response, render_template, request, url_for

from vama.brand import SITE_NAME
from vama.evening_fasts import (
    PRADOSH, SANKASHTI, TUESDAY, Pradosh, Sankashti, pradoshes, sankashtis,
)
from vama.fast_days import (
    AMAVASYA, EKADASHI, MONDAY, PURNIMA, SATURDAY, Ekadashi, FastDay,
    MoonTithi, ekadashis, moon_tithis,
)
from vama.muhurta import Place
from vama.planet_rules import join_words
from vama.reports import find_report

from .exports.calendar_file import calendar_bytes
from .free_tools import listing
from .kharmas_words import INDIA
from .places import PlaceIndex
from .star_ids import whatsapp_link
from .star_tools import CITIES, FIRST_CITY, city_places
from .year_dates import clock

REPORT_ID = "year"
NEXT_YEAR_FROM = 10  # October
CALENDAR = "text/calendar"
CALENDAR_NOTE = "Calculated for {city} by " + SITE_NAME + ". Indian time."

# What each full Moon and new Moon is known for, by its lunar month counted to
# the full Moon. The feast itself can have its own rule for the day.
FULL_MOONS = {
    "Chaitra": "Hanuman Jayanti", "Vaishakha": "Buddha Purnima",
    "Jyeshtha": "Vat Purnima", "Ashadha": "Guru Purnima",
    "Shravana": "Raksha Bandhan", "Ashwina": "Sharad Purnima",
    "Kartika": "Dev Deepawali", "Phalguna": "Holi",
}
NEW_MOONS = {
    "Magha": "Mauni Amavasya", "Shravana": "Hariyali Amavasya",
    "Ashwina": "Sarva Pitru Amavasya", "Kartika": "Diwali",
}
# A Pradosh is named after its weekday, Monday first.
PRADOSH_NAMES = ("Som", "Bhaum", "Budh", "Guru", "Shukra", "Shani", "Ravi")
# Other names of a Sankashti Chaturthi, by its lunar month.
SANKASHTI_FEASTS = {
    "Magha": "Sakat Chauth", "Bhadrapada": "Bahula Chaturthi",
    "Kartika": "Karwa Chauth",
}


@dataclass(frozen=True)
class FastPage:
    """The words of one of the pages."""

    kind: str
    title: str
    about: str
    main_label: str
    other_label: str
    rules: tuple[str, ...]


PAGES = (
    FastPage(
        EKADASHI, "Ekadashi",
        "Ekadashi is the 11th tithi of each half of the lunar month. Many "
        "families fast on it, for Vishnu.",
        "Fast", "Vaishnava fast",
        (
            "The fast is on the day that has the Ekadashi tithi at sunrise. "
            "If two sunrises have it, the second day counts.",
            "It moves one day earlier if the next tithi, Dwadashi, would be "
            "over before the fast can be broken.",
            "Many Vaishnavas want a day whose dawn, 96 minutes before "
            "sunrise, is free of the tenth tithi. Where this gives them "
            "another day, the list names it.",
            "Some temples also move a few fasts to Dwadashi (Mahadwadashi). "
            "Follow your own temple there.",
            "The fast is broken on the next day, early in the morning. If "
            "the first quarter of Dwadashi (Hari Vasara) is not over by "
            "then, it is broken after midday.",
        ),
    ),
    FastPage(
        PRADOSH, "Pradosh Vrat",
        "Pradosh Vrat is on the 13th tithi of each half of the lunar month. "
        "Families fast for Shiva and worship him in the evening.",
        "Fast", "",
        (
            "The worship belongs to pradosh kaal, the first fifth of the "
            "night after sunset. The fast is on the day whose evening has "
            "the 13th tithi, Trayodashi.",
            "If two evenings have it, the one with more of it counts. If no "
            "evening has it, the day counts in which the tithi ends.",
            "If the tithi begins or ends during pradosh kaal, we give only "
            "the shared time.",
            "The weekday gives the name. Som Pradosh on a Monday and Shani "
            "Pradosh on a Saturday are the best known.",
        ),
    ),
    FastPage(
        SANKASHTI, "Sankashti Chaturthi",
        "Sankashti Chaturthi is the 4th tithi after the full Moon. Families "
        "fast for Ganesha until the Moon has risen.",
        "Fast", "",
        (
            "The fast is on the day that has the fourth tithi, Chaturthi, at "
            "moonrise. If two moonrises have it, the first day counts.",
            "If no moonrise has it, the day counts that has the tithi at "
            "sunrise. So two cities can have different days.",
            "Our moonrise is the moment when the upper edge of the Moon "
            "appears. Almanacs that count its centre are about five minutes "
            "later.",
            "A Sankashti on a Tuesday is called Angarki.",
        ),
    ),
    FastPage(
        PURNIMA, "Purnima",
        "Purnima is the tithi of the full Moon. Families bathe and give at "
        "sunrise, and many fast until the Moon has risen.",
        "Bath and giving", "Fast",
        (
            "The bath and the giving are on the day that has the Purnima "
            "tithi at sunrise.",
            "The fast is on the same day. It is one day earlier if the tithi "
            "began there before midday was over.",
            "A feast on a full Moon can follow a rule of its own. Holika "
            "Dahan, for example, needs the evening.",
        ),
    ),
    FastPage(
        AMAVASYA, "Amavasya",
        "Amavasya is the tithi of the new Moon. Families bathe, give and "
        "remember their ancestors.",
        "Bath and giving", "For the ancestors (Darsha)",
        (
            "The bath and the giving are on the day that has the Amavasya "
            "tithi at sunrise.",
            "Shraddha and tarpan are for the afternoon. So they belong to "
            "the day with more of the tithi between about 1:30 and 4 PM.",
            "An Amavasya on a Monday is called Somvati, and one on a "
            "Saturday is called Shani Amavasya.",
        ),
    ),
)


# --- Words -------------------------------------------------------------------

def day_words(day: date) -> str:
    """Takes a date. Gives "Sunday, 3 January 2027"."""
    return f"{day:%A}, {day.day} {day:%B %Y}"


def moment_words(moment: datetime) -> str:
    """Takes a moment. Gives "2 January, 2:24 PM"."""
    return f"{moment.day} {moment:%B}, {clock(moment)}"


def break_words(fast: FastDay) -> str:
    """Takes a day of fasting. Gives when the fast is broken."""
    start = moment_words(fast.break_from)
    return f"Break the fast on {start} to {clock(fast.break_until)}."


def tithi_words(item: Ekadashi | MoonTithi | Pradosh | Sankashti) -> str:
    """Takes a day with a tithi. Gives the hours of the tithi."""
    end = moment_words(item.end)
    if item.end.date() == item.start.date():
        end = clock(item.end)
    return f"Tithi: {moment_words(item.start)} to {end}."


def ekadashi_row(item: Ekadashi) -> dict:
    """Takes an Ekadashi. Gives its texts."""
    other = ""
    if item.vaishnava is not None:
        other = (f"Vaishnava fast: {day_words(item.vaishnava.day)}. "
                 f"{break_words(item.vaishnava)}")
    half = "bright" if item.bright else "dark"
    return {
        "name": f"{item.name} Ekadashi", "day": item.fast.day,
        "month": f"{item.month}, {half} half",
        "lines": [break_words(item.fast), other, tithi_words(item)],
    }


def pradosh_row(item: Pradosh) -> dict:
    """Takes a Pradosh. Gives its texts."""
    half = "bright" if item.bright else "dark"
    return {
        "name": f"{PRADOSH_NAMES[item.day.weekday()]} Pradosh",
        "day": item.day, "month": f"{item.month}, {half} half",
        "lines": [
            f"Worship from {clock(item.worship_from)} to "
            f"{clock(item.worship_until)}.",
            tithi_words(item),
        ],
    }


def sankashti_row(item: Sankashti) -> dict:
    """Takes a Sankashti Chaturthi. Gives its texts."""
    known = []
    if item.month in SANKASHTI_FEASTS and not item.extra:
        known.append(SANKASHTI_FEASTS[item.month])
    if item.day.weekday() == TUESDAY:
        known.append("Angarki")
    name = f"{item.name} Sankashti"
    rise = ""
    if item.moonrise is not None:
        rise = f"The Moon rises at {clock(item.moonrise)}."
    return {
        "name": f"{name} ({', '.join(known)})" if known else name,
        "day": item.day, "month": item.month,
        "lines": [rise, tithi_words(item)],
    }


def moon_name(kind: str, item: MoonTithi) -> str:
    """Takes PURNIMA or AMAVASYA and one of them. Gives its name, with what it
    is known for: "Kartika Amavasya (Diwali)"."""
    known = []
    names = FULL_MOONS if kind == PURNIMA else NEW_MOONS
    if item.month in names and not item.extra:
        known.append(names[item.month])
    if kind == AMAVASYA and item.day.weekday() == MONDAY:
        known.append("Somvati")
    if kind == AMAVASYA and item.day.weekday() == SATURDAY:
        known.append("Shani Amavasya")
    name = f"{item.month} {kind.capitalize()}"
    if item.extra:
        name = f"Adhik {name}"
    return f"{name} ({', '.join(known)})" if known else name


def moon_row(page: FastPage, item: MoonTithi) -> dict:
    """Takes a page and a Purnima or an Amavasya. Gives its texts."""
    other = ""
    if item.other_day != item.day:
        other = f"{page.other_label}: {day_words(item.other_day)}."
    rise = ""
    if item.moonrise is not None:
        rise = f"The Moon rises at {clock(item.moonrise)}"
        rise += " on the day of the fast." if other else "."
    return {
        "name": moon_name(page.kind, item), "day": item.day, "month": "",
        "lines": [other, rise, tithi_words(item)],
    }


@lru_cache(maxsize=200)
def rows_of(kind: str, place: Place, start: date, end: date) -> tuple:
    """Takes a kind of day, a city, its first day and the day after the last
    one. Gives the finished rows, in order."""
    page = next(item for item in PAGES if item.kind == kind)
    rows = []
    makers = {
        EKADASHI: (ekadashis, ekadashi_row),
        PRADOSH: (pradoshes, pradosh_row),
        SANKASHTI: (sankashtis, sankashti_row),
    }
    if kind in makers:
        find, words = makers[kind]
        for item in find(place, start, end):
            rows.append(words(item))
    else:
        for item in moon_tithis(kind, place, start, end):
            rows.append(moon_row(page, item))
    for row in rows:
        row["date"] = day_words(row["day"])
        row["iso"] = row["day"].isoformat()
        row["lines"] = [line for line in row["lines"] if line]
    return tuple(rows)


def last_year(today: date) -> int:
    """Takes a date. Gives the last year that the pages show."""
    return today.year + (today.month >= NEXT_YEAR_FROM)


def share_text(page: FastPage, first: dict, city: str, address: str) -> str:
    """Takes a page, its next day and a city. Gives a message to send."""
    return (f"Next {page.title} in {city}: {first['name']}, {first['date']}. "
            f"{first['lines'][0]} {address}")


def calendar_answer(
    title: str, kind: str, city: str, rows: tuple, now: datetime
) -> Response:
    """Takes a name, a short name for the file, a city, the rows and the time.
    Gives the calendar file of these days."""
    entries = []
    ids = []
    for number, row in enumerate(rows):
        # The same day has the same id in a file that is fetched later. Two
        # festivals can share a day.
        same = sum(row["iso"] == other["iso"] for other in rows[:number])
        ids.append(f"{kind}-{city}-{row['iso']}{'-2' * same}")
        entries.append((row["day"], row["name"], "\n".join(row["lines"])))
    data = calendar_bytes(
        f"{title} in {CITIES[city]}", title, ids, entries,
        CALENDAR_NOTE.format(city=CITIES[city]), now,
    )
    answer = Response(data, mimetype=CALENDAR)
    answer.headers["Content-Disposition"] = (
        f'attachment; filename="{kind}-{city}.ics"'
    )
    return answer


# --- The pages ---------------------------------------------------------------

def add_fast_pages(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the list of places. Adds the pages and their
    calendar files."""
    cities = city_places(places)
    report = find_report(REPORT_ID)

    def wanted_city() -> str:
        """Gives the city of the address, or the first one."""
        city = request.args.get("city", "")
        return city if city in CITIES else FIRST_CITY

    def wanted_rows(kind: str, city: str) -> tuple:
        """Takes a kind of day and a city. Gives the rows from today on."""
        today = app.config["NOW"]().astimezone(INDIA).date()
        return rows_of(
            kind, cities[city], today, date(last_year(today) + 1, 1, 1)
        )

    def show(page: FastPage):
        """Takes one of the pages. Gives it for the wanted city."""
        city = wanted_city()
        rows = wanted_rows(page.kind, city)
        years = join_words(sorted({row["iso"][:4] for row in rows}))
        listed = listing(app, f"{page.title} {years}", page.kind)
        others = [item for item in PAGES if item.kind != page.kind]
        return render_template(
            "fast_days.html", page=page, rows=rows, first=rows[0],
            years=years, city=city, city_name=CITIES[city], cities=CITIES,
            others=others, report=report,
            whatsapp=whatsapp_link(share_text(
                page, rows[0], CITIES[city], listed["public_url"]
            )), **listed,
        )

    def calendar_file(page: FastPage):
        """Takes one of the pages. Gives its days as a calendar."""
        city = wanted_city()
        return calendar_answer(
            page.title, page.kind, city, wanted_rows(page.kind, city),
            app.config["NOW"](),
        )

    for page in PAGES:
        app.extensions.setdefault("sitemap", []).append(
            lambda kind=page.kind: [url_for(kind)]
        )
        app.add_url_rule(
            f"/{page.kind}", page.kind, lambda page=page: show(page)
        )
        app.add_url_rule(
            f"/{page.kind}.ics", f"{page.kind}_file",
            lambda page=page: calendar_file(page),
        )
