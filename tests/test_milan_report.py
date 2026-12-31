"""Tests of the paid report Kundli Milan. The points have their own file,
test_matching.py. Everybody here is made up.
"""

import re
from datetime import datetime, timezone

import pytest
from book_checks import (
    MINIMUM_WORDS, NOW, all_lines, check_banned_phrases, check_drawing_notes,
    check_no_age_for_ai, check_on_topic, check_report, details_for,
    find_section, make_report, random_charts,
)
from made_up_charts import main_chart
from reportlab.pdfbase.pdfmetrics import stringWidth

from vama import calculate_chart
from vama.drawing import SMALLEST_TEXT, WIDTH
from vama.matching import match_charts
from vama.question_manglik import CANCELLED, PRESENT
from vama.reports import milan, timing_words
from vama.reports.base import build_request, create_report, section_texts
from vama.reports.checks import FORBIDDEN, find_problems
from vama.reports.marriage_months import points_of
from vama.spouse_timing import Month, score_months
from vama.topic_timing import level_of
from vama.reports.timing_words import span_places, span_is_wider
from vama.reports.topics.milan import NO_PORUTHAMS, TOPIC
from vama.writer import SampleWriter
from vama_web.exports.look import BODY, BOLD, printable

NUMBER = 40
CONSENT = (
    "Never pressure or reject a person only because of a score or a dosha. "
    "Marriage needs the free consent of both adults."
)
SUMMARY = "The score is a traditional summary, not a test of a relationship."


def partner_chart():
    """Gives the made-up partner: 14 March 1993, 6:20 PM, Pune."""
    return calculate_chart(
        datetime(1993, 3, 14, 18, 20), 18.5196, 73.8554, tz="Asia/Kolkata"
    )


def make_pair(chart, partner, side: str, now=NOW, ordered_by=None):
    """Takes two charts. Gives the finished report in standard wording.

    ordered_by is the answer to the order question: None, "couple" or
    "family".
    """
    details = {"chart": partner, "buyer_is": side}
    if ordered_by is not None:
        details["answers"] = {"ordered_by": ordered_by}
    return create_report(milan.REPORT, chart, now, SampleWriter(), details)


def family_details(number: int) -> dict:
    """Gives the made-up details of a random pair, ordered by a relative."""
    details = details_for(milan.REPORT, number)
    details["answers"] = {"ordered_by": "family"}
    return details


@pytest.fixture(scope="module")
def reports():
    """Gives the reports of 40 random pairs."""
    made = []
    for number, chart in enumerate(random_charts(NUMBER)):
        made.append(make_report(milan.REPORT, chart, number))
    return made


@pytest.fixture(scope="module")
def family_reports():
    """Gives the family version of the first 20 random pairs."""
    made = []
    for number, chart in enumerate(random_charts(20)):
        made.append(create_report(
            milan.REPORT, chart, NOW, SampleWriter(), family_details(number)
        ))
    return made


@pytest.fixture(scope="module")
def all_facts():
    """Gives the facts of the same 40 pairs."""
    made = []
    for number, chart in enumerate(random_charts(NUMBER)):
        made.append(milan.calculate(
            chart, NOW, details_for(milan.REPORT, number)
        ))
    return made


@pytest.fixture(scope="module")
def main_facts():
    """Gives the facts of the main made-up person and the made-up partner."""
    return milan.calculate(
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


# --- Every report ----------------------------------------------------------

def test_every_report_passes_the_common_checks(reports):
    for report in reports:
        check_report(report)
        assert report.words >= MINIMUM_WORDS
        assert report.graphics_count == milan.REPORT.graphics


def test_both_versions_pass_the_book_checks(reports, family_reports):
    """The checks of the Phase 6 books, on 20 charts in both versions."""
    for report in [*reports[:20], *family_reports]:
        check_report(report)
        check_drawing_notes(report)
        check_banned_phrases(report)
        check_on_topic(report, TOPIC.keeps)
        check_no_age_for_ai(report)


def test_key_points_and_focus(reports):
    for report in reports:
        assert 4 <= len(report.key_points) <= 6
        body = "\n".join(texts_of(item) for item in report.sections)
        told = " ".join(
            " ".join(item["paragraphs"] + item["facts"])
            for item in report.sections
        )
        for line in report.key_points:
            assert 25 <= len(line) <= 120, line
            assert FORBIDDEN.search(line) is None, line
            assert " will " not in line
            assert line.rstrip(".") not in told
            for date in re.findall(r"[A-Z][a-z]+ \d{4} to [A-Z][a-z]+ \d{4}",
                                   line):
                assert date in body
        assert 2 <= len(report.focus) <= 4
        for planet in report.focus:
            assert 10 <= len(planet["why"]) <= 90, planet["why"]


# --- The main pair, worked out by hand -------------------------------------

def test_main_pair_points(main_facts):
    """Vishakha pada 2 in Libra (groom), Jyeshtha pada 2 in Scorpio (bride).

    Varna: 4 for the groom is lower than 1 for the bride, 0. Vashya: human and
    scorpion, 1. Tara: 3 stars there (bad), 26 back (8, good), 1.5. Yoni: Tiger
    and Deer, 1. Maitri: Venus and Mars are neutral to each other, 3. Gana:
    both strong-willed, 6. Bhakoot: 2nd and 12th, 0. Nadi: Antya and Adi, 8.
    The lords are no friends, so no rule sets the 0 of Bhakoot aside.
    """
    match = main_facts["match"]
    points = {koota.id: koota.points for koota in match.kootas}
    assert points == {
        "varna": 0, "vashya": 1, "tara": 1.5, "yoni": 1, "maitri": 3,
        "gana": 6, "bhakoot": 0, "nadi": 8,
    }
    assert match.total == 20.5
    assert match.set_aside == ()


def test_main_pair_mars(main_facts):
    """Mars in Leo is in the buyer's 12th house, where Leo is an exception."""
    assert main_facts["you"]["mars"]["level"] == CANCELLED
    assert main_facts["partner"]["mars"]["level"] == PRESENT
    houses = [row["house"] for row in main_facts["you"]["mars"]["rows"]]
    assert houses == ["12th", "11th", "12th"]
    houses = [row["house"] for row in main_facts["partner"]["mars"]["rows"]]
    assert houses == ["11th", "8th", "4th"]
    assert "in your partner's chart and not in yours" in (
        milan.mars_pair_text(main_facts)
    )


def test_main_pair_houses_and_periods(main_facts):
    you, partner = main_facts["you"], main_facts["partner"]
    assert (you["seventh"]["sign"], you["seventh"]["lord"]) == (
        "Pisces", "Jupiter"
    )
    assert you["seventh"]["lord_facts"]["house"] == 10
    assert (partner["seventh"]["sign"], partner["seventh"]["lord"]) == (
        "Aquarius", "Saturn"
    )
    assert partner["seventh"]["planets"] == ["Mercury", "Saturn"]
    assert [row["lord"] for row in you["running"]] == [
        "Mercury", "Moon", "Jupiter"
    ]
    # The partner's short period of the Sun ends within a week of the day
    # the report is made, so the Moon's, which follows it, is shown.
    assert [row["lord"] for row in partner["running"]] == [
        "Venus", "Mercury", "Moon"
    ]


def test_main_pair_dates(main_facts):
    timing = main_facts["timing"]
    assert timing.best.dates == "November 2027 to April 2028"
    assert timing.best.average == 6.8
    assert timing.second.dates == "March 2033 to August 2033"
    assert timing.careful.dates == "November 2029 to April 2030"
    assert main_facts["runs"] == [{
        "first": Month(2027, 11), "last": Month(2028, 7), "length": 9,
    }]
    # No sign is 2nd, 5th, 7th, 9th or 11th from both Libra and Scorpio.
    assert main_facts["jupiter"] == []
    top = main_facts["fits_you"][0]
    assert (top.place.star_name, top.total) == ("Chitra", 34.5)


def test_a_month_has_the_lower_score_of_the_two(main_facts):
    own = score_months(main_chart(), NOW)
    other = score_months(partner_chart(), NOW)
    months = main_facts["timing"].months
    assert len(months) == 84
    for first, second, joined in zip(own, other, months):
        assert first.month == second.month == joined.month
        assert joined.score == min(points_of(first), points_of(second))
        assert joined.level == level_of(joined.score)


def test_no_other_six_months_are_better_than_the_best(all_facts):
    for facts in all_facts:
        scores = [month.score for month in facts["timing"].months]
        sums = []
        for start in range(len(scores) - 5):
            sums.append(round(sum(scores[start:start + 6]), 1))
        assert sums[facts["timing"].best.first] == max(sums)
        counts = facts["lower"]
        assert sum(counts.values()) == 84
        in_runs = sum(run["length"] for run in facts["runs"])
        in_years = sum(block["good_months"] for block in facts["blocks"])
        assert in_runs == in_years


def test_three_fixed_key_points(reports, all_facts):
    """The total, Nadi and Bhakoot with the weakest koota, and Mars."""
    for report, facts in zip(reports, all_facts):
        first, second, third = report.key_points[:3]
        assert first.startswith(f"{facts['match'].total:g} of 36: ")
        assert "of 18" in first and "20.8" in first
        assert "Nadi" in second and "Bhakoot" in second
        assert third.startswith("Mangal (Mars), after the usual exceptions")
        for line in report.key_points:
            assert "dosha" not in line.lower()
            assert "manglik" not in line.lower()
            assert "page" not in line.lower()


def test_all_parts_name_the_same_windows(reports, all_facts):
    for report, facts in zip(reports, all_facts):
        timing = facts["timing"]
        best = timing.best.dates
        strongest = f"from {best}"
        if span_is_wider(timing):
            first, last = span_places(timing)
            strongest = (
                f"from {timing.months[first].month} to "
                f"{timing.months[last].month}"
            )
        assert any(strongest in line for line in report.key_points)
        for role in facts["roles"]:
            dates = role["stretch"].dates
            for name in ("when", "together-why", "fits"):
                assert dates in texts_of(find_section(report, name)), name
            if role["role"] in ("strongest", "another"):
                assert dates in texts_of(find_section(report, "answer"))


def test_all_parts_name_the_same_points(reports, all_facts):
    for report, facts in zip(reports, all_facts):
        match = facts["match"]
        total = f"{match.total:g} of 36"
        assert report.highlight["big"] == total
        assert total in texts_of(find_section(report, "answer"))
        rows = find_section(report, "score")["table"]["rows"]
        assert rows[-1][:3] == ["Total", "", total]
        for koota, row in zip(match.kootas, rows):
            assert row[2] == f"{koota.points:g} of {koota.most}"
            tag = find_section(report, koota.id)["tag"]
            assert tag.startswith(row[2])
            stairs = [row for row in find_section(report, "fits")["table"][
                "rows"] if row[0] == koota.name]
            assert stairs[0][1] == f"{koota.points:g} of {koota.most}"


def test_turning_the_side_changes_only_varna_and_gana():
    for number, chart in enumerate(random_charts(NUMBER)):
        partner = details_for(milan.REPORT, number)["chart"]
        first = match_charts(chart, partner, "groom")
        second = match_charts(chart, partner, "bride")
        for one, other in zip(first.kootas, second.kootas):
            if one.id not in ("varna", "gana"):
                assert one.points == other.points, one.id


# --- What may be said ------------------------------------------------------

def test_consent_is_at_the_score_and_at_the_end(reports):
    for report in reports:
        places = []
        for item in report.sections:
            if CONSENT in item["paragraphs"]:
                places.append(item["id"])
        assert places == ["answer", "last-word"]
        assert report.sections[-1]["id"] == "last-word"
        assert report.sections[-1]["paragraphs"][-1] == CONSENT
        assert SUMMARY in find_section(report, "answer")["paragraphs"]
        assert "not a test of a relationship" in report.highlight["note"]


def test_dosha_only_where_it_is_explained(reports):
    allowed = {"answer", "aside", "mars", "last-word"}
    for report in reports:
        for item in report.sections:
            if re.search(r"dosha|manglik", texts_of(item), re.I):
                assert item["id"] in allowed, item["id"]
                assert "dosha" in item["own_words"]
        for line in report.key_points:
            assert "dosha" not in line.lower()


def test_no_verdict_no_gender_and_no_caste(reports):
    bad = re.compile(
        r"\b(he|she|him|her|his|hers|husband|wife|wives|unfit|suitable|"
        r"unsuitable|incompatib\w*|compatib\w*|not a match|bad match|"
        r"good match|poor match|reject\w*|brahmin\w*|kshatriya\w*|vaishya\w*|"
        r"shudra\w*|sex\w*|child\w*|progeny|fertil\w*|divorc\w*|widow\w*|"
        r"death|illness|disease\w*|demon\w*)\b", re.I
    )
    for report in reports:
        for line in all_lines(report):
            for exact in (
                "Never pressure or reject a person only because of a score or "
                "a dosha.",
            ):
                line = line.replace(exact, "")
            assert bad.search(line) is None, line
        varna = texts_of(find_section(report, "varna"))
        assert "Varna in this table is not caste" in varna


def test_groom_and_bride_only_name_the_side_of_the_table(reports):
    for report in reports:
        for item in report.sections:
            if re.search(r"\b(groom|bride)", texts_of(item), re.I):
                # The poruthams are counted from the bride's star, so their
                # chapter names the sides of the tables too.
                assert item["id"] in (
                    "score", "varna", "poruthams", "papasamyam",
                ), item["id"]


def test_the_star_tables_are_no_reason_to_look_for_somebody_else(reports):
    for report in reports:
        text = texts_of(find_section(report, "fits-you"))
        assert "It is no reason to look for somebody else." in text
        assert find_section(report, "fits")["table"]["head"][0] == "Koota"


def test_low_and_high_totals_have_the_same_calm_tone():
    low = milan.total_meaning(3)
    high = milan.total_meaning(35)
    for text in (low, high):
        assert 25 <= len(text.split()) <= 60
        assert re.search(
            r"\b(sorry|unfortunately|bad|poor|perfect|ideal|excellent|great)\b",
            text, re.I
        ) is None
    assert "exactly on this mark" in milan.mark_sentence(18)
    assert "below this mark" in milan.mark_sentence(17.5)
    assert "above this mark" in milan.mark_sentence(18.5)


# --- Privacy ---------------------------------------------------------------

def test_only_the_buyers_own_chart_can_reach_an_ai_service():
    """The same buyer with two partners has the same two rewritable texts."""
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
    assert [name for name, _ in texts[0]] == ["your-share", "your-bond"]


def test_every_draft_passes_the_check_for_the_ai_service(reports):
    for report in reports:
        for item in report.sections:
            if item["rewrite"]:
                assert find_problems(
                    "\n\n".join(item["paragraphs"]), build_request(item, 0.9)
                ) == []


def test_birth_details_of_the_partner_are_never_printed(main_report):
    saved = main_report.to_json()
    for secret in ("1993", "18:20", "6:20", "Pune", "18.51", "73.85"):
        assert secret not in saved, secret


def test_the_partner_has_to_be_an_adult():
    young = calculate_chart(
        datetime(2009, 1, 5, 10, 0), 18.5196, 73.8554, tz="Asia/Kolkata"
    )
    with pytest.raises(ValueError, match="18"):
        milan.calculate(
            main_chart(), NOW, {"chart": young, "buyer_is": "bride"}
        )


# --- Special pairs ---------------------------------------------------------

def test_two_people_with_one_chart():
    """Everything is equal, so many texts need their other wording."""
    report = make_pair(main_chart(), main_chart(), "bride")
    check_report(report)
    assert report.highlight["big"] == "28 of 36"
    # One star, one sign and even one pada: no rule sets the Nadi aside.
    assert "no rule sets this aside" in texts_of(
        find_section(report, "aside")
    )
    assert "so each count is 1" in texts_of(find_section(report, "tara"))
    years = find_section(report, "together-years")
    for row in years["table"]["rows"]:
        assert row[1] == row[2] == row[3]


def test_pairs_with_one_star_one_sign_or_no_common_month(all_facts):
    """These are in the 200 random pairs of the final tests too."""
    charts = random_charts(137)
    for number, total in ((45, "28 of 36"), (131, "20 of 36"),
                          (136, "5 of 36")):
        report = make_report(milan.REPORT, charts[number], number)
        check_report(report)
        assert report.highlight["big"] == total
    assert "In no month of these seven years" in texts_of(
        find_section(report, "together-years")
    )


def test_an_old_buyer_without_a_running_dasha():
    old = calculate_chart(
        datetime(1906, 3, 2, 5, 10), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    later = datetime(2031, 6, 1, 12, tzinfo=timezone.utc)
    for chart, partner in ((old, main_chart()), (main_chart(), old)):
        facts = milan.calculate(
            chart, later, {"chart": partner, "buyer_is": "groom"}
        )
        text = milan.build_text(facts)
        clocks = [
            item for item in text["sections"] if item["id"] == "clocks"
        ][0]
        assert "For one of the two it is complete" in clocks["paragraphs"][0]


def test_month_border_for_a_buyer_behind_utc():
    """In New York it is still 31 December when it is January in UTC."""
    buyer = calculate_chart(
        datetime(1990, 5, 4, 9, 15), 40.7128, -74.006, tz="America/New_York"
    )
    border = datetime(2027, 1, 1, 2, tzinfo=timezone.utc)
    facts = milan.calculate(
        buyer, border, {"chart": partner_chart(), "buyer_is": "bride"}
    )
    assert facts["timing"].months[0].month == Month(2027, 1)
    check_report(make_pair(buyer, partner_chart(), "bride", border))


def test_relation_of_two_lords():
    """By the table of natural friendship, in both directions."""
    assert milan.lords_level("Sun", "Sun") == "same"
    assert milan.lords_level("Sun", "Moon") == "good"
    assert milan.lords_level("Venus", "Mars") == "neutral"
    assert milan.lords_level("Moon", "Mercury") == "mixed"
    assert milan.lords_level("Sun", "Saturn") == "opposed"
    for level in ("same", "good", "neutral", "mixed", "opposed"):
        assert milan.SEVENTH_LORDS[level]


# --- Drawings --------------------------------------------------------------

def own_drawings(facts: dict) -> list[dict]:
    """Takes the facts. Gives the drawings that belong to this report only."""
    return [milan.gauge_drawing(facts), *milan.drawings_for(facts)]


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
    same = milan.calculate(
        main_chart(), NOW, {"chart": main_chart(), "buyer_is": "groom"}
    )
    for facts in (*all_facts, main_facts, same):
        for scene in own_drawings(facts):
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


def test_drawings_show_the_calculated_numbers(main_facts):
    alts = " ".join(scene["alt"] for scene in own_drawings(main_facts))
    assert "20.5" in alts
    assert "3 stars from Vishakha to Jyeshtha, 26 stars back." in alts
    assert "9 of 84 months are supportive in both charts." in alts
    assert "From the Moon, your partner: 8th house, counts" in alts


# --- The entry in the shop -------------------------------------------------

def test_the_report_type():
    kind = milan.REPORT
    assert kind.id == "milan"
    assert kind.title == "Kundli Matching Report"
    # "Kundali Milan" is what many people search for.
    assert kind.subtitle.startswith("Kundali Milan: the 36-guna match")
    assert kind.price == 59900
    assert kind.group == "Love & Marriage"
    assert kind.needs == "partner"
    assert kind.charts == ("d1", "partner-d1", "d9", "partner-d9")
    assert SUMMARY in kind.method_note


def test_the_method_names_sources_and_modern_methods(main_report):
    text = texts_of(find_section(main_report, "method"))
    for words in (
        "Muhurta Chintamani", "Daivajna Manohara", "Maniprabha",
        "modern method", "custom and not verse",
    ):
        assert words in text, words


# --- The two versions ------------------------------------------------------

YOU_WORDS = re.compile(r"\b(you|your|yours|yourself|yourselves)\b", re.I)


def family_lines(report) -> list[str]:
    """Takes a report. Gives every text a reader sees, drawings included."""
    lines = all_lines(report) + [part["title"] for part in report.chapters]
    lines.extend(report.key_points)
    lines.extend(report.highlight.values())
    for graphic in report.more_graphics:
        lines.append(graphic.get("alt", ""))
        for entry in graphic.get("legend", []):
            lines.append(entry["label"])
        for shape in graphic.get("shapes", []):
            if shape["shape"] == "words":
                lines.append(shape["words"])
    for item in report.sections:
        for one_card in item["cards"]:
            lines.extend([one_card["tag"], *one_card["paragraphs"]])
            for named_list in one_card["lists"]:
                lines.extend(named_list["items"])
    return lines


def test_the_family_version_never_says_you(family_reports):
    """Only the title of the shared chapter of dates, which check_report
    asks for in every book, keeps its "your".
    """
    for report in family_reports:
        for line in family_lines(report):
            if line == "When: your dates":
                continue
            assert YOU_WORDS.search(line) is None, line


def test_the_family_version_names_bride_and_groom(family_reports):
    for number, report in enumerate(family_reports):
        side = details_for(milan.REPORT, number)["buyer_is"]
        assert report.chapters[0]["title"] == "The answer"
        assert report.highlight["small"] == "The 36-guna match"
        mars = find_section(report, "mars")
        assert mars["table"]["head"][1] == f"The {side}'s Mars"
        helps = find_section(report, "answer")["helps"][0]
        assert helps.startswith(
            "Share the koota table with both families before the next meeting"
        )


def test_the_family_version_has_no_games_or_posting(family_reports):
    """Its tips are for families: no games, hobbies or posting."""
    games = re.compile(
        r"\b(game|games|hobby|hobbies|post|posting|selfie|playlist)\b", re.I
    )
    for report in family_reports:
        tips = []
        for item in report.sections:
            tips.extend(item["helps"])
            for one_card in item["cards"]:
                for named_list in one_card["lists"]:
                    tips.extend(named_list["items"])
        for line in tips:
            assert games.search(line) is None, line


def test_partner_lines_are_in_the_third_person(reports, family_reports):
    for report in [*reports[:20], *family_reports]:
        for line in all_lines(report):
            assert "written to your partner as well" not in line
            assert "speak to your partner directly" not in line


def test_the_answer_never_reaches_an_ai_service():
    """No answer, "couple" and "family" give the same requests."""
    requests = []
    for ordered_by in (None, "couple", "family"):
        report = make_pair(main_chart(), partner_chart(), "groom",
                           ordered_by=ordered_by)
        requests.append([
            build_request(item, 0.9) for item in report.sections
            if item["rewrite"]
        ])
    assert requests[0] == requests[1] == requests[2]
    assert len(requests[0]) == 2


def test_the_report_asks_who_orders_it():
    assert milan.REPORT.asks == ("ordered_by",)
    assert milan.voice_of({}) == milan.COUPLE
    assert milan.voice_of({"answers": {"ordered_by": "couple"}}) == "couple"
    assert milan.voice_of({"answers": {"ordered_by": "family"}}) == "family"


# --- The fixes of the review -----------------------------------------------

def test_the_porutham_line_is_in_the_shop_and_the_first_chapter(reports):
    assert NO_PORUTHAMS in milan.REPORT.details
    assert milan.REPORT.title == "Kundli Matching Report"
    for report in reports[:5]:
        assert NO_PORUTHAMS in find_section(report, "score")["paragraphs"]


def test_a_shared_nadi_gets_the_calm_lines():
    """Two Moons in Ashwini share the Adi nadi."""
    facts = milan.calculate(
        main_chart(), NOW, {"chart": main_chart(), "buyer_is": "groom"}
    )
    item = milan.nadi_section(facts)
    assert milan.NADI_SAME_TEXT in " ".join(item["paragraphs"])
    assert item["helps"] == [milan.NADI_SAME_HELP]


def test_the_calm_mars_line_only_when_mars_counts(all_facts):
    seen = set()
    for facts in all_facts:
        text = " ".join(milan.mars_section(facts)["paragraphs"])
        counts = milan.mars_counts_somewhere(facts)
        seen.add(counts)
        assert ("Calmly read" in text) == counts
    assert seen == {True, False}


def test_periods_that_end_this_week_are_left_out(all_facts):
    """Cards, the clocks drawing and the date lines show the period that
    follows one that ends within a week.
    """
    for facts in all_facts:
        soon = milan.clock_time(facts["now"])
        for key in ("you", "partner"):
            chart = facts["charts"][key]
            running = chart.dasha.at(soon)
            if running is None:
                continue
            assert facts[key]["running"][1]["lord"] == running[1].lord
            assert len(milan.clock_cards(facts, key)) == len(
                facts[key]["running"]
            )
            for planet in ("Venus", "Mars", running[1].lord):
                end = milan.soon_end(chart, planet, facts["now"])
                if end is None:
                    continue
                lines = milan.fresh_times(chart, planet, facts["now"], None)
                assert f"until {milan.day_text(chart, end)}" not in " ".join(
                    lines
                )


def test_the_sample_names_no_period_that_ends_this_week(main_facts):
    """The sample is made on 8 December 2026; the bride's antardasha of
    Venus ends on 9 December, so no line or card names that end.
    """
    chart = main_facts["charts"]["partner"]
    assert milan.soon_end(chart, "Sun", main_facts["now"]) is not None
    sections = milan.build_text(main_facts)["sections"]
    texts = " ".join(texts_of(item) for item in sections)
    assert "until 9 December 2026" not in texts
    assert "to 9 December 2026" not in str(milan.clocks_drawing(main_facts))


def test_the_year_chapter_begins_before_the_best_window(all_facts):
    """The month cards begin MONTHS_BEFORE the window of card_window: the
    strongest or next strongest stretch if it opens within CARDS_REACH
    months, else the nearest good common stretch, else today.
    """
    for facts in all_facts:
        book = facts["book"]
        window = facts["cards_around"]
        if window is None:
            assert book["year_from"] is None
            continue
        if window["role"] in ("strongest", "another"):
            opens = window["stretch"].start - book["today"]
            assert opens <= milan.CARDS_REACH
        start = window["stretch"].start + (-milan.MONTHS_BEFORE)
        if start - book["today"] > 0:
            assert book["year_from"] == start
        else:
            assert book["year_from"] is None


def test_below_18_points_to_the_wider_view():
    facts = {
        "match": SimpleMatch(17, zero="nadi"),
    }
    line = milan.wider_view(facts)
    assert line.startswith("Below 18, many families read the whole charts")
    assert "Chapter" not in line and "page" not in line
    for word in ("astrologer", "consult"):
        assert word not in line
    assert milan.wider_view({"match": SimpleMatch(18, zero="nadi")}) == ""
    assert milan.wider_view({"match": SimpleMatch(17, zero="")}) == ""


class SimpleMatch:
    """A made-up match with a total and one koota at 0 that no rule sets
    aside, for wider_view.
    """

    def __init__(self, total: float, zero: str):
        """Takes the total and the id of the koota at 0, or ""."""
        self.total = total
        self.zero = zero

    def find(self, koota_id: str):
        """Gives a stand-in koota with 0 or 8 points."""
        points = 0 if koota_id == self.zero else 8
        return type("Koota", (), {"points": points})()

    def rule_for(self, koota_id: str):
        """No rule sets anything aside here."""
        return None


def test_the_share_of_all_partner_moons(all_facts):
    for facts in all_facts[:5]:
        own = facts["you"]["moon"]
        total = facts["match"].total
        lower = 0
        for star in range(27):
            for pada in range(1, 5):
                other = milan.place_of_pada(star, pada)
                if milan.match_for(own, other, facts["side"]).total < total:
                    lower += 1
        assert facts["share_below"] == round(100 * lower / 108)
        line = milan.share_line(facts)
        assert f"higher than {facts['share_below']}%" in line


def test_the_star_tables_stand_in_the_appendix(reports):
    for report in reports[:5]:
        for name in ("fits-you", "fits-partner"):
            assert find_section(report, name)["chapter"] == "For interest only"
        titles = [part["title"] for part in report.chapters]
        assert titles.index("For interest only") > titles.index("Fits best with")


def test_drawings_have_true_legends(all_facts):
    for facts in all_facts[:10]:
        stairs = milan.stairs_drawing(facts)
        assert "white" not in stairs["note"]
        assert "yellow box" in stairs["note"] and "empty one" in stairs["note"]
        for drawing in (milan.groups_drawing(facts),
                        milan.bhakoot_drawing(facts),
                        milan.calendars_drawing(facts),
                        milan.tara_drawing(facts)):
            assert drawing["legend"], drawing["title"]
        mars = milan.mars_drawing(facts)
        assert any(shape["shape"] == "words" and shape["words"] == "Mars"
                   for shape in mars["shapes"])


def test_below_18_the_key_points_name_the_wider_view(all_facts):
    seen = 0
    for facts in all_facts:
        points = milan.key_points(facts)
        has_it = any(line.startswith("Below 18") for line in points)
        assert has_it == bool(milan.wider_view(facts))
        seen += has_it
    assert seen


# --- Second round of the customer's review -----------------------------------

def test_the_weakest_koota_comes_with_its_points(all_facts):
    """"Weakest" always has the points, and the koota that loses the most
    points is named too when it is another one.
    """
    for facts in all_facts:
        line = milan.heavy_line(facts)
        found = re.search(r"the weakest koota is (\w[\w ]*?), ([\d.]+) of \d",
                          line)
        if "weakest koota is" in line:
            assert found, line
        if "weakest are" in line:
            assert re.search(r"\(\d+(\.5)? of \d\)", line), line
        if "loses the most points" in line:
            assert re.search(r"loses the most points, [\d.]+ of \d", line)


def test_a_low_share_reads_as_a_range(all_facts):
    """Below 20% the line gives the range of all totals, not a ranking."""
    seen = set()
    for facts in all_facts:
        line = milan.share_line(facts)
        low = facts["share_below"] < milan.LOW_SHARE
        seen.add(low)
        assert ("%" in line) != low, line
        if low:
            first, last = facts["total_range"]
            assert f"range from {first:g} to {last:g}" in line
    fake = dict(all_facts[0], share_below=0, total_range=(7.0, 33.0))
    assert "higher than" not in milan.share_line(fake)


def test_a_heavy_koota_at_0_gets_a_calm_first_step():
    for koota_id, name in (("nadi", "Nadi"), ("bhakoot", "Bhakoot")):
        koota = milan.Koota(koota_id, name, 8, 0, "")
        line = milan.zero_start(koota)
        assert "one evening" not in line
        assert line.startswith(f"The other good place to begin is {name}")


def test_a_shared_nadi_does_not_repeat_itself():
    from vama.reports.topics.milan import NADI_PAIRS
    for group in ("Adi", "Madhya", "Antya"):
        means = NADI_PAIRS[(group, group)].means
        assert "tire" not in means and "low on energy" not in means


def test_the_strongest_window_is_named_first(all_facts, reports):
    for facts, report in zip(all_facts, reports):
        assert facts["roles"][0]["role"] == "strongest"
        when = find_section(report, "answer")["when"]
        assert when[0].startswith("Strongest stretch")


def test_the_common_average_never_reads_above_a_chart(all_facts):
    for facts in all_facts:
        for window in facts["windows"]:
            common = milan.score_text(
                milan.common_average(facts, window["role"]["stretch"])
            )
            for key in ("you", "partner"):
                own = milan.score_text(window[key]["average"])
                if common != "under 1" and own != "under 1":
                    assert float(common) <= float(own)


def test_both_halves_get_their_own_sections(reports, family_reports):
    for report in [*reports[:5], *family_reports[:5]]:
        for name in ("partner-share", "partner-bond"):
            item = find_section(report, name)
            assert item["rewrite"] is False


def test_month_cards_come_from_both_charts(all_facts):
    for facts in all_facts[:8]:
        year, _ = milan.year_part(facts)
        cards = [item for item in year if item["id"] == "year-months"][0]
        for place, card in enumerate(cards["cards"]):
            lead = card["paragraphs"][0]
            # A month with the band and the pace of the one before is only
            # compared with it (timing_words.month_lead).
            goes_on = re.search(r"support (as|than) \w+ \d{4}\.$", lead)
            assert goes_on or "setting the pace" in lead or (
                "same level" in lead
            ), lead
            assert place or not goes_on
            lists = {part["name"]: part["items"] for part in card["lists"]}
            dates = lists["Dates that matter"]
            for line in dates:
                assert re.search(
                    r"7th (house|lord)|antardasha|short period|No day", line
                ), line
                assert "10th house" not in line and "11th house" not in line


def test_the_family_version_frames_both_charts(family_reports):
    for report in family_reports[:5]:
        assert set(report.chart_names) == {
            "d1", "partner-d1", "d9", "partner-d9",
        }
        for name in report.chart_names.values():
            assert re.match(r"The (bride|groom)'s ", name), name
        for item in report.sections:
            assert item["proof"] != "From your chart"
            if item["facts"] and item["id"] not in ("poruthams", "remedies"):
                assert item["proof"] in ("", milan.FAMILY_PROOF), item["id"]
    assert "your" not in milan.REPORT.subtitle.lower()


def test_the_couple_version_keeps_the_usual_chart_titles(reports):
    for report in reports[:5]:
        assert report.chart_names == {}


def test_the_short_answer_names_an_earlier_time_that_is_almost_as_good(
    reports, all_facts, family_reports,
):
    """The dates of the first page named the strongest stretch, often years
    away, although an earlier one scored within half a point of it. About
    one pair in four has such a stretch.
    """
    seen = 0
    for report, facts in zip(reports, all_facts):
        when = find_section(report, "answer")["when"]
        rival = timing_words.sooner_rival(facts["timing"])
        lines = [line for line in when if "comes first" in line]
        if rival is None:
            assert not lines
            continue
        seen += 1
        assert lines == [
            f"{rival.start} to {rival.end} scores almost as high and comes "
            "first, so there is no need to wait for the later dates."
        ]
        best = facts["timing"].best
        assert rival.first < best.first
        gap = timing_words.average_of(facts["timing"], best) \
            - timing_words.average_of(facts["timing"], rival)
        assert gap <= timing_words.CLOSE_MARGIN + 1e-9
        # It is the last line, after the two named stretches.
        assert when[-1] == lines[0]
    assert seen >= 5
    assert any(
        "comes first" in line
        for report in family_reports
        for line in find_section(report, "answer")["when"]
    )
