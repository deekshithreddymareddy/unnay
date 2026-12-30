"""The free rashifal: /rashifal, one page for each Moon sign and year.

It uses the transits from the birth Moon that the old books describe
(vama/rashi_year.py) and the texts of the learning pages. One page is for
about a twelfth of all people, and it says so. The Year Ahead Report reads
one person's own chart.
"""

import calendar
from datetime import date

from flask import Flask, abort, redirect, render_template, request, url_for
from zoneinfo import ZoneInfo

from vama.constants import RASHIS, SIGN_LORDS, SIGNS
from vama.rashi_year import SLOW_PLANETS, RashiYear, Visit, rashi_year
from vama.reports import find_report
from vama.reports.base import with_the

from .info_pages import site_address
from .learn import rashi_slug
from .star_ids import whatsapp_link
from .star_tools import first_year, is_over
from .structured_data import CONTEXT

YEAR_ID = "year"
SADE_SATI_LINE = (
    "It is read as a time of duty, patience and slower results. Many people "
    "do well in it."
)
DHAIYA_LINE = (
    "It is a custom to name it, and it is read as a time for steady work."
)


def rashi_id(sign_index: int) -> str:
    """Takes a sign, 0 = Aries. Gives its name in an address: "mesha"."""
    return RASHIS[sign_index].lower()


RASHI_IDS = tuple(rashi_id(number) for number in range(12))


def new_year_block(today: date) -> dict | None:
    """Takes the date in India. Gives the first page what it shows about the
    new year from 15 November to 31 January, or None in the other months."""
    if today.month == 1:
        year = today.year
    elif today >= date(today.year, 11, 15):
        year = today.year + 1
    else:
        return None
    signs = [{"id": rashi_id(number), "rashi": rashi, "sign": SIGNS[number]}
             for number, rashi in enumerate(RASHIS)]
    return {"year": year, "signs": signs, "report": find_report(YEAR_ID)}


def day_text(day: date) -> str:
    """Takes a date. Gives "25 January"."""
    return f"{day.day} {day:%B}"


def span_text(spans: tuple[tuple[date, date], ...]) -> str:
    """Takes the spans of a visit. Gives "1 January to 24 January, and 26 June
    to 25 November", or "all year"."""
    first, last = spans[0]
    whole = (first.month, first.day, last.month, last.day) == (1, 1, 12, 31)
    if len(spans) == 1 and whole:
        return "all year"
    parts = [f"{day_text(first)} to {day_text(last)}" for first, last in spans]
    return ", and ".join(parts)


def month_names(numbers: list[int]) -> str:
    """Takes months, 1 to 12, in order. Gives "January, and July to
    November"."""
    groups = []
    for number in numbers:
        if groups and number == groups[-1][-1] + 1:
            groups[-1].append(number)
        else:
            groups.append([number])
    parts = []
    for group in groups:
        name = calendar.month_name[group[0]]
        if len(group) > 1:
            joint = " and " if len(group) == 2 else " to "
            name += joint + calendar.month_name[group[-1]]
        parts.append(name)
    if len(parts) == 1:
        return parts[0]
    joint = " and "
    if any(len(group) > 1 for group in groups):
        joint = ", and "
    return ", ".join(parts[:-1]) + joint + parts[-1]


def best_months(view: RashiYear) -> tuple[str, int]:
    """Takes a year. Gives the months with the most helpful planets, and how
    many of the four these are. All months the same gives "every month"."""
    counts = [len(month.helpful) for month in view.months]
    most = max(counts)
    if min(counts) == most:
        return "every month", most
    numbers = [number for number, count in enumerate(counts, 1)
               if count == most]
    return month_names(numbers), most


def answer_text(view: RashiYear) -> str:
    """Takes a year. Gives the answer at the top of its page."""
    months, most = best_months(view)
    if most == 0:
        return f"A steady year: {view.year} suits patient work."
    if months == "every month":
        return f"An even year: {most} of 4 planets help in every month."
    return f"Most support: {months}."


def saturn_lines(view: RashiYear) -> list[str]:
    """Takes a year. Gives what Saturn's place is called, with its dates."""
    lines = []
    for name, phase, spans in view.saturn_names:
        lines.append(f"{name}, {phase}: {span_text(spans)}.")
    return lines


def visit_row(visit: Visit) -> dict:
    """Takes a visit. Gives its texts for the page."""
    return {
        "house": visit.house, "helpful": visit.helpful, "sign": visit.sign,
        "dates": span_text(visit.spans), "means": visit.meaning.means,
        "helps": visit.meaning.helps,
    }


def planet_rows(view: RashiYear) -> list[dict]:
    """Takes a year. Gives the four planets, each with its visits."""
    return [
        {"planet": planet,
         "visits": [visit_row(visit) for visit in view.visits
                    if visit.planet == planet]}
        for planet in SLOW_PLANETS
    ]


def month_rows(view: RashiYear) -> list[dict]:
    """Takes a year. Gives the twelve months with their helpful planets."""
    return [
        {"name": f"{month.first:%B}", "count": len(month.helpful),
         "who": ", ".join(month.helpful) or "none of the four"}
        for month in view.months
    ]


def add_rashifal_pages(app: Flask) -> None:
    """Takes the app. Adds the pages of this file."""

    def today() -> date:
        """Gives the date in India."""
        return app.config["NOW"]().astimezone(ZoneInfo("Asia/Kolkata")).date()

    def shown_years() -> tuple[int, int]:
        """Gives this year and the next one."""
        year = today().year
        return year, year + 1

    def rashifal_paths() -> list[str]:
        """Gives the public addresses for the sitemap."""
        paths = [url_for("rashifal_start")]
        for year in shown_years():
            for name in RASHI_IDS:
                paths.append(url_for("rashifal", year=year, rashi=name))
        return paths

    app.extensions.setdefault("sitemap", []).append(rashifal_paths)

    @app.context_processor
    def rashifal_link() -> dict:
        """Gives the kundli page the way to the year of its own rashi."""
        def link(rashi: str) -> str:
            """Takes "Mesha". Gives the address of the year that most
            visitors look for."""
            return url_for(
                "rashifal", year=first_year(today()), rashi=rashi.lower()
            )
        return {"rashifal_link": link}

    @app.get("/rashifal")
    def rashifal_start():
        """Gives the twelve signs, or leads the form to its page."""
        name = request.args.get("rashi", "")
        year = request.args.get("year", type=int)
        if year not in shown_years():
            year = first_year(today())
        if name in RASHI_IDS:
            return redirect(url_for("rashifal", year=year, rashi=name))
        signs = []
        for number, rashi in enumerate(RASHIS):
            view = rashi_year(number, year)
            signs.append({
                "id": rashi_id(number), "rashi": rashi,
                "sign": SIGNS[number], "answer": answer_text(view),
                "saturn": " and ".join(dict.fromkeys(
                    name for name, _, _ in view.saturn_names
                )),
            })
        return render_template(
            "rashifal_index.html", year=year, signs=signs,
            years=shown_years(), report=find_report(YEAR_ID),
            public_url=site_address(app) + url_for("rashifal_start"),
        )

    @app.get("/rashifal/<int:year>/<rashi>")
    def rashifal(year, rashi):
        """Gives the year of one Moon sign."""
        if rashi not in RASHI_IDS:
            abort(404)
        if is_over(year, today()):
            return redirect(url_for(
                "rashifal", year=today().year, rashi=rashi
            ))
        if year not in shown_years():
            abort(404)
        number = RASHI_IDS.index(rashi)
        view = rashi_year(number, year)
        address = site_address(app)
        public_url = address + url_for("rashifal", year=year, rashi=rashi)
        name = f"{RASHIS[number]} rashifal {year}"
        months, most = best_months(view)
        return render_template(
            "rashifal.html", year=year, rashi=RASHIS[number],
            sign=SIGNS[number], lord=with_the(SIGN_LORDS[number]),
            answer=answer_text(view), most=most, saturn=saturn_lines(view),
            saturn_note=(SADE_SATI_LINE if any(
                item[0] == "Sade Sati" for item in view.saturn_names
            ) else DHAIYA_LINE),
            planets=planet_rows(view), months=month_rows(view),
            others=[{"id": rashi_id(other), "rashi": RASHIS[other],
                     "current": other == number} for other in range(12)],
            other_year=[item for item in shown_years() if item != year][0],
            this_id=rashi, learn_slug=rashi_slug(SIGNS[number]),
            report=find_report(YEAR_ID), public_url=public_url,
            whatsapp=whatsapp_link(f"{name}: {answer_text(view)} "
                                   f"{public_url}"),
            structured_data=[{
                "@context": CONTEXT, "@type": "Article", "headline": name,
                "url": public_url, "inLanguage": "en-IN",
            }],
        )
