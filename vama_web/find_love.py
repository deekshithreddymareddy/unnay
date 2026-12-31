"""The free page /when-will-i-find-love: "When will I find love?".

It shows how many of the next twelve months favour meeting somebody by
yourself and where most of them lie, the half-year in which the strongest time
of the next five years begins, the same for introductions, and the place to
which most of four planets point. All of it comes from the Love or Arranged
Marriage Report (vama/reports/love.py), so the page and the report always
agree. The months are only in the report, and the page says so.

The page promises nobody a partner and tells nobody to wait. As with the tools
in free_tools.py, nothing typed here is saved.
"""

from collections import Counter
from datetime import date, datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.chart_rules import lord_of_house
from vama.planet_rules import join_words
from vama.reports import find_report
from vama.reports.base import with_the
from vama.reports.love import leading_path
from vama.reports.timing_words import (
    NEXT_MONTHS, SUPPORTIVE, best_months_of_year,
)
from vama.reports.topics.love import SETTINGS
from vama.spouse_timing import Month
from vama.topic_timing import Stretch

from .birth_form import BirthForm
from .file_cache import day_in_india
from .found import has_lines
from .free_tools import LOVE_ID, form_parts, listing, months, read_adult
from .in_report import lines_of
from .job_timing import half_year
from .my_year import halves_text
from .parents_agree import AGES
from .places import PlaceIndex

# Counted in 2,000 random charts of people from 19 to 60 at four different
# dates; a test counts them again. In so many of 100 the strongest half-year
# begins within twelve months.
STRONGEST_IN_ONE_YEAR = 30
# Which way of meeting leads: in some of the next twelve months, and in all.
LEADS = {
    "own": "your own search leads in", "family": "introductions lead in",
    "both": "the two are close in",
}
ALL_YEAR = {
    "own": "your own search has more support than an introduction",
    "family": "an introduction has more support than your own search",
    "both": "the two ways are close to each other",
}


def is_love_season(today: date) -> bool:
    """Takes the date in India. True from 1 to 14 February, when the first
    page shows the free checks about love."""
    return today.month == 2 and today.day <= 14


def strongest(best: Stretch) -> str:
    """Takes the strongest half-year of a line. Says when it begins."""
    if best.first == 0:
        return "from next month"
    return f"from the {half_year(best.start)}"


def nearest(line: list) -> dict:
    """Takes the months of a line. Gives how many of the next twelve have more
    support than the rest, in which half-year they lie, and the half-year with
    most of them, or all that share the first place."""
    found = [item.month for item in best_months_of_year(line[:NEXT_MONTHS])]
    if not found:
        return {
            "count": 0, "best": "",
            "text": "The next twelve months are alike for it, so any of them "
                    "is as good as the others.",
        }
    verb = "has" if len(found) == 1 else "have"
    halves = Counter(f"the {half_year(month)}" for month in found)
    most = max(halves.values())
    return {
        "count": len(found),
        "best": join_words(
            [name for name, count in halves.items() if count == most]
        ),
        "text": f"Of the next twelve months, {len(found)} {verb} more "
                f"support than the rest. {halves_text(found)}",
    }


def leader(paths: dict) -> str:
    """Takes both lines of the report. Says which way of meeting has more
    support in the next twelve months."""
    counts = {"own": 0, "family": 0, "both": 0}
    for own, family in zip(
        paths["own"][:NEXT_MONTHS], paths["family"][:NEXT_MONTHS]
    ):
        counts[leading_path(own.score, family.score)] += 1
    for name, words in ALL_YEAR.items():
        if counts[name] == NEXT_MONTHS:
            return f"In all of the next twelve months {words}."
    parts = []
    for name, words in LEADS.items():
        if counts[name]:
            parts.append(f"{words} {counts[name]}")
    return f"Of the next twelve months, {join_words(parts)}."


def places_to_meet(facts: dict) -> list[dict]:
    """Takes the facts of the report. Gives the ways to meet that share the
    first place."""
    settings = facts["meeting"]["settings"]
    found = []
    for setting in settings:
        if setting["points"] == settings[0]["points"]:
            words = SETTINGS[setting["house"]]
            found.append({
                "title": words.title, "means": words.means,
                "helps": words.helps,
            })
    return found


def love_answer(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows."""
    facts = find_report(LOVE_ID).calculate(chart, now)
    paths = facts["paths"]
    planets = []
    for name in (
        lord_of_house(chart, 5), lord_of_house(chart, 11), "Venus", "Mars"
    ):
        if with_the(name) not in planets:
            planets.append(with_the(name))
    return {
        "strongest": strongest(paths["own_best"]),
        # Most people have their strongest half-year years away. The answer
        # then begins with the best time of the coming year.
        "far": paths["own_best"].first >= NEXT_MONTHS,
        "quiet": paths["own_best"].average < SUPPORTIVE,
        "near": nearest(paths["own"]),
        "planets": join_words(planets),
        "family_strongest": strongest(paths["family_best"]),
        "family_near": nearest(paths["family"]),
        "leader": leader(paths),
        "places": places_to_meet(facts),
        "lines": lines_of(LOVE_ID, facts),
    }


def add_find_love(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(LOVE_ID)

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("find_love")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        today = day_in_india(app.config["NOW"]())
        page = render_template(
            "find_love.html", months=months(), report=report,
            share=STRONGEST_IN_ONE_YEAR, **form_parts(form),
            example=half_year(Month(today.year, today.month) + 6),
            **(listed or {}),
        )
        return page, status

    @app.get("/when-will-i-find-love")
    def find_love():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "When will I find love? Free check", "find_love"
        ))

    @app.post("/when-will-i-find-love")
    def find_love_answer():
        """Takes the birth details. Gives the answer, without saving them."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, AGES)
        # The months of the report name ages some years ahead.
        if form.chart is not None and not has_lines(form.chart, now):
            form.errors["date"] = AGES
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "find_love_answer.html", first=form.values, report=report,
            answer=love_answer(form.chart, now),
        )
