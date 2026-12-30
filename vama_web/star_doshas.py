"""Two free checks for a couple, from the two birth stars alone:

- /nadi-dosha: whether both stars belong to one nadi;
- /bhakoot-dosha: whether the two Moon signs stand 2/12, 5/9 or 6/8.

These are the two kootas of Guna Milan with the most points, and many
families ask only about them. The pages add no astrology: points and
exceptions are those of vama/matching.py. As on /star-match, the address
holds two birth stars and nothing about the people, and nothing is saved.
"""

from dataclasses import dataclass
from functools import lru_cache

from flask import Flask, render_template, request, url_for

from vama.constants import NAKSHATRAS, RASHIS, SIGNS
from vama.matching import (
    BHAKOOT_RULES, MOST_POINTS, NADI_GROUPS, NADI_RULES,
    MoonPlace, Rule, bhakoot_rule, match_moons, place_of_pada,
)
from vama.reports import find_report
from vama.reports.milan import match_moon_text, number_text

from .free_tools import listing
from .guna_meaning import all_pairs, in_hundred, set_aside_share
from .guna_score import MILAN_ID
from .info_pages import site_address
from .star_ids import star_id, whatsapp_link
from .star_tools import read_star


@dataclass(frozen=True)
class DoshaCheck:
    """One of the two checks."""

    koota: str  # "nadi" or "bhakoot"
    name: str  # as people search for it
    path: str
    endpoint: str
    template: str  # the page with the form
    title: str  # the name in the lists of free pages
    rules: tuple[Rule, ...]


CHECKS = (
    DoshaCheck("nadi", "Nadi dosha", "/nadi-dosha", "nadi_dosha",
               "nadi_dosha.html", "Nadi dosha check", NADI_RULES),
    DoshaCheck("bhakoot", "Bhakoot dosha", "/bhakoot-dosha",
               "bhakoot_dosha", "bhakoot_dosha.html", "Bhakoot dosha check",
               BHAKOOT_RULES),
)
# How the two signs stand, by the count from one to the other, both ends
# included. The names in brackets are those of the old books.
STANDING = {
    1: "are the same sign", 7: "stand opposite each other (7/7)",
    3: "stand 3/11 from each other", 11: "stand 3/11 from each other",
    4: "stand 4/10 from each other", 10: "stand 4/10 from each other",
    2: "stand 2/12 from each other (Dwirdwadasha)",
    12: "stand 2/12 from each other (Dwirdwadasha)",
    5: "stand 5/9 from each other (Navapanchama)",
    9: "stand 5/9 from each other (Navapanchama)",
    6: "stand 6/8 from each other (Shadashtaka)",
    8: "stand 6/8 from each other (Shadashtaka)",
}
# The three pairs of places without points, as they stand in the table.
PLACES = ((2, 12), (5, 9), (6, 8))


# --- The tables under the forms ----------------------------------------------

@lru_cache(maxsize=1)
def nadi_table() -> tuple[dict, ...]:
    """Gives the three nadis with their nine stars each."""
    rows = []
    for nadi in NADI_GROUPS:
        stars = [name for star, name in enumerate(NAKSHATRAS)
                 if place_of_pada(star, 1).nadi == nadi]
        rows.append({"name": nadi, "stars": ", ".join(stars)})
    return tuple(rows)


def sign_exception(first: int, second: int) -> bool:
    """Takes two signs. True if an exception of Bhakoot fits them. It counts
    only when the two nadis differ, so two such Moons are compared here."""
    return any(bhakoot_rule(bride, groom)
               for bride in moons_in(first) for groom in moons_in(second))


def moons_in(sign: int) -> list[MoonPlace]:
    """Takes a sign, 0 to 11. Gives the nine star padas in it."""
    padas = range(sign * 9, sign * 9 + 9)
    return [place_of_pada(number // 4, number % 4 + 1) for number in padas]


@lru_cache(maxsize=1)
def bhakoot_table() -> tuple[dict, ...]:
    """Gives, for each Moon sign, the signs that get no Bhakoot points with
    it. A star marks a sign that an exception can set aside."""
    rows = []
    for sign, name in enumerate(RASHIS):
        lines = []
        for places in PLACES:
            words = []
            for place in places:
                other = (sign + place - 1) % 12
                mark = "*" if sign_exception(sign, other) else ""
                words.append(f"{RASHIS[other]}{mark}")
            lines.append({"places": f"{places[0]}/{places[1]}",
                          "signs": ", ".join(words)})
        rows.append({"name": name, "lines": tuple(lines)})
    return tuple(rows)


# --- The answer --------------------------------------------------------------

def zero_share(koota: str) -> str:
    """Takes "nadi" or "bhakoot". Gives how many of all pairs of birth stars
    have 0 points there, in words."""
    pairs = all_pairs()
    zeros = sum(getattr(pair, f"{koota}_zero") for pair in pairs)
    return in_hundred(zeros, len(pairs))


def both_names(sign: int) -> str:
    """Takes a sign, 0 to 11. Gives "Vrishabha (Taurus)"."""
    return f"{RASHIS[sign]} ({SIGNS[sign]})"


def place_sentence(koota: str, groom: MoonPlace, bride: MoonPlace) -> str:
    """Says where the two Moons stand for this koota."""
    if koota == "bhakoot":
        count = (groom.sign - bride.sign) % 12 + 1
        if count == 1:
            return f"Both Moons are in {both_names(groom.sign)}."
        return (
            f"The two Moon signs, {both_names(groom.sign)} and "
            f"{both_names(bride.sign)}, {STANDING[count]}."
        )
    if groom.star == bride.star:
        return (
            f"Both were born under {groom.star_name}, which belongs to "
            f"{groom.nadi} nadi."
        )
    if groom.nadi == bride.nadi:
        return (
            f"Both stars, {groom.star_name} and {bride.star_name}, belong to "
            f"{groom.nadi} nadi."
        )
    return (
        f"{groom.star_name} belongs to {groom.nadi} nadi and "
        f"{bride.star_name} to {bride.nadi} nadi."
    )


def dosha_facts(check: DoshaCheck, groom: MoonPlace, bride: MoonPlace
                ) -> dict:
    """Takes the check and the two Moons. Gives what the answer shows."""
    match = match_moons(bride, groom)
    koota = match.find(check.koota)
    rule = match.rule_for(check.koota)
    where = place_sentence(check.koota, groom, bride)
    if koota.points:
        result = f"No {check.name}"
        text = f"{where} So this koota has all its {koota.most} points."
        meaning = ""
    else:
        text = f"{where} So this koota has 0 of its {koota.most} points."
        if rule is None:
            result = f"{check.name}, with no exception"
            meaning = (
                f"It is common: {zero_share(check.koota)} pairs of birth "
                "stars have it. It is one of eight kootas and decides "
                "nothing about the two of you."
            )
        elif rule.weaker:
            result = f"{check.name}, with a weaker exception"
            meaning = (
                "The old commentary allows this exception only in case of "
                "need, so some families do not count it."
            )
        else:
            result = f"{check.name}, set aside by an old rule"
            meaning = (
                "The points stay at 0 in the total. That is why an app can "
                "show a low score for such a pair and not say why."
            )
    rest = MOST_POINTS - koota.most
    return {
        "result": result, "text": text, "meaning": meaning, "rule": rule,
        "others": number_text(match.total - koota.points), "rest": rest,
        "total": number_text(match.total), "most": MOST_POINTS,
        "groom": match_moon_text(groom), "bride": match_moon_text(bride),
        "pair": f"{groom.star_name} and {bride.star_name}",
        "stars": {"groom": star_id(groom), "bride": star_id(bride)},
    }


# --- The pages ---------------------------------------------------------------

def add_star_doshas(app: Flask) -> None:
    """Takes the app. Adds both checks."""
    milan = find_report(MILAN_ID)

    def paths() -> list[str]:
        """Gives the public addresses for the sitemap."""
        return [check.path for check in CHECKS]

    app.extensions.setdefault("sitemap", []).append(paths)

    def show(check: DoshaCheck):
        """Takes a check. Gives its form, or the answer for two stars."""
        asked = "groom" in request.args or "bride" in request.args
        groom, groom_error = read_star("groom")
        bride, bride_error = read_star("bride")
        if groom is None or bride is None:
            errors = {}
            if asked:
                errors = {"groom": groom_error, "bride": bride_error}
            page = render_template(
                check.template, check=check, errors=errors, report=milan,
                chosen={"groom": request.args.get("groom", ""),
                        "bride": request.args.get("bride", "")},
                nadis=nadi_table(), signs=bhakoot_table(),
                zeros=zero_share(check.koota),
                met=set_aside_share(check.koota),
                **({} if asked else listing(
                    app, check.title, check.endpoint
                )),
            )
            return page, 400 if asked else 200
        answer = dosha_facts(check, groom, bride)
        link = site_address(app) + url_for(
            check.endpoint, **answer["stars"]
        )
        other = next(item for item in CHECKS if item is not check)
        return render_template(
            "star_dosha_answer.html", check=check, answer=answer, link=link,
            other=other, report=milan, whatsapp=whatsapp_link(
                f"{answer['pair']}: {answer['result']}. {link}"
            ),
        )

    for check in CHECKS:
        app.add_url_rule(
            check.path, check.endpoint, show, defaults={"check": check}
        )
