"""Checks that every paid report has to pass, for any chart.

check_report looks at one finished report. The tests of all reports use it, and
so can the test file of a single report while it is being written.
"""

import random
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

from vama import calculate_chart
from vama.reports.base import (
    MINIMUM_GRAPHICS, MINIMUM_WORDS, MOST_REPEATS, Report, create_report,
    section_texts,
)
from vama.drawing import FILLS, LINES
from vama.meanings.lord_in_house import LORD_IN_HOUSE
from vama.meanings.nakshatras import NAKSHATRA_MEANINGS
from vama.meanings.planet_in_house import PLANET_IN_HOUSE
from vama.meanings.planet_in_sign import PLANET_IN_SIGN
from vama.meanings.sentence_tags import split_sentences, tags_of
from vama.meanings.signs import SIGN_MEANINGS
from vama.meanings.transits import FROM_LAGNA, FROM_MOON, PASSING
from vama.reports.book import FITS, WHEN, leans_back
from vama.reports.places import TRAVEL_DATES
from vama.reports.checks import FORBIDDEN
from vama.writer import SampleWriter

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)

# Words that tell the reader what to do with a job, money or a marriage. The
# terms say that a reading is not advice.
ADVICE = re.compile(
    r"\b(recommend\w*|we advise|our advice|you should|you must|you need to|"
    r"you have to|verdict is|loans?|invest\w*|quit|resign)\b", re.I
)
# Words that promise something, or that are meant to frighten.
PROMISE_OR_FEAR = re.compile(
    r"\b(guarantee\w*|certainly|definitely|surely|for sure|destined|fated|"
    r"you will (?:get|meet|marry|become|earn|find|lose|fail)|never fails?|"
    r"danger\w*|beware|warning|disaster|ruin\w*|curse\w*|suffer\w*|evil)\b",
    re.I,
)
# The user of this project asked for these sentences word for word.
EXACT_SENTENCES = (
    "Not financial advice. No buy, sell, loan or investment timing.",
    "Never pressure or reject a person only because of a score or a dosha. "
    "Marriage needs the free consent of both adults.",
)
MONTHS = (
    "January|February|March|April|May|June|July|August|September|October|"
    "November|December"
)
DATE = re.compile(rf"\b(?:{MONTHS}) \d{{4}}\b")
ONLY_DATES = re.compile(
    rf"(?:\d+ )?(?:{MONTHS}) \d{{4}} to (?:\d+ )?(?:{MONTHS}) \d{{4}}"
)
ACTIVITIES = (
    "business", "home", "vehicle", "property", "contract", "journey", "study",
    "wedding",
)
NAMES = (
    "Asha Verma", "Ravi", "Meenakshi Sundaram", "Jo", "Farhan Qureshi",
    "Anne-Marie D'Souza", "Vikram Singh Rathore", "Lakshmi", "O P", "Zoya Khan",
)
# The lists of a month card, in this order.
MONTH_LISTS = ("Try this", "Watch", "Dates that matter")
# Words that the books no longer use for windows and steps (PLAN 1.1.6).
# Matched with their capitals, so "Rahu and Ketu move on" stays allowed.
BANNED_PHRASES = (
    "Move on", "A second try", "second date", "Larger steps",
    "Smaller steps", "plan backwards", "Sooner than that", "gives no signal",
    "Go gently:", "less push",
    # A year in one band (final check of round 2): "all twelve of these
    # months are stronger", never "these twelve are twelve stronger".
    "twelve are twelve",
)
# The sections of the shared chapters that take text from the meaning tables
# (book.py), for check_on_topic: by id, or by the start of their id.
TOPIC_SECTIONS = ("lagna", "moon", "d9", "when-sky")
TOPIC_SECTION_STARTS = ("planet-", "house-")
# Colour words that are not true on both looks (the dark website and the
# light paper). Notes say "filled", "grey", "empty", "pale gold", "yellow"
# and "red" instead.
WRONG_COLOURS = re.compile(
    r"\b(white|light|dark|navy|blue|black|cream)\b", re.I
)
# The halves of the Moon's month may keep their usual names.
MOON_HALVES = re.compile(r"\b(dark|bright) half\b", re.I)
# An age in a text: "age 31", "aged 31", "31 years old".
AGE = re.compile(r"\bage[ds]? \d+|\b\d+ years old\b|\bat \d+ years\b", re.I)


def random_charts(number: int, seed: int = 19) -> list:
    """Gives charts of adults born in India, always the same ones."""
    maker = random.Random(seed)
    charts = []
    for _ in range(number):
        moment = datetime(1955, 1, 1) + timedelta(
            minutes=maker.randrange(53 * 365 * 24 * 60)
        )
        charts.append(calculate_chart(
            moment, maker.uniform(9, 33), maker.uniform(70, 92),
            tz="Asia/Kolkata",
        ))
    return charts


def details_for(kind, number: int) -> dict | None:
    """Takes a report type and a number. Gives made-up answers for it."""
    if kind.needs == "partner":
        sides = ("groom", "bride")
        return {
            "chart": random_charts(1, seed=1000 + number)[0],
            "buyer_is": sides[number % 2],
        }
    if kind.needs == "occasion":
        places = (
            (17.385, 78.4867, "Asia/Kolkata", "Hyderabad, Telangana, India"),
            (51.5085, -0.1257, "Europe/London", "London, England, UK"),
            (28.6519, 77.2315, "Asia/Kolkata", "Delhi, India"),
        )
        latitude, longitude, zone, place = places[number % len(places)]
        return {
            "activity": ACTIVITIES[number % len(ACTIVITIES)],
            "latitude": latitude, "longitude": longitude, "zone": zone,
            "place": place,
        }
    if kind.needs == "numbers":
        phone = None
        if number % 3:
            phone = {"total": 20 + number % 50, "last": f"{number % 100:02}"}
        house = ("12-4", "", "221B", "7", "Flat 3, Block C")[number % 5]
        return {
            "name": NAMES[number % len(NAMES)], "phone": phone, "house": house,
        }
    return None


def split_lines(texts: list[str]) -> list[str]:
    """Takes texts. Gives their sentences."""
    lines = []
    for words in texts:
        lines.extend(re.split(r"(?<=[.!?]) +", words))
    return lines


def all_lines(report: Report) -> list[str]:
    """Gives all headings, sentences, facts and table texts of a report."""
    lines = list(report.key_points)
    for planet in report.focus:
        lines.append(f"{planet['planet']} {planet['why']}")
    for graphic in report.more_graphics:
        lines.extend([graphic["title"], graphic["note"]])
    for item in report.sections:
        lines.append(item["heading"])
        lines.extend(split_lines(section_texts(item)))
        for card in item["cards"]:
            lines.append(card["title"])
        if item["table"]:
            for row in item["table"]["rows"]:
                assert len(row) == len(item["table"]["head"]), item["id"]
                lines.extend(row)
    return lines


def find_section(report: Report, section_id: str) -> dict:
    """Takes the id of a section. Gives it, or fails."""
    for item in report.sections:
        if item["id"] == section_id:
            return item
    raise AssertionError(f"{report.report_id} has no section {section_id}")


def check_words(report: Report) -> None:
    """Looks for subjects and tones that this site does not have."""
    for item in report.sections:
        texts = [item["heading"], item["tag"], *section_texts(item)]
        for card in item["cards"]:
            texts.extend([card["title"], card["tag"]])
        if item["table"]:
            for row in item["table"]["rows"]:
                texts.extend(row)
        for words in texts:
            assert "None" not in words, words
            assert "  " not in words and " ." not in words, words
            for exact in EXACT_SENTENCES:
                words = words.replace(exact, "")
            for own in item["own_words"]:
                words = re.sub(rf"\b{own}\b", "", words, flags=re.I)
            if words == "Cancer":  # the sign, alone in a table cell
                continue
            for pattern in (FORBIDDEN, ADVICE, PROMISE_OR_FEAR):
                match = pattern.search(words)
                assert not match, (item["id"], match.group(), words)


def check_report(report: Report) -> None:
    """Fails if a report is too short, repeats itself or misses a part."""
    name = report.report_id
    assert report.words >= MINIMUM_WORDS, (name, report.words)
    assert report.graphics_count >= MINIMUM_GRAPHICS, name
    assert len(report.chapters) >= 7, name
    ids = [item["id"] for item in report.sections]
    assert len(ids) == len(set(ids)), name
    titles = [part["title"] for part in report.chapters]
    assert len(titles) == len(set(titles)), titles
    for graphic in report.more_graphics:
        assert graphic["after"] in ids, graphic["title"]

    for line, times in Counter(all_lines(report)).items():
        if len(line) > 30 and not ONLY_DATES.fullmatch(line):
            assert times <= MOST_REPEATS, (name, times, line)
    check_words(report)

    # Timing and "fits best with" are in every report, with real dates.
    when = TRAVEL_DATES if name == "places" else WHEN
    assert when in titles and FITS in titles
    when = find_section(report, "when")
    assert len(DATE.findall(" ".join(when["found"] + when["when"]))) >= 6
    fits = find_section(report, "fits")
    assert DATE.search(" ".join(fits["when"])), name
    assert fits["table"] or fits["cards"], name
    year = find_section(report, "year-months")
    assert len(year["cards"]) == 12
    for card in year["cards"]:
        assert [part["name"] for part in card["lists"]] == list(
            MONTH_LISTS
        ), card["title"]

    # Every chapter says what was found, what it means, when it matters, what
    # helps, and shows the proof. Only the explanation at the end does not.
    for part in report.chapters:
        if part["title"] == "How we worked this out":
            continue
        for field in ("found", "when", "helps", "facts"):
            has_it = any(item[field] for item in part["sections"])
            assert has_it, (name, part["title"], field)


def check_banned_phrases(report: Report) -> None:
    """Fails if a report uses the old window words of BANNED_PHRASES.

    Not part of check_report yet: each report calls it in its own test once
    its own lines are rewritten.
    """
    lines = all_lines(report)
    for item in report.sections:
        lines.append(item["tag"])
        for card in item["cards"]:
            lines.append(card["tag"])
            for named_list in card["lists"]:
                lines.append(named_list["name"])
    for line in lines:
        for phrase in BANNED_PHRASES:
            assert phrase not in line, (report.report_id, phrase, line)


def meaning_table_texts() -> list[str]:
    """Gives every text of the meaning tables that the shared chapters use,
    the "What helps" lines included.
    """
    texts = []
    for table in (PLANET_IN_HOUSE, PLANET_IN_SIGN, LORD_IN_HOUSE, FROM_MOON):
        for row in table.values():
            for entry in row.values():
                texts.extend([entry.means, entry.helps])
    for sign in SIGN_MEANINGS.values():
        texts.extend([sign.lagna, sign.moon, sign.style, sign.d9_lagna])
    for star in NAKSHATRA_MEANINGS.values():
        texts.extend([star.moon, star.way, star.helps, *star.padas])
    for table in (FROM_LAGNA, PASSING):
        for row in table.values():
            texts.extend(row.values())
    return texts


def table_sentences() -> dict[str, set[str]]:
    """Gives {sentence: the sentences that come before it} for every sentence
    of the meaning tables. "" stands for the start of a text.

    Made once and kept, because the tables do not change.
    """
    if not TABLE_SENTENCES:
        for text in meaning_table_texts():
            before = ""
            for sentence in split_sentences(text):
                TABLE_SENTENCES.setdefault(sentence, set()).add(before)
                before = sentence
    return TABLE_SENTENCES


TABLE_SENTENCES: dict[str, set[str]] = {}


def is_topic_section(item: dict) -> bool:
    """True if a section of the shared chapters takes table text."""
    if item["id"] in TOPIC_SECTIONS:
        return True
    return item["id"].startswith(TOPIC_SECTION_STARTS)


def topic_texts(item: dict) -> list[str]:
    """Takes a section. Gives its paragraphs, "What helps" lines and the
    paragraphs and lists of its cards: the places where table text stands.
    """
    texts = list(item["paragraphs"]) + list(item["helps"])
    for one_card in item["cards"]:
        texts.extend(one_card["paragraphs"])
        for named_list in one_card["lists"]:
            texts.extend(named_list["items"])
    return texts


def check_on_topic(report: Report, keeps) -> None:
    """Fails if a shared chapter prints a table sentence that is about a
    topic the book does not keep, or a table sentence that leans on one
    that was left out ("This ...", "They ...").

    keeps are the sentence tags of the book (Topic.keeps). Only sentences
    that come from the meaning tables are checked: found lines, headings,
    the names of houses and the topic's own sentences may name any side of
    life.
    """
    keeps = frozenset(keeps)
    known = table_sentences()
    for item in report.sections:
        if not is_topic_section(item):
            continue
        for text in topic_texts(item):
            before = ""
            for sentence in split_sentences(text):
                if sentence in known:
                    off = tags_of(sentence) - keeps
                    assert not off, (report.report_id, item["id"], off,
                                     sentence)
                    if leans_back(sentence):
                        # A sentence of the book's own, such as "Mars adds
                        # its own note to this house.", starts a table text.
                        if before not in known:
                            before = ""
                        assert before in known[sentence], (
                            report.report_id, item["id"], before, sentence,
                        )
                before = sentence


def drawing_words(graphic: dict) -> list[str]:
    """Takes a drawing. Gives its note, legend labels and words inside it."""
    texts = [graphic.get("note", "")]
    for entry in graphic.get("legend", []):
        texts.append(entry["label"])
    for shape in graphic.get("shapes", []):
        if shape["shape"] == "words":
            texts.append(shape["words"])
    return texts


def check_drawing_notes(report: Report) -> None:
    """Fails if a drawing names a colour that is not true on both looks, or
    has a legend with an unknown look.

    Notes may say "filled", "grey", "empty", "pale gold", "yellow" and
    "red" (and "dark half" or "bright half" of the Moon). Legend looks are
    those of drawing.py: fills, and lines such as "line-red" for today. Not
    part of check_report yet: each report calls it in its own test.
    """
    for graphic in report.more_graphics:
        if graphic.get("kind") != "scene":
            continue
        for words in drawing_words(graphic):
            plain = MOON_HALVES.sub("", words)
            match = WRONG_COLOURS.search(plain)
            assert not match, (report.report_id, graphic["title"], words)
        for entry in graphic.get("legend", []):
            assert entry["look"] in FILLS + LINES, (graphic["title"], entry)
            assert entry["label"], graphic["title"]


def check_no_age_for_ai(report: Report) -> None:
    """Fails if a section that an AI may rewrite holds an age.

    Ages may only stand in key points, boxes and sections with
    rewrite=False, because nothing that hints at the birth date is sent.
    """
    for item in report.sections:
        if not item["rewrite"]:
            continue
        for text in item["paragraphs"] + item["facts"]:
            match = AGE.search(text)
            assert not match, (report.report_id, item["id"], text)


def make_report(kind, chart, number: int = 0, now=NOW) -> Report:
    """Makes a report in standard wording, with made-up answers if needed."""
    return create_report(
        kind, chart, now, SampleWriter(), details_for(kind, number)
    )
