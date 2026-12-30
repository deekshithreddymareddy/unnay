"""The short lines, the marked planets and the extra drawings of the reports."""

import re
from datetime import datetime, timezone

import pytest
from book_checks import (
    ADVICE, EXACT_SENTENCES, PROMISE_OR_FEAR, make_report, random_charts,
)
from made_up_charts import main_chart

from vama.chart_rules import lord_of_house, planets_in_house
from vama.constants import PLANET_NAMES
from vama.reports import REPORTS, find_report
from vama.reports.base import pick_focus, section_texts
from vama.reports.checks import FORBIDDEN

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)
MONTH = re.compile(
    r"(?:January|February|March|April|May|June|July|August|September|October"
    r"|November|December) \d{4}"
)
LOOKS = {"main", "plain", "below"}
each_report = pytest.mark.parametrize("kind", REPORTS, ids=lambda r: r.id)


@pytest.fixture(scope="module")
def charts():
    """The main chart and 60 random adults."""
    return [main_chart(), *random_charts(60)]


@pytest.fixture(scope="module")
def reports(charts):
    """Gives {report id: the finished reports of all charts}."""
    made = {}
    for kind in REPORTS:
        made[kind.id] = []
        for number, chart in enumerate(charts):
            made[kind.id].append(make_report(kind, chart, number, NOW))
    return made


# --- Key points ------------------------------------------------------------

@each_report
def test_four_to_seven_short_lines(kind, reports):
    for report in reports[kind.id]:
        assert 4 <= len(report.key_points) <= 7
        assert len(set(report.key_points)) == len(report.key_points)
        for line in report.key_points:
            assert 25 <= len(line) <= 120, line
            assert line.endswith(".") and "—" not in line
            # One sentence: no full stop or question mark before a capital.
            # "St. John's" is a name, not the end of a sentence.
            assert not re.search(r"(?<!\bSt)[.!?] [A-Z]", line), line
            # A capital letter or a number, such as "2027 is ...".
            assert line[0].isupper() or line[0].isdigit(), line
            assert "None" not in line


@each_report
def test_no_line_repeats_a_sentence_of_the_report(kind, reports):
    for report in reports[kind.id]:
        texts = []
        for item in report.sections:
            texts.extend(item["paragraphs"] + item["facts"])
        body = " ".join(texts)
        for line in report.key_points:
            assert line.rstrip(".") not in body, line


@each_report
def test_lines_promise_nothing_and_give_no_advice(kind, reports):
    for report in reports[kind.id]:
        for line in report.key_points:
            for exact in EXACT_SENTENCES:
                line = line.replace(exact, "")
            assert not ADVICE.search(line), line
            assert not PROMISE_OR_FEAR.search(line), line
            assert not FORBIDDEN.search(line), line
            assert not re.search(r"\bwill\b", line), line


@each_report
def test_dates_and_percentages_are_those_of_the_report(kind, reports):
    """A key point never says another date or share than the text below it."""
    for report in reports[kind.id]:
        texts = [report.highlight["big"], report.highlight["note"]]
        for item in report.sections:
            texts.extend([item["heading"], item["tag"]])
            texts.extend(section_texts(item))
            for card in item["cards"]:
                texts.append(card["title"])
            if item["table"]:
                for row in item["table"]["rows"]:
                    texts.extend(row)
        for graphic in report.more_graphics:
            if graphic["kind"] == "rows":
                for row in graphic["rows"]:
                    texts.extend([row["note"], row["text"]])
        body = " ".join(texts)
        for line in report.key_points:
            for date in MONTH.findall(line):
                assert date in body, line
            for share in re.findall(r"\d+%", line):
                assert share in body, line


def test_reports_with_dates_start_with_them(reports):
    """The most useful line comes first, with its dates."""
    for report_id in ("spouse", "career"):
        for report in reports[report_id]:
            assert report.key_points[0].startswith(report.highlight["big"])
    for report in reports["business"]:
        dated = [line for line in report.key_points if MONTH.search(line)]
        assert dated


def test_first_line_of_the_two_sided_reports(reports):
    """It gives both shares, and they add up to 100."""
    for report_id in ("business", "love"):
        for report in reports[report_id]:
            shares = re.findall(r"(\d+)%", report.key_points[0])
            assert len(shares) == 2
            assert int(shares[0]) + int(shares[1]) == 100


def test_chart_without_yogas():
    """A chart without a yoga still gets a whole book."""
    kind = find_report("yogas")
    facts = kind.calculate(main_chart(), NOW)
    facts["yogas"] = []
    for period in facts["periods"]:
        period["yogas"] = []
    text = kind.build_text(facts)
    # 21 kinds: the Yogakaraka and Kemadruma stay outside the count
    # (yoga_facts.NOT_COUNTED), as on the free kundli page.
    assert "Not one of the 21 yogas" in text["key_points"][0]
    assert 4 <= len(text["key_points"]) <= 6
    for line in text["key_points"]:
        assert 40 <= len(line) <= 120, line
    # The book keeps all its drawings, also without a yoga.
    assert len(text["more_graphics"]) == kind.graphics - 2


# --- The marked planets ----------------------------------------------------

@each_report
def test_two_to_four_planets_with_a_reason(kind, reports):
    for report in reports[kind.id]:
        names = [item["planet"] for item in report.focus]
        assert 2 <= len(names) <= 4
        assert len(set(names)) == len(names)
        for item in report.focus:
            assert set(item) == {"planet", "why"}
            assert item["planet"] in PLANET_NAMES
            assert 10 <= len(item["why"]) <= 90, item["why"]
            # It goes on after the name: "Venus rules your 7th house".
            first_word = item["why"].split()[0]
            assert first_word.endswith("s"), item["why"]
            if item["planet"] in ("Rahu", "Ketu"):
                assert "rules" not in item["why"]


HOUSE_CLAIM = re.compile(r"\b(rules|sits in) your (\d+)(?:st|nd|rd|th) house"
                         r"(?:[a-z ]*? and your (\d+))?")


@each_report
def test_reasons_are_true(kind, charts, reports):
    """ "Rules" and "sits in" are checked against the chart itself."""
    checked = 0
    for chart, report in zip(charts, reports[kind.id]):
        for item in report.focus:
            for claim in HOUSE_CLAIM.finditer(item["why"]):
                doing, *houses = claim.groups()
                for house in houses:
                    if house is None:
                        continue
                    checked += 1
                    if doing == "rules":
                        assert lord_of_house(chart, int(house)) == item["planet"]
                    else:
                        inside = planets_in_house(chart, int(house))
                        assert item["planet"] in inside
    # So that the test is not empty. The yogas and the Rahu and Ketu reports
    # name planets for other reasons than houses.
    if kind.id in ("spouse", "love", "career", "business", "wealth"):
        assert checked >= len(charts)
    elif kind.id not in ("yogas", "karmic"):
        assert checked > 0


def test_a_planet_with_two_reasons_is_named_once():
    focus = pick_focus([
        ("Venus", "rules your 7th house"), ("Venus", "rules your 2nd house"),
        ("Mars", "sits in your 7th house"), ("Mars", "is strong"),
        ("Venus", "is a third reason"), ("Sun", "is the third planet"),
        ("Moon", "is the fourth planet"), ("Rahu", "is one too many"),
    ])
    assert focus == [
        {"planet": "Venus", "why": "rules your 7th house and your 2nd house"},
        {"planet": "Mars", "why": "sits in your 7th house and is strong"},
        {"planet": "Sun", "why": "is the third planet"},
        {"planet": "Moon", "why": "is the fourth planet"},
    ]


# --- The drawings ----------------------------------------------------------

@each_report
def test_three_drawings_or_more(kind, reports):
    """The main one, the birth charts and the extra ones."""
    for report in reports[kind.id]:
        assert report.charts == list(kind.charts)
        total = 1 + len(report.charts) + len(report.more_graphics)
        assert total >= 3


def test_which_charts_are_drawn():
    """Reports about two people also draw the partner's charts."""
    for kind in REPORTS:
        assert kind.charts[0] == "d1"
        assert len(set(kind.charts)) == len(kind.charts)
        assert set(kind.charts) <= {"d1", "d9", "d10", "partner-d1", "partner-d9"}
        has_partner = any(name.startswith("partner-") for name in kind.charts)
        assert has_partner == (kind.needs == "partner")


@each_report
def test_rows_have_the_agreed_shape(kind, reports):
    """Drawings of rows have their fields. Scenes are checked in test_books."""
    for report in reports[kind.id]:
        ids = [item["id"] for item in report.sections]
        for graphic in report.more_graphics:
            assert graphic["after"] in ids
            if graphic["kind"] != "rows":
                assert graphic["kind"] == "scene"
                continue
            assert graphic["low"] < graphic["high"]
            assert graphic["low"] <= graphic["middle"] <= graphic["high"]
            assert graphic["rows"]
            for row in graphic["rows"]:
                assert set(row) == {"name", "note", "value", "text", "look"}
                assert graphic["low"] <= row["value"] <= graphic["high"]
                assert row["look"] in LOOKS


def test_business_rows_are_the_coming_periods(charts):
    kind = find_report("business")
    for chart in charts:
        facts = kind.calculate(chart, NOW)
        graphic, = [
            one for one in kind.build_text(facts)["more_graphics"]
            if one["after"] == "changes"
        ]
        assert graphic["middle"] == 50
        for row, period in zip(graphic["rows"], facts["periods"], strict=True):
            assert row["value"] == period["percent"]
            job = 100 - period["percent"]
            assert row["text"] == f"{job}% job, {period['percent']}% business"
            assert (row["look"] == "main") == (period["side"] == "business")
            assert (row["look"] == "below") == (period["side"] == "job")


# --- The D10 section of the career report ----------------------------------

def test_d10_section_says_that_it_does_not_change_the_scores(charts):
    kind = find_report("career")
    for chart in charts:
        facts = kind.calculate(chart, NOW)
        sections = kind.build_text(facts)["sections"]
        item, = [one for one in sections if one["id"] == "dashamsa"]
        assert item["heading"] == "Your career chart, D10"
        text = " ".join(item["paragraphs"])
        assert "D10 does not change the scores" in text
        assert "D1, the birth chart" in text
        source = "Brihat Parashara Hora Shastra 6.13-14"
        assert source in " ".join(item["facts"])
        for planet in ("Rahu", "Ketu"):
            assert f"ruled by {planet}" not in " ".join(item["facts"])
