"""The page about Papasamyam and Dasa Sandhi (vama_web/papa_page.py). The two
counts themselves are tested in tests/test_south_checks.py."""

from html import unescape

import pytest
from test_free_tools import Site, check_wording

PAGE = "/papasamyam"


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def test_the_page_explains_both_checks(site):
    page = site.client.get(PAGE)
    text = unescape(page.text)
    assert page.status_code == 200
    for words in ("What is Papasamyam?", "What is Dasa Sandhi?",
                  "We found no old book with a table of these points",
                  "We know no old verse for this rule"):
        assert words in text
    assert 'href="/star-match"' in page.text
    assert 'content="noindex"' not in page.text
    check_wording(page.text)


def test_the_result_is_in_the_matching_report(site):
    """The page asks for no birth details and leads to the report."""
    page = site.client.get(PAGE).text
    main = page.split("<main")[1].split("</main")[0]
    assert "<form" not in main
    assert 'href="/?report=milan#birth"' in main
    assert 'href="/sample-report/milan"' in main
    for path in ("/papasamyam/second-person", "/papasamyam/answer"):
        assert site.client.post(path, data={}).status_code == 404


def test_no_price_without_sales(database):
    page = Site(database, PAYMENT_MODE="off").client.get(PAGE).text
    assert "₹" not in page
