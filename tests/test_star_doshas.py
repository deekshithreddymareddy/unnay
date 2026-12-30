"""The free Nadi and Bhakoot dosha checks for two birth stars."""

import re
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama.constants import NAKSHATRAS, RASHIS
from vama.matching import match_moons, place_of_pada
from vama_web.star_doshas import (
    CHECKS, bhakoot_table, dosha_facts, nadi_table, zero_share,
)
from vama_web.star_ids import moons_by_id, star_id

NADI, BHAKOOT = CHECKS


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def places():
    """Gives the 108 Moons, star by star and pada by pada."""
    return [place_of_pada(number // 4, number % 4 + 1)
            for number in range(108)]


def answer_of(check, groom: str, bride: str) -> dict:
    """Takes a check and two ids such as "rohini-2". Gives the answer."""
    moons = moons_by_id()
    return dosha_facts(check, moons[groom], moons[bride])


# --- The rules ---------------------------------------------------------------

def test_known_pairs():
    """Pairs that were worked out by hand from the verses."""
    # Ashwini and Ardra are both Adi, in Mesha and Mithuna: no exception.
    found = answer_of(NADI, "ashwini-1", "ardra-1")
    assert found["result"] == "Nadi dosha, with no exception"
    assert "belong to Adi nadi" in found["text"]
    # Rohini and Mrigashira 2 stand in one sign, but in two nadis.
    assert answer_of(NADI, "rohini-1", "mrigashira-2")["result"] == (
        "No Nadi dosha")
    # Krittika 1 is in Mesha and Krittika 2 in Vrishabha: one star, two signs.
    found = answer_of(NADI, "krittika-1", "krittika-2")
    assert found["result"] == "Nadi dosha, set aside by an old rule"
    assert found["rule"].id == "N2"
    # One star, one sign and two padas: the weaker rule.
    found = answer_of(NADI, "rohini-1", "rohini-2")
    assert found["result"] == "Nadi dosha, with a weaker exception"
    # The same star and pada: no exception is left.
    assert answer_of(NADI, "rohini-1", "rohini-1")["rule"] is None

    # Mesha and Vrischika stand 6/8, and Mars rules both.
    found = answer_of(BHAKOOT, "ashwini-1", "anuradha-1")
    assert "6/8" in found["text"]
    assert found["rule"].id == "B1"
    # Mesha and Kanya stand 6/8, and Mars and Mercury are no friends.
    found = answer_of(BHAKOOT, "bharani-1", "hasta-1")
    assert found["result"] == "Bhakoot dosha, with no exception"
    # Opposite signs keep their points.
    found = answer_of(BHAKOOT, "ashwini-1", "swati-1")
    assert found["result"] == "No Bhakoot dosha"
    assert "opposite" in found["text"]


def test_every_pair_agrees_with_the_guna_milan():
    """Every seventh pair: the result, the points and the total."""
    moons = places()
    for number in range(0, len(moons) ** 2, 7):
        groom = moons[number // len(moons)]
        bride = moons[number % len(moons)]
        match = match_moons(bride, groom)
        for check in CHECKS:
            found = dosha_facts(check, groom, bride)
            koota = match.find(check.koota)
            assert found["result"].startswith("No ") == (koota.points > 0)
            assert ("no exception" in found["result"]) == (
                koota.points == 0 and match.rule_for(check.koota) is None)
            assert (float(found["others"]) + koota.points
                    == float(found["total"]) == match.total)
            assert found["rest"] + koota.most == 36
            assert "  " not in found["text"] + found["meaning"]


def test_the_tables_agree_with_the_answers():
    stars = [name for row in nadi_table() for name in row["stars"].split(", ")]
    assert sorted(stars) == sorted(NAKSHATRAS)
    for row in nadi_table():
        assert len(row["stars"].split(", ")) == 9
    # A sign is in the table exactly when the pair gets 0 points, and it has
    # a star exactly when an exception fits two different nadis.
    moons = places()
    for sign, row in enumerate(bhakoot_table()):
        assert row["name"] == RASHIS[sign]
        names = ", ".join(
            line["signs"] for line in row["lines"]
        ).split(", ")
        assert len(names) == 6
        for other, name in enumerate(RASHIS):
            zero, excused = False, False
            for groom in moons[sign * 9:sign * 9 + 9]:
                for bride in moons[other * 9:other * 9 + 9]:
                    match = match_moons(bride, groom)
                    zero = zero or match.find("bhakoot").points == 0
                    excused = excused or match.rule_for("bhakoot") is not None
            assert zero == (name in names or f"{name}*" in names)
            assert excused == (f"{name}*" in names)


def test_the_shares():
    """Three nadis make one third, and six of twelve signs one half."""
    assert zero_share("nadi") == "33 in 100"
    assert zero_share("bhakoot") == "50 in 100"


# --- The pages ---------------------------------------------------------------

@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.koota)
def test_the_form(site, check):
    page = site.client.get(check.path)
    assert page.status_code == 200
    check_wording(page.text)
    assert page.text.count("<select") == 2
    assert f"<h1>{check.title}</h1>" in page.text
    for rule in check.rules:
        assert rule.condition in unescape(page.text)
    assert check.path in site.client.get("/sitemap.xml").text


@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.koota)
def test_a_missing_or_wrong_star(site, check):
    for query in ("?groom=rohini-1", "?groom=&bride=", "?bride=rohini-9"):
        page = site.client.get(check.path + query)
        assert page.status_code == 400
        assert "Choose a birth star and pada." in page.text


@pytest.mark.parametrize("check", CHECKS, ids=lambda check: check.koota)
def test_the_answer(site, check):
    """All kinds of results, read as a page."""
    pairs = (("ashwini-1", "ardra-1"), ("krittika-1", "krittika-2"),
             ("rohini-1", "rohini-2"), ("ashwini-1", "anuradha-1"),
             ("bharani-1", "hasta-1"), ("ashwini-1", "swati-1"),
             ("revati-4", "ashwini-1"))
    seen = set()
    for groom, bride in pairs:
        page = site.client.get(f"{check.path}?groom={groom}&bride={bride}")
        assert page.status_code == 200
        text = unescape(re.sub(r"<[^>]+>", " ", page.text))
        check_wording(page.text)
        found = answer_of(check, groom, bride)
        seen.add(found["result"])
        assert found["result"] in text
        assert found["text"] in text
        # The answer names no price. The offer comes after it.
        assert "₹" not in page.text.split("</article>")[0]
        assert page.text.count('id="offer-title"') == 1
        # The same two stars lead on to the other kootas.
        assert f"/star-match?groom={groom}&amp;bride={bride}" in page.text
        assert "wa.me" in page.text
    assert len(seen) >= 3


@pytest.mark.parametrize("path", (
    "/star-match?groom=rohini-2&bride=hasta-1",
    "/guna-milan/by-name?groom=ra&bride=pa",
))
def test_the_other_results_for_two_stars_name_no_price_either(site, path):
    """The offer of the Kundli Matching Report follows, marked as paid."""
    answer, rest = site.client.get(path).text.split("</article>", 1)
    assert "₹" not in answer
    assert rest.index("Optional, paid") < rest.index('id="offer-title"')


def test_every_star_can_be_chosen():
    for moon in places():
        assert moons_by_id()[star_id(moon)] == moon
