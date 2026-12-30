# SPDX-License-Identifier: AGPL-3.0-or-later
"""The rashi that belongs to a name: /rashi-by-name.

Many people know the rashi of their name (naam rashi) but not the sign of
their Moon at birth (janma rashi), which the rashifal, Sade Sati and the dasha
are read from. This page finds the first with the table of the panchangs
(vama/name_letters.py), says how the two differ, and leads to the free kundli,
which shows the second.

It works like the Guna Milan by name (name_match.py): the name is sent by
POST and not saved, an open sound is asked for, and the address of the result
holds only the sound.
"""

from flask import Flask, redirect, render_template, request, url_for

from vama.constants import RASHIS, SIGNS
from vama.name_letters import read_name, sounds, sounds_of_star
from vama.reports import find_report

from .file_cache import day_in_india
from .free_tools import tool_data
from .info_pages import site_address
from .learn import star_slug
from .name_match import (
    LONGEST_NAME, NO_NAME, NO_SOUND, ask_for_sounds, sound_words,
)
from .rashifal import RASHI_IDS
from .star_ids import whatsapp_link
from .star_tools import first_year

YEAR_ID = "year"
FIELD = "sound"


def rashi_letters() -> list[dict]:
    """Gives the twelve rashis with their nine sounds, for the table."""
    rows = []
    for number, rashi in enumerate(RASHIS):
        rows.append({
            "id": RASHI_IDS[number], "rashi": rashi, "sign": SIGNS[number],
            "sounds": [sound for star in range(27)
                       for sound in sounds_of_star(star)
                       if sound.moon.sign == number],
        })
    return rows


def add_name_rashi(app: Flask) -> None:
    """Takes the app. Adds the page and its address for the sitemap."""
    report = find_report(YEAR_ID)

    def name_rashi_path() -> list[str]:
        """Gives the address of the page, for the sitemap."""
        return [url_for("name_rashi")]

    app.extensions.setdefault("sitemap", []).append(name_rashi_path)

    def name_form(name: str, error: str, status: int = 200):
        """Gives the form for one name, with what is wrong if anything."""
        address = site_address(app)
        listing = {}
        if not error:
            listing = {
                "public_url": address + url_for("name_rashi"),
                "structured_data": [
                    tool_data(address, "Rashi by name", "name_rashi")
                ],
            }
        page = render_template(
            "name_rashi.html", name=name, error=error, rows=rashi_letters(),
            longest=LONGEST_NAME,
            year=first_year(day_in_india(app.config["NOW"]())), **listing,
        )
        return page, status

    def ask(name: str, options: tuple, chosen: str, error: str = ""):
        """Gives the page that asks for the sound of the name."""
        return ask_for_sounds([{
            "side": FIELD, "name": name, "options": options,
            "chosen": chosen, "error": error,
        }], "name_rashi", 400 if error else 200)

    @app.get("/rashi-by-name")
    def name_rashi():
        """Gives the form, or the rashi of the sound in the address."""
        chosen = request.args.get(FIELD, "")
        sound = sounds().get(chosen)
        if "change" in request.args:
            return ask("", (), chosen if sound else "")
        if FIELD not in request.args:
            return name_form("", "")
        if sound is None:
            return ask("", (), "", NO_SOUND)
        sign = sound.moon.sign
        address = site_address(app)
        link = address + url_for("name_rashi", sound=chosen)
        return render_template(
            "name_rashi_answer.html", sound=sound, star=sound_words(sound),
            star_page=star_slug(sound.moon.star_name), rashi=RASHIS[sign],
            sign=SIGNS[sign], rashi_id=RASHI_IDS[sign], report=report,
            year=first_year(day_in_india(app.config["NOW"]())), link=link,
            whatsapp=whatsapp_link(
                f"Names with {sound.text} ({sound.letter}) stand for "
                f"{RASHIS[sign]} rashi. Find yours: "
                f"{address}{url_for('name_rashi')}"
            ),
        )

    @app.post("/rashi-by-name")
    def name_rashi_read():
        """Takes a name. Leads to its rashi, or asks for the sound that the
        letters leave open."""
        name = request.form.get("name", "").strip()[:LONGEST_NAME]
        if not name:
            return name_form("", NO_NAME, 400)
        found = read_name(name)
        if len(found) == 1:
            return redirect(url_for("name_rashi", sound=found[0].id), 303)
        return ask(name, found, "")
