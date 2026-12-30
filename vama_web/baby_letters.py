# SPDX-License-Identifier: AGPL-3.0-or-later
"""The first letters for a baby's name: /baby-name-letters.

Parents type the birth of the child and see the sound of its birth star, the
other sounds of the star and of the Moon sign, and from when to when the
sound holds (vama/baby_name.py). A child's details need special care, so
nothing typed here is saved, and no report is offered: reports are for adults.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.baby_name import name_sounds
from vama.constants import RASHIS, SIGNS

from .birth_form import BirthForm, read_form
from .file_cache import day_in_india
from .free_tools import form_parts, months, tool_data
from .info_pages import site_address
from .learn import star_slug
from .name_match import sound_words, star_letters
from .places import PlaceIndex
from .star_ids import whatsapp_link
from .star_tools import FIRST_CITY, first_year


def moment_words(moment: datetime, born: datetime) -> str:
    """Takes a local time and the birth. Gives "3:10 PM", with the day in
    front if it is another one: "24 May, 11:40 PM"."""
    clock = f"{moment:%I:%M %p}".lstrip("0")
    if moment.date() == born.date():
        return clock
    return f"{moment.day} {moment:%B}, {clock}"


def add_baby_letters(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page and its address for
    the sitemap."""

    def baby_path() -> list[str]:
        """Gives the address of the page, for the sitemap."""
        return [url_for("baby_letters")]

    app.extensions.setdefault("sitemap", []).append(baby_path)

    def dates_page() -> dict:
        """Gives the year and the city of the page with naming dates."""
        today = day_in_india(app.config["NOW"]())
        return {"year": first_year(today), "first_city": FIRST_CITY}

    def baby_form(form: BirthForm | None = None, status: int = 200):
        """Takes a form with errors, or None. Gives the page with the form.
        Only the empty form is a page for search engines."""
        listing = {}
        if form is None:
            address = site_address(app)
            listing = {
                "public_url": address + url_for("baby_letters"),
                "structured_data": [tool_data(
                    address, "Baby name letters by birth star", "baby_letters"
                )],
            }
        page = render_template(
            "baby_letters.html", months=months(), rows=star_letters(),
            **dates_page(), **form_parts(form), **listing,
        )
        return page, status

    @app.get("/baby-name-letters")
    def baby_letters():
        """Gives the form."""
        return baby_form()

    @app.post("/baby-name-letters")
    def baby_letters_answer():
        """Takes the birth details. Gives the letters, without saving."""
        form = read_form(request.form, places, app.config["NOW"]())
        if form.errors:
            return baby_form(form, 400)
        found = name_sounds(form.chart)
        born = form.chart.local_time
        own = found.own
        sign = own.moon.sign
        address = site_address(app) + url_for("baby_letters")
        return render_template(
            "baby_letters_answer.html", first=form.values, found=found,
            star=sound_words(own), star_page=star_slug(own.moon.star_name),
            rashi=RASHIS[sign], sign=SIGNS[sign],
            since=moment_words(found.since, born),
            until=moment_words(found.until, born),
            whatsapp=whatsapp_link(
                f"First letters for the baby's name: {own.text} "
                f"({own.letter}). The birth star is {sound_words(own)}. "
                f"Worked out on {address}"
            ),
            **dates_page(),
        )
