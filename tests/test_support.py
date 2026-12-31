"""How firm a date is: seven methods, and a birth time some minutes off.

vama/cross_check.py asks the seven questions, vama/reports/support.py writes
the two sections, vama/reports/spouse_mars.py the one about Mangal dosha and
vama/reports/milan.py the one about both birth times.
"""

import random
from datetime import datetime, timedelta, timezone

import pytest

from book_checks import random_charts
from vama import calculate_chart
from vama.chart import moved_chart
from vama.cross_check import KEYS, count_found, look_at
from vama.question_manglik import (
    CANCELLED, MILD, MILD_CANCELLED, NOT_MANGLIK, PRESENT, answer_manglik,
)
from vama.reports import EVERY_REPORT, milan, spouse_mars, support
from vama.reports.base import create_report
from vama.reports.topics import career, places, wealth
from vama.spouse_timing import Month, marriage_links
from vama.topic_timing import topic_links
from vama.writer import SampleWriter
from vama_web.samples import sample_details

NOW = datetime(2026, 12, 29, 6, tzinfo=timezone.utc)
CHECKED = (
    "spouse", "love", "career", "business", "wealth", "year", "places",
    "karmic",
)


def asha():
    return calculate_chart(
        datetime(1995, 6, 1, 14, 30), 17.385, 78.4867, tz="Asia/Kolkata"
    )


def made(report_id: str, chart):
    report = next(one for one in EVERY_REPORT if one.id == report_id)
    return create_report(
        report, chart, NOW, SampleWriter(), sample_details(report.needs)
    )


def sections_of(report) -> dict:
    return {
        item["id"]: item
        for chapter in report.chapters for item in chapter["sections"]
    }


# --- The seven questions -----------------------------------------------------

def test_one_stretch_by_hand():
    """Asha Rao, October 2030 to March 2031, marriage. Virgo rises, so the 7th
    house is Pisces and its lord is Jupiter, in Scorpio. Saturn's mahadasha and
    Jupiter's antardasha run. Jupiter passes Scorpio itself, Saturn in Taurus
    looks at Scorpio (7th sign). The Moon is in Gemini: its 7th is
    Sagittarius, ruled by Jupiter."""
    chart = asha()
    months = [Month(2030, 10) + step for step in range(6)]
    looks = look_at(chart, months, 7, marriage_links(chart), "D9")
    assert tuple(look.key for look in looks) == KEYS
    found = {look.key: look for look in looks}
    assert found["mahadasha"].planets == ("Saturn",)
    assert not found["mahadasha"].found
    assert found["antardasha"].planets == ("Jupiter",)
    assert found["antardasha"].found
    assert found["moon"].signs == (8,) and found["moon"].found
    assert found["jupiter"].found and found["jupiter"].signs[0] == 7
    assert found["saturn"].found and found["saturn"].signs == (1,)
    assert found["points"].found and max(found["points"].points) > 28
    assert count_found(looks) == 6


def test_shares_named_in_the_text():
    """"Of 100 stretches picked at random only about 11 reach five or more",
    and "a stretch picked at random has about three"."""
    chance = random.Random(8)
    counts = []
    for chart in random_charts(400, seed=41):
        for links, house, division, span in (
            (marriage_links(chart), 7, "D9", 78),
            (topic_links(chart, career.RULES), career.RULES.main_house,
             "D10", 54),
            (topic_links(chart, wealth.RULES), wealth.RULES.main_house,
             "", 54),
            (topic_links(chart, places.RULES), places.RULES.main_house,
             "", 54),
        ):
            first = Month(2026, 12) + chance.randrange(span)
            months = [first + step for step in range(6)]
            counts.append(count_found(
                look_at(chart, months, house, links, division)
            ))
    many = sum(count >= support.MANY for count in counts) / len(counts)
    assert many == pytest.approx(support.MANY_OF_100 / 100, abs=0.035)
    assert sum(counts) / len(counts) == pytest.approx(3, abs=0.35)


# --- The birth time ----------------------------------------------------------

@pytest.mark.parametrize("minutes", [-60, -15, 5, 60])
def test_a_moved_chart_is_the_chart_of_that_minute(minutes):
    birth = datetime(1995, 6, 1, 14, 30)
    ours = moved_chart(asha(), minutes)
    fresh = calculate_chart(
        birth + timedelta(minutes=minutes), 17.385, 78.4867,
        tz="Asia/Kolkata",
    )
    assert ours.local_time == fresh.local_time
    assert ours.lagna == fresh.lagna
    assert ours.planets == fresh.planets
    assert ours.dasha.mahadashas == fresh.dasha.mahadashas


@pytest.mark.parametrize("report_id", CHECKED)
def test_reports_show_both_checks(report_id):
    parts = sections_of(made(report_id, asha()))
    table = parts["when-support"]["table"]
    assert len(table["rows"]) == 8
    for column in range(1, len(table["head"])):
        yes = sum(row[column] == "Yes" for row in table["rows"][:-1])
        assert table["rows"][-1][column] == f"{yes} of 7"
    rows = parts["when-clock"]["table"]["rows"]
    assert [row[0] for row in rows] == [
        "15 minutes earlier", "5 minutes earlier", "Your time",
        "5 minutes later", "15 minutes later",
    ]


def test_the_moved_rows_are_the_reports_of_those_births():
    """The date in each row is the main date of a report bought for that
    birth time."""
    rows = sections_of(made("karmic", asha()))["when-clock"]["table"]["rows"]
    assert len({row[2] for row in rows}) > 1
    for minutes, row in zip((-15, -5, 0, 5, 15), rows):
        chart = calculate_chart(
            datetime(1995, 6, 1, 14, 30) + timedelta(minutes=minutes),
            17.385, 78.4867, tz="Asia/Kolkata",
        )
        own = sections_of(made("karmic", chart))["when-clock"]["table"]["rows"]
        assert own[2][2] == row[2]


def clock(*distances):
    rows = [
        {"minutes": minutes, "distance": distance}
        for minutes, distance in zip((-15, -5, 0, 5, 15), distances)
    ]
    return {"clock": lambda: {"rows": rows}}


@pytest.mark.parametrize("distances, words", [
    ((0, 0, 0, 0, 0), "a birth time 15 minutes off would not change it"),
    ((1, 0, 0, 0, 0),
     "a birth time 15 minutes off would move it by 1 month at most"),
    ((2, 0, 0, 1, 1),
     "a birth time 15 minutes off would move it by 2 months at most"),
    ((9, 0, 0, 0, 1), "a birth time 5 minutes off would not change it"),
    ((9, 1, 0, 0, 1),
     "a birth time 5 minutes off would move it by 1 month at most"),
    ((9, 9, 0, 0, 0), "it needs an exact birth time"),
])
def test_words_for_the_birth_time(distances, words):
    assert support.time_words(clock(*distances)) == words


def test_reports_without_dates_have_neither():
    for report_id in ("milan", "muhurta", "numerology", "harmony"):
        parts = sections_of(made(report_id, asha()))
        assert "when-support" not in parts
        assert "when-clock" not in parts


# --- Mangal dosha ------------------------------------------------------------

def test_shares_of_mangal_dosha():
    results = [answer_manglik(chart) for chart in random_charts(3000, seed=6)]
    lagna = sum(one["rows"][0]["manglik"] for one in results)
    some = sum(
        any(row["manglik"] for row in one["rows"]) for one in results
    )
    left = sum(one["level"] in (PRESENT, MILD) for one in results)
    for count, share in (
        (lagna, spouse_mars.FROM_LAGNA), (some, spouse_mars.FROM_ANY),
        (left, spouse_mars.AFTER_EXCEPTIONS),
    ):
        assert 100 * count / len(results) == pytest.approx(share, abs=3)


def test_every_level_has_its_words():
    levels = {NOT_MANGLIK, MILD, MILD_CANCELLED, PRESENT, CANCELLED}
    assert set(spouse_mars.SHORT_ANSWERS) == levels
    assert set(spouse_mars.MEANINGS) == levels
    seen = set()
    for chart in random_charts(60, seed=12):
        facts = spouse_mars.mars_facts(chart)
        seen.add(facts["level"])
        section = spouse_mars.mars_section(facts, [])
        for shown, row in zip(section["table"]["rows"], facts["rows"]):
            assert shown[2] == ("Yes" if row["manglik"] else "No")
    assert seen == levels


# --- Two birth times ---------------------------------------------------------

def test_the_match_with_moved_births():
    changed = 0
    charts = random_charts(40, seed=3)
    for you, partner in zip(charts[::2], charts[1::2]):
        rows = milan.clock_rows(you, partner, "bride")
        assert len(rows) == 9
        totals = {row["total"] for row in rows}
        changed += len(totals) > 1
        moved = next(
            row for row in rows
            if row["who"] == "you" and row["minutes"] == 60
        )
        assert moved["total"] == milan.match_charts(
            moved_chart(you, 60), partner, "bride"
        ).total
    assert 0 < changed < 12


def test_no_tie_names_the_house_of_the_planet():
    """"The mahadasha of Saturn: no tie to your marriage" stood beside the
    chapter on the 9th house, which Saturn rules: ruling it gives no points.
    """
    seen = {"place": 0, "two": 0, "none": 0}
    for chart in random_charts(30, seed=123):
        for report_id in ("love", "wealth", "business", "career"):
            report = next(one for one in EVERY_REPORT if one.id == report_id)
            facts = report.calculate(chart, NOW)
            book = facts["book"]
            item = sections_of_text(report.build_text(facts))["when-support"]
            for line in item["facts"] + item["paragraphs"] + item["found"]:
                if "no tie to your" in line:
                    seen["none"] += 1
                    for planet in book["all_planets"]:
                        if planet in line.split(":")[0].split():
                            assert support.unscored_place(book, planet) == ""
                if support.NO_POINTS in line:
                    seen["place"] += 1
                    assert "this planet" in line
                if "no points in this count, though" in line:
                    seen["two"] += 1
    assert seen["place"] > 3 and seen["none"] > 3, seen


def sections_of_text(text: dict) -> dict:
    return {item["id"]: item for item in text["sections"]}


# --- Why the strongest stretch moves (30 December 2026) ----------------------

def row(minutes, lagna="Leo", moon="Libra", behind=0.2):
    return {
        "minutes": minutes, "lagna": lagna, "moon": moon, "behind": behind,
    }


@pytest.mark.parametrize("rows,words", [
    ([row(5, "Virgo"), row(15, "Virgo")],
     "The reason is the lagna: it becomes Virgo then, and every house moves "
     "with it."),
    ([row(15, moon="Scorpio")],
     "The lagna stays the same. The reason is the Moon: it stands in Scorpio "
     "then, and the places of Jupiter and Saturn in the sky are counted from "
     "it."),
    ([row(-15)],
     "The lagna stays the same. Your best stretches lie close together in "
     "their scores, and ten minutes move every dasha date by about 48 days, "
     "so another one can come first."),
    ([row(-15, behind=1.4)],
     "The lagna stays the same. Your highest months hang on one dasha date, "
     "and 15 minutes move every dasha date by about 72 days."),
    ([row(5), row(15, "Virgo")],
     "For 15 minutes later: the reason is the lagna: it becomes Virgo then, "
     "and every house moves with it. For 5 minutes later: your best stretches "
     "lie close together in their scores, and ten minutes move every dasha "
     "date by about 48 days, so another one can come first."),
])
def test_the_reason_fits_the_move(rows, words):
    """It named close scores where the Moon had changed its sign, and the
    lagna for births that kept it."""
    facts = {
        "lagna_sign": "Leo",
        "clock": lambda: {"moon": "Libra", "dasha_days": 48},
    }
    assert support.why_moved(facts, rows) == words


def test_a_moon_at_the_edge_of_its_sign_is_named():
    """The Moon stood at 29.94 degrees of Sagittarius. A birth 15 minutes
    later made the quietest stretch the strongest, and the report explained
    it with close scores."""
    chart = random_charts(4, seed=77)[3]
    text = sections_of(made("yogas", chart))["when-clock"]["paragraphs"]
    assert any("The reason is the Moon: it stands in Capricorn" in line
               for line in text), text
    edges = [line for line in text if "close to the edge" in line]
    assert edges == [
        "Your Moon stood close to the edge of its sign: for a birth more "
        "than 6 minutes later it would be in Capricorn, not in Sagittarius.",
    ]
    for minutes, sign in ((6, "Sagittarius"), (8, "Capricorn")):
        moon = moved_chart(chart, minutes).planets["Moon"].point
        assert moon.sign == sign
