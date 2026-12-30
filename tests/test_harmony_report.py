"""Tests of the paid Couple Compatibility Report (id harmony).
Everybody here is made up.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest
from book_checks import (
    NOW, check_banned_phrases, check_drawing_notes, check_no_age_for_ai,
    check_on_topic, check_report, details_for, find_section, make_report,
    random_charts,
)
from made_up_charts import main_chart
from reportlab.pdfbase.pdfmetrics import stringWidth

from vama import calculate_chart
from vama.chart_rules import sign_of_planet
from vama.drawing import SMALLEST_TEXT, WIDTH
from vama.matching import match_charts
from vama.reports import harmony
from vama.reports.base import build_request, create_report, section_texts
from vama.reports.checks import FORBIDDEN, find_problems
from vama.reports.harmony_words import (
    GANA_TEMPER, TEMPER_MEETS, element_of,
)
from vama.reports.timing_words import band_of, bands
from vama.spouse_timing import Month
from vama.topic_timing import ScoredMonth, find_timing
from vama.writer import SampleWriter
from vama_web.exports.look import BODY, BOLD, printable

NUMBER = 40
PYJHORA_FILE = Path(__file__).parent / "pyjhora" / "matching.json"
LETTERS = {"h": 0.5, "a": 1.5}
OWN_SECTIONS = (
    "answer", "love-you", "love-partner", "love-side", "agree", "rub",
    "friction-1", "friction-2", "friction-3", "mars-venus", "sevenths",
    "talk-you", "talk-partner", "talk-together", "talk-plan", "calm-storm",
    "clocks", "fits", "fits-home", "fits-peace", "method", "points",
    "limits",
)
# The sections that speak about the partner's chart.
PARTNER_SECTIONS = (
    "love-partner", "love-side", "mars-venus", "sevenths", "talk-partner",
)
# A joined score printed as a number: "0.4 of 10", "average 1.7".
JOINED_SCORE = re.compile(
    r"\d+(\.\d)? (of|out of) 10\b|average \d|under 1\b"
)
NEVER = re.compile(
    r"\b(divorc\w*|break(s|ing)? up|broke up|split up|cheat\w*|"
    r"unfaithful|infidel\w*|sex\w*|violen\w*|abus\w*|will you stay|"
    r"stay together)\b",
    re.IGNORECASE,
)


def partner_chart():
    """Gives the made-up partner: 14 March 1993, 6:20 PM, Pune."""
    return calculate_chart(
        datetime(1993, 3, 14, 18, 20), 18.5196, 73.8554, tz="Asia/Kolkata"
    )


def make_pair(chart, partner, side: str, now=NOW):
    """Takes two charts. Gives the finished report in standard wording."""
    return create_report(
        harmony.REPORT, chart, now, SampleWriter(),
        {"chart": partner, "buyer_is": side},
    )


@pytest.fixture(scope="module")
def reports():
    """Gives the reports of 40 random pairs."""
    made = []
    for number, chart in enumerate(random_charts(NUMBER)):
        made.append(make_report(harmony.REPORT, chart, number))
    return made


@pytest.fixture(scope="module")
def all_facts():
    """Gives the facts of the same 40 pairs."""
    made = []
    for number, chart in enumerate(random_charts(NUMBER)):
        made.append(harmony.calculate(
            chart, NOW, details_for(harmony.REPORT, number)
        ))
    return made


@pytest.fixture(scope="module")
def main_facts():
    """Gives the facts of the main made-up person and the made-up partner."""
    return harmony.calculate(
        main_chart(), NOW, {"chart": partner_chart(), "buyer_is": "groom"}
    )


@pytest.fixture(scope="module")
def main_report():
    """Gives the report of the same two people."""
    return make_pair(main_chart(), partner_chart(), "groom")


def texts_of(item: dict) -> str:
    """Takes a section. Gives everything that a buyer reads in it."""
    texts = [item["heading"], item["tag"], *section_texts(item)]
    for card in item["cards"]:
        texts.extend([card["title"], card["tag"]])
    if item["table"]:
        texts.extend(item["table"]["head"])
        for row in item["table"]["rows"]:
            texts.extend(row)
    return "\n".join(texts)


def whole_text(report) -> str:
    """Takes a report. Gives all that a buyer reads in it."""
    parts = [*report.key_points, *report.highlight.values()]
    for item in report.sections:
        parts.append(texts_of(item))
    return "\n".join(parts)


# --- Every report ----------------------------------------------------------

def test_every_report_passes_the_common_checks(reports):
    for report in reports:
        check_report(report)
        check_banned_phrases(report)
        check_drawing_notes(report)
        check_no_age_for_ai(report)
        check_on_topic(report, harmony.TOPIC.keeps)
        # The chapter on houses keeps only the 7th and the 4th house, so a
        # book is a little shorter than before; quality counts over length.
        assert report.words >= 9000
        assert report.graphics_count == harmony.REPORT.graphics


def test_key_points_and_focus(reports):
    for report in reports:
        assert 4 <= len(report.key_points) <= 6
        body = "\n".join(texts_of(item) for item in report.sections)
        for line in report.key_points:
            assert 30 <= len(line) <= 120, line
            assert FORBIDDEN.search(line) is None, line
            assert " will " not in line
            for date in re.findall(r"[A-Z][a-z]+ \d{4} to [A-Z][a-z]+ \d{4}",
                                   line):
                assert date in body
        assert 2 <= len(report.focus) <= 4


def test_three_friction_points_with_all_their_parts(reports, all_facts):
    for report, facts in zip(reports, all_facts):
        shown = facts["frictions"][:harmony.FRICTIONS_SHOWN]
        assert len(shown) == 3
        weights = [point["weight"] for point in facts["frictions"]]
        assert weights == sorted(weights, reverse=True)
        for number, point in enumerate(shown, start=1):
            item = find_section(report, f"friction-{number}")
            assert point["title"] in item["heading"]
            assert item["found"] and item["when"] and item["helps"]
            assert item["facts"] == [point["source"]]
            assert point["daily"] in item["paragraphs"]


# --- The main pair, worked out by hand -------------------------------------

def test_main_pair_points(main_facts):
    """Libra (Vishakha 4) and Scorpio (Jyeshtha 2): two Rakshasa stars, the
    lords Venus and Mars are neutral and enemy, and the Moons are 2/12."""
    match = main_facts["match"]
    assert match.find("gana").points == 6
    assert match.find("maitri").points == 3
    assert match.find("bhakoot").points == 0
    assert [(point["id"], point["weight"])
            for point in main_facts["frictions"]] == [
        ("distance", 5), ("pace", 5), ("mars-moon", 4), ("minds", 3.2),
        ("elements", 3), ("home", 3.0), ("mercury", 3), ("steps", 3),
    ]
    assert [(point["id"], point["weight"])
            for point in main_facts["agreements"]] == [
        ("temper", 6), ("venus", 2),
    ]


def test_main_pair_dates(main_facts):
    timing = main_facts["timing"]
    assert timing.best.dates == "December 2026 to May 2027"
    assert timing.careful.dates == "August 2029 to November 2029"
    assert main_facts["lower"] == {"you": 31, "partner": 5, "equal": 0}
    assert sum(main_facts["months"]["hot"]) == 6


def test_a_month_keeps_the_lower_score_minus_mars(all_facts):
    for facts in all_facts:
        months = facts["months"]
        for own, other, joined, hot in zip(
            months["own"], months["other"], months["joined"], months["hot"]
        ):
            lower = min(own.score, other.score)
            if hot:
                lower -= harmony.MARS_POINTS
            assert joined.score == round(max(0, lower), 1)


def test_the_answer_names_the_same_windows_and_points(reports, all_facts):
    """The answer, the WHEN chapter and the weather section name the same
    windows, with the names of this book."""
    for report, facts in zip(reports, all_facts):
        answer = texts_of(find_section(report, "answer"))
        when = texts_of(find_section(report, "when"))
        calm = texts_of(find_section(report, "calm-storm"))
        for role in facts["roles"]:
            assert harmony.window_dates(role["stretch"]) in answer
            assert role["name"] in when
            start = role["stretch"].start
            assert str(start.year) in calm
        assert "Calmest stretch" in answer and "Calmest stretch" in when
        first = facts["frictions"][0]
        assert first["title"] == report.highlight["big"]
        assert first["fact"] in answer


def test_turning_the_side_changes_only_gana():
    """The side decides from which side the old tables are read."""
    chart = main_chart()
    for partner in random_charts(12, seed=55):
        groom = match_charts(chart, partner, "groom")
        bride = match_charts(chart, partner, "bride")
        for name in ("maitri", "bhakoot"):
            assert groom.find(name).points == bride.find(name).points


# --- Words ---------------------------------------------------------------

def test_no_verdict_no_score_and_no_hard_subjects(reports, main_report):
    for report in (*reports, main_report):
        text = whole_text(report)
        found = NEVER.search(text)
        assert found is None, found.group()
        # Months are counted "of 36" too; a total of points never is.
        assert re.search(r"of 36(?! months)", text) is None
        assert "36-point" not in text
        for item in report.sections:
            if item["id"] in OWN_SECTIONS:
                assert harmony.AVOIDED.search(texts_of(item)) is None


def test_the_safety_sentence_appears_once(reports):
    for report in reports:
        assert whole_text(report).count(harmony.SAFETY) == 1
        assert harmony.SAFETY in find_section(report, "answer")["paragraphs"]


def test_groom_and_bride_only_name_the_side_of_the_table(reports):
    for report in reports:
        for item in report.sections:
            text = texts_of(item).lower()
            if item["id"] == "method":
                assert "groom" in text and "bride" in text
                assert "says nothing about either of you" in text
            else:
                assert "groom" not in text and "bride" not in text
            for word in (" he ", " she ", " his ", " her ", " husband",
                         " wife"):
                assert word not in text, (item["id"], word)


def test_strained_is_explained_where_it_is_used(main_report):
    answer = texts_of(find_section(main_report, "answer"))
    when = texts_of(find_section(main_report, "when"))
    assert "More strained only means more friction than usual" in answer
    assert "more friction than usual, nothing more" in when
    assert "modern method" in when
    paragraphs = find_section(main_report, "when")["paragraphs"]
    assert tuple(paragraphs[:len(harmony.HOW_CALM)]) == harmony.HOW_CALM
    assert "Compare months with each other, not with 10." in when


def test_no_joined_score_and_no_old_words(reports):
    """The joined score runs low for every couple, so it is never printed
    as a number; and the old words for the months are gone."""
    for report in reports:
        text = whole_text(report)
        assert JOINED_SCORE.search(text) is None, JOINED_SCORE.search(text)
        for old in ("stormier", "Stormier", "two and twelve", "five and nine",
                    "fairly even", "effort and offers", "move on"):
            assert old not in text, old


# --- Privacy ---------------------------------------------------------------

def test_only_the_buyers_own_chart_can_reach_an_ai_service():
    """The same buyer with two partners has the same rewritable texts."""
    chart = main_chart()
    first = make_pair(chart, partner_chart(), "groom")
    second = make_pair(chart, random_charts(3)[2], "bride")
    texts = []
    for report in (first, second):
        requests = []
        for item in report.sections:
            if item["rewrite"]:
                requests.append((item["id"], build_request(item, 0.9)))
        texts.append(requests)
    assert texts[0] == texts[1]
    own = [name for name, _ in texts[0]]
    assert "love-you" in own and "talk-you" in own
    for name in own:
        assert "partner" not in name


def test_every_draft_passes_the_check_for_the_ai_service(reports):
    for report in reports:
        for item in report.sections:
            if item["rewrite"]:
                words = "\n".join(item["paragraphs"])
                assert re.search(r"\bpartner\b", words) is None
                assert find_problems(
                    "\n\n".join(item["paragraphs"]), build_request(item, 0.9)
                ) == []


def test_birth_details_of_the_partner_are_never_printed(main_report):
    saved = main_report.to_json()
    for secret in ("1993", "18:20", "6:20", "Pune", "18.51", "73.85"):
        assert secret not in saved, secret


def test_the_partner_has_to_be_an_adult_and_the_side_known():
    young = calculate_chart(
        datetime(2009, 1, 5, 10, 0), 18.5196, 73.8554, tz="Asia/Kolkata"
    )
    with pytest.raises(ValueError, match="18"):
        harmony.calculate(
            main_chart(), NOW, {"chart": young, "buyer_is": "bride"}
        )
    with pytest.raises(ValueError, match="side"):
        harmony.calculate(
            main_chart(), NOW, {"chart": partner_chart(), "buyer_is": "x"}
        )


# --- Special pairs ---------------------------------------------------------

def test_two_people_with_one_chart():
    """Everything is equal, so many texts need their other wording."""
    report = make_pair(main_chart(), main_chart(), "bride")
    check_report(report)
    facts = harmony.calculate(
        main_chart(), NOW, {"chart": main_chart(), "buyer_is": "bride"}
    )
    ids = [point["id"] for point in facts["frictions"]]
    for same in ("temper", "minds", "distance", "pace", "elements", "steps"):
        assert same not in ids
    assert facts["lower"]["equal"] == harmony.MONTHS
    clocks = texts_of(find_section(report, "clocks"))
    assert "for both of you" in clocks
    assert "Both of you are in an antardasha" in clocks


def test_a_pair_with_one_moon_sign(all_facts):
    """Some random pairs share a Moon sign: no distance point then."""
    charts = random_charts(200)
    found = 0
    for number, chart in enumerate(charts):
        details = details_for(harmony.REPORT, number)
        if (sign_of_planet(chart, "Moon")
                != sign_of_planet(details["chart"], "Moon")):
            continue
        facts = harmony.calculate(chart, NOW, details)
        ids = [point["id"] for point in facts["agreements"]]
        assert "distance" in ids
        check_report(make_report(harmony.REPORT, chart, number))
        found += 1
        if found == 2:
            break
    assert found


def test_an_old_buyer_without_a_running_dasha():
    old = calculate_chart(
        datetime(1906, 3, 2, 5, 10), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    later = datetime(2031, 6, 1, 12, tzinfo=timezone.utc)
    for chart, partner in ((old, main_chart()), (main_chart(), old)):
        facts = harmony.calculate(
            chart, later, {"chart": partner, "buyer_is": "groom"}
        )
        text = harmony.build_text(facts)
        clocks = [
            item for item in text["sections"] if item["id"] == "clocks"
        ][0]
        assert "for one of you it is complete" in clocks["paragraphs"][0]


def test_relation_of_two_lords():
    """By the table of natural friendship, in both directions."""
    assert harmony.lords_level("Sun", "Sun") == "same"
    assert harmony.lords_level("Sun", "Moon") == "good"
    assert harmony.lords_level("Venus", "Mars") == "neutral"
    assert harmony.lords_level("Moon", "Mercury") == "mixed"
    assert harmony.lords_level("Sun", "Saturn") == "opposed"


# --- PyJHora ---------------------------------------------------------------

def saved_points(table: list[str], match) -> float:
    """Takes a saved table and a match. Gives PyJHora's points for the pair."""
    bride = match.bride.star * 4 + match.bride.pada - 1
    groom = match.groom.star * 4 + match.groom.pada - 1
    letter = table[bride][groom]
    return LETTERS[letter] if letter in LETTERS else float(letter)


def test_maitri_and_gana_against_pyjhora(all_facts):
    """Graha Maitri is the same. Gana differs only where PyJHora uses
    another printed chart (see test_matching.py)."""
    saved = json.loads(PYJHORA_FILE.read_text(encoding="utf-8"))["tables"]
    known = {
        ("Deva", "Manushya"): (4, 6), ("Deva", "Rakshasa"): (2, 0),
        ("Manushya", "Rakshasa"): (1, 0), ("Rakshasa", "Deva"): (0, 1),
    }
    for facts in all_facts:
        match = facts["match"]
        assert match.find("maitri").points == saved_points(
            saved["maitri"], match
        )
        ours = match.find("gana").points
        theirs = saved_points(saved["gana"], match)
        if ours != theirs:
            key = (match.bride.gana, match.groom.gana)
            assert known[key] == (ours, theirs)


# --- Drawings --------------------------------------------------------------

def own_drawings(facts: dict) -> list[dict]:
    """Takes the facts. Gives the drawings that belong to this report only."""
    return [harmony.fit_rub_drawing(facts), *harmony.drawings_for(facts)]


def text_places(scene: dict) -> list[tuple]:
    """Takes a drawing. Gives (words, left, top, right, bottom) of its texts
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


def test_texts_never_overlap_or_leave_a_drawing(all_facts, main_facts):
    same = harmony.calculate(
        main_chart(), NOW, {"chart": main_chart(), "buyer_is": "groom"}
    )
    for facts in (*all_facts, main_facts, same):
        scenes = own_drawings(facts)
        assert len(scenes) >= 4
        for scene in scenes:
            assert scene["width"] == WIDTH
            assert len(scene["alt"]) > 20, scene["title"]
            places = text_places(scene)
            for number, first in enumerate(places):
                name, left, top, right, bottom = first
                assert 0 <= left and right <= WIDTH, (scene["title"], name)
                assert 0 <= top and bottom <= scene["height"], name
                for other in places[number + 1:]:
                    apart = (
                        right <= other[1] or other[3] <= left
                        or bottom <= other[2] or other[4] <= top
                    )
                    assert apart, (scene["title"], name, other[0])


# --- The entry in the shop -------------------------------------------------

def test_the_report_type():
    kind = harmony.REPORT
    assert kind.id == "harmony"
    assert kind.title == "Couple Compatibility Report"
    assert kind.subtitle == (
        "For couples already together: where you agree, where you clash, and "
        "how to talk"
    )
    assert kind.price == 49900
    assert kind.group == "Love & Marriage"
    assert kind.needs == "partner"
    assert kind.charts == ("d1", "partner-d1", "d9", "partner-d9")


def test_the_method_names_sources_and_modern_methods(main_report):
    text = texts_of(find_section(main_report, "method"))
    for words in (
        "Muhurta Chintamani", "Daivajna Manohara", "Phaladeepika",
        "Brihat Parashara Hora Shastra", "modern method",
        "does not add up the 36 points",
    ):
        assert words in text, words
    points = find_section(main_report, "points")
    assert len(points["table"]["rows"]) == (
        len(harmony.FRICTION) + len(harmony.AGREEMENT)
    )


def test_a_side_without_antardashas_is_named_plainly():
    """A 120-year cycle that is complete gives "none left", not a gap."""
    text = harmony.window_names_text({"you": [], "partner": ["Rahu"]})
    assert text == "none left for you, Rahu for your partner"
    assert harmony.months_text(1) == "1 month"
    assert harmony.months_text(35) == "35 months"


# --- The fixes of December 2026 (PLAN R-harmony) -----------------------------

def test_the_topic_of_this_book():
    """Love and home only, the D9 marriage reading, no sky chapter, and the
    book's own names for windows and bands."""
    topic = harmony.TOPIC
    assert topic.keeps == frozenset({"love", "home"})
    assert topic.marriage and not topic.sky
    assert topic.names.strongest == "Calmest stretch"
    assert topic.names.another == "Also calm"
    assert topic.names.quiet == "Most strained stretch"
    assert topic.names.bands == {
        "stronger": "calmer", "ordinary": "ordinary",
        "quieter": "more strained",
    }
    assert topic.names.low_even == topic.names.low_spread == ""
    # Every theme that pushes for a talk has a quieter version.
    assert "Raise one avoided subject gently, in one sentence, on a calm " \
        "evening, and leave the full talk for a calmer month." in \
        topic.months[3].quiet


def test_no_sky_chapter_and_the_marriage_reading(reports):
    for report in reports:
        ids = [item["id"] for item in report.sections]
        assert "when-sky" not in ids
        assert "talk-plan" in ids
        d9 = find_section(report, "d9")
        assert "staying power" not in d9["heading"]


def test_third_person_golden():
    """Borrowed sentences about "you" are turned to the partner."""
    cases = {
        "When somebody sees your effort, you grow generous and playful.":
            "When somebody sees their effort, they grow generous and "
            "playful.",
        "A sincere word of thanks can feed you like a warm meal.":
            "A sincere word of thanks can feed them like a warm meal.",
        "You warm up slowly, and then you tend to stay.":
            "They warm up slowly, and then they tend to stay.",
        "Even people who disagree with you can find you pleasant.":
            "Even people who disagree with them can find them pleasant.",
        "The person you correct most is usually yourself.":
            "The person they correct most is usually themselves.",
        "You're at ease with what is yours.":
            "They're at ease with what is theirs.",
    }
    for before, after in cases.items():
        assert harmony.third_person(before) == after


def test_partner_traits_keep_traits_only():
    """Faults, sentences that lean on a dropped one, other people's "they"
    and sides of life outside love and home are left out."""
    text = (
        "You love by looking after people. The cost is that you forget "
        "yourself. This can tire you. People trust your care. Both of you "
        "may want the last word."
    )
    assert harmony.partner_traits(text) == (
        "They love by looking after people. People trust their care."
    )
    assert harmony.partner_traits("Disappointment may follow a beautiful "
                                  "beginning.") == ""


def test_the_partner_is_never_called_weak(reports):
    """No "weak" and no negative points for the partner: the side-by-side
    tables say "quieter", and the partner's lines have no points."""
    for report in reports:
        for item in report.sections:
            if item["id"] not in PARTNER_SECTIONS:
                continue
            for line in section_texts(item):
                if "partner" in line:
                    assert "weak" not in line and "(-" not in line, line
                    assert "points)" not in line, line
            if item["table"]:
                for row in item["table"]["rows"]:
                    assert "weak" not in row, item["id"]
            for paragraph in item["paragraphs"]:
                if paragraph.startswith(("A few traits", "Read for",
                                         "The old reading")):
                    borrowed = paragraph.split(": ", 1)[1]
                    assert re.search(r"\byou(r|rs|rself)?\b", borrowed,
                                     re.I) is None, paragraph
                if "Read for them, it suggests this:" in paragraph:
                    borrowed = paragraph.split("this: ", 1)[1]
                    assert re.search(r"\byou(r|rs|rself)?\b", borrowed,
                                     re.I) is None, paragraph


def test_right_now_and_the_month_it_eases(reports, all_facts):
    """When today is strained, the answer, the key points and the cover
    say so. It eases in the first later month whose band is above the
    strained band (challenge correction), never earlier."""
    strained = calm = 0
    for report, facts in zip(reports, all_facts):
        now = harmony.right_now(facts)
        answer = texts_of(find_section(report, "answer"))
        if now is None:
            calm += 1
            assert "Right now you are" not in answer
            assert "Right now" not in report.highlight["note"]
            continue
        strained += 1
        today = facts["today"]
        timing = facts["timing"]
        expected = None
        for month in timing.months:
            if (month.month - today > 0
                    and band_of(timing, month.score) != "quieter"):
                expected = month.month
                break
        assert now["ease"] == expected
        assert "Right now you are" in answer
        assert "Right now" in report.highlight["note"]
        assert any(line.startswith("Right now") for line in report.key_points)
        if expected is not None and expected - now["until"] > 0:
            assert f"It tends to ease from {expected}" in answer
    assert strained and calm


def test_a_single_strained_month_is_not_called_a_run(all_facts):
    """A reader looks up "the next run of more strained months" in the
    table of months and finds one month (30 December 2026; 15 of 150
    random pairs)."""
    single = longer = 0
    for facts in all_facts:
        if harmony.right_now(facts) is not None:
            continue
        today = facts["today"]
        later = [run for run in facts["storm_runs"]
                 if run["first"] - today > 0]
        text = harmony.calm_today_text(facts)
        if not later:
            assert "No more strained month follows" in text
        elif later[0]["length"] == 1:
            single += 1
            assert text.endswith(
                f"The next more strained month is {later[0]['first']}."
            )
            assert "run of" not in text
        else:
            longer += 1
            assert text.endswith(
                "The next run of more strained months begins in "
                f"{later[0]['first']}."
            )
    assert single and longer


def test_one_moon_in_a_good_house_is_not_called_each(reports, all_facts):
    """With one Moon in a kendra or trikona of the other chart and the
    other Moon outside, the point has 1.5 of its 3. It was still named
    "Each Moon in a good house of the other" (66 of 150 random pairs)."""
    one = both = 0
    for report, facts in zip(reports, all_facts):
        point = next(
            (p for p in facts["agreements"] if p["id"] == "moons-placed"),
            None,
        )
        if point is None:
            continue
        if point["weight"] == 3:
            both += 1
            assert point["title"].startswith("Each Moon")
            continue
        one += 1
        assert point["weight"] == 1.5
        assert point["short"] == harmony.ONE_MOON_SHORT
        assert point["title"] == harmony.ONE_MOON_TITLE
        assert "Each Moon" not in point["daily"]
        in_yours = harmony.count_houses(
            facts["you"]["lagna"], facts["partner"]["moon"].sign
        )
        whose = "Your Moon"
        if in_yours in harmony.STRONG_HOUSES:
            whose = "Your partner's Moon"
        assert point["daily"].startswith(whose)
        text = whole_text(report)
        assert "Each Moon in a good house" not in text
        assert "each Moon in a good house" not in text
    assert one and both


def test_the_clock_sentence_follows_today(reports, all_facts):
    for report, facts in zip(reports, all_facts):
        clocks = texts_of(find_section(report, "clocks"))
        if harmony.right_now(facts) is not None:
            assert "shared plans may move more easily now" not in clocks
        else:
            assert "for now keep plans small" not in clocks


def test_the_talk_plan_on_one_page(reports, all_facts):
    for report, facts in zip(reports, all_facts):
        item = find_section(report, "talk-plan")
        assert not item["rewrite"]
        assert item["chapter"] == "How to talk when it is tense"
        text = texts_of(item)
        assert harmony.ASK_FIRST in text
        for point in facts["frictions"][:harmony.FRICTIONS_SHOWN]:
            assert point["talk"] in text
        for moon in (facts["you"]["moon"], facts["partner"]["moon"]):
            assert harmony.PEACE[harmony.element_of(moon.sign)] in text
        months = harmony.mars_months_text(facts)
        if months:
            assert months in text
        assert "Right now" in text


def test_mars_months_are_listed_with_dates(reports, all_facts):
    for report, facts in zip(reports, all_facts):
        text = texts_of(find_section(report, "calm-storm"))
        assert "Your calmest stretch, " in text
        assert "The six-month window" not in text
        hot = harmony.hot_months(facts)
        if hot:
            assert f"in {len(hot)} of these 36 months: " \
                f"{harmony.mars_months_text(facts)}." in text
        for role in facts["roles"]:
            assert harmony.partner_window_line(role) in text


def test_month_spans_golden():
    months = [Month(2027, 3), Month(2027, 4), Month(2027, 11),
              Month(2029, 7), Month(2029, 8), Month(2029, 9)]
    assert harmony.month_spans_text(months) == (
        "March and April 2027, November 2027 and July to September 2029"
    )
    assert harmony.month_spans_text([Month(2027, 12), Month(2028, 1)]) == (
        "December 2027 and January 2028"
    )


def test_the_jobs_at_home_give_no_count(reports):
    for report in reports:
        item = find_section(report, "fits-home")
        assert item["heading"] == "Which jobs each of you may enjoy leading"
        assert item["table"]["head"] == ["Work at home", "Planet",
                                         "May enjoy leading"]
        for row in item["table"]["rows"]:
            assert not any(character.isdigit() for character in "".join(row))
        assert any("each of you leads about half" in paragraph
                   for paragraph in item["paragraphs"])
        assert "By this table you may lead" not in texts_of(item)


def test_negative_strength_is_drawn_to_the_left(all_facts):
    for facts in all_facts[:10]:
        drawing = harmony.home_drawing(facts)
        bars = [shape for shape in drawing["shapes"]
                if shape["shape"] == "box"]
        scale = harmony.LANE / (harmony.STRENGTH_HIGH - harmony.STRENGTH_LOW)
        for number, row in enumerate(facts["tasks"]):
            for side, (key, left, _) in enumerate(harmony.LANES):
                bar = bars[number * 2 + side]
                zero = left - harmony.STRENGTH_LOW * scale
                if row[key] < 0:
                    assert bar["x"] + bar["width"] <= zero + 0.01
                else:
                    assert bar["x"] >= zero - 0.01


def test_drawings_have_legends_and_true_colour_words(all_facts):
    facts = all_facts[0]
    for drawing in (harmony.weather_drawing(facts), harmony.fits_drawing(facts),
                    harmony.talk_drawing(facts), harmony.home_drawing(facts),
                    harmony.rub_drawing(facts)):
        assert drawing["legend"], drawing["title"]
        for shape in drawing["shapes"]:
            if shape["shape"] == "words":
                assert not re.search(r"\b(Dark|White|Blue)\b", shape["words"])
    weather = harmony.weather_drawing(facts)
    assert [entry["label"] for entry in weather["legend"]] == [
        "Calmer months", "Ordinary months", "More strained months",
        "Mars on a Moon sign",
    ]
    assert "Filled bars" in harmony.fits_drawing(facts)["note"]


def test_planet_pictures_are_named(all_facts):
    facts = all_facts[0]
    for drawing in (harmony.wheel_drawing(facts), harmony.talk_drawing(facts),
                    harmony.home_drawing(facts)):
        words = [shape["words"] for shape in drawing["shapes"]
                 if shape["shape"] == "words"]
        for shape in drawing["shapes"]:
            if shape["shape"] == "planet":
                assert shape["name"] in words, (drawing["title"], shape)


def test_the_limits_name_the_tables_plainly(main_report):
    text = texts_of(find_section(main_report, "limits"))
    assert ("Old printed tables differ slightly on a few temper pairs. We "
            "follow Muhurta Chintamani with the points of Daivajna "
            "Manohara.") in text
    assert "PyJHora" not in text and "our tests" not in text


def test_moon_distances_have_plain_names():
    for title in harmony.DISTANCE_TITLES.values():
        assert not re.search(r"\b(two|five|six) and (twelve|nine|eight)$",
                             title)
    assert "Moons in neighbouring signs" in harmony.DISTANCE_TITLES[2]


def test_month_cards_show_the_partners_short_periods(reports):
    for report in reports:
        lines = []
        for one_card in find_section(report, "year-months")["cards"]:
            for named_list in one_card["lists"]:
                if named_list["name"] == "Dates that matter":
                    lines.extend(named_list["items"])
        partner = [line for line in lines if "your partner's short period"
                   in line]
        assert partner
        for line in partner:
            assert re.fullmatch(
                r"\d+ [A-Z][a-z]+, your partner's short period of (the )?"
                r"[A-Z][a-z]+ \(pratyantardasha\) begins\.", line
            ), line


# --- Second fix round: windows, dates and a couple's words -------------------

def months_of(facts: dict, stretch) -> list[str]:
    """Takes a named window. Gives the band of each of its months."""
    return facts["bands"][stretch.first:stretch.first + stretch.length]


def test_named_windows_hold_to_their_bands(all_facts, main_facts):
    """A calm window never holds a more strained month and begins and ends
    on a calmer one; the most strained window never holds a calmer month and
    begins and ends on a more strained one (40 random couples)."""
    for facts in (*all_facts, main_facts):
        for role in facts["roles"]:
            bands = months_of(facts, role["stretch"])
            assert 1 <= len(bands) <= harmony.WINDOW_MOST
            if role["role"] in ("strongest", "another"):
                assert "quieter" not in bands, role
                if "stronger" in facts["bands"]:
                    assert bands[0] == bands[-1] == "stronger", role
            else:
                assert role["role"] == "quiet"
                assert "stronger" not in bands, role
                assert bands[0] == bands[-1] == "quieter", role
        calm = harmony.calmest(facts)["stretch"]
        assert facts["timing"].best == calm
        also = harmony.role_named(facts, "another")
        if also is not None:
            gap = abs(also["stretch"].first - calm.first)
            assert gap > min(also["stretch"].length, calm.length)


def test_band_window_golden():
    """Made-up months: the calm window is the run of high months, not the
    best block of six, and the strained one the run of low months."""
    # 36 months of 3 (ordinary on a range of 0 to 6, whose thirds are 2):
    # calmer runs at 4-6 and 20-21, more strained ones at 15 and 30-32.
    scores = [3.0] * 36
    for place in (4, 5, 6, 20, 21):
        scores[place] = 6.0
    for place in (15, 30, 31, 32):
        scores[place] = 0.0
    scores[7] = 3.5
    months = [ScoredMonth(Month(2027, 1) + place, score, "steady")
              for place, score in enumerate(scores)]
    timing = find_timing(months)
    # The best block of six begins on an ordinary month, at place 2.
    assert timing.best.first == 2
    windows = harmony.couple_windows(timing, bands(timing))
    assert (windows["calm"].first, windows["calm"].length) == (4, 3)
    assert (windows["also"].first, windows["also"].length) == (20, 2)
    assert (windows["strained"].first, windows["strained"].length) == (30, 3)
    # Even months: the best six stand for the calmest, nothing else.
    even = find_timing([ScoredMonth(month.month, 3.0, "steady")
                        for month in months])
    windows = harmony.couple_windows(even, bands(even))
    assert windows == {"calm": even.best, "also": None, "strained": None}


def test_no_window_word_contradicts_a_month_card(reports):
    """The tip names the first month of the calmest stretch, and no card
    of a month inside a named window calls it the other way."""
    for report in reports:
        cards = {one["title"]: one["tag"]
                 for one in find_section(report, "year-months")["cards"]}
        when = find_section(report, "when")
        for line in when["helps"]:
            found = re.match(r"Note (\w+ \d{4}), the first month", line)
            if found and found.group(1) in cards:
                assert cards[found.group(1)].startswith("calmer")
        for title, tag in cards.items():
            if "calmest stretch" in tag:
                # Ordinary months may sit inside; more strained ones never.
                assert not tag.startswith("more strained"), (title, tag)
        text = texts_of(when)
        for words in ("still ordinary", "Even these months are ordinary",
                      "Support stays close to its highest",
                      "No six months outside", "nearest good stretch",
                      "from age", "average"):
            assert words not in text, words


def test_dates_that_matter_rise_by_day(reports):
    for report in reports:
        for one_card in find_section(report, "year-months")["cards"]:
            for named_list in one_card["lists"]:
                if named_list["name"] != "Dates that matter":
                    continue
                days = [int(line.split(" ", 1)[0])
                        for line in named_list["items"]
                        if line[0].isdigit()]
                assert days == sorted(days), one_card["title"]


def test_no_career_readings_and_no_far_dates(reports):
    """The couple's book leaves out borrowed career readings, reads the
    month cards' houses for the home, and names no period that begins
    after the 36 months of the book."""
    for report in reports:
        last = int(find_section(report, "when")["heading"][-4:])
        for item in report.sections:
            texts = list(item["paragraphs"]) + list(item["helps"])
            for one_card in item["cards"]:
                texts.extend(one_card["paragraphs"])
                for named_list in one_card["lists"]:
                    texts.extend(named_list["items"])
            for text in texts:
                assert harmony.CAREER_WORDS.search(text) is None, text
            if item["id"] in OWN_SECTIONS:
                # A period that runs now may end later; none may begin later.
                for line in item["when"]:
                    for year in re.findall(
                        r"(?:from|on) \d+ [A-Z][a-z]+ (20\d\d)", line
                    ):
                        assert int(year) <= last, line
        assert "where you put yourself to work" not in whole_text(report)


def test_couple_key_points_and_book_order(reports):
    for report in reports:
        for line in report.key_points:
            assert not re.search(r"\bage \d", line), line
        ids = [item["id"] for item in report.sections]
        assert ids.index("lagna") > ids.index("fits-peace")
        houses = [name for name in ids if name.startswith("house-")]
        assert houses == ["house-7", "house-4"]
        for item in report.sections:
            if item["id"].startswith("planet-") or item["id"] in houses:
                assert any(line.startswith("Your partner's")
                           for line in item["found"]), item["id"]
        plan = find_section(report, "talk-plan")
        assert not re.search(r"\b1 (ways|Mars months|friction points)\b",
                             plan["found"][0])
        assert harmony.PAUSE in texts_of(plan)
        year = find_section(report, "year")
        assert not any(text.endswith(" for you.")
                       for text in year["paragraphs"])
        agree = find_section(report, "agree")
        for one_card in agree["cards"]:
            assert re.fullmatch(r"weight [\d.]+ of 8", one_card["tag"])
        assert "or are one and the same planet" not in whole_text(report)


def test_two_readings_of_one_temper_are_joined(reports, all_facts):
    """A gentle star in a fire sign gave "silence more often than a raised
    voice" and "flares up quickly" one after the other. A sentence now says
    how the two go together."""
    joined = 0
    for report, facts in zip(reports, all_facts):
        for who, name in (("you", "talk-you"), ("partner", "talk-partner")):
            moon = facts[who]["moon"]
            key = (moon.gana, element_of(moon.sign))
            text = texts_of(find_section(report, name))
            assert ("The star and the sign differ here" in text) == (
                key in TEMPER_MEETS)
            joined += key in TEMPER_MEETS
    assert joined
    assert {gana for gana, _ in TEMPER_MEETS} <= set(GANA_TEMPER)


def test_the_own_sign_of_the_partner_s_mercury_is_said_once():
    """With the partner's Mercury in Gemini, "Mercury is at home in this
    sign" was followed by "Mercury is in its own sign" from the shared
    reading. The reading now starts with what it adds."""
    partner = calculate_chart(
        datetime(1996, 7, 2, 14, 15), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    assert partner.planets["Mercury"].point.sign == "Gemini"
    assert main_chart().planets["Mercury"].point.sign != "Gemini"
    report = make_pair(main_chart(), partner, "groom")
    text = texts_of(find_section(report, "talk-partner"))
    assert text.count("Mercury is at home in this sign") == 1
    assert "in its own sign" not in text
    assert ("A few traits of this Mercury, from the old reading: Words, "
            "numbers and jokes come quickly.") in text
    # The shared reading is whole where no sentence stands before it.
    reading = "Mercury is in its own sign, so words come quickly. More."
    assert harmony.traits_said_once(reading, "friend") == reading
    assert harmony.traits_said_once(reading, "own") == (
        "Words come quickly. More."
    )
    assert harmony.traits_said_once("Memory. More.", "own") == "Memory. More."


def test_the_strong_seat_of_the_partner_s_mercury_is_said_once():
    """The same for Virgo: "Mercury is at home in this sign" was followed
    by "Mercury is both exalted and at home here, its strongest seat"."""
    reader = calculate_chart(
        datetime(1996, 7, 2, 14, 15), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    partner = calculate_chart(
        datetime(1995, 10, 1, 14, 15), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    assert partner.planets["Mercury"].point.sign == "Virgo"
    assert reader.planets["Mercury"].point.sign != "Virgo"
    report = make_pair(reader, partner, "groom")
    text = texts_of(find_section(report, "talk-partner"))
    assert text.count("Mercury is at home in this sign") == 1
    assert "exalted and at home" not in text
    assert "A few traits of this Mercury, from the old reading: " in text
    # The shared reading is whole where no sentence stands before it.
    reading = harmony.STRONG_SEAT_AGAIN + "More."
    assert harmony.traits_said_once(reading, "neutral") == reading
    assert harmony.traits_said_once(reading, "exalted") == "More."
