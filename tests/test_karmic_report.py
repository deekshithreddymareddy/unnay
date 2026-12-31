"""The Rahu and Ketu report: the Atmakaraka, the returns and the words.

The expected values of the main chart were worked out by hand from its degrees.
The Atmakaraka, the D9 signs and the returns are also compared with PyJHora,
whose answers are saved in pyjhora/karmic.json.
"""

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from book_checks import (
    NOW, all_lines, check_banned_phrases, check_drawing_notes,
    check_no_age_for_ai, check_on_topic, check_report, find_section,
    make_report, random_charts, table_sentences,
)
from made_up_charts import main_chart, simple_chart

from vama import calculate_chart, ephemeris, sky
from vama.constants import SIGNS
from vama.karakas import find_atmakaraka, find_karakamsha
from vama.navamsa import navamsa_sign_index
from vama.reports import karmic
from vama.reports.base import build_request, section_texts
from vama.reports.checks import find_problems
from vama.reports.timing_words import OLDEST_AGE
from vama.reports.topics.karmic import (
    ATMAKARAKA, EASY_PRACTICE, HOUSE_AXES, KARAKAMSHA, MONTHS,
    PATTERN_STEPS, SIGN_AXES, make_topic,
)

PYJHORA = json.loads(
    (Path(__file__).parent / "pyjhora" / "karmic.json").read_text("utf-8")
)
CORE = {"answer", "easy", "learning", "pattern", "manner", "manner-daily"}
OWN_DRAWINGS = 7


def chart_of(birth: dict):
    """Takes a birth from the saved file. Gives our chart for it."""
    return calculate_chart(
        datetime.fromisoformat(birth["local_time"]), birth["latitude"],
        birth["longitude"], tz=birth["tz"],
    )


@pytest.fixture(scope="module")
def main_facts():
    """Gives the facts of the made-up person from Mysuru."""
    return karmic.calculate(main_chart(), NOW)


@pytest.fixture(scope="module")
def main_report():
    """Gives the finished report of the made-up person from Mysuru."""
    return make_report(karmic.REPORT, main_chart())


@pytest.fixture(scope="module")
def made():
    """Gives (facts, report) for 40 random adults."""
    results = []
    for number, chart in enumerate(random_charts(40)):
        facts = karmic.calculate(chart, NOW)
        results.append((facts, make_report(karmic.REPORT, chart, number)))
    return results


# --- Every chart -----------------------------------------------------------

def test_every_report_is_complete(made):
    for _, report in made:
        check_report(report)


def test_very_old_and_very_young_people_get_a_full_report():
    # The dasha cycle has 120 years. At 18 nobody has had a full return yet.
    births = (
        datetime(1904, 2, 2, 3, 0), datetime(1932, 7, 9, 23, 5),
        datetime(2008, 12, 1, 4, 30),
    )
    for birth in births:
        chart = calculate_chart(birth, 19.076, 72.8777, tz="Asia/Kolkata")
        check_report(make_report(karmic.REPORT, chart))


def test_the_first_birth_year_of_the_form_works():
    # All dashas of 1900 are over, so the chapters name days of the sky.
    birth = datetime(1900, 2, 2, 3, 0)
    chart = calculate_chart(birth, 19.076, 72.8777, tz="Asia/Kolkata")
    report = make_report(karmic.REPORT, chart)
    assert report.words > 5000
    assert find_section(report, "hosts")["when"]


# --- The made-up person from Mysuru ----------------------------------------

def test_the_axis_of_the_main_chart(main_facts):
    rahu, ketu = main_facts["rahu"], main_facts["ketu"]
    assert (rahu["sign"], rahu["house"]) == ("Aquarius", 6)
    assert (rahu["star"], rahu["pada"], rahu["star_lord"]) == (
        "Dhanishta", 3, "Mars",
    )
    assert (ketu["sign"], ketu["house"]) == ("Leo", 12)
    assert (ketu["star"], ketu["pada"], ketu["star_lord"]) == (
        "Magha", 1, "Ketu",
    )
    assert rahu["company"] == []
    assert [row["planet"] for row in ketu["company"]] == ["Sun", "Mars"]
    assert rahu["third"] == ketu["third"] == 1


def test_the_hosts_of_the_main_chart(main_facts):
    # Saturn sits in Jupiter's sign, Jupiter in Mercury's, Mercury in its own.
    assert main_facts["rahu"]["chain"] == {
        "planets": ["Saturn", "Jupiter", "Mercury"], "end": ["Mercury"],
    }
    assert main_facts["ketu"]["chain"] == {
        "planets": ["Sun"], "end": ["Sun"],
    }


def test_the_planet_of_the_soul_of_the_main_chart(main_facts):
    soul = main_facts["soul"]
    assert soul.planets == ("Venus",)
    ranking = [row.planet for row in soul.ranking]
    assert ranking == [
        "Venus", "Mars", "Moon", "Sun", "Mercury", "Saturn", "Jupiter",
    ]
    # Rahu at 0 degrees 56 minutes has 29 degrees 4 minutes from the end.
    assert soul.rahu_degree == pytest.approx(29.066, abs=0.001)
    assert soul.rahu_would_win
    assert not soul.moon_is_close
    planet, karakamsha = main_facts["karakamshas"][0]
    assert planet == "Venus"
    assert SIGNS[karakamsha.sign_index] == "Virgo"
    assert karakamsha.companions == ("Sun",)


def test_the_returns_of_the_main_chart(main_facts):
    rows = [(row["full"], row["date"]) for row in main_facts["returns"]]
    assert rows == [
        (False, "25 December 1998"), (True, "12 April 2008"),
        (False, "31 July 2017"), (True, "18 November 2026"),
        (False, "7 March 2036"), (True, "24 June 2045"),
    ]
    assert main_facts["returns"][1]["age"] == "18 years and 7 months"
    assert karmic.coming_return(main_facts["returns"], True)["number"] == 6
    assert karmic.coming_return(main_facts["returns"], False)["number"] == 5


def test_the_seasons_of_the_main_chart(main_facts):
    rows = []
    for row in main_facts["seasons"]:
        rows.append((row["sign"], row["house"], row["ketu_house"]))
    assert rows == [
        ("Capricorn", 5, 11), ("Sagittarius", 4, 10), ("Scorpio", 3, 9),
        ("Libra", 2, 8), ("Virgo", 1, 7), ("Leo", 12, 6),
    ]
    assert main_facts["seasons"][0]["end"] == "24 June 2028"
    assert main_facts["seasons"][5]["meets"] == "half return"


def test_the_dashas_of_the_main_chart(main_facts):
    rahu = main_facts["rahu"]["periods"]
    ketu = main_facts["ketu"]["periods"]
    # The next Rahu mahadasha would begin after the age of 90.
    assert rahu["mahadasha"] is None
    assert rahu["past"]["inside"] == "Saturn"
    coming = [(row["inside"], row["start"]) for row in rahu["coming"]]
    assert coming == [
        ("Mercury", "23 October 2028"), ("Ketu", "28 March 2039"),
        ("Venus", "27 June 2050"),
    ]
    assert rahu["short"][0]["start"] == "17 November 2027"
    assert ketu["mahadasha"]["start"] == "27 April 2036"
    assert ketu["mahadasha"]["end"] == "28 April 2043"
    assert ketu["short"][0]["antar"] == "Moon"


def test_both_ends_of_the_main_chart_are_compared(main_facts):
    ends = main_facts["ends"]
    values = [(row["Rahu"], row["Ketu"]) for row in ends["rows"]]
    assert values == [(32, 26), (3, 2), (0, 2)]
    assert ends["wins"] == {"Rahu": 2, "Ketu": 1}
    assert ends["better"] == "Rahu"


def test_the_topic_follows_the_axis():
    rules = make_topic(6, ("Venus",)).rules
    points = {house: row[0] for house, row in rules.houses.items()}
    assert points == {6: 4, 12: 2, 9: 1, 5: 1}
    assert {name: row[0] for name, row in rules.planets.items()} == {
        "Rahu": 2, "Ketu": 2, "Venus": 2,
    }
    # Houses 9 and 5 are skipped when the axis already has them.
    for house in range(1, 13):
        points = make_topic(house, ("Moon",)).rules.houses
        assert len(points) == 4
        assert points[house][0] == 4
        assert points[karmic.opposite(house)][0] == 2


def test_the_main_report_says_what_was_calculated(main_report):
    soul = " ".join(section_texts(find_section(main_report, "atmakaraka")))
    assert "Venus" in soul and "Rahu" in soul and "eight" in soul
    returns = find_section(main_report, "node-returns")
    assert "7 March 2036" in str(returns) and "24 June 2045" in str(returns)
    assert main_report.highlight["big"] == "From house 12 to house 6"


# --- Single rules ----------------------------------------------------------

def test_the_degree_inside_the_sign_decides():
    chart = simple_chart(
        "Aries", Sun=("Aries", 29), Moon=("Pisces", 28), Rahu=("Leo", 5)
    )
    soul = find_atmakaraka(chart)
    assert soul.planets == ("Sun",)
    assert not soul.rahu_would_win  # 25 degrees from the end
    # The last part of a sign is in the ninth sign from its first one.
    assert SIGNS[find_karakamsha(chart, "Sun").sign_index] == "Sagittarius"


def test_rahu_is_counted_backwards_and_never_takes_the_place():
    chart = simple_chart("Aries", Sun=("Aries", 20), Rahu=("Leo", 5))
    soul = find_atmakaraka(chart)
    assert soul.planets == ("Sun",)
    assert soul.rahu_would_win


def test_two_planets_share_the_place_only_to_the_second_of_arc():
    equal = simple_chart("Aries", Mars=("Leo", 25.5), Venus=("Aries", 25.5))
    assert set(find_atmakaraka(equal).planets) == {"Mars", "Venus"}
    one_second = 1 / 3600
    near = simple_chart(
        "Aries", Mars=("Leo", 25.5), Venus=("Aries", 25.5 + 1.1 * one_second)
    )
    assert find_atmakaraka(near).planets == ("Venus",)


def test_a_close_moon_is_mentioned():
    close = simple_chart("Aries", Moon=("Leo", 25.2), Sun=("Leo", 25.4))
    assert find_atmakaraka(close).moon_is_close
    far = simple_chart("Aries", Moon=("Leo", 25.2), Sun=("Leo", 25.6))
    assert not find_atmakaraka(far).moon_is_close


def test_the_chain_of_hosts_can_end_in_a_circle():
    chart = simple_chart(
        "Aries", Rahu="Leo", Sun="Aries", Mars="Taurus", Venus="Scorpio"
    )
    assert karmic.host_chain(chart, "Rahu") == {
        "planets": ["Sun", "Mars", "Venus"], "end": ["Mars", "Venus"],
    }


def test_a_node_can_work_like_a_yogakaraka():
    # Rahu in the 10th house with Jupiter, lord of the 9th, for Aries rising.
    chart = simple_chart("Aries", Rahu="Capricorn", Jupiter="Capricorn")
    assert karmic.acts_as_yogakaraka(chart, "Rahu") == ["Jupiter"]
    # In the 9th house with Saturn, lord of the 10th.
    chart = simple_chart("Aries", Rahu="Sagittarius", Saturn="Sagittarius")
    assert karmic.acts_as_yogakaraka(chart, "Rahu") == ["Saturn"]
    # In the 3rd house no planet can do it.
    chart = simple_chart("Aries", Rahu="Gemini", Jupiter="Gemini")
    assert karmic.acts_as_yogakaraka(chart, "Rahu") == []
    # The lord of the node's own house is no second partner.
    chart = simple_chart("Aries", Rahu="Cancer", Moon="Cancer")
    assert karmic.acts_as_yogakaraka(chart, "Rahu") == []


def test_rahu_really_stands_there_on_the_day_of_a_return(made):
    for facts, _ in made[:15]:
        chart = calculate_chart(
            facts["birth"].replace(tzinfo=None), 20, 78, tz="Asia/Kolkata"
        )
        moments = [facts["birth"]]
        for row in facts["returns"]:
            node = "Rahu" if row["full"] else "Ketu"
            day = ephemeris.julian_day(sky.to_utc(row["moment"]))
            place = ephemeris.sidereal_longitude(day, "Rahu")
            wanted = chart.planets[node].point.longitude
            apart = (place - wanted + 180) % 360 - 180
            assert abs(apart) < 1e-5
            moments.append(row["moment"])
        for before, after in zip(moments, moments[1:]):
            years = (after - before) / timedelta(days=365.25)
            assert 9.29 < years < 9.31


def test_the_moment_of_a_return_itself():
    chart = main_chart()
    row = karmic.node_returns(chart, NOW)[3]
    rows = karmic.node_returns(chart, row["moment"])
    assert rows[3]["past"] and rows[3]["season_now"]
    assert karmic.coming_return(rows, True)["number"] == 6
    before = karmic.node_returns(chart, row["moment"] - timedelta(minutes=1))
    assert karmic.coming_return(before, True)["number"] == 4


# --- PyJHora ---------------------------------------------------------------

@pytest.mark.parametrize(
    "theirs", PYJHORA["charts"], ids=lambda row: row["birth"]["name"]
)
def test_pyjhora_agrees(theirs):
    chart = chart_of(theirs["birth"])
    soul = find_atmakaraka(chart)
    assert soul.planets == (theirs["atmakaraka_of_seven"],)
    rahu_wins = theirs["atmakaraka_of_eight"] == "Rahu"
    assert soul.rahu_would_win == rahu_wins
    karakamsha = find_karakamsha(chart, soul.planet)
    assert karakamsha.sign_index == theirs["karakamsha"]
    for node, key in (("Rahu", "rahu_d9"), ("Ketu", "ketu_d9")):
        longitude = chart.planets[node].point.longitude
        assert navamsa_sign_index(longitude) == theirs[key]

    ours = karmic.node_returns(chart, NOW)
    for row, their_text in zip(ours, theirs["returns_utc"]):
        their_time = datetime.fromisoformat(their_text + "+00:00")
        assert abs(row["moment"] - their_time) < timedelta(seconds=5)


def test_pyjhora_agrees_on_the_signs_that_rahu_enters():
    start = datetime(2026, 12, 8, tzinfo=timezone.utc)
    stays = sky.stays("Rahu", start, start + timedelta(days=11 * 365.25))
    theirs = PYJHORA["rahu_enters_utc"]
    assert len(theirs) == 6
    for stay, (sign, their_text) in zip(stays[1:], theirs):
        their_time = datetime.fromisoformat(their_text + "+00:00")
        assert stay.sign_index == sign
        assert abs(stay.start - their_time) < timedelta(seconds=5)


# --- Words -----------------------------------------------------------------

def test_all_axes_are_written_by_hand():
    assert set(HOUSE_AXES) == set(range(1, 13))
    assert set(SIGN_AXES) == set(range(12))
    assert len(set(KARAKAMSHA)) == 12
    assert len(ATMAKARAKA) == 7
    for table in (HOUSE_AXES, SIGN_AXES):
        seen = []
        for row in table.values():
            for value in row:
                assert value
                seen.append(str(value))
        # No two axes share a text.
        assert len(seen) == len(set(seen))


def test_old_beliefs_are_never_told_as_facts(made):
    shared = table_sentences()
    for _, report in made:
        # The shared meaning tables may say "a slow meeting may feel like
        # punishment"; only this book's own words are checked here.
        lines = [line for line in all_lines(report) if line not in shared]
        text = " ".join(lines)
        assert "In this tradition" in text
        # The one calm sentence that says the nodes are no punishment.
        assert karmic.CALM_WORDS in text
        text = text.replace(karmic.CALM_WORDS, "")
        assert not re.search(
            r"kala ?sarpa|soul contract|karmic debt|punish|dosha", text, re.I
        )
        # The method chapter may say that nobody can check a past life.
        for item in report.sections:
            if item["id"] in ("method", "reading"):
                continue
            words = " ".join(section_texts(item))
            assert not re.search(r"(past|previous|last) li(fe|ves)", words)


def test_the_modern_part_is_named(main_report):
    assert karmic.REPORT.method_label == "Partly a modern reading"
    method = " ".join(section_texts(find_section(main_report, "method")))
    for word in ("modern", "mean", "seven", "Parashara"):
        assert word in method, word


def test_only_the_core_may_be_rewritten(made):
    for _, report in made:
        marked = {item["id"] for item in report.sections if item["rewrite"]}
        assert marked == CORE


def test_sections_for_the_ai_hold_no_birth_details(made):
    # Rahu's exact degree or the date of a return gives away the birth date.
    for facts, _ in made:
        for item in karmic.build_text(facts)["sections"]:
            if not item["rewrite"]:
                continue
            request = str(build_request(item, 1))
            assert "°" not in request, item["id"]
            for row in facts["returns"]:
                assert row["date"] not in request, item["id"]
            birth = facts["birth"]
            assert f"{birth.day} {birth:%B} {birth.year}" not in request
            draft = "\n\n".join(item["paragraphs"])
            assert find_problems(draft, build_request(item, 1)) == []


def test_the_axis_is_the_same_in_every_chapter(made):
    for facts, report in made:
        rahu, ketu = facts["rahu"]["house"], facts["ketu"]["house"]
        assert ketu == karmic.opposite(rahu)
        assert report.highlight["big"] == f"From house {ketu} to house {rahu}"
        easy = find_section(report, "easy")
        learning = find_section(report, "learning")
        assert str(ketu) in easy["heading"]
        assert str(rahu) in learning["heading"]


def test_the_best_months_are_the_same_everywhere(made):
    window = re.compile(
        r"Most active months to practise your Rahu side \(.+?\): (.+?)\.$"
    )
    for _, report in made:
        found = []
        for line in report.key_points:
            found.extend(window.findall(line))
        assert len(found) == 1, report.key_points
        for section_id in ("answer", "when", "fits", "one-page"):
            item = find_section(report, section_id)
            assert found[0] in " ".join(section_texts(item)), section_id


# --- Drawings --------------------------------------------------------------

def own_scenes(facts: dict) -> list[dict]:
    """Gives the seven drawings that only this report has."""
    return [
        karmic.axis_scene(facts), karmic.balance_scene(facts),
        karmic.chain_scene(facts), karmic.d9_scene(facts),
        karmic.soul_scene(facts), karmic.life_scene(facts),
        karmic.seasons_scene(facts),
    ]


def test_own_drawings_stay_inside(made):
    for facts, _ in made:
        scenes = own_scenes(facts)
        assert len(scenes) == OWN_DRAWINGS
        for scene in scenes:
            assert scene["alt"]
            for shape in scene["shapes"]:
                if shape["shape"] == "planet":
                    half = shape["size"] / 2
                    assert half <= shape["x"] <= 320 - half
                    assert half <= shape["y"] <= scene["height"] - half
                if shape["shape"] != "words":
                    continue
                width = len(shape["words"]) * shape["size"] * 0.53
                left = shape["x"]
                if shape["side"] == "middle":
                    left -= width / 2
                elif shape["side"] == "end":
                    left -= width
                assert left > -2 and left + width < 322, shape["words"]
                assert shape["size"] >= 13
                assert 0 < shape["y"] < scene["height"], shape["words"]


def test_the_ages_of_the_returns_never_touch():
    # A person born in 1904 has fifteen returns on one line. Then only the
    # full returns get their age, and the line for today starts below them.
    birth = datetime(1904, 2, 2, 3, 0)
    chart = calculate_chart(birth, 19.076, 72.8777, tz="Asia/Kolkata")
    facts = karmic.calculate(chart, NOW)
    scene = karmic.life_scene(facts)
    ages = []
    for shape in scene["shapes"]:
        if shape["shape"] == "words" and shape["words"].isdigit():
            ages.append(shape)
    full = 0
    for row in facts["returns"]:
        if row["full"] and karmic.shows_age(row):
            full += 1
    assert len(ages) == full
    for before, after in zip(ages, ages[1:]):
        assert after["x"] - before["x"] >= karmic.LABEL_ROOM
    for shape in scene["shapes"]:
        if shape["shape"] == "line" and shape["look"] == "line-red":
            assert min(shape["y1"], shape["y2"]) > ages[0]["y"]


# --- The checks of this round (PLAN R-karmic) ------------------------------

def test_the_new_checks_hold_on_twenty_charts(made):
    for facts, report in made[:20]:
        check_banned_phrases(report)
        check_drawing_notes(report)
        check_on_topic(report, facts["book"]["topic"].keeps)
        check_no_age_for_ai(report)


def test_the_book_keeps_only_general_sentences():
    topic = make_topic(6, ("Venus",))
    assert topic.keeps == frozenset()
    assert not topic.marriage
    assert topic.names.bands == {
        "stronger": "most active", "ordinary": "active", "quieter": "quiet",
    }


def test_month_themes_with_a_push_have_a_quiet_form():
    for house, theme in MONTHS.items():
        assert not theme.theme.startswith("The Sun"), house
        if theme.quiet:
            assert len(theme.quiet_try) == 2, house
            assert "most" not in theme.quiet, house
    assert {1, 2, 3, 5, 6, 7, 10, 11} <= {
        house for house, theme in MONTHS.items() if theme.quiet
    }


def test_every_axis_has_its_summary_texts():
    assert set(PATTERN_STEPS) == set(EASY_PRACTICE) == set(range(1, 13))
    for steps in PATTERN_STEPS.values():
        assert len(steps) == 3
        for step in steps:
            assert step[0].isupper() and step.endswith(".")


def test_the_book_ends_with_one_page_before_the_method(made):
    for _, report in made[:10]:
        titles = [part["title"] for part in report.chapters]
        assert titles[-2:] == [karmic.ONE_PAGE, "How we worked this out"]
        page = find_section(report, "one-page")
        assert len(page["table"]["rows"]) == 3
        assert len(page["when"]) == 3 and len(page["helps"]) == 2
        text = " ".join(page["paragraphs"])
        # The exercise is named by its section, never by a page number.
        assert '"The short answer"' in text
        assert not re.search(r"\bpage \d", text)


def test_the_nodes_are_named_calmly(made):
    _, report = made[0]
    reading = find_section(report, "reading")
    assert karmic.CALM_WORDS in " ".join(reading["paragraphs"])
    assert not reading["rewrite"]


def test_node_periods_reach_25_years_at_most(made):
    horizon = NOW + timedelta(days=karmic.LOOK_YEARS * 365.25)
    for facts, report in made:
        for name in ("rahu", "ketu"):
            periods = facts[name]["periods"]
            for row in periods["coming"]:
                assert row["state"] == "now" or row["from"] < horizon
            row = periods["mahadasha"]
            if row is not None and row["state"] == "next":
                assert row["from"] < horizon
        # The lists of the cards begin no period after the horizon.
        for one_card in find_section(report, "node-periods")["cards"]:
            for named in one_card["lists"]:
                for item in named["items"]:
                    first = re.search(r"\b(\d{4}) to\b", item)
                    if first:
                        assert int(first.group(1)) <= horizon.year, item


def test_the_rule_of_the_third_is_only_named_in_range(made):
    for facts, report in made:
        for one_card in find_section(report, "node-periods")["cards"]:
            name = one_card["planet"]
            row = facts[name.lower()]["periods"]["mahadasha"]
            said = any("old rule" in words for words in one_card["paragraphs"])
            assert said == (row is not None and row["state"] != "past")


def test_a_rahu_mahadasha_soon_is_a_headline(made):
    checked = 0
    for facts, report in made:
        maha = facts["maha"]
        if maha is None:
            with pytest.raises(AssertionError):
                find_section(report, "node-maha")
            assert report.key_points[3].startswith("Planet of the soul")
            continue
        checked += 1
        name = maha["node"]
        item = find_section(report, "node-maha")
        assert item["chapter"] == "Your answer" and not item["rewrite"]
        text = " ".join(item["paragraphs"])
        assert "It is not read as a bad time." in text
        assert f"Your {name} mahadasha" in item["heading"]
        assert name in report.key_points[3]
        assert "mahadasha" in report.key_points[3]
        if name == "Rahu":
            learning = find_section(report, "learning")
            assert "Rahu mahadasha" in learning["when"][0]
    assert checked >= 3


def test_the_start_of_a_rahu_mahadasha_is_named_as_such():
    # Random charts whose Rahu mahadasha begins within three years.
    for facts, report in found_rahu_starts():
        maha = facts["maha"]
        row = maha["row"]
        assert row["state"] == "next"
        first = maha["first"]
        assert first["start"] == row["start"]
        lines = " ".join(section_texts(find_section(report, "node-maha")))
        assert "Rahu in Rahu" in lines
        changes = find_section(report, "when-next")
        cells = [cells[1] for cells in changes["table"]["rows"]]
        if any(cell.startswith("Rahu in Rahu") for cell in cells):
            assert "Rahu in Rahu, the start of your Rahu mahadasha" in cells
        old = f"The antardasha of Rahu begins on {row['start']}."
        assert old not in changes["when"]
        assert report.key_points[3].startswith(
            "New chapter: your Rahu mahadasha begins on"
        )


def found_rahu_starts() -> list:
    """Gives (facts, report) for random charts whose Rahu mahadasha begins
    within SOON_YEARS. At least one is found among the first 120.
    """
    found = []
    for number, chart in enumerate(random_charts(120, seed=5)):
        for maha in chart.dasha.mahadashas:
            if maha.lord != "Rahu":
                continue
            years = (maha.start - NOW) / timedelta(days=365.25)
            if 0 < years < karmic.SOON_YEARS:
                facts = karmic.calculate(chart, NOW)
                found.append(
                    (facts, make_report(karmic.REPORT, chart, number))
                )
        if len(found) == 2:
            break
    assert found
    return found


def test_the_third_of_the_mahadasha_by_the_old_rule():
    # Rahu in the 1st third of its sign gives most in the last third of its
    # dasha (BPHS 47.3-4, turned round for the nodes).
    for facts, _ in found_rahu_starts():
        maha = facts["maha"]
        row = maha["row"]
        third = (row["to"] - row["from"]) / 3
        place = {1: 2, 2: 1, 3: 0}[facts["rahu"]["third"]]
        start = row["from"] + place * third
        chart_zone = facts["birth"].tzinfo
        local = start.astimezone(chart_zone)
        assert maha["part"][0] == f"{local.day} {local:%B %Y}"


def test_quiet_months_name_the_short_periods_of_the_nodes(made):
    named = 0
    going_on = 0
    for facts, report in made[:15]:
        cards = find_section(report, "year-months")["cards"]
        before = []
        for one_card, row in zip(cards, facts["book"]["year"]):
            lead = one_card["paragraphs"][0]
            assert lead.startswith(str(row["month"]))
            parts = karmic.focus_in(facts, row["month"])
            for part in parts:
                dated = f"a short {part['node']} focus {part['span']}"
                if dated in lead:
                    named += 1
                    continue
                # The card before gives the dates of the same period.
                assert parts == before, lead
                assert f"the short {part['node']} focus" in lead
                assert re.search(r"focus (?:goes|go) on\.$", lead), lead
                going_on += 1
            before = parts
            if not parts:
                assert "focus" not in lead
    assert named and going_on


def test_span_words():
    chart = main_chart()
    zone = chart.local_time.tzinfo
    one = datetime(2027, 1, 2, 12, tzinfo=zone)
    assert karmic.span_words(chart, one, one + timedelta(days=19)) == (
        "from 2 to 21 January"
    )
    assert karmic.span_words(chart, one, one + timedelta(days=40)) == (
        "from 2 January to 11 February 2027"
    )
    assert karmic.span_words(chart, one, one + timedelta(days=365)) == (
        "from 2 January 2027 to 2 January 2028"
    )


def test_no_coming_age_above_the_limit():
    # A person of 70 has returns ahead at about 75 to 89. Their ages stay
    # out of the table, the cards and the drawing.
    birth = datetime(1956, 6, 1, 6, 0)
    chart = calculate_chart(birth, 19.076, 72.8777, tz="Asia/Kolkata")
    facts = karmic.calculate(chart, NOW)
    report = make_report(karmic.REPORT, chart)
    returns = find_section(report, "node-returns")
    hidden = [row for row in facts["returns"] if not karmic.shows_age(row)]
    assert hidden
    for row in hidden:
        assert row["years_old"] > OLDEST_AGE
        for cells in returns["table"]["rows"]:
            if cells[1] == row["date"]:
                assert cells[2] == "-"
        for one_card in returns["cards"]:
            if row["date"] in one_card["title"]:
                assert one_card["tag"] == ""


def test_own_drawings_have_legends_and_named_planets(made):
    facts, _ = made[0]
    for scene in own_scenes(facts):
        texts = [scene["note"]] + [
            shape["words"] for shape in scene["shapes"]
            if shape["shape"] == "words"
        ]
        for words in texts:
            assert not re.search(
                r"\b(white|light|dark|navy|blue|black|cream)\b", words, re.I
            ), (scene["title"], words)
    soul = karmic.soul_scene(facts)
    labels = [entry["label"] for entry in soul["legend"]]
    assert "Rahu, counted only by some schools" in labels
    names = {shape["words"] for shape in soul["shapes"]
             if shape["shape"] == "words"}
    for row in facts["soul"].ranking:
        assert row.planet[:3] in names
    life = karmic.life_scene(facts)
    looks = {entry["look"] for entry in life["legend"]}
    assert {"pale", "ink", "line-red", "marigold", "open"} <= looks


def test_the_core_pages_differ_between_charts(made):
    # Two charts with the same axis still get different core pages, from
    # the company of the nodes, their hosts and the Atmakaraka.
    by_axis = {}
    for facts, report in made:
        by_axis.setdefault(facts["rahu"]["house"], []).append(report)
    pairs = [reports for reports in by_axis.values() if len(reports) > 1]
    assert pairs
    for reports in pairs:
        first, second = reports[:2]
        differs = False
        for section_id in ("easy", "learning", "pattern"):
            one = find_section(first, section_id)["paragraphs"]
            two = find_section(second, section_id)["paragraphs"]
            differs = differs or one != two
        assert differs
