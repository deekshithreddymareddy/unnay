"""The book of the Kundli Yogas Report: dates, near misses, drawings.

The yogas themselves, their power and the old texts of the report are tested in
test_yogas.py. The exact values below were checked by hand against the chart of
the made-up person (6 September 1989, 8:40 AM, Mysuru): Virgo lagna, Mercury
in its own sign Virgo with Venus, the Moon in Libra, Saturn in Sagittarius,
Rahu in Aquarius, Jupiter in Gemini, the Sun, Mars and Ketu in Leo. On 8
December 2026 the Mercury mahadasha and the Moon antardasha run.
"""

import json
import re
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from book_checks import (
    NOW, check_banned_phrases, check_drawing_notes, check_no_age_for_ai,
    check_on_topic, check_report, find_section, make_report, random_charts,
)
from made_up_charts import main_chart, simple_chart
from reportlab.pdfbase.pdfmetrics import stringWidth

from vama import calculate_chart
from vama.constants import SIGN_LORDS, SIGNS
from vama.drawing import SMALLEST_TEXT
from vama.reports import yogas
from vama.reports.base import (
    build_request, drop_repeated_facts, least_share, section_texts,
)
from vama.reports.book_facts import day_text, house_visits
from vama.reports.checks import find_problems
from vama.reports.timing_words import SUPPORTIVE, number_text
from vama.reports.yoga_facts import great_rows, near_yogas
from vama.reports.topics.yogas import TOPIC
from vama.reports.yoga_words import (
    GIFTS, LIFTED_OPENINGS, YOGA_WORDS, YOUNG_SWAPS,
)
from vama.reports.yogas import REPORT
from vama_web.kundli_view import chart_yogas_view
from vama_web.exports.look import BODY, BOLD, load_everything

PYJHORA = Path(__file__).parent / "pyjhora"
REFERENCES = json.loads((PYJHORA / "reference.json").read_text())["charts"]
SKY = json.loads((PYJHORA / "sky.json").read_text())
# The drawings that only this report has, by the section they stand in.
WITH_YOGAS = {"answer", "ranking", "web", "wake", "mahadashas", "near"}
WITHOUT_YOGAS = {"raja", "web", "wake", "mahadashas", "near", "ground"}


@pytest.fixture(scope="module")
def main_facts():
    """The facts of the made-up person."""
    return yogas.calculate(main_chart(), NOW)


@pytest.fixture(scope="module")
def made():
    """Pairs of facts and text for 40 random charts."""
    pairs = []
    for chart in random_charts(40, seed=29):
        facts = yogas.calculate(chart, NOW)
        pairs.append((facts, yogas.build_text(facts)))
    return pairs


def without_yogas(facts: dict, nearly: bool) -> dict:
    """Takes real facts. Gives them as if the chart had no yoga at all.

    nearly says if the combinations that are nearly complete stay.
    """
    empty = dict(facts, yogas=[], has_kemadruma=False, popular_gajakesari=False)
    empty["periods"] = [dict(item, yogas=[]) for item in facts["periods"]]
    empty["mahadashas"] = [
        dict(item, woken=[]) for item in facts["mahadashas"]
    ]
    if not nearly:
        empty["near"] = []
    return empty


def report_from(facts: dict):
    """Takes facts. Gives the finished report made from exactly these."""
    kind = replace(REPORT, calculate=lambda chart, now: facts)
    return make_report(kind, main_chart())


def section_of(text: dict, section_id: str) -> dict:
    """Takes the text of build_text and an id. Gives that section."""
    for item in text["sections"]:
        if item["id"] == section_id:
            return item
    raise AssertionError(section_id)


def text_of(item: dict) -> str:
    """Takes a section. Gives all its sentences as one text."""
    return " ".join(section_texts(item))


# --- The whole book --------------------------------------------------------

def test_forty_random_charts_pass_every_check():
    for number, chart in enumerate(random_charts(40, seed=29)):
        report = make_report(REPORT, chart, number)
        check_report(report)
        assert report.graphics_count == REPORT.graphics == 18


def test_twenty_random_charts_pass_the_shared_word_checks():
    """Window words, drawing notes, the topics the book keeps, and no age in
    a section that an AI may rewrite."""
    for number, chart in enumerate(random_charts(20, seed=31)):
        report = make_report(REPORT, chart, number)
        check_banned_phrases(report)
        check_drawing_notes(report)
        check_on_topic(report, TOPIC.keeps)
        check_no_age_for_ai(report)


def test_the_free_page_counts_the_same_yogas():
    """The free kundli page and the report never give a different count."""
    for chart in random_charts(20, seed=37):
        facts = yogas.calculate(chart, NOW)
        assert chart_yogas_view(chart)["count"] == len(facts["yogas"])
        ids = [yoga["id"] for yoga in facts["yogas"]]
        assert "yogakaraka" not in ids and "kemadruma" not in ids
        missing = [entry["name"] for entry in facts["not_found"]]
        assert "Yogakaraka" not in " ".join(missing)
        assert "Kemadruma" not in " ".join(missing)


@pytest.mark.parametrize("nearly", [True, False])
def test_a_chart_without_yogas_is_a_whole_book(main_facts, nearly):
    report = report_from(without_yogas(main_facts, nearly))
    check_report(report)
    assert report.graphics_count == REPORT.graphics
    drawn = {graphic["after"] for graphic in report.more_graphics}
    assert WITHOUT_YOGAS <= drawn
    titles = [part["title"] for part in report.chapters]
    assert "What your chart has instead" in titles
    answer = text_of(find_section(report, "answer"))
    assert answer.startswith(
        "Yogas: 0. Raja yogas: 0. First to lean on: Mercury."
    )
    assert "none of the 21 yogas we check, and so it has no Raja yoga" in (
        answer
    )


def test_title_and_shop_texts():
    assert REPORT.title == "Kundli Yogas Report"
    assert REPORT.subtitle == (
        "The special combinations already in your chart, ranked by power, and "
        "when each one wakes up"
    )
    assert REPORT.price == 39900
    assert REPORT.group == "Self & Destiny"
    assert 3 <= len(REPORT.inside) <= 5
    assert (REPORT.pages, REPORT.graphics) == (61, 18)


def test_the_first_lines_say_how_many_are_raja_yogas(made):
    """Many buyers hope for a Raja yoga, so the answer says plainly if there
    are none, and what the chart has instead."""
    for facts, text in made:
        answer = section_of(text, "answer")
        first = answer["paragraphs"][0]
        found = facts["yogas"]
        raja = sum(yoga["id"] in ("raja", "raja_weaker") for yoga in found)
        word = "yoga" if len(found) == 1 else "yogas"
        assert first.startswith(f"Your chart has {len(found)} {word}.")
        assert answer["found"][0].startswith(
            f"Yogas: {len(found)}. Raja yogas: {raja}."
        )
        if raja == 0:
            assert (
                "Not one of them is a Raja yoga" in first
                or "It is not a Raja yoga" in first
            )
            assert re.match(r"(Instead|What your chart has instead)",
                            answer["paragraphs"][1])
        elif len(found) > raja:
            assert answer["paragraphs"][1].startswith("Besides that")


def test_the_same_best_window_everywhere(made):
    for facts, text in made:
        best = facts["timing"].best.dates
        assert any(best in line for line in text["key_points"])
        answer = section_of(text, "answer")
        assert f"strongest stretch in the next five years is {best}" in (
            text_of(answer)
        )
        together = f"Strongest stretch for all of them together: {best}"
        assert any(line.startswith(together) for line in answer["when"])
        # The stretches for a new role stand in date order.
        assert any(
            line.startswith(f"Strongest stretch for trying a new role: {best}")
            for line in section_of(text, "fits")["when"]
        )


def test_every_yoga_has_all_parts_of_a_chapter(made):
    """Found, meaning, dates, help and proof, and never the same sentence."""
    for facts, text in made:
        sentences = []
        for number, yoga in enumerate(facts["yogas"], start=1):
            item = section_of(text, f"yoga_{number}")
            assert item["found"] and item["paragraphs"] and item["facts"]
            dates = " ".join(item["when"])
            if yoga["wake"]["antar"]:
                assert yoga["wake"]["antar"]["start"] in dates
            for paragraph in item["paragraphs"]:
                sentences.extend(re.split(r"(?<=\.) ", paragraph))
        long_ones = [line for line in sentences if len(line) > 30]
        assert len(long_ones) == len(set(long_ones))


def test_only_the_core_may_be_rewritten(made):
    """Few sections, no names or places, and each draft passes its checks."""
    for facts, _ in made[:20]:
        sections = yogas.build_text(facts)["sections"]
        drop_repeated_facts(sections)
        share = least_share(sections)
        marked = []
        letters = 0
        for item in sections:
            if not item["rewrite"]:
                continue
            marked.append(item["id"])
            request = build_request(item, share)
            letters += len(str(request))
            assert find_problems(request["draft"], request) == [], item["id"]
        assert marked[:2] == ["answer", "raja"]
        assert 3 <= len(marked) <= 8
        assert letters < 15000


def test_no_promise_and_no_fear_in_our_own_sections(made):
    own = re.compile(r"^(answer|raja|ranking|web|yoga_\d+|kemadruma|wake|"
                     r"mahadashas|periods|near|carriers|ground|fits\S*)$")
    for _, text in made:
        for item in text["sections"]:
            if not own.match(item["id"]):
                continue
            words = text_of(item)
            # "will" as a noun, as in "your will to begin", is allowed.
            assert not re.search(
                r"\b(you|it|this|they|yoga) will\b|\bshould\b|\blucky\b",
                words,
            )
            assert not re.search(r"\b(Rahu|Ketu) rules\b", words)
            assert "—" not in words


# --- Golden values of the made-up person -----------------------------------

def test_the_yogas_and_their_wake_up_dates(main_facts):
    found = {}
    for yoga in main_facts["yogas"]:
        wake = yoga["wake"]
        antar = wake["antar"]
        found[yoga["id"]] = (
            yoga["power"], yoga["power_now"], yoga["active_until"],
            (antar["lord"], antar["acts"], antar["start"], antar["end"]),
        )
    assert found == {
        "bhadra": (70, 90, "27 April 2036",
                   ("Mercury", "Mercury", "30 April 2042", "28 April 2043")),
        "neecha_bhanga": (63, 83, "27 April 2036",
                          ("Venus", "Venus", "23 September 2036",
                           "23 November 2037")),
        "raja": (53, 73, "27 April 2036",
                 ("Venus", "Venus", "23 September 2036", "23 November 2037")),
        "anapha": (53, 73, "27 April 2036",
                   ("Venus", "Venus", "23 September 2036",
                    "23 November 2037")),
        "vimala": (35, 40, "",
                   ("Ketu", "Sun", "27 April 2036", "23 September 2036")),
        # Rahu sits in Aquarius and acts for Saturn.
        "raja_weaker": (15, 20, "",
                        ("Rahu", "Saturn", "23 October 2028", "13 May 2031")),
        "amala": (15, 15, "",
                  ("Jupiter", "Jupiter", "13 May 2031", "18 August 2033")),
        "sarala": (10, 15, "",
                   ("Mars", "Mars", "27 October 2027", "23 October 2028")),
    }


def test_the_long_short_and_sky_turns(main_facts):
    by_id = {yoga["id"]: yoga["wake"] for yoga in main_facts["yogas"]}
    # The Mercury mahadasha runs now, and the next one is 120 years away.
    assert by_id["bhadra"]["maha"] is None
    assert by_id["raja"]["maha"]["start"] == "28 April 2043"
    assert by_id["vimala"]["maha"]["lord"] == "Ketu"
    short = by_id["raja"]["pratyantar"]
    assert (short["lord"], short["start"], short["end"]) == (
        "Mercury", "26 March 2027", "7 June 2027",
    )
    jupiter = by_id["raja"]["Jupiter"]
    assert (jupiter["sign"], jupiter["start"], jupiter["end"]) == (
        "Virgo", "26 November 2027", "28 February 2028",
    )
    # Jupiter is in Leo, over the Sun, on the day of the report.
    assert by_id["vimala"]["Jupiter"]["runs_now"]
    assert by_id["vimala"]["Jupiter"]["end"] == "25 January 2027"
    saturn = by_id["raja_weaker"]["Saturn"]
    assert (saturn["over"], saturn["start"]) == (["Jupiter"], "31 May 2032")


def test_nearly_complete_and_the_five_great_yogas(main_facts):
    near = [(entry["id"], entry["missing"]) for entry in main_facts["near"]]
    assert near == [
        ("dhana_special", "Jupiter is neither with it nor aspects it"),
        ("durudhara", "The 2nd sign from it has no planet that counts"),
        ("raja_weaker", "Mercury does not aspect Saturn in return, and the "
                        "rule asks for both"),
    ]
    assert main_facts["near"][0]["next"]["start"] == "23 October 2028"
    great = {row["planet"]: (row["sign"], row["angle"])
             for row in main_facts["great"]}
    assert great == {
        "Mars": (False, False), "Mercury": (True, True),
        "Jupiter": (False, True), "Venus": (False, True),
        "Saturn": (False, True),
    }


def test_the_answer_of_the_made_up_person(main_facts):
    text = yogas.build_text(main_facts)
    assert text["highlight"] == {
        "small": "In your chart", "big": "8 yogas, 2 of them Raja yogas",
        "note": "Most powerful now: Bhadra yoga of Mercury, 90 out of 100",
    }
    assert text["key_points"][:3] == [
        "What we found in your chart: 8 yogas, 2 of them Raja yogas.",
        "Strongest right now: Bhadra yoga of Mercury, with a power of 90 "
        "out of 100.",
        "This yoga is active now, without a break until 27 April 2036.",
    ]
    answer = section_of(text, "answer")["paragraphs"]
    assert answer[0] == (
        "Your chart has 8 yogas. 2 of them are Raja yogas, the combination "
        "that old books tie to rise and standing: 1 in the full form and 1 in "
        "the weaker one. At the moment, 4 of the 8 are active."
    )
    assert main_facts["timing"].best.dates == "December 2026 to May 2027"


# --- The parts added after reading the book as a customer ------------------

def test_the_glance_table_opens_the_answer(main_facts):
    text = yogas.build_text(main_facts)
    assert [item["id"] for item in text["sections"]][:3] == [
        "glance", "numbers", "answer",
    ]
    glance = section_of(text, "glance")
    assert not glance["rewrite"]
    rows = glance["table"]["rows"]
    assert glance["table"]["head"] == [
        "Yoga", "What it gives, and where", "Now", "Next strong period",
    ]
    assert len(rows) == len(main_facts["yogas"])
    assert rows[0] == [
        "Bhadra yoga with Mercury",
        "A quick and exact mind, seen first in your 1st house (self and "
        "personality)",
        "Awake now, until Apr 2036", "From Apr 2042 (age 52)",
    ]
    # A short period runs for it, which the first answer calls a light touch.
    assert rows[6][2:] == ["Lightly touched", "From May 2031 (age 41)"]
    assert rows[7][2:] == ["Lightly touched", "From Oct 2027 (age 38)"]


def test_the_glance_table_names_the_strongest_part_of_a_waking(main_facts):
    """A next strong period inside the present waking is not a second
    waking: the table calls it the strongest part."""
    yoga = dict(
        main_facts["yogas"][0], in_dasha=True,
        turn_end=datetime(2027, 11, 14, tzinfo=timezone.utc),
        until_month="November 2027",
    )
    yoga["wake"] = dict(yoga["wake"], antar=dict(
        yoga["wake"]["antar"],
        begins=datetime(2027, 4, 15, tzinfo=timezone.utc),
        month=yogas.local_month(main_chart(), datetime(
            2027, 4, 15, tzinfo=timezone.utc)),
        end_month=yogas.local_month(main_chart(), datetime(
            2027, 11, 14, tzinfo=timezone.utc)),
    ))
    assert yogas.now_cell(yoga) == "Awake now, until Nov 2027"
    assert yogas.next_cell(main_facts, yoga) == (
        "Strongest part: Apr 2027 to Nov 2027 (age 37)"
    )
    later = dict(yoga, turn_end=datetime(2027, 3, 1, tzinfo=timezone.utc))
    assert yogas.next_cell(main_facts, later) == "From Apr 2027 (age 37)"


def test_the_numbers_have_one_short_key_near_the_front(main_facts):
    item = section_of(yogas.build_text(main_facts), "numbers")
    assert not item["rewrite"]
    rows = item["table"]["rows"]
    assert [row[0] for row in rows] == [
        "Yoga power, 0 to 100", "Planet points (strength table)",
        "House points (sarvashtakavarga)", "Month score, 0 to 10",
    ]
    assert rows[0][1].startswith("50 or more is strong, 30 to 49 medium")
    assert rows[1][1].startswith("6 or more is strong, 1 to 5 medium")
    assert rows[2][1].startswith("30 or more is strong, 25 to 29 average")
    assert rows[3][1].startswith("six months that average 5.5 or more")


def test_a_score_just_under_the_mark_is_never_shown_as_the_mark():
    """5.47 is not supportive, so it must not be printed as 5.5 next to
    "No six months here reach 5.5"."""
    assert number_text(5.47) == "5.4"
    assert number_text(5.45) == "5.4"
    assert number_text(5.449) == "5.4"
    assert number_text(5.5) == "5.5"
    assert number_text(5.56) == "5.6"
    assert number_text(6.04) == "6.0"
    for average in (5.45, 5.46, 5.48, 5.49, 5.4999):
        assert float(number_text(average)) < SUPPORTIVE


def test_a_quiet_first_yoga_is_strongest_from_birth(main_facts):
    first = dict(main_facts["yogas"][0], in_dasha=False, active_reasons=[])
    facts = dict(main_facts, yogas=[first, *main_facts["yogas"][1:]])
    points = yogas.key_points(facts)
    assert points[1] == (
        "Strongest from birth: Bhadra yoga of Mercury, with a power of 90 "
        "out of 100."
    )
    assert points[2] == (
        "It is quiet now; its next strong period, an antardasha, begins on "
        "30 April 2042, at age 52."
    )
    assert "middle turn" not in " ".join(points)


def test_the_answer_names_the_yoga_of_the_birth_day(main_facts):
    assert main_facts["day_yoga"] == "Indra"
    answer = text_of(section_of(yogas.build_text(main_facts), "answer"))
    day = "Your free kundli also shows Indra, the yoga of your birth day."
    assert day in answer
    assert main_facts["day_yoga_number"] == 26
    assert "It is the 26th of 27 such yogas" in answer


def test_neecha_bhanga_leads_with_the_lift(main_facts):
    item = section_of(yogas.build_text(main_facts), "yoga_2")
    assert item["found"][0].startswith(
        "Venus is lifted out of its hardest sign, Virgo: Mercury, the lord of "
        "its sign Virgo, is in an angle from the lagna;"
    )
    assert item["paragraphs"][0].startswith(
        "Your Venus starts in its hardest sign and is lifted by three "
        "conditions, which is what Neecha Bhanga means."
    )


def test_each_yoga_says_now_and_the_next_strong_period(main_facts):
    text = yogas.build_text(main_facts)
    bhadra = section_of(text, "yoga_1")["when"]
    assert bhadra[0] == (
        "Now: your Bhadra yoga is awake, without a break until 27 April 2036."
    )
    assert (
        "Next strong period of the Bhadra yoga: the antardasha of Mercury, "
        "from 30 April 2042 to 28 April 2043, at age 52."
    ) in bhadra
    assert section_of(text, "yoga_7")["when"][0] == (
        "Now: your Amala yoga is lightly touched, by a short period."
    )
    assert section_of(text, "yoga_5")["when"][0] == (
        "Now: your Vimala yoga is lightly touched, by Jupiter or Saturn in "
        "the sky."
    )


def test_the_sky_passes_stand_in_one_table(main_facts):
    item = section_of(yogas.build_text(main_facts), "wake-sky")
    assert item["found"] and item["when"] and item["helps"] and item["facts"]
    assert item["table"]["head"] == ["Yoga", "Jupiter passes", "Saturn passes"]
    rows = item["table"]["rows"]
    # The whole pass with its breaks, as in the house sections.
    assert rows[0] == [
        "Bhadra yoga with Mercury",
        "26 November 2027 to 25 August 2029, with breaks from February 2028 "
        "to July 2028 and from December 2028 to March 2029",
        "22 October 2038 to 26 September 2041, with breaks from April 2039 "
        "to July 2039 and from January 2041 to February 2041",
    ]
    # Mercury and Venus share Virgo, so the same long pass is given once.
    assert rows[1][1:] == ["Same pass as above", "Same pass as above"]
    assert rows[4][:2] == [
        "Vimala yoga with the Sun",
        "Now, until 24 July 2028, with breaks from January 2027 to June 2027 "
        "and from November 2027 to February 2028",
    ]


def test_the_pass_table_and_the_house_sections_agree():
    """Each pass of the table is a visit of the house sections, with the
    same first day, last day and breaks (both use visits_in)."""
    checked = 0
    for chart in [main_chart(), *random_charts(8, seed=41)]:
        facts = yogas.calculate(chart, NOW)
        for yoga in facts["yogas"]:
            for slow in ("Jupiter", "Saturn"):
                found = yoga["wake"][slow]
                if not found:
                    continue
                cell = yogas.pass_cell(found)
                if cell.startswith("Not in"):
                    continue
                house = 1 + (SIGNS.index(found["sign"])
                             - chart.lagna.point.sign_index) % 12
                lines = house_visits(chart, house, NOW)
                if found["runs_now"]:
                    start = f"{slow} is passing through this house now, until "
                    wanted = f"{start}{cell.removeprefix('Now, until ')}."
                else:
                    wanted = (f"{slow} passes through {found['sign']}, this "
                              f"house, from {cell}.")
                assert wanted in lines, (wanted, lines)
                checked += 1
    assert checked >= 30


def test_a_lifted_planet_is_told_as_lifted_in_the_planet_chapter(main_facts):
    item = section_of(yogas.build_text(main_facts), "planet-venus")
    assert item["paragraphs"][0] == (
        "Venus starts in its hardest sign, Virgo, and your chart lifts it: "
        "the section on your Neecha Bhanga yoga shows how."
    )
    assert "debilitated" not in text_of(item)
    assert "Venus in Virgo: its hardest sign, lifted by Neecha Bhanga" in (
        item["facts"]
    )
    # Its sign text keeps only what fits this book, so the opening may be
    # left out; where the "debilitated" sentence stays, it is replaced.
    assert set(LIFTED_OPENINGS) == {
        "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
    }


def test_rahu_and_ketu_get_a_planet_section_only_while_they_run(made):
    for facts, text in made:
        running = []
        if facts["dasha"]:
            running = [facts["dasha"]["maha"], facts["dasha"]["antar"]]
        for planet in facts["book"]["planets"]:
            if planet["name"] in ("Rahu", "Ketu"):
                assert planet["name"] in running
        carry = section_of(text, "planets")["paragraphs"][0]
        # A node is never called strong or weak, only read through its lord.
        assert not re.search(r"Of these,[^.]*\b(Rahu|Ketu)\b", carry), carry


def test_young_readers_read_studies_in_the_shared_chapters(made):
    young = 0
    for facts, text in made:
        if not facts["young"]:
            continue
        young += 1
        for item in text["sections"]:
            words = " ".join(item["paragraphs"] + item["helps"])
            for old, _ in YOUNG_SWAPS:
                assert old not in words, (item["id"], old)
    assert young >= 3
    assert yogas.young_words(
        "A slow month in your career may therefore feel like a verdict on "
        "you."
    ) == (
        "A slow month in your studies or work may therefore feel like a "
        "verdict on you."
    )


def test_each_yoga_section_has_a_short_scene_and_lines_of_its_own(made):
    seen = 0
    for facts, text in made:
        if facts["dasha"] is None:
            continue
        for number, yoga in enumerate(facts["yogas"], start=1):
            item = section_of(text, f"yoga_{number}")
            words = " ".join(item["paragraphs"])
            assert re.search(
                r"runs now(, acting for [\w ]+,)? and gives this gift|"
                r"also wakes your|tends to work in the background", words
            ), words
            daily = YOGA_WORDS[yoga["id"]].daily
            first = yogas.first_sentence(daily)
            if first in words:
                seen += 1
                # Only the first sentence of the shared scene is kept.
                if first != daily:
                    assert daily not in words
    assert seen >= 20


def test_a_strongest_stretch_that_is_also_the_nearest_is_named_once():
    chart = calculate_chart(
        datetime(1994, 11, 27, 6, 35), 26.8467, 80.9462, tz="Asia/Kolkata"
    )
    facts = yogas.calculate(chart, NOW)
    assert yogas.year_line(facts) == (
        "Your strongest stretch is also your nearest good one: it opens in "
        f"{facts['timing'].best.start}."
    )


def test_the_web_names_the_planet_to_build_on(main_facts):
    item = section_of(yogas.build_text(main_facts), "web")
    assert item["helps"][0] == (
        "If you build on one planet, start with Mercury. It tends to do well "
        "when you write, calculate, explain or trade."
    )


def test_gentle_words_for_mars_and_kemadruma(main_facts):
    assert GIFTS["Mars"] == "taking action"
    item = yogas.kemadruma_section(dict(main_facts, moon_house=2))
    assert item["paragraphs"][1].startswith(
        "Old verses read this pattern gloomily. We leave that reading out, "
        "because it does not fit the many settled people who have it."
    )


def test_the_yogakaraka_is_a_note_outside_the_count(made):
    seen = 0
    for facts, text in made:
        karaka = facts["karaka"]
        ids = [item["id"] for item in text["sections"]]
        if not karaka:
            assert "yogakaraka" not in ids
            continue
        seen += 1
        assert karaka not in facts["yogas"]
        item = section_of(text, "yogakaraka")
        name = karaka["planets"][0]
        assert item["heading"] == f"Your Yogakaraka planet: {name}"
        assert not item["rewrite"]
        assert "Yogakaraka" not in text_of(section_of(text, "glance"))
    assert seen >= 5


def test_short_turns_last_a_month_or_more(made):
    for facts, _ in made:
        for yoga in facts["yogas"]:
            short = yoga["wake"]["pratyantar"]
            if short:
                assert short["days"] >= 30, short


def test_sky_passes_bring_the_yoga_forward(made):
    found = 0
    for _, text in made:
        words = " ".join(text_of(item) for item in text["sections"])
        # Said once in general, then by the name of each yoga.
        assert words.count("brings the yoga forward") <= 1
        found += len(re.findall(r"which brings your [A-Z][\w ()]+ forward\.",
                                words))
    assert found >= 10


def test_the_wake_section_says_who_is_awake(made):
    for facts, text in made:
        if not facts["yogas"]:
            continue
        first = section_of(text, "wake")["paragraphs"][0]
        assert first.startswith(
            "A yoga is there from birth, yet for long stretches it may hardly "
            "be felt. That is why this report gives each one its waking dates."
        )
        all_awake = yogas.count_active(facts["yogas"]) == len(facts["yogas"])
        assert ("Today every one of yours is awake" in first or
                "Today yours is awake" in first) == all_awake
        assert "Today 0 of" not in first


def test_young_readers_get_a_line_for_studies(made):
    young = 0
    for facts, text in made:
        item = section_of(text, "fits")
        lists = [named["name"] for card in item["cards"]
                 for named in card["lists"]]
        assert ("In your studies" in lists) == facts["young"]
        young += facts["young"]
        if facts["young"]:
            assert "in your studies" in text_of(item)
    assert young >= 3


def test_only_the_first_three_yogas_go_to_the_ai_without_dates(made):
    year = re.compile(r"\b(19|20)\d\d\b|\bage \d")
    for _, text in made:
        for item in text["sections"]:
            found = re.fullmatch(r"yoga_(\d+)", item["id"])
            if not found or not item["rewrite"]:
                continue
            assert int(found.group(1)) <= 3
            assert not year.search(" ".join(item["paragraphs"])), item["id"]


# --- Small charts with one rule each ---------------------------------------

def test_great_rows_follow_the_verse():
    # Mars in Capricorn is exalted, and Capricorn is the 10th from Aries.
    rows = {row["planet"]: row for row in great_rows(
        simple_chart("Aries", Mars="Capricorn", Saturn="Leo")
    )}
    assert (rows["Mars"]["sign"], rows["Mars"]["angle"]) == (True, True)
    assert (rows["Saturn"]["sign"], rows["Saturn"]["angle"]) == (False, False)


def test_a_great_planet_out_of_the_angles_is_nearly_there():
    # Capricorn is the 9th house from Taurus, so only the angle is missing.
    chart = simple_chart("Taurus", Mars="Capricorn")
    assert "ruchaka" in [entry["id"] for entry in near_yogas(chart)]
    chart = simple_chart("Aries", Mars="Taurus", Venus="Taurus")
    assert "malavya" in [entry["id"] for entry in near_yogas(chart)]
    assert "ruchaka" not in [entry["id"] for entry in near_yogas(chart)]


# --- The same dates as PyJHora ---------------------------------------------

def reference_chart(reference: dict):
    """Takes one saved chart. Gives our chart for the same birth."""
    birth = reference["birth"]
    return calculate_chart(
        datetime.fromisoformat(birth["local_time"]), birth["latitude"],
        birth["longitude"], tz=birth["tz"],
    )


def their_moment(text: str, reference: dict) -> datetime:
    """Takes a time saved by PyJHora with the birth's offset. Gives it."""
    offset = timedelta(hours=reference["utc_offset_hours"])
    return datetime.fromisoformat(text).replace(tzinfo=timezone(offset))


@pytest.mark.parametrize("reference", REFERENCES,
                         ids=lambda item: item["birth"]["name"])
def test_wake_up_antardashas_are_those_of_pyjhora(reference):
    """The first coming antardasha whose lord, or the lord of the node's
    sign, forms the yoga. PyJHora gives the antardashas, we pick by the
    same rule."""
    chart = reference_chart(reference)
    facts = yogas.calculate(chart, NOW)
    checked = 0
    for yoga in facts["yogas"]:
        theirs = None
        for _, lord, start, end in reference["dasha"]:
            begins = their_moment(start, reference)
            acts = lord
            if lord in ("Rahu", "Ketu"):
                # A node acts for the lord of its sign, in PyJHora's chart.
                acts = SIGN_LORDS[reference["d1"][lord][0]]
            if begins > NOW and acts in yoga["planets"]:
                theirs = (lord, day_text(chart, begins),
                          day_text(chart, their_moment(end, reference)))
                break
        ours = yoga["wake"]["antar"]
        if theirs is None:
            continue  # beyond the years that PyJHora listed
        assert (ours["lord"], ours["start"], ours["end"]) == theirs
        checked += 1
    assert checked >= 1


def their_stays(planet: str) -> list[tuple]:
    """Gives PyJHora's stays of a slow planet: (sign, start, end) in UTC."""
    changes = SKY["signs"][planet]
    stays = []
    for (start, sign), (end, _) in zip(changes, changes[1:]):
        stays.append((
            sign,
            datetime.fromisoformat(start).replace(tzinfo=timezone.utc),
            datetime.fromisoformat(end).replace(tzinfo=timezone.utc),
        ))
    return stays


@pytest.mark.parametrize("reference", REFERENCES,
                         ids=lambda item: item["birth"]["name"])
def test_passes_of_jupiter_and_saturn_are_those_of_pyjhora(reference):
    """The next stay of Jupiter or Saturn in the birth sign of a planet of
    the yoga, as far as PyJHora's list of sign changes goes."""
    chart = reference_chart(reference)
    facts = yogas.calculate(chart, NOW)
    checked = 0
    for yoga in facts["yogas"]:
        signs = {reference["d1"][name][0] for name in yoga["planets"]}
        for slow in ("Jupiter", "Saturn"):
            theirs = None
            for sign, start, end in their_stays(slow):
                if end > NOW and sign in signs:
                    theirs = (SIGNS[sign], day_text(chart, max(start, NOW)),
                              day_text(chart, end))
                    break
            ours = yoga["wake"][slow]
            first_change = their_stays(slow)[0][1]
            if ours and ours["runs_now"] and NOW < first_change:
                # PyJHora's list begins later, so only the end is known.
                assert ours["end"] == day_text(chart, first_change)
                checked += 1
                continue
            if theirs is None:
                continue  # after the last change in PyJHora's list
            assert (ours["sign"], ours["start"], ours["end"]) == theirs
            checked += 1
    assert checked >= 2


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


def own_scenes(text: dict, wanted: set) -> list[dict]:
    """Takes a text. Gives the drawings that stand in the wanted sections."""
    own = []
    for one in text["more_graphics"]:
        if one["kind"] == "scene" and one["after"] in wanted:
            own.append(one)
    return own


def test_text_in_drawings_never_overlaps(made, main_facts):
    load_everything()
    texts = [text for _, text in made]
    for nearly in (True, False):
        texts.append(yogas.build_text(without_yogas(main_facts, nearly)))
    for text in texts:
        wanted = WITH_YOGAS if text["graphic"].get("kind") == "bars" else (
            WITHOUT_YOGAS
        )
        scenes = own_scenes(text, wanted)
        assert {scene["after"] for scene in scenes} == wanted
        for scene in scenes:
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


def test_the_ranking_follows_the_power_now(made):
    for facts, text in made:
        if not facts["yogas"]:
            continue
        rows = text["graphic"]["rows"]
        assert [row["now"] for row in rows] == [
            yoga["power_now"] for yoga in facts["yogas"]
        ]
        assert [row["now"] for row in rows] == sorted(
            (row["now"] for row in rows), reverse=True
        )


def test_the_wake_up_timeline_marks_today(made):
    for _, text in made:
        scene, = [one for one in text["more_graphics"]
                  if one["after"] == "wake"]
        reds = [shape for shape in scene["shapes"]
                if shape["look"] == "line-red"]
        assert reds
        words = [shape["words"] for shape in scene["shapes"]
                 if shape["shape"] == "words" and shape["look"] == "alert"]
        assert words == ["today"]


def test_the_map_joins_the_planets_of_each_yoga(main_facts):
    text = yogas.build_text(main_facts)
    scene, = [one for one in text["more_graphics"] if one["after"] == "web"]
    assert "Mercury and Venus join in 3" in scene["alt"]
    assert "Mercury forms 1 by itself" in scene["alt"]


def test_the_count_drawing_says_yoga_for_one(made):
    """The alt text of the count drawing never says "1 yogas" or "has 3. 0"."""
    for facts, text in made:
        drawing, = [graphic for graphic in text["more_graphics"]
                    if graphic["title"] == "How many yogas a chart has"]
        assert "1 yogas" not in drawing["alt"]
        assert "1 yoga:" in drawing["alt"]
        assert re.match(r"Your chart has \d+ yogas?\. Charts with 0 yogas: ",
                        drawing["alt"]), drawing["alt"]


def test_kemadruma_names_the_wider_reading_of_the_angles():
    """A Moon with Jupiter, Venus and Mercury in the 4th sign from it was
    said to stand by itself, with nothing more (30 December 2026).
    Parashara counts the angles from the lagna; Brihat Jataka 13.3 does not
    say from where, and 40 of 57 such charts among 1,500 random ones have a
    planet in an angle from the Moon. The section now says so."""
    from vama.chart_rules import sign_of_planet
    from vama.planet_rules import count_houses
    from vama.reports import yogas as report
    from vama.yogas import FIVE_PLANETS, find_yogas

    seen = set()
    for chart in random_charts(600, seed=5):
        if not any(yoga["id"] == "kemadruma" for yoga in find_yogas(chart)):
            continue
        angles = report.moon_angles(chart)
        if bool(angles) in seen:
            continue
        seen.add(bool(angles))
        facts = report.calculate(chart, NOW)
        part = report.kemadruma_section(facts)
        text = " ".join(part["paragraphs"])
        assert part["found"][0].endswith("in an angle from your lagna.")
        if not angles:
            assert len(part["found"]) == 1
            assert "Brihat Jataka" not in text
            assert report.WIDER_SOURCE not in part["facts"]
        else:
            moon = sign_of_planet(chart, "Moon")
            for name in angles:
                assert name in FIVE_PLANETS
                place = count_houses(moon, sign_of_planet(chart, name))
                assert place in (4, 7, 10)
                assert name in part["found"][1]
            assert "Brihat Jataka of Varahamihira (13.3)" in text
            assert report.WIDER_SOURCE in part["facts"]
            # An order saved before this fact still gets its section.
            old = dict(facts)
            del old["moon_angles"]
            assert len(report.kemadruma_section(old)["found"]) == 1
        if len(seen) == 2:
            break
    assert seen == {True, False}


def test_the_waking_table_names_a_short_turn_that_runs_today():
    """The section of a yoga said "A short turn runs today, until 22
    December 2026" and the table of the waking chapter called the same yoga
    "Lightly touched" or "Quiet" (56 of 150 random charts, 30 December
    2026). The table now says "Short turn now", and the text above it gives
    the last day once."""
    from vama.reports import yogas as report

    seen = set()
    for chart in random_charts(60, seed=11):
        facts = report.calculate(chart, NOW)
        if not facts["yogas"]:
            continue
        part = report.wake_section(facts)
        rows = part["table"]["rows"]
        short = 0
        ends = set()
        for yoga, row in zip(facts["yogas"], rows):
            turn = report.short_turn_today(yoga)
            if yoga["in_dasha"]:
                assert row[1].startswith("Active until ")
            elif turn:
                short += 1
                assert row[1] == report.SHORT_TURN_NOW
                ends.add(turn["end"])
            else:
                assert row[1] in ("Lightly touched", "Quiet")
        opening = part["paragraphs"][0]
        assert ("A short turn" in opening) == bool(short)
        if short:
            # One pratyantardasha runs at a time, so one date serves all.
            assert len(ends) == 1
            assert opening.endswith(f", until {ends.pop()}.")
        if short and len(rows) > 1:
            assert f"runs today for {short} of them, until " in opening
        seen.add(bool(short))
    assert seen == {True, False}



def test_a_short_turn_is_a_light_touch():
    """The first answer says "lightly touched if only a short period ...
    reaches one of its planets", and the yoga was called quiet beside its own
    short turn (30 December 2026)."""
    yoga = {
        "in_dasha": False, "active_reasons": [],
        "wake": {"running": [{"level": "pratyantardasha", "days": 90}]},
    }
    assert yogas.state_of(yoga) == "lightly touched"
    yoga["wake"]["running"][0]["days"] = 10  # too short to be named
    assert yogas.state_of(yoga) == "quiet"


def test_a_chapter_counts_the_yogas_that_it_names():
    """"Jupiter wakes 2 yogas: Raja yoga (weaker form)" named one of two."""
    raja = {"name": "Raja yoga, weaker form"}
    dhana = {"name": "Dhana yoga"}
    facts = {"yogas": [raja, raja, dhana, dhana]}

    def line(*woken):
        """Gives the sentence of a Jupiter mahadasha that wakes these."""
        return yogas.mahadasha_sentence(
            facts, {"lord": "Jupiter", "woken": list(woken)}
        )

    assert line(raja, raja) == "Jupiter wakes 2 Raja yogas (weaker form)"
    assert line(raja, dhana) == (
        "Jupiter wakes 2 yogas: Raja yoga (weaker form) and Dhana yoga"
    )
    assert line(raja, raja, dhana) == (
        "Jupiter wakes 3 yogas: 2 Raja yogas (weaker form) and Dhana yoga"
    )
    assert line(dhana) == "Jupiter wakes 1 yoga: Dhana yoga"


def test_the_planet_with_the_most_yoga_points_comes_first():
    """The report began with the lord of the 9th house, so "look at Jupiter
    first" stood beside three yogas of Mars and none stronger."""
    for number, chart in enumerate(random_charts(20, seed=8)):
        facts = yogas.calculate(chart, NOW)["book"]
        totals = {
            name: sum(link.points for link in facts["links"][name])
            for name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter",
                         "Venus", "Saturn")
        }
        first = facts["planets"][0]["name"]
        assert totals[first] == max(totals.values()), number
