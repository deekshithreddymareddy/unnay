"""The free page of each birth star: /star-match/rohini and 26 more."""

import re
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama.constants import NAKSHATRAS
from vama.matching import USUAL_MARK, match_moons, place_of_pada
from vama_web.star_ids import moons_by_id
from vama_web.star_partners import STAR_IDS, all_parts, star_facts


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def rows_of(table: dict) -> list[dict]:
    """Takes a table. Gives its rows, shown and folded."""
    return table["first"] + table["others"]


# --- The numbers -------------------------------------------------------------

def test_the_parts_are_all_108_padas():
    found = [(part.moon.star, pada) for part in all_parts()
             for pada in part.padas]
    assert len(all_parts()) == 36
    assert sorted(found) == [(star, pada) for star in range(27)
                             for pada in range(1, 5)]


def test_rohini_by_hand():
    """Mrigashira 1 and 2 share the sign and the friendly yoni with Rohini,
    and have another nadi."""
    facts = star_facts(NAKSHATRAS.index("Rohini"))
    assert facts["best"] == "Mrigashira 1 and 2"
    assert (facts["best_total"], facts["side"]) == ("35", "bride")
    assert (facts["nadi"], facts["gana"], facts["yoni"]) == (
        "Antya", "Manushya", "Serpent")
    own = [row for row in rows_of(facts["tables"][0])
           if row["star"] == "Rohini"][0]
    assert own["zeros"] == "Nadi 0"


def test_every_row_is_right_for_every_pada():
    """Each total holds for all padas of both parts, on both sides."""
    for star in range(27):
        facts = star_facts(star)
        assert len(facts["tables"]) == len(
            {place_of_pada(star, pada).sign for pada in range(1, 5)})
        parts = [part for part in all_parts() if part.moon.star == star]
        for part, table in zip(parts, facts["tables"]):
            rows = rows_of(table)
            assert len(rows) == 36
            order = [row["groom"] + row["bride"] for row in rows]
            assert order == sorted(order, reverse=True)
            assert table["reach"] == sum(
                row["groom"] >= USUAL_MARK and row["bride"] >= USUAL_MARK
                for row in rows)
            by_id = {row["id"]: row for row in rows}
            for other in all_parts():
                row = by_id[f"{STAR_IDS[other.moon.star]}-{other.moon.pada}"]
                own = place_of_pada(star, part.padas[-1])
                moon = place_of_pada(other.moon.star, other.padas[-1])
                match = match_moons(moon, own)
                assert row["groom"] == match.total
                assert row["bride"] == match_moons(own, moon).total
                for koota in ("Nadi", "Bhakoot"):
                    zero = match.find(koota.lower()).points == 0
                    assert (f"{koota} 0" in row["zeros"]) == zero


# --- The pages ---------------------------------------------------------------

def test_every_star_has_a_page(site):
    sitemap = site.client.get("/sitemap.xml").text
    start = site.client.get("/star-match").text
    assert len(STAR_IDS) == 27
    titles = set()
    for name in STAR_IDS:
        path = f"/star-match/{name}"
        page = site.client.get(path)
        assert page.status_code == 200, name
        check_wording(page.text)
        assert f"{path}</loc>" in sitemap
        assert f'href="{path}"' in start
        titles.add(re.search("<title>(.*?)</title>", page.text)[1])
        described = re.search(
            r'name="description" content="(.*?)"', page.text)[1]
        assert 40 <= len(unescape(described)) <= 165
        others = set(re.findall(r'href="/star-match/([a-z-]+)"', page.text))
        assert others == set(STAR_IDS) - {name}
        assert "₹" not in page.text.split("</article>")[0]
        assert page.text.count('id="offer-title"') == 1
    assert len(titles) == 27
    assert site.client.get("/star-match/abhijit").status_code == 404


def test_a_total_leads_to_its_match(site):
    page = site.client.get("/star-match/uttara-phalguni").text
    found = re.findall(
        r'href="(/star-match\?[^"]+)" aria-label="[^"]+: ([\d.]+)"', page)
    assert len(found) == 2 * 2 * 36
    for link, total in found[::17]:
        answer = site.client.get(unescape(link)).text
        assert f"{total} of 36 gunas" in answer


def test_the_names_in_addresses_are_those_of_the_padas():
    assert {name.rsplit("-", 1)[0] for name in moons_by_id()} == set(STAR_IDS)
