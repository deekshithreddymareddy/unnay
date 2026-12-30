"""The Year Ahead Report (vama/reports/year.py) and how it is sold."""

import io
import re
from datetime import date, datetime, timedelta, timezone

import pytest
from pypdf import PdfReader

from book_checks import (
    check_banned_phrases, check_drawing_notes, check_no_age_for_ai,
    check_on_topic, check_report, make_report, random_charts,
)
from vama import calculate_chart, ephemeris
from vama.constants import SIGNS
from vama.reports import (
    EVERY_REPORT, REPORTS, SEPARATE_REPORTS, find_report,
)
from vama.reports.base import MAIN_PRICE, MINIMUM_PAGES
from vama.reports.career import calculate as career_facts
from vama.reports.spouse import calculate as spouse_facts
from vama.reports.wealth import calculate as wealth_facts
from vama.reports.topics.year import MUNTHA, PLANS, TOPIC
from vama.reports import year
from vama.reports.year import REPORT, SIDES, calculate
from vama.varshphal import sun_return
from vama_web.bundle import BUNDLE
from vama_web.exports import report_pdf
from vama_web.offers import ANY_THREE, second_choices, upgrade_offer
from vama_web.samples import sample_chart, sample_report_for

NOW = datetime(2026, 12, 24, 8, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def charts():
    """Gives the same 200 random charts to every test."""
    return random_charts(200)


def test_200_random_charts(charts):
    for number, chart in enumerate(charts):
        report = make_report(REPORT, chart, number)
        check_report(report)
        check_banned_phrases(report)
        check_on_topic(report, TOPIC.keeps)
        check_drawing_notes(report)
        check_no_age_for_ai(report)
        assert 4 <= len(report.key_points) <= 6
        assert all(len(line) <= 120 for line in report.key_points)


@pytest.mark.parametrize("now", [
    datetime(2026, 1, 1, tzinfo=timezone.utc),
    datetime(2027, 2, 28, 23, tzinfo=timezone.utc),
    datetime(2027, 12, 31, 23, tzinfo=timezone.utc),
])
def test_other_days_of_the_year(charts, now):
    for number, chart in enumerate(charts[:15]):
        report = make_report(REPORT, chart, number, now=now)
        check_report(report)


def test_the_sample_is_a_whole_book():
    sample = sample_report_for(REPORT, NOW)
    file = report_pdf(
        [sample], sample_chart(), "", date(2026, 12, 24), sample=True
    )
    pages = len(PdfReader(io.BytesIO(file)).pages)
    assert pages >= MINIMUM_PAGES
    assert abs(REPORT.pages - pages) <= 5
    assert REPORT.graphics == sample.graphics_count


def test_the_months_are_those_of_the_three_other_reports(charts):
    """A buyer of two reports never reads two different scores."""
    for chart in charts[:20]:
        sides = calculate(chart, NOW)["sides"]
        others = {
            "love": spouse_facts(chart, NOW)["book"]["timing"],
            "work": career_facts(chart, NOW)["book"]["timing"],
            "money": wealth_facts(chart, NOW)["timing"],
        }
        for name, timing in others.items():
            for row in sides[name]["months"]:
                assert row["score"] == timing.find(row["month"]).score


def test_the_twelve_months_begin_next_month(charts):
    facts = calculate(charts[0], NOW)
    assert (str(facts["first"]), str(facts["last"])) == (
        "January 2027", "December 2027"
    )
    assert len(facts["book"]["year"]) == 12
    assert facts["book"]["year"][0]["month"] == facts["first"]
    assert set(facts["sides"]) == set(SIDES)


def test_the_sun_is_back_at_its_birth_place(charts):
    start = datetime(2027, 1, 1, tzinfo=timezone.utc)
    for chart in charts:
        moment, years = sun_return(chart, start)
        there = ephemeris.sidereal_longitude(
            ephemeris.julian_day(moment), "Sun"
        )
        born = chart.planets["Sun"].point.longitude
        assert abs((there - born + 180) % 360 - 180) < 0.0001
        assert start <= moment < start + timedelta(days=366)
        lived = (moment - chart.utc_time).days / 365.25636
        assert years == round(lived)


@pytest.mark.parametrize("born, years, house", [
    (1990, 37, 2), (1985, 42, 7), (1979, 48, 1),
])
def test_the_muntha_moves_one_sign_a_year(born, years, house):
    """The examples of tempora.ltd (Muntha 2027), read on 24 December 2026."""
    chart = calculate_chart(
        datetime(born, 6, 15, 9), 28.65, 77.23, tz="Asia/Kolkata"
    )
    birthday = calculate(chart, NOW)["birthday"]
    assert (birthday["years"], birthday["after"]["house"]) == (years, house)
    assert birthday["before"]["house"] == (house - 2) % 12 + 1
    lagna = chart.lagna.point.sign_index
    assert birthday["after"]["sign"] == SIGNS[(lagna + years) % 12]


def test_the_word_tables_are_complete():
    assert set(MUNTHA) == set(TOPIC.months) == set(range(1, 13))
    assert len(TOPIC.roles) == 9
    for plan in PLANS:
        assert plan.side in (*SIDES, "plans") and plan.houses


# --- How it is sold ---------------------------------------------------------

def test_it_is_sold_alone_and_changes_no_offer():
    assert SEPARATE_REPORTS == (REPORT,)
    assert EVERY_REPORT == REPORTS + (REPORT,)
    assert find_report("year") is REPORT and REPORT.price == MAIN_PRICE
    assert REPORT not in BUNDLE.reports and BUNDLE.count == 12
    assert REPORT not in ANY_THREE.reports
    assert REPORT not in second_choices("career", ["career"])


def test_its_price_is_never_taken_off_all_12():
    assert upgrade_offer(49900, {"year"}) is None
    assert upgrade_offer(49800, {"year", "love"}) is None
    assert upgrade_offer(29900, {"love"}) is not None


def test_each_month_card_names_love_work_and_money(charts):
    """A card said "one of your quieter months: prepare this theme rather
    than launch it" for a month that the first page calls stronger for
    work. In half of all charts some card and the first page differed so,
    because the card goes by "your plans as a whole"."""
    seen = {"step": 0, "all the same": 0, "mixed": 0}
    for chart in charts[:40]:
        text = REPORT.build_text(calculate(chart, NOW))
        sections = {item["id"]: item for item in text["sections"]}
        table = {
            row[0]: row[1:4] for row in sections["answer"]["table"]["rows"]
        }
        assert year.SIDES_NOTE in sections["year"]["paragraphs"]
        cards = sections["year-months"]["cards"]
        assert len(cards) == 12
        for card in cards:
            lead = card["paragraphs"][0]
            month = card["title"].split(" ")[0]
            assert lead.startswith(year.PLANS_LEAD + card["title"])
            assert "for this theme" not in lead
            love, work, money = [word.lower() for word in table[card["title"]]]
            bands = {"love": love, "work": work, "money": money}
            strong = [name for name in bands if bands[name] == "stronger"]
            step = f"so a step for {' or '.join(strong)} need not wait."
            if len(set(bands.values())) == 1:
                seen["all the same"] += 1
                assert f"Love, work and money are {love} in {month} too." in lead
                continue
            seen["mixed"] += 1
            said = lead.split(f"By side, {month} is ")[1].split(", so a")[0]
            found = {}
            for part in re.split(r",? and (?=stronger|ordinary|quieter)|, "
                                 r"(?=stronger|ordinary|quieter)", said):
                band, names = part.rstrip(".").split(" for ")
                for name in re.split(r", | and ", names):
                    found[name] = band
            assert found == bands
            if card["tag"].startswith("quieter") and strong:
                seen["step"] += 1
                assert lead.endswith(step)
            else:
                assert "need not wait" not in lead
    assert min(seen.values()) > 5, seen
