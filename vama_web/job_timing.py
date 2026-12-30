"""The free page /when-will-i-get-a-job: "When will I get a job?".

It shows the half-year in which the next window for a new job opens, the one
of the window with the most support in five years, and which of three signs
come together then. All of it comes from the plan "A new job or role" of the
Career Report (vama/reports/career.py), so the page and the report always
agree. The months are only in the report, and the page says so.

The page promises no job and tells nobody to wait. As with the tools in
free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, url_for

from vama.chart import Chart
from vama.planet_rules import join_words
from vama.reports import find_report
from vama.reports.base import start_with_the, with_the
from vama.reports.book import capital
from vama.reports.career import (
    LATER_FROM, MONTHS, NEXT_MONTHS, PLANS, STRETCH_REASON, YEARS, house_list,
)
from vama.reports.career_service import NUMBERS
from vama.spouse_timing import Month

from .ask_chart import lord_answer
from .birth_form import BirthForm
from .free_tools import form_parts, listing, months
from .in_report import lines_for
from .places import PlaceIndex
from .work_checks import CAREER_ID, read_worker

PLAN_ID = "job"
IN_FIVE = NUMBERS[YEARS]  # "five"
HOUSES = next(plan["houses"] for plan in PLANS if plan["id"] == PLAN_ID)
# How the reason of a month begins when Jupiter stands well for study.
JUPITER_START = "Jupiter in the "
# Of 100 random charts of people from 19 to 60, how many have such a window.
# Counted in 4,000 charts at four different dates; a test counts them again.
SUB_PERIOD_IN_FIVE_YEARS = 72
SUB_PERIOD_IN_ONE_YEAR = 34
ANY_IN_ONE_YEAR = 91


def half_year(month: Month) -> str:
    """Takes a month. Gives "first half of 2027" or "second half of 2027"."""
    name = "first" if month.month <= 6 else "second"
    return f"{name} half of {month.year}"


def window_end(facts: dict, window: dict) -> str:
    """Takes a window of the plan. Gives one sentence on how long it stays
    open, or "" if it ends in the half-year in which it opens."""
    # A window of the next twelve months is cut off there (career.clipped).
    last = window.get("runs_to", window["last"])
    if last >= MONTHS - 1:
        return f"It lasts to the end of the {IN_FIVE} years we looked at."
    if window["first"] == 0 and last <= LATER_FROM:
        return "It closes within the next three months."
    opens = half_year(facts["months"][window["first"]]["month"])
    ends = half_year(facts["months"][last]["month"])
    if window["first"] == 0:
        return f"It stays open into the {ends}."
    return "" if ends == opens else f"It lasts into the {ends}."


def window_answer(facts: dict, window: dict) -> dict:
    """Takes a window of the plan. Gives its heading, such as "First half of
    2027", and a sentence on its end and its strongest part."""
    opens = half_year(facts["months"][window["first"]]["month"])
    lines = [window_end(facts, window)]
    if window["peak"]:
        peak = half_year(facts["months"][window["peak"][0]]["month"])
        if window["peak"][0] == 0:
            lines.append("Its strongest part runs now.")
        elif peak != opens or window["first"] == 0:
            lines.append(f"Its strongest part begins in the {peak}.")
    return {
        "open": window["first"] == 0, "half": opens,
        "text": " ".join(line for line in lines if line),
    }


def window_reasons(plan: dict, window: dict, houses: dict = HOUSES) -> dict:
    """Takes the plan, one of its windows and the houses of the plan with
    their meanings. Gives why it counts: "sub", the lord of the sub-period
    and its house, "short", the short periods inside it, "stretch", True if
    the strongest half-year for work meets it, and "jupiter", the places of
    Jupiter that count (only the plan for study has them)."""
    rows = plan["rows"][window["first"]:window["last"] + 1]
    shorts = []
    jupiter = []
    for row in rows:
        if row["part"] and with_the(row["part"]) not in shorts:
            shorts.append(with_the(row["part"]))
        for reason in row["reasons"]:
            if reason.startswith(JUPITER_START) and reason not in jupiter:
                jupiter.append(reason)
    antar = window["antar"]
    sub = ""
    if antar:
        rules = house_list(plan["lords"][antar], houses)
        sub = f"{start_with_the(antar)} is the {rules}."
    word = "a short period" if len(shorts) == 1 else "short periods"
    return {
        "sub": sub,
        "short": f"{word} of {join_words(shorts)}" if shorts else "",
        "stretch": any(STRETCH_REASON in row["reasons"] for row in rows),
        "jupiter": join_words(jupiter),
    }


def near_text(plan: dict, window: dict) -> str:
    """Takes the plan and the best window of the next twelve months. Says
    what it rests on."""
    reasons = window_reasons(plan, window)
    if reasons["sub"]:
        return f"A sub-period for work runs then. {reasons['sub']}"
    parts = [reasons["short"]] if reasons["short"] else []
    if reasons["stretch"]:
        parts.append("your strongest half-year for work")
    return (
        "It is a lighter window, because no sub-period for work runs then. "
        f"It rests on {join_words(parts)}."
    )


def job_signs(plan: dict, window: dict) -> list[dict]:
    """Takes the plan and its window with the most support. Gives the three
    signs of the report, whether each counts there, and why."""
    reasons = window_reasons(plan, window)
    return [
        {
            "name": "The sub-period (antardasha) belongs to a planet that "
                    "rules your 10th or 6th house",
            "counts": bool(reasons["sub"]), "why": reasons["sub"],
        },
        {
            "name": "A short period (pratyantardasha) of such a planet "
                    "falls into it",
            "counts": bool(reasons["short"]),
            "why": f"{capital(reasons['short'])}." if reasons["short"] else "",
        },
        {
            "name": "Your strongest half-year for work as a whole meets it",
            "counts": reasons["stretch"],
            "why": "It adds up both dasha lords, Jupiter and Saturn."
                   if reasons["stretch"] else "",
        },
    ]


def job_answer(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows. "near" is the
    best window of the next twelve months and "best" the one of all five
    years; "same" says that they are one. Each can be None."""
    facts = find_report(CAREER_ID).calculate(chart, now)
    plan = next(plan for plan in facts["plans"] if plan["id"] == PLAN_ID)
    best = plan["best"]
    same = best is not None and best["first"] < NEXT_MONTHS
    near = best if same else plan["near"]
    signs = job_signs(plan, best) if best else []
    return {
        "near": window_answer(facts, near) if near else None,
        "near_text": near_text(plan, near) if near else "",
        "best": window_answer(facts, best) if best else None,
        "same": same,
        "signs": signs, "count": sum(sign["counts"] for sign in signs),
        "tenth": lord_answer(chart, 10),
    }


def add_job_timing(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(CAREER_ID)

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("job_timing")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "job_timing.html", months=months(), report=report, years=IN_FIVE,
            five_years=SUB_PERIOD_IN_FIVE_YEARS,
            one_year=SUB_PERIOD_IN_ONE_YEAR, any_window=ANY_IN_ONE_YEAR,
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/when-will-i-get-a-job")
    def job_timing():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "When will I get a job? Free check", "job_timing"
        ))

    @app.post("/when-will-i-get-a-job")
    def job_timing_answer():
        """Takes the birth details. Gives the answer, without saving them."""
        now = app.config["NOW"]()
        form = read_worker(places, now)
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "job_timing_answer.html", first=form.values, report=report,
            answer=job_answer(form.chart, now), years=IN_FIVE,
            five_years=SUB_PERIOD_IN_FIVE_YEARS,
            any_window=ANY_IN_ONE_YEAR,
            lines=lines_for(CAREER_ID, form.chart, now),
        )
