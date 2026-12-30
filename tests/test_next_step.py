"""A free answer comes first and names no price. One offer of the paid report
follows, marked as optional (go_further in _free_tools.html). Also the button
that sends the free check to a friend."""

import re
from html import unescape
from urllib.parse import unquote

import pytest
from test_free_tools import BIRTH, CHILD, Site
from test_love_match import answer as love_answer

from vama.reports import find_report
from vama_web.bundle import rupees_text

# A note on the method may name the report whose rules the answer follows.
SELLING = re.compile(r'<p class="hint">.*?</p>', re.S)
# Each free answer for one person, with the report it leads to.
ANSWERS = {
    "/when-will-i-marry": "spouse", "/marriage-delay": "spouse",
    "/future-spouse": "spouse", "/upapada-lagna": "spouse",
    "/marriage-in-sade-sati": "spouse",
    "/mangal-dosha": "milan", "/love-or-arranged": "love",
    "/when-will-i-find-love": "love", "/will-my-parents-agree": "love",
    "/when-will-i-get-a-job": "career", "/government-job": "career",
    "/exam-timing": "career",
    "/which-career": "career", "/job-or-business": "business",
    "/money-style": "wealth", "/life-abroad": "places",
    "/raj-yoga": "yogas", "/kaal-sarp": "karmic", "/pitra-dosh": "yogas",
    "/mahadasha": "year", "/varshphal": "year", "/rashi-nakshatra": "year",
    "/horoscope-by-date-of-birth": "year",
}


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def check_line(page: str, report_id: str) -> None:
    """Takes an answer and its report. Checks that the answer has no price
    and that one marked offer comes after it."""
    report = find_report(report_id)
    price = rupees_text(report.price)
    page = unescape(page)
    main = page.split("<main")[1].split("</main>")[0]
    answer, rest = main.split("</article>", 1)
    assert "₹" not in answer and report.title not in SELLING.sub("", answer)
    assert "#further-title" not in answer
    assert page.count('id="further-title"') == 1
    offer = rest[:rest.index("</section>\n<section")]
    assert offer.index("Optional, paid") < offer.index("₹")
    assert "You have your free answer above." in offer
    assert f"Get the {report.title}, {price}</button>" in offer
    assert f'name="report" value="{report_id}"' in offer
    # The free kundli stands apart, so nobody takes it for a paid part.
    assert "₹" not in rest.replace(offer, "")
    assert "free kundli</button>" not in offer


@pytest.mark.parametrize("path, report_id", ANSWERS.items())
def test_the_answer_is_free_and_one_offer_follows(site, path, report_id):
    check_line(site.client.post(path, data=BIRTH).text, report_id)


@pytest.mark.parametrize("path", [*ANSWERS, "/numerology", "/guna-milan",
                                  "/love-compatibility",
                                  "/kundli-not-matching"])
def test_no_price_stands_above_the_button_of_a_form(site, path):
    page = site.client.get(path).text
    form = page.split('<form class="sheet narrow birth')[1]
    above, below = form.split('<button class="button" type="submit">', 1)
    assert "₹" not in above and "Report" not in above
    if "₹" in below.split("</form>")[0]:
        assert "Optional, paid:" in below and "free-here" in above


def test_the_answers_for_two_people_too(site):
    check_line(site.score().text, "milan")
    check_line(love_answer(site).text, "harmony")


def test_nobody_is_led_to_a_report_that_cannot_be_bought(database):
    closed = Site(database, PAYMENT_MODE="", PAYMENTS=None)
    for path in ANSWERS:
        page = closed.client.post(path, data=BIRTH).text
        assert "further-title" in page, path
        assert "Optional, paid" not in page and "₹" not in page, path


def test_a_friend_gets_the_check_and_nothing_of_the_visitor(database):
    site = Site(database, SITE_URL="https://vama.example/")
    for path in ANSWERS:
        page = unescape(site.client.post(path, data=BIRTH).text)
        links = [unquote(link) for link in
                 re.findall(r'href="https://wa\.me/\?text=([^"]+)"', page)]
        assert len(links) == 1, path
        if path == "/rashi-nakshatra":
            continue  # it sends its result, and says so
        assert "Does a friend ask the same?" in page
        assert links[0].endswith(
            f" Free, without an account: https://vama.example{path}"
        )
        assert not re.search(r"\d{4}|Hyderabad", links[0]), path


def test_a_child_gets_no_offer(site):
    """Rashi and nakshatra are for every age, the report is not."""
    page = site.client.post("/rashi-nakshatra", data=BIRTH | CHILD).text
    assert "Your rashi, nakshatra and lagna" in page
    assert "Optional, paid" not in page
