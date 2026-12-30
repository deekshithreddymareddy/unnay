# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free love compatibility check: /love-compatibility.

For two people who are together or thinking about it. It shows their best
common ground in full, and names their likeliest point of friction.

It adds no astrology: the points, their weights and all sentences about them
are those of the Couple Compatibility Report (vama/reports/harmony.py). What
lies behind the friction, the other points, how each of them shows love and
the dates are only in the report. There is no
percentage, because no old rule turns two charts into one number for love.

The two steps of the form are in two_people.py. Nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, url_for

from vama.chart import Chart
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE
from vama.reports.harmony import compare, lower_first, strength_of
from vama.reports.harmony_words import AGREEMENT, FRICTION, SAFETY

from .birth_form import BirthForm
from .extras import PERMISSION
from .in_report import many
from .info_pages import site_address
from .places import PlaceIndex
from .star_ids import whatsapp_link
from .two_people import TwoPeople, add_two_people

REPORT_ID = "harmony"
LOVE_MATCH = TwoPeople(
    name="Love compatibility by date of birth",
    path="/love-compatibility",
    answer_path="/love-compatibility/answer",
    endpoint="love_match",
    answer_endpoint="love_match_answer",
    template="love_match.html",
    second_title="Your partner",
    first_label="You",
    change_label="Change my details",
    permission=PERMISSION,
    purpose="compare the two charts on the next page",
    button="Compare our charts",
    too_young=f"Both people have to be {MINIMUM_AGE} or older for this check.",
)


def strongest(points: list[dict]) -> dict | None:
    """Takes points, the heaviest first. Gives the first one with its
    strength in a word, or None."""
    if not points:
        return None
    return points[0] | {"strength": strength_of(points[0]["weight"])}


def open_lines(fits: int, rubs: int) -> list[str]:
    """Takes how many points of agreement and of friction there are. Says
    what the report adds for these two people."""
    lines = []
    if rubs:
        point = "this point" if rubs == 1 else "your likeliest friction points"
        lines.append(f"What lies behind {point}, and a way to talk it through.")
    if fits > 1:
        lines.append(
            f"{many(fits - 1, 'more point')} on which your charts agree."
        )
    return lines + [
        "How each of you shows love, read from both Venus signs.",
        "The calmer and the more strained months for both of you, by name.",
    ]


def love_match_facts(
    chart: Chart, partner_chart: Chart, side: str, now: datetime
) -> dict:
    """Takes both charts, the side of the first person and the time. Gives
    what the page shows."""
    found = compare(chart, partner_chart, side, now)
    return {
        "fit": strongest(found["agreements"]),
        "fit_count": len(found["agreements"]), "fit_most": len(AGREEMENT),
        "rub": strongest(found["frictions"]),
        "rub_count": len(found["frictions"]), "rub_most": len(FRICTION),
        "safety": SAFETY,
        "lines": open_lines(
            len(found["agreements"]), len(found["frictions"])
        ),
    }


def share_text(facts: dict, address: str) -> str:
    """Takes the facts and the address of the page. Gives a message without
    any birth detail."""
    lines = ["Our two birth charts, side by side."]
    if facts["fit"]:
        lines.append(
            f"Common ground: {lower_first(facts['fit']['title'])}."
        )
    if facts["rub"]:
        lines.append(f"To talk about: {lower_first(facts['rub']['title'])}.")
    lines.append(f"Free check: {address}")
    return " ".join(lines)


def add_love_match(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the check, and lists its form
    in the sitemap."""
    report = find_report(REPORT_ID)
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("love_match")]
    )

    def show_facts(first: BirthForm, second: BirthForm, side: str) -> str:
        """Takes the two checked forms and the side of the first person.
        Gives the page with the answer."""
        facts = love_match_facts(
            first.chart, second.chart, side, app.config["NOW"]()
        )
        address = site_address(app) + url_for("love_match")
        return render_template(
            "love_match_answer.html", facts=facts, first=first.values,
            second=second.values, side=side, report=report,
            whatsapp=whatsapp_link(share_text(facts, address)),
        )

    add_two_people(
        app, places, LOVE_MATCH,
        {"report": report, "fit_most": len(AGREEMENT),
         "rub_most": len(FRICTION)},
        show_facts,
    )
