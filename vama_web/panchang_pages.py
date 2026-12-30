"""The free daily panchang: /panchang, for 20 cities and any date up to the
end of next year. With a birth star it also says how the day suits that star.

Nothing is saved, and the address holds at most a city, a date and a star
that millions of people share (see star_ids.py).
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.constants import RASHIS
from vama.daily_panchang import (
    CHOGHADIYA, DailyPanchang, Span, StarView, coming_tithis, daily_panchang,
    star_views,
)
from vama.muhurta import TARAS
from vama.reports import find_report
from vama.wedding_year import person_of_moon

from .free_tools import tool_data
from .info_pages import site_address
from .kharmas_words import running_until
from .places import PlaceIndex
from .star_ids import moons_by_id, whatsapp_link
from .star_tools import CITIES, FIRST_CITY, city_places
from .year_dates import clock

MUHURTA_ID = "muhurta"
YEAR_ID = "year"
# Dates before this many days ago are not shown.
DAYS_BACK = 366
LEVEL_WORDS = {"good": "good", "fair": "for travel", "plain": "routine"}


# --- Texts -------------------------------------------------------------------

def long_date(day: date) -> str:
    """Takes a date. Gives "Thursday, 24 December 2026"."""
    return f"{day:%A}, {day.day} {day:%B %Y}"


def short_date(day: date) -> str:
    """Takes a date. Gives "24 Dec"."""
    return f"{day.day} {day:%b}"


def full_minute(moment: datetime) -> datetime:
    """Takes a moment. Gives the nearest full minute, as almanacs print it."""
    return (moment + timedelta(seconds=30)).replace(second=0, microsecond=0)


def time_on(moment: datetime, day: date) -> str:
    """Takes a moment and the date of the page. Gives "9:05 AM", with the date
    if it is another one."""
    moment = full_minute(moment)
    if moment.date() == day:
        return clock(moment)
    return f"{clock(moment)}, {short_date(moment.date())}"


def until_rows(spans: tuple[Span, ...], day: date) -> list[str]:
    """Takes what runs in the day. Gives "Ardra until 1:47 AM, 25 Dec"
    for each part."""
    return [f"{span.name} until {time_on(span.end, day)}" for span in spans]


def hours_text(span: Span, day: date) -> str:
    """Takes a span. Gives "1:38 PM to 2:55 PM"."""
    start = time_on(span.start, day)
    if full_minute(span.start).date() == full_minute(span.end).date():
        start = clock(full_minute(span.start))
    return f"{start} to {time_on(span.end, day)}"


def choghadiya_rows(
    spans: tuple[Span, ...], now: datetime | None
) -> list[dict]:
    """Takes eight parts and the moment, or None on another day. Gives the
    rows of the table, with the running part marked."""
    rows = []
    for span in spans:
        level, use = CHOGHADIYA[span.name]
        rows.append({
            "name": span.name, "level": level, "word": LEVEL_WORDS[level],
            "use": use,
            "hours": f"{clock(full_minute(span.start))} to "
                     f"{clock(full_minute(span.end))}",
            "now": now is not None and span.start <= now < span.end,
        })
    return rows


def hour_rows(panchang: DailyPanchang) -> list[dict]:
    """Takes a day. Gives the hours that people look up first."""
    day = panchang.day
    rows = [
        {"name": "Rahu Kaal", "kind": "wait",
         "hours": [hours_text(panchang.rahu, day)]},
        {"name": "Yamaganda", "kind": "wait",
         "hours": [hours_text(panchang.yamaganda, day)]},
        {"name": "Gulika Kaal", "kind": "wait",
         "hours": [hours_text(panchang.gulika, day)]},
    ]
    for name, spans in (("Durmuhurtam", panchang.durmuhurtams),
                        ("Varjyam", panchang.varjyams)):
        if spans:
            rows.append({
                "name": name, "kind": "wait",
                "hours": [hours_text(span, day) for span in spans],
            })
    if panchang.abhijit is not None:
        rows.insert(0, {
            "name": "Abhijit muhurta", "kind": "good",
            "hours": [hours_text(panchang.abhijit, day)],
        })
    return rows


def star_rows(taras: tuple[StarView, ...], moons: tuple[StarView, ...],
              day: date) -> list[dict]:
    """Takes both views of a day. Gives a sentence for each part of it."""
    rows = []
    for view in taras:
        rows.append({
            "suits": view.suits,
            "text": f"Moon in {view.span.name} until "
                    f"{time_on(view.span.end, day)}: {TARAS[view.count - 1]} "
                    f"tara, number {view.count} of 9 from your star",
        })
    for view in moons:
        place = f"house {view.count} from your Moon sign"
        if view.count == 8:
            place += " (Chandrashtama)"
        rows.append({
            "suits": view.suits,
            "text": f"Moon in {RASHIS[view.span.kind]} until "
                    f"{time_on(view.span.end, day)}: {place}",
        })
    return rows


def star_answer(taras: tuple[StarView, ...], moons: tuple[StarView, ...],
                sunset: datetime) -> str:
    """Takes both views of a day and its sunset. Gives the answer above the
    rows. It is about the daylight, when most things are begun."""
    taras = [view for view in taras if view.span.start < sunset]
    moons = [view for view in moons if view.span.start < sunset]
    views = taras + moons
    if all(view.suits for view in views):
        return "A good day to begin something."
    if any(view.suits for view in taras) and any(
        view.suits for view in moons
    ):
        return "A mixed day: good in part, better for routine in part."
    return "A day for routine work and for finishing things."


def day_message(city: str, panchang: DailyPanchang, link: str) -> str:
    """Takes a day. Gives the text for WhatsApp."""
    day = panchang.day
    lines = [
        f"Panchang for {city}, {long_date(day)}",
        f"Tithi: {until_rows(panchang.tithis[:1], day)[0]}",
        f"Nakshatra: {until_rows(panchang.stars[:1], day)[0]}",
        f"Rahu Kaal: {hours_text(panchang.rahu, day)}",
    ]
    if panchang.abhijit is not None:
        lines.append(f"Abhijit: {hours_text(panchang.abhijit, day)}")
    return "\n".join([*lines, link])


# --- Pages -------------------------------------------------------------------

def add_panchang_pages(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the pages of this file."""
    cities = city_places(places)

    def now_in(city: str) -> datetime:
        """Gives the moment on the clock of a city."""
        return app.config["NOW"]().astimezone(ZoneInfo(cities[city].zone))

    def panchang_paths() -> list[str]:
        """Gives the public addresses for the sitemap."""
        paths = [url_for("panchang_start")]
        for city in CITIES:
            paths.append(url_for("panchang_today", city=city))
        return paths

    app.extensions.setdefault("sitemap", []).append(panchang_paths)

    def is_shown(day: date, today: date) -> bool:
        """True if there is a page for this date."""
        return (
            today - timedelta(days=DAYS_BACK) <= day
            <= date(today.year + 1, 12, 31)
        )

    def day_page(city: str, day: date, public: str = ""):
        """Takes a city, a date and the public path if search engines may
        list the page. Gives the page."""
        now = now_in(city)
        today = now.date()
        panchang = daily_panchang(cities[city], day)
        star = request.args.get("star", "")
        moon = moons_by_id().get(star)
        personal = None
        if moon is not None:
            taras, moons = star_views(person_of_moon(moon), panchang)
            personal = {
                "answer": star_answer(taras, moons, panchang.sunset),
                "rows": star_rows(taras, moons, day),
            }
        address = site_address(app)
        link = address + url_for(
            "panchang_day", city=city, day=day.isoformat()
        )
        listed = {}
        if public and not request.args:
            listed = {
                "public_url": address + public,
                "structured_data": [
                    tool_data(address, "Daily panchang", "panchang_start")
                ],
            }
        around = {}
        for name, days in (("before", -1), ("after", 1)):
            other = day + timedelta(days=days)
            if is_shown(other, today):
                around[name] = {
                    "text": short_date(other),
                    "link": url_for(
                        "panchang_day", city=city, day=other.isoformat(),
                        star=star if moon else None,
                    ),
                }
        parts = (
            ("Tithi", panchang.tithis), ("Nakshatra", panchang.stars),
            ("Yoga", panchang.yogas), ("Karana", panchang.karanas),
            ("Moon sign", tuple(
                Span(RASHIS[span.kind], span.start, span.end, span.kind)
                for span in panchang.moon_signs
            )),
        )
        coming = [
            {"name": span.name,
             "hours": f"{time_on(span.start, day)} to "
                      f"{time_on(span.end, day)}"}
            for span in coming_tithis(cities[city], day)
        ]
        running = now if panchang.sunrise <= now < panchang.next_sunrise \
            else None
        # The day of the panchang begins at sunrise, not at midnight.
        night = None
        if day == today and now < panchang.sunrise:
            night = around.get("before")
        return render_template(
            "daily_panchang.html", city=city, cities=CITIES,
            city_name=CITIES[city], day=day, is_today=day == today,
            title_date=long_date(day), short=short_date(day),
            first=today - timedelta(days=DAYS_BACK),
            last=date(today.year + 1, 12, 31), panchang=panchang,
            sunrise=clock(full_minute(panchang.sunrise)),
            sunset=clock(full_minute(panchang.sunset)),
            parts=[(name, until_rows(spans, day)) for name, spans in parts],
            kharmas=running_until(panchang.sunrise, panchang.sunset),
            hours=hour_rows(panchang), coming=coming, around=around,
            night=night,
            by_day=choghadiya_rows(panchang.day_choghadiya, running),
            by_night=choghadiya_rows(panchang.night_choghadiya, running),
            personal=personal, star=star if moon else "",
            whatsapp=whatsapp_link(day_message(CITIES[city], panchang, link)),
            muhurta=find_report(MUHURTA_ID), year=find_report(YEAR_ID),
            **listed,
        )

    @app.get("/panchang")
    def panchang_start():
        """Gives today in the first city, or leads the form to its page."""
        if not request.args:
            return day_page(
                FIRST_CITY, now_in(FIRST_CITY).date(),
                url_for("panchang_start"),
            )
        city = request.args.get("city", "")
        if city not in CITIES:
            city = FIRST_CITY
        star = request.args.get("star", "")
        if star not in moons_by_id():
            star = None
        today = now_in(city).date()
        try:
            day = date.fromisoformat(request.args.get("day", ""))
        except ValueError:
            day = today
        if day == today or not is_shown(day, today):
            return redirect(url_for("panchang_today", city=city, star=star))
        return redirect(url_for(
            "panchang_day", city=city, day=day.isoformat(), star=star
        ))

    @app.get("/panchang/<city>")
    def panchang_today(city):
        """Gives today's panchang of a city."""
        if city not in CITIES:
            abort(404)
        return day_page(
            city, now_in(city).date(), url_for("panchang_today", city=city)
        )

    @app.get("/panchang/<city>/<day>")
    def panchang_day(city, day):
        """Gives the panchang of a city on one date, such as 2027-01-14."""
        try:
            wanted = date.fromisoformat(day)
        except ValueError:
            abort(404)
        if (
            city not in CITIES or wanted.isoformat() != day
            or not is_shown(wanted, now_in(city).date())
        ):
            abort(404)
        return day_page(city, wanted)
