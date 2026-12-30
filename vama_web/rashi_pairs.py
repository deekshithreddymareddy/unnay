"""Free pages for two Moon signs: /rashi-match and one page for each of the
78 pairs, such as /rashi-match/mesha-vrishabha.

Many families know only the two rashis. The rashi decides four of the eight
kootas of Guna Milan (Varna, Vashya, Graha Maitri and Bhakoot) and the birth
star the other four. Each sign holds parts of three birth stars, so a pair of
signs has nine totals, and nine more when bride and groom change sides. The
page shows all of them. Every number comes from vama/matching.py.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.constants import RASHIS, SIGNS
from vama.matching import (
    BRIDE, GROOM, MOST_POINTS, USUAL_MARK, Match, MoonPlace, match_moons,
)
from vama.reports import find_report
from vama.reports.base import with_the
from vama.reports.book import capital
from vama.reports.milan import CONSENT, number_text

from .free_tools import listing
from .guna_meaning import in_hundred
from .guna_score import MILAN_ID
from .info_pages import site_address
from .learn import rashi_slug
from .rashifal import RASHI_IDS
from .star_doshas import STANDING, both_names, moons_in
from .star_ids import star_id, whatsapp_link

# As the signs are written in Hindi, because many people search for these.
HINDI_NAMES = ("Mesh", "Vrishabh", "Mithun", "Kark", "Singh", "Kanya",
               "Tula", "Vrishchik", "Dhanu", "Makar", "Kumbh", "Meen")
SIGN_KOOTAS = ("varna", "vashya", "maitri", "bhakoot")
BEST_SHOWN = 3  # partner signs named for each sign


# --- Counting ----------------------------------------------------------------

@dataclass(frozen=True)
class StarPart:
    """The part of a birth star that lies in one sign."""

    moon: MoonPlace  # its first pada there
    padas: tuple[int, ...]

    @property
    def text(self) -> str:
        """Gives "Krittika 2 to 4", or "Rohini" for a whole star."""
        if len(self.padas) == 4:
            return self.moon.star_name
        first, last = self.padas[0], self.padas[-1]
        if first == last:
            return f"{self.moon.star_name} {first}"
        joint = "and" if last == first + 1 else "to"
        return f"{self.moon.star_name} {first} {joint} {last}"


@lru_cache(maxsize=None)
def star_parts(sign: int) -> tuple[StarPart, ...]:
    """Takes a sign, 0 to 11. Gives the parts of three stars in it."""
    by_star = {}
    for moon in moons_in(sign):
        by_star.setdefault(moon.star, []).append(moon)
    return tuple(
        StarPart(moons[0], tuple(moon.pada for moon in moons))
        for moons in by_star.values()
    )


@dataclass(frozen=True)
class Cell:
    """One star of the groom with one star of the bride."""

    groom: StarPart
    bride: StarPart
    match: Match

    @property
    def pairs(self) -> int:
        """How many pairs of padas it stands for."""
        return len(self.groom.padas) * len(self.bride.padas)


@lru_cache(maxsize=None)
def cells(groom_sign: int, bride_sign: int) -> tuple[Cell, ...]:
    """Takes both signs. Gives the nine star pairs, groom by groom. All
    padas of a star in one sign have the same total."""
    return tuple(
        Cell(groom, bride, match_moons(bride.moon, groom.moon))
        for groom in star_parts(groom_sign)
        for bride in star_parts(bride_sign)
    )


def both_sides(first: int, second: int) -> tuple[Cell, ...]:
    """Gives the star pairs with the first sign as the groom's, and those
    with it as the bride's. For one sign the two are the same."""
    if first == second:
        return cells(first, first)
    return cells(first, second) + cells(second, first)


def average(found: Iterable[Cell]) -> float:
    """Takes star pairs. Gives the average total of all their padas."""
    found = tuple(found)
    points = sum(cell.match.total * cell.pairs for cell in found)
    return points / sum(cell.pairs for cell in found)


@lru_cache(maxsize=None)
def partners(sign: int) -> tuple[int, ...]:
    """Takes a sign. Gives all twelve, the highest average with it first."""
    return tuple(sorted(
        range(12), key=lambda other: (-average(both_sides(sign, other)),
                                      other)
    ))


# --- What a page says --------------------------------------------------------

def pair_id(first: int, second: int) -> str:
    """Takes two signs in any order. Gives "mesha-vrishabha"."""
    first, second = sorted((first, second))
    return f"{RASHI_IDS[first]}-{RASHI_IDS[second]}"


@lru_cache(maxsize=1)
def pairs_by_id() -> dict[str, tuple[int, int]]:
    """Gives the 78 pairs of signs by their name in the address."""
    return {pair_id(first, second): (first, second)
            for first in range(12) for second in range(first, 12)}


def table_of(groom_sign: int, bride_sign: int) -> dict:
    """Takes both signs. Gives the table of their nine star pairs."""
    found = cells(groom_sign, bride_sign)
    best = max(cell.match.total for cell in found)
    rows = []
    for groom in star_parts(groom_sign):
        row = [cell for cell in found if cell.groom == groom]
        rows.append({"star": groom.text, "cells": [{
            "total": number_text(cell.match.total),
            "best": cell.match.total == best,
            "groom": star_id(cell.groom.moon),
            "bride": star_id(cell.bride.moon),
            "words": f"{cell.groom.text} and {cell.bride.text}",
        } for cell in row]})
    return {
        "groom": RASHIS[groom_sign], "bride": RASHIS[bride_sign],
        "stars": [part.text for part in star_parts(bride_sign)],
        "rows": rows,
    }


def sign_points(match: Match) -> float:
    """Gives the points of the four kootas that the signs alone decide."""
    return sum(match.find(koota).points for koota in SIGN_KOOTAS)


def lords_sentence(first: int, second: int) -> str:
    """Says how the lords of the two signs count (Graha Maitri)."""
    match = cells(first, second)[0].match
    maitri = match.find("maitri")
    lords = (match.groom.lord, match.bride.lord)
    points = f"{number_text(maitri.points)} of {maitri.most} points"
    if lords[0] == lords[1]:
        return f"One planet, {with_the(lords[0])}, rules both: {points}."
    return (
        f"The lords are {with_the(lords[0])} and {with_the(lords[1])}. "
        f"Their friendship gives {points}."
    )


def bhakoot_sentence(first: int, second: int) -> str:
    """Says how the two signs stand to each other (Bhakoot)."""
    count = (second - first) % 12 + 1
    match = cells(first, second)[0].match
    koota = match.find("bhakoot")
    if count == 1:
        return f"Both Moons share one sign, which gives all {koota.most} points."
    where = f"The signs {STANDING[count]}"
    if koota.points:
        return f"{where}, which gives all {koota.most} points."
    excused = [cell for cell in both_sides(first, second)
               if cell.match.rule_for("bhakoot")]
    text = f"{where}, which gives 0 of {koota.most} points: Bhakoot dosha."
    if excused:
        text += " An old rule sets it aside when the two nadis differ."
    return text


def pair_facts(first: int, second: int) -> dict:
    """Takes two signs, 0 to 11, the smaller one first. Gives what their
    page shows."""
    found = both_sides(first, second)
    totals = [cell.match.total for cell in found]
    whole = sum(cell.pairs for cell in found)
    reach = in_hundred(sum(cell.pairs for cell in found
                           if cell.match.total >= USUAL_MARK), whole)
    reach_line = f"{capital(reach)} star pairs reach"
    if reach == "none":
        reach_line = "No star pair reaches"
    best = max(found, key=lambda cell: cell.match.total)
    tables = [table_of(first, second)]
    if first != second:
        tables.append(table_of(second, first))
    names = []
    for sign, other in ((first, second), (second, first)):
        place = partners(sign).index(other) + 1
        names.append({
            "rashi": RASHIS[sign], "sign": SIGNS[sign],
            "hindi": HINDI_NAMES[sign], "page": rashi_slug(SIGNS[sign]),
            "id": RASHI_IDS[sign], "place": place,
            "others": [{
                "rashi": RASHIS[item], "id": pair_id(sign, item),
                "average": number_text(round(average(
                    both_sides(sign, item)
                ))),
                "current": item == other,
            } for item in partners(sign)],
        })
    if first == second:
        names = names[:1]
    signs = [sign_points(cell.match) for cell in found]
    return {
        "title": f"{RASHIS[first]} and {RASHIS[second]}",
        "names": names, "same": first == second,
        "average": number_text(round(average(found))),
        "low": number_text(min(totals)), "high": number_text(max(totals)),
        "most": MOST_POINTS, "mark": USUAL_MARK,
        "reach": reach_line,
        "lords": lords_sentence(first, second),
        "bhakoot": bhakoot_sentence(first, second),
        "signs": [number_text(points) for points in sorted(set(signs))],
        "tables": tables,
        "best": {
            "total": number_text(best.match.total),
            "groom": best.groom.text, "bride": best.bride.text,
            "only": totals.count(best.match.total) == 1,
        },
        "consent": CONSENT,
    }


@lru_cache(maxsize=1)
def sign_rows() -> tuple[dict, ...]:
    """Gives, for each sign, the signs with the highest totals with it."""
    rows = []
    for sign in range(12):
        rows.append({
            "names": both_names(sign), "best": [{
                "rashi": RASHIS[other], "id": pair_id(sign, other),
                "average": number_text(round(average(
                    both_sides(sign, other)
                ))),
            } for other in partners(sign)[:BEST_SHOWN]],
        })
    return tuple(rows)


# --- The pages ---------------------------------------------------------------

def add_rashi_pairs(app: Flask) -> None:
    """Takes the app. Adds the start page and the page of each pair."""
    milan = find_report(MILAN_ID)

    def paths() -> list[str]:
        """Gives the public addresses for the sitemap."""
        return [url_for("rashi_match"), *(
            url_for("rashi_pair", pair=name) for name in pairs_by_id()
        )]

    app.extensions.setdefault("sitemap", []).append(paths)

    @app.get("/rashi-match")
    def rashi_match():
        """Gives the form, or leads it on to the page of the two signs."""
        chosen = {name: request.args.get(name, "") for name in
                  (GROOM, BRIDE)}
        errors = {}
        if request.args:
            errors = {name: "Choose a rashi." for name, rashi in
                      chosen.items() if rashi not in RASHI_IDS}
            if not errors:
                return redirect(url_for("rashi_pair", pair=pair_id(*(
                    RASHI_IDS.index(rashi) for rashi in chosen.values()
                ))))
        page = render_template(
            "rashi_match.html", chosen=chosen, errors=errors, report=milan,
            signs=[{"id": name, "names": both_names(sign),
                    "hindi": HINDI_NAMES[sign]}
                   for sign, name in enumerate(RASHI_IDS)],
            rows=sign_rows(), most=MOST_POINTS,
            **({} if errors else listing(
                app, "Rashi match for marriage", "rashi_match"
            )),
        )
        return page, 400 if errors else 200

    @app.get("/rashi-match/<pair>")
    def rashi_pair(pair):
        """Gives the page of two signs. The other order leads to it too."""
        found = pairs_by_id().get(pair)
        if found is None:
            names = pair.split("-")
            if len(names) != 2 or not set(names) <= set(RASHI_IDS):
                abort(404)
            return redirect(url_for("rashi_pair", pair=pair_id(*(
                RASHI_IDS.index(name) for name in names
            ))), 301)
        facts = pair_facts(*found)
        public_url = site_address(app) + url_for("rashi_pair", pair=pair)
        return render_template(
            "rashi_pair.html", facts=facts, report=milan,
            public_url=public_url, whatsapp=whatsapp_link(
                f"{facts['title']}: {facts['average']} of {MOST_POINTS} "
                "gunas on average. The total for each pair of birth stars "
                f"is here: {public_url}"
            ),
        )
