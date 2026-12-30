# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free page /kundli-without-birth-time, for people who do not know when
they were born.

It asks for the date, the place and, if known, a part of the day. It shows
which rashi and birth star are possible and between which hours each of them
holds (vama/day_chart.py), how many lagnas there are, and which other pages
work without a time. No paid report is offered, because the houses and the
dasha dates of all of them need the time.

The birth may be that of a child. Nothing typed here is saved.
"""

from datetime import date, datetime

from flask import Flask, render_template, request, url_for

from vama.constants import NAKSHATRAS, RASHIS, SIGNS
from vama.day_chart import DayChart, Span, read_day
from vama.planet_rules import join_words
from vama.reports.base import start_with_the

from .birth_form import BirthForm, read_form
from .file_cache import day_in_india
from .free_tools import form_parts, listing, months
from .learn import star_slug
from .places import PlaceIndex
from .rashifal import RASHI_IDS
from .star_tools import first_year
from .year_dates import clock

# The parts of the day in the order of the list (PARTS in day_chart.py).
CHOICES = (
    ("day", "I have no idea"),
    ("night", "After midnight, before 6 AM"),
    ("morning", "Morning, 6 AM to noon"),
    ("afternoon", "Afternoon, noon to 6 PM"),
    ("evening", "Evening, 6 PM to midnight"),
)
NO_IDEA = CHOICES[0][0]
# These hours are tried for the chart of the day. Midnight is never in the
# future, but in a few countries the clocks have skipped it.
TRIED = (("12", "AM"), ("12", "PM"))
# Of 100 days, on so many the Moon stays in one sign from midnight to
# midnight, and in a quarter of the day. Counted on 2,000 random days; a test
# counts them again.
ONE_SIGN_A_DAY = 56
ONE_SIGN_A_QUARTER = 89


def read_day_form(source, places: PlaceIndex, now: datetime
                  ) -> tuple[BirthForm, str]:
    """Takes the sent fields without a time. Gives the checked form, whose
    chart is one of that day, and the chosen part of the day."""
    for hour, half in TRIED:
        form = read_form(
            {**source, "hour": hour, "minute": "0", "ampm": half}, places,
            now,
        )
        if "time" not in form.errors:
            break
    part = source.get("part", NO_IDEA)
    if part not in dict(CHOICES):
        part = NO_IDEA
    return form, part


def rashi_text(sign: int) -> str:
    """Takes a sign, 0 to 11. Gives "Mesha (Aries)"."""
    return f"{RASHIS[sign]} ({SIGNS[sign]})"


def end_text(moment: datetime, day: date) -> str:
    """Takes the end of a span and the birth date. Gives "2:41 PM", or
    "midnight" for the end of the day."""
    return "midnight" if moment.date() > day else clock(moment)


def hours_text(span: Span, day: date) -> str:
    """Takes a span. Gives "10:05 AM to midnight"."""
    start = clock(span.start)
    if (span.start.hour, span.start.minute) == (0, 0):
        start = "Midnight"
    return f"{start} to {end_text(span.end, day)}"


def certain_text(read: DayChart) -> str:
    """Takes what holds that day. Says in one or two sentences how sure the
    rashi and the star are."""
    day = read.start.date()
    whole = "the whole day" if read.end.date() > day and (
        read.start.hour == 0
    ) else "all these hours"
    if len(read.signs) == len(read.stars) == 1:
        return f"Both hold for {whole}, so you can use them without a time."
    changes = [clock(span.start) for span in read.stars[1:]]
    star = f"The birth star changes at {join_words(changes)}."
    if len(read.signs) == 1:
        return f"The rashi holds for {whole}. {star}"
    sign = f"The Moon changes its sign at {clock(read.signs[1].start)}."
    if len(read.stars) == 1:
        return f"The birth star holds for {whole}. {sign}"
    return f"{sign} {star}"


def planet_rows(read: DayChart, day: date) -> list[dict]:
    """Takes what holds that day. Gives the sign of each planet but the
    Moon, with the hour of a change."""
    rows = []
    for name, spans in read.planets.items():
        text = rashi_text(spans[0].value)
        for span in spans[1:]:
            text += f", from {clock(span.start)} {rashi_text(span.value)}"
        rows.append({"name": start_with_the(name), "text": text})
    return rows


def day_answer(form: BirthForm, part: str) -> dict:
    """Takes the checked form and the part of the day. Gives what the page
    shows."""
    read = read_day(form.chart, part)
    day = read.start.date()
    rashis = [
        {"name": RASHIS[span.value], "id": RASHI_IDS[span.value]}
        for span in read.signs
    ]
    stars = [NAKSHATRAS[span.value] for span in read.stars]
    return {
        "rashis": rashis, "stars": stars,
        "big": f"{' or '.join(item['name'] for item in rashis)} rashi",
        "star_text": " or ".join(stars), "certain": certain_text(read),
        "rows": [{
            "hours": hours_text(span, day),
            "star": NAKSHATRAS[span.value // 4], "pada": span.value % 4 + 1,
            "slug": star_slug(NAKSHATRAS[span.value // 4]),
            "rashi": RASHIS[span.value // 9],
        } for span in read.padas],
        "lagnas": [{
            "hours": hours_text(span, day), "name": rashi_text(span.value),
        } for span in read.lagnas],
        "lagna_count": len(read.lagnas),
        "planets": planet_rows(read, day),
    }


def add_no_birth_time(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("no_birth_time")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None, part: str = NO_IDEA):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "no_birth_time.html", months=months(), parts_of_day=CHOICES,
            part=part, whole_day=ONE_SIGN_A_DAY, quarter=ONE_SIGN_A_QUARTER,
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/kundli-without-birth-time")
    def no_birth_time():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "Kundli without birth time: rashi and nakshatra by date",
            "no_birth_time",
        ))

    @app.post("/kundli-without-birth-time")
    def no_birth_time_answer():
        """Takes the date and the place. Gives what holds without a time,
        without saving anything."""
        now = app.config["NOW"]()
        form, part = read_day_form(request.form, places, now)
        if form.errors:
            return form_page(form, 400, part=part)
        return render_template(
            "no_birth_time_answer.html", answer=day_answer(form, part),
            year=first_year(day_in_india(now)),
        )
