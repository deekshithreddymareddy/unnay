"""Tests for the free love compatibility check (vama_web/love_match.py)."""

import re
from html import unescape

import pytest
from flask import render_template

from test_free_tools import (
    BIRTH, CHILD, NOW, PARTNER, Site, chart_of, check_wording, fields_to,
)
from vama.matching import BRIDE, GROOM
from vama.reports import find_report
from vama.reports.harmony_words import AGREEMENT, FRICTION
from vama_web.love_match import LOVE_MATCH, love_match_facts, share_text

START = "/love-compatibility"
SECOND = START + "/second-person"
ANSWER = START + "/answer"


@pytest.fixture
def site(tmp_path):
    """Gives the site with a new database."""
    return Site(tmp_path / "orders.db")


def second_step(site, **changes):
    """Sends the first person. Gives the page with the second step."""
    data = BIRTH | {"buyer_is": "bride"} | changes
    return site.client.post(SECOND, data=data)


def answer(site, permission="yes", **changes):
    """Goes through both steps. Gives the page with the answer."""
    data = fields_to(second_step(site).text, ANSWER)
    data |= PARTNER | changes
    if permission:
        data["permission"] = permission
    return site.client.post(ANSWER, data=data)


def test_the_first_step_asks_for_the_visitor_and_gives_no_percentage(site):
    page = site.client.get(START).text
    assert "Your birth details" in page
    assert "Why there is no percentage" in page
    assert f"{len(AGREEMENT)} possible points of agreement" in page
    assert f"{len(FRICTION)} possible points of friction" in page
    assert 'href="/guna-milan"' in page
    check_wording(page)


def test_the_second_step_speaks_of_the_partner(site):
    page = second_step(site).text
    assert "Step 2 of 2: your partner." in page
    assert "Change my details" in page
    assert "Counted as the groom" in page
    assert "Compare our charts" in page
    check_wording(page)


def test_the_answer_shows_the_heaviest_points_of_the_report(site):
    page = answer(site)
    assert page.status_code == 200
    words = unescape(page.text)
    report = find_report("harmony")
    facts = report.calculate(
        chart_of(BIRTH), NOW, {"chart": chart_of(PARTNER), "buyer_is": BRIDE}
    )
    for point in (facts["agreements"][0], facts["frictions"][0]):
        assert f'<p class="result">{point["title"]}</p>' in words
    for part in ("daily", "fact", "talk"):
        assert facts["agreements"][0][part] in words
        # The friction point is only named. The rest is in the report.
        assert facts["frictions"][0][part] not in words
    # The other points are only in the report.
    for point in facts["agreements"][1:] + facts["frictions"][1:]:
        assert point["title"] not in words
    assert report.title in words
    check_wording(page.text)


def test_the_two_people_can_change_places():
    first, second = chart_of(BIRTH), chart_of(PARTNER)
    one = love_match_facts(first, second, BRIDE, NOW)
    other = love_match_facts(second, first, GROOM, NOW)
    for name in ("fit", "rub"):
        assert one[name]["title"] == other[name]["title"]
        assert one[name]["weight"] == other[name]["weight"]
    assert one["lines"] == other["lines"]


def test_a_pair_without_a_point_gets_calm_words(site):
    facts = love_match_facts(
        chart_of(BIRTH), chart_of(PARTNER), BRIDE, NOW
    ) | {"fit": None, "rub": None, "fit_count": 0, "rub_count": 0}
    with site.app.test_request_context(ANSWER):
        page = render_template(
            "love_match_answer.html", facts=facts, first=BIRTH,
            second=PARTNER, side=BRIDE, report=find_report("harmony"),
            whatsapp="https://wa.me/",
        )
    assert "grows from shared habits" in page
    assert "Quarrels then tend to come from the season of life" in page
    assert 'class="result"' not in page
    check_wording(page)
    text = share_text(facts, "https://vama.example/love-compatibility")
    assert text == (
        "Our two birth charts, side by side. Free check: "
        "https://vama.example/love-compatibility"
    )


def test_the_message_holds_no_birth_detail(site):
    page = answer(site).text
    link = unescape(re.search(r'href="(https://wa\.me[^"]+)"', page)[1])
    assert "love-compatibility" in link
    for detail in ("1995", "1993", "June", "March"):
        assert detail not in link


def test_errors_and_missing_permission_are_said(site):
    page = answer(site, permission="")
    assert page.status_code == 400
    assert "if the person agrees" in page.text
    page = second_step(site, buyer_is="")
    assert page.status_code == 400
    assert "Choose one of the two." in page.text
    page = answer(site, **{"year": CHILD["year"]})
    assert page.status_code == 400
    assert LOVE_MATCH.too_young in page.text


def test_nothing_is_saved_and_the_button_opens_the_order(site):
    page = answer(site).text
    assert site.chart_count() == 0
    fields = fields_to(page, "/order/from-tool")
    assert fields["report"] == "harmony"
    order = site.client.post(
        "/order/from-tool", data=fields | {"permission": "yes"}
    )
    assert order.status_code == 303
    shown = site.client.get(order.location).text
    assert "Couple Compatibility Report" in shown
