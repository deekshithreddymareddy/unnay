"""Aaj ka rashifal: /rashifal/today and one page for each Moon sign.

The day is read from one thing only, the place of the Moon counted from the
birth Moon (vama/rashi_day.py). The pages say so, and that one person in
twelve shares them. They name no lucky number or colour, because no old book
we use has one for each day. The Year Ahead Report reads one person's chart.
"""

from datetime import date, datetime, timedelta

from flask import Flask, abort, render_template, url_for

from vama.constants import NAKSHATRAS, RASHIS, SIGNS
from vama.daily_panchang import daily_panchang
from vama.meanings.moon_day import STAR_DAYS
from vama.muhurta import Place
from vama.rashi_day import (
    HELPFUL, QUIET, ZONE, RashiPart, moon_parts, rashi_parts, star_kind,
)
from vama.rashi_year import rashi_year
from vama.reports import find_report
from vama.reports.book import COUNT_WORDS

from .info_pages import site_address
from .panchang_pages import hours_text, long_date
from .places import PlaceIndex
from .rashifal import RASHI_IDS, YEAR_ID
from .star_ids import whatsapp_link
from .star_tools import CITIES, FIRST_CITY, city_places
from .structured_data import CONTEXT
from .year_dates import clock

DAYS_AHEAD = 7
LEVEL_WORDS = {
    HELPFUL: "A helpful place", "mixed": "A middling place",
    QUIET: "A quiet place",
}


def rashi_words(sign_index: int) -> str:
    """Takes a sign, 0 = Aries. Gives "Mesha (Aries)"."""
    return f"{RASHIS[sign_index]} ({SIGNS[sign_index]})"


def moon_text(day: date) -> str:
    """Takes a date. Says in which sign the Moon is."""
    parts = moon_parts(day)
    if len(parts) == 1:
        return f"The Moon is in {rashi_words(parts[0].sign_index)} all day"
    first, second = parts
    return (
        f"The Moon is in {rashi_words(first.sign_index)} until "
        f"{clock(first.end)}, then in {rashi_words(second.sign_index)}"
    )


def day_line(parts: list[RashiPart]) -> str:
    """Takes the parts of a day. Gives "Courage pays. From 5:33 PM: home
    first"."""
    first = parts[0].meaning.theme
    if len(parts) == 1:
        return first
    second = parts[1].meaning.theme
    return (f"{first}. From {clock(parts[1].part.start)}: "
            f"{second[0].lower()}{second[1:]}")


def part_row(item: RashiPart) -> dict:
    """Gives what the page shows for one part of the day."""
    when = ""
    if not item.alone:
        start, end = item.part.start, item.part.end
        when = (f"until {clock(end)}" if start.date() == end.date()
                else f"from {clock(start)}")
    return {
        "theme": item.meaning.theme, "when": when, "house": item.house,
        "sign": rashi_words(item.part.sign_index), "level": item.level,
        "level_words": LEVEL_WORDS[item.level],
        "reading": item.meaning.reading, "helps": item.meaning.helps,
        "later": item.meaning.later,
    }


def star_text(day: date) -> str:
    """Takes a date. Says what the Moon's star is good for, for everybody."""
    star, kind = star_kind(day)
    return (f"At noon it stands in {NAKSHATRAS[star]}, a {kind} star. "
            f"Such a day suits {STAR_DAYS[kind]}.")


def slow_text(sign_index: int, day: date) -> str:
    """Takes a Moon sign and a date. Says how many of the slow planets help
    this rashi in the month."""
    month = rashi_year(sign_index, day.year).months[day.month - 1]
    count = len(month.helpful)
    if not count:
        return (f"In {day:%B}, none of the four slow planets stands in a "
                "helpful place from your rashi. It is a month for patience.")
    names = " and ".join(month.helpful) if count < 3 else (
        f"{', '.join(month.helpful[:-1])} and {month.helpful[-1]}"
    )
    verb = "stands" if count == 1 else "stand"
    place = "a helpful place" if count == 1 else "helpful places"
    return (f"In {day:%B}, {COUNT_WORDS[count]} of the four slow planets "
            f"{verb} in {place} from your rashi: {names}.")


def week_rows(sign_index: int, day: date) -> list[dict]:
    """Takes a Moon sign and today. Gives the next days."""
    rows = []
    for number in range(1, DAYS_AHEAD + 1):
        ahead = day + timedelta(days=number)
        parts = rashi_parts(sign_index, ahead)
        rows.append({
            "day": f"{ahead:%a}, {ahead.day} {ahead:%b}",
            "line": day_line(parts),
        })
    return rows


def message(day: date, link: str) -> str:
    """Takes today and a link. Gives the text to send on WhatsApp."""
    helped = [
        RASHIS[sign] for sign in range(12)
        if all(item.level == HELPFUL for item in rashi_parts(sign, day))
    ]
    return (
        f"Aaj ka rashifal, {long_date(day)}. {moon_text(day)}. In a helpful "
        f"place all day for {', '.join(helped)}. All 12 rashis: {link}"
    )


def channel_line(sign_index: int, day: date) -> str:
    """Takes a Moon sign and a date. Gives its line in the message of the day.

    The Moon stays in a sign for two days or more. So that no day repeats the
    one before, the second day gives the hint instead of the theme, and a
    third one says what to leave aside.
    """
    parts = rashi_parts(sign_index, day)
    if len(parts) > 1:
        return day_line(parts)
    now = parts[0]
    earlier = [rashi_parts(sign_index, day - timedelta(days=number))[-1].house
               for number in (1, 2)]
    if earlier[0] != now.house:
        return now.meaning.theme
    if earlier[1] != now.house:
        return now.meaning.helps.removesuffix(".")
    later = now.meaning.later.split(". ")[0].removesuffix(".")
    return f"Leave aside: {later[0].lower()}{later[1:]}"


def channel_text(day: date, place: Place, city: str, link: str) -> str:
    """Takes a date, a city and a link. Gives the whole day as one message
    for a WhatsApp channel or group, with a line for each rashi."""
    rows = [f"{RASHIS[sign]}: {channel_line(sign, day)}"
            for sign in range(12)]
    rahu = hours_text(daily_panchang(place, day).rahu, day)
    return "\n".join([
        f"*Aaj ka rashifal, {long_date(day)}*", f"{moon_text(day)}.", "",
        *rows, "", f"Rahu Kaal in {city}: {rahu}",
        f"Your rashi in full: {link}",
    ])


def add_daily_rashifal(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the pages of this file."""
    first_city = city_places(places)[FIRST_CITY]
    report = find_report(YEAR_ID)

    def today() -> date:
        """Gives the date in India."""
        now: datetime = app.config["NOW"]()
        return now.astimezone(ZONE).date()

    def paths() -> list[str]:
        """Gives the public addresses for the sitemap."""
        return [url_for("rashifal_today")] + [
            url_for("rashifal_today_sign", rashi=name) for name in RASHI_IDS
        ]

    app.extensions.setdefault("sitemap", []).append(paths)

    def article(headline: str, public_url: str, day: date) -> list[dict]:
        """Gives the facts that search engines read."""
        return [{
            "@context": CONTEXT, "@type": "Article", "headline": headline,
            "url": public_url, "inLanguage": "en-IN",
            "datePublished": day.isoformat(),
        }]

    @app.get("/rashifal/today")
    def rashifal_today():
        """Gives today for the twelve signs."""
        day = today()
        public_url = site_address(app) + url_for("rashifal_today")
        signs = []
        for number, name in enumerate(RASHI_IDS):
            parts = rashi_parts(number, day)
            signs.append({
                "id": name, "rashi": RASHIS[number], "sign": SIGNS[number],
                "line": day_line(parts),
            })
        return render_template(
            "rashifal_today.html", day=long_date(day), signs=signs,
            moon=moon_text(day), star=star_text(day), year=day.year,
            public_url=public_url,
            whatsapp=whatsapp_link(message(day, public_url)),
            structured_data=article(
                f"Aaj ka rashifal, {long_date(day)}", public_url, day
            ),
        )

    @app.get("/rashifal/today/<rashi>")
    def rashifal_today_sign(rashi):
        """Gives today for one Moon sign."""
        if rashi not in RASHI_IDS:
            abort(404)
        day, number = today(), RASHI_IDS.index(rashi)
        parts = rashi_parts(number, day)
        panchang = daily_panchang(first_city, day)
        public_url = site_address(app) + url_for(
            "rashifal_today_sign", rashi=rashi
        )
        name = f"{RASHIS[number]} rashifal today"
        return render_template(
            "rashifal_today_sign.html", day=long_date(day),
            rashi=RASHIS[number], sign=SIGNS[number], this_id=rashi,
            line=day_line(parts), parts=[part_row(item) for item in parts],
            star=star_text(day), slow=slow_text(number, day),
            week=week_rows(number, day), year=day.year,
            city=CITIES[FIRST_CITY], city_id=FIRST_CITY,
            rahu=hours_text(panchang.rahu, day),
            abhijit=(hours_text(panchang.abhijit, day)
                     if panchang.abhijit else ""),
            others=[{"id": other, "rashi": RASHIS[place]}
                    for place, other in enumerate(RASHI_IDS)
                    if other != rashi],
            report=report, public_url=public_url,
            whatsapp=whatsapp_link(
                f"{name}, {long_date(day)}: {day_line(parts)}. {public_url}"
            ),
            structured_data=article(
                f"{name}, {long_date(day)}", public_url, day
            ),
        )
