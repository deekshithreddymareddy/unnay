"""The quick "Love or arranged?" lean, and what all free tools share.

The lean adds no astrology. It is the meter of the Love or Arranged Marriage
report (vama/reports/love.py), with the same rules, points and borders.
The page gives the side and one reason, and the report has the percentage and
the rest.

The other free tools use the helpers here for their forms and for search
engines. FREE_PAGES names the ones that the first page shows, and the page
with all of them is in tool_list.py.

Nothing typed here is saved. The result is worked out while the page is made
and sent back at once, and pages are never kept by the browser (the app sends
"no-store"). Only a click on "Make my free kundli" or on a paid report sends
the details to the normal kundli form, which saves them as it always does.
"""

import calendar
from collections.abc import Mapping
from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE, is_old_enough
from vama.reports.book import capital
from vama.reports.love import (
    BOTH_FROM, BOTH_TO, FEW_POINTS, family_rows, lean_of, love_percent,
    own_choice_rows, plain_reason,
)

from .birth_form import FIELDS, BirthForm, read_form
from .counts import note_mistakes
from .in_report import lines_for
from .info_pages import site_address
from .places import PlaceIndex
from .structured_data import CONTEXT

# The paid report that the lean leads to.
LOVE_ID = "love"

# The free tools that the first page shows right after its form (home.html):
# marriage first, then work and money, then the day and its dates. Twelve fill
# every row of two or three. All of them are in tool_list.py.
FREE_PAGES = (
    {"icon": "rings", "title": "When will I get married?",
     "promise": "The age your chart favours most, and four signs behind it.",
     "endpoint": "marriage_age"},
    {"icon": "match", "title": "Guna Milan score",
     "promise": "The 36-guna total of two people, koota by koota.",
     "endpoint": "guna_milan"},
    {"icon": "heart", "title": "Love or arranged?",
     "promise": "Which way one chart leans, and its strongest reason.",
     "endpoint": "love_or_arranged"},
    {"icon": "mars", "title": "Mangal dosha check",
     "promise": "Whether a chart is Manglik, counted three ways.",
     "endpoint": "mangal_dosha"},
    {"icon": "clock", "title": "When will I get a job?",
     "promise": "The half-year that favours a new job, and why.",
     "endpoint": "job_timing"},
    {"icon": "ladder", "title": "Which career suits me?",
     "promise": "The kind of work your chart supports most.",
     "endpoint": "which_career"},
    {"icon": "coins", "title": "Money and Dhan Yoga",
     "promise": "Your money style, and the Dhana yogas of your chart.",
     "endpoint": "money_style"},
    {"icon": "globe", "title": "Will I settle abroad?",
     "promise": "Which of the five signs for a life abroad you have.",
     "endpoint": "life_abroad"},
    {"icon": "star", "title": "Aaj ka rashifal",
     "promise": "Today for your Moon sign, and the seven days after it.",
     "endpoint": "rashifal_today"},
    {"icon": "sunrise", "title": "Today's panchang",
     "promise": "Rahu Kaal, tithi and Choghadiya, and how today suits you.",
     "endpoint": "panchang_start"},
    {"icon": "saturn", "title": "Sade Sati dates",
     "promise": "When Saturn's seven and a half years run for each rashi.",
     "endpoint": "sade_sati"},
    {"icon": "calendar", "title": "Good dates (muhurat)",
     "promise": "Weddings, moving home, vehicles, shops and property.",
     "endpoint": "muhurat_index"},
)
OWN_SIDE = "your own choice"
FAMILY_SIDE = "family involvement"

# The answer in a few words and in one sentence.
LEANS = {
    "love": ("Your own choice", "Your chart leans towards your own choice."),
    "arranged": ("Family involvement",
                 "Your chart leans towards family involvement."),
    "both": ("Both ways",
             "Your chart stands in the middle between your own choice and "
             "family involvement."),
}

LOVE_ADULTS = f"This tool is for people aged {MINIMUM_AGE} or older."


# --- Reading the forms -------------------------------------------------------

def months() -> list[str]:
    """Gives the names of the twelve months for the birth form."""
    return list(calendar.month_name)[1:]


def birth_values(source: Mapping[str, str], prefix: str = "") -> dict:
    """Takes submitted fields and a prefix such as "first_". Gives the birth
    fields without the prefix, as read_form expects them.
    """
    values = {}
    for name in FIELDS:
        values[name] = source.get(prefix + name, "")
    return values


def read_adult(
    source: Mapping[str, str], places: PlaceIndex, now: datetime,
    too_young: str,
) -> BirthForm:
    """Takes the birth fields, the place list, the time and the message for
    someone under the minimum age. Gives the checked form.

    A form for someone too young gets that message as its date error, so its
    chart is never used.
    """
    form = read_form(source, places, now)
    if form.chart is not None and not is_old_enough(form.chart, now):
        form.errors["date"] = too_young
    return form


# --- Love or arranged --------------------------------------------------------

def side_reasons(rows: list[dict], side: str, rank: int) -> list[dict]:
    """Takes the rows of one side of the meter, its name and its place in
    the order. Gives the rules this chart meets, ready to be sorted.
    """
    reasons = []
    for place, item in enumerate(rows):
        if not item["points"]:
            continue
        reasons.append({
            "side": side,
            "text": capital(plain_reason(item)) + ".",
            "order": (-item["points"], rank, place),
        })
    return reasons


def strongest_reason(
    love_rows: list[dict], family: list[dict], lean: str
) -> dict | None:
    """Takes the rows of both sides and the lean. Gives the met rule with the
    most points on the side that the chart leans to. In the middle it is the
    one of either side, and your own choice comes first on a tie, as in the
    report. Without a met rule it gives None."""
    reasons = []
    if lean != "arranged":
        reasons += side_reasons(love_rows, OWN_SIDE, 0)
    if lean != "love":
        reasons += side_reasons(family, FAMILY_SIDE, 1)
    return min(reasons, key=lambda reason: reason["order"], default=None)


def love_facts(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives the side that the chart leans to and
    its strongest reason.

    They follow the report's meter: the same eleven rules, the same points,
    love_percent and lean_of. The percent, the points and the other rules are
    only in the report.
    """
    love_rows = own_choice_rows(chart)
    family = family_rows(chart)
    own_points = sum(item["points"] for item in love_rows)
    family_points = sum(item["points"] for item in family)
    lean = lean_of(love_percent(own_points, family_points))
    met = sum(bool(item["points"]) for item in love_rows + family)
    lines = ["How far your chart leans, as a percentage."]
    if met > 1:
        lines = [
            f"Your chart meets {met} of the eleven rules. The points of each "
            "one, and how far they lean together, as a percentage."
        ]
    return {
        "lean": lean, "big": LEANS[lean][0], "sentence": LEANS[lean][1],
        "reason": strongest_reason(love_rows, family, lean),
        "says_little": own_points + family_points < FEW_POINTS,
        "lines": lines_for(LOVE_ID, chart, now, *lines),
    }


# --- Pages -------------------------------------------------------------------

def tool_data(address: str, name: str, endpoint: str, **values) -> dict:
    """Takes the public address, a tool's name and its page. Gives the facts
    for search engines, like those of the free kundli.
    """
    return {
        "@context": CONTEXT,
        "@type": "WebApplication",
        "name": name,
        "url": address + url_for(endpoint, **values),
        "applicationCategory": "LifestyleApplication",
        "operatingSystem": "Any",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"},
    }


def listing(app: Flask, name: str, endpoint: str, **values) -> dict:
    """Takes the app, a tool's name and its page. Gives what makes the empty
    form a page for search engines: its full address and its facts.

    A form sent back with errors gets neither, so it stays "noindex".
    """
    address = site_address(app)
    return {
        "public_url": address + url_for(endpoint, **values),
        "structured_data": [tool_data(address, name, endpoint, **values)],
    }


def form_parts(form: BirthForm | None) -> dict:
    """Takes a checked form, or None for an empty one. Gives what
    _birth_fields.html needs: values, errors, choices and clock_choices.
    """
    if form is None:
        return {"values": {}, "errors": {}, "choices": [],
                "clock_choices": []}
    note_mistakes(form.errors)
    return {
        "values": dict(form.values), "errors": form.errors,
        "choices": form.choices, "clock_choices": form.clock_choices,
    }


def add_free_tools(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page of the lean, and
    lists its form in the sitemap (see info_pages.sitemap).

    The form is checked like every other form (csrf.py), and the page that
    reads it is limited per address like the kundli form (DEFAULT_LIMITS in
    rate_limit.py).
    """
    love = find_report(LOVE_ID)
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("love_or_arranged")]
    )

    @app.context_processor
    def free_pages() -> dict:
        """Gives the first page the list of free tools with their own page,
        and the tools' templates the names of the birth fields.
        """
        return {"free_pages": FREE_PAGES, "birth_field_names": FIELDS}

    def love_form(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "love_or_arranged.html", months=months(), report=love,
            both_from=BOTH_FROM, both_to=BOTH_TO, **form_parts(form),
            **(listed or {}),
        )
        return page, status

    @app.get("/love-or-arranged")
    def love_or_arranged():
        """Gives the form of the free "Love or arranged?" lean."""
        return love_form(listed=listing(
            app, "Love or arranged? Free quick lean", "love_or_arranged",
        ))

    @app.post("/love-or-arranged")
    def love_or_arranged_lean():
        """Takes the birth details. Gives the lean, without saving anything."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, LOVE_ADULTS)
        if form.errors:
            return love_form(form, 400)
        return render_template(
            "love_or_arranged_lean.html", lean=love_facts(form.chart, now),
            first=form.values, report=love,
        )
