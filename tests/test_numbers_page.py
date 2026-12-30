"""The free numerology page."""

from datetime import date
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama.numbers import personal_year
from vama_web.numbers_page import (
    ADULTS, letter_rows, number_facts, number_rows,
)

PATH = "/numerology"
FORM = {"day": "27", "month": "6", "year": "1995"}
TODAY = date(2026, 7, 1)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def test_the_sums_are_those_of_the_book():
    facts = number_facts(date(1995, 6, 27), TODAY)
    assert facts["birth"] == 9 and facts["birth_sum"] == "27, then 2 + 7 = 9"
    assert facts["destiny"] == 3
    assert facts["destiny_sum"] == "39, then 3 + 9 = 12, then 1 + 2 = 3"
    # The personal year of the report, by its number only.
    year = personal_year(date(1995, 6, 27), 2026)
    assert f"Your personal year 2026 has the number {year}." in " ".join(
        facts["lines"])


def test_every_result_has_its_words():
    assert [row["number"] for row in number_rows()] == list(range(1, 10))
    letters = "".join(row["letters"] for row in letter_rows())
    assert len(set(letters) - set(", ")) == 26
    for day in range(1, 32):
        facts = number_facts(date(1990, 1, day), TODAY)
        assert facts["birth_text"] and facts["friends"].endswith(".")


def test_the_page_shows_the_numbers_and_saves_nothing(site):
    page = unescape(site.client.post(PATH, data=FORM).text)
    check_wording(page)
    for words in ("9, the number of Mars", "bhagyank: 3.",
                  "The number of your name, and whether it goes with a 9."):
        assert words in page
    assert "We make no such claim." in page
    assert 'href="/?report=numerology#birth"' in page
    assert site.chart_count() == 0


def test_the_page_asks_for_the_date_only(site):
    """The name and the phone are counted in the report."""
    page = site.client.get(PATH).text
    form = page.split('class="sheet narrow birth')[1].split("</form>")[0]
    assert 'name="name"' not in form and 'name="phone"' not in form


@pytest.mark.parametrize("changes, words", [
    ({"year": "2015"}, ADULTS),
    ({"day": "31", "month": "2"}, "That date does not exist."),
    ({"day": ""}, "Enter the day, month and year of birth."),
])
def test_a_wrong_form_says_what_is_wrong(site, changes, words):
    answer = site.client.post(PATH, data=FORM | changes)
    page = unescape(answer.text)
    assert answer.status_code == 400
    assert words in page and 'aria-invalid="true"' in page
    assert 'content="noindex"' in page
    assert 'class="window"' not in page


def test_the_form_is_a_page_for_search_engines(site):
    page = site.client.get(PATH).text
    check_wording(page)
    assert 'content="noindex"' not in page and '"WebApplication"' in page
    assert f"{PATH}</loc>" in site.client.get("/sitemap.xml").text
    assert f'href="{PATH}"' in site.client.get("/free-tools").text


def test_no_price_without_sales(database):
    without = Site(database, PAYMENT_MODE="off")
    page = without.client.post(PATH, data=FORM).text
    assert "₹" not in page and "Get the Numerology Report" not in page
