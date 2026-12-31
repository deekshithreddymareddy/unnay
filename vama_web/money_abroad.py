"""Two free checks that people often ask for:

- /money-style: how a chart tends to earn, and whether it has a Dhana yoga;
- /life-abroad: which of the five signs for life abroad a chart has, with the
  reason of one, and the year in which it comes up next.

Neither adds any astrology. The first reads the facts of the Money and Wealth
Report (vama/reports/wealth.py), the second those of the report on places
(vama/reports/places.py). The windows for income, the leaks, the cities by
name, the reasons of the other signs, the dates of the linked periods and the
travel windows are only in the reports, and the pages say so.

The money page never names an amount and carries the sentence NOT_ADVICE. The
page on life abroad gives no advice on visas and promises nothing.

As with the tools in free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.astro_map import REACH, birth_points, city_by_id, helpful_lines
from vama.chart import Chart
from vama.chart_rules import lord_of_house
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE, start_with_the
from vama.reports.book import capital
from vama.reports.places import (
    OF_FIVE_SIGNS, abroad_facts, abroad_periods, abroad_reading, first_lasting,
    period_name,
)
from vama.reports.topics.places import HUBS
from vama.reports.wealth import NOT_ADVICE, style_names, top_styles
from vama.reports.yogas import fact_sentence
from vama.spouse_timing import ordinal
from vama.yogas import YOGA_TYPES

from .birth_form import BirthForm
from .found import OLDEST_AGE, has_lines, wealth_line
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_for
from .places import PlaceIndex

WEALTH_ID = "wealth"
PLACES_ID = "places"
AGES = f"This check is for ages {MINIMUM_AGE} to {OLDEST_AGE}."
# What each of the five signs asks, in the order of the report.
SIGN_NAMES = {
    "twelfth": "The lord of the 12th house, of distant places",
    "ninth": "The lord of the 9th house, of long journeys",
    "lagna": "The lord of the lagna, for you yourself",
    "rahu": "Rahu, read today as the planet of foreign places",
    "dasha": "The dasha you are in",
}


def dhana_headline(count: int) -> str:
    """Takes the number of Dhana yogas. Gives a short heading."""
    if not count:
        return "No Dhana yoga, and what that means"
    if count == 1:
        return "One Dhana yoga"
    return f"{count} Dhana yogas"


def money_facts(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the money page shows."""
    facts = find_report(WEALTH_ID).calculate(chart, now)
    ways = style_names(top_styles(facts))
    return {
        "style": capital(facts["style"]["name"]),
        "text": facts["style"]["text"],
        "ways": capital(ways), "ways_count": len(top_styles(facts)),
        "dhana": [fact_sentence(yoga["how"]) for yoga in facts["yogas"]],
        "dhana_title": dhana_headline(len(facts["yogas"])),
        "dhana_share": YOGA_TYPES["dhana"]["share"],
        "sentence": wealth_line(chart, facts),
    }


def cities_text(chart: Chart) -> str:
    """Takes a chart. Says how many of the cities where many Indians move have
    a helpful line within reach. Their names are in the report."""
    points = birth_points(chart)
    ids = [city_id for _, group in HUBS for city_id in group]
    count = 0
    for city_id in ids:
        city = city_by_id(city_id)
        closest = helpful_lines(points, city.latitude, city.longitude)[0]
        count += closest.km <= REACH
    if not count:
        return (
            f"Not one of the {len(ids)} cities that Indians often move to has "
            f"a helpful line of yours within {REACH:,} km."
        )
    verb = "has" if count == 1 else "have"
    return (
        f"{count} of the {len(ids)} cities that Indians often move to {verb} "
        f"a helpful line of yours within {REACH:,} km."
    )


def missing_text(chart: Chart) -> str:
    """Takes a chart with none of the five signs. Says where the lord of the
    12th house sits instead, as the one reason of the page."""
    lord = lord_of_house(chart, 12)
    return (
        f"{start_with_the(lord)} sits in your "
        f"{ordinal(chart.planets[lord].house)} house. Houses 1, 9 and 12 "
        "count."
    )


def when_text(chart: Chart, now: datetime) -> tuple[str, str]:
    """Takes a chart and the time. Gives a sentence on when life abroad comes
    up, and its reason. It is the period that the report names first, with
    its year only. The dates and the other periods are in the report."""
    rows = abroad_periods(chart, now)
    if not rows:
        return (
            "Not through a dasha period of the next five years.",
            "None of them is linked with the houses of distant places. A "
            "move in these years rests on your own plans, and the chart says "
            "nothing against it.",
        )
    both = [row for row in rows if row["both"]]
    first = first_lasting(both or rows)
    when = "It comes up now."
    if not first["open"]:
        when = f"It comes up next in {first['start'][-4:]}."
    how = "Both its planets are" if both else "One of its two planets is"
    verb = "runs" if first["open"] else "begins"
    return when, (
        f"The dasha period {period_name(first)} {verb} then. {how} linked "
        "with your houses of distant places."
    )


def life_abroad_facts(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page on life abroad shows."""
    abroad = abroad_facts(chart, now)
    count = abroad["count"]
    rows = []
    # Each sign gets its yes or no. The reason stands with the first sign
    # that is present, or with the first one of all; the report has the rest.
    signs = abroad["signs"]
    shown = next((key for key in SIGN_NAMES if signs[key]), "twelfth")
    for key, name in SIGN_NAMES.items():
        text = ""
        if key == shown:
            text = f"{signs[key]}." if signs[key] else missing_text(chart)
        rows.append({"name": name, "found": bool(signs[key]), "text": text})
    when, when_why = when_text(chart, now)
    return {
        "count": count, "rows": rows, "when": when, "when_why": when_why,
        "headline": OF_FIVE_SIGNS[count],
        "reading": capital(abroad_reading(count).removeprefix("So ")),
        "cities": cities_text(chart),
    }


def add_money_abroad(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds both checks. Their forms are
    limited per address like the kundli form (rate_limit.py)."""
    wealth = find_report(WEALTH_ID)
    world = find_report(PLACES_ID)

    def check_paths() -> list[str]:
        """Gives the addresses of both forms, for the sitemap."""
        return [url_for("money_style"), url_for("life_abroad")]

    app.extensions.setdefault("sitemap", []).append(check_paths)

    def read(now: datetime) -> BirthForm:
        """Reads the form of this request. Some periods named in an answer lie
        years ahead, so nobody over OLDEST_AGE gets one."""
        form = read_adult(request.form, places, now, AGES)
        if form.chart is not None and not has_lines(form.chart, now):
            form.errors["date"] = AGES
        return form

    def money_form(form: BirthForm | None = None, status: int = 200,
                   listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "money_style.html", months=months(), report=wealth,
            not_advice=NOT_ADVICE, share=YOGA_TYPES["dhana"]["share"],
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/money-style")
    def money_style():
        """Gives the form of the money check."""
        return money_form(listed=listing(
            app, "Money and Dhan Yoga: free check", "money_style"
        ))

    @app.post("/money-style")
    def money_style_answer():
        """Takes the birth details. Gives the style, without saving it."""
        now = app.config["NOW"]()
        form = read(now)
        if form.errors:
            return money_form(form, 400)
        return render_template(
            "money_style_answer.html", first=form.values, report=wealth,
            answer=money_facts(form.chart, now), not_advice=NOT_ADVICE,
            lines=lines_for(WEALTH_ID, form.chart, now),
        )

    def abroad_form(form: BirthForm | None = None, status: int = 200,
                    listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "life_abroad.html", months=months(), report=world,
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/life-abroad")
    def life_abroad():
        """Gives the form of the check on life abroad."""
        return abroad_form(listed=listing(
            app, "Will I settle abroad? Free check", "life_abroad"
        ))

    @app.post("/life-abroad")
    def life_abroad_answer():
        """Takes the birth details. Gives the signs, without saving them."""
        now = app.config["NOW"]()
        form = read(now)
        if form.errors:
            return abroad_form(form, 400)
        return render_template(
            "life_abroad_answer.html", first=form.values, report=world,
            answer=life_abroad_facts(form.chart, now),
            lines=lines_for(PLACES_ID, form.chart, now),
        )
