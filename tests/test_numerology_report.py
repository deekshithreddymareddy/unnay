"""The numerology report: sums, names, spellings, matches, words and drawings.

All people here are made up. PyJHora has no numerology, so the sums are checked
against the worked examples that Cheiro printed in his own book.
"""

import re
from datetime import date, datetime

import pytest
from book_checks import (
    NOW, check_banned_phrases, check_drawing_notes, check_no_age_for_ai,
    check_on_topic, check_report, find_section, make_report, random_charts,
)
from made_up_charts import main_chart
from reportlab.pdfbase.pdfmetrics import stringWidth

from vama import calculate_chart
from vama.numbers import (
    FRIENDLY, HOUSE_NO_DIGIT, HOUSE_TOO_LONG, LESS, LETTER_VALUES, MATCHES,
    MOST_LETTERS, NAME_DIGITS, NAME_EMPTY, NAME_NOT_LATIN, NAME_SYMBOLS,
    NAME_TOO_LONG, NEUTRAL, PHONE_WRONG, birth_number, clean_name,
    date_numbers, full_date_total, helpful_initials, house_digits, match,
    match_thing, matching_days, name_number, name_words, numbers_that,
    other_spellings, personal_month, personal_year, phone_facts, reduce_number,
    shorter_forms, target_numbers,
)
from vama.reports.answers import QUESTIONS_CHAPTER
from vama.reports.base import build_request, create_report, section_texts
from vama.reports.book import FEWEST_STAY_WORDS, FITS, WHEN
from vama.reports.checks import find_problems
from vama.reports.numerology import (
    ANSWER, COMPARE_CHAPTER, FIVE_NOTE, KEEP_NAME, METHOD_CHAPTER,
    NAME_CHAPTER, NO_STUDY, NUMBERS_CHAPTER, REPORT, SEPARATE,
    YEARS_CHAPTER, build_text, calculate, checks_section, compared_spellings,
    level_text,
)
from vama.reports.remedies import REMEDIES_CHAPTER
from vama.reports.topics.numerology import BUSINESS_TOPIC, TOPIC
from vama.writer import SampleWriter
from vama_web.exports.look import BODY, BOLD, load_fonts

PHONE = {"total": 45, "last": "10"}
DETAILS = {"name": "Kiran Joshi", "phone": PHONE, "house": "12-4"}


def report_for(details: dict, chart=None):
    """Takes typed details. Gives the report for the made-up main person."""
    return create_report(
        REPORT, chart or main_chart(), NOW, SampleWriter(), details
    )


@pytest.fixture(scope="module")
def main_facts():
    """Gives the facts of the made-up person of 6 September 1989."""
    return calculate(main_chart(), NOW, DETAILS)


@pytest.fixture(scope="module")
def main_report():
    """Gives the report of the same person."""
    return report_for(DETAILS)


@pytest.fixture(scope="module")
def many_reports():
    """Gives the reports of 40 random people."""
    reports = []
    for number, chart in enumerate(random_charts(40)):
        reports.append(make_report(REPORT, chart, number))
    return reports


def words_of(item: dict) -> str:
    """Takes a section. Gives all its words, with cards and tables."""
    words = [item["heading"], item["tag"], *section_texts(item)]
    for part in item["cards"]:
        words.extend([part["title"], part["tag"]])
    if item["table"]:
        for row in item["table"]["rows"]:
            words.extend(row)
    return "\n".join(words)


def all_words(report) -> str:
    """Takes a report. Gives all its words in one text."""
    return "\n".join(words_of(item) for item in report.sections)


# --- Letters and sums ------------------------------------------------------

def test_the_letter_table():
    """Cheiro's table on page 70: 26 letters, from 1 to 8, and no 9."""
    assert len(LETTER_VALUES) == 26
    assert set(LETTER_VALUES.values()) == set(range(1, 9))
    values = [LETTER_VALUES[letter] for letter in "ABCDEFGHIJKLM"]
    assert values == [1, 2, 3, 4, 5, 8, 3, 5, 1, 1, 2, 3, 4]
    values = [LETTER_VALUES[letter] for letter in "NOPQRSTUVWXYZ"]
    assert values == [5, 7, 8, 1, 2, 3, 4, 6, 6, 6, 5, 1, 7]


@pytest.mark.parametrize(("name", "total", "single"), [
    ("Baldwin", 22, 4), ("Lloyd George", 16, 7), ("David Lloyd George", 23, 5),
    ("Austen Chamberlain", 11, 2), ("Sir Austen Chamberlain", 17, 8),
    ("John Smith", 17, 8), ("John C. Smith", 20, 2), ("Manchester", 37, 1),
    ("Leeds", 20, 2), ("Crewe", 21, 3), ("London", 31, 4), ("Taunton", 32, 5),
    ("Liverpool", 42, 6), ("Wigan", 16, 7), ("Glasgow", 26, 8),
    ("Wolverhampton", 63, 9), ("Woodrow Wilson", 10, 1),
])
def test_the_sums_printed_in_the_book(name, total, single):
    """Names and towns that Cheiro adds up himself."""
    number = name_number(name_words(name))
    assert (number.total, number.single) == (total, single)


def test_all_letters_at_once_give_the_same_last_digit():
    """The report says so about the sums of other websites."""
    for name in ("Asha Verma", "A. P. Ramesh Kumar Rao", "Farhan Qureshi"):
        words = name_words(name)
        at_once = sum(LETTER_VALUES[letter] for letter in "".join(words))
        assert reduce_number(at_once) == name_number(words).single


def test_birth_and_destiny_number():
    assert birth_number(date(1989, 9, 6)) == 6
    assert birth_number(date(1994, 11, 29)) == 2  # 29, 11, 2
    assert birth_number(date(2000, 1, 31)) == 4
    assert full_date_total(date(1989, 9, 6)) == 42
    assert full_date_total(date(1994, 11, 27)) == 34


# --- Typed names, phones and houses ----------------------------------------

@pytest.mark.parametrize(("typed", "shown", "words"), [
    ("  Asha   Verma ", "Asha Verma", ["ASHA", "VERMA"]),
    ("A.P. Rao", None, ["A", "P", "RAO"]),
    ("K. Ramesh", "K. Ramesh", ["K", "RAMESH"]),
    ("Anne-Marie D'Souza", "Anne-Marie D'Souza", ["ANNE", "MARIE", "DSOUZA"]),
    ("D’Mello", None, ["DMELLO"]),
    ("José Núñez", "José Núñez", ["JOSE", "NUNEZ"]),
    ("Łukasz", "Łukasz", ["LUKASZ"]),
    ("Dr. Meera Rao", "Meera Rao", ["MEERA", "RAO"]),
    ("O P", "O P", ["O", "P"]),
])
def test_names_are_cleaned(typed, shown, words):
    """Initials, hyphens, dots, apostrophes, accents and titles."""
    if shown:
        assert clean_name(typed) == shown
    assert name_words(typed) == words
    assert clean_name(clean_name(typed)) == clean_name(typed)


@pytest.mark.parametrize(("typed", "message"), [
    ("", NAME_EMPTY), ("   ", NAME_EMPTY), ("प्रिया", NAME_NOT_LATIN),
    ("రవి", NAME_NOT_LATIN), ("Priya प्रिया", NAME_NOT_LATIN),
    ("Priya2", NAME_DIGITS), ("Ravi 😀", NAME_SYMBOLS),
    ("Ravi (R)", NAME_SYMBOLS), ("x" * 41, NAME_TOO_LONG),
    ("A B C D E F G", NAME_TOO_LONG),
])
def test_names_that_cannot_be_counted(typed, message):
    """The web form shows these messages before anybody pays."""
    with pytest.raises(ValueError, match=re.escape(message)):
        clean_name(typed)


@pytest.mark.parametrize("typed", ["...", "'", "-", ". '"])
def test_signs_alone_are_no_name(typed):
    with pytest.raises(ValueError):
        clean_name(typed)


@pytest.mark.parametrize(("typed", "digits"), [
    ("", ""), ("  ", ""), ("12-4", "124"), ("221B", "221"), ("007", "007"),
    ("Flat 3, Block C", "3"), ("8-2-293/82", "8229382"), ("१२", "12"),
])
def test_house_digits(typed, digits):
    assert house_digits(typed) == digits


def test_houses_that_cannot_be_counted():
    for typed in ("Rose Villa", "0", "-"):
        with pytest.raises(ValueError, match=re.escape(HOUSE_NO_DIGIT)):
            house_digits(typed)
    with pytest.raises(ValueError, match=re.escape(HOUSE_TOO_LONG)):
        house_digits("8-2-293/82, Road 4, 500034")


@pytest.mark.parametrize("typed", [
    "9876543210", "+91 98765 43210", "0091-98765-43210", "098765 43210",
])
def test_only_the_sum_and_two_digits_of_a_phone_are_kept(typed):
    assert phone_facts(typed) == PHONE


def test_phones_that_cannot_be_counted():
    assert phone_facts(" ") is None
    for typed in ("12345", "98765abcde", "0000000000", "98765432101"):
        with pytest.raises(ValueError, match=re.escape(PHONE_WRONG)):
            phone_facts(typed)


# --- Matching numbers ------------------------------------------------------

def test_every_number_has_one_place_in_the_table():
    assert set(MATCHES) == set(range(1, 10))
    for birth in range(1, 10):
        found = []
        for result in (FRIENDLY, NEUTRAL, LESS):
            found.extend(numbers_that(birth, result))
        assert sorted(found) == list(range(1, 10))


def test_matches_from_the_book():
    """1, 2, 4 and 7 belong together, and so do 3, 6 and 9."""
    for birth in (3, 6, 9):
        for other in (3, 6, 9):
            assert match(birth, other) == FRIENDLY
    assert numbers_that(1, FRIENDLY) == [1, 2, 4, 5, 7]
    assert numbers_that(5, FRIENDLY) == list(range(1, 10))
    assert numbers_that(8, FRIENDLY) == [1, 3, 5, 6]
    assert numbers_that(9, LESS) == [2, 4, 7, 8]


def test_a_four_is_neutral_for_the_house_of_a_one():
    """Page 90 does not choose a 4 for the house of a 1."""
    assert match(1, 4) == FRIENDLY
    for birth in range(1, 10):
        for other in range(1, 10):
            if (birth, other) == (1, 4):
                assert match_thing(birth, other) == NEUTRAL
            else:
                assert match_thing(birth, other) == match(birth, other)


def test_a_name_never_aims_at_a_number_that_does_not_match():
    for birth in range(1, 10):
        targets = target_numbers(birth)
        assert len(targets) == len(set(targets))
        for target in targets:
            assert match(birth, target) == FRIENDLY
            assert target not in (4, 8)


# --- Days, months and years ------------------------------------------------

def test_personal_years_and_months():
    """Worked by hand: 17 March: 8 + 3, and 2027 is 11, then 2."""
    born = date(1994, 3, 17)
    assert personal_year(born, 2027) == 4
    assert personal_month(born, 2027, 3) == 7
    for year in range(2020, 2040):
        before = personal_year(born, year)
        assert personal_year(born, year + 1) == before % 9 + 1


def test_matching_days_are_real_days():
    """A month has no 30th in February, and the strongest days are main days."""
    for birth in range(1, 10):
        main, second = date_numbers(birth, 9)
        for month in (2, 4, 12):
            days = matching_days(birth, 9, 2027, month)
            for day in days.main:
                assert reduce_number(day) == main
                assert date(2027, month, day)
            for day in days.second:
                assert reduce_number(day) in second
                assert date(2027, month, day)
            assert set(days.strongest) <= set(days.main)


# --- Other spellings -------------------------------------------------------

SPELLING_NAMES = (
    "Asha Verma", "Ravi", "Meenakshi Sundaram", "Farhan Qureshi", "Lakshmi",
    "Vikram Singh Rathore", "K. Ramesh", "RAVI KUMAR", "Rohit Sharma Rao",
    "Pooja Nair", "Siddharth Jain", "Sonia Thomas", "Gautam Das", "Jo",
    "Srivenkatanarasimharajuvaripetaananthara", "Anil", "Sara Khan",
)


def test_spellings_give_a_friendly_number_and_are_natural():
    """At most three, close to the typed name, and always the same ones."""
    for name in SPELLING_NAMES:
        for birth in range(1, 10):
            spellings = other_spellings(name, birth)
            assert spellings == other_spellings(name, birth)
            assert len(spellings) <= 3
            shown = [spelling.name for spelling in spellings]
            assert len(shown) == len(set(shown)) and name not in shown
            for spelling in spellings:
                number = name_number(name_words(spelling.name))
                assert number.total == spelling.total
                assert number.single == spelling.single
                assert number.single in target_numbers(birth)
                assert 1 <= len(spelling.changes) <= 2
                assert not re.search(r"(.)\1\1", spelling.name.lower())
                assert abs(len(spelling.name) - len(name)) <= 2
                assert spelling.name[0] == name[0]


def test_known_spellings():
    names = [spelling.name for spelling in other_spellings("Lakshmi", 1)]
    assert names == ["Laxmi"]
    names = [spelling.name for spelling in other_spellings("Asha Verma", 5)]
    assert names == ["Aasha Verma", "Ashaa Verma"]
    names = [spelling.name for spelling in other_spellings("Kiran Joshi", 6)]
    assert names == ["Kirann Joshi"]
    names = [spelling.name for spelling in other_spellings("Venkat Rao", 1)]
    assert "Venkata Rao" in names


def test_no_odd_spellings():
    """No "a becomes ah" at the end (Ashah), no doubled letter in the middle
    of a word (Surresh, Kirran) and no doubled t or s at the end (Rohitt)."""
    for name in SPELLING_NAMES + ("Suresh Reddy", "Rohit Sharma", "Asha"):
        for birth in range(1, 10):
            for spelling in other_spellings(name, birth):
                for change in spelling.changes:
                    assert not change.endswith("becomes ah"), spelling
                    assert change not in ("t becomes tt", "s becomes ss")
                for new_word, old_word in zip(
                    name_words(spelling.name), name_words(name)
                ):
                    # A doubled consonant that does not end the word must
                    # be there already: Siddharth may lose one d.
                    for place in range(len(new_word) - 2):
                        pair = new_word[place:place + 2]
                        if pair[0] == pair[1] and pair[0] not in "AEIOU":
                            assert pair in old_word, spelling.name


def test_known_variants_and_business_names():
    """Real Indian variants; Sri, Shri, Sree and Shree only for a business."""
    names = set()
    for birth in range(1, 10):
        for spelling in other_spellings("Sai Kiran", birth):
            names.add(spelling.name)
    assert names <= {"Saai Kiran"}
    for birth in range(1, 10):
        for spelling in other_spellings("Sri Sai Enterprises", birth):
            assert not spelling.name.startswith(("Shri", "Sree", "Shree"))
    found = set()
    for birth in range(1, 10):
        for spelling in other_spellings("Sri Sai Enterprises", birth, True):
            found.add(spelling.name.split()[0])
    assert found & {"Shri", "Sree", "Shree"}


def test_what_is_never_changed():
    """Initials, the family name, holy names and letters with accents."""
    for birth in range(1, 10):
        for spelling in other_spellings("K. Ramesh", birth):
            assert spelling.name.startswith("K. ")
        for spelling in other_spellings("Farhan Qureshi", birth):
            assert spelling.name.endswith(" Qureshi")
        for spelling in other_spellings("Mohammed Faisal Ali", birth):
            assert spelling.name.startswith("Mohammed ")
        assert other_spellings("Mohammed", birth) == []
        assert other_spellings("José Núñez", birth) == []
        assert other_spellings("O P", birth) == []


def test_a_spelling_is_never_longer_than_a_name_may_be():
    """A name with 40 letters must not get a 41st."""
    name = "Srivenkatanarasimharajuvaripetaananthara"
    assert len(name) == MOST_LETTERS
    for birth in range(1, 10):
        for spelling in other_spellings(name, birth):
            assert clean_name(spelling.name) == spelling.name


def test_shorter_forms_and_initials():
    """VERMA alone is a 9. With F or P, a name of number 1 becomes a 9."""
    forms = shorter_forms("Asha Verma", 9)
    assert [(form.name, form.single) for form in forms] == [("Verma", 9)]
    assert helpful_initials(1, 9)[0] == (9, "FP")
    for birth in range(1, 10):
        for target, letters in helpful_initials(1, birth):
            for letter in letters:
                new = name_number(name_words(f"{letter} Asha Verma"))
                assert new.single == target


# --- The made-up person of 6 September 1989 --------------------------------

def test_the_numbers_of_the_main_person(main_facts):
    """Day 6. All digits: 42, then 6. KIRAN 11, 2 and JOSHI 17, 8: 10, 1."""
    facts = main_facts
    assert facts["birth"] == 6
    assert (facts["full_total"], facts["full"]) == (42, 6)
    words = []
    for word in facts["name_number"].words:
        words.append((word.word, word.total, word.single))
    assert words == [("KIRAN", 11, 2), ("JOSHI", 17, 8)]
    assert facts["name_number"].total == 10
    assert facts["name_number"].single == 1
    assert facts["name_match"] == NEUTRAL
    assert (facts["phone"]["single"], facts["phone"]["match"]) == (9, FRIENDLY)
    assert (facts["house"]["single"], facts["house"]["match"]) == (7, NEUTRAL)


def test_the_dates_of_the_main_person(main_facts):
    """6 + 9 + 1 for 2026 gives 7. Days of a 6: Tuesday, Thursday, Friday."""
    years = [row["number"] for row in main_facts["years"]]
    assert years == [7, 8, 9, 1, 2, 3, 4, 5, 6]
    months = [row["number"] for row in main_facts["months"]]
    assert months == [1, 9, 1, 2, 3, 4, 5, 6, 7, 8, 9, 1]
    assert main_facts["months"][0]["days"].main == (6, 15, 24)
    assert main_facts["strong_days"][:4] == [
        date(2026, 12, 15), date(2026, 12, 24), date(2027, 1, 15),
        date(2027, 4, 6),
    ]


def test_the_vedic_part_of_the_main_person(main_facts, main_report):
    """Virgo rises: Mercury rules the 1st and 10th and sits in the 1st."""
    rows = find_section(main_report, "method-chart")["table"]["rows"]
    points = {row[0]: row[2] for row in rows}
    assert points == {
        "Mercury": "11", "Venus": "7", "Mars": "2", "Sun": "1", "Saturn": "1",
        "Ketu": "1", "Rahu": "0.5",
    }
    timing = main_facts["book"]["timing"]
    assert timing.best.dates == "December 2026 to May 2027"
    assert timing.second.dates == "December 2027 to May 2028"


def test_numbers_do_not_change_the_vedic_dates(main_facts):
    """Another name, phone and house leave every window as it was."""
    other = calculate(main_chart(), NOW, {
        "name": "Zoya Khan", "phone": None, "house": "",
    })
    assert other["book"]["timing"] == main_facts["book"]["timing"]


# --- The whole report ------------------------------------------------------

def test_the_report_passes_for_forty_people(many_reports):
    for report in many_reports:
        check_report(report)


def test_the_report_keeps_its_promises():
    assert REPORT.title == "Numerology Report"
    assert REPORT.price == 39900
    assert REPORT.group == "Self & Destiny"
    assert REPORT.needs == "numbers"
    assert REPORT.method_label == "A separate tradition"
    assert "not part of Vedic astrology" in REPORT.method_note


def test_the_honest_sentences_are_in_every_report(many_reports):
    for report in many_reports:
        text = all_words(report)
        for sentence in (SEPARATE, NO_STUDY, KEEP_NAME):
            assert text.count(sentence) == 1


# The chapters that speak about numbers. The others are shared Vedic texts.
NUMBER_CHAPTERS = (
    ANSWER, NUMBERS_CHAPTER, NAME_CHAPTER, COMPARE_CHAPTER, YEARS_CHAPTER,
    FITS, METHOD_CHAPTER,
)
PROMISES = re.compile(
    r"brings? (?:you )?(?:money|luck|success|wealth)|lucky (?:name|number|"
    r"spelling|phone|house)|attracts? (?:money|luck|wealth)|gazette|affidavit|"
    r"change your (?:legal )?name (?:to|legally|officially)", re.I
)


def test_no_promise_and_no_advice_to_change_a_name(many_reports):
    for report in many_reports:
        parts = []
        for part in report.chapters:
            if part["title"] in NUMBER_CHAPTERS:
                for item in part["sections"]:
                    parts.append(words_of(item))
        assert len(parts) > 15
        text = "\n".join(parts)
        # The one place that speaks of luck, to say no.
        question = "Do such numbers have power or bring luck? We make no such "
        assert text.count(question) == 1
        found = PROMISES.search(text.replace(question, ""))
        assert not found, found
        assert "no suggestion to change your name on any paper" in text


def test_the_spelling_section_is_honest_about_the_count():
    """It says how many were found and never fills up to three."""
    chart = main_chart()
    expected = {
        "Lakshmi": "only one natural spelling exists",
        "Kiran Joshi": "only one natural spelling exists",
        "Jo": "our rules find none that look natural",
    }
    for name, sentence in expected.items():
        report = report_for({"name": name, "phone": None, "house": ""}, chart)
        item = find_section(report, "spelling")
        assert sentence in " ".join(item["paragraphs"])
        found = other_spellings(name, 6)
        if found:
            assert len(item["table"]["rows"]) == len(found) + 1
        else:
            assert item["table"] is None


def test_typed_answers_never_go_to_the_ai():
    """The name, the phone and the house stay in sections with rewrite=False."""
    for name in ("Zubinka Qorvath", "K. Zubinka"):
        report = report_for({
            "name": name, "phone": {"total": 61, "last": "83"},
            "house": "Zzyx 7741",
        })
        # The numbers come from the birth date, so nothing is sent at all.
        sent = [item for item in report.sections if item["rewrite"]]
        assert sent == []
        for item in sent:
            text = words_of(item) + str(build_request(item, 0.8))
            for typed in ("zubinka", "qorvath", "zzyx", "7741", "83", "61"):
                assert typed not in text.lower(), item["id"]


def test_our_own_drafts_pass_the_check_of_ai_texts(many_reports):
    """Otherwise every rewritten text would be thrown away."""
    for report in many_reports[:15]:
        for item in report.sections:
            if item["rewrite"]:
                request = build_request(item, 0.8)
                assert find_problems(request["draft"], request) == []


def test_without_phone_and_house():
    """Both are optional. The report then shows how to do the sum."""
    report = report_for({"name": "Asha Verma", "phone": None, "house": ""})
    check_report(report)
    for part in ("phone", "house"):
        item = find_section(report, part)
        assert item["tag"] == "not given"
        assert f"You gave no {part} number" in " ".join(item["paragraphs"])
    names = [row[0] for row in find_section(report, "checks")["table"]["rows"]]
    assert names == ["Name", "Destiny number"]


@pytest.mark.parametrize("house", ["Rose Villa", "0", "8-2-293/82/1234567"])
def test_a_house_without_a_number_never_stops_a_paid_report(house):
    report = report_for({
        "name": "Asha Verma", "phone": {"total": 0, "last": "00"},
        "house": house,
    })
    check_report(report)
    item = find_section(report, "house")
    assert item["tag"] == "not checked"
    assert f"You wrote {house}." in " ".join(item["paragraphs"])


def test_a_name_in_another_script_is_refused():
    with pytest.raises(ValueError, match=re.escape(NAME_NOT_LATIN)):
        calculate(main_chart(), NOW, {
            "name": "आशा", "phone": None, "house": "",
        })


def test_a_four_for_a_one_is_explained():
    """The table for things and the table for people differ on purpose."""
    for chart in random_charts(60):
        if birth_number(chart.local_time.date()) == 1:
            break
    report = report_for({
        "name": "Asha Verma", "phone": {"total": 40, "last": "12"},
        "house": "4",
    }, chart)
    check_report(report)
    for part in ("phone", "house"):
        assert "has the number 4: neutral" in (
            find_section(report, part)["found"][0]
        )
    assert "page 90" in " ".join(find_section(report, "things")["paragraphs"])


# --- Drawings --------------------------------------------------------------

DRAWN = (
    ("Asha Verma", PHONE, "12-4"),
    ("A. P. J. Ramesh Kumar Rao", {"total": 9, "last": "01"}, "7"),
    ("Srivenkatanarasimharajuvaripetaananthara", None, ""),
    ("Wwmwmwmwwmwmwmwwmwmwmwwmwmwmw", PHONE, "999999999999"),
    ("PFPFPFPFPFPFPFPFPFPFPFPFPFPFPFPFPFPFPFPO", PHONE, "1"),
    ("O P", None, "221B"),
)


def text_box(shape: dict) -> tuple[float, float, float, float]:
    """Takes a text of a drawing. Gives its left, top, right and bottom."""
    font = BODY
    if shape["bold"]:
        font = BOLD
    wide = stringWidth(shape["words"], font, shape["size"])
    left = shape["x"]
    if shape["side"] == "middle":
        left -= wide / 2
    elif shape["side"] == "end":
        left -= wide
    # Capitals and digits are about 0.7 of the size high.
    return left, shape["y"] - shape["size"] * 0.7, left + wide, shape["y"]


def test_the_sum_under_the_day_is_right():
    """The digits 2 and 9 are drawn with a plus, so 11 comes next, not 29."""
    for chart in random_charts(60):
        day = chart.local_time.day
        text = build_text(calculate(chart, NOW, DETAILS))
        for drawing in text["more_graphics"]:
            if drawing["title"] == "How your date adds up":
                sums = []
                for shape in drawing["shapes"]:
                    if shape.get("words", "").startswith("= "):
                        sums.append(shape["words"])
        total = sum(int(digit) for digit in str(day))
        assert f"{sums[0]},".startswith(f"= {total},"), (day, sums)
        assert sums[0].endswith(str(birth_number(chart.local_time.date())))


def test_texts_stay_inside_the_drawings_and_apart():
    """Measured with the fonts of the PDF, for short and very long names."""
    load_fonts()
    for number, (name, phone, house) in enumerate(DRAWN):
        chart = random_charts(len(DRAWN))[number]
        text = build_text(calculate(chart, NOW, {
            "name": name, "phone": phone, "house": house,
        }))
        # Our own drawings. The shared ones are tested with the shared code.
        own_places = ("checks", "birth", "name", "compare", "cycle",
                      "dates", "fits")
        drawings = [text["graphic"]]
        for drawing in text["more_graphics"]:
            if drawing["after"] in own_places:
                drawings.append(drawing)
        assert len(drawings) >= 8
        for drawing in drawings:
            boxes = []
            for shape in drawing["shapes"]:
                if shape["shape"] != "words":
                    continue
                box = text_box(shape)
                where = (drawing["title"], shape["words"])
                assert box[0] >= 0 and box[2] <= 320, where
                assert box[1] >= 0 and box[3] <= drawing["height"], where
                for other, words in boxes:
                    apart = (
                        box[0] >= other[2] or box[2] <= other[0]
                        or box[1] >= other[3] or box[3] <= other[1]
                    )
                    assert apart, (where, words)
                boxes.append((box, shape["words"]))


def test_every_buyer_gets_the_promised_drawings(many_reports):
    """The card promises a number of graphics. A name without another
    spelling still gets the spelling drawing, which then says so."""
    without = 0
    for report in many_reports:
        assert report.graphics_count == REPORT.graphics
        titles = [drawing["title"] for drawing in report.more_graphics]
        assert "Your spellings side by side" in titles
        for drawing in report.more_graphics:
            if "No other spelling shown" in str(drawing["shapes"]):
                without += 1
    assert without > 0  # some of the random names have none


# --- The book after the customer reviews (PLAN R-numerology) ---------------

BUSINESS = {
    "name": "Sri Sai Enterprises", "phone": PHONE, "house": "12-4",
    "kind": "business",
    "spellings": ["Sree Sai Enterprises", "SVR Traders", "Shree Sai Enterprises"],
}


@pytest.fixture(scope="module")
def business_report():
    """Gives the report for a business name with three other spellings."""
    return report_for(BUSINESS)


def test_every_check_on_twenty_people(many_reports):
    """The shared checks, the topic filter, the drawing notes, the banned
    window words and no age in a section that an AI may rewrite."""
    for report in many_reports[:20]:
        check_report(report)
        check_banned_phrases(report)
        check_drawing_notes(report)
        check_on_topic(report, TOPIC.keeps)
        check_no_age_for_ai(report)


def test_the_topic_keeps_only_general_text():
    assert TOPIC.keeps == frozenset()
    assert TOPIC.marriage is False


def test_one_vedic_chapter_and_no_planets_houses_or_d9(many_reports):
    """The numerology buyer gets the dates, not the planet and house pages."""
    for report in many_reports[:10]:
        titles = [part["title"] for part in report.chapters]
        assert titles == [
            ANSWER, NUMBERS_CHAPTER, NAME_CHAPTER, COMPARE_CHAPTER,
            YEARS_CHAPTER, WHEN, FITS, QUESTIONS_CHAPTER, REMEDIES_CHAPTER,
            METHOD_CHAPTER,
        ]
        ids = [item["id"] for item in report.sections]
        for item_id in ids:
            assert not item_id.startswith(("planet", "house-", "houses"))
            assert item_id not in ("d9", "lagna", "moon")
        when = [item for item in report.sections if item["chapter"] == WHEN]
        assert [item["id"] for item in when][:2] == ["when-chart", "when"]
        assert when[0]["heading"] == (
            "When to launch or announce a name (from your birth chart)"
        )
        assert "year-months" in [item["id"] for item in when]
        assert report.words >= 5000


def test_a_business_name_is_not_read_as_a_person(business_report):
    report = business_report
    text = all_words(report)
    assert "Customers who only see SRI on the board meet the number 6" in text
    assert "the full name on a letterhead carries the 9" in text
    assert (
        "use it the same way on the board, the bank account and the "
        "registration, so people can find you"
    ) in text
    assert "ID, bank and exam records" not in text
    assert "People who only call you" not in text
    rows = find_section(report, "checks")["table"]["rows"]
    assert rows[0][0] == "Business name"
    assert "On a signboard" in " ".join(find_section(report, "name")["paragraphs"])
    assert "A business has no birth chart of its own" in " ".join(
        find_section(report, "when-chart")["paragraphs"]
    )
    check_report(report)
    check_drawing_notes(report)


def test_the_spellings_are_compared_and_none_is_chosen(business_report):
    """Every typed spelling with its sums; the found line names the groups."""
    item = find_section(business_report, "compare")
    names = [row[0] for row in item["table"]["rows"]]
    # The typed spellings, then the search result that was not typed, so
    # that all four Sri forms stand in one table.
    assert names == [
        "Sri Sai Enterprises", "Sree Sai Enterprises", "SVR Traders",
        "Shree Sai Enterprises", "Shri Sai Enterprises (found by our search)",
    ]
    assert item["table"]["head"][-1] == "Double number"
    sree = item["table"]["rows"][1]
    assert sree[1:4] == ["6 + 5 + 7", "18", "9"]
    assert item["found"][0].startswith("Of the spellings you gave, ")
    text = " ".join(item["paragraphs"])
    assert "does not choose for you" in text
    assert not re.search(r"recommend|we suggest|best spelling", text, re.I)
    assert len(item["facts"]) == 6  # five sums and the destiny column
    assert "SREE 15, then 1 + 5 = 6" in item["facts"][1]
    # The same column head as in the spelling check.
    spelling = find_section(business_report, "spelling")
    assert spelling["table"]["head"][-1] == item["table"]["head"][4]
    assert "Your spellings side by side" in " ".join(spelling["paragraphs"])


def test_the_destiny_number_column():
    """Golden values. The made-up person is born on 6 September 1989:
    destiny 6 + 9 + 1 + 9 + 8 + 9 = 42, then 6. By the same table a 6 goes
    with 3, 5, 6 and 9, so Kiran Joshi (KIRAN 4 + JOSHI 4 = 8) is neutral
    and Sri Sai Enterprises (9) friendly. Later Indian practice, labelled."""
    facts = calculate(main_chart(), NOW, {
        **DETAILS, "spellings": ["Sri Sai Enterprises"],
    })
    assert facts["full"] == 6
    item = next(
        part for part in build_text(facts)["sections"]
        if part["id"] == "compare"
    )
    head = item["table"]["head"]
    assert head[5] == "For destiny 6"
    column = {row[0]: row[5] for row in item["table"]["rows"]}
    assert column["Kiran Joshi"] == NEUTRAL
    assert column["Sri Sai Enterprises"] == FRIENDLY
    found = item["found"][1]
    assert found.startswith(
        "Against your destiny number 6, a later Indian practice: Sri Sai "
        "Enterprises"
    )
    assert found.endswith("Kiran Joshi is neutral.")
    text = " ".join(item["paragraphs"])
    assert "later practice, not Cheiro's" in text
    assert "less weight" in text
    assert "later Indian practice, not in Cheiro's book" in item["facts"][-1]


def test_business_forms_leave_out_a_lone_honorific():
    """Nobody calls a shop just "Sri": the forms are the name without it,
    and its first word after it."""
    forms = shorter_forms(
        "Sri Sai Enterprises", 5, every=True, business=True
    )
    assert [form.name for form in forms] == ["Sai Enterprises", "Sai"]
    assert [form.single for form in forms] == [3, 5]
    forms = shorter_forms("Lakshmi Textiles", 5, every=True, business=True)
    assert [form.name for form in forms] == ["Lakshmi"]
    forms = shorter_forms("Shree Sri", 5, every=True, business=True)
    assert forms == []


def test_business_words_in_months_and_double_numbers(business_report):
    """The monthly tips and the double number 18 speak of the business,
    not of the family."""
    text = all_words(business_report)
    for line in BUSINESS_TOPIC.months[2].move + BUSINESS_TOPIC.months[4].move:
        assert "relative" not in line and "your name" not in line
    for card in find_section(business_report, "year-months")["cards"]:
        for block in card["lists"]:
            for line in block["items"]:
                assert "older relative" not in line
                assert "your name on your main documents" not in line
    assert "above all within the family" not in text
    assert "calm words with partners and customers" in text
    assert "no suggestion to change the name on any paper" not in text
    assert "Nothing here asks you to pick one spelling over another" in text


def test_slow_planet_cards_are_never_bare(many_reports):
    """Every card of the slow planets has at least two sentences of meaning
    after its dates, or one of 12 words or more, and none is only a count of
    houses."""
    for report in many_reports[:20]:
        for card in find_section(report, "when-sky")["cards"]:
            meaning = " ".join(card["paragraphs"][1:])
            sentences = [part for part in re.split(r"(?<=\.) ", meaning)
                         if part]
            assert (len(sentences) >= 2
                    or len(meaning.split()) >= FEWEST_STAY_WORDS), card
            for paragraph in card["paragraphs"]:
                assert not paragraph.startswith("Counted from your Moon")


def test_a_far_strongest_stretch_shares_its_key_point():
    """Golden: born 14 August 1991 at Hyderabad. On 8 December 2026 the
    strongest stretch (May to October 2030, 3.9 of 10) is 41 months away,
    and the nearest good stretch (December 2026 to May 2027, 3.6) is open,
    so one key point names both, the nearer first."""
    chart = calculate_chart(
        datetime(1991, 8, 14, 9, 30), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    report = report_for(BUSINESS, chart)
    assert report.key_points[-1] == (
        "Your Vedic chart's nearest good stretch: December 2026 to May 2027; "
        "strongest, by a small margin, May to October 2030."
    )
    assert report.key_points[2].startswith("Of the other spellings you gave")
    when = find_section(report, "compare")["when"][0]
    assert "Wednesday, 23 December 2026: the first of your strongest" in when
    assert FIVE_NOTE in " ".join(find_section(report, "answer")["paragraphs"])
    # The birth number 5 ranks spellings by its one preference, its own
    # number (Cheiro p. 49, numerology.five_note): here some give 5 and some
    # give 9, so they do not stand level and the destiny number is not used.
    assert (
        "Of the spellings in the comparison, SVR Traders, Shree Sai "
        "Enterprises and Shri Sai Enterprises (found by our search) give 5, "
        "your own number; Sri Sai Enterprises and Sree Sai Enterprises give "
        "9." in " ".join(find_section(report, "answer")["paragraphs"])
    )


def test_level_spellings_of_a_five_are_told_apart_by_the_destiny_number():
    """When the birth number 5 leaves the spellings level (all or none give
    5), the double-number titles and the destiny number tell them apart."""
    assert level_text({"full": 6}) == (
        "the double-number titles and, by later Indian practice, your "
        "destiny number 6 are the only differences."
    )
    assert level_text({"full": 5}) == (
        "your destiny number is a 5 as well, so the double-number titles "
        "are the only difference."
    )


def test_nothing_asks_to_wait_only_when_the_stretch_is_close():
    """Golden: the random chart of Meenakshi Sundaram (seed 77, second
    chart). Her nearest good stretch opens in March 2028, 15 months away."""
    report = make_report(REPORT, random_charts(3, seed=77)[1], 2)
    item = find_section(report, "when")
    assert not any("Nothing here asks you to wait" in line
                   for line in item["helps"])
    assert item["helps"][0] == (
        "Your nearest good stretch opens in March 2028; use the months "
        "before it to get ready."
    )
    assert "Your nearest good stretch runs from March to July 2028." in (
        item["when"]
    )


def test_the_found_line_names_each_group():
    """Built from the made-up person, born on the 6th."""
    facts = calculate(main_chart(), NOW, {
        **DETAILS, "spellings": ["Kirann Joshi", "Kiran Joshie", "Kiran"],
    })
    groups = {row["name"]: row["match"] for row in facts["compared"]}
    text = build_text(facts)
    found = next(
        item for item in text["sections"] if item["id"] == "compare"
    )["found"][0]
    for name, group in groups.items():
        assert name in found
    if FRIENDLY in groups.values():
        assert "in your friendly group" in found


def test_typed_spellings_are_cleaned_and_never_stop_a_report():
    rows = compared_spellings(
        ["Kiran  Joshi", "kiran joshi", "R2D2", "", "Asha Verma"],
        "Kiran Joshi", 6,
    )
    assert [row["name"] for row in rows] == ["Asha Verma"]
    rows = compared_spellings([f"Asha{letter}" for letter in "abcdef"],
                              "Asha", 6)
    assert len(rows) == 4


def test_a_five_is_told_why_everything_is_friendly():
    for chart in random_charts(80):
        if birth_number(chart.local_time.date()) == 5:
            break
    report = report_for({**DETAILS, "spellings": ["Kiran Joshie"]}, chart)
    assert FIVE_NOTE in " ".join(find_section(report, "answer")["paragraphs"])
    assert FIVE_NOTE in " ".join(find_section(report, "compare")["paragraphs"])
    assert "every total is friendly for a 5" in " ".join(
        find_section(report, "phone")["paragraphs"]
    )


def test_the_line_for_a_new_phone_number(main_report):
    text = " ".join(find_section(main_report, "phone")["paragraphs"])
    assert "for example a business line" in text
    assert "reduces to 3, 5, 6 or 9 are in your friendly group" in text
    assert "not a reason to pick a worse plan or provider" in text


def test_the_checks_open_kindly(main_facts):
    """When nothing is friendly, the same line says that this is common."""
    facts = dict(main_facts)
    facts["phone"] = {**facts["phone"], "match": NEUTRAL}
    facts["full"] = (
        numbers_that(facts["birth"], LESS)
        + numbers_that(facts["birth"], NEUTRAL)
    )[0]
    item = checks_section(facts)
    assert item["found"] == [
        "Not one of these four is in your friendly group. That is common, and "
        "by this book it is a description, not a problem."
    ]
    facts["phone"] = None
    facts["house"] = None
    assert checks_section(facts)["found"][0].startswith(
        "Neither of these two is in your friendly group."
    )


def test_this_year_and_the_years_after_stand_apart(main_report):
    """In December the next year leads, and the later years have cards of
    their own, after the boxes of this and the next year."""
    now = find_section(main_report, "year-now")
    assert now["cards"] == []
    assert now["paragraphs"][0].startswith("From January 2027")
    assert now["when"][0].startswith("Personal year 8: 1 January")
    after = find_section(main_report, "years-after")
    assert [card["title"][:4] for card in after["cards"]] == [
        "2028", "2029", "2030",
    ]


def test_the_next_six_dates_say_what_they_are_for(main_report, main_facts):
    item = find_section(main_report, "dates")
    assert "If you are free to choose a date for something you are starting" in (
        item["paragraphs"][0]
    )
    rows = item["table"]["rows"]
    assert len(rows) == 6
    for row, day in zip(rows, main_facts["strong_days"]):
        assert row[0] == f"{day.day} {day:%B %Y}"
        assert row[1] == day.strftime("%A")
    months = find_section(main_report, "months")
    assert len(months["table"]["head"]) == 3


def test_the_key_points_use_the_honest_timing_words(many_reports):
    for report in many_reports[:20]:
        chart_lines = [
            line for line in report.key_points
            if line.startswith("Your Vedic chart")
        ]
        assert len(chart_lines) == 1
        assert 4 <= len(report.key_points) <= 6


def test_the_drawings_have_true_keys(main_report):
    """Lines and circles are explained by legends; only this year is
    coloured on the wheel."""
    drawings = {g["title"]: g for g in main_report.more_graphics}
    drawings[main_report.graphic["title"]] = main_report.graphic
    for title in ("Your three numbers", "The friends of your 6",
                  "Your spellings side by side"):
        labels = [entry["label"] for entry in drawings[title]["legend"]]
        assert labels == ["Friendly", "Neutral", "Less matching"]
    wheel = drawings["Your wheel of nine years"]
    looks = [s["look"] for s in wheel["shapes"] if s["shape"] == "ring"]
    assert looks.count("marigold") == 1 and set(looks) == {"marigold", "paper"}
    for graphic in drawings.values():
        assert "second date" not in graphic["note"]
    assert "Your dates in the next twelve months" not in drawings
    assert "Your next six strongest dates" in drawings


def test_old_orders_without_the_new_answers(main_facts):
    """Orders saved before kind and spellings were asked still work."""
    assert main_facts["business"] is False
    assert main_facts["compared"] == []


def test_the_dates_chapter_opens_with_an_earlier_stretch_too():
    """The chapter on dates opened with "The birth chart gives its own
    strongest stretch: June 2031 to November 2031" for a reader whose
    months from February 2027 score within half a point of it (30 December
    2026). The earlier stretch now stands in the same box."""
    from book_checks import details_for
    from vama.reports import numerology, timing_words

    with_one = without = 0
    for number, chart in enumerate(random_charts(40)):
        facts = calculate(chart, NOW, details_for(REPORT, number))
        timing = facts["book"]["timing"]
        found = numerology.bridge_section(facts)["found"]
        assert found[0].endswith(f"strongest stretch: {timing.best.dates}.")
        rival = timing_words.sooner_rival(timing)
        if rival is None:
            without += 1
            assert len(found) == 1
            continue
        with_one += 1
        assert rival.first < timing.best.first
        dates = timing_words.from_to(rival.start, rival.end)
        assert found[1:] == [
            f"{dates} scores almost as high and comes first."
        ]
    assert with_one and without

