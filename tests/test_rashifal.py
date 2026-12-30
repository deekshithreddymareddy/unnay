"""The rashifal of each Moon sign (vama/rashi_year.py) and its pages."""

import re
from datetime import UTC, date, datetime, timedelta
from html import unescape

import pytest
from test_free_tools import BIRTH, Site, check_wording

from vama.constants import SIGNS
from vama.rashi_year import (
    HELPFUL, SLOW_PLANETS, planet_spans, rashi_year,
)
from vama_web.rashifal import (
    RASHI_IDS, best_months, month_names, new_year_block, span_text,
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- The calculation ---------------------------------------------------------

def test_the_sign_changes_of_2027_are_the_printed_ones():
    """As panchangbodh.com lists them for India, read on 24 December 2026."""
    printed = {
        "Jupiter": [("Leo", 1, 1), ("Cancer", 1, 25), ("Leo", 6, 26),
                    ("Virgo", 11, 26)],
        "Saturn": [("Pisces", 1, 1), ("Aries", 6, 3), ("Pisces", 10, 20)],
        "Rahu": [("Capricorn", 1, 1)], "Ketu": [("Cancer", 1, 1)],
    }
    for planet, rows in printed.items():
        found = [
            (SIGNS[sign], first.month, first.day)
            for sign, first, _ in planet_spans(planet, 2027)
        ]
        assert found == rows


@pytest.mark.parametrize("year", range(2025, 2036))
def test_the_visits_cover_every_day_of_the_year(year):
    for planet in SLOW_PLANETS:
        spans = planet_spans(planet, year)
        assert spans[0][1] == date(year, 1, 1)
        assert spans[-1][2] == date(year, 12, 31)
        for before, after in zip(spans, spans[1:]):
            assert after[1] == before[2] + timedelta(days=1)
    for sign in range(12):
        view = rashi_year(sign, year)
        for month in view.months:
            middle = month.first.replace(day=15)
            standing = [
                visit for visit in view.visits
                if any(first <= middle <= last for first, last in visit.spans)
            ]
            assert [visit.planet for visit in standing] == list(SLOW_PLANETS)
            assert month.helpful == tuple(
                visit.planet for visit in standing
                if visit.house in HELPFUL[visit.planet]
            )


def test_sade_sati_is_named_for_three_signs_at_a_time():
    named = [
        SIGNS[sign] for sign in range(12)
        if any(name == "Sade Sati"
               for name, _, _ in rashi_year(sign, 2026).saturn_names)
    ]
    assert named == ["Aries", "Aquarius", "Pisces"]


def test_the_texts_for_months_and_spans():
    assert month_names([1]) == "January"
    assert month_names([1, 6]) == "January and June"
    assert month_names([1, 7, 8, 9]) == "January, and July to September"
    assert month_names([11, 12]) == "November and December"
    assert span_text(((date(2027, 1, 1), date(2027, 12, 31)),)) == "all year"
    for year in range(2026, 2036):
        for sign in range(12):
            months, most = best_months(rashi_year(sign, year))
            assert months and 0 <= most <= 4


# --- The pages ---------------------------------------------------------------

def test_every_page_opens_and_keeps_the_wording_rules(site):
    paths = ["/rashifal"]
    for year in (2026, 2027):
        paths += [f"/rashifal/{year}/{name}" for name in RASHI_IDS]
    titles = set()
    for path in paths:
        response = site.client.get(path)
        assert response.status_code == 200
        check_wording(response.text)
        titles.add(re.search("<title>(.*?)</title>", response.text).group(1))
        assert 'content="noindex"' not in response.text
    assert len(titles) == len(paths)


def test_the_pages_are_in_the_sitemap(site):
    sitemap = site.client.get("/sitemap.xml").text
    assert sitemap.count("/rashifal/2027/") == 12
    assert "/rashifal</loc>" in sitemap


@pytest.mark.parametrize("path", [
    "/rashifal/2027/aries", "/rashifal/1990/mesha", "/rashifal/9999/mesha",
    "/rashifal/2027/",
])
def test_other_addresses_are_not_found(site, path):
    assert site.client.get(path).status_code == 404


def test_the_kundli_leads_to_its_own_rashi(site):
    kundli = site.client.post("/kundli", data=BIRTH).location
    page = unescape(site.client.get(kundli).text)
    rashi = re.search(r'href="/rashifal/2027/(\w+)"', page).group(1)
    assert site.client.get(f"/rashifal/2027/{rashi}").status_code == 200
    answer = site.client.get(f"/rashifal?rashi={rashi}")
    assert answer.headers["Location"] == f"/rashifal/2027/{rashi}"
    assert site.client.get("/rashifal?rashi=<b>").status_code == 200


def test_the_page_leads_to_the_year_ahead(site):
    page = unescape(site.client.get("/rashifal/2027/mesha").text)
    assert "report=year" in page and "/sample-report/year" in page
    without = Site(site.database, PAYMENT_MODE="off")
    assert "₹" not in without.client.get("/rashifal/2027/mesha").text


@pytest.mark.parametrize("path", ["/rashifal/{}/mesha",
                                  "/wedding-dates/{}/pune"])
def test_a_link_to_a_year_that_is_over_leads_on(database, path):
    later = Site(database, NOW=lambda: datetime(2028, 1, 1, tzinfo=UTC))
    for year in (2026, 2027):
        answer = later.client.get(path.format(year))
        assert answer.status_code == 302
        assert answer.location == path.format(2028)
        assert later.client.get(answer.location).status_code == 200
    assert later.client.get(path.format(2025)).status_code == 404


# --- The first page around New Year ------------------------------------------

@pytest.mark.parametrize("day, year", [
    (date(2026, 11, 14), None), (date(2026, 11, 15), 2027),
    (date(2026, 12, 31), 2027), (date(2027, 1, 31), 2027),
    (date(2027, 2, 1), None),
])
def test_the_new_year_block_has_its_season(day, year):
    block = new_year_block(day)
    assert (block and block["year"]) == year


def test_the_first_page_leads_to_all_twelve_rashis(database):
    winter = Site(database).client.get("/").text
    for name in RASHI_IDS:
        assert f'href="/rashifal/2027/{name}"' in winter
    assert "Your 2027</h2>" in winter
    assert "My 2027 by date of birth" in winter
    summer = Site(
        database, NOW=lambda: datetime(2027, 6, 1, tzinfo=UTC)
    ).client.get("/").text
    assert "pick your Moon sign" not in summer and "/rashifal/2027/" not in summer
