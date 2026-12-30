"""Two free checks of what one birth chart holds:

- /kaal-sarp: whether all seven planets stand on one side of Rahu and Ketu;
- /raj-yoga: whether the chart has a Raja yoga, and which planets form it.

Neither adds any astrology. The first is the Kala Sarpa check of the kundli
page (vama/kala_sarpa.py), and the second reads the yogas that the Kundli Yogas
Report ranks (vama/yogas.py). The strength of a yoga and its dates are only in
the report, and the page says so.

The name Kaal Sarp is often used to sell rituals. This page says what the
check is worth, and that no ritual is needed because of it.

As with the tools in free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.chart_rules import LIFE_AREAS
from vama.kala_sarpa import (
    CLOSE, NOT_PRESENT, PRESENT, TYPE_NAMES, answer_kala_sarpa,
)
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE
from vama.reports.topics.karmic import HOUSE_AXES
from vama.reports.yoga_facts import RAJA_IDS, SHARE_WITH_RAJA, planets_text
from vama.reports.yogas import fact_sentence
from vama.spouse_timing import ordinal
from vama.yogas import YOGA_TYPES, find_yogas

from .birth_form import BirthForm
from .found import karmic_line
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_for, lines_of
from .kundli_view import chart_yogas_view
from .places import PlaceIndex

NODES_ID = "karmic"
YOGAS_ID = "yogas"
ADULTS = f"This check is for people aged {MINIMUM_AGE} or older."
HEADLINES = {
    PRESENT: "Yes, your chart has it",
    CLOSE: "No, but it is close",
    NOT_PRESENT: "No, your chart does not have it",
}
FORMS = {"raja": "Full form", "raja_weaker": "Weaker form"}


def type_rows() -> list[dict]:
    """Gives the twelve names of custom, each with the houses of Rahu and
    Ketu."""
    rows = []
    for house, name in TYPE_NAMES.items():
        opposite = (house + 5) % 12 + 1
        rows.append({
            "name": name, "rahu": ordinal(house), "ketu": ordinal(opposite),
        })
    return rows


def kaal_sarp_facts(chart: Chart) -> dict:
    """Takes a chart. Gives what the page of the Kaal Sarp check shows."""
    answer = answer_kala_sarpa(chart)
    rahu = chart.planets["Rahu"].house
    ketu = chart.planets["Ketu"].house
    return answer | {
        "headline": HEADLINES[answer["result"]],
        "type_name": (
            TYPE_NAMES[rahu] if answer["result"] == PRESENT else ""
        ),
        "rahu_house": f"your {ordinal(rahu)} house of {LIFE_AREAS[rahu]}",
        "ketu_house": f"your {ordinal(ketu)} house of {LIFE_AREAS[ketu]}",
        "theme": HOUSE_AXES[rahu].theme,
    }


def nodes_lines(chart: Chart, now: datetime) -> list[str]:
    """Takes a chart and the time. Gives what the Rahu Ketu Report holds for
    it, first when both come back to their places at birth."""
    facts = find_report(NODES_ID).calculate(chart, now)
    back = karmic_line(facts)
    if back:
        back += " The report has the exact days."
    return lines_of(NODES_ID, facts, back)


def raja_headline(count: int) -> str:
    """Takes the number of Raja yogas. Gives the answer in a few words."""
    if not count:
        return "No Raja yoga"
    if count == 1:
        return "Yes, one Raja yoga"
    return f"Yes, {count} Raja yogas"


def raja_facts(chart: Chart) -> dict:
    """Takes a chart. Gives what the page of the Raj Yoga check shows. The
    full form comes first.

    "karaka" is the Yogakaraka planet of the lagna, or None. It is no Raja
    yoga of the chart and stays out of every count, as in the report, but
    one visitor in six would read "No Raja yoga" and nothing about it.
    """
    rows = []
    karaka = None
    for yoga in find_yogas(chart):
        if yoga["id"] == "yogakaraka":
            karaka = {
                "planet": yoga["planets"][0],
                "how": fact_sentence(yoga["how"]),
                "lagna": chart.lagna.point.sign,
            }
        if yoga["id"] in RAJA_IDS:
            rows.append({
                "id": yoga["id"], "form": FORMS[yoga["id"]],
                "planets": planets_text(yoga["planets"]),
                "how": fact_sentence(yoga["how"]),
            })
    rows.sort(key=lambda row: RAJA_IDS.index(row["id"]))
    royal_names = [YOGA_TYPES[yoga_id]["name"] for yoga_id in RAJA_IDS]
    others = [
        item for item in chart_yogas_view(chart)["names"]
        if item["name"] not in royal_names
    ]
    return {
        "headline": raja_headline(len(rows)), "rows": rows, "others": others,
        "has_weaker": any(row["id"] == "raja_weaker" for row in rows),
        "share": SHARE_WITH_RAJA, "karaka": karaka,
    }


def add_chart_checks(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds both checks. Their forms are
    limited per address like the kundli form (rate_limit.py)."""
    nodes = find_report(NODES_ID)
    yogas = find_report(YOGAS_ID)

    def check_paths() -> list[str]:
        """Gives the addresses of both forms, for the sitemap."""
        return [url_for("raj_yoga"), url_for("kaal_sarp")]

    app.extensions.setdefault("sitemap", []).append(check_paths)

    def read() -> BirthForm:
        """Reads the form of this request, for adults only."""
        return read_adult(request.form, places, app.config["NOW"](), ADULTS)

    def nodes_form(form: BirthForm | None = None, status: int = 200,
                   listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "kaal_sarp.html", months=months(), report=nodes,
            types=type_rows(), **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/kaal-sarp")
    def kaal_sarp():
        """Gives the form of the Kaal Sarp check."""
        return nodes_form(listed=listing(
            app, "Free Kaal Sarp dosha check", "kaal_sarp"
        ))

    @app.post("/kaal-sarp")
    def kaal_sarp_answer():
        """Takes the birth details. Gives the result, without saving it."""
        form = read()
        if form.errors:
            return nodes_form(form, 400)
        return render_template(
            "kaal_sarp_answer.html", first=form.values, report=nodes,
            answer=kaal_sarp_facts(form.chart),
            lines=nodes_lines(form.chart, app.config["NOW"]()),
        )

    def yoga_form(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "raj_yoga.html", months=months(), report=yogas,
            share=SHARE_WITH_RAJA, **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/raj-yoga")
    def raj_yoga():
        """Gives the form of the Raj Yoga check."""
        return yoga_form(listed=listing(
            app, "Free Raj Yoga check", "raj_yoga"
        ))

    @app.post("/raj-yoga")
    def raj_yoga_answer():
        """Takes the birth details. Gives the Raja yogas, without saving."""
        form = read()
        if form.errors:
            return yoga_form(form, 400)
        return render_template(
            "raj_yoga_answer.html", first=form.values, report=yogas,
            answer=raja_facts(form.chart),
            lines=lines_for(YOGAS_ID, form.chart, app.config["NOW"]()),
        )
