"""The marriage window as a book: chapters, the main chart, fits and words.

The rules of the windows are in test_spouse_report.py. What every book must
have is in book_checks.py. The made-up main chart is Mysuru 1989.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest
from book_checks import (
    NOW, check_banned_phrases, check_drawing_notes, check_no_age_for_ai,
    check_on_topic, check_report, make_report, random_charts,
)
from made_up_charts import main_chart

from vama.matching import USUAL_MARK, place_of_pada
from vama.reports import find_report, spouse
from vama.reports.book import FITS, WHEN
from vama.reports.topics.spouse import TOPIC
from vama.reports.base import (
    MINIMUM_GRAPHICS, MINIMUM_WORDS, create_report, section_texts,
)
from vama.spouse_timing import HORIZON_MONTHS, WINDOW_MONTHS, Month
from vama.topic_timing import local_month
from vama.writer import SampleWriter

SPOUSE = find_report("spouse")
PYJHORA_FILE = Path(__file__).parent / "pyjhora" / "matching.json"
LETTERS = {"h": 0.5, "a": 1.5}
# Words that would give a partner a gender, or judge them by things the
# chart cannot show.
GENDER = re.compile(r"\b(?:he|she|him|his|her|hers|husband|wife)\b", re.I)
JUDGING = re.compile(
    r"\b(?:caste|religion|complexion|skin|salary|dowry)\b", re.I
)


@pytest.fixture(scope="module")
def chart():
    """Gives the made-up main chart."""
    return main_chart()


@pytest.fixture(scope="module")
def facts(chart):
    """Gives the facts of the main chart."""
    return SPOUSE.calculate(chart, NOW)


@pytest.fixture(scope="module")
def report(chart):
    """Gives the whole book of the main chart, written without a model."""
    return create_report(SPOUSE, chart, NOW, SampleWriter())


def by_id(report) -> dict:
    """Takes a report. Gives its sections by id."""
    sections = {}
    for item in report.sections:
        sections[item["id"]] = item
    return sections


def own_text(report) -> str:
    """Takes a report. Gives the text of the sections it writes itself."""
    texts = []
    for item in report.sections:
        if item["id"] in OWN_IDS:
            texts.extend(section_texts(item))
    return " ".join(texts)


# The sections this report writes itself. The others come from book.py.
# "second_window" and "quiet" are left out when the months are too even to
# name such a stretch, so they are not in REQUIRED_IDS.
REQUIRED_IDS = {
    "answer", "next_year", "why", "family", "slow_planets", "years",
    "until_then", "seventh", "lord", "your_side", "jupiter", "navamsa",
    "partner", "meeting", "growth", "fits", "fit_signs", "fits_table",
    "method", "fit_method",
}
OWN_IDS = REQUIRED_IDS | {"second_window", "quiet"}


# --- The book for many charts ----------------------------------------------

def test_forty_random_charts_pass_the_book_checks():
    """Forty random charts pass the book checks."""
    for number, one in enumerate(random_charts(40, seed=7)):
        made = make_report(SPOUSE, one, number)
        check_report(made)
        assert made.words >= MINIMUM_WORDS
        assert made.graphics_count >= MINIMUM_GRAPHICS
        ids = {item["id"] for item in made.sections}
        assert REQUIRED_IDS <= ids


def test_twenty_random_charts_pass_the_newer_checks():
    """Banned phrases, colour words in drawings, off-topic sentences and
    ages in text for the AI: none in twenty random books.
    """
    for number, one in enumerate(random_charts(20, seed=19)):
        made = make_report(SPOUSE, one, number)
        check_report(made)
        check_banned_phrases(made)
        check_drawing_notes(made)
        check_on_topic(made, TOPIC.keeps)
        check_no_age_for_ai(made)
        # The last line says how many methods agree on the main date.
        assert 4 <= len(made.key_points) <= spouse.MOST_POINTS + 1
        assert "of 7 methods agree" in made.key_points[-1]
        for item in made.sections:
            if item["id"] in OWN_IDS:
                for text in item["paragraphs"]:
                    assert ";" not in text, (item["id"], text)


def test_the_chapters_come_in_order(report):
    """The chapters come in order."""
    titles = [item["title"] for item in report.chapters]
    assert titles[0] == "Your answer"
    for title in (
        "Your windows, step by step",
        "Your 7th house, its lord, Venus and Jupiter",
        "The person, the meeting and the years after",
        WHEN, FITS, "How we worked this out",
    ):
        assert title in titles
    assert titles[-1] == "How we worked this out"
    assert titles.index(WHEN) < titles.index(FITS)


def test_names_on_the_card():
    """Names on the card."""
    assert SPOUSE.title == "Marriage Timing Report"
    assert SPOUSE.subtitle == (
        "When marriage is most likely in the next seven years, and the six "
        "months that stand out"
    )
    assert SPOUSE.price == 49900
    assert SPOUSE.group == "Love & Marriage"
    assert SPOUSE.charts == ("d1", "d9")


def test_the_main_graphic_stays_a_timeline(report, facts):
    """The main graphic stays a timeline."""
    graphic = report.graphic
    assert graphic["kind"] == "timeline"
    assert graphic["months"] == HORIZON_MONTHS
    assert graphic["first"] == facts["first_month"]


def test_own_drawings(report):
    """The seven drawings of this report are in the book."""
    titles = [graphic["title"] for graphic in report.more_graphics]
    for title in (
        "Four signals in your strongest stretch", "Seven years of signals",
        "You and your 7th house", "The 7th house in D1 and D9",
        "The first three years", "The 27 Moon stars with your Moon",
        "The twelve Moon signs with yours",
    ):
        assert title in titles


# --- The main chart --------------------------------------------------------

def test_windows_of_the_main_chart(facts):
    """Windows of the main chart."""
    assert facts["first_month"] == "January 2027"
    assert facts["last_month"] == "December 2033"
    assert facts["main"]["dates"] == "March 2033 to August 2033"
    assert facts["second"]["dates"] == "November 2027 to April 2028"
    assert facts["quietest"]["dates"] == "May 2030 to October 2030"
    rows = facts["main"]["rows"]
    assert len(rows) == WINDOW_MONTHS
    assert [row["signals"] for row in rows] == [2, 3, 3, 3, 3, 3]
    assert rows[0]["month"] == Month(2033, 3)
    assert (rows[0]["maha"], rows[0]["antar"]) == ("Mercury", "Jupiter")
    assert rows[0]["antar_on"] and not rows[0]["maha_on"]


def test_the_7th_house_of_the_main_chart(facts):
    """Virgo lagna: Pisces on the 7th, Jupiter in Gemini in the 10th."""
    assert facts["seventh_sign"] == 11
    assert (facts["lord"], facts["lord_house"]) == ("Jupiter", 10)
    assert facts["inside"] == []
    assert facts["aspecting"] == ["Mars", "Mercury", "Venus"]
    seventh = facts["seventh"]
    assert (seventh["kind"], seventh["element"]) == ("dual", 3)
    assert (seventh["moon_seventh"], seventh["moon_seventh_lord"]) == (
        0, "Mars",
    )
    assert (seventh["lagna_lord"], seventh["lagna_lord_house"]) == (
        "Mercury", 1,
    )
    assert seventh["lagna_link"] == ""


def test_d9_of_the_main_chart(facts):
    """Leo rises in D9, so Aquarius is its 7th house and Saturn its lord."""
    navamsa = facts["navamsa"]
    assert (navamsa["lagna"], navamsa["lagna_lord"]) == (4, "Sun")
    assert navamsa["lagna_lord_house"] == 2
    assert (navamsa["sign"], navamsa["lord"]) == (10, "Saturn")
    assert navamsa["lord_house"] == 1
    assert navamsa["venus_house"] == 2


def test_first_years_of_the_main_chart(facts):
    """First years of the main chart."""
    growth = facts["growth"]
    assert str(growth["first"]) == "March 2033"
    assert str(growth["last"]) == "February 2036"
    lords = [period["lord"] for period in growth["periods"]]
    assert lords == ["Jupiter", "Saturn"]
    assert growth["touches"]["Jupiter"]["count"] == 35
    assert growth["touches"]["Saturn"]["count"] == 36


def test_fits_of_the_main_chart(facts):
    """Vishakha 2 in Libra. Chitra 3 and 4 share its sign and its lord."""
    fits = facts["fits"]
    own = fits["own"]
    assert (own.star_name, own.pada, own.sign_name) == ("Vishakha", 2, "Libra")
    rows = fits["rows"]
    assert len(rows) == 36
    first = rows[0]
    assert (first["place"].star_name, first["place"].sign_name) == (
        "Chitra", "Libra",
    )
    assert first["padas"] == (3, 4)
    assert (first["bride_total"], first["groom_total"]) == (34.5, 34.5)
    second = rows[1]
    assert second["place"].star_name == "Dhanishta"
    assert (second["bride_total"], second["groom_total"]) == (30, 29)
    assert second["average"] == 29.5
    assert fits["both_reach"] == 23
    assert fits["signs"][0]["sign"] == 6
    assert fits["signs"][0]["average"] == 25.9


def test_key_points_of_the_main_chart(report):
    """Key points of the main chart."""
    lines = report.key_points
    assert len(lines) == 7
    assert lines[0].startswith("March 2033 to August 2033")
    assert lines[1] == (
        "Next strongest stretch: November 2027 to April 2028, from age 38, "
        "almost as strong as your strongest stretch."
    )
    assert lines[2] == (
        "May 2030 to October 2030 is your quietest stretch, good for "
        "preparing and finishing."
    )
    assert lines[4] == (
        "Most of all, your spouse may be gentle, imaginative and kind."
    )
    assert lines[5] == (
        "By Ashtakoota, Chitra in Libra fits your Moon best, with 34.5 of 36 "
        "on average."
    )
    assert lines[6].startswith("Your strongest stretch: ")


# --- The fits, every row ---------------------------------------------------

def test_every_row_is_counted_from_both_sides(facts):
    """Every row is counted from both sides."""
    pads = 0
    for row in facts["fits"]["rows"]:
        bride, groom = row["bride"], row["groom"]
        assert bride.bride == facts["fits"]["own"] == groom.groom
        assert bride.groom == row["place"] == groom.bride
        assert row["bride_total"] == bride.total
        assert row["groom_total"] == groom.total
        assert row["average"] == (bride.total + groom.total) / 2
        pads += len(row["padas"])
    # Every pada of the zodiac is in exactly one row.
    assert pads == 108


def test_rows_go_from_the_highest_average(facts):
    """Rows go from the highest average."""
    averages = [row["average"] for row in facts["fits"]["rows"]]
    assert averages == sorted(averages, reverse=True)
    stars = facts["fits"]["stars"]
    assert len(stars) == 27
    reach = sum(
        min(row["bride_total"], row["groom_total"]) >= USUAL_MARK
        for row in facts["fits"]["rows"]
    )
    assert reach == facts["fits"]["both_reach"]


def test_fits_section_shows_both_sides_and_the_consent(report):
    """Fits section shows both sides and the consent."""
    fits = by_id(report)["fits"]
    text = " ".join(section_texts(fits))
    assert spouse.EXACT_CONSENT in text
    assert "no reason to choose or reject anybody" in text
    assert "counted both ways" in text
    # The cards show the best parts. The table of all 36 is its own section
    # at the end of the chapter, so the same numbers are not shown twice.
    assert fits["table"] is None
    assert len(fits["cards"]) == 4
    table = by_id(report)["fits_table"]
    rows = table["table"]["rows"]
    assert len(rows) == 36
    assert table["table"]["head"][-1] == "Where points are lost"
    for row in rows:
        assert len(row[-1]) <= 30, row


def saved_points(table: list[str], match) -> float:
    """Takes a saved PyJHora table and a match. Gives its points there."""
    bride = match.bride.star * 4 + match.bride.pada - 1
    groom = match.groom.star * 4 + match.groom.pada - 1
    letter = table[bride][groom]
    if letter in LETTERS:
        return LETTERS[letter]
    return float(letter)


def test_fits_agree_with_pyjhora(facts):
    """Saved answers of PyJHora 5.0.6. Known differences: test_matching.py.

    Graha Maitri and Nadi agree. PyJHora gives Tara points to the taras
    that Muhurta Chintamani calls bad, so it is 3 minus ours. Yoni differs
    only for Horse with Deer, Bhakoot only for an Aquarius bride with a
    Cancer groom.
    """
    saved = json.loads(PYJHORA_FILE.read_text(encoding="utf-8"))
    first = saved["moons"][0]
    own = facts["fits"]["own"]
    assert (first["star"], first["pada"]) == (own.star, own.pada)
    tables = saved["tables"]
    compared = 0
    for row in facts["fits"]["rows"]:
        for match in (row["bride"], row["groom"]):
            for pada in row["padas"]:
                # Every pada of the row has the same points as its first.
                other = place_of_pada(row["place"].star, pada)
                assert other.sign == row["place"].sign
            for name in ("maitri", "nadi"):
                assert match.find(name).points == saved_points(
                    tables[name], match
                )
            assert match.find("tara").points == 3 - saved_points(
                tables["tara"], match
            )
            animals = {match.bride.yoni, match.groom.yoni}
            if animals != {"Horse", "Deer"}:
                assert match.find("yoni").points == saved_points(
                    tables["yoni"], match
                )
            signs = (match.bride.sign_name, match.groom.sign_name)
            if signs != ("Aquarius", "Cancer"):
                assert match.find("bhakoot").points == saved_points(
                    tables["bhakoot"], match
                )
            compared += 1
    assert compared == 72


# --- Edge cases ------------------------------------------------------------

def test_charts_whose_window_opens_next_month():
    """Charts whose window opens next month."""
    seen = 0
    for number, one in enumerate(random_charts(200, seed=3)):
        if SPOUSE.calculate(one, NOW)["main"]["offset"] != 0:
            continue
        made = make_report(SPOUSE, one, number)
        for item in made.sections:
            assert "open already" not in " ".join(section_texts(item))
        seen += 1
        if seen == 2:
            break


def test_birth_close_to_now_and_far_back():
    """A chart of 18 years and one of 80 years both give a whole book."""
    from vama import calculate_chart
    for when in (datetime(2008, 11, 30, 23, 50), datetime(1946, 1, 1, 0, 5)):
        one = calculate_chart(when, 28.6139, 77.209, tz="Asia/Kolkata")
        made = create_report(SPOUSE, one, NOW, SampleWriter())
        check_report(made)


def test_a_later_today_moves_the_whole_horizon(chart):
    """A later today moves the whole horizon."""
    later = datetime(2027, 6, 15, 12, tzinfo=timezone.utc)
    facts = SPOUSE.calculate(chart, later)
    assert facts["first_month"] == "July 2027"
    assert len(facts["months"]) == HORIZON_MONTHS


# --- Words -----------------------------------------------------------------

def test_no_gender_and_no_judging_words():
    """No gender and no judging words."""
    for number, one in enumerate(random_charts(25, seed=11)):
        made = make_report(SPOUSE, one, number)
        text = own_text(made)
        assert not GENDER.search(text), GENDER.search(text)
        sections = by_id(made)
        for name, item in sections.items():
            if name not in OWN_IDS or name == "fit_method":
                continue
            found = JUDGING.search(" ".join(section_texts(item)))
            assert not found, (name, found)


def test_no_em_dash_and_no_sentence_starts_with_cancer(report):
    """No em dash and no sentence starts with Cancer."""
    for item in report.sections:
        for text in section_texts(item):
            assert "\u2014" not in text
            assert not re.search(r"(?:^|[.!?] )Cancer\b", text), text


def test_the_reader_who_is_not_single_is_answered_in_the_answer(report):
    """The answer has the lines for a reader who is not single, so no
    separate section repeats them.
    """
    sections = by_id(report)
    assert "together" not in sections
    text = " ".join(section_texts(sections["answer"]))
    assert "If you already have someone" in text
    assert "nothing in this report is a reason to marry" in text


def test_the_partner_has_no_looks_and_no_gender(report):
    """The partner has no looks and no gender."""
    text = " ".join(section_texts(by_id(report)["partner"]))
    assert "never looks, background or income" in text
    assert "does not say anything about gender" in text


def test_key_point_and_star_drawing_name_the_same_best_star():
    """The drawing of the 27 stars puts the key point's best part first."""
    for number, chart in enumerate(random_charts(30, seed=37)):
        report = make_report(SPOUSE, chart, number)
        point, = [line for line in report.key_points
                  if line.startswith("By Ashtakoota")]
        drawing, = [graphic for graphic in report.more_graphics
                    if graphic["title"] == "The 27 Moon stars with your Moon"]
        first = drawing["alt"].split("1. ", 1)[1].split(":", 1)[0]
        assert first in point, (number, point, drawing["alt"])


def test_growth_counts_have_the_right_noun():
    """No "none antardashas" or "one more times" in the growth section."""
    for number, chart in enumerate(random_charts(20, seed=41)):
        report = make_report(SPOUSE, chart, number)
        for item in report.sections:
            for text in section_texts(item):
                assert "none antardashas" not in text
                assert "one more times" not in text
                assert not re.search(r"(?<![\d.])1 months\b", text), text


# --- Sections added in phase 6 ---------------------------------------------

def test_partner_sketch_is_ranked(facts):
    """Main chart: Pisces on the 7th, its lord Jupiter in Gemini, Mars and
    Mercury aspect it. The 7th sign comes first, the lord's sign next and
    the planets add lighter touches (a modern method, see METHOD).
    """
    ranking = spouse.partner_ranking(facts)
    assert [(item["rank"], item["source"]) for item in ranking] == [
        ("most", "your 7th sign"),
        ("also", "the sign of your 7th lord"),
        ("lighter", "Mars"),
        ("lighter", "Mercury"),
    ]
    assert spouse.partner_summary(facts)[0] == (
        "Most of all: gentle, imaginative and kind (your 7th sign)."
    )


def test_fits_table_says_where_points_are_lost(facts):
    """Main chart: the first rows lose their points in these kootas."""
    rows = facts["fits"]["rows"]
    assert [spouse.lost_points_text(row) for row in rows[:4]] == [
        "Birth stars", "Closeness and birth stars", "Inner rhythm",
        "Family life and birth stars",
    ]


def test_family_section_has_dates_moon_star_and_consent(report):
    """The family page gives every named stretch with its age, the Moon
    star to compare with a biodata, what this report does not check, and
    the consent sentence.
    """
    family = by_id(report)["family"]
    text = " ".join(family["paragraphs"])
    assert family["rewrite"] is False
    assert set(family["own_words"]) == {"Manglik", "dosha"}
    assert (
        "Next strongest stretch: November 2027 to April 2028, from age 38. "
        "Quietest stretch: May to October 2030, from age 40. Strongest "
        "stretch: March to August 2033, from age 43."
    ) in text
    assert 'the section "Mangal dosha: are you Manglik?" has the answer' in text
    assert "mars" in by_id(report)
    assert (
        "The stars with the highest average with yours are Chitra, "
        "Dhanishta and "
    ) in text
    assert find_report("milan").title in text
    assert spouse.EXACT_CONSENT in text
    assert family["found"] == [
        "Your own Moon star, to compare with a biodata: Vishakha, pada 2.",
    ]


def test_next_twelve_months_section(report):
    """Main chart: the nearest good stretch, then the edge of the report,
    because the strongest stretch ends in its last months.
    """
    coming = by_id(report)["next_year"]
    assert coming["rewrite"] is False
    assert coming["paragraphs"][0].startswith(
        "The first run of your stronger months is November 2027 to October "
        "2028, from age 38. You need not wait for March 2033 to meet people."
    )
    assert coming["paragraphs"][-1] == (
        "Support may continue after December 2033. This report looks 7 years "
        "ahead."
    )
    # Twelve months, January to December 2027, as in the chapter on the year.
    assert coming["when"] == [
        "Your stronger months in the coming year: November and December 2027.",
        "Nearest run of stronger months: November 2027 to October 2028, "
        "from age 38.",
    ]
    assert coming["facts"][0].startswith(
        "Scores out of 10, January to December 2027: "
    )
    assert len(coming["facts"][0].split(": ")[1].split(", ")) == 12


def test_quiet_section_names_the_low_span(report):
    """Main chart: the quietest six months, and how long the low level
    lasts around them.
    """
    quiet = by_id(report)["quiet"]
    assert quiet["paragraphs"][0] == (
        "On our 0 to 10 scale, the quietest six months of these seven years "
        "are May 2030 to October 2030, with an average of 2.4. Support stays "
        "at about this low level from May 2030 to April 2031."
    )
    assert quiet["when"] == [
        "This stretch runs May 2030 to October 2030, from age 40.",
    ]


def test_dashas_without_a_link_are_neutral():
    """A mahadasha without points is neutral, never "no signal"."""
    item = {"level": "mahadasha", "lord": "Moon", "months": 6, "points": 0,
            "why": ""}
    assert spouse.dasha_sentence(item, False) == (
        "The Moon mahadasha is neutral for this question, so within it the "
        "shorter periods and Jupiter and Saturn set the timing."
    )
    antar = dict(item, level="antardasha")
    assert spouse.dasha_sentence(antar, False) == (
        "The Moon antardasha is neutral for marriage in your chart."
    )
    assert spouse.dasha_sentence(item, True) == (
        "The Moon mahadasha is neutral here, as in your strongest stretch."
    )


def test_two_known_dashas_share_one_sentence():
    """Two dashas told in the strongest stretch get one sentence."""
    assert spouse.joined_known([
        "The Rahu mahadasha helps, as in your strongest stretch.",
        "The Jupiter antardasha helps, as in your strongest stretch.",
    ]) == [
        "The Rahu mahadasha and the Jupiter antardasha help, as in your "
        "strongest stretch.",
    ]
    mixed = [
        "The Rahu mahadasha helps, as in your strongest stretch.",
        "The Mars antardasha helps because Mars rules your 7th house.",
    ]
    assert spouse.joined_known(mixed) == mixed


def test_another_strong_stretch_has_no_your():
    """"Another strong stretch" never becomes "your another"."""
    assert spouse.your_name({"name": "Another strong stretch"}) == (
        "another strong stretch"
    )
    assert spouse.your_name({"name": "Next strongest stretch"}) == (
        "your next strongest stretch"
    )


def test_jupiter_times_in_the_strongest_stretch_come_first(facts):
    """The Jupiter spans that overlap the strongest stretch come first."""
    spans = spouse.jupiter_spans(facts)
    assert spans[0][2]["key"] == "main"
    assert (str(spans[0][0]), str(spans[0][1])) == ("April 2033",
                                                    "December 2033")


# --- Second read: one ranking, one word family ------------------------------

# "X to Y scores highest" or "X to Y is the first of the six-month
# stretches that share the highest score", in any section.
SCORES_HIGHEST = re.compile(
    r"(\w+ \d{4} to \w+ \d{4}) (?:scores highest|is the first of the "
    r"six-month stretches that share the highest score)"
)
# Words of the Moon-based sky reading, which the marriage score does not use.
MOON_PLACES = ("helpful place", "slower place", "neutral place")
# Support words that belong to the method chapter only.
METHOD_ONLY = (
    "mild support", "good support", "strong support", "nearest good stretch",
    "Nearest good stretch",
)


def six_month_averages(timing) -> dict[str, float]:
    """Takes a timing. Gives the average of every six months in a row, by
    their dates ("May 2031 to October 2031").
    """
    found = {}
    months = timing.months
    for first in range(len(months) - WINDOW_MONTHS + 1):
        inside = months[first:first + WINDOW_MONTHS]
        dates = f"{inside[0].month} to {inside[-1].month}"
        found[dates] = sum(month.score for month in inside) / WINDOW_MONTHS
    return found


@pytest.fixture(scope="module")
def thirty():
    """Gives 30 random charts (seed 7, the charts of the customer's second
    read) as (facts, report).
    """
    made = []
    for number, one in enumerate(random_charts(30, seed=7)):
        made.append((SPOUSE.calculate(one, NOW), make_report(SPOUSE, one,
                                                             number)))
    return made


def test_the_strongest_stretch_has_the_highest_printed_average(thirty):
    """The stretch called strongest has the highest six-month average on
    the 0 to 10 scale that the book prints, and every "scores highest" in
    the book is true: no other six months average more.
    """
    for facts, made in thirty:
        averages = six_month_averages(facts["book"]["timing"])
        top = max(averages.values())
        assert averages[facts["main"]["dates"]] >= top - 1e-6
        for item in made.sections:
            for text in section_texts(item):
                for dates in SCORES_HIGHEST.findall(text):
                    assert averages[dates] >= top - 1e-6, (item["id"], text)
                assert "a little higher" not in text, (item["id"], text)
                assert "signals first" not in text, (item["id"], text)


def test_the_quietest_stretch_follows_the_printed_average(thirty):
    """A stretch called quietest is the lowest one that is free of the other
    two and averages under 5.5. One at 5.5 or more is "least supported,
    still supportive on our scale", in the answer and the chapter on dates.
    "Stays at about this low level" holds month by month.
    """
    supportive = 0
    for facts, made in thirty:
        timing = facts["book"]["timing"]
        quiet = facts["quietest"]
        if quiet is None:
            continue
        sections = by_id(made)
        if quiet["role"] == "quiet":
            assert quiet["average"] < 5.5
            assert quiet["stretch"].first == timing.careful.first
        if quiet["average"] >= 5.5 and quiet["band"] == "quieter":
            supportive += 1
            assert quiet["role"] == "least"
            assert quiet["note"] == "still supportive on our scale"
            assert TOPIC.names.supportive_line in " ".join(
                sections["when"]["paragraphs"]
            )
        found = re.search(
            r"stays at about this low level from (\w+ \d{4}) to (\w+ \d{4})",
            " ".join(sections["quiet"]["paragraphs"]),
        )
        if found:
            names = [str(month.month) for month in timing.months]
            first = names.index(found.group(1))
            last = names.index(found.group(2))
            for month in timing.months[first:last + 1]:
                assert month.score <= quiet["average"] + 0.5 + 1e-6
    # Charts 15 and 28 of these have such a stretch.
    assert supportive >= 1


def test_one_word_family_for_support(thirty):
    """Outside the method chapter, support is told in the band words of the
    chapter on dates (stronger, ordinary, quieter), never as "mild" or
    "good" support, and the chapter on dates does not read Jupiter and
    Saturn from the Moon, which the marriage score does not use.
    """
    for _, made in thirty:
        for line in made.key_points:
            for words in METHOD_ONLY:
                assert words not in line, line
        for item in made.sections:
            if item["id"] == "method":
                continue
            text = " ".join(section_texts(item))
            for words in METHOD_ONLY:
                assert words not in text, (item["id"], words)
            if item["id"] == "when":
                for words in MOON_PLACES:
                    assert words not in text, words
                assert "counted from your Moon" not in text


def test_the_next_twelve_months_are_twelve(thirty):
    """"The next 12 months" lists twelve scores, as the year chapter."""
    for _, made in thirty:
        facts_box = by_id(made)["next_year"]["facts"]
        if facts_box:
            numbers = facts_box[0].split(": ", 1)[1].split(", ")
            assert len(numbers) == 12, facts_box[0]


def test_the_changes_ahead_name_the_stronger_months(report):
    """Main chart: a period that is ordinary on average but holds a run of
    stronger months says when they are, so the table and the year chapter
    agree.
    """
    rows = by_id(report)["when-next"]["table"]["rows"]
    marked = [row[2] for row in rows if "(stronger " in row[2]]
    for cell in marked:
        assert cell.split(" (")[0] in ("ordinary", "quieter")
    plain = {"stronger", "ordinary", "quieter"}
    for row in rows:
        assert row[2] in plain or row[2] in marked


def test_two_marriage_points_in_one_sign_add_up():
    """Three points in two signs are told as such, never as "three points
    in Scorpio and Libra".
    """
    facts = {"point_signs": [
        (7, ["your 7th house"]),
        (6, ["the 7th from your Moon", "the sign of your 7th lord"]),
    ]}
    assert spouse.points_found(facts) == (
        "Your three marriage points fall in two signs: Vrischika (Scorpio), "
        "your 7th house; and Tula (Libra), both the 7th from your Moon and "
        "the sign of your 7th lord."
    )
    facts = {"point_signs": [(7, ["your 7th house"]), (6, ["x"]), (5, ["y"])]}
    assert spouse.points_found(facts).startswith(
        "Your three marriage points lie in Vrischika (Scorpio), Tula (Libra) "
        "and "
    )


def test_planet_pages_give_a_marriage_tip(report):
    """The planet pages of this book end with a tip about marriage, not the
    general tips of the meaning tables.
    """
    pages = [item for item in report.sections
             if item["id"].startswith("planet-")]
    assert pages
    for item in pages:
        assert item["helps"][0].startswith("When a dasha period of ")


def test_no_antardasha_ends_early_in_the_time_before():
    """"How to use the time before" once ended every period with the time
    before the stretch: "Until September 2029" for one that began in August
    2029 and ran for three years. Three or more periods stand in a table.
    """
    checked = going_on = tables = 0
    for number, one in enumerate(random_charts(30, seed=5)):
        ends = {
            (sub.lord, str(local_month(one, sub.end)))
            for period in one.dasha.mahadashas for sub in period.antardashas
        }
        made = make_report(SPOUSE, one, number)
        item = next(x for x in made.sections if x["id"] == "until_then")
        text = " ".join(item["paragraphs"])
        named = [
            (lord, end) for end, lord in re.findall(
                r"Until (\w+ \d{4}), the (\w+) antardasha runs\.", text
            )
        ]
        going_on += text.count(" and goes on into ")
        if item["table"] is not None:
            tables += 1
            assert "It suits" not in text
            assert len(item["table"]["rows"]) >= spouse.TABLE_FROM
        else:
            assert text.count("It suits") < spouse.TABLE_FROM
        for lord, runs, suits in (item["table"] or {"rows": []})["rows"]:
            assert suits[0].isupper() and not suits.endswith(".")
            if "beyond" in runs:
                going_on += 1
                continue
            named.append((lord, runs.split(" to ")[-1].replace("Until ", "")))
        for pair in named:
            assert pair in ends
            checked += 1
    assert checked > 25 and going_on > 8 and tables > 5
