"""The Upapada lagna: the rule, the section of the Marriage Timing Report and
the free page."""

import re
from collections import Counter
from datetime import datetime, timedelta
from html import unescape
from random import Random

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording
from test_future_spouse import charts

from vama.chart import calculate_chart
from vama.chart_rules import good_planets
from vama.constants import SIGN_LORDS
from vama.planet_rules import count_houses, dignity
from vama.reports import find_report
from vama.reports.spouse_upapada import (
    MARRIAGE_TONES, OWN_PLACES, SHARES, SIX_HOUSES, sign_name, upapada_facts,
)
from vama.upapada import find_upapada, pada_sign, read_sign

PAGE = "/upapada-lagna"
ARIES, TAURUS, GEMINI, CANCER, LEO, VIRGO = range(6)
# What the old chapter threatens with, and what no page of ours says.
HARSH_WORDS = re.compile(
    r"\bdeath|\bdies?\b|\bill\b|illness|disease|widow|divorce|separat|"
    r"\bcurse|remed|barren|bleed", re.I,
)
# What a chart cannot know about a person.
NEVER = re.compile(
    r"\brich\b|\bpoor\b|beaut|handsome|complexion|\bcaste\b|\bhis\b|\bher\b|"
    r"\bhusband\b|\bwife\b", re.I,
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- The rule ----------------------------------------------------------------

@pytest.mark.parametrize("house, lord, pada, moved", [
    (TAURUS, CANCER, VIRGO, False),  # an example of vedicmarga.com
    (TAURUS, LEO, LEO, True),  # the count ends in the 7th sign (29.5)
    (TAURUS, TAURUS, 10, True),  # the lord at home: the 10th sign
    (TAURUS, 7, 10, True),  # the lord in the 7th sign: the 10th sign (29.5)
    (ARIES, GEMINI, LEO, False),
    (ARIES, 11, 10, False),  # the 12th sign, and the 12th again
])
def test_the_count_of_the_old_book(house, lord, pada, moved):
    assert pada_sign(house, lord) == (pada, moved)


def test_a_pada_never_falls_in_its_own_house_or_the_seventh():
    """29.4. All ways of counting, 12 houses and 12 places of the lord."""
    for house in range(12):
        ends = {count_houses(house, pada_sign(house, lord)[0])
                for lord in range(12)}
        assert ends == {3, 4, 5, 9, 10, 11}


@pytest.mark.parametrize("chart", charts(40))
def test_the_facts_fit_the_chart(chart):
    found = find_upapada(chart)
    assert SIGN_LORDS[found.twelfth] == found.twelfth_lord
    assert found.house in (2, 3, 4, 8, 9, 10)  # what SIX_HOUSES says
    assert f"{found.house}" in SIX_HOUSES
    facts = upapada_facts(chart)
    assert facts["count_text"].count(sign_name(found.sign)) >= 1
    assert facts["moved"] == ("allows no Upapada" in facts["count_text"])
    own, after = (read_sign(chart, sign % 12)
                  for sign in (found.sign, found.sign + 1))
    good = good_planets(chart)
    for reading, text in ((own, facts["friend_text"]),
                          (after, facts["next_text"])):
        assert not set(reading.inside) & set(reading.looks)
        assert set(reading.good_inside) == set(reading.inside) & set(good)
        assert set(reading.good_looks) == set(reading.looks) & set(good)
        for name in reading.good_inside + reading.good_looks:
            assert name in text
    text = " ".join([facts["count_text"], facts["friend_text"],
                     facts["next_text"], facts["lord_text"]])
    assert not HARSH_WORDS.search(text) and "  " not in text
    for sentence in re.split(r"(?<=\.) ", text):
        assert sentence[0].isupper() or sentence[0].isdigit(), sentence


def test_the_shares_are_counted_again():
    """The texts give numbers from 16,000 charts. 2,000 others come close."""
    counted, random, count = Counter(), Random(77), 2000
    for _ in range(count):
        born = datetime(1950, 1, 1) + timedelta(
            minutes=random.randrange(58 * 365 * 1440)
        )
        chart = calculate_chart(
            born, random.uniform(9, 31), random.uniform(70, 92),
            tz="Asia/Kolkata",
        )
        sign = find_upapada(chart).sign
        own, after = read_sign(chart, sign), read_sign(chart, (sign + 1) % 12)
        place = chart.planets[own.lord].point
        level = dignity(own.lord, place.sign_index, place.longitude % 30)
        counted["friend"] += own.is_helped
        counted["next"] += after.is_helped
        counted["lord"] += level in OWN_PLACES
        counted["harsh"] += bool(after.harsh_inside)
    for name, share in SHARES.items():
        assert abs(100 * counted[name] / count - share) < 4, name


# --- The report --------------------------------------------------------------

def test_the_report_and_the_page_say_the_same():
    chart = charts(1)[0]
    report = find_report("spouse")
    facts = report.calculate(chart, NOW)
    part = next(one for one in report.build_text(facts)["sections"]
                if one["id"] == "upapada")
    own = upapada_facts(chart)
    text = " ".join(part["paragraphs"])
    for name in ("count_text", "friend_text", "next_text", "lord_text"):
        assert own[name] in text
    assert "adds no points" in text and not part["rewrite"]
    for line in part["when"]:
        assert own["lord"] in line


def test_no_word_judges_a_person():
    assert len(MARRIAGE_TONES) == 12
    texts = [text for tone in MARRIAGE_TONES for text in tone]
    assert len(set(texts)) == 24
    for text in texts:
        assert not NEVER.search(text) and not HARSH_WORDS.search(text), text


# --- The page ----------------------------------------------------------------

def test_the_answer_leads_to_the_marriage_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert "It is your " in page and "How it was counted" in page
    assert "stays the same for a birth from" in page
    facts = upapada_facts(calculate_chart(
        datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata"
    ))
    for name in ("friend_text", "next_text", "lord_text"):
        assert facts[name] not in page  # only in the report
    assert 'name="report" value="spouse"' in page
    assert 'name="answer" value="upapada_answer"' in page
    assert site.chart_count() == 0


def test_a_child_or_a_wrong_form_gets_no_answer(site):
    answer = site.client.post(PAGE, data=CHILD)
    assert answer.status_code == 400 and 'class="window"' not in answer.text
    empty = site.client.post(PAGE, data={})
    assert empty.status_code == 400 and 'content="noindex"' in empty.text


def test_the_form_is_a_page_for_search_engines(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    assert 'content="noindex"' not in page and '"WebApplication"' in page
    assert not HARSH_WORDS.search(page.split("<main")[1].split("</main")[0])
    assert f"{SHARES['harsh']} of 100 charts have the Sun" in page
    assert f"{PAGE}</loc>" in site.client.get("/sitemap.xml").text
    for path in ("/free-tools", "/future-spouse"):
        assert f'href="{PAGE}"' in site.client.get(path).text


def test_no_price_without_sales(database):
    without = Site(database, PAYMENT_MODE="off")
    assert "₹" not in without.client.post(PAGE, data=BIRTH).text
