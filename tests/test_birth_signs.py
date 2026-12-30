"""The free page with rashi, nakshatra and lagna by date of birth."""

from datetime import datetime
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording

from vama import calculate_chart
from vama.baby_name import name_sounds
from vama.constants import NAKSHATRAS
from vama_web.birth_signs import birth_signs_of, star_rows

PAGE = "/rashi-nakshatra"


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def chart_of(number):
    """Takes a number. Gives a made-up chart."""
    return calculate_chart(
        datetime(1972 + number * 5 % 30, 1 + number % 12, 1 + number * 3 % 28,
                 number * 7 % 24, number * 13 % 60),
        26.85, 80.95, tz="Asia/Kolkata",
    )


@pytest.mark.parametrize("number", range(12))
def test_the_words_are_those_of_the_chart(number):
    chart = chart_of(number)
    answer = birth_signs_of(chart, NOW)
    moon = chart.planets["Moon"].point
    assert (answer["rashi"], answer["star"], answer["pada"]) == (
        moon.rashi, moon.nakshatra, moon.pada
    )
    assert answer["lagna"] == chart.lagna.point.rashi
    assert answer["sound"] == name_sounds(chart).own
    names = [row["name"] for row in answer["hours"]]
    assert names == ["Lagna", "Moon sign", "Birth star"]


def test_the_table_has_the_27_stars():
    """Three known rows: the star of two signs, and the lords in turn."""
    rows = star_rows()
    assert [row["name"] for row in rows] == list(NAKSHATRAS)
    by_name = {row["name"]: row for row in rows}
    assert by_name["Ashwini"]["lord"] == "Ketu"
    assert by_name["Krittika"]["rashis"] == "Mesha and Vrishabha"
    assert by_name["Rohini"]["lord"] == "Moon"
    assert by_name["Revati"] == {
        "name": "Revati", "slug": "revati-nakshatra", "lord": "Mercury",
        "rashis": "Meena",
    }


def test_the_answer_agrees_with_the_kundli_page(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert site.chart_count() == 0
    kundli = site.client.post("/kundli", data=BIRTH).location
    whole = unescape(site.client.get(kundli.split("#")[0]).text)
    chart = calculate_chart(
        datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata"
    )
    answer = birth_signs_of(chart, NOW)
    for text in (answer["dasha"], answer["sade_sati"], answer["time_answer"]):
        assert text in page and text in whole
    assert 'name="report" value="year"' in page


def test_the_message_holds_no_birth_details(site):
    page = site.client.post(PAGE, data=BIRTH).text
    message = page.split("https://wa.me/?text=")[1].split('"')[0]
    assert "1995" not in message and "Hyderabad" not in message
    assert "Nakshatra" in message


def test_a_child_gets_the_words_but_no_report(site):
    answer = site.client.post(PAGE, data=CHILD)
    assert answer.status_code == 200
    check_wording(answer.text)
    assert 'class="window"' in answer.text
    assert "Want the whole picture?" not in answer.text
    assert "Sade Sati ends" not in answer.text
    assert "mahadasha until" not in answer.text
    assert "₹" not in answer.text
    assert site.chart_count() == 0


def test_a_wrong_form_gets_no_answer(site):
    empty = site.client.post(PAGE, data={})
    assert empty.status_code == 400
    assert 'content="noindex"' in empty.text


def test_the_form_is_a_page_for_search_engines(site):
    page = site.client.get(PAGE).text
    check_wording(page)
    assert 'content="noindex"' not in page and '"WebApplication"' in page
    assert f"{PAGE}</loc>" in site.client.get("/sitemap.xml").text
    for path in ("/free-tools", "/rashi-by-name", "/rashi-by-name?sound=ra"):
        assert f'href="{PAGE}"' in site.client.get(path).text
