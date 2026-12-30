"""Two free checks about work from one person's birth details:

- /job-or-business: which way the chart leans, with one reason for it;
- /which-career: the kind of work the chart speaks for.

Neither adds any astrology. The lean is the meter of the Business or Job
Report (vama/reports/business.py), the kind of work comes from the Career
Report (vama/reports/career.py), and the kundli page uses both. The
percentage, the other reasons and fields and the dates are only in the
reports, and the pages say so.

As with the tools in free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE, with_the
from vama.reports.book import capital, join_words
from vama.reports.business import (
    BALANCED_FROM, BALANCED_TO, RULES, biggest_reasons, build_highlight,
    find_flips, plain_reason,
)
from vama.reports.career import (
    MODERN_FIELDS, OLD_FIELDS, WORK_THEMES, fields_opening, leading_fields,
)

from .birth_form import BirthForm
from .found import OLDEST_AGE, career_line, has_lines
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_of, many
from .places import PlaceIndex

BUSINESS_ID = "business"
CAREER_ID = "career"
AGES = f"This check is for ages {MINIMUM_AGE} to {OLDEST_AGE}."


def changes_text(count: int) -> str:
    """Takes how often the lean moves to another side in the next ten years.
    Gives one sentence without the dates, which are in the report."""
    if not count:
        return (
            "Over the next ten years the answer stays on this side in every "
            "period."
        )
    times = {1: "once", 2: "twice"}.get(count, f"{count} times")
    return (
        f"The running dasha counts too, so the answer changes {times} in the "
        "next ten years."
    )


def business_facts(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page of the lean shows: the
    side, and one reason for it. The percentage, the other reasons and the
    dates are only in the report."""
    facts = find_report(BUSINESS_ID).calculate(chart, now)
    highlight = build_highlight(facts)
    reason = None
    found = biggest_reasons(facts)
    if found:
        number, side = found[0]
        name = "your own business" if side == "business" else "a job"
        reason = {"side": name, "text": plain_reason(facts, number, side)}
    count = len(find_flips(facts))
    dates = ""
    if count:
        dates = (
            f"{many(count, 'date')} in the next ten years on which the "
            "answer changes."
        )
    return {
        "small": highlight["small"], "big": highlight["big"],
        "reason": reason, "changes": changes_text(count),
        "lines": lines_of(
            BUSINESS_ID, facts, "How strong the lean is, as a percentage, "
            "for your birth chart and for today.", dates,
        ),
    }


def career_facts(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page on careers shows: the
    first field of work. The others are only in the report."""
    facts = find_report(CAREER_ID).calculate(chart, now)
    leading = leading_fields(facts)
    rows = leading["first"] + leading["second"]
    planet = rows[0]["planet"]
    more = ""
    if len(rows) > 1:
        names = join_words([with_the(row["planet"]) for row in rows[1:]])
        more = f"The work that {names} adds, and how the fields can mix."
    return {
        "field": {
            "planet": planet, "today": capital(MODERN_FIELDS[planet]),
            "old": OLD_FIELDS[planet], "theme": WORK_THEMES[planet][0],
        },
        "opening": fields_opening(leading),
        "sentence": career_line(chart, facts),
        "lines": lines_of(
            CAREER_ID, facts, more,
            "Your way of working, from your 10th house and its lord.",
        ),
    }


def read_worker(places: PlaceIndex, now: datetime) -> BirthForm:
    """Reads the form of this request. The strongest half-year lies up to
    five years ahead, so nobody over OLDEST_AGE gets one."""
    form = read_adult(request.form, places, now, AGES)
    if form.chart is not None and not has_lines(form.chart, now):
        form.errors["date"] = AGES
    return form


def add_work_checks(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds both checks. Their forms are
    limited per address like the kundli form (rate_limit.py)."""
    business = find_report(BUSINESS_ID)
    career = find_report(CAREER_ID)

    def check_paths() -> list[str]:
        """Gives the addresses of both forms, for the sitemap."""
        return [url_for("job_or_business"), url_for("which_career")]

    app.extensions.setdefault("sitemap", []).append(check_paths)

    def business_form(form: BirthForm | None = None, status: int = 200,
                      listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "job_or_business.html", months=months(), report=business,
            rules=len(RULES), balanced_from=BALANCED_FROM,
            balanced_to=BALANCED_TO, **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/job-or-business")
    def job_or_business():
        """Gives the form of the lean."""
        return business_form(listed=listing(
            app, "Job or business? Free check", "job_or_business"
        ))

    @app.post("/job-or-business")
    def job_or_business_answer():
        """Takes the birth details. Gives the lean, without saving it."""
        now = app.config["NOW"]()
        form = read_worker(places, now)
        if form.errors:
            return business_form(form, 400)
        return render_template(
            "job_or_business_answer.html", first=form.values, report=business,
            answer=business_facts(form.chart, now),
        )

    def career_form(form: BirthForm | None = None, status: int = 200,
                    listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "which_career.html", months=months(), report=career,
            fields=[{"planet": planet, "old": OLD_FIELDS[planet],
                     "today": MODERN_FIELDS[planet]}
                    for planet in OLD_FIELDS],
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/which-career")
    def which_career():
        """Gives the form of the check on careers."""
        return career_form(listed=listing(
            app, "Which career suits me? Free check", "which_career"
        ))

    @app.post("/which-career")
    def which_career_answer():
        """Takes the birth details. Gives the kind of work, without saving."""
        now = app.config["NOW"]()
        form = read_worker(places, now)
        if form.errors:
            return career_form(form, 400)
        return render_template(
            "which_career_answer.html", first=form.values, report=career,
            answer=career_facts(form.chart, now),
        )
