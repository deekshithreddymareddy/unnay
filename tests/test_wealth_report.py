"""Tests of the wealth report: D2, the old rules, windows, ways and wording."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest
from book_checks import (
    NOW, check_banned_phrases, check_drawing_notes, check_no_age_for_ai,
    check_on_topic, check_report, find_section, make_report, random_charts,
)
from made_up_charts import main_chart, simple_chart
from reportlab.pdfbase.pdfmetrics import stringWidth

from vama import calculate_chart
from vama.constants import PLANET_NAMES, SIGNS
from vama.drawing import SMALLEST_TEXT, WIDTH
from vama.hora import MOON, SUN, calculate_hora, hora_of
from vama.reports import wealth
from vama.reports.base import build_request, section_texts
from vama.reports.checks import find_problems
from vama.reports.timing_words import (
    Month, band_of, best_months_of_year, coming_year, nearest_stretch,
    overlaps, run_is_quieter, strongest_is_soon,
)
from vama.reports.topics import wealth as words
from vama.topic_timing import link_total
from vama.wealth_rules import WEALTH_RULES, find_wealth_rules, house_points
from vama_web.exports.look import BODY, BOLD, printable

PYJHORA_FILE = Path(__file__).parent / "pyjhora" / "wealth.json"
EXACT = "Not financial advice. No buy, sell, loan or investment timing."

# The sections that are written for this report alone.
OWN_SECTIONS = (
    "answer", "limits", "map", "style", "hora", "plenty", "strengths",
    "yogas", "leaks", "years", "best", "careful", "periods", "visits", "fits",
    "fits-mix", "rules", "method", "last",
)
OWN_DRAWINGS = (
    wealth.map_scene, wealth.hora_scene, wealth.ledger_scene,
    wealth.coins_scene, wealth.stacks_scene, wealth.calendar_scene,
)
# Money advice, amounts and the hard verses. None of it belongs in this book.
MONEY_WORDS = re.compile(
    r"\b(buy|sell|stocks?|share market|shares of|mutual funds?|crypto\w*|"
    r"bitcoin|trading|traders?|gold|debts?|borrow\w*|lend\w*|credit|"
    r"loans?|invest\w*|lakhs?|crores?|Rs|poverty|poor|bankrupt\w*|beggar\w*|"
    r"thie(?:f|ves)|theft|rich|millionaires?)\b|₹",
    re.I,
)


@pytest.fixture(scope="module")
def charts():
    """Gives 40 charts of made-up adults."""
    return random_charts(40)


@pytest.fixture(scope="module")
def reports(charts):
    """Gives the finished reports of the 40 charts."""
    result = []
    for number, chart in enumerate(charts):
        result.append(make_report(wealth.REPORT, chart, number))
    return result


@pytest.fixture(scope="module")
def all_facts(charts):
    """Gives the facts of the 40 charts and of the main chart."""
    result = []
    for chart in [*charts, main_chart()]:
        result.append(wealth.calculate(chart, NOW))
    return result


@pytest.fixture(scope="module")
def main_facts(all_facts):
    """Gives the facts of the main chart of the tests."""
    return all_facts[-1]


def rule_ids(chart) -> list[str]:
    """Takes a chart. Gives the ids of the old rules that it fulfils."""
    ids = []
    for rule in find_wealth_rules(chart):
        ids.append(rule["id"])
    return ids


# --- Every chart -----------------------------------------------------------

def test_every_report_passes_the_common_checks(reports):
    for report in reports:
        check_report(report)


def test_every_report_passes_the_checks_of_this_round(reports):
    """Banned window words, colour words in drawings, the topic filter and
    no age in a text for the AI, on the first 20 charts."""
    for report in reports[:20]:
        check_banned_phrases(report)
        check_drawing_notes(report)
        check_on_topic(report, wealth.TOPIC.keeps)
        check_no_age_for_ai(report)


def test_every_draft_passes_the_check_for_the_ai_service(reports):
    for report in reports:
        rewritten = 0
        for item in report.sections:
            if item["rewrite"]:
                rewritten += 1
                assert find_problems(
                    "\n\n".join(item["paragraphs"]), build_request(item, 0.9)
                ) == []
        assert 5 <= rewritten <= 8


def test_the_book_works_when_the_dasha_ends():
    """A person of 120 has no dasha any more. First it ends within the
    years."""
    old = calculate_chart(
        datetime(1906, 3, 2, 5, 10), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    check_report(make_report(wealth.REPORT, old))
    later = datetime(2031, 6, 1, 12, tzinfo=timezone.utc)
    text = wealth.build_text(wealth.calculate(old, later))
    for item in text["sections"]:
        if item["id"] == "periods":
            assert "cycle of 120 years is complete" in item["paragraphs"][0]
        if item["id"] == "best":
            assert "No dasha runs in these months" in item["paragraphs"][1] + (
                item["paragraphs"][2]
            )


# --- The main chart, worked out by hand ------------------------------------

def test_main_chart_hora(main_facts):
    """Sun 19 Leo, Moon in an odd sign above 15 degrees, and so on."""
    style = main_facts["style"]
    assert style["hora"].lagna == SUN
    assert style["in_sun"] == ["Mercury", "Jupiter", "Venus", "Saturn"]
    assert style["in_moon"] == ["Sun", "Moon", "Mars"]
    assert style["hora"].doing_well() == ["Moon", "Mercury", "Jupiter"]
    # 4 and 3 planets are a blend. Libra on the 2nd house is a sign of air.
    assert (style["element"], style["side"]) == ("air", "both")
    assert style["name"] == "the Connector"


def test_main_chart_rules(main_facts):
    assert main_facts["met"] == [
        "second_lord_well_placed", "benefic_in_second", "second_lord_in_lagna",
    ]
    assert main_facts["rules"][2]["how"] == (
        "Venus, your 2nd lord, sits in the lagna, with the Moon in the 2nd "
        "house"
    )
    assert main_facts["yogas"] == []


def test_main_chart_rooms_and_doors(main_facts):
    points = main_facts["points"]
    assert [points[house] for house in (11, 2, 9, 5, 12)] == [
        33, 24, 30, 26, 26,
    ]
    linked = [door["houses"] for door in wealth.open_doors(main_facts)]
    # The Moon, lord of the 11th, sits in the 2nd. Venus rules the 2nd and 9th.
    assert linked == [(11, 2), (2, 9)]


def test_main_chart_ties_to_income(main_facts):
    """Moon: 11th lord 4. Venus: 2nd lord 3, 9th lord 2 and itself 1."""
    totals = {}
    for name, links in main_facts["book"]["links"].items():
        totals[name] = link_total(links)
    assert totals == {
        "Sun": 0, "Moon": 4, "Mars": 0, "Mercury": 0, "Jupiter": 2,
        "Venus": 6, "Saturn": 2, "Rahu": 1, "Ketu": 0,
    }


def test_main_chart_windows(main_facts):
    timing = main_facts["timing"]
    found = []
    for stretch in (timing.best, timing.second, timing.careful):
        found.append((stretch.dates, stretch.average))
    assert found == [
        ("December 2026 to May 2027", 5.1),
        ("November 2029 to April 2030", 3.4),
        ("May 2028 to October 2028", 1.8),
    ]
    averages = [year["average"] for year in main_facts["years"]]
    assert averages == [4.8, 1.9, 2.5, 2.7, 2.3]


def test_main_chart_ways_to_earn(main_facts):
    points = {}
    for row in main_facts["styles"]:
        points[row["planet"]] = row["points"]
    assert points == {
        "Venus": 7, "Moon": 4, "Mercury": 3, "Saturn": 3, "Sun": 3,
        "Jupiter": 3, "Mars": 1,
    }
    assert main_facts["styles"][0]["reasons"] == [
        (3, "Venus rules Taurus, where your 10th lord stands in D9"),
        (2, "Venus rules your 2nd house"),
        (2, "Venus, your 2nd lord, sits in your 1st house"),
    ]


def test_main_chart_leaks(main_facts):
    reasons = [item["why"] for item in main_facts["leaks"]]
    assert reasons == [
        "The Sun in the 12th house", "Mars in the 12th house",
        "Jupiter is weak in the strength table (-1 point)",
        "Venus is weak in the strength table (-1 point)",
        "2nd house with a support count of 24, where 28 is average",
    ]


def test_main_chart_periods_and_visits(main_facts):
    """Counted from Mercury in Virgo: Libra 2, Leo 12, Aquarius 6,
    Gemini 10."""
    rows = []
    for period in main_facts["periods"]:
        rows.append((period["lord"], period["from_maha"]))
    assert rows == [("Moon", 2), ("Mars", 12), ("Rahu", 6), ("Jupiter", 10)]
    cancer = main_facts["visits"][1]
    assert (cancer["start"], cancer["words"]) == (
        "25 January 2027", ["passes through your 11th house"]
    )


# --- D2, the Hora chart ----------------------------------------------------

@pytest.mark.parametrize("longitude, half", [
    (0, SUN), (14.999, SUN), (15, MOON), (29.999, MOON),  # Aries, odd
    (30, MOON), (44.999, MOON), (45, SUN), (59.999, SUN),  # Taurus, even
    (330, MOON), (345, SUN), (359.999, SUN),  # Pisces, even
])
def test_hora_at_the_borders(longitude, half):
    assert hora_of(longitude) == half


def test_each_planet_in_the_hora_it_likes():
    """15 to 30 Aries is the Moon's hora, 0 to 15 Aries the Sun's."""
    for degree, expected in (
        (3, ["Sun", "Mars", "Mercury", "Jupiter"]),
        (20, ["Moon", "Mercury", "Venus", "Saturn"]),
    ):
        places = {}
        for name in PLANET_NAMES:
            places[name] = ("Aries", degree)
        chart = simple_chart("Aries", **places)
        chart.lagna.point.longitude = 0
        hora = calculate_hora(chart)
        assert sorted(hora.doing_well()) == sorted(expected)
        assert {planet.sign_index for planet in hora.planets} == {
            SIGNS.index("Leo" if degree == 3 else "Cancer")
        }


def test_hora_against_pyjhora():
    """PyJHora draws the same D2 with its method 2, for six made-up people."""
    from pyjhora.make_reference import BIRTHS

    saved = json.loads(PYJHORA_FILE.read_text(encoding="utf-8"))
    assert len(BIRTHS) == len(saved["charts"]) == 6
    for birth in BIRTHS:
        chart = calculate_chart(
            datetime.fromisoformat(birth["local_time"]), birth["latitude"],
            birth["longitude"], tz=birth["tz"],
        )
        hora = calculate_hora(chart)
        ours = {"Lagna": SIGNS.index("Leo" if hora.lagna == SUN else "Cancer")}
        for planet in hora.planets:
            ours[planet.name] = planet.sign_index
        assert ours == saved["charts"][birth["name"]], birth["name"]


def test_hora_of_the_whole_zodiac_against_pyjhora():
    saved = json.loads(PYJHORA_FILE.read_text(encoding="utf-8"))["zodiac"]
    ours = ""
    for number in range(720):
        ours += hora_of(number / 2)[0]
    assert ours == saved


# --- The 17 old rules ------------------------------------------------------

# With Aries rising, Venus rules the 2nd, Jupiter the 9th and Saturn the 11th
# house. Planets that are not named sit in the 3rd house.
RULE_CASES = [
    ("second_lord_well_placed", True, "Aries", {"Venus": "Cancer"}),
    ("second_lord_well_placed", True, "Aries", {"Venus": "Taurus"}),
    ("second_lord_well_placed", False, "Aries", {"Venus": "Virgo"}),
    ("benefic_in_second", True, "Aries", {"Jupiter": "Taurus"}),
    ("benefic_in_second", False, "Aries", {"Saturn": "Taurus"}),
    # A growing Moon counts, a shrinking one does not.
    ("benefic_in_second", True, "Aries", {"Moon": "Taurus", "Sun": "Pisces"}),
    ("benefic_in_second", False, "Aries", {"Moon": "Taurus", "Sun": "Cancer"}),
    # Mercury counts as long as no harsh planet is with it.
    ("benefic_in_second", True, "Aries", {"Mercury": "Taurus"}),
    ("benefic_in_second", False, "Aries",
     {"Mercury": "Taurus", "Mars": "Taurus"}),
    ("jupiter_second", True, "Aries", {"Jupiter": "Taurus", "Mars": "Taurus"}),
    ("jupiter_second", True, "Aquarius", {"Jupiter": "Pisces"}),
    ("jupiter_second", False, "Aries", {"Jupiter": "Taurus"}),
    # The narrow reading: together, but not in the 2nd house.
    ("jupiter_second", False, "Aries",
     {"Jupiter": "Cancer", "Mars": "Cancer"}),
    ("second_lord_dignified", True, "Aries", {"Venus": "Pisces"}),
    ("second_lord_dignified", True, "Aries", {"Venus": "Libra"}),
    ("second_lord_dignified", False, "Aries", {"Venus": "Virgo"}),
    ("second_lord_in_lagna", True, "Aries",
     {"Venus": "Aries", "Jupiter": "Taurus"}),
    ("second_lord_in_lagna", False, "Aries", {"Venus": "Aries"}),
    ("eleventh_lord_well_placed", True, "Aries", {"Saturn": "Aquarius"}),
    # Exalted in the 8th house is enough.
    ("eleventh_lord_well_placed", True, "Pisces", {"Saturn": "Libra"}),
    ("eleventh_lord_well_placed", False, "Aries", {"Saturn": "Virgo"}),
    ("eleventh_with_benefic", True, "Aries",
     {"Saturn": "Cancer", "Jupiter": "Cancer"}),
    ("eleventh_with_benefic", False, "Aries",
     {"Saturn": "Cancer", "Mars": "Cancer"}),
    # Company in the 3rd house, which is no angle and no trine.
    ("eleventh_with_benefic", False, "Aries", {}),
    ("eleventh_in_second", True, "Aries",
     {"Saturn": "Taurus", "Venus": "Cancer", "Jupiter": "Cancer"}),
    ("eleventh_in_second", False, "Aries",
     {"Saturn": "Taurus", "Venus": "Cancer"}),
    # With Scorpio rising Jupiter is the 2nd lord and cannot join itself.
    ("eleventh_in_second", False, "Scorpio",
     {"Mercury": "Sagittarius", "Jupiter": "Aquarius"}),
    ("exchange_1_11", True, "Aries", {"Mars": "Aquarius", "Saturn": "Aries"}),
    ("exchange_1_11", False, "Aries", {"Mars": "Aquarius", "Saturn": "Leo"}),
    ("ninth_lord_in_ninth", True, "Aries", {"Jupiter": "Sagittarius"}),
    ("ninth_lord_in_ninth", False, "Aries", {"Jupiter": "Pisces"}),
    ("jupiter_ninth", True, "Libra",
     {"Jupiter": "Gemini", "Mercury": "Capricorn", "Venus": "Libra"}),
    # The lagna lord is debilitated in the 12th house.
    ("jupiter_ninth", False, "Libra",
     {"Jupiter": "Gemini", "Mercury": "Capricorn", "Venus": "Virgo"}),
    # The 9th lord is not in an angle.
    ("jupiter_ninth", False, "Libra",
     {"Jupiter": "Gemini", "Mercury": "Aquarius", "Venus": "Libra"}),
    ("three_in_ninth", True, "Aries",
     {"Jupiter": "Sagittarius", "Mercury": "Sagittarius",
      "Moon": "Sagittarius"}),
    ("three_in_ninth", False, "Aries",
     {"Jupiter": "Sagittarius", "Mercury": "Sagittarius"}),
    ("jupiter_moon_venus", True, "Aries",
     {"Jupiter": "Aquarius", "Moon": "Taurus", "Venus": "Sagittarius"}),
    ("jupiter_moon_venus", False, "Aries",
     {"Jupiter": "Aquarius", "Moon": "Taurus"}),
    ("join_2_11", True, "Aries", {"Venus": "Cancer", "Saturn": "Cancer"}),
    ("join_2_11", False, "Aries", {}),  # together, but in the 3rd house
    ("join_2_11", False, "Leo", {"Mercury": "Leo"}),  # one planet rules both
    ("second_angle_eleventh_trine", True, "Aries",
     {"Venus": "Cancer", "Saturn": "Scorpio"}),
    ("second_angle_eleventh_trine", False, "Aries",
     {"Venus": "Cancer", "Saturn": "Libra"}),
    # Jupiter and Venus both join or aspect the 2nd lord, here the Sun.
    ("second_angle_eleventh_trine", True, "Cancer",
     {"Sun": "Libra", "Venus": "Libra", "Jupiter": "Aries"}),
    ("second_angle_eleventh_trine", False, "Cancer",
     {"Sun": "Libra", "Venus": "Libra", "Jupiter": "Taurus"}),
    ("exchange_2_9", True, "Aries",
     {"Venus": "Sagittarius", "Jupiter": "Taurus"}),
    ("exchange_2_9", False, "Aries", {"Venus": "Sagittarius"}),
]


@pytest.mark.parametrize("rule, expected, lagna, places", RULE_CASES)
def test_old_rule(rule, expected, lagna, places):
    chart = simple_chart(lagna, **places)
    assert (rule in rule_ids(chart)) == expected


def test_rule_of_points(charts):
    """The 11th above the 10th and the 12th, and the lagna above the 12th."""
    seen = set()
    for chart in charts:
        points = house_points(chart)
        expected = min(points[11], points[1]) > points[12]
        if points[11] <= points[10]:
            expected = False
        assert ("sav_order" in rule_ids(chart)) == expected
        seen.add(expected)
    assert seen == {True, False}


def test_every_rule_is_tested_and_shown():
    tested = {"sav_order"}
    for rule, expected, _, _ in RULE_CASES:
        if expected:
            tested.add(rule)
    assert tested == set(WEALTH_RULES)
    assert len(WEALTH_RULES) == 17
    # The drawing and the table have the 17 rules and two kinds of Dhana yoga.
    assert set(wealth.rule_numbers()) == tested | {"dhana", "dhana_special"}


def test_printed_shares_are_roughly_right():
    """Counts 200 other random births. The printed ones come from 1,500."""
    others = random_charts(200, seed=5)
    counts = dict.fromkeys(WEALTH_RULES, 0)
    for chart in others:
        for rule in rule_ids(chart):
            counts[rule] += 1
    for rule, about in WEALTH_RULES.items():
        assert abs(counts[rule] / 2 - about["share"]) <= 12, rule


# --- Nothing contradicts anything ------------------------------------------

def strongest_point(report) -> str:
    """Gives the key point of the strongest stretch, in any of its forms."""
    return next(point for point in report.key_points
                if re.match("Strongest stretch |Your strongest six "
                            "months lie|It lies in your strongest", point))


def test_the_same_windows_everywhere(charts, reports, all_facts):
    """The named windows of timing_words are the same in the key points,
    the answer, the own chapters and the shared WHEN chapter."""
    for report, facts in zip(reports, all_facts):
        windows = facts["windows"]
        best = windows["strongest"]["stretch"].dates
        assert best == facts["timing"].best.dates
        assert f": {best}" in strongest_point(report)
        assert strongest_point(report) in report.key_points[:2]
        others = []
        if "another" in windows:
            another = windows["another"]["stretch"].dates
            others.append(another)
            assert any(line.startswith(
                f"{windows['another']['role']['name']}: {another}"
            ) for line in report.key_points)
        quiet = ()
        if "quiet" in windows:
            quiet = (windows["quiet"]["stretch"].dates,)
        # The tips of "Money strengths" and "The ways to earn" name a time
        # once: a next strongest stretch that shares months with the nearest
        # good stretch (named apart) gives way to it (wealth.good_dates).
        tips = others
        good = wealth.separate_good(facts)
        if "another" in windows and wealth.touches(
            windows["another"]["stretch"], good
        ):
            tips = [str(good.end)]
        for name, dates in (
            ("answer", (best, *others)),
            ("strengths", (best, *tips)),
            ("best", (best, *others)),
            ("careful", quiet),
            ("when", (best, *others, *quiet)),
            ("fits", (best, *tips)),
        ):
            text = " ".join(section_texts(find_section(report, name)))
            for wanted in dates:
                assert wanted in text, (name, wanted)


def test_the_nearest_good_stretch_comes_first(reports, all_facts):
    """The next good stretch leads the top box and the key points, unless
    the strongest stretch is open or near; then that one leads."""
    seen = set()
    for report, facts in zip(reports, all_facts):
        timing = facts["timing"]
        today = facts["book"]["today"]
        if strongest_is_soon(timing, today):
            seen.add("soon")
            assert report.highlight["big"] == timing.best.dates
            assert report.key_points[0].startswith("Strongest stretch")
            continue
        near = nearest_stretch(timing, today)
        if near is None:
            seen.add("none")
            assert report.highlight["big"] == timing.best.dates
            continue
        seen.add("near")
        assert report.key_points[0].startswith(
            "Your next good stretch for income:"
        )
        assert report.highlight["small"] == "Your next good stretch for income"
        assert str(near.end) in report.highlight["big"]
        assert timing.best.dates in report.highlight["note"]
        answer = find_section(report, "answer")
        assert answer["paragraphs"][0].startswith(
            "Your nearest good stretch for income runs from"
        )
    assert {"soon", "near"} <= seen


def test_best_and_careful_windows_are_what_the_text_says(all_facts):
    for facts in all_facts:
        timing = facts["timing"]
        scores = [month.score for month in timing.months]
        totals = []
        for start in range(55):
            totals.append(round(sum(scores[start:start + 6]), 1))
        assert totals[timing.best.first] == max(totals)
        free = []
        for start in range(55):
            from_best = abs(start - timing.best.first)
            from_second = abs(start - timing.second.first)
            if from_best >= 6 and from_second >= 6:
                free.append(totals[start])
        assert totals[timing.careful.first] == min(free)


def test_equal_ways_to_earn_are_called_equal(reports, all_facts):
    ties = 0
    for report, facts in zip(reports, all_facts):
        top = wealth.top_styles(facts)
        text = " ".join(section_texts(find_section(report, "fits")))
        if len(top) > 1:
            ties += 1
            assert "They count as equal." in text
        else:
            assert "fits you best" in text
        points = [row["points"] for row in facts["styles"]]
        assert points == sorted(points, reverse=True)
        for row in facts["styles"]:
            assert row["points"] == sum(worth for worth, _ in row["reasons"])
    assert ties


def test_places_that_slow_are_never_those_that_help(all_facts):
    """Saturn helps from the 3rd, 6th and 11th, and slows from five places."""
    for facts in all_facts:
        for window in facts["windows"].values():
            saturn = window["Saturn"]
            assert set(saturn["help_places"]) <= {3, 6, 11}
            assert set(saturn["slow_places"]) <= {12, 1, 2, 4, 8}
            assert set(window["Jupiter"]["help_places"]) <= {2, 5, 7, 9, 11}
            assert window["Jupiter"]["slows"] == 0


def test_leaks(charts, all_facts):
    for chart, facts in zip(charts, all_facts):
        leaks = facts["leaks"]
        assert 2 <= len(leaks) <= wealth.MOST_LEAKS
        weights = [item["weight"] for item in leaks]
        assert weights == sorted(weights, reverse=True)
        titles = [item["title"] for item in leaks]
        assert len(titles) == len(set(titles))
        more_out = facts["points"][12] > facts["points"][11]
        assert (words.MORE_OUT[0] in titles) == more_out


def test_an_open_window_is_not_prepared_a_month_before(reports, all_facts):
    seen = set()
    for report, facts in zip(reports, all_facts):
        text = " ".join(section_texts(find_section(report, "best")))
        is_open = facts["timing"].best.first == 0
        assert ("The window is open already" in text) == is_open
        seen.add(is_open)
    assert seen == {True, False}


# --- Wording ---------------------------------------------------------------

def test_the_required_sentence_stands_near_the_top_and_at_the_end(reports):
    assert wealth.NOT_ADVICE == EXACT
    assert wealth.REPORT.method_note == EXACT
    for report in reports:
        assert report.sections[1]["id"] == "limits"
        assert report.sections[1]["paragraphs"][0] == EXACT
        assert report.sections[-1]["id"] == "last"
        assert report.sections[-1]["paragraphs"][-1] == EXACT


def test_no_money_advice_no_amounts_and_no_hard_verses(reports):
    for report in reports:
        for name in OWN_SECTIONS:
            text = " ".join(section_texts(find_section(report, name)))
            text = text.replace(EXACT, "")
            found = MONEY_WORDS.search(text)
            assert found is None, (name, found.group())
        assert MONEY_WORDS.search(" ".join(report.key_points)) is None


def all_strings(value) -> list[str]:
    """Takes a table of the topic. Gives every text in it."""
    if isinstance(value, str):
        return [value]
    result = []
    if isinstance(value, dict):
        for item in value.values():
            result.extend(all_strings(item))
    elif isinstance(value, (list, tuple)):
        for item in value:
            result.extend(all_strings(item))
    return result


def test_the_word_tables_are_complete_and_clean():
    """Also the rare entries, which no random chart may show."""
    tables = (
        words.MONEY_STYLES, words.SAVING_BY_SIGN, words.INCOME_BY_LORD,
        words.HORA_WORDS, words.HORA_LEVELS, words.PLENTY_WORDS,
        words.LORD_WORDS, words.BEST_HOUSE, words.BEST_PLANET,
        words.SPENDING, words.SECOND_LORD_HARD, words.ELEVENTH_LORD_HARD,
        words.LIGHT_HOUSE, words.WEAK_PLENTY, words.MORE_OUT,
        words.FEW_HORAS, words.YEAR_IDEAS, words.DASHA_WORDS,
        words.GOOD_STEPS, words.CAREFUL_STEPS, words.INCOME_STYLES,
        WEALTH_RULES,
    )
    for table in tables:
        for text in all_strings(table):
            assert MONEY_WORDS.search(text) is None, text
            assert "  " not in text, text
            assert "—" not in text, text
            assert not re.search(r"\byou (should|must|will|have to)\b", text)
    assert len(words.MONEY_STYLES) == 12
    names = [style[0] for style in words.MONEY_STYLES.values()]
    assert len(set(names)) == 12
    assert set(words.SAVING_BY_SIGN) == set(SIGNS)
    for house in wealth.MONEY_HOUSES:
        assert set(words.LORD_WORDS[house]) == set(range(1, 13))
    for tone in ("good", "steady", "careful", "contacts"):
        assert len(set(words.YEAR_IDEAS[tone])) >= wealth.YEARS
    # Themes with a superlative or a push have a quieter version.
    for house in (1, 3, 5, 9, 10, 11):
        theme = words.MONTHS[house]
        assert theme.quiet and len(theme.quiet_try) == 2, house
        assert "most" not in theme.quiet and "best" not in theme.quiet
    for name in PLANET_NAMES:
        assert words.SPENDING[name]
        assert words.GOOD_STEPS[name]
        assert words.CAREFUL_STEPS[name]


# --- Drawings --------------------------------------------------------------

def taken_places(scene: dict) -> list[tuple]:
    """Takes a drawing. Gives (name, left, top, right, bottom) of its texts
    and planets."""
    result = []
    for shape in scene["shapes"]:
        if shape["shape"] == "words":
            assert shape["size"] >= SMALLEST_TEXT
            width = stringWidth(
                printable(shape["words"]), BOLD if shape["bold"] else BODY,
                shape["size"],
            )
            left = shape["x"]
            if shape["side"] == "middle":
                left -= width / 2
            elif shape["side"] == "end":
                left -= width
            result.append((
                shape["words"], left, shape["y"] - shape["size"] * 0.72,
                left + width, shape["y"],
            ))
        elif shape["shape"] == "planet":
            half = shape["size"] * 0.42
            result.append((
                shape["name"], shape["x"] - half, shape["y"] - half,
                shape["x"] + half, shape["y"] + half,
            ))
    return result


def test_texts_and_planets_never_overlap_or_leave_a_drawing(all_facts):
    for facts in all_facts:
        for draw in OWN_DRAWINGS:
            scene = draw(facts)
            assert scene["width"] == WIDTH
            assert len(scene["alt"]) > 20
            places = taken_places(scene)
            for number, first in enumerate(places):
                name, left, top, right, bottom = first
                assert 0 <= left and right <= WIDTH, (draw.__name__, name)
                assert 0 <= top and bottom <= scene["height"], name
                for other in places[number + 1:]:
                    apart = (
                        right <= other[1] or other[3] <= left
                        or bottom <= other[2] or other[4] <= top
                    )
                    assert apart, (draw.__name__, name, other[0])


def test_drawings_show_the_calculated_numbers(main_facts):
    stacks = wealth.stacks_scene(main_facts)
    assert stacks["alt"] == (
        "Comes in, 11th house: support count 33, Stays, 2nd house: support "
        "count 24, Goes out, 12th house: support count 26."
    )
    coins = wealth.coins_scene(main_facts)
    assert coins["alt"] == "Rules found in this chart: 1, 2 and 5."
    calendar = wealth.calendar_scene(main_facts)
    points = [
        shape for shape in calendar["shapes"] if shape["shape"] == "circle"
    ]
    assert len(points) == 5 + 0 + 6 + 12 + 8  # months with Jupiter, by year


# --- The top of the report -------------------------------------------------

def test_key_points_and_focus(reports):
    for report in reports:
        assert 4 <= len(report.key_points) <= 7
        for line in report.key_points:
            assert 40 <= len(line) <= 120, line
        assert 2 <= len(report.focus) <= 4
        for planet in report.focus:
            assert 10 <= len(planet["why"]) <= 90, planet["why"]


# --- The fixes of this round -----------------------------------------------

@pytest.mark.parametrize("band, jupiter_months, tone", [
    ("stronger", 12, "good"), ("stronger", 0, "good"),
    ("ordinary", 12, "steady"), ("ordinary", 0, "steady"),
    ("quieter", 6, "contacts"), ("quieter", 12, "contacts"),
    ("quieter", 5, "careful"), ("quieter", 0, "careful"),
])
def test_year_tone_reads_score_and_jupiter_together(
    band, jupiter_months, tone
):
    """Golden cases of the rule: a quieter year with Jupiter at a money door
    in half its months or more is a year of contacts and small wins."""
    assert wealth.year_tone(band, jupiter_months) == tone


def test_a_jupiter_year_is_never_the_year_of_the_roof(reports, all_facts):
    seen = set()
    for report, facts in zip(reports, all_facts):
        cards = find_section(report, "years")["cards"]
        for year, one_card in zip(facts["years"], cards):
            text = " ".join(one_card["paragraphs"])
            seen.add(year["tone"])
            if sum(year["visited"]):
                assert words.ROOF_IDEA not in text, year
            if year["tone"] == "contacts":
                assert year["band"] == "quieter"
                assert sum(year["visited"]) >= wealth.JUPITER_YEAR
        bridges = sum(
            words.JUPITER_QUIET_YEAR in " ".join(one_card["paragraphs"])
            for one_card in cards
        )
        tones = [year["tone"] for year in facts["years"]]
        assert bridges == ("contacts" in tones)
    assert seen == {"good", "steady", "careful", "contacts"}


def test_main_chart_years_and_roles(main_facts):
    tones = [(year["band"], sum(year["visited"]), year["tone"])
             for year in main_facts["years"]]
    assert tones == [
        ("stronger", 5, "good"), ("quieter", 0, "careful"),
        ("quieter", 6, "contacts"), ("ordinary", 12, "steady"),
        ("quieter", 8, "contacts"),
    ]
    windows = main_facts["windows"]
    assert [(key, window["stretch"].dates)
            for key, window in windows.items()] == [
        ("strongest", "December 2026 to May 2027"),
        ("quiet", "May 2028 to October 2028"),
        ("another", "November 2029 to April 2030"),
    ]
    assert wealth.roles_line(main_facts) == (
        "The Moon is your door of income (lord of your 11th house) and is "
        "the firmest of your money planets, and Venus carries the most ties "
        "to income."
    )
    assert wealth.dasha_proof(main_facts) == (
        "Scores from your running dashas, now Mercury and Moon, with Jupiter "
        "and Saturn in the sky"
    )


def test_the_proof_of_the_years_names_the_real_dashas(reports, all_facts):
    for report, facts in zip(reports, all_facts):
        proof = find_section(report, "years")["facts"][0]
        running = facts["book"]["running"]
        assert "two running dasha planets, Jupiter and Saturn" not in proof
        if len(running) >= 2:
            maha, antar = running[0]["lord"], running[1]["lord"]
            assert f"now {maha} and {antar}" in proof


def test_jupiter_stays_agree_with_the_months(reports, all_facts):
    """A stay at a money door in quieter months gets the bridge sentence,
    and the question about prices names the first stay in stronger months,
    else in ordinary ones, never one that touches the quietest stretch."""
    bridged = 0
    for report, facts in zip(reports, all_facts):
        visits = find_section(report, "visits")
        text = " ".join(visits["paragraphs"])
        doors = [stay for stay in facts["visits"] if stay["words"]]
        quiet = [stay for stay in doors if stay["band"] == "quieter"]
        assert (words.JUPITER_QUIET_STAY in text) == bool(quiet)
        bridged += bool(quiet)
        avoid = facts["windows"].get("quiet")
        better = []
        for band in ("stronger", "ordinary"):
            for stay in doors:
                first, last = wealth.stay_places(facts["timing"], stay)
                touches = avoid is not None and overlaps(
                    avoid["stretch"].first, avoid["stretch"].length,
                    first, last,
                )
                if stay["band"] == band and not touches:
                    better.append(stay)
        helps = visits["helps"][0]
        assert ("priced fairly" in helps) == bool(better)
        if better:
            assert wealth.stay_dates(better[0]) in helps
        for row, stay in zip(visits["table"]["rows"], facts["visits"]):
            assert row[-1] == stay["band"]
    assert bridged


def test_strengths_open_with_the_roles_of_the_money_planets(
    reports, all_facts
):
    for report, facts in zip(reports, all_facts):
        first = find_section(report, "strengths")["paragraphs"][0]
        door = facts["rooms"][11]["lord"]
        assert "door of income" in first and door in first
        assert facts["strongest"] in first
        for name in facts["most_ties"]:
            assert name in first
        assert f"{door} is your door of income" in " ".join(report.key_points)


def test_the_planets_chapter_has_only_planets_with_ties(all_facts):
    for facts in all_facts:
        links = facts["book"]["links"]
        for planet in facts["book"]["planets"]:
            assert link_total(links[planet["name"]]) > 0, planet["name"]


def test_freelancers_are_spoken_to(reports, all_facts):
    """Verbs come in pairs, and a steady salary also reads for the self
    employed."""
    salaried = 0
    for report, facts in zip(reports, all_facts):
        fits = find_section(report, "fits")["paragraphs"][0]
        tops = [row["planet"] for row in wealth.top_styles(facts)]
        assert (words.ANCHOR_CLIENTS in fits) == ("Sun" in tops)
        salaried += "Sun" in tops
        answer = " ".join(section_texts(find_section(report, "answer")))
        assert "your rate or your pay" in answer
        assert "clients or employer" in answer
    assert salaried
    assert "ask for a raise" in words.YEAR_IDEAS["good"][0]
    assert "client or the person who decides" in words.MONTHS[10].move[0]


def test_tied_ways_to_earn_are_named_in_the_key_points(reports, all_facts):
    ties = 0
    for report, facts in zip(reports, all_facts):
        tops = wealth.top_styles(facts)
        line = wealth.earn_line(facts)
        for row in tops[:2]:
            assert row["name"].lower() in line.lower()
        if len(tops) > 2:
            ties += 1
            assert "tie for first" in line
    assert ties


def test_money_houses_have_money_names(reports):
    for report in reports:
        headings = [item["heading"] for item in report.sections]
        assert "Your 5th house: judgement, skill and ideas" in headings
        assert "Your 11th house: income and gains" in headings
        d9 = find_section(report, "d9")["heading"]
        assert "for staying power" in d9


def test_scales_have_their_own_names(reports):
    """House points are a support count, ways to earn a fit score, and no
    running text prints a month score below 1."""
    for report in reports:
        table = find_section(report, "map")["table"]
        assert table["head"][-1] == "Support count"
        fits = find_section(report, "fits")["table"]
        assert fits["head"][-1] == "Fit score"
        for name in ("answer", "best", "careful"):
            item = find_section(report, name)
            text = " ".join(item["paragraphs"])
            assert not re.search(r"\b0\.\d", text), (name, text)


def test_no_month_of_a_good_stretch_is_called_the_least(all_facts):
    """In 4 of 10 charts a year card gave "its least" to months that the same
    book recommends as a good stretch."""
    outside = 0
    for facts in all_facts:
        good = wealth.good_months(facts)
        assert len(good) >= 6
        for year in facts["years"]:
            text = wealth.extreme_months(year, good)
            outside += "Outside the good stretches" in text
            lows = [
                month.month for month in year["months"]
                if month.month in good
                and month.score == min(m.score for m in year["months"])
            ]
            if lows and "its least" in text:
                least = text.partition("its least comes in ")[2]
                others = [
                    month.month for month in year["months"]
                    if month.month not in good
                ]
                named = [
                    run for start in range(len(others))
                    for run in [others[start:start + n]
                                for n in range(1, len(others) + 1)]
                    if wealth.runs_text(run) in least
                ]
                assert named, text
                assert "Outside" in text
    assert outside > 5


def test_months_of_a_year_are_named_in_runs():
    """Eight month names in a list are hard to read, so the months of a
    year card that lie in a row are written as one span."""
    months = [
        Month(2030, 12), Month(2031, 1), Month(2031, 2), Month(2031, 6),
        Month(2031, 7), Month(2031, 8), Month(2031, 9), Month(2031, 10),
    ]
    assert wealth.runs_text(months) == (
        "December 2030 to February 2031 and June to October 2031"
    )
    assert wealth.runs_text(
        [Month(2028, 12), Month(2029, 4), Month(2029, 5), Month(2029, 6)]
    ) == "December 2028 and April to June 2029"
    assert wealth.runs_text([Month(2031, 3), Month(2031, 11)]) == (
        "March and November 2031"
    )
    assert wealth.runs_text([Month(2031, 3), Month(2031, 4)]) == (
        "March and April 2031"
    )
    # Two months in a row stay two names, so "and" is not used twice.
    assert wealth.runs_text(
        [Month(2026, 12), Month(2027, 1), Month(2027, 11)]
    ) == "December 2026, January 2027 and November 2027"
    assert wealth.runs_text(
        [Month(2030, 10), Month(2030, 11), Month(2031, 2), Month(2031, 3),
         Month(2031, 4)]
    ) == "October 2030, November 2030 and February to April 2031"


def test_the_strength_of_rahu_and_ketu_names_their_sign_lord(reports):
    """The window text may say that Rahu acts for the planet in its sign,
    so the proof names the sign lord as the source of its strength."""
    for report in reports:
        for name in ("best", "careful"):
            for line in find_section(report, name)["facts"]:
                assert not re.match(r"(Rahu|Ketu) is read through", line)
                if "read through" in line:
                    assert "strength is read through its sign lord" in line


def test_quieter_best_months_are_never_called_the_most_support(
    reports, all_facts
):
    """When even the best months of the coming year are quieter for this
    person, the first key point calls them the least quiet, for preparing,
    and never "the most support", which every month card would contradict
    (second customer read: charts 0, 9 and 22 of seed 77 and the sample)."""
    seen = 0
    for report, facts in zip(reports, all_facts):
        timing = facts["timing"]
        today = facts["book"]["today"]
        first = report.key_points[0]
        if strongest_is_soon(timing, today):
            continue
        if nearest_stretch(timing, today) is not None:
            assert first.startswith("Your next good stretch for income: ")
            assert " of 10)." in first
            continue
        run = best_months_of_year(coming_year(timing, today))
        if run and run_is_quieter(timing, run):
            seen += 1
            assert first.startswith("Your next 12 months are quieter for you;")
            assert "least quiet, good for preparing" in first
            answer = " ".join(find_section(report, "answer")["paragraphs"])
            assert "are the least quiet, good for preparing" in answer
        assert "most support" not in first or not run_is_quieter(timing, run)
    assert seen


def test_the_most_support_needs_an_ordinary_or_stronger_average():
    """Golden case on made-up scores: 2.1 in a range from 0.8 to 5.6 lies in
    the lowest third (up to 2.4), so those months are quieter; 3.0 is not."""
    from vama.topic_timing import ScoredMonth, Timing, level_of, make_stretch
    scores = [0.8, 5.6] + [2.1] * 4
    months = [ScoredMonth(Month(2027, 1) + place, score, level_of(score))
              for place, score in enumerate(scores)]
    stretch = make_stretch(months, 0, 6)
    timing = Timing(tuple(months), stretch, stretch, stretch)
    assert band_of(timing, 2.1) == "quieter"
    assert run_is_quieter(timing, months[2:6])
    assert not run_is_quieter(timing, [months[1], months[2]])


def test_stronger_months_with_a_cost_house_keep_income_in_front(reports):
    """A stronger month opens "for income", and its Sun theme in the 6th,
    8th or 12th house uses the stronger version, so that the month does not
    read as strong for spending."""
    strong_themes = {words.MONTHS[house].strong for house in (6, 8, 12)}
    assert all(strong_themes)
    seen = 0
    for report in reports:
        for card in find_section(report, "year-months")["cards"]:
            first = card["paragraphs"][0]
            assert "for this theme" not in first
            if not card["tag"].startswith("stronger"):
                continue
            assert re.search(
                r"months for income(\.$|, in the antardasha of|, with the same "
                r"support as|, with (a little )?(more|less) support than)",
                first,
            ), first
            texts = set(card["paragraphs"])
            for house in (6, 8, 12):
                assert words.MONTHS[house].theme not in texts
            seen += bool(texts & strong_themes)
    assert seen


def test_window_proofs_and_year_drawing_say_under_1(reports):
    """Scores below 1 read "under 1" in the proof lines too."""
    for report in reports:
        for name in ("best", "careful"):
            for line in find_section(report, name)["facts"]:
                assert not re.search(r"\b0\.\d out of 10", line)
        year = find_section(report, "year-months")
        for line in year["facts"]:
            assert not re.search(r"\b20\d\d 0\.\d\b", line)


def test_the_strongest_key_point_names_what_comes_close(reports):
    """The vague "nearby half-years come close" is gone: the key point names
    a close stretch or the span of almost equal months, or nothing."""
    for report in reports:
        line = strongest_point(report)
        assert "nearby half-years" not in line
        assert len(line) <= wealth.SHORT_KEY_POINT


def test_two_stretches_that_share_months_are_put_together(
        reports, all_facts):
    """"Next good stretch: July to November (6.9)" and "Strongest stretch:
    June to November (6.7)" read like a mistake. The second line now says
    which of the two lies in the other."""
    seen = set()
    for report, facts in zip(reports, all_facts):
        first, second = report.key_points[:2]
        if not first.startswith("Your next good stretch for income: "):
            continue
        today = facts["book"]["today"]
        near = wealth.nearest_stretch(facts["timing"], today)
        if near is None:
            continue
        best = facts["timing"].best
        near_months = set(range(near.first, near.first + near.length))
        best_months = set(range(best.first, best.first + best.length))
        if best_months <= near_months:
            assert second.startswith("Your strongest six months lie within")
        elif near_months <= best_months:
            assert second.startswith("It lies in your strongest six months")
        else:
            assert re.match("Strongest stretch (for income|of six months): ",
                            second)
        seen.add(second.split(":")[0])
    assert len(seen) == 4


def test_a_short_stretch_above_the_strongest_one_is_explained():
    """"Next good stretch: December to March (6.5)" above "Strongest stretch:
    September to February (6.4)" read like a mistake in one report of five.
    The strongest stretch is counted over six months in a row, and the first
    page and the answer now say so where the numbers would look wrong."""
    higher = within = 0
    for number, chart in enumerate(random_charts(60, seed=505)):
        facts = wealth.calculate(chart, NOW)
        report = make_report(wealth.REPORT, chart, number)
        first, second = report.key_points[:2]
        answer = " ".join(section_texts(find_section(report, "answer")))
        found = re.match(r"Your next good stretch for income: .*"
                         r"\((\d\.\d) of 10\)", first)
        strongest = re.match(r"Strongest stretch (for income|of six months): "
                             r".*?\((\d\.\d) of 10", second)
        if found and strongest:
            is_higher = float(found.group(1)) > float(strongest.group(2))
            assert (strongest.group(1) == "of six months") == is_higher
            assert ("counted over six months in a row" in answer) == is_higher
            note = report.highlight["note"]
            assert ("Strongest stretch of six months: " in note) == is_higher
            higher += is_higher
        elif wealth.shorter_is_higher(facts):
            assert second.startswith("It lies in your strongest six months")
            assert "the best part of your strongest stretch" in answer
            within += 1
    assert higher >= 5 and within


def test_the_method_and_card_use_the_shared_window_names():
    """The method explains the nearest good stretch, and neither it nor the
    shop card names the old best, second or careful window."""
    method = " ".join(wealth.METHOD_TEXT)
    assert "careful window" not in method
    assert "nearest good stretch" in method
    assert "The strongest stretch is the half-year" in method
    card = " ".join([wealth.REPORT.details, *wealth.REPORT.inside])
    assert "careful" not in card
    assert "strongest and quietest" in card


def test_a_planet_in_a_money_house_is_not_without_a_tie(reports, all_facts):
    """"Mars has no direct tie to your money houses" stood in the chapter on
    the strongest stretch while Mars sat in the 2nd house of savings: only
    the 11th house gives points for the planets in it."""
    named = plain = 0
    for report, facts in zip(reports, all_facts):
        book = facts["book"]
        for name in ("best", "careful"):
            text = " ".join(section_texts(find_section(report, name)))
            for words_ in re.findall(
                r"([A-Z][\w ,]*?) ha(?:s|ve) no direct tie to your money",
                text,
            ):
                for planet in PLANET_NAMES:
                    if re.search(rf"\b{planet}\b", words_):
                        plain += 1
                        assert wealth.unscored_place(book, planet) == ""
            for planet, place in re.findall(
                r"(\w+) ((?:sits in|rules) your \w+ house of [\w ,]+), "
                "which our count gives no points",
                text,
            ):
                named += 1
                assert not book["links"][planet]
                assert wealth.unscored_place(book, planet) == place
    assert named > 2 and plain > 10
