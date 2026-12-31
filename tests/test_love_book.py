"""The book of the Love or Arranged Marriage Report: chapters, dates, drawings.

The meter and its eleven rules are tested in test_love_report.py. The exact
values below were checked by hand against the chart of the made-up person:
Virgo lagna, Mercury and Venus in the 1st house, the Moon in the 2nd, Saturn in
the 4th, Rahu in the 6th, Jupiter in the 10th, and the Sun, Mars and Ketu in the
12th. So Saturn rules the 5th, Jupiter the 7th, Venus the 2nd and the 9th, and
the Moon the 11th house.
"""

import json
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from book_checks import (
    NOW, check_banned_phrases, check_drawing_notes, check_no_age_for_ai,
    check_on_topic, check_report, make_report, random_charts,
)
from made_up_charts import main_chart, simple_chart
from reportlab.pdfbase.pdfmetrics import stringWidth

from vama import calculate_chart
from vama.drawing import SMALLEST_TEXT
from vama.reports import love, spouse, timing_words
from vama.reports.base import (
    build_request, card_texts, create_report, drop_repeated_facts,
    least_share, section_texts,
)
from vama.reports.book import D9_WORDS, FITS, WHEN
from vama.reports.checks import find_problems
from vama.reports.marriage_months import book_timing
from vama.reports.scenes import SHORT_PLANETS
from vama.reports.topics import love as words
from vama.spouse_timing import Month
from vama.topic_timing import ScoredMonth
from vama.writer import SampleWriter
from vama_web.exports.look import BODY, BOLD, load_everything

# The answers to the optional question "Are you seeing someone now?", and ""
# for no answer.
STATUSES = ("", "single", "seeing", "known")
PYJHORA_FILE = Path(__file__).parent / "pyjhora" / "love.json"
CONSENT = "marriage needs the free consent of both adults"
OWN_DRAWINGS = {"answer", "ties", "mix", "paths", "fits", "fits-person"}
# The sections that an AI service may rewrite. None of them names a person, a
# place or a birth detail.
REWRITTEN = {
    "answer", "own_choice", "family", "romance", "relatives", "marriage",
    "practice", "use",
}
# The chapters that only this report has.
OWN_CHAPTERS = (
    "Your answer", "How you love and choose", "Family, friends and marriage",
    "How the two ways could mix", FITS, "Your summary",
    "How we worked this out",
)
# Subjects that this book never touches, and words that would assume a
# gender, a religion, a caste or looks.
NEVER = re.compile(
    r"\b(caste|religio\w*|hindu|muslim|christian|sikh|jain|dowry|divorc\w*|"
    r"separation|separated|loyal\w*|cheat\w*|affair|unfaithful|children|child|"
    r"pregnan\w*|fertil\w*|husband|wife|bride|groom|boyfriend|girlfriend|"
    r"he|she|him|her|his|hers|beautiful (?:face|woman|man)|handsome|pretty|"
    r"fair skin|complexion|tall|slim|dark-skinned|remed\w*|gemstones?|"
    r"puja|mantra)\b",
    re.I,
)


@pytest.fixture(scope="module")
def main_facts():
    """The facts of the made-up person."""
    return love.calculate(main_chart(), NOW)


@pytest.fixture(scope="module")
def main_text(main_facts):
    """The texts of the made-up person."""
    return love.build_text(main_facts)


@pytest.fixture(scope="module")
def made():
    """Pairs of facts and text for 40 random charts."""
    pairs = []
    for chart in random_charts(40, seed=29):
        facts = love.calculate(chart, NOW)
        pairs.append((facts, love.build_text(facts)))
    return pairs


def section_of(text: dict, section_id: str) -> dict:
    """Takes a text and an id. Gives that section."""
    for item in text["sections"]:
        if item["id"] == section_id:
            return item
    raise AssertionError(section_id)


def own_lines(text: dict) -> list[str]:
    """Takes a text. Gives the sentences of the chapters of this report."""
    lines = []
    for item in text["sections"]:
        if item["chapter"] in OWN_CHAPTERS or item["id"] == "paths":
            lines.append(item["heading"])
            lines.extend(section_texts(item))
            if item["table"]:
                for row in item["table"]["rows"]:
                    lines.extend(row)
    return lines


# --- The whole book --------------------------------------------------------

def test_40_random_charts_pass_the_common_checks():
    for number, chart in enumerate(random_charts(40, seed=31)):
        check_report(make_report(love.REPORT, chart, number))


def test_20_random_charts_pass_the_new_checks_with_every_answer():
    """The banned window words, the colour words of the drawings, the topic
    filter of the shared chapters and no age for the AI, for all four
    answers to "Are you seeing someone now?"."""
    for number, chart in enumerate(random_charts(20, seed=37)):
        status = STATUSES[number % len(STATUSES)]
        answers = {"status": status} if status else {}
        report = create_report(
            love.REPORT, chart, NOW, SampleWriter(), None, answers
        )
        check_report(report)
        check_banned_phrases(report)
        check_drawing_notes(report)
        check_on_topic(report, words.TOPIC.keeps)
        check_no_age_for_ai(report)


def test_the_chapters_stand_in_the_order_of_the_guide(main_text):
    titles = []
    for item in main_text["sections"]:
        if item["chapter"] not in titles:
            titles.append(item["chapter"])
    assert titles == [
        "Your answer", "Where you start from", "How you love and choose",
        "Family, friends and marriage", "How the two ways could mix", WHEN,
        FITS, "The planets behind your marriage", "The houses of your marriage",
        "Your year ahead, month by month", "Questions people ask",
        "Traditional remedies", "Your summary",
        "How we worked this out",
    ]
    assert main_text["sections"][0]["id"] == "answer"
    assert section_of(main_text, "fits")["chapter"] == FITS


def test_the_names_of_the_report():
    kind = love.REPORT
    assert kind.title == "Love or Arranged Marriage Report"
    assert kind.subtitle == (
        "Which way your chart leans, love or arranged, and the months that "
        "favour each way"
    )
    assert kind.price == 29900
    assert kind.group == "Love & Marriage"
    assert kind.method_label == "Modern method"
    assert kind.charts == ("d1", "d9")


def test_the_drafts_for_the_ai_service_are_clean(made):
    for _, text in made:
        sections = text["sections"]
        drop_repeated_facts(sections)
        share = least_share(sections)
        marked = set()
        for item in sections:
            if not item["rewrite"]:
                continue
            marked.add(item["id"])
            request = build_request(item, share)
            assert find_problems(request["draft"], request) == [], item["id"]
        assert marked == REWRITTEN


def test_the_book_works_when_the_dasha_ends():
    """A person of 120 has no dasha any more. First it ends within the years."""
    old = calculate_chart(
        datetime(1906, 3, 2, 5, 10), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    check_report(make_report(love.REPORT, old))
    later = datetime(2031, 6, 1, 12, tzinfo=timezone.utc)
    facts = love.calculate(old, later)
    text = love.build_text(facts)
    assert facts["periods"]["Venus"] is None
    lines = " ".join(section_texts(section_of(text, "romance")))
    assert "Your dashas are complete, so Venus has no period" in lines


# --- The made-up person, worked out by hand -------------------------------

def test_main_chart_meter(main_facts):
    """Saturn and Jupiter aspect each other from the 4th and the 10th house."""
    assert (main_facts["love"], main_facts["family"]) == (5, 4)
    # (5 + 3) / (5 + 4 + 6) = 53.3%, which is in the middle.
    assert (main_facts["percent"], main_facts["lean"]) == (53, "both")
    met = []
    for item in main_facts["love_rows"] + main_facts["family_rows"]:
        if item["points"]:
            met.append((item["rule"], item["reason"]))
    assert met == [
        ("5th lord linked with the 7th lord",
         "Saturn, lord of the 5th, and Jupiter, lord of the 7th, aspect each "
         "other"),
        # From Leo, Mars looks at the 4th, 7th and 8th sign: Pisces is the 8th.
        ("Mars touches the 5th or 7th house", "Mars aspects your 7th house"),
        ("Jupiter tied to the 7th house or its lord",
         "Jupiter rules your 7th house"),
        ("Saturn tied to the 7th house or its lord",
         "Saturn and Jupiter aspect each other"),
    ]


def test_main_chart_without_each_rule(main_facts):
    # Without the link: (1 + 3) / (1 + 4 + 6) = 36%. Without Mars: 7 / 14.
    # Without Jupiter or Saturn: 8 / 13 = 61.5%, rounded up.
    assert main_facts["without"] == [
        {"rule": "5th lord linked with the 7th lord", "percent": 36},
        {"rule": "Mars touches the 5th or 7th house", "percent": 50},
        {"rule": "Jupiter tied to the 7th house or its lord", "percent": 62},
        {"rule": "Saturn tied to the 7th house or its lord", "percent": 62},
    ]


def test_main_chart_family_talk(main_facts, main_text):
    """Mercury and Venus are natural friends, but share a sign: 1 - 1 = 0."""
    assert main_facts["talk"] == {
        "you": "Mercury", "family": "Venus", "to": 0, "from": 0,
    }
    talk = section_of(main_text, "talk")
    assert "Mercury sees Venus as neutral" in talk["facts"]
    assert CONSENT in " ".join(talk["paragraphs"])


def test_main_chart_d9_and_ties(main_facts):
    assert main_facts["d9"] == {
        "lagna": "Leo", "lord": "Sun", "lord_house": 2,
        "seventh": "Aquarius", "seventh_lord": "Saturn", "inside": [],
    }
    assert main_facts["ties"]["roles"] == {
        "Venus": ["affection"], "Moon": ["heart"], "Mars": ["first step"],
        "Jupiter": ["good sense", "7th lord"], "Saturn": ["5th lord"],
    }
    assert main_facts["ties"]["pairs"] == [
        {"first": "Jupiter", "second": "Saturn", "how": "aspect each other"},
    ]


def test_main_chart_bridges(main_facts):
    found = []
    for side in ("to_family", "to_love"):
        for item in main_facts["bridges"][side]:
            if item["reason"]:
                found.append(item["bridge"].name)
    assert found == [
        "1st lord linked with the 2nd lord",
        "7th lord linked with the 5th lord",
        "Venus tied to the 7th house or its lord",
    ]


def test_main_chart_ways_of_meeting(main_facts, main_text):
    settings = []
    for setting in main_facts["meeting"]["settings"]:
        settings.append((setting["house"], setting["points"]))
    # Jupiter in the 10th, Saturn in the 4th, Venus in the 1st, Moon in the 2nd.
    assert settings == [(10, 4), (4, 3), (1, 2), (2, 2)]
    fits = section_of(main_text, "fits")
    assert fits["found"] == [
        "With 4 points of 11, this comes first: professional life.",
    ]
    first = fits["cards"][0]
    assert first["title"] == "Professional life"
    assert first["lists"][0]["items"] == [
        "Jupiter, your 7th lord, sits in your 10th house (4 points)",
    ]
    assert first["lists"][1]["items"] == [
        "26 December 2028 to 29 March 2029, while Jupiter looks at your 10th "
        "house",
    ]


def test_main_chart_kinds_of_person(main_facts, main_text):
    """Three kinds share the first place with 4 points each."""
    first = []
    for row in main_facts["persons"][:3]:
        first.append((row["planet"], row["points"]))
    assert first == [("Mercury", 4), ("Jupiter", 4), ("Saturn", 4)]
    assert main_facts["persons"][0]["reasons"] == [
        (2, "rules the sign in which your 7th lord sits"),
        (1, "rules the sign in which your Venus sits"),
        (1, "aspects your 7th house"),
    ]
    found = section_of(main_text, "fits-person")["found"][0]
    assert found == (
        "The playful thinker, the wise friend and the steady one share the "
        "first place, with 4 points each."
    )


def test_main_chart_two_lines_of_months(main_facts):
    paths = main_facts["paths"]
    assert len(paths["own"]) == len(paths["family"]) == 84
    assert paths["leads"] == {"own": 6, "family": 28, "both": 50}
    assert paths["own_best"].dates == "January 2027 to June 2027"
    assert paths["family_best"].dates == "January 2027 to June 2027"


# --- One date everywhere ---------------------------------------------------

def test_when_uses_the_same_marriage_months_as_all_marriage_reports(made):
    chart = main_chart()
    timing = book_timing(chart, NOW)
    facts = love.calculate(chart, NOW)
    assert facts["book"]["timing"].best.dates == timing.best.dates
    assert facts["book"]["timing"].second.dates == timing.second.dates


def test_love_and_marriage_timing_name_the_same_stretches():
    """Both reports count the same 84 months. This one ranked six months by
    their signals first and Marriage Timing by their average, so one person
    read two different strongest stretches for marriage: 41 of 200 charts
    (30 December 2026)."""
    for chart in random_charts(40, seed=91):
        named = []
        for kind in (love, spouse):
            book = kind.calculate(chart, NOW)["book"]
            named.append([
                role["stretch"].dates for role in
                timing_words.window_roles(
                    book["timing"], book["topic"].names
                )
            ])
        assert named[0] == named[1]
        assert len(named[0]) >= 2


def test_the_answer_agrees_with_when_and_fits(made):
    """The best window and the half-years are the same in every section."""
    for facts, text in made:
        best = facts["book"]["timing"].best.dates
        own = facts["paths"]["own_best"].dates
        family = facts["paths"]["family_best"].dates
        answer = " ".join(section_of(text, "answer")["when"])
        assert f"Strongest stretch for marriage: {best}" in answer
        assert own in answer and family in answer
        fits = " ".join(section_of(text, "fits")["when"])
        assert f"your strongest stretch is {best}." in fits
        when = " ".join(section_of(text, "when")["found"])
        assert best in when
        paths = " ".join(section_of(text, "paths")["found"])
        assert own in paths and family in paths
        assert love.timing_point(facts) in love.key_points(facts)
        # The same windows, with the same names, as the WHEN chapter.
        for window in facts["paths"]["windows"]:
            name = window["role"]["name"]
            assert f"{name}: {window['dates']}" in when


def test_the_best_half_year_is_never_after_the_marriage_windows(made):
    for facts, _ in made:
        last = 0
        for window in facts["paths"]["windows"]:
            stretch = window["role"]["stretch"]
            last = max(last, stretch.first + stretch.length - 1)
        for name in ("own_best", "family_best"):
            stretch = facts["paths"][name]
            assert stretch.first + stretch.length - 1 <= max(last, 23)


def test_the_meter_graphic_shows_the_same_numbers(made):
    for facts, text in made:
        graphic = text["graphic"]
        assert graphic["kind"] == "scale"
        assert graphic["right"]["percent"] == facts["percent"]
        assert graphic["left"]["percent"] == 100 - facts["percent"]


# --- Wording ---------------------------------------------------------------

def test_no_assumption_and_no_forbidden_subject(made):
    for _, text in made:
        for line in own_lines(text):
            match = NEVER.search(line)
            assert not match, (match.group(), line)


def test_consent_and_the_modern_method_are_said(made):
    for _, text in made:
        talk = " ".join(section_of(text, "talk")["paragraphs"])
        assert CONSENT in talk
        method = " ".join(section_of(text, "method")["paragraphs"])
        assert "no classical verse compares a love marriage" in method
        assert "These weights are ours." in method


def test_the_word_tables_are_complete_and_short():
    assert len(words.INTEREST_BY_SIGN) == len(words.INTEREST_HELPS) == 12
    assert len(words.HEART_BY_SIGN) == len(words.TRUST_BY_SIGN) == 12
    assert len(words.FAMILY_TALK_HELPS) == 12
    assert set(words.SETTINGS) == set(range(1, 13))
    assert set(words.BOND_BY_HOUSE) == set(range(1, 13))
    assert set(words.MONTHS) == set(range(1, 13))
    assert len(words.ROLES) == 9
    for role in words.ROLES.values():
        assert len(role.short) <= 30, role.short
    for setting in words.SETTINGS.values():
        for line in setting.short:
            assert len(line) <= 13, line
    # Rahu and Ketu rule no sign, so they are no kind of person.
    assert set(words.PERSONS) == {
        "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
    }


# --- Edge cases ------------------------------------------------------------

def test_one_planet_rules_lagna_and_family_with_capricorn_rising():
    chart = simple_chart("Capricorn", Saturn="Aries")
    talk = love.talk_facts(chart)
    assert talk == {"you": "Saturn", "family": "Saturn", "to": None,
                    "from": None}


def test_a_planet_with_two_roles_is_one_reason_on_its_card():
    sources = [
        {"role": "7th lord", "planet": "Venus", "house": 12, "points": 4},
        {"role": "Venus", "planet": "Venus", "house": 12, "points": 2},
        {"role": "11th lord", "planet": "Mercury", "house": 12, "points": 2},
    ]
    assert love.source_texts(sources) == [
        "Venus, your 7th lord and the planet of affection, sits in your 12th "
        "house (6 points)",
        "Mercury, your 11th lord, sits in your 12th house (2 points)",
    ]
    alone = [{"role": "Venus", "planet": "Venus", "house": 5, "points": 2}]
    assert love.source_texts(alone) == [
        "Venus sits in your 5th house (2 points)",
    ]


def test_compound_friendship_as_in_bphs():
    """The Sun and the Moon are natural friends. Mars and Mercury are not."""
    chart = simple_chart("Aries", Sun="Leo", Moon="Virgo", Mars="Aries",
                         Mercury="Libra")
    # The Moon is the 2nd sign from the Sun: friend by place too.
    assert love.compound_friendship(chart, "Sun", "Moon") == 2
    # Mercury is the 7th sign from Mars, and Mars sees Mercury as a rival.
    assert love.compound_friendship(chart, "Mars", "Mercury") == -2


def test_compound_friendship_against_pyjhora():
    """PyJHora gives the same 42 friendships for six made-up people."""
    from pyjhora.make_reference import BIRTHS

    saved = json.loads(PYJHORA_FILE.read_text(encoding="utf-8"))["charts"]
    assert len(BIRTHS) == len(saved) == 6
    for birth in BIRTHS:
        chart = calculate_chart(
            datetime.fromisoformat(birth["local_time"]), birth["latitude"],
            birth["longitude"], tz=birth["tz"],
        )
        ours = {}
        for planet, others in saved[birth["name"]].items():
            ours[planet] = {}
            for other in others:
                ours[planet][other] = love.compound_friendship(
                    chart, planet, other
                )
        assert ours == saved[birth["name"]], birth["name"]


# --- The drawings ----------------------------------------------------------

def word_boxes(scene: dict) -> list[tuple]:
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
        own = []
        for one in text["more_graphics"]:
            if one["kind"] == "scene" and one["after"] in OWN_DRAWINGS:
                own.append(one)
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


def test_the_rules_drawing_has_one_bar_for_each_met_rule(made):
    for facts, text in made:
        scene = love.rules_scene(facts)
        bars = []
        for shape in scene["shapes"]:
            if shape["shape"] == "box":
                bars.append(shape)
        met = love.met_rules(facts["love_rows"] + facts["family_rows"])
        assert len(bars) == len(met)
        for bar, item in zip(bars, met):
            assert bar["width"] == pytest.approx(35 * item["points"])


def test_the_ties_drawing_has_one_line_for_each_tie(made):
    for facts, _ in made:
        scene = love.ties_scene(facts)
        lines = []
        for shape in scene["shapes"]:
            if shape["shape"] == "line" and shape["look"] == "line-marigold":
                lines.append(shape)
        assert len(lines) == len(facts["ties"]["pairs"])


def test_the_windows_never_read_as_a_second_marriage(made):
    """The two marriage windows are "the best" and "the second" of two."""
    for facts, text in made:
        for line in own_lines(text):
            assert "second marriage" not in line, line
            assert not re.search(r"(?<![\d.])1 months\b", line), line
        for graphic in text["more_graphics"]:
            assert not re.search(r"(?<![\d.])1 months\b", graphic["alt"])


# --- The answer to "Are you seeing someone now?" ------------------------------

def ai_requests(chart, status: str) -> list[dict]:
    """Takes a chart and an answer. Gives what an AI service would be sent."""
    answers = {"status": status} if status else {}
    facts = love.calculate(chart, NOW, {"answers": answers})
    sections = love.build_text(facts)["sections"]
    drop_repeated_facts(sections)
    share = least_share(sections)
    requests = []
    for item in sections:
        if item["rewrite"]:
            requests.append(build_request(item, share))
    return requests


def test_the_ai_is_sent_the_same_text_whatever_the_answer():
    """The answer only chooses fixed wording, never text for the AI."""
    for chart in random_charts(6, seed=41):
        first = ai_requests(chart, "")
        for status in STATUSES[1:]:
            assert ai_requests(chart, status) == first, status


def test_the_answer_reaches_the_report():
    chart = main_chart()
    assert love.status_of(None) == ""
    assert love.status_of({"answers": {}}) == ""
    assert love.status_of({"answers": {"status": "later"}}) == ""
    for status in STATUSES[1:]:
        assert love.status_of({"answers": {"status": status}}) == status
    assert love.REPORT.asks == ("status",)
    # create_report hands the answer to calculate.
    report = create_report(
        love.REPORT, chart, NOW, SampleWriter(), None, {"status": "known"}
    )
    together = [item for item in report.sections if item["id"] == "together"]
    assert "your family knows them" in together[0]["paragraphs"][0]


def test_the_section_for_a_couple_is_there_unless_the_reader_is_single():
    chart = main_chart()
    for status in STATUSES:
        facts = love.calculate(chart, NOW, {"answers": {"status": status}})
        text = love.build_text(facts)
        ids = [item["id"] for item in text["sections"]]
        if status == "single":
            assert "together" not in ids
            continue
        # Right after the answer, and never rewritten by an AI.
        assert ids[1] == "together"
        together = section_of(text, "together")
        assert not together["rewrite"]
        assert ("It says nothing against a relationship you already have"
                in " ".join(together["paragraphs"]))


def test_the_tips_fit_the_answer():
    chart = main_chart()
    helps = {}
    friends = {}
    months = {}
    for status in STATUSES:
        facts = love.calculate(chart, NOW, {"answers": {"status": status}})
        text = love.build_text(facts)
        helps[status] = section_of(text, "answer")["helps"][0]
        friends[status] = " ".join(section_of(text, "friends")["paragraphs"])
        months[status] = facts["book"]["topic"].months
    lean = love.calculate(chart, NOW)["lean"]
    assert helps["single"] == love.ANSWER_HELPS[lean]
    assert helps["seeing"] == (
        "Plan one ordinary outing that a family member could join later."
    )
    # Without an answer the first tip speaks to both cases.
    assert helps[""].startswith("If you are single: ")
    assert ("If you are already with someone, plan one ordinary outing that "
            "a family member could join later.") in helps[""]
    assert love.SEARCH_USE in friends["single"]
    assert love.COUPLE_USE not in friends["single"]
    assert love.COUPLE_USE in friends["seeing"]
    assert love.SEARCH_USE not in friends["seeing"]
    assert love.SEARCH_USE in friends[""] and love.COUPLE_USE in friends[""]
    # The month cards: a photo for a profile only for a single reader.
    photo = "Choose a photo that looks like you on a normal day"
    assert photo in months["single"][1].move
    assert photo not in months[""][1].move
    assert photo not in months["seeing"][1].move
    assert months["seeing"][11].move == words.TOGETHER_TRY[11]
    assert months["known"][11].move == words.TOGETHER_TRY[11]
    assert words.topic_for("") is words.TOPIC


# --- Bringing your family in -------------------------------------------------

@pytest.mark.parametrize("lagna, places, kind, reason", [
    # Jupiter in its own sign in the 9th house: a strong lord of elders.
    ("Aries", {"Jupiter": "Sagittarius"}, "elder",
     "Jupiter, lord of your 9th house of elders, is strong"),
    # Mars rules the 9th with medium strength and shares Libra with Saturn,
    # lord of the 7th.
    ("Leo", {"Sun": "Aries", "Mercury": "Leo"}, "elder",
     "Saturn, lord of the 7th, and Mars, lord of the 9th, share the sign "
     "Libra, which ties your 7th house of marriage to your 9th house of "
     "elders"),
    # Saturn rules the lagna and the 2nd house: one planet for both.
    ("Capricorn", {"Saturn": "Aries"}, "parent",
     "Saturn rules both your lagna and your 2nd house of family"),
    # Venus is a natural neutral of Mars, and Mars is the 2nd sign from it.
    ("Aries", {"Venus": "Aries", "Mars": "Taurus", "Jupiter": "Capricorn"},
     "parent",
     "Venus, lord of your 2nd house, sees Mars, your lagna lord, as a friend"),
    # The same, with Mars in the 7th sign from Venus: a rival by place.
    ("Aries", {"Mars": "Aries", "Venus": "Libra", "Jupiter": "Capricorn"},
     "ally",
     "Venus, lord of your 2nd house, sees Mars, your lagna lord, as a rival"),
])
def test_whom_to_tell_first(lagna, places, kind, reason):
    chart = simple_chart(lagna, **places)
    first = love.who_first(chart, love.talk_facts(chart))
    assert first == {"kind": kind, "reason": reason}


def test_whom_to_tell_first_in_the_made_up_chart(main_facts, main_text):
    """Venus rules the 9th from Virgo, where it is weak, so no elder comes
    first, and Venus sees Mercury as neutral."""
    assert main_facts["who_first"]["kind"] == "ally"
    plan = section_of(main_text, "family-plan")
    text = " ".join(plan["paragraphs"])
    assert f"Whom to tell first: {words.WHO_FIRST['ally']}." in text
    # Libra on the 2nd house: fairness and good manners.
    assert words.LISTENS_TO[6] in text
    assert "fairness and good manners" in text
    assert CONSENT in text
    assert ("Ask what exactly worries them, answer one worry at a time, and "
            "name a day to speak again.") in text
    assert "with tea, no speeches" in text
    assert plan["chapter"] == "Family, friends and marriage"
    assert not plan["rewrite"]
    assert any(line.startswith("For the first talk, the nearest months with "
                               "more support")
               or line.startswith("From ") for line in plan["when"])
    # How to open and what to avoid: Venus, lord of the 2nd, sees Mercury,
    # the lagna lord, as neutral; Libra is on the 2nd house.
    assert main_facts["talk"]["from"] == 0
    assert ("How to open: Venus, your family's planet, sees Mercury, yours, "
            f"as neutral, so {words.OPEN_TALK[0]}") in text
    assert f"What to avoid in that talk: {words.AVOID_AT_HOME[6]}." in text
    key = " ".join(love.key_points(main_facts))
    assert "Whom to tell first at home: an ally of your own age" in key


def test_the_nearest_months_for_a_talk_come_first(made):
    pointer = love.TALK_POINTER.format(plan=love.PLAN_HEADING)
    for facts, text in made:
        plan = section_of(text, "family-plan")["when"]
        assert plan[0].startswith((
            "For the first talk, the nearest months with more support are",
            "From ",
        ))
        far = facts["paths"]["family_best"].start - facts["book"]["today"]
        assert (love.NO_WAIT in plan) == (far > 18)
        months = love.talk_months(facts)
        if months:
            first = facts["paths"]["family"][0].month
            assert 0 <= months[0] - first < 12 and months[-1] - first < 12
        # The dates stand in full only in the plan; elsewhere a pointer.
        assert section_of(text, "talk")["when"] == [pointer]
        assert section_of(text, "mix-to-family")["when"] == [pointer]


def test_months_for_a_talk_are_never_called_good(made):
    """The nearest months are only the best of the coming year, so they are
    "with more support", and a low family line is said plainly."""
    seen_low = 0
    for facts, text in made:
        year = facts["paths"]["family"][:12]
        plan = section_of(text, "family-plan")["when"]
        lines = " ".join(own_lines(text))
        assert "good months" not in lines
        highest = max(item.score for item in year)
        if highest < love.LOW_FAMILY_LINE:
            seen_low += 1
            assert love.LOW_YEAR in plan
            assert love.NOT_STRONG not in plan
        months = love.talk_months(facts)
        if months and highest >= love.LOW_FAMILY_LINE:
            best = max(item.score for item in year if item.month in months)
            assert (love.NOT_STRONG in plan) == (best < 5.5)
    assert seen_low > 0
    assert love.talk_level_line({
        "paths": {"family": [ScoredMonth(Month(2027, number), 2.0, "careful")
                             for number in range(1, 13)]},
    }) == love.LOW_YEAR


def test_the_new_word_tables_are_complete():
    assert len(words.LISTENS_TO) == 12
    assert set(words.MARRIAGE_BY_HOUSE) == set(range(1, 13))
    assert words.MARRIAGE_BY_HOUSE[12] == (
        "Distance or a quiet private life may be part of your marriage, for "
        "example a partner from another city."
    )
    assert set(words.FAMILY_WELCOME) == {-2, -1, 0, 1, 2}
    assert set(words.WHO_FIRST) == set(love.WHO_SHORT) == {
        "elder", "parent", "ally",
    }
    for text in words.MARRIAGE_BY_HOUSE.values():
        assert "expense" not in text and len(text.split()) <= 25


def test_the_marriage_house_says_something_of_its_own(made):
    for facts, text in made:
        house = facts["houses"][7]["lord_house"]
        paragraphs = " ".join(section_of(text, "marriage")["paragraphs"])
        meaning = words.MARRIAGE_BY_HOUSE[house]
        assert f"{meaning[0].lower()}{meaning[1:]}" in paragraphs
        assert "tied to these themes" not in paragraphs


# --- Calm words and the topic ----------------------------------------------

def test_no_line_worries_a_reader_who_is_already_in_love(made):
    worrying = (
        "gap between romance and marriage", "separate tracks",
        "searching alone", "tied to these themes", "a kind season",
        "pratyantardasha of", "most playful month", "well placed",
    )
    for _, text in made:
        lines = " ".join(own_lines(text))
        for words_ in worrying:
            assert words_ not in lines, words_
    assert love.SHORT_RULES["5th and 7th lords not linked"] == (
        "room for an introduction"
    )
    rows = love.family_rows(main_chart())
    assert rows[-1]["meaning"] == (
        "Romance and marriage are read separately in your chart, which leaves "
        "room for an introduction too. It says nothing against a relationship "
        "you already have."
    )


def test_the_family_lean_does_not_speak_against_a_chosen_partner(made):
    seen = 0
    for facts, text in made:
        if facts["lean"] != "arranged":
            continue
        seen += 1
        first = section_of(text, "answer")["paragraphs"][0]
        assert ("If you have already chosen someone, this does not speak "
                "against them.") in first
    assert seen > 0


def test_the_key_point_reason_is_in_plain_words():
    chart = simple_chart("Aries", Rahu="Pisces", Venus="Pisces")
    rows = love.own_choice_rows(chart)
    rahu = [item for item in rows if item["rule"].startswith("Rahu")][0]
    assert rahu["reason"] == "Rahu shares a sign with Venus"
    assert love.plain_reason(rahu) == (
        "Rahu sits with Venus, often pointing to someone from another circle"
    )
    for rule, text in love.PLAIN_REASONS.items():
        assert rule in love.SHORT_RULES
        assert len(text) <= 80, text


def test_the_d9_of_a_neutral_planet_reads_as_in_the_planet_chapter():
    planet = {"d9_sign": "Leo", "same_sign_in_d9": False,
              "d9_dignity": "neutral"}
    assert love.d9_in_love(planet, "In D9, Venus") == (
        f"In D9, Venus stands in Leo, {D9_WORDS['neutral']}."
    )


def test_the_topic_of_the_shared_chapters():
    topic = words.TOPIC
    assert topic.keeps == frozenset({"love", "home"})
    assert topic.marriage and not topic.sky
    assert topic.areas == {7: "marriage and partnership"}
    # A month theme with a push or a superlative has a quieter version.
    for house in (1, 3, 5, 7, 10, 11):
        assert topic.months[house].quiet and topic.months[house].quiet_try


def test_the_bridges_drawing_marks_a_missing_link_calmly(main_facts):
    scene = love.bridges_scene(main_facts)
    texts = [shape["words"] for shape in scene["shapes"]
             if shape["shape"] == "words"]
    missing = 0
    for side in ("to_family", "to_love"):
        missing += sum(1 for item in main_facts["bridges"][side]
                       if not item["reason"])
    assert texts.count("not in") == texts.count("your chart") == missing
    dotted = [shape for shape in scene["shapes"]
              if shape["shape"] == "path" and shape["look"] == "line-dots"]
    assert len(dotted) == missing
    assert {"look": "line-dots", "label": "Not in your chart"} in (
        scene["legend"]
    )
    # Under a found plank stand the short names of its planets.
    for side in ("to_family", "to_love"):
        for number, item in enumerate(main_facts["bridges"][side], start=1):
            if item["reason"]:
                short = " ".join(SHORT_PLANETS[name]
                                 for name in item["planets"])
                assert f"{number}: {short}" in texts


# --- Second round of fixes: the talk at home and the month cards -------------

def cards_and_months(chart, status: str) -> tuple[dict, list[dict], list]:
    """Takes a chart and an answer. Gives the facts, the month cards and the
    nearest months for a talk at home, as text."""
    facts = love.calculate(chart, NOW, {"answers": {"status": status}})
    text = love.build_text(facts)
    cards = section_of(text, "year-months")["cards"]
    months = [str(month) for month in love.talk_months(facts)]
    return facts, cards, months


def try_lines(card: dict) -> list[str]:
    """Takes a month card. Gives its "Try this" lines."""
    for named_list in card["lists"]:
        if named_list["name"] == "Try this":
            return named_list["items"]
    return []


def test_no_card_outside_the_talk_months_says_to_speak_at_home():
    """The month cards and the family plan name the same months for a talk
    at home. The customer was told to speak at home in the month in which
    the family line was lowest."""
    charts = [main_chart(), *random_charts(12, seed=777)]
    tagged = 0
    for chart in charts:
        for status in STATUSES:
            facts, cards, months = cards_and_months(chart, status)
            place = 0
            for card in cards:
                tries = " ".join(try_lines(card)).lower()
                if card["title"] not in months:
                    assert "speak at home" not in tries, card["title"]
                    assert love.TALK_TAG not in card["tag"]
                    continue
                tagged += 1
                assert card["tag"].endswith(f", {love.TALK_TAG}")
                if status in ("seeing", "known"):
                    assert "prepare this theme rather than launch it" not in (
                        card["paragraphs"][0]
                    )
                    if place < 2:
                        assert try_lines(card)[0] == (
                            words.TALK_TRY[status][place]
                        )
                place += 1
            for card in cards:
                for named_list in card["lists"]:
                    for line in named_list["items"]:
                        assert "pratyantardasha" not in line
    assert tagged > 0
    # The usual line of the 2nd-house month only prepares.
    assert words.TOGETHER_TRY[2][0] == (
        "Prepare what you want to say at home, in two calm sentences"
    )


def test_a_quiet_card_in_the_talk_months_says_both_things():
    """In the sample chart, January 2027 is quieter for marriage and lies in
    the nearest months for a talk at home."""
    found = False
    for chart in random_charts(12, seed=777):
        _, cards, months = cards_and_months(chart, "seeing")
        for card in cards:
            if card["title"] in months and card["tag"].startswith("quieter"):
                assert card["tag"].startswith("quieter for marriage")
                assert card["paragraphs"][0].endswith(love.TALK_LEAD)
                assert "quieter months for marriage" in card["paragraphs"][0]
                found = True
    assert found


def test_a_reader_who_is_seeing_someone_is_not_sent_searching():
    chart = main_chart()
    for status in STATUSES:
        facts = love.calculate(chart, NOW, {"answers": {"status": status}})
        text = love.build_text(facts)
        answer = " ".join(section_of(text, "answer")["when"])
        fits = section_of(text, "fits")
        person = section_of(text, "fits-person")
        if status in ("seeing", "known"):
            assert "Nearest months with more support for a talk at home" in (
                answer) or "the family line is even" in answer
            assert "first meeting" not in answer
            assert "Best half-year" not in answer
            assert fits["paragraphs"][0] == love.MIRROR
            assert person["helps"] == [love.PERSONS_HELPS[status]]
            assert "When you meet somebody new" not in person["helps"][0]
            # Said once, under the answer, not again in the next section.
            assert section_of(text, "together")["when"] == []
        else:
            assert "talk at home" not in answer
            assert "Where may you meet somebody" in fits["paragraphs"][0]


def test_both_ways_peaking_together_is_said_once(made):
    seen = 0
    for facts, text in made:
        paths = facts["paths"]
        same = paths["own_best"].dates == paths["family_best"].dates
        answer = section_of(text, "answer")["when"]
        found = section_of(text, "paths")["found"]
        if same:
            seen += 1
            assert f"Both ways of meeting peak together: " \
                   f"{paths['own_best'].dates}." in answer
            assert found[0].startswith("Both ways peak together")
            far = paths["own_best"].first >= 12
            assert bool(section_of(text, "paths")["when"]) == far
        else:
            assert found[0].startswith("Best half-year for your own search")
            assert found[1].startswith("Best half-year for introductions")
    assert seen > 0


def test_the_better_months_of_the_coming_year_are_named(made):
    """The free page "When will I find love?" says how many they are and that
    this report names them. It named only the best half-year, which for seven
    of ten people begins more than a year away."""
    far = {True: 0, False: 0}
    for facts, text in made:
        section = section_of(text, "paths")
        found = " ".join(section["found"])
        answer = " ".join(section_of(text, "answer")["when"])
        when = " ".join(section["when"])
        for line in ("own", "family"):
            year = facts["paths"][line][:12]
            best = timing_words.best_months_of_year(year)
            assert [item.month for item in best] == (
                love.line_months(facts, line))
            if not best:
                assert "are even, so any of them" in found
                continue
            named = timing_words.months_text([item.month for item in best])
            assert named in found
            later = facts["paths"][f"{line}_best"].first >= 12
            far[later] += 1
            if later:
                assert f"{named}, and most of all" in when
                if facts["status"] not in love.TOGETHER_HELPS:
                    assert "with more support for" in answer
                    assert named in answer
        assert "good months" not in found
    assert far[True] > 0 and far[False] > 0


def test_a_result_in_the_middle_is_not_called_a_lean(made):
    seen = 0
    for facts, text in made:
        firm = " ".join(section_of(text, "firm")["paragraphs"])
        if facts["lean"] == "both":
            assert "light lean" not in firm
            if "can tip" in firm:
                seen += 1
                assert "So the middle is the honest reading" in firm
    assert seen > 0


def test_the_summary_page(made):
    for facts, text in made:
        summary = section_of(text, "summary")
        assert summary["chapter"] == "Your summary"
        assert not summary["rewrite"]
        body = " ".join(summary["paragraphs"])
        assert f"Whom to tell first: {love.who_first_words(facts)}" in body
        assert summary["when"][0].startswith("Talk at home: ")
        assert len(summary["helps"]) == 3
        assert summary["helps"][0] == f"Step 1: {love.answer_helps(facts)}"


def test_the_new_tables_for_the_first_talk():
    assert set(words.OPEN_TALK) == {-2, -1, 0, 1, 2}
    assert len(words.AVOID_AT_HOME) == 12
    for text in (*words.OPEN_TALK.values(), *words.AVOID_AT_HOME):
        assert len(text.split()) <= 25, text
    # One planet for lagna and family: no friendship to read.
    talk = love.talk_facts(simple_chart("Capricorn", Saturn="Aries"))
    assert talk["from"] is None
    assert love.opening_text(talk).startswith(
        "How to open: one planet, Saturn, rules both your lagna"
    )


def test_venus_as_the_7th_lord_is_named_as_such():
    """With an Aries lagna Venus rules the 7th house, so the bridge "Venus
    tied to the 7th house or its lord" is met by every such chart."""
    chart = simple_chart("Aries", Venus="Cancer")
    facts = {"bridges": love.bridge_facts(chart)}
    item = facts["bridges"]["to_love"][2]
    assert item["reason"] == love.VENUS_LORD_REASON
    part = love.bridge_section(facts, "to_love", "An introduction",
                               words.BRIDGES_TO_LOVE, [], ("", ""))
    assert love.VENUS_RULES_SEVENTH in " ".join(part["paragraphs"])


# --- A reader who is single, and an earlier stretch --------------------------

# Words that only fit a reader who has a partner already.
FOR_A_COUPLE = re.compile(
    r"each other|two of you|both of you|you both|both families|"
    r"two families|for us\b|with each other",
    re.IGNORECASE,
)


def plan_and_answers(text: dict) -> list[str]:
    """Takes a text. Gives the steps of the plan in four steps and the
    questions with their answers."""
    lines = []
    for card in section_of(text, "year-plan")["cards"]:
        lines.extend(card["lists"][0]["items"])
    for card in section_of(text, "questions")["cards"]:
        lines.extend([card["title"], *card_texts(card)])
    return lines


def test_a_single_reader_is_not_given_steps_for_a_couple():
    """The plan said "Let your families hear good things about each other"
    and "Agree between the two of you" to every reader, also to one who
    answered "single" (30 December 2026). The steps and the closing lines
    of the questions now follow the answer, and without an answer they fit
    both cases."""
    seen = set()
    for number, chart in enumerate(random_charts(24, seed=37)):
        status = STATUSES[number % len(STATUSES)]
        answers = {"status": status} if status else {}
        facts = love.calculate(chart, NOW, {"answers": answers})
        lines = plan_and_answers(love.build_text(facts))
        assert len(lines) >= 4 + 3 * 7
        couple = [line for line in lines if FOR_A_COUPLE.search(line)]
        if status in ("", "single"):
            assert not couple, (status, couple)
        else:
            assert facts["book"]["topic"].talk is words.LOVE_TOGETHER
            seen.update(couple)
    # A reader who is seeing someone keeps the words for two.
    assert seen
    assert words.topic_for("single").talk is words.LOVE_SINGLE
    assert words.topic_for("").talk is words.TALKS["love"]
    for talk in (words.LOVE_SINGLE, words.LOVE_TOGETHER, words.TALKS["love"]):
        assert set(talk.questions) == set(words.LOVE_TOGETHER.questions)
        for band in ("stronger", "ordinary", "quieter"):
            assert len(talk.steps[band]) == 4


def test_the_first_page_names_an_earlier_stretch_that_is_almost_as_strong(
    made,
):
    """The first page said "Strongest stretch for marriage: August 2031 to
    January 2032, from age 32" where January to June 2030 scores within
    half a point (31 of 150 random charts, the median 38 months sooner).
    Only the dates chapter said that there is no need to wait."""
    with_one = without = 0
    for facts, text in made:
        timing = facts["book"]["timing"]
        rival = timing_words.sooner_rival(timing)
        answer = section_of(text, "answer")["when"]
        summary = " ".join(section_of(text, "summary")["when"])
        points = love.key_points(facts)
        said = "scores almost as high and comes first"
        if rival is None:
            without += 1
            assert said not in " ".join([*answer, summary, *points])
            continue
        with_one += 1
        assert rival.first < timing.best.first
        dates = timing_words.from_to(rival.start, rival.end)
        line = love.sooner_lines(facts)[0]
        assert line.startswith(f"{dates} {said}")
        # Right after the strongest stretch, on the first page.
        assert answer[1] == line
        assert answer[0].startswith("Strongest stretch for marriage")
        assert line in points
        assert f"; {dates} {said}." in summary
    assert with_one and without



@pytest.mark.parametrize("year, elder", [(1964, False), (2000, True)])
def test_only_a_younger_buyer_is_sent_to_a_grandparent(year, elder):
    """A buyer of 62 was told to speak to a grandparent first."""
    facts = {
        "who_first": {"kind": "elder"},
        "book": {"born": date(year, 8, 2), "day": date(2026, 12, 8)},
    }
    said = love.who_first_words(facts)
    assert ("grandparent" in said) is elder
    assert set(words.WHO_FIRST_LATER) == set(words.WHO_FIRST)
