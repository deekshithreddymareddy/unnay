"""The free pages for two Moon signs: /rashi-match and its 78 pairs."""

import re
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama.constants import RASHIS
from vama.matching import USUAL_MARK, match_moons
from vama_web.rashi_pairs import (
    HINDI_NAMES, cells, pair_facts, pair_id, pairs_by_id, partners,
    sign_rows, star_parts,
)
from vama_web.rashifal import RASHI_IDS
from vama_web.star_doshas import moons_in


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- The numbers -------------------------------------------------------------

def test_each_sign_has_parts_of_three_stars():
    for sign in range(12):
        parts = star_parts(sign)
        assert len(parts) == 3
        assert sum(len(part.padas) for part in parts) == 9
    assert [part.text for part in star_parts(1)] == [
        "Krittika 2 to 4", "Rohini", "Mrigashira 1 and 2"]
    assert star_parts(0)[2].text == "Krittika 1"


def test_a_cell_stands_for_all_its_padas():
    """The table has one total for each pair of stars, so all padas of the
    two stars in these signs must have it."""
    for groom_sign in range(12):
        for bride_sign in range(12):
            found = {}
            for groom in moons_in(groom_sign):
                for bride in moons_in(bride_sign):
                    total = match_moons(bride, groom).total
                    found.setdefault((groom.star, bride.star),
                                     set()).add(total)
            assert len(found) == 9
            for cell in cells(groom_sign, bride_sign):
                stars = (cell.groom.moon.star, cell.bride.moon.star)
                assert found[stars] == {cell.match.total}


def test_the_numbers_of_a_pair_are_those_of_all_its_moons():
    """Counted again from the 81 pairs of padas, on both sides."""
    for first, second in ((0, 1), (4, 9), (6, 11), (8, 8), (1, 10)):
        facts = pair_facts(first, second)
        totals = []
        for one in moons_in(first):
            for two in moons_in(second):
                totals.append(match_moons(two, one).total)
                totals.append(match_moons(one, two).total)
        assert float(facts["average"]) == round(sum(totals) / len(totals))
        assert float(facts["low"]) == min(totals)
        assert float(facts["high"]) == max(totals)
        share = sum(total >= USUAL_MARK for total in totals) / len(totals)
        if share == 1:
            assert facts["reach"] == "All star pairs reach"
        else:
            assert facts["reach"].startswith(f"{round(100 * share)} in 100")


def test_the_best_signs():
    """Every sign ranks all twelve, and the start page shows the first."""
    for sign, row in enumerate(sign_rows()):
        order = partners(sign)
        assert sorted(order) == list(range(12))
        assert [item["rashi"] for item in row["best"]] == [
            RASHIS[other] for other in order[:3]]
        averages = [float(item["average"]) for item in row["best"]]
        assert averages == sorted(averages, reverse=True)


# --- The pages ---------------------------------------------------------------

def test_the_start_page(site):
    page = site.client.get("/rashi-match")
    assert page.status_code == 200
    check_wording(page.text)
    assert page.text.count("<select") == 2
    page = site.client.get("/rashi-match?groom=vrishabha&bride=mesha")
    assert page.status_code == 302
    assert page.location == "/rashi-match/mesha-vrishabha"
    for query in ("?groom=mesha", "?groom=mesha&bride=aries", "?groom=&bride="):
        page = site.client.get(f"/rashi-match{query}")
        assert page.status_code == 400
        assert "Choose a rashi." in page.text


def test_every_pair_has_one_page(site):
    names = pairs_by_id()
    assert len(names) == 78
    sitemap = site.client.get("/sitemap.xml").text
    titles, texts = set(), set()
    for name, (first, second) in names.items():
        page = site.client.get(f"/rashi-match/{name}")
        assert page.status_code == 200, name
        assert f"/rashi-match/{name}</loc>" in sitemap
        check_wording(page.text)
        titles.add(re.search("<title>(.*?)</title>", page.text)[1])
        described = re.search(
            r'name="description" content="(.*?)"', page.text)[1]
        assert 40 <= len(unescape(described)) <= 165, described
        for sign in (first, second):
            assert HINDI_NAMES[sign] in described
        text = re.sub(r"\s+", " ", unescape(
            re.sub("<[^>]+>", " ", page.text)))
        texts.add(text)
        # Eleven other pairs for each sign, and the matching report.
        links = set(re.findall(r'href="/rashi-match/([a-z-]+)"', page.text))
        for sign in {first, second}:
            others = {pair_id(sign, other) for other in range(12)}
            assert others - links <= {name}
        assert "₹" not in page.text.split("</article>")[0]
        assert page.text.count('id="offer-title"') == 1
    assert len(titles) == len(texts) == 78


def test_the_other_order_leads_to_the_same_page(site):
    page = site.client.get("/rashi-match/vrishabha-mesha")
    assert page.status_code == 301
    assert page.location == "/rashi-match/mesha-vrishabha"
    for name in ("mesha", "mesha-aries", "mesha-mesha-mesha", "x-y"):
        assert site.client.get(f"/rashi-match/{name}").status_code == 404


def test_a_total_leads_to_its_star_match(site):
    """The linked page shows the same total as the table."""
    page = site.client.get("/rashi-match/karka-dhanu").text
    found = re.findall(
        r'href="(/star-match\?[^"]+)" aria-label="[^"]+: ([\d.]+)"', page)
    assert len(found) == 18
    for link, total in found[::4]:
        answer = site.client.get(unescape(link)).text
        assert f"{total} of 36 gunas" in answer


def test_names_in_addresses():
    assert len(RASHI_IDS) == len(HINDI_NAMES) == 12
    assert pair_id(11, 0) == pair_id(0, 11) == "mesha-meena"
