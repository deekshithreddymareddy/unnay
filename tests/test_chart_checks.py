"""The free Raj Yoga and Kaal Sarp checks."""

from html import unescape

import pytest
from made_up_charts import simple_chart
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording
from test_kala_sarpa import INSIDE, NODES
from test_work_checks import OF_BIRTH, charts, made_chart

from vama.kala_sarpa import (
    CLOSE, NOT_PRESENT, PRESENT, TYPE_NAMES, answer_kala_sarpa,
)
from vama.reports import find_report
from vama.reports.yoga_facts import count_raja
from vama_web.chart_checks import (
    HEADLINES, kaal_sarp_facts, raja_facts, raja_headline, type_rows,
)
from vama_web.kundli_view import chart_yogas_view

RAJA = "/raj-yoga"
SARPA = "/kaal-sarp"
PAGES = (RAJA, SARPA)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- Raj Yoga ----------------------------------------------------------------

@pytest.mark.parametrize("chart", charts(12))
def test_the_raja_yogas_are_those_of_the_report(chart):
    facts = find_report("yogas").calculate(chart, NOW)
    counts = count_raja(facts["yogas"])
    answer = raja_facts(chart)
    assert len(answer["rows"]) == sum(counts.values())
    assert answer["headline"] == raja_headline(sum(counts.values()))
    forms = [row["form"] for row in answer["rows"]]
    assert forms == (
        ["Full form"] * counts["raja"]
        + ["Weaker form"] * counts["raja_weaker"]
    )
    assert answer["has_weaker"] == (counts["raja_weaker"] > 0)
    for row in answer["rows"]:
        assert row["how"][0].isupper() and row["how"].endswith(".")
        assert "Sun rules" not in row["how"].replace("he Sun rules", "")
    # Together with the other names, it is the list of the kundli page.
    others = sum(item["count"] for item in answer["others"])
    assert others + len(answer["rows"]) == chart_yogas_view(chart)["count"]


@pytest.mark.parametrize("chart", charts(12))
def test_the_yogakaraka_is_the_one_of_the_report(chart):
    facts = find_report("yogas").calculate(chart, NOW)
    karaka = raja_facts(chart)["karaka"]
    if facts["karaka"] is None:
        assert karaka is None
        return
    assert karaka["planet"] == facts["karaka"]["planets"][0]
    assert karaka["lagna"] == facts["book"]["lagna_sign"]
    assert karaka["how"].startswith(f"{karaka['planet']} rules the ")


# Births at the place and day of BIRTH: Capricorn rises with no Raja yoga,
# Libra with one, and Pisces has neither a Raja yoga nor a Yogakaraka.
KARAKA_ONLY = BIRTH | {"hour": "10", "ampm": "PM"}
KARAKA_AND_RAJA = BIRTH | {"hour": "3", "ampm": "PM"}
NEITHER = BIRTH | {"hour": "1", "ampm": "AM"}


def test_the_page_names_the_yogakaraka_outside_the_count(site):
    """About one visitor in six read "No Raja yoga" and not a word about the
    Yogakaraka planet of their rising sign, which does alone what two
    planets do in a Raja yoga (Parashara 34.13) and which the Yogas Report
    explains. The page names it now and says why it is not counted (30
    December 2026)."""
    means = '"No Raja yoga" above means that no two planets'
    only = unescape(site.client.post(RAJA, data=KARAKA_ONLY).text)
    check_wording(only)
    assert '<p class="result">No Raja yoga</p>' in only
    assert "Your Yogakaraka planet: Venus" in only
    assert "Venus rules the 10th and the 5th house." in only
    assert "Every Capricorn lagna has it, so we do not count it" in only
    assert means in only
    both = unescape(site.client.post(RAJA, data=KARAKA_AND_RAJA).text)
    check_wording(both)
    assert "Yes, one Raja yoga" in both
    assert "Your Yogakaraka planet: Saturn" in both
    assert "Every Libra lagna has it" in both
    assert means not in both
    neither = unescape(site.client.post(RAJA, data=NEITHER).text)
    assert '<p class="result">No Raja yoga</p>' in neither
    assert "Yogakaraka" not in neither


def test_the_headline_counts():
    assert raja_headline(0) == "No Raja yoga"
    assert raja_headline(1) == "Yes, one Raja yoga"
    assert raja_headline(4) == "Yes, 4 Raja yogas"


def test_the_page_keeps_power_and_dates_for_the_report(site):
    page = unescape(site.client.post(RAJA, data=BIRTH).text)
    check_wording(page)
    facts = find_report("yogas").calculate(OF_BIRTH, NOW)
    for yoga in facts["yogas"]:
        assert f"{yoga['power']} out of 100" not in page
        period = yoga["wake"]["antar"]
        assert not period or period["start"] not in page
    assert 'name="report" value="yogas"' in page


# --- Kaal Sarp ---------------------------------------------------------------

def test_there_are_twelve_names_and_ketu_is_opposite():
    rows = type_rows()
    assert len(rows) == len({row["name"] for row in rows}) == 12
    assert rows[0] == {"name": "Anant", "rahu": "1st", "ketu": "7th"}
    assert rows[6] == {"name": "Takshak", "rahu": "7th", "ketu": "1st"}
    assert rows[11]["ketu"] == "6th"


def test_a_name_is_given_only_when_the_pattern_is_there():
    chart = simple_chart("Aries", **NODES, **INSIDE)
    facts = kaal_sarp_facts(chart)
    assert facts["result"] == PRESENT
    assert facts["headline"] == "Yes, your chart has it"
    assert facts["type_name"] == TYPE_NAMES[chart.planets["Rahu"].house]
    seen = set()
    for chart in charts(200):
        facts = kaal_sarp_facts(chart)
        seen.add(facts["result"])
        assert facts["result"] == answer_kala_sarpa(chart)["result"]
        assert bool(facts["type_name"]) == (facts["result"] == PRESENT)
        assert facts["headline"] == HEADLINES[facts["result"]]
    assert seen == {PRESENT, CLOSE, NOT_PRESENT}


@pytest.mark.parametrize("number", range(5))
def test_the_story_is_the_one_of_the_report(number):
    chart = made_chart(number)
    report = find_report("karmic")
    text = report.build_text(report.calculate(chart, NOW))
    assert kaal_sarp_facts(chart)["theme"] == text["highlight"]["note"]


def test_the_page_is_calm_and_says_what_the_check_is_worth(site):
    for page in (
        unescape(site.client.get(SARPA).text),
        unescape(site.client.post(SARPA, data=BIRTH).text),
    ):
        check_wording(page)
        assert "not a verdict" in page
        assert "No ritual is needed because of it." in page
        assert "many astrologers do not use it" in page
        for word in ("curse", "danger", "remedy", "remedies", "suffer"):
            assert word not in page.lower()
    assert 'name="report" value="karmic"' in page
    assert "It does not count Kaal Sarp." in page


# --- Both pages --------------------------------------------------------------

@pytest.mark.parametrize("path", PAGES)
def test_a_child_or_an_empty_form_gets_no_answer(site, path):
    young = site.client.post(path, data=CHILD)
    assert young.status_code == 400
    assert "This check is for people aged 18 or older." in young.text
    assert 'class="result"' not in young.text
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
