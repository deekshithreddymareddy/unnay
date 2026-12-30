"""Tests for the transits of the slow planets (vama_web/transit_page.py).

The days of 2027 are those of panchangbodh.com, read on 25 December 2026.
"""

from datetime import date
from html import unescape

import pytest

from test_free_tools import Site, check_wording
from vama.rashi_year import SATURN_NAMES, rashi_year
from vama_web.transit_page import (
    answer_text, joined, planet_events, planet_rows, rashi_lines,
)

SATURN_2027 = [
    ("06-03", "enters Mesha (Aries)"),
    ("08-09", "turns back in Mesha (Aries)"),
    ("10-20", "goes back into Meena (Pisces)"),
    ("12-24", "moves forward again in Meena (Pisces)"),
]
JUPITER_2027 = [
    ("01-25", "goes back into Karka (Cancer)"),
    ("04-13", "moves forward again in Karka (Cancer)"),
    ("06-26", "enters Simha (Leo)"),
    ("11-26", "enters Kanya (Virgo)"),
]


@pytest.fixture
def site(database):
    """Gives the website on 24 December 2026."""
    return Site(database)


def page_of(site, path: str) -> str:
    """Takes an address. Gives the page there."""
    answer = site.client.get(path)
    assert answer.status_code == 200
    return unescape(answer.text)


@pytest.mark.parametrize("planet, days", [
    ("Saturn", SATURN_2027), ("Jupiter", JUPITER_2027), ("Rahu", []),
    ("Ketu", []),
])
def test_the_days_of_2027_are_the_published_ones(planet, days):
    found = [(f"{event.moment:%m-%d}", event.text)
             for event in planet_events(planet, 2027)]
    assert found == days


def test_the_next_changes_after_2027_are_the_published_ones():
    after = {row["planet"]: (row["next"], row["next_text"])
             for row in planet_rows(2027)}
    assert after["Saturn"] == ("23 February 2028", "enters Mesha (Aries)")
    assert after["Rahu"] == ("24 June 2028", "enters Dhanu (Sagittarius)")
    assert after["Ketu"] == ("24 June 2028", "enters Mithuna (Gemini)")


def test_spans_that_touch_become_one():
    spans = [(date(2027, 6, 3), date(2027, 10, 19)),
             (date(2027, 10, 20), date(2027, 12, 31)),
             (date(2027, 1, 1), date(2027, 6, 1))]
    assert joined(spans) == (
        (date(2027, 1, 1), date(2027, 6, 1)),
        (date(2027, 6, 3), date(2027, 12, 31)),
    )


def test_every_rashi_gets_its_saturn_and_jupiter():
    lines = {number: " ".join(rashi_lines(rashi_year(number, 2027)))
             for number in range(12)}
    # Two phases that follow each other are one Sade Sati.
    assert lines[0].startswith("Sade Sati: all year.")
    assert lines[11].startswith("Sade Sati: all year.")
    assert "Sade Sati: 3 June to 19 October." in lines[1]
    assert "Dhaiya: 3 June to 19 October." in lines[5]
    assert "Dhaiya: until 2 June, and from 20 October." in lines[4]
    for number, text in lines.items():
        view = rashi_year(number, 2027)
        named = {SATURN_NAMES[visit.house][0] for visit in view.visits
                 if visit.planet == "Saturn" and visit.house in SATURN_NAMES}
        for name in ("Sade Sati", "Dhaiya"):
            assert (f"{name}: " in text) == (name in named), number


def test_the_page_answers_first_and_leads_to_the_report(site):
    page = page_of(site, "/gochar")
    check_wording(page)
    assert answer_text(2027) == "Saturn enters Mesha (Aries) on 3 June 2027."
    body = page.split("<main")[1]
    assert body.index(answer_text(2027)) < body.index("Jupiter transit 2027")
    assert "Shani gochar" in page and "Guru gochar" in page
    assert "report=year" in page and "₹499" in page
    assert 'href="/rashifal/2027/mesha"' in page
    # The plain address and the one with the year are one page for a search.
    assert '<link rel="canonical" href="http://localhost/gochar/2027">' in page


def test_only_this_year_and_the_next_one(site):
    page = page_of(site, "/gochar/2026")
    check_wording(page)
    assert "Jupiter enters Karka (Cancer) on 2 June 2026." in page
    assert site.client.get("/gochar/2028").status_code == 404
    old = site.client.get("/gochar/2025")
    assert old.status_code in (302, 404)
    sitemap = page_of(site, "/sitemap.xml")
    assert "/gochar/2026</loc>" in sitemap
    assert "/gochar/2027</loc>" in sitemap
    assert "/gochar</loc>" not in sitemap
