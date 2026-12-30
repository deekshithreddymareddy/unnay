"""The pages for birth stars: star match, proposals and wedding dates."""

import re
from datetime import date, datetime, timezone
from html import unescape

import pytest
from test_free_tools import BIRTH, PARTNER, Site, check_wording

from vama import muhurta
from vama.matching import BRIDE, match_moons, place_of_pada, poruthams_for
from vama.wedding_year import (
    month_reasons, person_of_moon, wedding_days, wedding_window, wedding_year,
)
from vama_web.places import default_index
from vama_web.star_ids import moons_by_id, star_id
from vama_web.star_tools import CITIES, city_places, first_year

DELHI = muhurta.Place(28.6139, 77.209, "Asia/Kolkata", "Delhi")
ROHINI = place_of_pada(3, 2)
HASTA = place_of_pada(12, 1)
MATCH = "/star-match?groom=rohini-2&bride=hasta-1"
COMPARE = "/compare-matches?side=groom&own=rohini-2&p1=hasta-1&p2=magha-3"
FOR_TWO = "/wedding-dates/for-two?one=rohini-2&two=hasta-1&city=pune"
PAGES = (
    "/star-match", MATCH, "/compare-matches", COMPARE, "/wedding-dates",
    "/wedding-dates/2027/hyderabad", "/wedding-dates/for-two", FOR_TWO,
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- The search -------------------------------------------------------------

def test_every_date_keeps_the_rules_of_the_day_and_of_both_people():
    people = (person_of_moon(ROHINI), person_of_moon(HASTA))
    found = wedding_days(DELHI, date(2027, 1, 1), 180, people)
    assert found
    for item in found:
        day = muhurta.read_day(DELHI, item.day)
        for piece in item.window.pieces:
            for person in people:
                judged = muhurta.judge("wedding", person, day, piece)
                assert not judged.closed and not judged.hours
                assert not judged.breaks


def test_two_people_never_get_a_date_that_one_of_them_does_not_have():
    one, two = person_of_moon(ROHINI), person_of_moon(HASTA)
    first = date(2027, 4, 1)
    alone = []
    for person in (one, two):
        days = wedding_days(DELHI, first, 90, (person,))
        alone.append({item.day for item in days})
    anybody = {item.day for item in wedding_days(DELHI, first, 90)}
    both = {item.day for item in wedding_days(DELHI, first, 90, (one, two))}
    assert both <= alone[0] & alone[1]
    assert alone[0] | alone[1] <= anybody
    # The order of the two makes no difference.
    turned = wedding_days(DELHI, first, 90, (two, one))
    assert both == {item.day for item in turned}


def test_one_person_gets_the_dates_of_the_muhurat_report():
    person = person_of_moon(ROHINI)
    first = date(2027, 2, 1)
    search = muhurta.find_dates("wedding", person, DELHI, first, 60)
    theirs = {result.day.day for result in search.days if result.windows}
    ours = {item.day for item in wedding_days(DELHI, first, 60, (person,))}
    assert ours == theirs


def test_the_lagna_that_stands_in_never_opens_or_closes_a_date():
    first = person_of_moon(ROHINI)
    for lagna in (0, 5, 9):
        other = muhurta.Person(first.star, first.moon_sign, lagna)
        for day in (date(2027, 1, 20), date(2027, 2, 21), date(2027, 5, 9)):
            one = wedding_window(DELHI, day, (first,))
            two = wedding_window(DELHI, day, (other,))
            assert (one is None) == (two is None)


def test_the_year_2027_in_delhi():
    """Fixed values. Of the 38 dates, 36 are also in the list of
    panchangbodh.com for New Delhi (87 dates), read on 24 December 2026:
    all but 16 April and 23 May. Our rules leave out more days."""
    months = wedding_year(DELHI, 2027)
    days = [[item.day.day for item in dates] for dates, _ in months]
    assert days == [
        [15, 20, 24, 27, 29], [11, 21, 22, 25, 26, 27, 28], [10, 14],
        [16, 18, 21, 23, 25, 26, 28], [8, 9, 13, 17, 20, 21, 22, 23],
        [10, 13, 19, 21, 27], [], [], [], [], [21], [2, 9, 13],
    ]
    assert months[8][1] == ("chaturmas", "sun_sign", "combust")
    assert months[9][1] == ("chaturmas", "sun_sign")
    assert month_reasons(DELHI, 2027, 5) == []


# --- Stars and scores -------------------------------------------------------

def test_all_108_star_padas_have_their_own_name():
    moons = moons_by_id()
    assert len(moons) == 108
    for name, moon in moons.items():
        assert star_id(moon) == name
        assert re.fullmatch(r"[a-z-]+-[1-4]", name)


def test_the_result_is_the_count_of_the_matching_engine(site):
    page = unescape(site.client.get(MATCH).text)
    match = match_moons(HASTA, ROHINI)
    assert f"{match.total:g} of 36 gunas" in page
    for koota in match.kootas:
        assert f"{koota.points:g} of {koota.most}</td>" in page
    good = sum(p.matches for p in poruthams_for(HASTA, ROHINI, BRIDE))
    assert f"The ten poruthams: {good} match" in page
    assert page.count('<li class="yes">') == good


@pytest.mark.parametrize("side", ["bride", "groom"])
def test_the_link_of_the_full_score_gives_the_same_total(site, side):
    page = unescape(site.score(side).text)
    total = re.search(r"([\d.]+) of 36 gunas", page)[1]
    link = re.search(r'class="long-link" href="([^"]+)"', page)[1]
    assert "wa.me" in page
    path = link.split("//", 1)[1].split("/", 1)[1]
    other = site.client.get("/" + path).text
    assert re.search(r"([\d.]+) of 36 gunas", other)[1] == total
    # No birth detail is in the link.
    for details in (BIRTH, PARTNER):
        assert details["year"] not in path and details["place"] not in path


def test_proposals_come_with_the_most_points_first(site):
    page = unescape(site.client.get(
        COMPARE + "&p4=revati-4&p5=ashwini-1"
    ).text)
    scores = [float(x) for x in re.findall(r'"score">([\d.]+)<', page)]
    assert len(scores) == 4
    assert scores == sorted(scores, reverse=True)
    # Each row leads to its own full result with the same total.
    links = re.findall(r'href="(/star-match\?groom=[^"]+)"', page)
    assert len(links) == 4
    for link, score in zip(links, scores):
        assert "groom=rohini-2" in link
        assert f"{score:g} of 36 gunas" in site.client.get(link).text


# --- Pages ------------------------------------------------------------------

def test_wording_of_every_page(site):
    for path in PAGES:
        answer = site.client.get(path)
        assert answer.status_code == 200, path
        check_wording(answer.text)


@pytest.mark.parametrize("path", [
    "/star-match?groom=rohini-2", "/star-match?groom=x&bride=<b>",
    "/compare-matches?side=groom&own=rohini-2&p1=hasta-1",
    "/compare-matches?own=rohini-2&p1=hasta-1&p2=magha-3",
    "/compare-matches?side=groom&own=rohini-2&p1=hasta-1&p2=no",
    "/wedding-dates/for-two?one=rohini-2",
])
def test_missing_or_wrong_stars_are_asked_for_again(site, path):
    answer = site.client.get(path)
    assert answer.status_code == 400
    assert "Please fix the marked fields" in answer.text
    assert "<b>" not in answer.text
    if "rohini-2" in path:
        assert 'value="rohini-2" selected' in answer.text


def test_a_link_from_the_kundli_fills_in_the_own_star(site):
    kundli = site.client.post("/kundli", data=BIRTH).location
    page = unescape(site.client.get(kundli).text)
    links = re.findall(r'href="(/[a-z/-]+\?star=[^"#]+)', page)
    assert len(links) == 3
    for link in links:
        answer = site.client.get(link)
        assert answer.status_code == 200
        star = link.split("=")[1]
        assert answer.text.count(f'value="{star}" selected') == 1
        assert "Please fix" not in answer.text


def test_a_child_gets_no_marriage_links(site):
    kundli = site.client.post("/kundli", data=BIRTH | {"year": "2015"})
    page = site.client.get(kundli.location).text
    assert "?star=" not in page


def test_nothing_is_saved(site):
    for path in PAGES:
        site.client.get(path)
    assert site.chart_count() == 0


def test_every_city_is_found_in_india():
    found = city_places(default_index())
    assert set(found) == set(CITIES)
    for place in found.values():
        assert place.zone == "Asia/Kolkata"


def test_two_dates_for_a_couple_are_free_and_the_report_has_all(site):
    page = unescape(site.client.get(FOR_TWO).text)
    count = int(re.search(r'<p class="result">(\d+) dates?</p>', page)[1])
    assert count > 2
    assert len(re.findall(r'<li><time datetime="', page)) == 2
    assert f"These are the next 2 of {count}." in page
    assert 'href="/?report=muhurta#birth"' in page
    check_wording(page)


def test_only_this_year_and_the_next_have_a_page(site):
    for path, code in (
        ("/wedding-dates/2026/pune", 200), ("/wedding-dates/2027/pune", 200),
        ("/wedding-dates/2025/pune", 404), ("/wedding-dates/2028/pune", 404),
        ("/wedding-dates/2027/atlantis", 404),
    ):
        assert site.client.get(path).status_code == code, path
    assert first_year(date(2026, 11, 1)) == 2026
    assert first_year(date(2026, 11, 2)) == 2027


def test_the_form_leads_to_the_page_of_the_city(site):
    answer = site.client.get("/wedding-dates?city=chennai&year=2027")
    assert answer.location == "/wedding-dates/2027/chennai"
    wrong = site.client.get("/wedding-dates?city=x&year=1900")
    assert wrong.location == "/wedding-dates/2027/delhi" or \
        wrong.location == "/wedding-dates/2026/delhi"


def test_search_engines_see_the_pages_but_not_the_results(database):
    site = Site(database, SITE_URL="https://vama.example/")
    sitemap = site.client.get("/sitemap.xml").text
    assert "https://vama.example/wedding-dates/2027/hyderabad<" in sitemap
    for path in ("/star-match", "/compare-matches", "/wedding-dates/for-two"):
        assert f"https://vama.example{path}<" in sitemap
        page = site.client.get(path).text
        assert f'rel="canonical" href="https://vama.example{path}"' in page
    for path in (MATCH, COMPARE, FOR_TWO):
        assert 'name="robots" content="noindex"' in site.client.get(path).text


def test_the_dates_of_a_year_may_be_kept_and_hold_nothing_private(site):
    answer = site.client.get("/wedding-dates/2027/pune")
    assert answer.headers["Cache-Control"] == "public, max-age=300"
    assert "csrf_token" not in answer.text
    assert "Set-Cookie" not in answer.headers
    assert "Daytime only." in answer.text


def test_dates_for_two_start_tomorrow_and_are_limited(database):
    now = datetime(2027, 4, 17, 20, tzinfo=timezone.utc)  # 18 April in India
    site = Site(
        database, NOW=lambda: now, RATE_LIMITS={"wedding_dates_two": 2},
    )
    page = site.client.get(FOR_TWO).text
    days = re.findall(r'datetime="([\d-]+)"', page)
    assert days and min(days) > "2027-04-18"
    site.client.get(FOR_TWO)
    assert site.client.get(FOR_TWO).status_code == 429


def test_without_sales_no_price_is_shown(database):
    site = Site(database, PAYMENT_MODE="off")
    for path in (MATCH, FOR_TWO, "/wedding-dates"):
        page = site.client.get(path).text
        assert "Reports cannot be bought at the moment." in page
        assert "₹" not in page

