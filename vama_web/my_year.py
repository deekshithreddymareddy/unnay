"""The free page /horoscope-by-date-of-birth: "My 2027 by date of birth".

The rashifal pages are for everybody with the same Moon sign. This one reads
the whole chart: how many of the next twelve months are stronger for love,
work and money, how many of them lie in each half of the year, where Jupiter
and Saturn go in this chart, and whether Sade Sati runs.

All of it comes from the Year Ahead Report (vama/reports/year.py), so the page
and the report always agree. Which months they are is only in the report, and
the page says so. As with the tools in free_tools.py, nothing typed here is
saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.planet_rules import join_words
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE
from vama.reports.book import area, capital
from vama.reports.year import SIDES, YEAR_MONTHS, dates_of
from vama.reports.year_saturn import answer_text, cycle_line
from vama.spouse_timing import Month

from .birth_form import BirthForm
from .file_cache import day_in_india
from .found import OLDEST_AGE, has_lines
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_for, many
from .job_timing import half_year
from .places import PlaceIndex
from .star_tools import first_year

YEAR_ID = "year"
AGES = f"This check is for ages {MINIMUM_AGE} to {OLDEST_AGE}."
# Counted in 4,000 random charts of people from 19 to 60 at four different
# dates; a test counts them again. So many stronger months one side has on
# average, so many charts in 100 have none for one side, and none at all.
USUAL_MONTHS = 4
NONE_FOR_A_SIDE = 35
NONE_AT_ALL = 9
# With so few stronger months nothing "leads" a year (our own limit).
FEW_MONTHS = 2
# What a side without a stronger month is good for (our own words).
QUIET_WORDS = {
    "love": "It suits getting to know each other, without a deadline.",
    "work": "It suits learning, order and finishing what lies open.",
    "money": "It suits counting, sorting and saving.",
}


def halves_text(stronger: list[Month]) -> str:
    """Takes the stronger months of a side. Says how many of them lie in
    which half-year, without naming a month."""
    halves = {}
    for month in stronger:
        name = f"the {half_year(month)}"
        halves[name] = halves.get(name, 0) + 1
    if len(halves) == 1:
        name = next(iter(halves))
        if len(stronger) == 1:
            return f"It lies in {name}."
        return f"{'Both' if len(stronger) == 2 else 'All'} lie in {name}."
    parts = [f"{count} in {name}" for name, count in halves.items()]
    return f"You find {join_words(parts)}."


def side_view(side: dict, name: str) -> dict:
    """Takes the facts of one side of life in the report and its id. Gives
    its number of stronger months and one or two sentences."""
    stronger = [row["month"] for row in side["months"]
                if row["band"] == "stronger"]
    if stronger:
        text = halves_text(stronger)
        count = many(len(stronger), "stronger month")
    else:
        text = QUIET_WORDS[name]
        count = "No stronger month"
        if side["next_strong"]:
            text += " Stronger months follow after this year."
    return {
        "name": SIDES[name]["name"], "short": SIDES[name]["short"].lower(),
        "stronger": len(stronger), "text": text, "count": count,
    }


def without_repeats(sides: list[dict]) -> list[dict]:
    """Takes the three sides. Where a side has the same sentence about its
    half-years as one before it, it gets a shorter one that says so."""
    first_with = {}
    for side in sides:
        earlier = first_with.setdefault(side["text"], side["short"])
        if earlier != side["short"] and side["stronger"]:
            if " and " in side["text"]:
                side["text"] = f"Spread over the year as for {earlier}."
            else:
                side["text"] = f"The same half-year as for {earlier}."
    return sides


def headline(sides: list[dict]) -> tuple[str, str]:
    """Takes the three sides. Gives the answer in a few words, and one
    sentence with the reason."""
    most = max(side["stronger"] for side in sides)
    if not most:
        return "A year to prepare", (
            "The next twelve months have no stronger one for love, work or "
            "money. That is time to learn, to save and to plan."
        )
    names = [side["short"] for side in sides if side["stronger"] == most]
    if len(names) == len(sides):
        return "An even year", (
            f"Love, work and money each have {many(most, 'stronger month')} "
            "in the next twelve."
        )
    verb = "leads" if len(names) == 1 else "lead"
    has = "has" if len(names) == 1 else "each have"
    big = f"{capital(join_words(names))} {verb} your year"
    if most <= FEW_MONTHS:
        big = f"A calm year, with {join_words(names)} in front"
    return big, (
        f"{capital(join_words(names))} {has} {many(most, 'stronger month')} "
        "in the next twelve, more than "
        f"{'the other two sides' if len(names) == 1 else 'the third side'} "
        "of your life."
    )


def year_answer(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows."""
    facts = find_report(YEAR_ID).calculate(chart, now)
    sides = without_repeats(
        [side_view(facts["sides"][name], name) for name in SIDES]
    )
    big, why = headline(sides)
    moves = []
    for item in facts["changes"]:
        if item["house"]:
            moves.append({
                "date": item["date"], "words": item["words"],
                "area": area(item["house"]),
            })
    dashas = len(facts["changes"]) - len(moves)
    times = "once" if dashas == 1 else many(dashas, "time")
    return {
        "dates": dates_of(facts), "big": big, "why": why, "sides": sides,
        "moves": moves, "in_all": YEAR_MONTHS,
        "dashas": f"Your antardasha changes {times} in these months too."
                  if dashas else "",
        "saturn": answer_text(facts["saturn"]),
        "cycle": cycle_line(facts["saturn"]),
    }


def add_my_year(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(YEAR_ID)

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("my_year")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "my_year.html", months=months(), report=report,
            year=first_year(day_in_india(app.config["NOW"]())),
            usual=USUAL_MONTHS, none_for_side=NONE_FOR_A_SIDE,
            none_at_all=NONE_AT_ALL, **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/horoscope-by-date-of-birth")
    def my_year():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "Yearly horoscope by date of birth: free check", "my_year"
        ))

    @app.post("/horoscope-by-date-of-birth")
    def my_year_answer():
        """Takes the birth details. Gives the answer, without saving them."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, AGES)
        # The months are compared with five years ahead, as in the report.
        if form.chart is not None and not has_lines(form.chart, now):
            form.errors["date"] = AGES
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "my_year_answer.html", first=form.values, report=report,
            answer=year_answer(form.chart, now), usual=USUAL_MONTHS,
            lines=lines_for(YEAR_ID, form.chart, now),
        )
