"""One page about a match for both families (vama_web/family_page.py)."""

import random
import re
from html import unescape
from io import BytesIO
from types import SimpleNamespace

import pytest
from book_checks import NOW, details_for, random_charts
from pypdf import PdfReader
from test_free_tools import check_wording
from test_web_shop import Shop

from vama.matching import match_charts
from vama.reports import milan
from vama.reports.base import create_report
from vama.writer import SampleWriter
from vama_web.exports.family_page_file import HOW_TO_READ, family_page_pdf
from vama_web.family_page import (
    ALL_PARTS, REPORT_ID, has_family_page, known_names, page_facts,
)
from vama_web.payments import TestPayments

SITE = "https://unnay.example"
LONG = "Venkatanarasimharajuvaripeta Wwwwwwwwwww"


def words_of(data: bytes) -> str:
    """Takes a PDF of one page. Gives its words."""
    pages = PdfReader(BytesIO(data)).pages
    assert len(pages) == 1
    return " ".join(pages[0].extract_text().split())


def text_of(facts: dict) -> str:
    """Takes the facts of a page. Gives all of them as one text."""
    parts = [facts["total"], facts["line"], *facts["months"]]
    for row in (*facts["moons"], *facts["kootas"], *facts["checks"]):
        parts.extend(row)
    return "\n".join(parts)


@pytest.fixture(scope="module")
def pairs():
    """Gives 40 random couples: both charts, the buyer's side, the report.
    Half of the reports are the version for a relative."""
    made = []
    for number, chart in enumerate(random_charts(40)):
        details = details_for(milan.REPORT, number)
        if number % 2:
            details["answers"] = {"ordered_by": "family"}
        report = create_report(
            milan.REPORT, chart, NOW, SampleWriter(), details
        )
        made.append((chart, details["chart"], details["buyer_is"], report))
    assert {pair[2] for pair in made} == {"groom", "bride"}
    return made


def test_the_page_says_the_same_as_the_charts(pairs):
    for chart, partner, side, report in pairs:
        facts = page_facts(report, side)
        match = match_charts(chart, partner, side)
        assert facts["total"] == f"{match.total:g} of 36"
        points = [f"{koota.points:g} of {koota.most}"
                  for koota in match.kootas]
        assert [row[2] for row in facts["kootas"]] == points
        # The groom always stands first, whoever has bought the report.
        assert facts["moons"][0][0] == "Moon sign (rashi)"
        assert facts["moons"][1][1:] == [
            f"{match.groom.star_name}, pada {match.groom.pada}",
            f"{match.bride.star_name}, pada {match.bride.pada}",
        ]
        rules = facts["checks"][0][1].count(" rule: ")
        assert rules == len(match.set_aside)


def test_nobody_is_called_you(pairs):
    for _chart, _partner, side, report in pairs:
        facts = page_facts(report, side)
        text = text_of(facts)
        lowered = f" {text.lower()} "
        for word in (" you ", "your", "you:"):
            assert word not in lowered, text
        checks = dict(facts["checks"])
        assert list(checks) == [
            "Nadi and Bhakoot", "Mangal dosha", "Ten poruthams", "Papasamyam",
        ]
        for name in ("Mangal dosha", "Papasamyam"):
            assert checks[name].startswith("Groom's chart: "), checks[name]
            assert checks[name].count("Bride's chart: ") == 1
        assert 1 <= len(facts["months"]) <= 3


def test_everything_fits_on_one_page_also_with_long_names(pairs):
    for _chart, _partner, side, report in pairs:
        facts = page_facts(report, side)
        words = words_of(family_page_pdf(facts, (LONG, LONG), SITE))
        for part in (facts["total"], "Groom", "Bride", *facts["checks"][0]):
            assert part in words, part
        assert "unnay.example/guna-milan" in words


def test_parts_can_be_left_out(pairs):
    _chart, _partner, side, report = random.Random(1).choice(pairs)
    facts = page_facts(report, side, ())
    assert [name for name, _result in facts["checks"]] == ["Nadi and Bhakoot"]
    assert facts["months"] == []
    words = words_of(family_page_pdf(facts, ("", ""), ""))
    assert "Mangal" not in words and "months" not in words
    assert HOW_TO_READ in words


def test_the_wording_of_the_page(pairs):
    check_wording(HOW_TO_READ)
    for _chart, _partner, side, report in pairs[:5]:
        assert has_family_page(report)
        assert page_facts(report, side)["line"].endswith(".")


@pytest.fixture
def shop(database):
    """Gives the website with an empty database and test payments."""
    return Shop(database, TestPayments())


@pytest.fixture
def bought(shop):
    """Gives the address of an order with a finished matching report."""
    assert send(shop, shop.order(REPORT_ID)).status_code == 404  # not paid
    order = shop.paid_order(REPORT_ID)
    assert send(shop, order).status_code == 303  # not written yet
    shop.client.post(f"{order}/report")
    assert shop.saved(order).is_done
    return order


def send(shop, order: str, **typed):
    """Sends the form of the page. Gives the answer."""
    return shop.client.post(f"{order}/family-page.pdf", data=typed)


def test_a_buyer_makes_the_page(shop, bought):
    page = unescape(shop.page(bought))
    assert "One page for both families" in page
    assert page.count('name="show"') == len(ALL_PARTS)
    answer = send(shop, bought, groom="Ravi  Example", bride="D’Mello",
                  show=list(ALL_PARTS))
    assert answer.mimetype == "application/pdf"
    assert "no-store" in answer.headers["Cache-Control"]
    words = words_of(answer.data)
    for part in ("Ravi Example and D'Mello", "Mangal dosha", "Papasamyam",
                 "Good months for both charts"):
        assert part in words, part
    # Nothing about the birth of either person.
    for part in ("1993", "14 March", "Pune", "6:20"):
        assert part not in words, part
    small = words_of(send(shop, bought, show="months").data)
    assert "Good months" in small and "Mangal" not in small


def test_the_form_offers_the_name_on_the_order(shop, bought):
    """The buyer of the test is counted as the bride (ANSWERS)."""
    saved = shop.saved(bought)
    assert known_names(saved) == {"groom": "", "bride": ""}  # no name
    extras = dict(saved.extras)
    order = SimpleNamespace(name="Asha", extras=extras)
    assert known_names(order) == {"groom": "", "bride": "Asha"}
    extras["partner"] = extras["partner"] | {"buyer_is": "groom"}
    assert known_names(order) == {"groom": "Asha", "bride": ""}
    # A relative may have written their own name on the order.
    extras["answers"] = {"ordered_by": "family"}
    assert known_names(order) == {"groom": "", "bride": ""}
    assert known_names(SimpleNamespace(name="Asha", extras={})) == {
        "groom": "", "bride": "",
    }
    page = shop.page(bought)
    assert 'name="bride" maxlength="40" autocomplete="off" value=""' in page
    named = shop.order(REPORT_ID)
    shop.answer(named)
    checkout = shop.client.post(f"{named}/pay", data={"name": "D'Souza"})
    shop.client.post(checkout.location, data={"result": "paid"})
    assert "Payment received" in shop.page(named)
    shop.client.post(f"{named}/report")
    page = unescape(shop.page(named))
    fields = re.findall(r'<input id="family-[^>]*>', page)
    assert len(fields) == 2
    assert 'name="groom"' in fields[0] and 'value=""' in fields[0]
    assert 'name="bride"' in fields[1] and "value=\"D'Souza\"" in fields[1]


def test_names_that_cannot_be_printed_are_refused(shop, bought):
    answer = send(shop, bought, groom="रवि")
    assert answer.status_code == 400
    assert "English letters" in answer.get_data(as_text=True)


def test_other_reports_have_no_such_page(shop):
    order = shop.paid_order("spouse")
    shop.client.post(f"{order}/report")
    assert "family-page" not in shop.page(order)
    assert send(shop, order).status_code == 303
    assert shop.client.post(
        "/order/unknown/family-page.pdf").status_code == 404


def test_the_sample_has_the_page_too(shop):
    page = shop.page("/sample-report/milan")
    assert "/sample-report/milan/family-page.pdf" in page
    assert "family-page.pdf" not in shop.page("/sample-report/spouse")
    answer = shop.client.get("/sample-report/milan/family-page.pdf")
    assert "Kundli matching on one page" in words_of(answer.data)
