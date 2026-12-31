"""The book of the Business or Job Report: forms, months, partners, launches.

The old seven rules and their percentage are in test_business_report.py. The
exact values below were checked by hand against the chart of the made-up person:
Virgo lagna, Mercury and Venus in the 1st house, the Moon in the 2nd, Saturn in
the 4th, Rahu in the 6th, Jupiter in the 10th, the Sun, Mars and Ketu in the
12th.
"""

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from book_checks import (
    NOW, check_banned_phrases, check_drawing_notes, check_no_age_for_ai,
    check_on_topic, check_report, find_section, make_report, random_charts,
)
from made_up_charts import main_chart, simple_chart
from reportlab.pdfbase.pdfmetrics import stringWidth

from vama.drawing import SMALLEST_TEXT
from vama.glossary import find_terms
from vama.reports import business, career
from vama.reports.base import (
    build_request, drop_repeated_facts, least_share, section_texts,
)
from vama.reports.book import FITS, WHEN
from vama.reports.business import REPORT
from vama.reports.checks import find_problems
from vama.reports.topics.business import (
    BOSS_BY_SIGN, CUSTOMERS, JOB_WEEK, KEEPS, MONTHS, NEWS_TRAVELS, OWN_WEEK,
    PARTNERS, PATH_LORDS, TASKS, TOPIC, WAYS,
)
from vama.spouse_timing import Month
from vama.topic_timing import ScoredMonth, find_timing
from vama_web.exports.look import BODY, BOLD, load_everything

REFERENCE_FILE = Path(__file__).parent / "pyjhora" / "reference.json"
OWN_DRAWINGS = {"scores", "ways", "tasks", "lines", "fits", "launch"}
CORE = {
    "answer", "steps", "business", "job", "style", "fields", "changes",
}


@pytest.fixture(scope="module")
def main_facts():
    """The facts of the made-up person."""
    return business.calculate(main_chart(), NOW)


@pytest.fixture(scope="module")
def made():
    """Pairs of facts and text for 40 random charts."""
    pairs = []
    for chart in random_charts(40, seed=71):
        facts = business.calculate(chart, NOW)
        pairs.append((facts, business.build_text(facts)))
    return pairs


def section_of(text, section_id):
    """Takes a text and an id. Gives that section."""
    for item in text["sections"]:
        if item["id"] == section_id:
            return item
    raise AssertionError(section_id)


def scored(scores):
    """Takes scores. Gives months with them, from January 2027 on."""
    months = []
    for number, score in enumerate(scores):
        level = "steady"
        if score >= 5.5:
            level = "good"
        elif score < 2.5:
            level = "careful"
        months.append(ScoredMonth(
            month=Month(2027, 1) + number, score=score, level=level,
        ))
    return months


# --- The whole book --------------------------------------------------------

def test_forty_random_charts_pass_every_check():
    """The checks of every book, the new window words, the colour words of
    the drawings, the work and money topic of the shared chapters, and no
    age in a part that an AI may rewrite.
    """
    for number, chart in enumerate(random_charts(40, seed=52)):
        report = make_report(REPORT, chart, number)
        check_report(report)
        check_banned_phrases(report)
        check_drawing_notes(report)
        check_on_topic(report, TOPIC.keeps)
        check_no_age_for_ai(report)


def test_the_topic_keeps_work_and_money():
    assert TOPIC.keeps == frozenset({"work", "money"})
    assert TOPIC.marriage is False and TOPIC.sky is True
    assert TOPIC.areas[7] == "trade and business partners"
    # Themes that push for action have a quieter version with things to
    # prepare, and no theme starts with the Sun's own sentence.
    for house in (1, 3, 5, 7, 9, 10, 11):
        assert MONTHS[house].quiet and len(MONTHS[house].quiet_try) == 2
    for theme in MONTHS.values():
        assert not theme.theme.startswith("The Sun")


def test_the_chapters_stand_in_the_agreed_order():
    titles = [part["title"] for part in make_report(REPORT, main_chart())
              .chapters]
    assert titles == [
        "Your answer", "Where you start from", "What each side looks like",
        "Four ways to build", "How the lean may change", WHEN,
        FITS, "The planets behind your own business",
        "The houses of your own business", "Your year ahead, month by month",
        "Questions people ask", "Traditional remedies",
        "How we worked this out",
    ]


def test_title_and_shop_texts():
    assert REPORT.id == "business"
    assert REPORT.title == "Business or Job Report"
    assert REPORT.price == 39900
    assert REPORT.group == "Career & Money"
    report = make_report(REPORT, main_chart())
    assert report.graphics_count == REPORT.graphics
    assert report.graphic["kind"] == "scale"


def test_every_word_table_is_complete():
    for table in (JOB_WEEK, OWN_WEEK, BOSS_BY_SIGN, CUSTOMERS):
        assert len(table) == len(set(map(str, table.values()))) == 12
    assert set(NEWS_TRAVELS) == set(range(1, 13))
    assert len(PATH_LORDS) == len(KEEPS) == 9
    assert len(PARTNERS) == len(TASKS) == 7
    for words in WAYS.values():
        assert set(words.levels) == {"clear", "fair", "light"}
        assert set(words.places) == set(range(1, 13))


# --- The made-up person ----------------------------------------------------

def test_the_lean_is_still_the_old_one(main_facts):
    assert (main_facts["business"], main_facts["job"]) == (11, 5)
    assert main_facts["percent"] == 64
    assert main_facts["birth_percent"] == 60
    assert main_facts["lords"] == ("Mercury", "Moon")


def test_the_lean_of_each_coming_antardasha(main_facts):
    found = []
    for period in main_facts["periods"]:
        found.append((period["antar"], period["from"], period["percent"],
                      period["business_dasha"], period["job_dasha"]))
    assert found == [
        ("Moon", "December 2026", 64, 2, 0),
        ("Mars", "October 2027", 64, 2, 0),
        ("Rahu", "October 2028", 61, 2, 1),
        ("Jupiter", "May 2031", 65, 3, 0),
        ("Saturn", "August 2033", 61, 2, 1),
        ("Ketu", "April 2036", 60, 0, 0),
        ("Venus", "September 2036", 60, 0, 0),
    ]
    assert main_facts["next_maha"]["lord"] == "Ketu"
    assert main_facts["next_maha"]["from"] == "April 2036"


def test_the_four_forms(main_facts):
    found = {}
    for way in main_facts["ways"]:
        found[way["way"]] = [row["points"] for row in way["rows"]]
        assert way["points"] == sum(found[way["way"]])
    # Lord, link, planets in the house, natural planet.
    assert found == {
        "founder": [3, 3, 2, 1],
        "partner": [0, 3, 0, 0],
        "freelancer": [0, 0, 0, 0],
        "side": [1, 3, 1, 1],
    }
    founder, partner, freelancer, side = main_facts["ways"]
    assert founder["rows"][1]["reason"] == (
        "Mercury rules both the 1st and the 10th house"
    )
    assert partner["rows"][1]["reason"] == (
        "Jupiter, lord of the 7th, sits in the 10th house"
    )
    assert side["rows"][1]["reason"] == (
        "Saturn, lord of the 6th, and Jupiter, lord of the 7th, aspect each "
        "other"
    )
    assert founder["level"] == "clear"
    assert side["level"] == "fair"
    assert freelancer["level"] == "light"


def test_the_types_of_partners(main_facts):
    found = []
    for row in main_facts["partners"]:
        found.append((row["planet"], row["points"]))
    assert found == [
        ("Jupiter", 4), ("Venus", 2), ("Mercury", 1), ("Sun", 1), ("Mars", 1),
        ("Moon", 0), ("Saturn", 0),
    ]
    assert main_facts["partners"][1]["reasons"] == [
        "aspects your 7th house",
        "is a natural friend of Mercury, your lagna lord",
    ]
    assert main_facts["customer_planet"] == (
        "Mercury", "aspects your 7th house"
    )


def test_the_windows_of_both_paths(main_facts):
    own = main_facts["business_timing"]
    job = main_facts["job_timing"]
    assert (own.best.dates, own.best.average) == (
        "December 2026 to May 2027", 6.8
    )
    assert own.second.dates == "December 2027 to May 2028"
    assert (job.best.dates, job.best.average) == (
        "November 2029 to April 2030", 5.9
    )
    assert job.second.dates == "November 2030 to April 2031"
    assert main_facts["joint"] == {
        "dates": "December 2026 to May 2027", "average": 5.9,
    }
    assert business.count_supported(own, job) == {
        "both": 2, "business": 23, "job": 15, "none": 20,
    }


def test_the_launch_months(main_facts):
    found = []
    for year in main_facts["launches"]:
        best = year["best"]
        found.append((str(best["month"]), best["points"], best["days"]))
    assert found == [
        ("January 2027", 8.1, (11, 13)),
        ("January 2028", 7.4, (3, 14)),
        ("July 2029", 5.5, (17, 31)),
        ("March 2030", 6.5, (16, 27)),
        ("August 2031", 7.7, (1, 31)),
    ]
    # In January 2027 the Sun is in Sagittarius, the 3rd from the Moon in
    # Libra, until the 14th. Mercury comes to Capricorn, the 4th, on the 10th.
    first = main_facts["launches"][0]
    assert (first["best"]["sun"], first["best"]["mercury"]) == (45, 58)
    assert first["equal"] == [Month(2027, 8)]


def test_coming_antardashas_begin_as_in_pyjhora(main_facts):
    """The lean is worked out again for each coming antardasha. Its first
    month has to be the one of PyJHora's Vimshottari table for this person.

    The answers of PyJHora are saved in tests/pyjhora/reference.json as local
    times of the birth place. PyJHora itself is not imported.
    """
    saved = json.loads(REFERENCE_FILE.read_text(encoding="utf-8"))
    theirs = {}
    for chart in saved["charts"]:
        if chart["birth"]["name"] != "Mysuru 1989":
            continue
        for maha, antar, start, _ in chart["dasha"]:
            moment = datetime.fromisoformat(start)
            theirs[(maha, antar)] = Month(moment.year, moment.month)
    # The first period is the running one. It is shown from today on.
    coming = main_facts["periods"][1:]
    assert len(coming) == 6
    for period in coming:
        assert period["start"] == theirs[(period["maha"], period["antar"])]


def test_next_turns(main_facts):
    turns = main_facts["turns"]
    assert turns["Mercury"] == "its mahadasha runs now, until April 2036"
    assert turns["Moon"] == "its antardasha runs now, until October 2027"
    assert turns["Jupiter"] == (
        "its antardasha runs from May 2031 to August 2033"
    )


# --- The rules at their limits ---------------------------------------------

@pytest.mark.parametrize("points, level", [
    (0, "light"), (3, "light"), (4, "fair"), (6, "fair"), (7, "clear"),
    (10, "clear"),
])
def test_level_of_a_form(points, level):
    assert business.way_level(points) == level


def test_most_points_of_a_form():
    most = (
        business.LORD_POINTS["strong"] + business.WAY_LINK
        + business.MOST_PLANETS_IN_HOUSE + business.WAY_PLANET_POINTS["strong"]
    )
    assert most == business.WAY_MOST


def test_equal_forms_are_called_equal():
    ways = []
    for name, points in (("founder", 6), ("partner", 2), ("freelancer", 6),
                         ("side", 5)):
        ways.append({"way": name, "points": points})
    assert business.best_way_text(ways) == (
        "Founder and freelancer share the first place in your chart, with 6 "
        "points each."
    )
    for way in ways:
        way["points"] = 1
    assert business.best_way_text(ways) == (
        "All four have the same result: 1 point."
    )
    ways[3]["points"] = 4
    ways[0]["points"] = 3
    assert business.best_way_text(ways) == (
        "Side project stands first in your chart, with 4 points. Founder "
        "follows with 3."
    )


def test_points_of_partners_in_simple_charts():
    """Aries lagna: Venus rules the 7th house, Libra."""
    chart = simple_chart("Aries", Venus="Libra", Saturn="Libra", Sun="Aries")
    found = {}
    for row in business.score_partners(chart):
        found[row["planet"]] = row["points"]
    assert found["Venus"] == 4 + 3  # rules the house and sits in it
    assert found["Saturn"] == 3 + 2  # sits there, together with the lord
    # Mars, the lagna lord, has the Sun, the Moon and Jupiter as friends.
    assert found["Sun"] == 1 + 1
    assert found["Moon"] == 1
    assert found["Jupiter"] == 1 + 1  # it looks at the 7th from the 3rd house


def test_who_colours_the_seventh_house():
    """A planet inside comes first, then a node, an aspect, and the lord."""
    chart = simple_chart("Aries", Saturn="Libra", Rahu="Libra", Sun="Aries")
    assert business.customer_planet(chart) == (
        "Saturn", "sits in your 7th house"
    )
    chart = simple_chart("Aries", Rahu="Libra", Sun="Aries")
    assert business.customer_planet(chart) == ("Rahu", "sits in your 7th house")
    # Jupiter in the 3rd house looks at the 7th, 9th and 11th.
    chart = simple_chart("Aries", Jupiter="Taurus", Sun="Aries")
    assert business.customer_planet(chart) == (
        "Sun", "aspects your 7th house"
    )
    chart = simple_chart("Aries", Jupiter="Taurus")
    assert business.customer_planet(chart) == ("Venus", "rules your 7th house")


def test_full_days_at_the_birth_place():
    chart = main_chart()  # India, 5 hours and 30 minutes ahead of UTC
    midnight = datetime(2027, 3, 9, 18, 30, tzinfo=timezone.utc)  # 10 March
    assert business.full_days(
        chart, (midnight, midnight + timedelta(days=3))
    ) == (10, 12)
    # A minute later, the 10th is no full day, and two days are too few.
    late = midnight + timedelta(minutes=1)
    assert business.full_days(
        chart, (late, midnight + timedelta(days=3))
    ) is None
    assert business.full_days(
        chart, (late, midnight + timedelta(days=4, hours=5))
    ) == (11, 13)


def test_common_time_of_two_planets():
    start = datetime(2027, 1, 1, tzinfo=timezone.utc)
    days = [start + timedelta(days=number) for number in range(10)]
    assert business.common_spans(
        [(days[0], days[4]), (days[6], days[9])], [(days[3], days[7])]
    ) == [(days[3], days[4]), (days[6], days[7])]
    assert business.common_spans([(days[0], days[2])], [(days[2], days[5])]) \
        == []


def test_joint_window_is_the_highest_sum():
    own = [1.0] * 60
    job = [1.0] * 60
    for place in range(20, 26):
        own[place] = 4.0
        job[place] = 5.0
    joint = business.joint_window(
        find_timing(scored(own)), find_timing(scored(job))
    )
    assert joint == {"dates": "September 2028 to February 2029",
                     "average": 4.5}


def test_sixty_quiet_months_are_called_quiet():
    text = business.supported_text(
        {"both": 0, "business": 0, "job": 0, "none": 60}
    )
    assert text.startswith("In all 60 months both lines stay below 5.5,")
    text = business.supported_text(
        {"both": 0, "business": 32, "job": 0, "none": 28}
    )
    assert text == (
        "On the scale itself, with 5.5 as the supportive mark, the line for "
        "own business reaches it in 32 of the 60 months; the line for a job "
        "never reaches it."
    )
    text = business.supported_text(
        {"both": 10, "business": 50, "job": 0, "none": 0}
    )
    assert text.endswith(
        "the line for own business reaches it in all 60 months; the line for "
        "a job reaches it in 10 of the 60 months. Both reach it together in "
        "10 of these months."
    )


def test_equal_launch_months_share_the_first_place():
    years = []
    for number, points in enumerate((6.1, 7.0, 7.0, 5.0, 4.0)):
        years.append({"best": {
            "points": points, "month": Month(2027 + number, 3), "side": "job",
        }})
    assert business.top_launch_text(years) == (
        "Of the five launch months, March 2028 and March 2029 share the most "
        "points: 7.0 of 12."
    )
    assert "in all five months" in business.job_months_text(years)
    years[0]["best"]["side"] = "business"
    assert "in March 2028, March 2029, March 2030 and March 2031" in (
        business.job_months_text(years)
    )
    for year in years:
        year["best"]["side"] = "balanced"
    assert business.job_months_text(years) == ""


def test_a_person_without_dashas_gets_a_whole_report():
    """The dasha table ends 120 years after birth."""
    late = datetime(2150, 1, 1, tzinfo=timezone.utc)
    facts = business.calculate(main_chart(), late)
    assert facts["lords"] is None and facts["next_maha"] is None
    assert set(facts["turns"].values()) == {""}
    text = business.build_text(facts)
    assert "None" not in str(section_texts(section_of(text, "launch")))
    # Told once in the book (business.turn_told), in its first section.
    told = str(text["sections"]).count("next period lies beyond the dates")
    assert told >= 1


# --- One answer in the whole book ------------------------------------------

def test_the_same_windows_everywhere(made):
    for facts, text in made:
        own = facts["business_timing"].best.dates
        job = facts["job_timing"].best.dates
        points = " ".join(text["key_points"])
        assert own in points and job in points
        lines = section_of(text, "lines")["when"]
        assert lines[0].startswith(f"Own business: strongest {own}")
        assert lines[1].startswith(f"Job: strongest {job}")
        found = " ".join(section_of(text, "when")["found"])
        assert f"Strongest stretch: {own}" in found
        assert own in section_of(text, "fits")["when"][0]


def test_launch_months_are_the_best_of_their_year(made):
    for facts, text in made:
        cards = section_of(text, "launch")["cards"]
        assert len(cards) == len(facts["launches"]) == 5
        for year, shown in zip(facts["launches"], cards):
            assert len(year["months"]) == 12
            most = max(month["points"] for month in year["months"])
            assert year["best"]["points"] == most <= business.LAUNCH_MOST
            assert shown["title"] == str(year["best"]["month"])
            assert shown["tag"] == f"{most} of 12 points"


def test_a_job_lean_is_never_overturned_by_the_compass(made):
    for facts, text in made:
        ways = " ".join(section_of(text, "ways")["paragraphs"])
        assert ("does not overturn the lean" in ways) == (
            facts["side"] == "job"
        )
        light = all(way["level"] == "light" for way in facts["ways"])
        assert ("All four are light fits" in ways) == light


def test_the_line_for_a_job_is_told_apart_from_the_career_report(made):
    """Who buys all reports reads two strongest stretches for work: that of
    the Career Report and the line for a job here. They are different rules
    (10th house first, 6th house first), and for 124 of 200 random charts
    the two stretches share no month. The report said nothing of it and
    told the reader to "plan talks about a role or a raise by the line for
    a job", against the months of the other report (30 December 2026)."""
    name = business.CAREER_REPORT
    assert name == career.REPORT.title
    for _, text in made:
        lines = section_of(text, "lines")
        told = [line for line in lines["paragraphs"] if name in line]
        assert len(told) == 1, told
        assert "reads only employed work" in told[0]
        for line in lines["helps"]:
            assert "role or a raise" not in line
            assert "move from one path to the other" in line
        rules = [
            line for line in section_of(text, "method")["paragraphs"]
            if name in line
        ]
        assert len(rules) == 1, rules
        assert "10th house first" in rules[0]
        assert "6th house of employed work first" in rules[0]


def test_the_plan_fits_a_reader_without_a_business(made):
    """The report does not ask whether the reader has a business. The plan
    said "Ask five happy customers for an introduction" and "Repair the
    website, the shop or the tools" to everybody, also to the 4 in 10 whose
    chart leans to a job (30 December 2026)."""
    taken = re.compile(
        r"happy customers|the customers you have|Raise one price|"
        r"Repair the website|the shop\b|new way of selling", re.I
    )
    for steps in TOPIC.talk.steps.values():
        for step in steps:
            assert not taken.search(step), step
    question, closing = TOPIC.talk.questions["change"]
    assert "my business" not in question
    sides = set()
    for facts, text in made:
        plan = section_of(text, "year-plan")
        note = [
            line for line in plan["paragraphs"]
            if line.startswith("Your result leans towards a job.")
        ]
        assert len(note) == (facts["side"] == "job"), facts["side"]
        assert facts["book"]["plan_note"] == (note[0] if note else "")
        if note:
            assert "an idea or a small side project beside it" in note[0]
        for card in plan["cards"]:
            (steps,) = card["lists"]
            assert steps["name"] == "Your step"
            for step in steps["items"]:
                assert not taken.search(step), step
        sides.add(facts["side"])
    assert sides == {"business", "job", "balanced"}


def test_dates_of_changes_are_in_order(made):
    for _, text in made:
        months = []
        for line in section_of(text, "changes")["when"]:
            months.append(datetime.strptime(line.split(":")[0], "%B %Y"))
        assert months == sorted(months)


# --- Wording ---------------------------------------------------------------

def test_no_advice_about_a_job_a_firm_or_money(made):
    """The report says what a chart leans to. It never says what to do."""
    forbidden = re.compile(
        r"\b(leave your job|give up your job|hand in your notice|resign\w*|"
        r"quit(?:ting|s)?|start a business now|open a company|"
        r"register a (?:firm|company)|borrow(?:ing|s)?|loans?|invest\w*|"
        r"shares of|profit of|your savings into|best decision|"
        r"will (?:succeed|fail|grow))\b", re.I
    )
    for _, text in made:
        for item in text["sections"]:
            for line in section_texts(item):
                assert not forbidden.search(line), (item["id"], line)
        answer = section_of(text, "answer")["paragraphs"][-1]
        assert "this is not career or money advice" in answer


def test_the_modern_parts_are_named(made):
    method = " ".join(section_of(made[0][1], "method")["paragraphs"])
    for words in (
        "our own method", "modern practice", "are a modern method",
        "Phaladeepika 26.2", "Brihat Parashara Hora Shastra 3.55",
        "Phaladeepika 15.17", "No study has shown",
    ):
        assert words in method, words


def test_only_the_core_may_be_rewritten_and_stays_small(made):
    for facts, _ in made[:20]:
        sections = business.build_text(facts)["sections"]
        drop_repeated_facts(sections)
        share = least_share(sections)
        marked = set()
        letters = 0
        for item in sections:
            if not item["rewrite"]:
                continue
            marked.add(item["id"])
            request = build_request(item, share)
            letters += len(str(request))
            assert find_problems(request["draft"], request) == [], item["id"]
        assert marked == CORE
        assert letters < 20000


# --- The drawings ----------------------------------------------------------

def word_boxes(scene):
    """Takes a drawing. Gives the room that each text takes."""
    boxes = []
    for shape in scene["shapes"]:
        if shape["shape"] != "words":
            continue
        assert shape["size"] >= SMALLEST_TEXT
        font = BOLD if shape["bold"] else BODY
        width = stringWidth(shape["words"], font, shape["size"])
        left = shape["x"]
        if shape["side"] == "middle":
            left -= width / 2
        elif shape["side"] == "end":
            left -= width
        top = shape["y"] - shape["size"] * 0.72
        boxes.append((left, top, left + width, shape["y"], shape["words"]))
    return boxes


def test_text_in_drawings_never_overlaps(made):
    load_everything()
    for _, text in made:
        own = [one for one in text["more_graphics"]
               if one["kind"] == "scene" and one["after"] in OWN_DRAWINGS]
        assert len(own) == len(OWN_DRAWINGS)
        for scene in own:
            assert scene["alt"] and scene["width"] == 320
            boxes = word_boxes(scene)
            for number, box in enumerate(boxes):
                where = (scene["title"], box[4])
                assert box[0] >= 0 and box[2] <= scene["width"], where
                assert box[1] >= 0 and box[3] <= scene["height"], where
                for other in boxes[number + 1:]:
                    is_beside = box[2] <= other[0] or other[2] <= box[0]
                    is_above = box[3] <= other[1] or other[3] <= box[1]
                    assert is_beside or is_above, (where, other[4])


def test_compass_arms_are_as_long_as_the_points(made):
    for facts, text in made:
        scene, = [one for one in text["more_graphics"]
                  if one["after"] == "ways"]
        field, = [shape for shape in scene["shapes"]
                  if shape["shape"] == "path"]
        rings = [shape["radius"] for shape in scene["shapes"]
                 if shape["shape"] == "circle" and shape["look"] == "line-soft"]
        x, y = 160, 156
        for way, (corner_x, corner_y) in zip(facts["ways"], field["points"]):
            length = abs(corner_x - x) + abs(corner_y - y)  # one of them is 0
            share = max(way["points"], 0.5) / business.WAY_MOST
            assert length == pytest.approx(max(rings) * share, abs=0.2)


def test_filled_boxes_are_the_points(made):
    for facts, text in made:
        scene, = [one for one in text["more_graphics"]
                  if one["after"] == "scores"]
        looks = [shape["look"] for shape in scene["shapes"]
                 if shape["shape"] == "box"]
        assert looks.count("ink") == facts["job"]
        assert looks.count("marigold") == facts["business"]
        assert len(looks) == 2 * business.MOST_POINTS


def test_the_book_itself_has_the_parts_of_the_order_page():
    """Each line of "inside" belongs to a section of the report."""
    report = make_report(REPORT, main_chart())
    for section_id in ("answer", "changes", "ways", "lines", "fits",
                       "customers", "launch"):
        assert find_section(report, section_id)


# --- The answer for every buyer (quality round, December 2026) -------------

def lean(percent, birth, following=None):
    """Gives the facts that tilt() needs: today's share, the birth chart
    alone and the share of the next period, if there is one.
    """
    periods = [{"percent": percent, "antar": "Moon", "from": "December 2026",
                "to": "March 2027", "start": Month(2026, 12),
                "side": business.verdict(percent)["side"]}]
    if following is not None:
        periods.append({"percent": following, "antar": "Mars",
                        "from": "April 2027", "to": "May 2028",
                        "start": Month(2027, 4),
                        "side": business.verdict(following)["side"]})
    return {"percent": percent, "birth_percent": birth, "periods": periods,
            "side": business.verdict(percent)["side"],
            "clear": business.verdict(percent)["clear"],
            "book": {"today": Month(2026, 12)}}


@pytest.mark.parametrize("percent, birth, following, words", [
    (53, 47, 60, "Business by a hair: 53% to 47%"),
    (48, 55, 40, "A job by a hair: 52% to 48%"),
    (50, 54, 40, "Exactly even at 50% to 50%, tipped to business by your "
                 "birth chart"),
    (50, 50, 47, "Exactly even at 50% to 50%, tipped to a job by your next "
                 "period"),
    (50, 50, 50, "Exactly even at 50% to 50%"),
    (50, 50, None, "Exactly even at 50% to 50%"),
])
def test_a_balanced_result_still_has_a_direction(
    percent, birth, following, words
):
    facts = lean(percent, birth, following)
    assert business.hair_text(facts) == words
    first = business.first_point(facts)
    assert first.startswith(words)
    assert first.endswith("so your answer is a side project next to a job.")
    assert len(first) <= 120


def test_the_tie_breakers_name_both_figures():
    text = business.tie_breakers_text(lean(52, 47, 59))
    assert text == (
        "Two more figures show the direction. Your birth chart alone gives "
        "business 47%, which points towards a job. The next period, the Mars "
        "antardasha from April 2027, gives business 59%, which points towards "
        "business."
    )


@pytest.mark.parametrize("business_points, job_points, words", [
    (5, 3, "Both sides together have only 8 points, so the percentage rests "
           "on little."),
    (11, 4, "With 15 points on the two sides together, this result rests on "
            "solid ground."),
])
def test_few_points_are_said_only_when_they_are_few(
    business_points, job_points, words
):
    facts = lean(50, 50)
    facts.update({"business": business_points, "job": job_points})
    assert business.ground_line(facts) == words


def test_a_lean_from_the_dasha_alone_is_not_called_solid():
    """Business 56% today, 50% in the birth chart alone, and a job from
    April 2027: the lean belongs to the running period.
    """
    facts = lean(56, 50, 41)
    facts.update({"business": 7, "job": 5})
    assert business.ground_line(facts) == (
        "Both sides together have 12 points, but today's result owes much to "
        "the period you are in now: your birth chart alone gives business "
        "50%, and from April 2027 the answer turns to a job."
    )
    # The same birth chart, but no change of answer within 18 months.
    facts = lean(60, 58, 61)
    facts.update({"business": 9, "job": 5})
    assert business.ground_line(facts).endswith("rests on solid ground.")
    # The birth chart agrees, but the answer changes soon.
    facts = lean(60, 58, 50)
    facts.update({"business": 9, "job": 5})
    assert business.ground_line(facts) == (
        "With 14 points on the two sides together, this result has a broad "
        "base, but it belongs to the period you are in now: from April 2027 "
        "the answer becomes balanced."
    )


def test_a_change_within_three_months_leads_the_key_points():
    facts = lean(53, 47, 58)
    facts["periods"][1]["start"] = Month(2027, 2)
    facts["periods"][1]["from"] = "February 2027"
    assert business.first_point(facts) == (
        "From February 2027 your chart leans to business, 58% to 42%; until "
        "then the two sides are about even."
    )
    facts = lean(60, 58, 40)
    facts["periods"][1]["start"] = Month(2027, 1)
    facts["periods"][1]["from"] = "January 2027"
    assert business.first_point(facts) == (
        "From January 2027 your chart leans to a job, 60% to 40%; until then "
        "it leans to business."
    )


def test_a_light_side_project_gives_one_path_at_a_time():
    """A balanced result whose side project has fewer than 4 points is
    answered with one path at a time, so that the answer agrees with the
    page of the side project.
    """
    facts = {**lean(53, 47, 60), **ways_facts("balanced", (7, 3, 3, 1))}
    assert business.answer_kind(facts) == "serial"
    assert business.first_point(facts) == (
        "Business by a hair: 53% to 47%, too close to call, so your answer is "
        "one path at a time."
    )
    assert business.way_point(facts) == (
        "A side project is a light fit (1 of 10), and a business of your own "
        "would run founder-style (7 of 10)."
    )
    facts = {**lean(53, 47, 60), **ways_facts("balanced", (7, 3, 3, 4))}
    assert business.answer_kind(facts) == "balanced"
    assert business.first_point(facts).endswith(
        "so your answer is a side project next to a job."
    )
    assert business.way_point(facts) == (
        "Beside a job you would run a project founder-style (7 of 10); the "
        "form that fits a balanced result is a side project."
    )


def test_serial_answers_agree_in_the_whole_book(made):
    """In a book with one path at a time, no part calls the side project
    the answer, and the highlight says the same.
    """
    serial = 0
    for facts, text in made:
        if business.answer_kind(facts) != "serial":
            continue
        serial += 1
        assert text["highlight"]["big"] == "One path at a time"
        for item in text["sections"]:
            for line in section_texts(item):
                assert "answer is a side project" not in line
                assert "answer is the form: a side project" not in line
    assert serial


def test_the_gauge_line_has_the_birth_chart_and_today():
    facts = lean(64, 60, 64)
    assert business.nature_line(facts) == (
        "Your nature (birth chart): 60% business. Right now (until March "
        "2027): 64% business."
    )
    facts = lean(30, 29)
    assert business.nature_line(facts) == (
        "Your nature (birth chart): 71% job. Right now (until March 2027): "
        "70% job."
    )
    facts = lean(56, 56)
    assert business.nature_line(facts).endswith(
        "the same, because the running dasha does not move it."
    )


def reasons_facts(business_points, job_points):
    """Gives facts with the points of the seven rules on both sides."""
    facts = lean(50, 50)
    facts["business_rows"] = [
        {"points": points, "reason": "x"} for points in business_points
    ]
    facts["job_rows"] = [
        {"points": points, "reason": "x"} for points in job_points
    ]
    facts["percent"] = business.business_percent(
        sum(business_points), sum(job_points)
    )
    return facts


def test_the_biggest_reasons_are_the_widest_gaps_for_the_leading_side():
    facts = reasons_facts((3, 0, 2, 4, 0, 2, 2), (0, 3, 1, 0, 1, 0, 0))
    # Business leads. Its widest gaps: key planets (4), house lord (3), then
    # the 11th lord and the dasha (2 each, in the order of the table).
    assert business.biggest_reasons(facts) == [
        (3, "business"), (0, "business"), (5, "business"),
    ]
    assert business.other_side_text(facts) == (
        "What speaks most for a job: \"Link with the 10th lord\", by 3 points."
    )
    # Fewer than three rules can favour the side that leads.
    facts = reasons_facts((0, 0, 0, 0, 0, 0, 0), (0, 0, 1, 0, 1, 0, 0))
    assert business.biggest_reasons(facts) == [(2, "job"), (4, "job")]
    assert business.other_side_text(facts) == (
        "No rule gives business more points than a job."
    )


def ways_facts(side, points):
    """Gives facts with the four forms and the side of the lean."""
    ways = []
    for name, number in zip(("founder", "partner", "freelancer", "side"),
                            points):
        ways.append({"way": name, "points": number,
                     "level": business.way_level(number)})
    return {"side": side, "ways": ways}


def test_a_job_lean_turns_the_founder_into_a_style():
    facts = ways_facts("job", (9, 3, 0, 6))
    assert business.way_point(facts) == (
        "Beside a job you would run a project founder-style (9 of 10); the "
        "form that fits your lean is a side project."
    )
    assert business.style_text(facts) == (
        "If you build something next to your job, you would run it "
        "founder-style (9 of 10)."
    )
    # A balanced result with a light side project: one path at a time.
    facts = ways_facts("balanced", (5, 5, 5, 3))
    assert business.way_point(facts) == (
        "A side project is a light fit (3 of 10); founder, partner and "
        "freelancer lead the four forms with 5."
    )
    assert business.style_text(facts) == (
        "When the turn of your own business comes, founder, partner and "
        "freelancer would fit it equally well (5 of 10)."
    )
    facts = ways_facts("job", (5, 5, 0, 3))
    assert business.way_point(facts) == (
        "Of four ways to build, founder and partner tie at 5 of 10; the form "
        "for your lean is a side project."
    )
    facts = ways_facts("job", (3, 3, 0, 6))
    assert business.style_text(facts) == ""
    assert business.way_point(facts) == (
        "Of four ways to build, the side project fits best (6 of 10), and it "
        "also fits your lean."
    )
    # A business lean keeps the old line.
    facts = ways_facts("business", (9, 3, 0, 6))
    assert business.way_point(facts) == (
        "Of four ways to build, founder fits best, with 9 of 10 points."
    )


def test_the_founder_page_is_no_reason_to_leave_a_job(made):
    for facts, text in made:
        for way in ("founder", "partner", "freelancer"):
            page = " ".join(section_of(text, f"way-{way}")["paragraphs"])
            assert ("not a reason to leave a job" in page) == (
                facts["side"] != "business"
            )


def test_the_same_half_year_on_both_paths_is_told_once():
    months = [2.0] * 60
    for place in range(10, 16):
        months[place] = 7.0
    timing = find_timing(scored(months))
    facts = {"business_timing": timing, "job_timing": timing, "side": "job",
             "percent": 40, "birth_percent": 38}
    assert business.window_points(facts) == [
        "November 2027 to April 2028 is your strongest half-year on both "
        "paths, good for a step such as a side project.",
        "Your nature (birth chart alone) is 38% business; the running dasha "
        "makes it 40% today.",
    ]


def test_a_higher_line_and_a_low_line_in_plain_words():
    own = [2.0] * 60
    job = [1.0] * 60
    for place in range(10, 16):
        own[place] = 7.0
    for place in range(30, 36):
        job[place] = 4.0
    facts = {"business_timing": find_timing(scored(own)),
             "job_timing": find_timing(scored(job)), "side": "job",
             "percent": 40, "birth_percent": 38}
    assert business.higher_side(facts) == "business"
    assert business.window_points(facts) == [
        "Your lean is a job, yet a business step is easiest from November "
        "2027 to April 2028, as a small side project.",
        "Strongest half-year for a job: July 2029 to December 2029, below our "
        "supportive mark.",
    ]
    assert "A small side project in those months fits both." in (
        business.higher_line(facts)
    )


def test_a_change_within_eighteen_months_is_flagged(made):
    flagged = 0
    for facts, text in made:
        flips = business.find_flips(facts)
        if not flips:
            continue
        months = flips[0]["start"] - facts["book"]["today"]
        if months <= business.SOON_MONTHS:
            # So close that the coming answer leads the first key point.
            assert text["key_points"][0].startswith(
                f"From {flips[0]['from']} your chart "
            )
        elif months <= 18:
            flagged += 1
            assert text["key_points"][1] == (
                f"Within 18 months, from {flips[0]['from']} in the "
                f"{flips[0]['antar']} antardasha, the answer "
                f"{business.TURN_WORDS[flips[0]['side']]} "
                f"({flips[0]['percent']}% business)."
            )
    assert flagged


def test_a_period_card_says_why_lean_and_line_differ(made):
    """In the lean a dasha planet counts only for the main house and the key
    planets. The monthly line counts wider links, so a period can give a
    side no point and still lift its line.
    """
    told = 0
    for facts, text in made:
        cards = section_of(text, "periods")["cards"]
        for card, period in zip(cards, facts["periods"]):
            words = " ".join(card["paragraphs"])
            band = business.period_band(facts["business_timing"], period)
            gives_none = period["business_dasha"] == 0
            explains = "this period gives business no point" in words or (
                "Here too the lean gives business no dasha point" in words
            )
            assert explains == (band == "stronger" and gives_none)
            told += explains
    assert told


def test_the_lean_and_both_lines_by_period(made):
    for facts, text in made:
        ids = [item["id"] for item in text["sections"]]
        assert "both-year" not in ids
        table = section_of(text, "both-periods")["table"]
        assert table["head"] == ["Dates", "Period", "Job line",
                                 "Business line", "Lean"]
        for row in table["rows"]:
            assert row[2] in ("stronger", "ordinary", "quieter")
            assert row[3] in ("stronger", "ordinary", "quieter")


def test_two_tables_give_a_period_the_same_band(made):
    """One table counted every month that a period touches and the other
    the months of its own: 23 of 60 reports called one period "quieter" in
    the first and "ordinary" in the second (30 December 2026)."""
    seen = 0
    for facts, text in made:
        coming = {
            row[1]: row[2]
            for row in section_of(text, "when-next")["table"]["rows"]
        }
        for row in section_of(text, "both-periods")["table"]["rows"]:
            seen += 1
            assert row[3] == coming[row[1]], (row, coming)
    assert seen > 100


def test_the_scale_text_uses_bands():
    text = " ".join(business.HOW_SCORED)
    assert "slower" not in text
    for words in ("stronger", "ordinary", "quieter", "even", "5.5"):
        assert words in text


def test_drawings_have_legends_and_true_colour_words(made):
    for facts, text in made:
        drawings = {one["after"]: one for one in text["more_graphics"]
                    if one["kind"] == "scene"}
        for after in ("scores", "lines", "launch", "ways"):
            assert drawings[after]["legend"], after
        words = [shape["words"] for shape in drawings["lines"]["shapes"]
                 if shape["shape"] == "words"]
        assert not any("Yellow" in one or "Dots" in one for one in words)
        # A field without a planet is left out of the desk.
        desk = drawings["tasks"]
        titles = {shape["words"] for shape in desk["shapes"]
                  if shape["shape"] == "words" and shape.get("bold")}
        for level, name, _ in business.TASK_COLUMNS:
            assert (name in titles) == bool(business.planets_with(facts, level))
        rows, = [one for one in text["more_graphics"] if one["kind"] == "rows"]
        assert "are grey" in rows["note"] and "pale" not in rows["note"]


# --- Second read of the customer (December 2026) ---------------------------

def test_the_lean_column_names_the_side_ahead():
    assert business.lean_cell(25) == "75% job"
    assert business.lean_cell(53) == "53% business"
    assert business.lean_cell(50) == "50% each"


def test_month_cards_keep_the_days_of_work_and_money(made):
    """The month dates keep the houses of work and money and the short
    dasha periods; a month whose days all touch other houses keeps one.
    """
    for facts, _ in made:
        for row in facts["book"]["year"]:
            others = [item for item in row["dates"] if item["kind"] != "dasha"
                      and item["house"] not in business.DATE_HOUSES]
            assert len(others) <= 1
            if others:
                assert len(row["dates"]) == 1


def test_no_romance_in_the_month_dates(made):
    for _, text in made:
        for item in text["sections"]:
            for line in section_texts(item):
                assert "romance" not in line.lower(), line
                assert "private affection" not in line, line


def test_a_far_dasha_date_is_told_once(made):
    """A turn that starts more than three years ahead stands once in the
    book, not in section after section.
    """
    for facts, text in made:
        when = []
        for item in text["sections"]:
            when.extend(item["when"])
        for planet in facts["far_turns"]:
            turn = facts["turns"][planet]
            if turn and "runs now" not in turn:
                assert sum(turn in line for line in when) <= 1, (planet, turn)


def test_partner_types_are_told_in_words(made):
    for _, text in made:
        fits = section_of(text, "fits")
        for card in fits["cards"]:
            assert "point" not in card["tag"], card["tag"]
        assert "Link points with your 7th house" in fits["facts"][-1]
    assert business.link_words(6) == "a close link"
    assert business.link_words(3) == "some link"
    assert business.link_words(1) == "a light link"
    assert business.link_words(0) == "no link"


def test_the_glossary_reads_the_d9_for_staying_power():
    entry, = find_terms("D9", ("business",))
    assert "how lasting" in entry["meaning"]
    assert "marriage" not in entry["meaning"]


def test_a_far_strongest_stretch_does_not_say_nothing_asks_to_wait(made):
    for _, text in made:
        helps = section_of(text, "when")["helps"]
        assert not any("asks you to wait" in line for line in helps)
