"""The free page /exam-timing: when to sit an exam and when to study.

It shows two half-years: the next window for an exam or an interview, and the
next one for study. Both come from the plans "A new job or role" and "Further
study" of the Career Report (vama/reports/career.py), so the page and the
report always agree. The months are only in the report, and the page says so.

The page foretells no result, and it tells nobody to skip an exam. It is for
adults only, like the reports. As with the tools in free_tools.py, nothing
typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, url_for

from vama.chart import Chart
from vama.chart_rules import strength_total
from vama.planet_rules import join_words
from vama.reports import find_report
from vama.reports.career import NEXT_MONTHS, PLANS

from .birth_form import BirthForm
from .free_tools import form_parts, listing, months
from .in_report import lines_for
from .job_timing import IN_FIVE, window_answer, window_reasons
from .places import PlaceIndex
from .work_checks import CAREER_ID, read_worker

# The houses of the exam: rivals and the post. The plan calls the 6th house
# "daily work"; for an exam its other old meaning counts, competition.
EXAM_HOUSES = {10: "career", 6: "competition"}
STUDY_HOUSES = next(
    plan["houses"] for plan in PLANS if plan["id"] == "study"
)
# Of 100 random charts of people from 19 to 60, how many have a window within
# twelve months. Counted in 4,000 charts at four different dates; a test
# counts them again.
EXAM_IN_ONE_YEAR = 91
STUDY_IN_ONE_YEAR = 97

# BPHS 3.12-13 calls the Moon the mind, Mercury the giver of speech and
# Jupiter the giver of knowledge. What that means for a way to study is our
# own reading. With equal points the first one here counts.
WAYS_TO_STUDY = {
    "Mercury": (
        "Mercury", "Learn by solving. Practice papers, short notes and "
        "explaining an answer out loud suit you more than reading a chapter "
        "again.",
    ),
    "Jupiter": (
        "Jupiter", "Learn from the whole to the parts. One good book for each "
        "subject, a teacher and a group to teach in turn suit you more than "
        "many loose notes.",
    ),
    "Moon": (
        "the Moon", "Learn by rhythm. The same hours each day, short "
        "revisions and enough sleep suit you more than long nights before the "
        "exam.",
    ),
}


def plan_of(facts: dict, plan_id: str) -> dict:
    """Takes the facts of the Career Report. Gives one of its plans."""
    return next(plan for plan in facts["plans"] if plan["id"] == plan_id)


def next_window(plan: dict) -> dict | None:
    """Takes a plan. Gives its best window of the next twelve months, or the
    best one of all five years if no window begins that soon, or None."""
    best = plan["best"]
    if best is not None and best["first"] < NEXT_MONTHS:
        return best
    return plan["near"] or best


def reason_text(plan: dict, window: dict, houses: dict) -> str:
    """Takes a plan, one of its windows and the houses with their meanings.
    Says what the window rests on."""
    reasons = window_reasons(plan, window, houses)
    if reasons["sub"]:
        return f"It lies in a sub-period (antardasha). {reasons['sub']}"
    parts = [reasons["short"], reasons["jupiter"]]
    if reasons["stretch"]:
        parts.append("your strongest half-year for work")
    # Two "on", because "a short period of Venus and Jupiter in the 9th sign"
    # would read as one thing.
    rests = ", and on ".join(part for part in parts if part)
    return (
        "It is a lighter window, without a sub-period of its own. It rests "
        f"on {rests}."
    )


def side_answer(facts: dict, plan_id: str, houses: dict) -> dict | None:
    """Takes the facts of the report and a plan. Gives its next window as the
    page shows it, or None. "stronger" is the half-year of the window with
    the most support in five years, if that is another one, else ""."""
    plan = plan_of(facts, plan_id)
    window = next_window(plan)
    if window is None:
        return None
    answer = window_answer(facts, window)
    best = window_answer(facts, plan["best"])["half"]
    return {
        **answer, "first": window["first"],
        "reason": reason_text(plan, window, houses),
        "stronger": best if best != answer["half"] else "",
    }


def order_text(exam: dict | None, study: dict | None) -> str:
    """Takes both answers. Says how the two windows stand to each other."""
    if exam is None or study is None:
        return ""
    if exam["open"] and study["open"]:
        return (
            "Both windows are open now, so study and exam can go hand in "
            "hand."
        )
    if study["first"] == exam["first"]:
        return (
            "Both windows open at the same time. Do not wait with your "
            "preparation until then."
        )
    if study["first"] < exam["first"]:
        return (
            "The window for study opens first, which is a good order: first "
            "prepare, then sit the exam."
        )
    return (
        "The window for the exam opens first. Do not wait with your "
        "preparation for the other one."
    )


def best_way(chart: Chart) -> dict:
    """Takes a chart. Gives the strongest of the three planets of learning,
    by the strength table of the kundli, and the way to study it suits. Of
    planets with equal points it gives all, with the way of each."""
    points = {name: strength_total(chart, name) for name in WAYS_TO_STUDY}
    most = max(points.values())
    best = [WAYS_TO_STUDY[name] for name in points if points[name] == most]
    names = join_words([name for name, _ in best])
    if len(best) == 1:
        lead = f"{names} is the strongest in your chart."
    else:
        lead = f"{names} are the strongest in your chart, with equal points."
    return {
        "planet": names, "lead": lead, "texts": [text for _, text in best],
    }


def exam_answer(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows."""
    facts = find_report(CAREER_ID).calculate(chart, now)
    exam = side_answer(facts, "job", EXAM_HOUSES)
    study = side_answer(facts, "study", STUDY_HOUSES)
    return {
        "exam": exam, "study": study, "order": order_text(exam, study),
        "way": best_way(chart),
    }


def add_exam_timing(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(CAREER_ID)

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("exam_timing")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "exam_timing.html", months=months(), report=report,
            exam_share=EXAM_IN_ONE_YEAR, study_share=STUDY_IN_ONE_YEAR,
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/exam-timing")
    def exam_timing():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "Exam timing by kundli: free check", "exam_timing"
        ))

    @app.post("/exam-timing")
    def exam_timing_answer():
        """Takes the birth details. Gives the answer, without saving them."""
        now = app.config["NOW"]()
        form = read_worker(places, now)
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "exam_timing_answer.html", first=form.values, report=report,
            answer=exam_answer(form.chart, now), years=IN_FIVE,
            lines=lines_for(CAREER_ID, form.chart, now),
            exam_share=EXAM_IN_ONE_YEAR,
        )
