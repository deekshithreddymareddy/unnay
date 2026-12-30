# SPDX-License-Identifier: AGPL-3.0-or-later
"""Guna Milan by name: /guna-milan/by-name.

For families who have two names and no birth details. The first sound of each
name leads to a birth star with its pada (vama/name_letters.py), and two stars
are all that the 36 gunas need (star_tools.py).

1. Two names are typed and sent by POST, so that no name is part of an
   address. Nothing is saved.
2. If the letters leave a sound open, as with "Tina" and "Tilak", the page
   asks which one it is.
3. The result has an address with the two sounds, such as
   ?groom=ra&bride=pa, which millions of names share.

A name says something about the birth star only if it was chosen by the star,
and the page says so. Its first button leads to the score from birth details.
"""

from functools import lru_cache

from flask import Flask, redirect, render_template, request, url_for

from vama.constants import NAKSHATRAS
from vama.matching import USUAL_MARK
from vama.name_letters import Sound, read_name, sounds, sounds_of_star
from vama.reports import find_report

from .free_tools import tool_data
from .guna_meaning import general_facts
from .info_pages import site_address
from .learn import star_slug
from .star_ids import star_id, whatsapp_link
from .star_tools import MILAN_ID, match_facts

SIDES = ("groom", "bride")
LONGEST_NAME = 60
NO_NAME = "Type the first name."
NO_SOUND = "Choose the sound the name begins with."


# How the sounds are said that English letters leave open, by the letter or by
# the whole sound (see LATIN in vama/name_letters.py).
SAID = {
    "t": "a soft t, as in Tarun", "tt": "a hard t, as in Tina",
    "th": "a soft t with breath", "tth": "a hard t with breath, as in Thakur",
    "d": "a soft d, as in Deepak", "dd": "a hard d, as in Dolly",
    "ch": "as in Chetan", "chh": "with more breath, as in Chhaya",
    "sh": "as many lists read sh", "s": "as other lists read sh",
    "h": "as in Hriday", "r": "as in Rishi",
    "i": "as in Isha", "e": "as in Ekta",
    "ja": "said with j", "ga": "said with g", "je": "as in Jaimin",
}


def said(sound: Sound) -> str:
    """Takes a sound. Says how it is spoken, if that can be in doubt."""
    return SAID.get(sound.id) or SAID.get(sound.id[:-1], "")


def sound_words(sound: Sound) -> str:
    """Takes a sound. Gives its star in words, such as "Chitra pada 3"."""
    return f"{sound.moon.star_name} pada {sound.moon.pada}"


@lru_cache(maxsize=1)
def sound_choices() -> tuple[dict, ...]:
    """Gives all sounds for the lists of the form, letter by letter in the
    order of the English alphabet."""
    groups: dict[str, list[Sound]] = {}
    for sound in sounds().values():
        # One group for a letter with its vowels: "रा" and "री" under "R".
        letter = sound.letter[0] if len(sound.id) > 1 else "अ"
        groups.setdefault(letter, []).append(sound)
    listed = []
    for letter, members in groups.items():
        name = "Vowels" if letter == "अ" else f"{members[0].text} ({letter})"
        listed.append({"name": name, "sounds": tuple(members)})
    listed.sort(key=lambda group: (group["name"] != "Vowels", group["name"]))
    return tuple(listed)


def star_letters() -> list[dict]:
    """Gives the 27 stars with their four sounds, for the table."""
    return [{"name": name, "slug": star_slug(name),
             "sounds": sounds_of_star(number)}
            for number, name in enumerate(NAKSHATRAS)]


def name_score(groom: Sound, bride: Sound) -> dict:
    """Takes the two sounds. Gives the score of their stars and what the page
    says about each name."""
    return match_facts(groom.moon, bride.moon) | {
        "people": [
            {"side": "Groom", "sound": groom, "star": sound_words(groom)},
            {"side": "Bride", "sound": bride, "star": sound_words(bride)},
        ],
        "stars": {"groom": star_id(groom.moon), "bride": star_id(bride.moon)},
    }


def ask_for_sounds(people: list[dict], endpoint: str, status: int = 200):
    """Takes the people and the page that gets the answer. Gives the page that
    asks with which sound each name begins. Each person has: side (the name of
    the field), name, options (sounds to choose from, () for all of them),
    chosen (an id or "") and error."""
    page = render_template(
        "name_sounds.html", people=people, endpoint=endpoint,
        groups=sound_choices(), words=sound_words, said=said,
    )
    return page, status


def add_name_match(app: Flask) -> None:
    """Takes the app. Adds the page and its address for the sitemap."""
    report = find_report(MILAN_ID)

    def name_match_path() -> list[str]:
        """Gives the address of the page, for the sitemap."""
        return [url_for("name_match")]

    app.extensions.setdefault("sitemap", []).append(name_match_path)

    def name_form(names: dict, errors: dict, status: int = 200):
        """Gives the form for two names, with what is wrong if anything."""
        address = site_address(app)
        listing = {}
        if not errors:
            listing = {
                "public_url": address + url_for("name_match"),
                "structured_data": [
                    tool_data(address, "Guna Milan by name", "name_match")
                ],
            }
        page = render_template(
            "name_match.html", names=names, errors=errors, report=report,
            letters=star_letters(),
            reach_mark=general_facts()["reach_mark"], usual_mark=USUAL_MARK,
            longest=LONGEST_NAME, **listing,
        )
        return page, status

    @app.get("/guna-milan/by-name")
    def name_match():
        """Gives the form, or the score of the two sounds in the address."""
        chosen = {side: request.args.get(side, "") for side in SIDES}
        if not any(side in request.args for side in SIDES):
            return name_form(dict.fromkeys(SIDES, ""), {})
        found = {side: sounds().get(chosen[side]) for side in SIDES}
        if "change" in request.args or None in found.values():
            asked = "change" not in request.args
            return ask_for_sounds([
                {"side": side, "name": "", "options": (),
                 "chosen": chosen[side] if found[side] else "",
                 "error": NO_SOUND if asked and not found[side] else ""}
                for side in SIDES
            ], "name_match", 400 if asked else 200)
        address = site_address(app)
        link = address + url_for("name_match", **chosen)
        score = name_score(found["groom"], found["bride"])
        return render_template(
            "name_match_score.html", score=score, report=report, link=link,
            chosen=chosen, reach_mark=general_facts()["reach_mark"],
            usual_mark=USUAL_MARK,
            whatsapp=whatsapp_link(
                f"Guna Milan by name: {score['total']} of {score['most']}. "
                f"What it can and cannot say: {link}"
            ),
            share_image_url=address + url_for(
                "static", filename="share-milan.png"
            ),
        )

    @app.post("/guna-milan/by-name")
    def name_match_read():
        """Takes the two names. Leads to their score, or asks for a sound
        that the letters leave open."""
        names = {side: request.form.get(side, "").strip()[:LONGEST_NAME]
                 for side in SIDES}
        errors = {side: NO_NAME for side in SIDES if not names[side]}
        if errors:
            return name_form(names, errors, 400)
        read = {side: read_name(names[side]) for side in SIDES}
        if all(len(read[side]) == 1 for side in SIDES):
            return redirect(url_for(
                "name_match", **{side: read[side][0].id for side in SIDES}
            ), 303)
        return ask_for_sounds([
            {"side": side, "name": names[side], "options": read[side],
             "chosen": read[side][0].id if len(read[side]) == 1 else "",
             "error": ""}
            for side in SIDES
        ], "name_match")
