"""What all paid reports share: how one is described, made, checked and saved.

1. The report's own calculate function works out the facts.
2. Its build_text function turns the facts into sections in standard wording.
   It also gives the key points, the planets to mark and the drawings.
3. If AI writing is on, the AI service rewrites the main sections. It is off
   unless the settings turn it on (see writer.py).
4. Every rewritten section is checked against its draft. One that fails twice
   is delivered in standard wording, so a wrong text is never shown. If the
   service has a problem, the whole report has standard wording.
"""

import json
import logging
import math
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Callable, Protocol

from ..chart import Chart
from ..chart_rules import LIFE_AREAS
from ..planet_rules import start_with_the, with_the
from ..price_offers import price_before_today, price_today
from ..spouse_timing import HORIZON_MONTHS, WINDOW_MONTHS, Month, ordinal
from .checks import count_words, find_problems, tidy_text

log = logging.getLogger(__name__)

# An honest label: the first only when an AI wrote at least one section.
AI_LABEL = "Written with AI from calculated facts"
FIXED_LABEL = "Guidance in standard wording"
# The line under the label says it in a full sentence.
AI_NOTE = (
    "AI-generated guidance: the facts were calculated from your chart, and an "
    "AI service wrote the sentences around them."
)
FIXED_NOTE = (
    "The sentences come from a fixed template, with the facts of your chart "
    "filled in. No AI wrote them."
)

MINIMUM_AGE = 18  # for every paid report, as the terms page says
# From what age a man can marry in India (Prohibition of Child Marriage Act
# 2006, section 2; the Hindu and the Special Marriage Act say the same). A
# woman can from MINIMUM_AGE. Checked on 30 December 2026: a bill of 2021 for
# one age for both never became law.
GROOM_AGE = 21
# The normal prices of a single report, in paise. An offer with a last day can
# lower them for some days: see vama/price_offers.py. On 1 January 2027 the
# owner set one price for every report (see "One price for every report" in
# DECISIONS.md). Each report still names its group, so that the groups can
# differ again. An order keeps the amount it was made with.
REPORT_PRICE = 19900
WORK_PRICE = REPORT_PRICE  # career and money, the dearest topics everywhere
MATCHING_PRICE = REPORT_PRICE  # two charts, bought by families
MAIN_PRICE = REPORT_PRICE  # the big questions people ask most
MIDDLE_PRICE = REPORT_PRICE  # a narrower question
SHORT_PRICE = REPORT_PRICE  # short reports, for a careful first buyer
MINIMUM_WORDS = 5000  # in every new report
MINIMUM_GRAPHICS = 12  # with the birth charts
MINIMUM_PAGES = 30  # of the PDF, with the cover
MOST_REPEATS = 2  # how often one fact line may be shown in a report
MOST_FOCUS = 4  # how many planets are marked in the birth chart

ATTEMPTS = 2
# A buyer is waiting, so no second round starts after this many seconds.
SECOND_ROUND_LIMIT = 120
# The name of the writer in a report without any AI text.
NO_AI = "sample"

SYSTEM_PROMPT = """\
You are the writer of a paid Vedic astrology report for an Indian reader. A \
program has already done all the calculation and written a plain draft. Your \
job is to make the draft pleasant to read. You do not calculate or predict \
anything yourself.

The user message holds the report as JSON. Each section has a heading, a \
draft, the facts the program calculated, words you must keep, and the number \
of words it needs at least. Rewrite every section.

How to write
- Simple, warm English that a Class 10 student can follow. Short sentences. \
Speak to the reader as "you".
- Go through the draft sentence by sentence. Keep every point of it, in the \
same order, and stay close to its length. Do not repeat one section in another.
- Explain any Sanskrit term in a few words the first time it appears.
- Say "may", "tends to" or "is favoured". Where the draft has such a word, \
your sentence needs one too. Never write "will" about the future, and never \
promise anything.
- Describe, do not advise. Never write "you should", "you must" or "you need \
to".
- If the draft says that the support is mild, mixed or unclear, say so just \
as plainly.
- Do not assume anyone's gender, religion, caste, income, looks or family \
background.
- Plain text only: no markdown, no lists and no dashes between parts of a \
sentence. Put a blank line between paragraphs.

Facts
- A program reads the facts of your text from start to end: dates, numbers, \
percentages, houses, planets, signs, yogas, "mahadasha", "antardasha", and \
words such as strong, medium, weak, steady or supportive. They must be exactly \
those of the draft, in exactly the same order. Never add, guess or move one, \
and never leave one out. Name a planet just as often as the draft does, and \
write "it" only where the draft does not name it.
- The list of facts next to the draft is only there to help you understand it. \
Do not take a fact from that list into your text.
- "Rules a house", "sits in a house" and "aspects a house" are three different \
things. Keep the one of the draft.
- Use words such as strong or steady only where the draft has them. If you \
need one for something else, choose another word.
- Do not count things yourself, and do not change a number into another unit.
- Copy dates exactly, such as "June 2030 to November 2030". Never shorten \
them, never name a year without its month, and never write things like "in \
two years" or an age.
- Use the English names of the planets.
- Use the words in "keep" exactly as given.

Never include
- Death, illness, injury, accidents, infertility, divorce or widowhood. Do \
not mention health at all.
- Doshas, curses, bad luck or anything meant to frighten.
- Remedies of any kind: gemstones, pujas, mantras, fasting, donations, \
rituals, or advice to consult or buy anything.
- Promises, such as "guaranteed", "definitely", "surely", "always" or \
"destined".

A program checks each section and throws it away if a fact has moved or if it \
finds any of these words, even in a harmless sentence. So do not write that \
remedies are not needed, or that something is not guaranteed. For the sign \
Karka, write "Karka" or "Karka (Cancer)", and never start a sentence with \
"Cancer".

Return one text for each section id.
"""


class ReportError(Exception):
    """The AI service could not write. The writer raises it.

    create_report catches it and uses the standard wording, so a paid report
    never fails because of the AI.
    """


class Writer(Protocol):
    name: str
    is_sample: bool

    def write(
        self, system: str, brief: dict, note: str | None, schema: dict
    ) -> dict:
        """Gives {section id: text}. note says what to fix on a retry."""


@dataclass(frozen=True)
class ReportType:
    """One paid report, as listed in the registry."""
    id: str
    icon: str  # the name of an icon in _zodiac.svg
    # The plain name that people search for, such as "Marriage Timing Report".
    title: str
    promise: str  # one line for the card
    details: str  # one or two sentences for the order page
    calculated: str  # what the program works out, for the honest label
    # Takes the chart and the time. A report with needs also takes the details.
    calculate: Callable[..., dict]
    build_text: Callable[[dict], dict]
    full_price: int  # paise: one of the prices above, such as MAIN_PRICE
    # Shown on the card, the order page and the report, if there is one.
    method_label: str = ""
    method_note: str = ""
    # The birth charts drawn in the report: "d1", "d9" or "d10". A report about
    # two people also has "partner-d1" and "partner-d9".
    charts: tuple[str, ...] = ("d1",)
    # The length is shown on the sample page only: the cards promise an answer
    # with reasons. A test compares the two numbers with the PDF of the sample.
    pages: int = 0
    graphics: int = 0
    inside: tuple[str, ...] = ()  # what the report answers, in short lines
    # One plain line under the title: what the report answers.
    subtitle: str = ""
    group: str = ""  # one of the GROUPS on the first page
    # What the buyer has to tell us besides the birth details, or "". It then
    # comes as the third argument of calculate:
    # "partner"   {"chart": Chart, "buyer_is": "groom" or "bride"}; this only
    #             says from which side the old tables are counted
    # "occasion"  {"activity": "business", "latitude": 17.4, "longitude": 78.5,
    #             "zone": "Asia/Kolkata", "place": "Hyderabad, India"}
    # "numbers"   {"name": "Asha Verma", "phone": {"total": 45, "last": "07"}
    #             or None, "house": "12-4" or "", "kind": "own" or
    #             "business", "spellings": ["Aasha Rao", ...]}; the phone
    #             number is never kept, only the sum of its digits and the
    #             last two. Answers saved before December 2026 have no "kind"
    #             and no "spellings", so read them with .get().
    needs: str = ""
    # Optional questions, such as ("status",). They never block the payment or
    # the report. The questions are listed in vama_web/extras.py (QUESTIONS).
    # A report with asks takes the details as the third argument of calculate,
    # and they always hold "answers": {question id: value}, with only the
    # questions that were answered. The answers choose fixed wording only:
    # they must never be put into a section with rewrite=True, so they never
    # reach the AI service.
    asks: tuple[str, ...] = ()

    @property
    def price(self) -> int:
        """What it costs today, in paise: full_price, or less in an offer."""
        return price_today(self.id, self.full_price)

    @property
    def price_before(self) -> int:
        """Its lowest price in the 30 days before today's offer, in paise, or
        0 if there is no offer today."""
        return price_before_today(self.id, self.full_price)


@dataclass(frozen=True)
class Report:
    """One finished report, as it is saved and shown."""
    report_id: str
    title: str
    made_in: str  # such as "December 2026"; empty in old reports
    calculated: str
    method_label: str
    method_note: str
    highlight: dict  # "small", "big" and "note": the box at the top
    graphic: dict  # its "kind" says which drawing in _graphics.html is used
    sections: list[dict]
    writer: str
    is_sample: bool  # True for fixed wording, False if an AI wrote it
    # Reports sold before December 2026 do not have the fields below.
    key_points: list[str] = field(default_factory=list)  # 4 to 7 short lines
    # The planets marked in the birth chart: {"planet": "Venus", "why": "..."}
    focus: list[dict] = field(default_factory=list)
    charts: list[str] = field(default_factory=lambda: ["d1"])
    # More drawings, each shown in the section named in its "after".
    more_graphics: list[dict] = field(default_factory=list)
    subtitle: str = ""  # reports have it since Phase 6
    # Titles for some of the charts, by name, such as {"d1": "The bride's
    # birth chart (D1)"}; a chart that is not named keeps its usual title.
    chart_names: dict = field(default_factory=dict)

    def chart_name(self, name: str, usual: str) -> str:
        """Takes a chart name ("d1") and its usual title. Gives the title
        that this report uses for it.
        """
        return self.chart_names.get(name) or usual

    @property
    def label(self) -> str:
        """What the report may honestly be called."""
        if has_ai_text(self.sections):
            return AI_LABEL
        return FIXED_LABEL

    @property
    def label_note(self) -> str:
        """The line under the label. It names the sections no AI wrote."""
        if not has_ai_text(self.sections):
            return FIXED_NOTE
        if not self.standard_headings:
            return AI_NOTE
        headings = "; ".join(self.standard_headings)
        return f"{AI_NOTE} These parts have standard wording: {headings}."

    @property
    def standard_headings(self) -> list[str]:
        """Names the parts that no AI wrote.

        A chapter without any AI text is named as a whole. In the others, each
        section is named.
        """
        headings = []
        for part in self.chapters:
            if part["title"] and not has_ai_text(part["sections"]):
                headings.append(part["title"])
                continue
            for item in part["sections"]:
                if not item["by_ai"]:
                    headings.append(item["heading"])
        return headings

    @property
    def chapters(self) -> list[dict]:
        """The sections in groups: {"number", "title", "sections"}.

        Reports from before Phase 6 have no chapters. Their sections are one
        group without a title.
        """
        groups = []
        for item in self.sections:
            title = item.get("chapter", "")
            if not groups or groups[-1]["title"] != title:
                groups.append({
                    "number": len(groups) + 1, "title": title, "sections": [],
                })
            groups[-1]["sections"].append(item)
        return groups

    @property
    def graphics_count(self) -> int:
        """How many drawings the report has, with the birth charts."""
        count = len(self.more_graphics) + len(self.charts)
        if self.graphic.get("kind"):
            count += 1
        return count

    @property
    def words(self) -> int:
        """The number of words in all sections. Tables are not counted."""
        total = 0
        for item in self.sections:
            total += section_words(item)
        return total

    def to_json(self) -> str:
        """Gives the report as text for the database."""
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def from_json(cls, text: str) -> "Report":
        """Takes text from the database. Gives the report."""
        saved = json.loads(text)
        if "answer" in saved:
            saved = convert_old_report(saved)
        return cls(**saved)


# --- Building sections -----------------------------------------------------

def area(house: int) -> str:
    """Takes a house. Gives the side of life it stands for."""
    return LIFE_AREAS[house]


def sign_name(name: str) -> str:
    """Takes a sign. Gives it in a form that nobody reads as an illness."""
    if name == "Cancer":
        return "Karka (Cancer)"
    return name


def book_area(facts: dict, house: int) -> str:
    """Takes a house. Gives the book's own name for it (topic.areas), such
    as "marriage and partnership", or else the usual one of LIFE_AREAS.
    """
    return facts["topic"].areas.get(house, area(house))


# How a line ends that names a house of the topic which gives no points.
NO_POINTS = "a place without points in this count"


def unscored_place(facts: dict, planet: str) -> str:
    """Takes a planet without points for the topic. If it sits in or rules
    one of the houses that this book reads, gives that place, such as "sits
    in your 6th house of daily work and service". Otherwise gives "".

    The points go to some places only. A planet can have none and still
    stand in a house that has a chapter of its own, and "no link with your
    career houses" would then contradict that chapter.
    """
    about = facts["all_planets"][planet]
    houses = facts["topic"].houses
    verb = "sits in"
    house = about["house"]
    if house not in houses:
        ruled = [ruled for ruled in houses if ruled in about["ruled"]]
        if not ruled:
            return ""
        verb = "rules"
        house = ruled[0]
    return f"{verb} your {ordinal(house)} house of {book_area(facts, house)}"


def no_link_words(facts: dict, planet: str) -> str:
    """Takes a planet without points for the topic. Gives the end of its
    line in a list of facts: its place in a house of the topic, or that it
    has no direct link.
    """
    place = unscored_place(facts, planet)
    if place:
        return f"{place}, {NO_POINTS}"
    return f"has no direct link with your {facts['topic'].name} houses"


def section(
    section_id: str,
    heading: str,
    paragraphs: list[str],
    facts: list[str] | None = None,
    table: dict | None = None,
    keep: list[str] | None = None,
    rewrite: bool = True,
    tag: str = "",
    found: list[str] | None = None,
    when: list[str] | None = None,
    helps: list[str] | None = None,
    cards: list[dict] | None = None,
    own_words: tuple[str, ...] = (),
    proof: str = "",
) -> dict:
    """Builds one section of a report.

    found says what is in the chart, when gives dates, and helps has ideas.
    They stand in boxes of their own, and no AI changes them. The paragraphs
    say what it tends to mean. facts are the calculated facts shown under the
    text as "From your chart". table has "head" and "rows". cards are made with
    card(). keep lists words that a rewritten text must still contain. Set
    rewrite to False for text that no AI should touch. tag is a short note
    shown next to the heading. own_words are words that other reports avoid
    but this section has to explain, such as "dosha".
    proof is
    the title of the facts box if it is not "From your chart", such as "How
    we got this" for numbers that are not taken from the chart.
    """
    return {
        "id": section_id,
        "chapter": "",
        "heading": heading,
        "tag": tag,
        "found": found or [],
        "when": when or [],
        "helps": helps or [],
        "cards": cards or [],
        "own_words": list(own_words),
        "proof": proof,
        "paragraphs": paragraphs,
        "facts": facts or [],
        "table": table,
        "keep": keep or [],
        "rewrite": rewrite,
        "by_ai": False,
    }


def card(
    title: str,
    paragraphs: list[str],
    tag: str = "",
    look: str = "plain",
    lists: list[tuple[str, list[str]]] | None = None,
    planet: str = "",
) -> dict:
    """Builds one card, such as a month or a planet, inside a section.

    look is "good", "steady", "careful" or "plain". lists are short lists with
    a name, such as ("Good for", ["a launch"]). planet is the planet whose
    picture stands in the card, if there is one.
    """
    if look not in ("good", "steady", "careful", "plain"):
        raise ValueError(f"Unknown look: {look}")
    named_lists = []
    for name, items in lists or []:
        if items:
            named_lists.append({"name": name, "items": items})
    return {
        "title": title, "tag": tag, "look": look, "paragraphs": paragraphs,
        "lists": named_lists, "planet": planet,
    }


def chapter(title: str, sections: list[dict]) -> list[dict]:
    """Takes a title and sections. Puts them into that chapter."""
    for item in sections:
        item["chapter"] = title
    return sections


def card_texts(one_card: dict) -> list[str]:
    """Takes a card. Gives all sentences in it, without its title."""
    texts = list(one_card["paragraphs"])
    for named_list in one_card["lists"]:
        texts.extend(named_list["items"])
    return texts


def section_texts(item: dict) -> list[str]:
    """Takes a section. Gives all its sentences, without heading and table.

    Reports from before Phase 6 only have paragraphs and facts.
    """
    texts = []
    for part in ("found", "paragraphs", "when", "helps", "facts"):
        texts.extend(item.get(part, []))
    for one_card in item.get("cards", []):
        texts.extend(card_texts(one_card))
    return texts


def section_words(item: dict) -> int:
    """Takes a section. Gives its words, without the heading and table."""
    total = 0
    for text in section_texts(item):
        total += count_words(text)
    return total


def has_ai_text(sections: list[dict]) -> bool:
    """True if an AI wrote at least one of the sections."""
    for item in sections:
        if item["by_ai"]:
            return True
    return False


def local_month(chart: Chart, moment: datetime) -> Month:
    """Takes a moment. Gives its month at the birth place.

    All reports use this for the dates of a dasha, so that a period begins in
    the same month in each of them and on the free kundli.
    """
    local = moment.astimezone(chart.local_time.tzinfo)
    return Month(local.year, local.month)


def dates_text(first: Month, last: Month) -> str:
    """Takes two months. Gives "May 2027 to June 2028", or one month."""
    if first == last:
        return str(first)
    return f"{first} to {last}"


def join_reasons(reasons: list[str]) -> str:
    """Takes one or two reasons. Gives them as one, without a double "rules".

    "rules your 5th house" and "rules your 2nd house" become "rules your 5th
    house and your 2nd house".
    """
    if len(reasons) == 1:
        return reasons[0]
    first, second = reasons
    verb = first.split()[0]
    if verb != "is" and second.startswith(f"{verb} "):
        second = second[len(verb) + 1:]
    return f"{first} and {second}"


def pick_focus(candidates: list[tuple[str, str]]) -> list[dict]:
    """Chooses the planets that are marked in the birth chart.

    Takes pairs such as ("Venus", "rules your 7th house"), the most important
    one first. A planet that comes twice is shown once, with both reasons.
    Gives at most four planets.
    """
    reasons = {}
    for planet, why in candidates:
        if planet in reasons:
            # Two reasons are enough for a short line.
            if len(reasons[planet]) < 2 and why not in reasons[planet]:
                reasons[planet].append(why)
        elif len(reasons) < MOST_FOCUS:
            reasons[planet] = [why]
    focus = []
    for planet, whys in reasons.items():
        focus.append({"planet": planet, "why": join_reasons(whys)})
    return focus


def drop_repeated_facts(sections: list[dict]) -> None:
    """Keeps a fact or date line the first two times, and removes it after that.

    A planet that plays a part in many sections would otherwise bring the same
    line into each "From your chart" and "When it matters" list.
    """
    times_shown = {}
    for item in sections:
        for part in ("when", "facts"):
            kept = []
            for line in item[part]:
                times_shown[line] = times_shown.get(line, 0) + 1
                if times_shown[line] <= MOST_REPEATS:
                    kept.append(without_lost_also(line, kept))
            item[part] = kept


def without_lost_also(line: str, before: list[str]) -> str:
    """Takes a dated line and the lines kept before it. "Mars also has a
    short period of focus" loses its "also" when no line on Mars stands
    before it: the line on its antardasha was a repeat and went away."""
    name, also, rest = line.partition(" also has a short period of focus")
    if not also:
        return line
    planet = name.removeprefix("The ")
    if any(planet in other for other in before):
        return line
    return f"{name} has a short period of focus{rest}"


def least_share(sections: list[dict]) -> float:
    """Gives how much of each draft the AI must keep, from 0 to 1.

    If every rewritten section keeps this share of its words, the whole report
    still has MINIMUM_WORDS.
    """
    fixed_words = 0
    draft_words = 0
    for item in sections:
        text_words = 0
        for paragraph in item["paragraphs"]:
            text_words += count_words(paragraph)
        if item["rewrite"]:
            draft_words += text_words
            fixed_words += section_words(item) - text_words
        else:
            fixed_words += section_words(item)
    if draft_words == 0:
        return 1
    share = (MINIMUM_WORDS - fixed_words) / draft_words
    return max(0.6, min(1, share))


def build_request(item: dict, share: float) -> dict:
    """Takes a section. Gives what the AI service is told about it.

    These are only the facts that the report calculated. The birth date, time
    and place and the name of the buyer are never in a section.
    """
    draft = "\n\n".join(item["paragraphs"])
    return {
        "heading": item["heading"],
        "draft": draft,
        "facts": item["facts"],
        "keep": item["keep"],
        "at_least_words": math.ceil(count_words(draft) * share),
    }


def answer_schema(section_ids: list[str]) -> dict:
    """Takes section ids. Gives the JSON schema of the wanted answer."""
    properties = {}
    for section_id in section_ids:
        properties[section_id] = {"type": "string"}
    return {
        "type": "object",
        "properties": properties,
        "required": section_ids,
        "additionalProperties": False,
    }


def split_paragraphs(text: str) -> list[str]:
    """Takes a text with blank lines. Gives its paragraphs."""
    paragraphs = []
    for part in text.split("\n\n"):
        cleaned = " ".join(part.split())
        if cleaned:
            paragraphs.append(cleaned)
    return paragraphs


# --- Making a report -------------------------------------------------------

def age_on(born: date, today: date) -> int:
    """Takes a birth date and a day. Gives the age in full years."""
    age = today.year - born.year
    if (today.month, today.day) < (born.month, born.day):
        age -= 1
    return age


def birthday_of(born: date, age: int) -> date:
    """Gives the day on which somebody born then reaches an age. A birthday
    on 29 February is on 1 March in the other years.
    """
    try:
        return born.replace(year=born.year + age)
    except ValueError:
        return date(born.year + age, 3, 1)


MEET_NOT_MARRY = (
    "Read any date before that age as a time to meet and to talk, not to "
    "marry."
)


def marriage_age_lines(born: date, today: date,
                       advice: str = MEET_NOT_MARRY) -> list[str]:
    """Gives one line on the age for a marriage in India, for somebody under
    GROOM_AGE, or nothing. The report does not know who is the groom.
    """
    if age_on(born, today) >= GROOM_AGE:
        return []
    line = (
        f"In India the law lets a man marry from {GROOM_AGE} and a woman "
        f"from {MINIMUM_AGE}. {advice}"
    )
    return [line.strip()]


def rewrite_sections(title: str, sections: list[dict], writer: Writer) -> None:
    """Lets the AI rewrite the sections, and puts the good ones in place.

    The second round only asks for the sections that failed the first time.
    What is still not right after that keeps its standard wording.
    """
    share = least_share(sections)
    waiting = {}
    for item in sections:
        if item["rewrite"]:
            waiting[item["id"]] = item

    note = None
    started = time.monotonic()
    for _ in range(ATTEMPTS):
        if time.monotonic() - started > SECOND_ROUND_LIMIT:
            break
        requests = {}
        for section_id, item in waiting.items():
            requests[section_id] = build_request(item, share)
        answer = writer.write(
            SYSTEM_PROMPT,
            {"report": title, "sections": requests},
            note,
            answer_schema(list(requests)),
        )
        if not isinstance(answer, dict):
            answer = {}

        notes = []
        for section_id, request in requests.items():
            text = tidy_text(answer.get(section_id))
            problems = find_problems(text, request)
            if problems:
                notes.append(f"{section_id}: {'; '.join(problems[:3])}")
                continue
            item = waiting.pop(section_id)
            item["paragraphs"] = split_paragraphs(text)
            item["by_ai"] = True
        if not waiting:
            return
        note = ". ".join(notes)

    log.warning("Report %s: standard wording is used for %s", title, note)


def is_old_enough(chart: Chart, now: datetime) -> bool:
    """Takes a chart and the time. Gives True if that person is 18 or older.

    The birthday begins at midnight at the birth place, not in London.
    """
    today = now.astimezone(chart.local_time.tzinfo).date()
    return age_on(chart.local_time.date(), today) >= MINIMUM_AGE


def details_with_answers(
    kind: ReportType, details: dict | None, answers: dict | None
) -> dict:
    """Takes a report type, its details and the optional answers of an order.

    Gives a new dict for calculate: the details, plus "answers" with only the
    questions this report asks and that were answered. If answers is None,
    they are taken from details["answers"], if there. The caller's dicts are
    not changed.
    """
    given = dict(details or {})
    if answers is None:
        answers = given.get("answers")
    own_answers = {}
    for question in kind.asks:
        if answers and answers.get(question) not in (None, "", [], {}):
            own_answers[question] = answers[question]
    given["answers"] = own_answers
    return given


def create_report(
    kind: ReportType, chart: Chart, now: datetime, writer: Writer,
    details: dict | None = None, answers: dict | None = None,
) -> Report:
    """Takes a report type and a chart. Gives the finished report.

    details are the answers for a report that needs more than a birth chart,
    such as the chart of the other person. answers are the optional answers
    of the order, {question id: value}, given here or as details["answers"];
    the report gets only those it asks for. A problem with the AI service
    never stops it: the sections that are not written by then have standard
    wording.
    """
    if not is_old_enough(chart, now):
        raise ValueError(f"Reports are only for people over {MINIMUM_AGE}")
    if kind.needs and not details:
        raise ValueError(f"Report {kind.id} needs more details")

    if kind.needs or kind.asks:
        facts = kind.calculate(chart, now, details_with_answers(
            kind, details, answers
        ))
    else:
        facts = kind.calculate(chart, now)
    text = kind.build_text(facts)
    sections = text["sections"]
    drop_repeated_facts(sections)

    # A report whose sections all keep their standard wording sends nothing.
    may_rewrite = False
    for item in sections:
        if item["rewrite"]:
            may_rewrite = True
    if not writer.is_sample and may_rewrite:
        try:
            rewrite_sections(kind.title, sections, writer)
        except ReportError as error:
            log.error("Report %s: no AI text: %s", kind.title, error)
        except Exception:
            # The buyer has paid, so not even a mistake in our own AI code may
            # stop the report.
            log.exception("Report %s: the AI step failed", kind.title)

    by_ai = has_ai_text(sections)
    return Report(
        report_id=kind.id,
        title=kind.title,
        made_in=str(local_month(chart, now)),
        calculated=kind.calculated,
        method_label=kind.method_label,
        method_note=kind.method_note,
        highlight=text["highlight"],
        graphic=text["graphic"],
        sections=sections,
        writer=writer.name if by_ai else NO_AI,
        is_sample=not by_ai,
        key_points=text["key_points"],
        focus=text["focus"],
        charts=list(kind.charts),
        more_graphics=text.get("more_graphics", []),
        subtitle=kind.subtitle,
        chart_names=text.get("chart_names", {}),
    )


# --- Reports sold before the registry --------------------------------------

def convert_old_report(saved: dict) -> dict:
    """Takes a spouse report in the first format. Gives the same one in ours."""
    main = saved["main"]
    second = saved["second"]
    answer = saved["answer"]
    main_dates = f"{main['from']} to {main['to']}"
    second_dates = f"{second['from']} to {second['to']}"

    headings = {
        "answer": answer["headline"],
        "why": "Why this period",
        "meeting": "How you may meet",
        "partner": "What your partner may be like",
        "second_window": f"Second window: {second_dates}",
        "until_then": "Until then",
    }
    sections = []
    for section_id, heading in headings.items():
        item = section(section_id, heading, [answer[section_id]])
        item["by_ai"] = not saved["is_sample"]
        sections.append(item)

    return {
        "report_id": "spouse",
        # The title it was delivered with. A delivered report is never renamed.
        "title": "When will you meet your spouse?",
        "made_in": "",
        "calculated": "the time windows, their strength, and the planets, "
                      "houses and dasha periods behind them",
        "method_label": "",
        "method_note": "",
        "highlight": {
            "small": "Most favourable time",
            "big": main_dates,
            "note": SUPPORT_WORDS[main["strength"]],
        },
        "graphic": {
            "kind": "timeline",
            "months": HORIZON_MONTHS,
            "first": saved["first_month"],
            "last": saved["last_month"],
            "spans": [
                {"look": "main", "name": "Best window", "dates": main_dates,
                 "start": main["offset"], "length": WINDOW_MONTHS},
                {"look": "second", "name": "Second window",
                 "dates": second_dates,
                 "start": second["offset"], "length": WINDOW_MONTHS},
            ],
        },
        "sections": sections,
        "writer": saved["writer"],
        "is_sample": saved["is_sample"],
    }


# How a time window's support is described at the top of a report.
SUPPORT_WORDS = {
    "strong": "Strong support in your chart",
    "good": "Good support in your chart",
    "moderate": "Mild support in your chart",
}
