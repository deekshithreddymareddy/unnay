# SPDX-License-Identifier: AGPL-3.0-or-later
"""Rashi, nakshatra and lagna by date of birth: /rashi-nakshatra.

Many visitors want these three words and nothing else. The page gives them
with the running dasha and Sade Sati, says for which hours of the day they
hold, and leads to the pages about them, to the free kundli, and for an adult
to the Year Ahead Report. All values are those of the kundli page.

As with the tools in free_tools.py, nothing typed here is saved. The birth
may be that of a child, so the report is offered to adults only.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.baby_name import sound_of_pada
from vama.chart import Chart
from vama.constants import DASHA_SEQUENCE, NAKSHATRAS, RASHIS, SIGNS
from vama.matching import place_of_pada
from vama.question_dasha import answer_dasha
from vama.reports import find_report
from vama.reports.base import with_the
from vama.sade_sati import answer_sade_sati

from .birth_form import BirthForm, read_form
from .file_cache import day_in_india
from .found import has_lines
from .free_tools import form_parts, months, tool_data
from .info_pages import site_address
from .kundli_view import time_check_view
from .learn import rashi_slug, star_slug
from .places import PlaceIndex
from .rashifal import RASHI_IDS
from .star_ids import whatsapp_link
from .star_tools import first_year

YEAR_ID = "year"
D9_LAGNA = "D9 lagna"  # not one of the three words, so not shown


def star_rows() -> list[dict]:
    """Gives the 27 nakshatras with their lord and rashi, for the table."""
    rows = []
    for star, name in enumerate(NAKSHATRAS):
        rashis = []
        for pada in range(1, 5):
            rashi = RASHIS[place_of_pada(star, pada).sign]
            if rashi not in rashis:
                rashis.append(rashi)
        rows.append({
            "name": name, "slug": star_slug(name),
            "lord": DASHA_SEQUENCE[star % 9][0],
            "rashis": " and ".join(rashis),
        })
    return rows


def birth_signs_of(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows."""
    moon = chart.planets["Moon"].point
    lagna = chart.lagna.point
    sign = SIGNS.index(moon.sign)
    star = NAKSHATRAS.index(moon.nakshatra)
    sound = sound_of_pada(star * 4 + moon.pada - 1)
    check = time_check_view(chart)
    dasha = answer_dasha(chart, now)
    return {
        "rashi": moon.rashi, "sign": moon.sign, "rashi_id": RASHI_IDS[sign],
        "rashi_page": rashi_slug(moon.sign),
        "rashi_lord": with_the(moon.sign_lord),
        "star": moon.nakshatra, "pada": moon.pada,
        "star_page": star_slug(moon.nakshatra),
        "star_lord": with_the(moon.nakshatra_lord),
        "lagna": lagna.rashi, "lagna_sign": lagna.sign,
        "lagna_lord": with_the(lagna.sign_lord),
        "sound": sound,
        "hours": [row for row in check["rows"] if row["name"] != D9_LAGNA],
        "time_answer": check["answer"],
        "dasha": dasha["sentences"][0] if dasha else "",
        "sade_sati": answer_sade_sati(chart, now)["now_text"],
        "for_adults": has_lines(chart, now),
    }


def add_birth_signs(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page and its address for
    the sitemap. Its form is limited per address (rate_limit.py)."""
    report = find_report(YEAR_ID)

    def birth_signs_path() -> list[str]:
        """Gives the address of the page, for the sitemap."""
        return [url_for("birth_signs")]

    app.extensions.setdefault("sitemap", []).append(birth_signs_path)

    def signs_form(form: BirthForm | None = None, status: int = 200):
        """Takes a form with errors, or None. Gives the page with the form.
        Only the empty form is a page for search engines."""
        listing = {}
        if form is None:
            address = site_address(app)
            listing = {
                "public_url": address + url_for("birth_signs"),
                "structured_data": [tool_data(
                    address, "Rashi, nakshatra and lagna by date of birth",
                    "birth_signs",
                )],
            }
        page = render_template(
            "birth_signs.html", months=months(), rows=star_rows(),
            **form_parts(form), **listing,
        )
        return page, status

    @app.get("/rashi-nakshatra")
    def birth_signs():
        """Gives the form."""
        return signs_form()

    @app.post("/rashi-nakshatra")
    def birth_signs_answer():
        """Takes the birth details. Gives the answer, without saving."""
        now = app.config["NOW"]()
        form = read_form(request.form, places, now)
        if form.errors:
            return signs_form(form, 400)
        answer = birth_signs_of(form.chart, now)
        address = site_address(app) + url_for("birth_signs")
        return render_template(
            "birth_signs_answer.html", first=form.values, answer=answer,
            report=report, year=first_year(day_in_india(now)),
            whatsapp=whatsapp_link(
                f"Rashi: {answer['rashi']} ({answer['sign']}). "
                f"Nakshatra: {answer['star']}, pada {answer['pada']}. "
                f"Lagna: {answer['lagna']} ({answer['lagna_sign']}). "
                f"Find yours: {address}"
            ),
        )
