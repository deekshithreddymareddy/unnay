# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free Guna Milan score: /guna-milan.

It adds no astrology. The points are those of vama/matching.py, which the
Kundli Matching report counts in the same way. The two steps of the form are
in two_people.py. Nothing typed here is saved.
"""

from flask import Flask, current_app, render_template, url_for

from vama.chart import Chart
from vama.matching import (
    BRIDE, GROOM, KOOTAS, MOST_POINTS, USUAL_MARK, Match, match_charts,
    moon_place, website_gana_points, website_total,
)
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE
from vama.reports.book import capital
from vama.reports.milan import (
    CONSENT, SUMMARY_SENTENCE, mark_sentence, match_moon_text, number_text,
    total_line, total_meaning, zero_sentence,
)

from .birth_form import BirthForm
from .extras import PERMISSION
from .in_report import lines_of
from .info_pages import site_address
from .places import PlaceIndex
from .star_ids import star_id, whatsapp_link
from .two_people import TwoPeople, add_two_people

MILAN_ID = "milan"
GUNA_MILAN = TwoPeople(
    name="Free Guna Milan score",
    path="/guna-milan",
    answer_path="/guna-milan/score",
    endpoint="guna_milan",
    answer_endpoint="guna_milan_score",
    template="guna_milan.html",
    second_title="The second person",
    first_label="First person",
    change_label="Change the first person",
    permission=PERMISSION,
    purpose="count the score on the next page",
    button="Show the Guna Milan score",
    too_young=f"Both people have to be {MINIMUM_AGE} or older for this score.",
)


def other_side(side: str) -> str:
    """Takes "groom" or "bride". Gives the other one."""
    if side == GROOM:
        return BRIDE
    return GROOM


def koota_rows(match: Match, differs: bool) -> list[dict]:
    """Takes the match and whether the Gana table of other apps gives other
    points. Gives one row for each of the eight kootas, in the old order.
    """
    rows = []
    for koota in match.kootas:
        other = ""
        if differs and koota.id == "gana":
            theirs = website_gana_points(match.bride, match.groom)
            other = f"{number_text(theirs)} of {koota.most}"
        rows.append({
            "name": koota.name,
            "measures": capital(koota.measures),
            "points": f"{number_text(koota.points)} of {koota.most}",
            "other": other,
        })
    return rows


def website_note(match: Match) -> str:
    """Says how the totals of other websites can differ, for this pair.

    The Kundli Matching report has the same note: some apps read Gana from
    the table in PyJHora (WEBSITE_GANA_POINTS in vama/matching.py).
    """
    ours = match.find("gana").points
    theirs = website_gana_points(match.bride, match.groom)
    if ours == theirs:
        return (
            "Other websites can show another total for some pairs, mostly "
            "because some apps read Gana from another table. For these two "
            "Moons that table gives the same Gana points, so it changes "
            "nothing here."
        )
    return (
        "Some apps read Gana from another table, the one in the open-source "
        f"program PyJHora. It gives {number_text(theirs)} here instead of "
        f"{number_text(ours)}, so with that one change their total would read "
        f"{number_text(website_total(match))}. Apps can differ in other "
        "kootas too."
    )


def first_sentence(text: str) -> str:
    """Takes a paragraph. Gives its first sentence."""
    return text.split(". ")[0].rstrip(".") + "."


def guna_facts(first: Chart, second: Chart, side: str) -> dict:
    """Takes the two charts and the side of the first, "groom" or "bride".

    Gives what the result page shows. The points are those of the Kundli
    Matching report, from match_charts.
    """
    match = match_charts(first, second, side)
    report_facts = {"match": match}
    differs = website_gana_points(match.bride, match.groom) != \
        match.find("gana").points
    rules = []
    for rule in match.set_aside:
        rules.append(f"{rule.condition} ({rule.source})")
    return {
        "total": number_text(match.total),
        "most": MOST_POINTS,
        "reading": first_sentence(total_meaning(match.total)),
        "line": total_line(report_facts),
        "summary": SUMMARY_SENTENCE,
        "consent": CONSENT,
        "rows": koota_rows(match, differs),
        "differs": differs,
        "website_total": f"{number_text(website_total(match))} of "
                         f"{MOST_POINTS}",
        "zeros": zero_sentence(report_facts),
        "rules": rules,
        "website_note": website_note(match),
        "mark": mark_sentence(match.total),
        "first_moon": match_moon_text(moon_place(first)),
        "second_moon": match_moon_text(moon_place(second)),
        "side": side,
        "other_side": other_side(side),
    }


def score_link(first: Chart, second: Chart, side: str) -> dict:
    """Takes the two charts and the side of the first. Gives the link to pass
    the score on, and the same for WhatsApp.

    It leads to the match by birth star (star_tools.py), which gives the same
    points. So the link holds two stars, and no birth details.
    """
    groom, bride = moon_place(first), moon_place(second)
    if side == BRIDE:
        groom, bride = bride, groom
    link = site_address(current_app) + url_for(
        "star_match", groom=star_id(groom), bride=star_id(bride)
    )
    total = number_text(match_charts(first, second, side).total)
    return {"link": link, "whatsapp": whatsapp_link(
        f"Guna Milan: {total} of {MOST_POINTS}. All kootas are here: {link}"
    )}


def add_guna_score(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the score, and lists its form
    in the sitemap."""
    report = find_report(MILAN_ID)
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("guna_milan")]
    )

    def show_score(first: BirthForm, second: BirthForm, side: str) -> str:
        """Takes the two checked forms and the side of the first person.
        Gives the page with the score."""
        facts = report.calculate(
            first.chart, app.config["NOW"](),
            {"chart": second.chart, "buyer_is": side},
        )
        return render_template(
            "guna_milan_score.html", lines=lines_of(MILAN_ID, facts),
            score=guna_facts(first.chart, second.chart, side),
            first=first.values, second=second.values, report=report,
            **score_link(first.chart, second.chart, side),
        )

    add_two_people(
        app, places, GUNA_MILAN,
        {"kootas": KOOTAS, "report": report, "usual_mark": USUAL_MARK},
        show_score,
    )
