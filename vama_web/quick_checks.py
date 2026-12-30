"""Two more free checks from one person's birth details:

- /when-will-i-marry: the age at the most favourable half-year for marriage,
  an earlier age at which the months already come close to it, if there is
  one, and which signs come together in that half-year;
- /mangal-dosha: whether Mars counts as Mangal dosha, and the exceptions.

Neither adds any astrology. The age is the one of the Marriage Timing Report
(vama/reports/spouse.py), and the kundli page shows it too. The months are
only in the report, and the page says so. The Mars check is the one of the
kundli page and of the Kundli Matching report (vama/question_manglik.py).

As with the tools in free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.question_manglik import MANGLIK_HOUSES, answer_manglik
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE
from vama.spouse_timing import CLEAR_LINK, HORIZON_MONTHS

from .ask_chart import lord_answer
from .birth_form import BirthForm
from .found import (
    OLDEST_AGE, age_in, has_lines, sooner_age, spouse_ages, spouse_line,
)
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_for
from .places import PlaceIndex

MARRIAGE_ID = "spouse"
MATCHING_ID = "milan"
ADULTS = f"This check is for people aged {MINIMUM_AGE} or older."
MARRIAGE_AGES = f"This check is for ages {MINIMUM_AGE} to {OLDEST_AGE}."


def period_sign(main: dict, level: str, key: str) -> dict:
    """Takes the best stretch, "mahadasha" or "antardasha", and the name of
    that sign in its months. Gives the sign, and why it counts or not."""
    counts = any(row[key] for row in main["rows"])
    names = []
    for item in main["dashas"]:
        # The stretch can hold a second planet without a clear link.
        if item["level"] == level and item["points"] >= CLEAR_LINK:
            names.append(f"{item['lord']} {item['why']}")
    name = "main period" if level == "mahadasha" else "sub-period"
    return {
        "name": f"The {name} ({level}) belongs to a planet with a strong "
                "link to marriage",
        "counts": counts,
        "why": "; ".join(names) + "." if counts and names else "",
    }


def transit_sign(main: dict, planet: str) -> dict:
    """Takes the best stretch and "Jupiter" or "Saturn". Gives that sign."""
    texts = [row[planet.lower()] for row in main["rows"]
             if row[planet.lower()]]
    return {
        "name": f"{planet} reaches a place of marriage in your chart",
        "counts": bool(texts), "why": f"{texts[0]}." if texts else "",
    }


def marriage_facts(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the marriage page shows."""
    facts = find_report(MARRIAGE_ID).calculate(chart, now)
    main = facts["main"]
    signs = [
        period_sign(main, "mahadasha", "maha_on"),
        period_sign(main, "antardasha", "antar_on"),
        transit_sign(main, "Jupiter"),
        transit_sign(main, "Saturn"),
    ]
    age = age_in(chart, main["start"])
    sooner = sooner_age(chart, facts)
    return {
        "age": age,
        # "Age 30 or 32" when an earlier time scores almost the same.
        "ages": spouse_ages(chart, facts),
        "sooner": sooner,
        "sentence": spouse_line(chart, facts),
        "signs": signs,
        "count": sum(sign["counts"] for sign in signs),
        "seventh": lord_answer(chart, 7),
        "first_month": facts["first_month"],
        "years": HORIZON_MONTHS // 12,
    }


def add_quick_checks(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds both checks. Their forms are
    limited per address like the kundli form (rate_limit.py)."""
    marriage = find_report(MARRIAGE_ID)
    matching = find_report(MATCHING_ID)

    def check_paths() -> list[str]:
        """Gives the addresses of both forms, for the sitemap."""
        return [url_for("marriage_age"), url_for("mangal_dosha")]

    app.extensions.setdefault("sitemap", []).append(check_paths)

    def marriage_form(form: BirthForm | None = None, status: int = 200,
                      listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "marriage_age.html", months=months(), report=marriage,
            years=HORIZON_MONTHS // 12, **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/when-will-i-marry")
    def marriage_age():
        """Gives the form of the marriage check."""
        return marriage_form(listed=listing(
            app, "When will I get married? Free check", "marriage_age"
        ))

    @app.post("/when-will-i-marry")
    def marriage_age_answer():
        """Takes the birth details. Gives the age, without saving anything."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, MARRIAGE_AGES)
        if form.chart is not None and not has_lines(form.chart, now):
            form.errors["date"] = MARRIAGE_AGES
        if form.errors:
            return marriage_form(form, 400)
        return render_template(
            "marriage_age_answer.html", first=form.values, report=marriage,
            answer=marriage_facts(form.chart, now),
            lines=lines_for(MARRIAGE_ID, form.chart, now),
        )

    def mars_form(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "mangal_dosha.html", months=months(), report=matching,
            houses=MANGLIK_HOUSES, **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/mangal-dosha")
    def mangal_dosha():
        """Gives the form of the Mangal dosha check."""
        return mars_form(listed=listing(
            app, "Free Mangal dosha check", "mangal_dosha"
        ))

    @app.post("/mangal-dosha")
    def mangal_dosha_answer():
        """Takes the birth details. Gives the result, without saving it."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, ADULTS)
        if form.errors:
            return mars_form(form, 400)
        return render_template(
            "mangal_dosha_answer.html", first=form.values, report=matching,
            answer=answer_manglik(form.chart),
        )
