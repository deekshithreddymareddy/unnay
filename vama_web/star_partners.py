"""One free page for each birth star, such as /star-match/rohini: how many of
the 36 gunas it gets with every other star, as the groom's and as the bride's.

A star that lies in two signs has a table for each of its two parts, because
the sign decides 15 of the points. The numbers are those of /star-match
(vama/matching.py), and nothing here depends on a visitor.
"""

from functools import lru_cache

from flask import Flask, abort, render_template, url_for

from vama.constants import NAKSHATRAS, RASHIS
from vama.matching import MOST_POINTS, USUAL_MARK, MoonPlace, match_moons
from vama.reports import find_report
from vama.reports.milan import CONSENT, number_text

from .guna_score import MILAN_ID
from .info_pages import site_address
from .learn import star_slug
from .rashi_pairs import StarPart, star_parts
from .star_doshas import both_names
from .star_ids import star_id, whatsapp_link

STAR_IDS = tuple(name.lower().replace(" ", "-") for name in NAKSHATRAS)
FIRST_ROWS = 10  # shown at once; the others are folded


@lru_cache(maxsize=1)
def all_parts() -> tuple[StarPart, ...]:
    """Gives the 36 parts of the 27 stars, sign by sign."""
    return tuple(part for sign in range(12) for part in star_parts(sign))


def part_row(own: MoonPlace, part: StarPart) -> dict:
    """Takes the star of the page and another part. Gives its row: the total
    with the own star as the groom's, and as the bride's."""
    as_groom = match_moons(part.moon, own)
    as_bride = match_moons(own, part.moon)
    zeros = []
    if not as_groom.find("nadi").points:
        zeros.append("Nadi 0")
    if not as_groom.find("bhakoot").points:
        zeros.append("Bhakoot 0")
    return {
        "star": part.text, "rashi": RASHIS[part.moon.sign],
        "id": star_id(part.moon), "zeros": ", ".join(zeros),
        "groom": as_groom.total, "bride": as_bride.total,
        "groom_text": number_text(as_groom.total),
        "bride_text": number_text(as_bride.total),
    }


def part_table(own: StarPart) -> dict:
    """Takes a part of the star. Gives its table, the best star first."""
    rows = [part_row(own.moon, part) for part in all_parts()]
    rows.sort(key=lambda row: -(row["groom"] + row["bride"]))
    reach = sum(min(row["groom"], row["bride"]) >= USUAL_MARK
                for row in rows)
    return {
        "name": own.text, "sign": both_names(own.moon.sign),
        "id": star_id(own.moon), "first": rows[:FIRST_ROWS],
        "others": rows[FIRST_ROWS:], "reach": reach, "count": len(rows),
    }


@lru_cache(maxsize=None)
def star_facts(star: int) -> dict:
    """Takes a star, 0 to 26. Gives what its page shows."""
    parts = [part for part in all_parts() if part.moon.star == star]
    tables = [part_table(part) for part in parts]
    rows = [row for table in tables
            for row in table["first"] + table["others"]]
    best = max(rows, key=lambda row: max(row["groom"], row["bride"]))
    moon = parts[0].moon
    return {
        "name": NAKSHATRAS[star], "tables": tables,
        "best": best["star"], "most": MOST_POINTS, "mark": USUAL_MARK,
        "best_total": number_text(max(best["groom"], best["bride"])),
        "side": "groom" if best["groom"] >= best["bride"] else "bride",
        "nadi": moon.nadi, "gana": moon.gana, "yoni": moon.yoni,
        "learn": star_slug(NAKSHATRAS[star]), "consent": CONSENT,
        "signs": " and ".join(table["sign"] for table in tables),
    }


def add_star_partners(app: Flask) -> None:
    """Takes the app. Adds the page of each star."""
    milan = find_report(MILAN_ID)
    stars = [{"id": name, "name": NAKSHATRAS[number]}
             for number, name in enumerate(STAR_IDS)]

    def paths() -> list[str]:
        """Gives the public addresses for the sitemap."""
        return [url_for("star_partners", star=name) for name in STAR_IDS]

    app.extensions.setdefault("sitemap", []).append(paths)

    @app.context_processor
    def star_pages() -> dict:
        """Gives /star-match the way to the page of each star."""
        return {"star_pages": stars}

    @app.get("/star-match/<star>")
    def star_partners(star):
        """Gives the page of one birth star."""
        if star not in STAR_IDS:
            abort(404)
        facts = star_facts(STAR_IDS.index(star))
        public_url = site_address(app) + url_for("star_partners", star=star)
        return render_template(
            "star_partners.html", facts=facts, report=milan, this_id=star,
            public_url=public_url, whatsapp=whatsapp_link(
                f"{facts['name']} and marriage: the 36 gunas with every "
                f"birth star. {public_url}"
            ),
        )
