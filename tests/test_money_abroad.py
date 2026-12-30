"""The free checks "How will I earn best?" and "Will I settle abroad?"."""

import re
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording
from test_work_checks import OF_BIRTH, charts, made_chart

from vama.reports import find_report
from vama.reports.places import OF_FIVE_SIGNS, first_lasting
from vama.reports.wealth import NOT_ADVICE
from vama_web.money_abroad import (
    cities_text, dhana_headline, life_abroad_facts, money_facts, when_text,
)

MONEY = "/money-style"
ABROAD = "/life-abroad"
PAGES = (MONEY, ABROAD)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- Money -------------------------------------------------------------------

@pytest.mark.parametrize("chart", charts(10))
def test_the_money_page_says_what_the_report_says(chart):
    facts = find_report("wealth").calculate(chart, NOW)
    answer = money_facts(chart, NOW)
    assert answer["style"].lower() == facts["style"]["name"].lower()
    assert answer["style"].startswith("The ")
    best = facts["styles"][0]
    assert best["name"].lower() in answer["ways"].lower()
    assert len(answer["dhana"]) == len(facts["yogas"])
    for how in answer["dhana"]:
        assert how[0].isupper() and how.endswith(".")
    assert "strongest half-year begins at age" in answer["sentence"]


def test_the_dhana_heading_counts():
    assert dhana_headline(0).startswith("No Dhana yoga")
    assert dhana_headline(1) == "One Dhana yoga"
    assert dhana_headline(3) == "3 Dhana yogas"


def test_the_money_page_keeps_dates_and_is_no_advice(site):
    page = unescape(site.client.post(MONEY, data=BIRTH).text)
    check_wording(page)
    assert NOT_ADVICE in page
    assert NOT_ADVICE in unescape(site.client.get(MONEY).text)
    report = find_report("wealth")
    text = report.build_text(report.calculate(OF_BIRTH, NOW))
    assert text["highlight"]["big"] not in page
    assert 'name="report" value="wealth"' in page


# --- Life abroad -------------------------------------------------------------

@pytest.mark.parametrize("number", range(10))
def test_the_signs_are_those_of_the_report(number):
    chart = made_chart(number)
    abroad = find_report("places").calculate(chart, NOW)["abroad"]
    answer = life_abroad_facts(chart, NOW)
    assert answer["count"] == abroad["count"]
    assert answer["headline"] == OF_FIVE_SIGNS[abroad["count"]]
    assert sum(row["found"] for row in answer["rows"]) == abroad["count"]
    for row, sentence in zip(answer["rows"], abroad["signs"].values()):
        assert row["found"] == bool(sentence)
    # One reason stands on the free page; the report has the others.
    reasons = [row for row in answer["rows"] if row["text"]]
    assert len(reasons) == 1
    text = reasons[0]["text"]
    assert text.endswith(".") and text[0].isupper()
    if answer["count"]:
        first = next(part for part in abroad["signs"].values() if part)
        assert reasons[0]["found"] and text == f"{first}."
    assert answer["reading"][0].isupper()


def test_the_cities_are_counted_as_in_the_report():
    chart = made_chart(3)
    hubs = find_report("places").calculate(chart, NOW)["hubs"]
    near = sum(item["helpful"].km <= 1100 for item in hubs)
    assert cities_text(chart).startswith(f"{near} of the {len(hubs)} cities")
    assert cities_text(chart).endswith("within 1,100 km.")


def test_the_page_names_no_city_and_promises_nothing(site):
    page = unescape(site.client.post(ABROAD, data=BIRTH).text)
    check_wording(page)
    article = page.split('<article')[1].split("</article>")[0]
    for city in ("Dubai", "London", "Toronto", "Singapore"):
        assert city not in article
    assert "This is a tendency and not a promise." in article
    assert "We give no advice on visas, jobs or a move." in article
    assert 'name="report" value="places"' in page


# --- Both pages --------------------------------------------------------------

@pytest.mark.parametrize("path", PAGES)
def test_a_child_or_a_wrong_form_gets_no_answer(site, path):
    for data in (CHILD, BIRTH | {"year": "1930"}):
        answer = site.client.post(path, data=data)
        assert answer.status_code == 400
        assert "This check is for ages 18 to 90." in answer.text
        assert 'class="window"' not in answer.text
    empty = site.client.post(path, data={})
    assert empty.status_code == 400
    assert 'content="noindex"' in empty.text
    assert site.client.post(path, data=BIRTH).status_code == 200
    assert site.chart_count() == 0


@pytest.mark.parametrize("path", PAGES)
def test_the_form_is_a_page_for_search_engines(site, path):
    page = site.client.get(path).text
    check_wording(page)
    assert 'content="noindex"' not in page and '"WebApplication"' in page
    assert f"{path}</loc>" in site.client.get("/sitemap.xml").text
    assert f'href="{path}"' in site.client.get("/free-tools").text


def test_no_price_without_sales(database):
    without = Site(database, PAYMENT_MODE="off")
    for path in PAGES:
        assert "₹" not in without.client.post(path, data=BIRTH).text


def test_the_free_page_says_when_life_abroad_comes_up():
    """It is the period that the report names first, and only its year."""
    seen = set()
    for chart in charts(40):
        rows = find_report("places").calculate(chart, NOW)["abroad_periods"]
        when, why = when_text(chart, NOW)
        text = f"{when} {why}"
        assert not re.search(r"\d{1,2} [A-Z][a-z]+ 20\d\d", text)
        if not rows:
            assert "next five years" in when
            seen.add("none")
            continue
        both = [row for row in rows if row["both"]]
        row = first_lasting(both or rows)
        assert f"{row['maha']}-{row['antar']}" in why
        assert when == ("It comes up now." if row["open"] else
                        f"It comes up next in {row['start'][-4:]}.")
        seen.add("now" if row["open"] else "later")
    assert {"now", "later"} <= seen
