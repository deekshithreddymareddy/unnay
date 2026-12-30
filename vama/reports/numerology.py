"""Paid report: the numbers of a birth date, a name, a phone and a house.

Two traditions stand in this book, and it always says which one is speaking:

1. Numerology. All sums come from vama/numbers.py, which names its sources. The
   words are in topics/numerology.py. It follows one system only, the letter
   values printed in Cheiro's Book of Numbers.
2. Vedic astrology. One chapter, WHEN, reads the 1st, 2nd, 3rd and 10th house
   for the self, speech, messages and the public name: when a name that is
   launched or announced tends to carry further. No number has any part in
   its scores. The other shared chapters (planets, houses, D9) are left out,
   because a numerology buyer did not ask for them.

The name may be the buyer's own or a business or shop name (details["kind"]),
and the buyer may give up to four other spellings to compare
(details["spellings"]). The report never says that a number or a spelling
brings money or luck, never picks a spelling, and never advises anybody to
change a name, a phone or a home.

The typed name, the spellings and the house number are only used in sections
with rewrite=False, so no AI service ever gets them. Of the phone number only
the sum of the digits and the last two digits are known here.
"""

from datetime import date, datetime

from ..chart import Chart
from ..constants import PLANET_NAMES
from ..drawing import Scene, point_at
from ..numbers import (
    FRIENDLY, LESS, LETTERS_OF_VALUE, NEUTRAL, WEEKDAYS, NameNumber,
    WordNumber, birth_number, clean_name, date_numbers, digit_sum,
    full_date_total, helpful_initials, house_digits, match, match_reason,
    match_thing, matching_days, name_number, name_words, next_strongest_days,
    numbers_that, other_spellings, personal_month, personal_year,
    reduce_number, shorter_forms, sum_of_digits,
)
from ..planet_rules import join_words
from ..spouse_timing import Month
from ..topic_timing import link_total, topic_timing
from .base import (
    MIDDLE_PRICE, ReportType, card, chapter, pick_focus, section,
    start_with_the, with_the,
)
from .answers import questions_chapter
from .book import FITS, WHEN, in_paragraphs, when_chapter, year_chapter
from .book_facts import book_facts
from .remedies import reason, remedies_chapter
from .timing_words import (
    CLOSE_MARGIN, age_text, from_to, low_support_line, maha_change_points,
    nearest_stretch, next_year_line, sooner_first, strongest_is_soon,
)
from .topics.numerology import (
    BUSINESS_TONES, BUSINESS_TOPIC, NUMBERS, RULES, TOGETHER, TOPIC,
    business_compound_text, compound_text,
)

ROUND = 9  # years in one round of personal years
# The title over the sums of a section. They come from the name and the date,
# not from the birth chart.
NUMBER_PROOF = "How we got this"
MONTHS_SHOWN = 12
DAYS_SHOWN = 6
MOST_COMPARED = 4  # other spellings the buyer may give (vama_web/extras.py)
# From this month on the present year is nearly over: the next one leads.
LATE_IN_YEAR = 10
DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
             "Saturday", "Sunday")
BUSINESS = "business"  # details["kind"] of a business or shop name

# The chapters of the book. The Vedic one is book.WHEN.
ANSWER = "Your answer"
NUMBERS_CHAPTER = "Your birth and destiny numbers"
NAME_CHAPTER = "Name, phone and house, checked"
COMPARE_CHAPTER = "Compare and check it yourself"
YEARS_CHAPTER = "Personal years and months"
METHOD_CHAPTER = "How we worked this out"


# --- Calculation -----------------------------------------------------------

def phone_check(phone: dict | None, birth: int) -> dict | None:
    """Takes {"total", "last"} of a phone number. Gives its number and match.

    Gives None if the buyer gave no phone number, or only zeros.
    """
    if not phone or not int(phone["total"]):
        return None
    total = int(phone["total"])
    single = reduce_number(total)
    return {
        "total": total, "last": str(phone["last"]), "single": single,
        "match": match_thing(birth, single),
    }


def house_check(house: str, birth: int) -> dict | None:
    """Takes the typed house number. Gives its digits, number and match.

    Gives None if there is nothing to add up. The web form refuses such a
    text, but a paid report must never fail because of it.
    """
    try:
        digits = house_digits(house)
    except ValueError:
        return None
    if not digits:
        return None
    total = sum_of_digits(digits)
    single = reduce_number(total)
    return {
        "text": house, "digits": digits, "total": total,
        "single": single, "match": match_thing(birth, single),
    }


def coming_years(born: date, first: int) -> list[dict]:
    """Takes a birth date and a year. Gives nine personal years from it on."""
    rows = []
    for year in range(first, first + ROUND):
        rows.append({"year": year, "number": personal_year(born, year)})
    return rows


def coming_months(
    born: date, birth: int, name_single: int, today: date
) -> list[dict]:
    """Takes the numbers. Gives twelve months, this one first.

    Each has its personal month and the days that match.
    """
    rows = []
    for offset in range(MONTHS_SHOWN):
        month = Month(today.year, today.month) + offset
        rows.append({
            "month": month,
            "number": personal_month(born, month.year, month.month),
            "days": matching_days(birth, name_single, month.year, month.month),
        })
    return rows


def compared_spellings(
    typed: list[str], name: str, birth: int
) -> list[dict]:
    """Takes the other spellings that the buyer typed. Gives each with its
    numbers: {"name", "number": NameNumber, "match"}.

    The web form checks them before the payment. A spelling that cannot be
    counted, or that is the name itself, is left out here all the same, so
    that a paid report never fails because of it.
    """
    rows = []
    seen = [name.casefold()]
    for text in typed:
        try:
            spelling = clean_name(text)
        except ValueError:
            continue
        if spelling.casefold() in seen:
            continue
        seen.append(spelling.casefold())
        numbers = name_number(name_words(spelling))
        rows.append({
            "name": spelling, "number": numbers,
            "match": match(birth, numbers.single),
        })
    return rows[:MOST_COMPARED]


def calculate(chart: Chart, now: datetime, details: dict) -> dict:
    """Takes a chart, the time and the typed details. Gives all facts.

    details: {"name", "phone": {"total", "last"} or None, "house" or "",
    "kind": "own" or "business", "spellings": [other spellings]}. Orders
    from before kind and spellings were asked have neither.
    Raises ValueError with a clear message if the name cannot be counted. The
    web form checks it before the payment.
    """
    name = clean_name(details["name"])
    in_numbers = name_number(name_words(name))
    born = chart.local_time.date()
    birth = birth_number(born)
    full_total = full_date_total(born)
    today = now.astimezone(chart.local_time.tzinfo).date()
    house_text = " ".join((details.get("house") or "").split())
    business = details.get("kind", "own") == BUSINESS
    return {
        "born": born, "birth": birth, "today": today,
        "full_total": full_total, "full": reduce_number(full_total),
        "name": name, "name_number": in_numbers,
        "name_match": match(birth, in_numbers.single),
        "business": business,
        "compared": compared_spellings(
            details.get("spellings") or [], name, birth
        ),
        "spellings": other_spellings(name, birth, business),
        "forms": shorter_forms(name, birth, business=business),
        "initials": helpful_initials(in_numbers.single, birth),
        "phone": phone_check(details.get("phone"), birth),
        "house_text": house_text, "house": house_check(house_text, birth),
        "years": coming_years(born, today.year),
        "months": coming_months(born, birth, in_numbers.single, today),
        "strong_days": next_strongest_days(
            birth, in_numbers.single, today, DAYS_SHOWN
        ),
        "book": book_facts(
            chart, now, BUSINESS_TOPIC if business else TOPIC,
            topic_timing(chart, now, RULES),
        ),
    }


# --- Small words -----------------------------------------------------------

def list_text(numbers: list | tuple) -> str:
    """Takes [1, 2, 7]. Gives "1, 2 and 7"."""
    words = []
    for number in numbers:
        words.append(str(number))
    return join_words(words)


def a_number(number: int) -> str:
    """Takes a number from 1 to 9. Gives "a 7" or "an 8"."""
    if number == 8:
        return "an 8"
    return f"a {number}"


def plus_text(digits: str) -> str:
    """Takes "221". Gives "2 + 2 + 1"."""
    return " + ".join(digits)


def reduction_text(total: int) -> str:
    """Takes a total. Says how it becomes one digit.

    34 gives "34, then 3 + 4 = 7". A single digit comes back alone.
    """
    text = str(total)
    while total > 9:
        following = digit_sum(total)
        text += f", then {plus_text(str(total))} = {following}"
        total = following
    return text


def gives_text(total: int) -> str:
    """Takes a total. Gives "34, which gives the number 7".

    A total below 10 is the number itself.
    """
    if total < 10:
        return f"{total}, which is one digit already"
    return f"{total}, which gives the number {reduce_number(total)}"


def day_words(day: date) -> str:
    """Takes a day. Gives "Tuesday, 15 December 2026"."""
    return f"{DAY_NAMES[day.weekday()]}, {day.day} {day:%B %Y}"


def weekday_list(number: int) -> str:
    """Takes a number. Gives the names of its weekdays."""
    names = []
    for day in WEEKDAYS[number]:
        names.append(DAY_NAMES[day])
    return join_words(names)


def any_weekday(number: int) -> str:
    """Takes a number. Gives its weekdays as a choice, for the words after
    "fall on a": "Tuesday, Thursday or Friday".
    """
    return " or ".join(weekday_list(number).rsplit(" and ", 1))


def day_place(day: int) -> str:
    """Takes a day of a month. Gives "1st", "21st" or "12th"."""
    if day in (11, 12, 13):
        return f"{day}th"
    endings = {1: "st", 2: "nd", 3: "rd"}
    return f"{day}{endings.get(day % 10, 'th')}"


def or_text(letters: str) -> str:
    """Takes "BKR". Gives "B, K or R"."""
    if len(letters) == 1:
        return letters
    return f"{', '.join(letters[:-1])} or {letters[-1]}"


def born_days(number: int) -> str:
    """Takes a number. Gives the days of a month with it: "3rd, 12th ..."."""
    days = []
    for day in range(1, 32):
        if reduce_number(day) == number:
            days.append(day_place(day))
    return join_words(days)


def typed_words(facts: dict) -> tuple[str, ...]:
    """Gives the words of the typed name and of its other spellings.

    A name such as Pooja or Ruby is also a word that our reports avoid. These
    are handed to section() as words that belong there.
    """
    names = [facts["name"]]
    for spelling in facts["spellings"] + facts["forms"]:
        names.append(spelling.name)
    for row in facts["compared"]:
        names.append(row["name"])
    words = []
    for name in names:
        for word in name_words(name):
            if len(word) > 2 and word not in words:
                words.append(word)
    return tuple(words)


def count_text(count: int) -> str:
    """Takes a count. Gives it as a word up to ten: "four"."""
    words = ("no", "one", "two", "three", "four", "five", "six", "seven",
             "eight", "nine", "ten")
    if 0 <= count < len(words):
        return words[count]
    return str(count)


def name_tone(facts: dict, single: int) -> str:
    """Takes a name number. Gives how a name of it is read: as a person's
    name, or on a signboard for a business name.
    """
    if facts["business"]:
        return BUSINESS_TONES[single]
    return NUMBERS[single].tone


def months_with(facts: dict, number: int) -> list[str]:
    """Takes a number. Gives the coming months with this personal month."""
    names = []
    for row in facts["months"]:
        if row["number"] == number:
            names.append(str(row["month"]))
    return names


# --- Your answer -----------------------------------------------------------

# The three sentences that every reader has to see. The research behind them is
# in DECISIONS.md.
SEPARATE = (
    "Numerology is a separate tradition from Vedic astrology: it uses only the "
    "letters of a name and the numbers of a date, not the planets in your "
    "birth chart."
)
NO_STUDY = (
    "We know of no scientific study that confirms numerology, or that shows "
    "that the number of a name or a birth date shapes what happens in life."
)
KEEP_NAME = (
    "Please read this report for reflection and enjoyment, and keep your name "
    "as it is unless you yourself would like another spelling."
)

ANSWER_BY_MATCH = {
    FRIENDLY: "So the spelling you use already fits by this method, and there "
              "is no reason to change a letter.",
    NEUTRAL: "So the name neither helps nor disturbs by this method. A "
             "closer look at the spelling comes further on, for those who "
             "enjoy the idea.",
    LESS: "That only means that an old table puts the two in different groups. "
          "It says nothing about you or your name as such.",
}
# The same for a business name, which the buyer may still be choosing.
BUSINESS_ANSWER_BY_MATCH = {
    FRIENDLY: "So the spelling you wrote first already fits by this method.",
    NEUTRAL: "So by this method the name neither helps nor disturbs. A "
             "closer look at the spelling comes further on.",
    LESS: "That only means that an old table puts the two in different groups. "
          "It says nothing about you or the business as such.",
}


def friends_text(facts: dict) -> str:
    """Says which numbers go with the birth number, and which less."""
    birth = facts["birth"]
    friendly = numbers_that(birth, FRIENDLY)
    less = numbers_that(birth, LESS)
    if len(friendly) == 9:
        return (
            "It is the easiest number of all: the book says that it gets on "
            "with every other one, and best with its own."
        )
    text = f"The numbers that go well with it are {list_text(friendly)}."
    if not less:
        return f"{text} No number is listed as matching it less."
    verb = "matches" if len(less) == 1 else "match"
    return f"{text} By the same table, {list_text(less)} {verb} it less."


# Said where a birth number 5 makes every result friendly. Cheiro's chapter
# on the number 5 (page 49) adds that a 5 gets on best with its own number:
# the one difference the book makes between friendly numbers (DECISIONS.md,
# "Birth number 5").
FIVE = 5
FIVE_NOTE = (
    "For a 5 every number is friendly, because the book says 5 goes with all "
    "numbers. The one preference it states is that a 5 gets on best with its "
    "own number, 5."
)
# The cell of the column "For your 5" for a spelling or a number that gives
# 5 itself.
OWN_NUMBER = "friendly, own number"


def group_cell(birth: int, single: int, result: str) -> str:
    """Takes a birth number, the single digit of a spelling or a number and
    its group. Gives the cell for a column "For your 5": the group, or for a
    5 that meets its own number, "friendly, own number".
    """
    if birth == FIVE and single == FIVE:
        return OWN_NUMBER
    return result


def gives_groups(rows: list[dict]) -> str:
    """Takes rows of spellings ({"name", "number", "note"}). Gives them by
    number, in the order they come: "Sri Sai and Sree Sai give 9, and Sai
    gives 5".
    """
    by_number = {}
    for row in rows:
        by_number.setdefault(row["number"].single, []).append(
            compare_cell(row)
        )
    parts = []
    for single, names in by_number.items():
        verb = "gives" if len(names) == 1 else "give"
        parts.append(f"{join_words(names)} {verb} {single}")
    return join_words(parts)


def level_text(facts: dict) -> str:
    """Gives what still tells spellings apart when the birth number leaves
    them level: the double-number titles and, unless it is a 5 too, the
    destiny number (a later Indian practice).
    """
    if facts["full"] == FIVE:
        return (
            "your destiny number is a 5 as well, so the double-number titles "
            "are the only difference."
        )
    return (
        "the double-number titles and, by later Indian practice, your destiny "
        f"number {facts['full']} are the only differences."
    )


def five_note(facts: dict) -> str:
    """Gives the note for birth number 5 on the spellings of the comparison.

    Every number is friendly for a 5, so the one thing the book adds is its
    preference for the own number: the spellings that give 5 are named, and
    the others with their numbers. When all or none of them give 5, they
    stand level, and the note says what still tells them apart.
    """
    rows = compare_rows(facts)
    own = []
    others = []
    for row in rows:
        if row["number"].single == FIVE:
            own.append(row)
        else:
            others.append(row)
    if len(rows) == 1:
        name = rows[0]["name"]
        if own:
            return f"{FIVE_NOTE} {name} gives 5 itself."
        return (
            f"{FIVE_NOTE} {name} gives {rows[0]['number'].single}, which is "
            "friendly as well; the difference is small."
        )
    if not own:
        return (
            f"{FIVE_NOTE} Not one spelling in the comparison gives 5, so by "
            f"your birth number they stand level; {level_text(facts)}"
        )
    if not others:
        return (
            f"{FIVE_NOTE} Every spelling in the comparison gives 5, so by "
            f"your birth number they stand level; {level_text(facts)}"
        )
    return (
        f"{FIVE_NOTE} Of the spellings in the comparison, {gives_groups(own)}, "
        f"your own number; {gives_groups(others)}. All of them are friendly, "
        "so this is a small difference, and the only one your birth number "
        "makes."
    )


def name_line(facts: dict) -> str:
    """Gives the sentence on the number of the typed name, for a person's
    own name or for a business name.
    """
    single = facts["name_number"].single
    result = facts["name_match"]
    if facts["business"]:
        return (
            f"The business name {facts['name']} gives the number {single}. "
            f"Read against your own birth number, {facts['birth']}, this is "
            f"a {result} number. {BUSINESS_ANSWER_BY_MATCH[result]}"
        )
    return (
        f"Your name, {facts['name']}, gives the number {single}. For "
        f"{a_number(facts['birth'])} this is a {result} number. "
        f"{ANSWER_BY_MATCH[result]}"
    )


def groups_text(rows: list[dict]) -> str:
    """Takes compared spellings ({"name", "match"}). Gives them by group:
    "Sree Sai and Shri Sai are in your friendly group; Sri Sai is neutral."
    """
    parts = []
    for result in (FRIENDLY, NEUTRAL, LESS):
        names = []
        for row in rows:
            if row["match"] == result:
                names.append(row["name"])
        if not names:
            continue
        verb = "is" if len(names) == 1 else "are"
        if result == FRIENDLY:
            parts.append(f"{join_words(names)} {verb} in your friendly group")
        else:
            parts.append(f"{join_words(names)} {verb} {result}")
    return "; ".join(parts)


def compared_line(facts: dict) -> str:
    """Gives the answer's line on the spellings the buyer gave, or ""."""
    rows = facts["compared"]
    if not rows:
        return ""
    return f"Of the spellings you gave, {groups_text(rows)}."


def answer_section(facts: dict) -> dict:
    """Gives the first section: the numbers and what they say about the name."""
    birth = facts["birth"]
    single = facts["name_number"].single
    year = facts["years"][0]
    number = NUMBERS[birth]
    compared = compared_line(facts)
    more = [compared] if compared else []
    if birth == FIVE:
        more.append(five_note(facts))
    # The verdict on the name the buyer uses stands first. What is said of
    # the other spellings, and then where the table is, begin paragraphs of
    # their own when one would be too long (120 words and more for a birth
    # number 5).
    name_paragraphs = in_paragraphs(name_line(facts), " ".join(more))
    if more:
        name_paragraphs[-1:] = in_paragraphs(
            name_paragraphs[-1],
            f"The table in the chapter {COMPARE_CHAPTER} shows every sum; it "
            "does not choose a spelling for you.",
        )
    return section(
        "answer", "The short answer",
        [
            f"Your main number is {birth}. It comes from the day on which you "
            f"were born, it is linked with {with_the(number.planet)}, and it "
            f"stays the same all your life. {friends_text(facts)}",
            *name_paragraphs,
            f"Your destiny number, from the full date, is {facts['full']}. It "
            "adds a second colour to the picture and is read as a direction.",
            "Do such numbers have power or bring luck? We make no such claim. "
            f"In this tradition they describe a style. {NO_STUDY}",
        ],
        facts=[
            f"Birth day: {reduction_text(facts['born'].day)}",
            f"All digits of the birth date: "
            f"{reduction_text(facts['full_total'])}",
            f"Letters of the name: "
            f"{reduction_text(facts['name_number'].total)}",
        ],
        rewrite=False,
        proof=NUMBER_PROOF,
        found=[
            f"Birth number {birth}, destiny number {facts['full']}, name "
            f"number {single}.",
        ],
        when=[
            f"{year['year']} is a personal year {year['number']} for you, "
            f"until 31 December {year['year']}.",
            f"Your next matching date is {day_words(facts['strong_days'][0])}.",
        ],
        helps=[
            "Read the description of your main number first, and keep only "
            "what you recognise.",
        ],
        own_words=typed_words(facts),
    )


def check_rows(facts: dict) -> list[dict]:
    """Gives what was compared with the birth number: {"name", "total" ...}."""
    in_numbers = facts["name_number"]
    rows = [{
        "name": "Business name" if facts["business"] else "Name",
        "total": in_numbers.total, "single": in_numbers.single,
        "match": facts["name_match"],
    }]
    if facts["phone"]:
        rows.append({
            "name": f"Phone ending in {facts['phone']['last']}",
            "total": facts["phone"]["total"],
            "single": facts["phone"]["single"],
            "match": facts["phone"]["match"],
        })
    if facts["house"]:
        rows.append({
            "name": "House", "total": facts["house"]["total"],
            "single": facts["house"]["single"],
            "match": facts["house"]["match"],
        })
    rows.append({
        "name": "Destiny number", "total": facts["full_total"],
        "single": facts["full"], "match": match(facts["birth"], facts["full"]),
    })
    return rows


def missing_text(facts: dict) -> str:
    """Says what the buyer left out, or "" if everything was given."""
    missing = []
    if not facts["phone"]:
        missing.append("phone number")
    if not facts["house"]:
        missing.append("house number")
    if not missing:
        return ""
    return (
        f"You gave no {' and no '.join(missing)}, so that part shows you how "
        "to do the sum yourself."
    )


def checks_section(facts: dict) -> dict:
    """Gives the section that compares name, phone and house."""
    birth = facts["birth"]
    rows = []
    friendly = []
    for row in check_rows(facts):
        rows.append([
            row["name"], str(row["total"]), str(row["single"]),
            group_cell(birth, row["single"], row["match"]),
        ])
        if row["match"] == FRIENDLY:
            friendly.append(f"your {row['name'].lower()}")
    count = count_text(len(rows))
    found = (
        f"Not one of these {count} is in your friendly group. That is "
        "common, "
        "and by this book it is a description, not a problem."
    )
    if len(rows) == 2:
        found = (
            "Neither of these two is in your friendly group. That is common, "
            "and by this book it is a description, not a problem."
        )
    if friendly:
        found = f"Friendly to your {birth}: {join_words(friendly)}."
    paragraphs = [
        "Each thing that has letters or digits can be added up until one digit "
        "is left. That digit is then compared with your birth number.",
        "Friendly means that the book puts the two together. Neutral means "
        "that it says nothing clear about the pair. Less matching means that "
        "it keeps them apart. No result here is bad, and none calls for "
        "action.",
    ]
    missing = missing_text(facts)
    if missing:
        paragraphs.append(missing)
    return section(
        "checks", "Name, phone and house at a glance", paragraphs,
        table={
            "head": ["What", "Adds up to", "Number", f"For your {birth}"],
            "rows": rows,
        },
        rewrite=False, found=[found],
    )


def traditions_section() -> dict:
    """Says which chapters are numerology and which are Vedic astrology."""
    return section(
        "traditions", "Two traditions, kept apart",
        [
            SEPARATE,
            "Your report holds both, because the question of when belongs to "
            "the birth chart. The two are never mixed. No number changes a "
            "date in the Vedic chapter, and no planet position changes a "
            "number.",
            KEEP_NAME,
            "Four chapters about numbers come first. One chapter, "
            f"{WHEN}, comes from your birth chart: when a name that you "
            "launch or announce tends to carry further, month by month. The "
            "planets, houses and D9 chapters of our astrology books are left "
            "out, because they are not what you asked about.",
        ],
        table={
            "head": ["Part of this book", "Tradition"],
            "rows": [
                [NUMBERS_CHAPTER, "Numerology"],
                [NAME_CHAPTER, "Numerology"],
                [COMPARE_CHAPTER, "Numerology"],
                [YEARS_CHAPTER, "Numerology"],
                [WHEN, "Vedic astrology"],
                [FITS, "Numerology"],
                [METHOD_CHAPTER, "Both, each in its own part"],
            ],
        },
        rewrite=False,
    )


# --- Birth and destiny numbers ---------------------------------------------

def birth_section(facts: dict) -> dict:
    """Shows how the birth number is found. It names the birth day."""
    day = facts["born"].day
    birth = facts["birth"]
    number = NUMBERS[birth]
    paragraphs = [
        f"You were born on the {day_place(day)} of a month. Cheiro, the pen "
        "name of Count Louis Hamon, calls the number of this day the most "
        "important one, because nobody can change it. In India it is often "
        "called mulank or the psychic number.",
    ]
    compound = compound_text(day)
    if compound:
        picture = ""
        if compound.picture:
            picture = f" The old picture for it is {compound.picture}."
        paragraphs.append(
            f"Behind the {birth} stands the double number {day}. Its title, "
            f"after Cheiro and in our own words: {compound.title}. "
            f"{compound.text}{picture}"
        )
    else:
        paragraphs.append(
            f"The {day_place(day)} is a single number already. Nothing has to "
            f"be added, so {birth} stands alone, without a double number "
            "behind it."
        )
    others = []
    for other in range(1, 32):
        if reduce_number(other) == birth and other != day:
            others.append(day_place(other))
    days = facts["strong_days"]
    return section(
        "birth", f"Your birth number: {birth}", paragraphs,
        facts=[
            f"Other days with the number {birth}: {join_words(others)}",
            f"Number {birth}: {number.planet} in Indian numerology",
            f"Cheiro's Book of Numbers, pages {number.pages}",
        ],
        rewrite=False,
        proof=NUMBER_PROOF,
        found=[f"The day of your birth gives the number {birth}."],
        when=[
            f"More dates with your numbers: {day_words(days[1])}, and "
            f"{day_words(days[2])}.",
        ],
    )


def birth_meaning_section(facts: dict) -> dict:
    """Says what the birth number is said to mean. An AI may rewrite it."""
    birth = facts["birth"]
    number = NUMBERS[birth]
    return section(
        "birth-meaning", f"What {a_number(birth)} is said to be like",
        [number.book, number.day, number.edge],
        found=[f"In three words: {number.words}."],
        helps=list(number.helps),
    )


def date_section(facts: dict) -> dict:
    """Shows how the number of the full date is found."""
    born = facts["born"]
    digits = f"{born.day}{born.month}{born.year}"
    this_year = facts["years"][0]
    next_year = facts["years"][1]
    return section(
        "date", f"Your destiny number: {facts['full']}",
        [
            "The second number uses the whole date: the day, the month and the "
            "year, digit by digit. In India it is called bhagyank or the "
            "destiny number.",
            "This sum is later practice. Cheiro himself preferred to keep the "
            "day, the month and the year apart. We show it because it is "
            "widely used in India, and we give it less weight than the birth "
            "number.",
        ],
        facts=[
            f"{plus_text(digits)} = {reduction_text(facts['full_total'])}",
        ],
        rewrite=False,
        proof=NUMBER_PROOF,
        found=[
            "All digits of your birth date add up to "
            f"{gives_text(facts['full_total'])}.",
        ],
        when=[
            f"The same date sets your personal years. On 1 January "
            f"{next_year['year']} yours changes from {this_year['number']} to "
            f"{next_year['number']}.",
        ],
    )


def date_meaning_section(facts: dict) -> dict:
    """Says what the destiny number is said to mean. An AI may rewrite it."""
    number = NUMBERS[facts["full"]]
    return section(
        "date-meaning", f"The direction of {a_number(facts['full'])}",
        [
            number.path,
            "The word destiny sounds larger than it is meant here. A direction "
            "is something you can walk in, leave and find again. It sets no "
            "result.",
        ],
        found=[f"Its three words are: {number.words}."],
    )


def together_section(facts: dict) -> dict:
    """Compares the birth and the destiny number. An AI may rewrite it."""
    birth = facts["birth"]
    full = facts["full"]
    if birth == full:
        return section(
            "together", "One number, twice",
            [
                TOGETHER["same"],
                f"All of you, then, wants {NUMBERS[birth].wish}. It can be a "
                "relief to know this, and a good reason to leave room for "
                "people who want something else.",
            ],
            found=[f"Your birth and destiny numbers are both {birth}."],
            helps=["Ask a friend of another number how they would decide."],
        )
    result = match(birth, full)
    key = {FRIENDLY: "friendly", NEUTRAL: "neutral", LESS: "less"}[result]
    return section(
        "together", f"{birth} and {full} side by side",
        [
            f"One side of you wants {NUMBERS[birth].wish}. The other may want "
            f"{NUMBERS[full].wish}.",
            TOGETHER[key],
            "When you are tired, the birth number usually speaks first. The "
            "destiny number tends to be heard in larger decisions.",
        ],
        found=[f"Seen from your {birth}, {full} is {result}."],
        helps=[
            "Before a large decision, write one line for each of the two "
            "wishes. Often there is a third line that serves both.",
        ],
    )


def nine_section() -> dict:
    """Gives all nine numbers in a table, for looking them up."""
    rows = []
    for number, texts in NUMBERS.items():
        rows.append([str(number), texts.planet, texts.words])
    return section(
        "nine", "The nine numbers",
        [
            "Use this table to look up any other number in this book. Every "
            "sum ends with one of these nine. There is no zero, and 11 and 22 "
            "are added up like all others.",
            "The planets are those of Indian numerology. Cheiro gives the "
            "numbers 4 and 7 to Uranus and Neptune, where Indian books name "
            "Rahu and Ketu. They are only labels here and have nothing to do "
            "with where these planets stand in your birth chart.",
        ],
        table={"head": ["Number", "Planet", "Three words"], "rows": rows},
        rewrite=False,
    )


# --- Name, phone and house -------------------------------------------------

def word_sum(word: WordNumber) -> str:
    """Takes a word. Gives its letters as a sum: "2 + 1 + 6 + 1"."""
    values = []
    for letter in word.word:
        values.append(str(letter_value(letter)))
    return " + ".join(values)


def letter_value(letter: str) -> int:
    """Takes a capital letter. Gives its value in the table."""
    for value, letters in LETTERS_OF_VALUE.items():
        if letter in letters:
            return value
    raise ValueError(f"Not a letter of the table: {letter}")


def name_section(facts: dict) -> dict:
    """Shows how the name becomes a number, and what the number means."""
    in_numbers = facts["name_number"]
    words = in_numbers.words
    rows = []
    for word in words:
        rows.append([word.word, word_sum(word), str(word.total),
                     str(word.single)])
    paragraphs = [
        "Each letter has a value from 1 to 8 in this system. No letter has the "
        "9. The table is called Chaldean, and we use it as Cheiro printed it. "
        "He counts the name that is used most, not the longest one.",
    ]
    if len(words) > 1:
        singles = []
        for word in words:
            singles.append(str(word.single))
        paragraphs.append(
            f"Each word is brought down to one digit first, and then the words "
            f"are added: {' + '.join(singles)} = "
            f"{reduction_text(in_numbers.total)}. Some websites add all "
            "letters at once. They may show another double number, but the "
            "last digit is always the same."
        )
    else:
        paragraphs.append(
            f"Your name has one word, so its letters are simply added: "
            f"{reduction_text(in_numbers.total)}."
        )
    paragraphs.append(name_tone(facts, in_numbers.single))
    paragraphs.extend(name_compound(facts))
    return section(
        "name", f"Your name number: {in_numbers.single}", paragraphs,
        facts=[
            "Letter values: Cheiro's Book of Numbers, page 70",
            "Adding word by word: pages 71, 72, 86 and 87",
        ],
        table={
            "head": ["Word", "Letters", "Sum", "Number"], "rows": rows,
        },
        rewrite=False,
        proof=NUMBER_PROOF,
        found=[
            f"{facts['name']} adds up to {gives_text(in_numbers.total)}.",
        ],
        when=[
            f"Months that carry the number of your name, by the modern method "
            f"of personal months: "
            f"{join_words(months_with(facts, in_numbers.single))}.",
        ],
        helps=[
            "Say your name aloud once, slowly. How you say it reaches people "
            "long before any sum does.",
        ],
        own_words=typed_words(facts),
    )


def name_compound_text(facts: dict, total: int):
    """Takes the total of the name or of one of its words. Gives the meaning
    of its double number as a CompoundText, in business words for a business
    name, or None.
    """
    if facts["business"]:
        return business_compound_text(total)
    return compound_text(total)


def name_compound(facts: dict) -> list[str]:
    """Gives the paragraphs on the double number of the whole name."""
    total = facts["name_number"].total
    compound = name_compound_text(facts, total)
    if compound is None and total > 9:
        return [
            f"The book explains double numbers only up to 52. Yours is "
            f"{total}, so only the single digit is read."
        ]
    if compound is None:
        return [
            f"The sum {total} is a single digit already, so there is no double "
            "number to read behind it."
        ]
    day_compound = compound_text(facts["born"].day)
    if day_compound and compound.title == day_compound.title:
        return [
            f"The double number of your name, {total}, has the same meaning as "
            f"the day of your birth: {compound.title}. In this tradition such "
            "an echo is seen as a good fit."
        ]
    return [
        f"The double number of your name is {total}. Its title, after Cheiro "
        f"and in our own words: {compound.title}. {compound.text}"
    ]


def words_section(facts: dict) -> dict | None:
    """Gives one card for each word of the name, or None for a single word."""
    in_numbers = facts["name_number"]
    if len(in_numbers.words) == 1:
        return None
    told = {in_numbers.single: "the whole name"}
    texts_used = [compound_text(facts["born"].day),
                  name_compound_text(facts, in_numbers.total)]
    seen = []
    cards = []
    for word in in_numbers.words:
        if word.word in seen:
            continue
        seen.append(word.word)
        paragraphs = []
        if word.single in told:
            paragraphs.append(
                f"{word.word} has the same number as {told[word.single]}, so "
                "it carries the same tone."
            )
        else:
            told[word.single] = word.word
            tone = name_tone(facts, word.single)
            paragraphs.append(tone.replace("A name with", "A word with"))
        if len(word.word) == 1:
            paragraphs.append(
                f"The initial {word.word} counts like a word of its own."
            )
        compound = name_compound_text(facts, word.total)
        if compound and compound not in texts_used:
            texts_used.append(compound)
            paragraphs.append(
                f"Double number {word.total}, {compound.title.lower()}. "
                f"{compound.text}"
            )
        cards.append(card(
            word.word, paragraphs, tag=f"number {word.single}",
            planet=NUMBERS[word.single].planet,
        ))
    # The first full word. A name can also have nothing but initials.
    first = in_numbers.words[0]
    for word in reversed(in_numbers.words):
        if len(word.word) > 1:
            first = word
    if facts["business"]:
        if first.single == in_numbers.single:
            meeting = (
                f"Customers who only see {first.word} on the board meet the "
                "same number as those who read the full name on a letterhead."
            )
        else:
            meeting = (
                f"Customers who only see {first.word} on the board meet the "
                f"number {first.single}; the full name on a letterhead "
                f"carries the {in_numbers.single}."
            )
    elif first.single == in_numbers.single:
        meeting = (
            f"People who only call you {first.word} meet the same number as "
            "those who read your full name."
        )
    else:
        meeting = (
            f"People who only call you {first.word} meet the number "
            f"{first.single}, while a letter with your full name carries the "
            f"{in_numbers.single}."
        )
    return section(
        "words", "What each word adds",
        [f"Cheiro looks at the single words too. {meeting}"],
        rewrite=False, cards=cards,
        found=[
            f"{first.word} alone adds up to {gives_text(first.total)}.",
        ],
        own_words=typed_words(facts),
    )


CAREFUL_WITH_PAPERS = (
    "This page is no suggestion to change your name on any paper. Two "
    "spellings can cause trouble with ID, bank and exam records. People who "
    "enjoy the idea often use another spelling only in a signature or a "
    "profile."
)
# The same for a business or shop name.
CAREFUL_WITH_BUSINESS_PAPERS = (
    "Nothing here asks you to pick one spelling over another; choose the one "
    "that is easiest to say and find. If you use a new spelling, use it the "
    "same way on the board, the bank account and the registration, so people "
    "can find you."
)
SPELLING_OPENING = {
    FRIENDLY: "Your name already matches. There is no reason to change it.",
    NEUTRAL: "Your name is neutral, which is a quiet and perfectly good "
             "result. Many people stop here.",
    LESS: "Your name is listed as less matching. That is a remark about two "
          "digits in one book. Other schools use other tables and would give "
          "other answers.",
}
COUNT_WORDS = {1: "one", 2: "two", 3: "three"}


def spelling_count_text(facts: dict) -> str:
    """Says honestly how many natural spellings were found."""
    spellings = facts["spellings"]
    if len(spellings) == 3:
        text = (
            "We looked for spellings that sound the same and give a friendly "
            "number. The table shows three of them."
        )
    elif spellings:
        spelling_word = "spellings exist"
        if len(spellings) == 1:
            spelling_word = "spelling exists"
        text = (
            "We looked for three spellings that sound the same and give a "
            f"friendly number. By our rules only {COUNT_WORDS[len(spellings)]} "
            f"natural {spelling_word} for this name, and we did not invent "
            "more."
        )
    else:
        text = (
            "We looked for three spellings that sound the same and give a "
            "friendly number. For this name our rules find none that look "
            "natural, so we show none. That is common: many names have none, "
            "and a spelling that looks like a typing error would help nobody."
        )
    if facts["name_match"] == FRIENDLY and spellings:
        text += " As the name matches already, this is only for curiosity."
    return text


def more_ideas(facts: dict) -> list[str]:
    """Gives ideas without any new spelling, if fewer than three were found."""
    if len(facts["spellings"]) == 3 or facts["name_match"] == FRIENDLY:
        return []
    paragraphs = []
    if facts["forms"]:
        forms = []
        for form in facts["forms"]:
            forms.append(f"{form.name} ({form.single})")
        paragraphs.append(
            "A shorter form that you may be using already gives a "
            f"friendly number, without any new letter: {join_words(forms)}."
        )
    initials = []
    for single, letters in facts["initials"][:3]:
        initials.append(f"{or_text(letters)} would lead to {single}")
    if facts["business"]:
        paragraphs.append(
            "Cheiro's own example adds an initial, as in John C. Smith. For a "
            "firm this only makes sense if the initial stands for something "
            "real, such as a founder or a town. Added to the name, "
            f"{'; '.join(initials)}."
        )
        return paragraphs
    paragraphs.append(
        "Cheiro's own example adds an initial, as in John C. Smith. This only "
        "makes sense if one of your own names, or the name of a parent or "
        "village, begins with such a letter. Added to your name, "
        f"{'; '.join(initials)}."
    )
    return paragraphs


def spelling_opening(facts: dict) -> str:
    """Gives the first sentence of the spelling check, for a person's name
    or a business name.
    """
    text = SPELLING_OPENING[facts["name_match"]]
    if facts["business"]:
        text = text.replace("Your name", "The business name")
    return text


def spelling_section(facts: dict) -> dict:
    """Checks the spelling and shows up to three others."""
    birth = facts["birth"]
    single = facts["name_number"].single
    paragraphs = [
        spelling_opening(facts), spelling_count_text(facts),
        *more_ideas(facts),
    ]
    if birth == 8 and single == 8:
        paragraphs.append(
            "Cheiro also says that a name with this same number can stay as it "
            "is."
        )
    if facts["business"]:
        paragraphs.append(CAREFUL_WITH_BUSINESS_PAPERS)
        helps = (
            "Use the name the same way on the board, the bills and online. "
            "That helps customers to find you, whatever the digits say."
        )
    else:
        paragraphs.append(CAREFUL_WITH_PAPERS)
        helps = (
            "Write your name in the same way everywhere. That helps people to "
            "find you, whatever the digits say."
        )

    table = None
    if facts["spellings"]:
        helps = (
            "Read another spelling aloud. If it does not sound like the name, "
            "leave it."
        )
        rows = [[facts["name"], "as you write it",
                 str(facts["name_number"].total), str(single),
                 group_cell(birth, single, facts["name_match"])]]
        for spelling in facts["spellings"]:
            rows.append([
                spelling.name, join_words(list(spelling.changes)),
                str(spelling.total), str(spelling.single),
                group_cell(birth, spelling.single, FRIENDLY),
            ])
        table = {
            "head": ["Spelling", "Change", "Sum", "Number",
                     f"For your {birth}"],
            "rows": rows,
        }
        if facts["compared"]:
            paragraphs.append(
                "The table under Your spellings side by side, in the chapter "
                f"{COMPARE_CHAPTER}, puts these next to the spellings you "
                "gave, with every sum."
            )
    return section(
        "spelling", "A check of your spelling", paragraphs,
        facts=[
            f"Name number {single} seen from birth number {birth}: "
            f"{facts['name_match']} ({match_reason(birth, single)})",
            "Changing i to y, v to w or i to ee never changes the number",
        ],
        table=table, rewrite=False,
        proof=NUMBER_PROOF,
        found=[
            f"For {a_number(birth)}, "
            f"{'the' if facts['business'] else 'your'} name number {single} "
            f"is {facts['name_match']}.",
        ],
        helps=[helps],
        own_words=typed_words(facts),
    )


# --- Compare and check it yourself ------------------------------------------

def double_title(total: int) -> str:
    """Takes the total of a name. Gives the title of its double number for
    a table cell, or says why there is none.
    """
    if total < 10:
        return "none, one digit"
    compound = compound_text(total)
    if compound is None:
        return "not in the book (above 52)"
    return compound.title


def sum_line(name: str, numbers: NameNumber) -> str:
    """Takes a spelling and its numbers. Gives every step of its sum:
    "Sri Sai: SRI 6, SAI 5; 6 + 5 = 11, then 1 + 1 = 2".
    """
    words = numbers.words
    if len(words) == 1:
        return f"{name}: {reduction_text(numbers.total)}"
    parts = []
    singles = []
    for word in words:
        parts.append(f"{word.word} {reduction_text(word.total)}")
        singles.append(str(word.single))
    return (
        f"{name}: {', '.join(parts)}; {' + '.join(singles)} = "
        f"{reduction_text(numbers.total)}"
    )


def words_cell(numbers: NameNumber) -> str:
    """Takes the numbers of a spelling. Gives the digits of its words:
    "6 + 5 + 7", or "one word" for a name of one word.
    """
    if len(numbers.words) == 1:
        return "one word"
    singles = []
    for word in numbers.words:
        singles.append(str(word.single))
    return " + ".join(singles)


SEARCH_NOTE = "found by our search"
FORM_NOTE = "shorter form"


def compare_rows(facts: dict) -> list[dict]:
    """Gives the spellings of the comparison: the name as written, the
    spellings the buyer gave, and the natural spellings that our search
    found and that the buyer did not type, so that all of them stand in one
    table. Without typed spellings, the shorter forms of the name come
    after, matching or not. Each is {"name", "number", "match", "note"}.
    """
    rows = [{
        "name": facts["name"], "number": facts["name_number"],
        "match": facts["name_match"], "note": "as you write it now",
    }]
    for row in facts["compared"]:
        rows.append({**row, "note": "your spelling"})
    found = list(facts["spellings"])
    if not facts["compared"]:
        found += shorter_forms(
            facts["name"], facts["birth"], every=True,
            business=facts["business"],
        )
    seen = [row["name"].casefold() for row in rows]
    for spelling in found:
        if spelling.name.casefold() in seen:
            continue
        seen.append(spelling.name.casefold())
        numbers = name_number(name_words(spelling.name))
        note = FORM_NOTE
        if spelling.changes:
            note = SEARCH_NOTE
        rows.append({
            "name": spelling.name, "number": numbers,
            "match": match(facts["birth"], numbers.single), "note": note,
        })
    if facts["compared"]:
        return rows
    return rows[:MOST_COMPARED + 1]


def compare_cell(row: dict) -> str:
    """Takes a row of the comparison. Gives its first cell: the spelling,
    and for one that the buyer did not type, where it comes from.
    """
    if row["note"] in (SEARCH_NOTE, FORM_NOTE):
        return f"{row['name']} ({row['note']})"
    return row["name"]


def destiny_head(facts: dict) -> str:
    """Gives the head of the destiny number column: "For destiny 6"."""
    return f"For destiny {facts['full']}"


# Days between today and a date on which a chosen spelling may first be
# written, so that there is time to get ready.
PREPARE_DAYS = 14


def first_day_after(facts: dict, days: int) -> date:
    """Gives the first of the next strongest dates that is at least this
    many days away, or the last of them if none is.
    """
    for day in facts["strong_days"]:
        if (day - facts["today"]).days >= days:
            return day
    return facts["strong_days"][-1]


def destiny_text(facts: dict, rows: list[dict]) -> str:
    """Gives the found line on the destiny number column: "Against your
    destiny number 6, a later Indian practice, ...".
    """
    full = facts["full"]
    by_destiny = []
    for row in rows:
        by_destiny.append({
            "name": row["name"], "match": match(full, row["number"].single),
        })
    groups = {row["match"] for row in by_destiny}
    start = f"Against your destiny number {full}, a later Indian practice"
    if len(groups) == 1:
        group = groups.pop()
        if group == FRIENDLY:
            group = "in your friendly group"
        return f"{start}, every spelling in the table is {group}."
    return f"{start}: {groups_text(by_destiny)}."


def compare_section(facts: dict) -> dict:
    """Puts the name and the other spellings side by side, with every sum.

    It names the group of each spelling and never picks one.
    """
    birth = facts["birth"]
    full = facts["full"]
    rows = compare_rows(facts)
    table_rows = []
    proof = []
    for row in rows:
        numbers = row["number"]
        table_rows.append([
            compare_cell(row), words_cell(numbers), str(numbers.total),
            str(numbers.single),
            group_cell(birth, numbers.single, row["match"]),
            match(full, numbers.single), double_title(numbers.total),
        ])
        proof.append(sum_line(row["name"], numbers))
    given = facts["compared"]
    if given:
        spelling_word = "spelling" if len(given) == 1 else "spellings"
        paragraphs = [
            f"You gave {count_text(len(given))} other {spelling_word} to "
            "compare. Each is added word by word, in exactly the same way as "
            "the name you wrote first.",
        ]
        searched = [row for row in rows if row["note"] == SEARCH_NOTE]
        if searched:
            paragraphs.append(
                "Spellings marked found by our search come from the check in "
                f"the chapter {NAME_CHAPTER}, so that every spelling stands in "
                "this one table."
            )
        found = [compared_line(facts)]
    elif len(rows) == 1:
        paragraphs = [
            "You gave no other spellings to compare, and our search found no "
            "natural one, so the table holds only the name as you write it. "
            "Any spelling you are thinking of can be added up in the same way "
            f"with the letter table in the chapter {NAME_CHAPTER}.",
        ]
        group = facts["name_match"]
        if group == FRIENDLY:
            group = "in your friendly group"
        found = [f"Only {facts['name']} is in this table, and it is {group}."]
    else:
        paragraphs = [
            "You gave no other spellings to compare, so the table holds the "
            "name as you write it, the shorter forms that people may already "
            "use, and any natural spelling that our search found. Any other "
            "spelling can be added up in the same way with the letter table "
            f"in the chapter {NAME_CHAPTER}.",
        ]
        found = [f"Of the spellings in this table, {groups_text(rows)}."]
    paragraphs.append(
        f"The column For your {birth} is what this method compares with your "
        "birth number. Two spellings with the same number differ only in "
        "their double number, whose title stands in the last column."
    )
    paragraphs.append(
        f"The column {destiny_head(facts)} reads each spelling against your "
        "destiny number with the same table. Many Indian numerologists check "
        "a name against the bhagyank too. That is later practice, not "
        "Cheiro's, so this book gives it less weight: it matters only where "
        "the birth-number column leaves spellings level."
    )
    if birth == FIVE:
        paragraphs.append(five_note(facts))
    found.append(destiny_text(facts, rows))
    paragraphs.append(
        "The table does not choose for you, and we make no claim that one "
        "spelling does more than another. A spelling that is easy to say, to "
        "spell on the phone and to find online serves a name better than any "
        "digit."
    )
    helps = (
        "Say each spelling aloud to two people and ask them to write it down. "
        "What they write is what others will search for."
    )
    if facts["business"]:
        paragraphs.append(
            "Customers will say, type and search for the name you choose, so "
            "try each spelling aloud and in a search box as well."
        )
        helps = (
            "Ask two customers to write the name after hearing it once. What "
            "they write is what people will search for."
        )
    proof.append(
        f"Column {destiny_head(facts)}: the same table, read from the "
        "destiny number; later Indian practice, not in Cheiro's book"
    )
    return section(
        "compare", "Your spellings side by side", paragraphs,
        facts=proof,
        table={
            "head": ["Spelling", "Words", "Sum", "Number",
                     f"For your {birth}", destiny_head(facts),
                     "Double number"],
            "rows": table_rows,
        },
        rewrite=False, proof=NUMBER_PROOF, found=found,
        when=[
            "If you like to write a chosen spelling down for the first time "
            f"on a date of your number, for example "
            f"{day_words(first_day_after(facts, PREPARE_DAYS))}: the first of "
            "your strongest dates at least two weeks away. All six are listed "
            f"in the chapter {YEARS_CHAPTER}.",
        ],
        helps=[helps],
        own_words=typed_words(facts),
    )


def worksheet_section(facts: dict) -> dict:
    """Gives a worksheet to fill in by hand, with one worked line."""
    birth = facts["birth"]
    example = ["Vehicle number 3456", "3 + 4 + 5 + 6", reduction_text(18),
               "9", match_thing(birth, 9)]
    house = facts["house"]
    if house and len(house["digits"]) > 1:
        example = [
            f"Your house {house['text']}", plus_text(house["digits"]),
            reduction_text(house["total"]), str(house["single"]),
            house["match"],
        ]
    rows = [example]
    for name in ("Business name", "Business phone", "Shop or office number",
                 "Vehicle", "Another spelling"):
        rows.append([name, "", "", "", ""])
    return section(
        "worksheet", "Your number worksheet",
        [
            "Use this page with a pen, or copy it. It works for anything with "
            "letters or digits: a shop name, a vehicle, a second phone or a "
            "flat you are looking at. The first line is filled in as an "
            "example.",
            "First write the letters or digits. For letters, give each its "
            "value from the letter table and add each word on its own; for "
            "digits, simply add them. Then add the results, and add again "
            "until one digit is left. Look that digit up in the table under "
            "Check any other number yourself, just before this worksheet.",
        ],
        table={
            "head": ["What", "Letters or digits", "Sum", "Number",
                     f"For your {birth}"],
            "rows": rows,
        },
        rewrite=False,
        helps=[
            "Do every sum twice, once from the left and once from the right. "
            "If both give the same digit, it is right.",
        ],
        own_words=typed_words(facts),
    )


PHONE_RESULT = {
    FRIENDLY: "By this custom the number suits you. That is a pleasant detail, "
              "and it does not change who calls.",
    NEUTRAL: "By this custom the number neither suits nor disturbs you. It is "
             "an ordinary phone number, as it may well be.",
    LESS: "By this custom the two do not belong to one group. It is no reason "
          "to change a number that your family, your bank and your friends "
          "know by heart.",
}
HOUSE_RESULT = {
    FRIENDLY: "By this method the house and you get on. Enjoy it as a small "
              "compliment to your door.",
    NEUTRAL: "By this method the house speaks neither for you nor against "
             "you. What you make of it counts.",
    LESS: "By this method the house stands in another group than you do. It is "
          "no reason to move. Neighbours, light, rent and the way to work "
          "shape a home, and a digit on the door does not.",
}


def new_number_line(birth: int) -> str:
    """Gives the line for somebody who is choosing a new phone number anyway,
    such as a business line. It describes and does not advise.
    """
    friendly = []
    for number in range(1, 10):
        if match_thing(birth, number) == FRIENDLY:
            friendly.append(str(number))
    if len(friendly) == 9:
        return (
            "If you are choosing a new number anyway, for example a business "
            "line, every total is friendly for a 5 by this custom. A total "
            "that comes to 5, your own number, is the book's one preference, "
            "and a small one: the plan and the provider are what count."
        )
    return (
        "If you are choosing a new number anyway, for example a business "
        "line, numbers whose ten digits add up to a total that reduces to "
        f"{or_text(''.join(friendly))} are in your friendly group by this "
        "custom. It "
        "is a detail, not a reason to pick a worse plan or provider."
    )


def phone_section(facts: dict) -> dict:
    """Checks the phone number, or shows how to do it."""
    phone = facts["phone"]
    birth = facts["birth"]
    custom = (
        "Counting a phone number is a modern custom. No old book knows it. All "
        "digits are added. In India that means ten, without the code +91, "
        "because everybody shares that."
    )
    if not phone:
        return section(
            "phone", "Your phone number",
            [
                custom,
                "You gave no phone number. To check one yourself, add its "
                "digits, and add the digits of the result again until one is "
                "left. The table under Check any other number yourself then "
                f"tells you how it goes with your {birth}.",
                new_number_line(birth),
            ],
            rewrite=False, tag="not given",
        )
    single = phone["single"]
    exception = ""
    if birth == 1 and single == 4:
        exception = (
            " As people, 1 and 4 are friendly, but Cheiro is cool about a 4 "
            "for practical matters of a 1."
        )
    return section(
        "phone", f"Your phone number: {single}",
        [
            custom,
            f"The digits of the number that ends in {phone['last']} add up "
            f"to {reduction_text(phone['total'])}. For your {birth}, the "
            f"number {single} is {phone['match']}.{exception}",
            PHONE_RESULT[phone["match"]],
            new_number_line(birth),
            "Your phone number itself is not in this report, and it was not "
            "kept. We only know the sum of its digits and the last two, so "
            "that you can tell which phone is meant.",
        ],
        facts=[
            f"Sum of the digits: {phone['total']}",
            f"Three words of {a_number(single)}: {NUMBERS[single].words}",
        ],
        rewrite=False,
        proof=NUMBER_PROOF,
        found=[f"Your phone has the number {single}: {phone['match']}."],
    )


def house_section(facts: dict) -> dict:
    """Checks the house number, or shows how to do it."""
    house = facts["house"]
    birth = facts["birth"]
    method = (
        "For a house, Cheiro uses the single digit of its number. Letters are "
        "left out, as is usual today. The street, the town and the PIN code "
        "are not counted, because all your neighbours share them."
    )
    if not house:
        missing = "You gave no house number."
        tag = "not given"
        if facts["house_text"]:
            missing = (
                f"You wrote {facts['house_text']}. We need one to twelve "
                "digits to add up, so this house is not checked."
            )
            tag = "not checked"
        return section(
            "house", "Your house number",
            [
                method,
                f"{missing} If your home has a number, add its digits in the "
                "same way as for a phone. If it only has a name, add the "
                "letters of that name with the letter table above.",
            ],
            rewrite=False, tag=tag,
        )
    single = house["single"]
    exception = ""
    if birth == 1 and single == 4:
        exception = (
            " Between people the pair is friendly, but for a house the book "
            "does not advise it (page 90), so we count it as neutral."
        )
    total_text = "one digit, so there is nothing to add"
    if len(house["digits"]) > 1:
        total_text = (
            f"{plus_text(house['digits'])} = {reduction_text(house['total'])}"
        )
    return section(
        "house", f"Your house number: {single}",
        [
            method,
            f"The sum for {house['text']}: {total_text}. For your {birth}, "
            f"the number {single} is {house['match']}.{exception}",
            HOUSE_RESULT[house["match"]],
        ],
        facts=[f"House {house['text']}: {total_text}",
               "Cheiro's Book of Numbers, pages 89 to 91"],
        rewrite=False,
        proof=NUMBER_PROOF,
        found=[f"Your house has the number {single}: {house['match']}."],
    )


def things_section(facts: dict) -> dict:
    """Gives a table for checking any other phone or house number."""
    birth = facts["birth"]
    rows = []
    for number in range(1, 10):
        rows.append([
            str(number), group_cell(birth, number, match_thing(birth, number)),
            NUMBERS[number].words,
        ])
    paragraphs = [
        "A shop, an office, a vehicle or a second phone: the sum is the same "
        "each time. Add the digits until one is left, and look it up here.",
        "For a shop or firm name, add each word with the letter table in the "
        f"chapter {NAME_CHAPTER}, then add the words, as in the table of "
        "spellings above.",
    ]
    if birth == 1:
        paragraphs.append(
            "The 4 is neutral in this table and friendly in the later one "
            "about people. That is on purpose: Cheiro puts 1 and 4 together, "
            "but not for a house (page 90)."
        )
    return section(
        "things", "Check any other number yourself", paragraphs,
        table={
            "head": ["Single digit", f"For your {birth}", "Three words"],
            "rows": rows,
        },
        rewrite=False,
        helps=[
            "If two offers are equal in everything that matters, let the digit "
            "decide for fun. If they are not equal, the digit has no vote.",
        ],
    )


# --- Personal years and months ---------------------------------------------

def cycle_section(facts: dict) -> dict:
    """Explains the nine personal years and lists them with their dates."""
    years = facts["years"]
    rows = []
    for row in years:
        rows.append([
            f"1 January to 31 December {row['year']}", str(row["number"]),
            NUMBERS[row["number"]].month,
        ])
    start = years[0]
    for row in years:
        if row["number"] == 1:
            start = row
    born = facts["born"]
    beginning = (
        f"Your next round of nine begins on 1 January {start['year']}, with a "
        "personal year 1."
    )
    if start["year"] == years[0]["year"]:
        beginning = (
            f"Your present round of nine began on 1 January {start['year']}, "
            "with a personal year 1."
        )
    return section(
        "cycle", "Nine years, one round",
        [
            "A personal year joins your birthday with the calendar. The day "
            "and the month of your birth are added to the digits of the year. "
            "The result goes up by one each January, from 1 to 9, and then "
            "begins again.",
            "This is a modern method. It was printed in America in 1926 and is "
            "not in Cheiro's book. Some schools let the year begin on the "
            "birthday. We use 1 January, because it is simple and the same for "
            "everyone.",
        ],
        facts=[
            f"Day {reduce_number(born.day)} + month "
            f"{reduce_number(born.month)} + year "
            f"{reduce_number(years[0]['year'])} for {years[0]['year']} gives "
            f"{years[0]['number']}",
            "Source: A. Y. Taylor, Numerology Made Plain, 1926, page 68",
        ],
        table={"head": ["Dates", "Number", "In short"], "rows": rows},
        rewrite=False,
        proof=NUMBER_PROOF,
        found=[
            f"{years[0]['year']} has the number {years[0]['number']} for you, "
            f"and {years[1]['year']} has the number {years[1]['number']}.",
        ],
        when=[beginning],
    )


def year_now_section(facts: dict) -> dict:
    """Describes this and the next personal year. An AI may rewrite it.

    From October on, this year is nearly over, so the next year leads and
    only its tip is given.
    """
    now = facts["years"][0]
    following = facts["years"][1]
    this_text = NUMBERS[now["number"]]
    next_text = NUMBERS[following["number"]]
    this_paragraph = (
        f"Your present personal year has the number {now['number']}. "
        f"{this_text.year} {this_text.year_more}"
    )
    next_paragraph = (
        f"From January {following['year']} the number is "
        f"{following['number']}. {next_text.year} {next_text.year_more}"
    )
    paragraphs = [this_paragraph, next_paragraph]
    helps = [this_text.year_helps, next_text.year_helps]
    when = [
        f"Personal year {now['number']}: until 31 December {now['year']}.",
        f"Personal year {following['number']}: 1 January to 31 December "
        f"{following['year']}.",
    ]
    if facts["today"].month >= LATE_IN_YEAR:
        paragraphs = [
            next_paragraph,
            f"Until 31 December {now['year']} your personal year still has "
            f"the number {now['number']}. {this_text.year}",
        ]
        helps = [next_text.year_helps]
        when.reverse()
    paragraphs.append(
        "A personal year describes a season, not an event. If your real "
        "year looks different, trust the real one."
    )
    return section(
        "year-now", "This year and the next", paragraphs,
        when=when, helps=helps,
    )


def years_after_section(facts: dict) -> dict:
    """Describes the three personal years after the next one, one card each.

    An AI may rewrite it: it holds no date of birth and no name.
    """
    cards = []
    rows = facts["years"][2:5]
    for row in rows:
        text = NUMBERS[row["number"]]
        cards.append(card(
            f"{row['year']}: personal year {row['number']}",
            [text.year, text.year_more], tag="later",
            lists=[("What helps", [text.year_helps])],
        ))
    years = []
    numbers = []
    for row in rows:
        years.append(str(row["year"]))
        numbers.append(str(row["number"]))
    return section(
        "years-after", "The three years after",
        [
            "Further ahead the round goes on, one number a year. These short "
            "notes are for planning in broad strokes; read them again when "
            "each year begins.",
        ],
        found=[
            f"{join_words(years)} have the personal years "
            f"{join_words(numbers)}.",
        ],
        cards=cards,
    )


def months_section(facts: dict) -> dict:
    """Lists twelve personal months, three columns wide for a phone."""
    rows = []
    for row in facts["months"]:
        rows.append([
            str(row["month"]), str(row["number"]),
            NUMBERS[row["number"]].month,
        ])
    first = facts["months"][0]["month"]
    last = facts["months"][-1]["month"]
    fresh = months_with(facts, 1)
    when = [f"Months for small beginnings: {join_words(fresh)}."]
    if not fresh:
        when = [
            f"The next personal month 1 comes after {last}, when the round "
            "of months begins again.",
        ]
    return section(
        "months", "Your personal months",
        [
            "Each month has a number too: the personal year plus the number "
            "of the month. It is a modern method without an old source, so "
            "take it as a gentle rhythm for planning.",
        ],
        facts=[
            f"{first}: personal year {facts['years'][0]['number']} + month "
            f"{first.month} gives {facts['months'][0]['number']}",
        ],
        table={"head": ["Month", "Number", "In short"], "rows": rows},
        rewrite=False,
        proof=NUMBER_PROOF,
        found=[
            f"The twelve months from {first} to {last} begin with the number "
            f"{facts['months'][0]['number']}.",
        ],
        when=when,
    )


def dates_section(facts: dict) -> dict:
    """Lists the next strongest dates with their weekdays, and says what
    they are for.
    """
    birth = facts["birth"]
    main, second = date_numbers(birth, facts["name_number"].single)
    rows = []
    for day in facts["strong_days"]:
        rows.append([
            f"{day.day} {day:%B %Y}", DAY_NAMES[day.weekday()],
            str(personal_month(facts["born"], day.year, day.month)),
        ])
    paragraphs = [
        "If you are free to choose a date for something you are starting, "
        "such as opening a shop, a launch post or the first use of a new "
        "spelling, these are the days Cheiro links with your number. If "
        "another day suits the people involved better, that matters more.",
        f"Your main dates are the days that give {main}: the "
        f"{born_days(main)} of any month. Those that fall on a "
        f"{any_weekday(main)}, the weekdays of this number, he counts as the "
        "strongest kind. The table gives the next six of them.",
    ]
    if birth == 4:
        paragraphs.append(
            "For people of number 4 Cheiro uses the dates of number 1, not "
            "those of their own number."
        )
    elif main != birth:
        paragraphs.append(
            "For people of number 8 Cheiro prefers the dates of their name "
            f"number, if it is 1, 3, 5 or 6. Yours is {main}."
        )
    if second:
        paragraphs.append(
            f"Days that give {list_text(second)} are a softer kind of match, "
            "for when none of the main dates fits."
        )
    first = facts["strong_days"][0]
    return section(
        "dates", "Your next strongest dates", paragraphs,
        facts=[
            f"{first.day} {first:%B %Y}: {reduction_text(first.day)}, on a "
            f"{DAY_NAMES[first.weekday()]}",
            "Dates and weekdays of the numbers: Cheiro's Book of Numbers, "
            "chapters on the numbers 1 to 9",
        ],
        table={"head": ["Date", "Weekday", "Personal month"], "rows": rows},
        rewrite=False,
        proof=NUMBER_PROOF,
        found=[
            f"Your strongest dates give {main} and fall on a "
            f"{any_weekday(main)}.",
        ],
        when=[f"The first of them: {day_words(first)}."],
        helps=[
            "Keep one of these dates for something small you are starting, "
            "such as a first post or the first page of a plan.",
        ],
    )


# --- When: the way back to the birth chart ---------------------------------

def bridge_section(facts: dict) -> dict:
    """Opens the WHEN chapter: from here on the birth chart speaks."""
    timing = facts["book"]["timing"]
    best = timing.best
    found = [f"The birth chart gives its own strongest stretch: {best.dates}."]
    # The line named a stretch four years away where six months that begin
    # in two score almost as high (30 December 2026).
    sooner = sooner_first(timing)
    if sooner:
        found.append(f"{sooner}.")
    question = (
        "The question here is when your own voice and your name tend to "
        "carry further, so that a name you launch or announce is heard. Four "
        "houses are read for it: the 1st for the self, the 2nd for speech and "
        "papers, the 3rd for courage and messages, and the 10th for honour "
        "and the name that the public knows."
    )
    if facts["business"]:
        question = (
            "The question here is when a name that you launch or announce "
            "tends to carry further. A business has no birth chart of its "
            "own, so your chart is read, as the person behind it. Four houses "
            "count: the 1st for the self, the 2nd for speech and papers, the "
            "3rd for courage and messages, and the 10th for honour and the "
            "name that the public knows."
        )
    return section(
        "when-chart",
        "When to launch or announce a name (from your birth chart)",
        [
            "This chapter leaves numerology behind. Its dates come from Vedic "
            "astrology: from your dasha periods, and from Jupiter and Saturn "
            "in the sky. Your birth, destiny and name numbers have no part in "
            "them.",
            question,
            "If a personal year and a window in this chapter tell different "
            "stories, that is no mistake. They are two ways of looking at "
            "time, and neither corrects the other.",
        ],
        facts=[
            "1st house: Brihat Parashara Hora Shastra 11.2",
            "2nd house: speech and written papers, Phaladeepika 1.10",
            "3rd house: Brihat Parashara Hora Shastra 11.4 and Phaladeepika "
            "1.11; messages are a modern reading",
            "10th house: Brihat Parashara Hora Shastra 11.11",
            "Mercury as giver of speech: Brihat Parashara Hora Shastra 3.12-13",
        ],
        rewrite=False,
        proof="Sources",
        found=found,
    )


# --- FITS BEST WITH --------------------------------------------------------

def fits_section(facts: dict) -> dict:
    """Lists all nine numbers with how they go with the birth number."""
    birth = facts["birth"]
    rows = []
    for result in (FRIENDLY, NEUTRAL, LESS):
        for number in numbers_that(birth, result):
            rows.append([
                str(number), NUMBERS[number].planet, result,
                match_reason(birth, number),
            ])
    friendly = numbers_that(birth, FRIENDLY)
    neutral = numbers_that(birth, NEUTRAL)
    less = numbers_that(birth, LESS)
    paragraphs = [
        "The last column says where Cheiro's Book of Numbers puts the two "
        "together or apart. Where he says nothing clear, we call the pair "
        "neutral, which is our own reading of his silence.",
        "Books and schools differ here. Many Indian tables start from the "
        "friendships of the planets and give other lists. We follow one book "
        "from the first page to the last, so that you can check every line.",
    ]
    if birth in (4, 8):
        paragraphs.append(
            f"For {a_number(birth)} the book itself speaks with two voices "
            "about the own number: it uses it in one chapter and passes over "
            "it in another. That is why your own number stands under neutral."
        )
    found = [f"Friendly to your {birth}: {list_text(friendly)}."]
    if neutral:
        found.append(f"Neutral: {list_text(neutral)}.")
    if less:
        found.append(f"Less matching: {list_text(less)}.")
    days = facts["strong_days"]
    main, _ = date_numbers(birth, facts["name_number"].single)
    return section(
        "fits", f"Numbers that go with your {birth}", paragraphs,
        facts=[
            f"Birth number {birth}, read from the table of matching numbers",
        ],
        table={
            "head": ["Number", "Planet", f"For your {birth}", "Where"],
            "rows": rows,
        },
        rewrite=False, found=found,
        proof=NUMBER_PROOF,
        when=[
            f"Dates with the number {main} on a weekday of that number: "
            f"{day_words(days[3])}, and {day_words(days[4])}.",
        ],
        helps=[
            "Use friendly numbers where you have a free choice and nothing "
            "depends on it: a locker, a seat, a date for tea.",
        ],
    )


def people_section(facts: dict) -> dict:
    """Gives a card for each friendly number: who has it and what they bring."""
    birth = facts["birth"]
    cards = []
    for number in numbers_that(birth, FRIENDLY):
        tag = "friendly"
        if number == birth:
            tag = "like you"
        cards.append(card(
            f"Number {number}",
            [f"Born on the {born_days(number)}.", NUMBERS[number].company],
            tag=tag, planet=NUMBERS[number].planet,
        ))
    paragraphs = [
        "The same table is used for people. It looks at the day on which "
        "somebody was born, in any month and any year.",
        "Please do not turn this into a score for a friend, a colleague or a "
        "partner. The table does not even read the same in both directions, "
        "and good people are born on every day of the month.",
    ]
    less = numbers_that(birth, LESS)
    if less:
        wishes = []
        for number in less:
            wishes.append(f"{a_number(number)} often wants "
                          f"{NUMBERS[number].wish}")
        paragraphs.append(
            f"With a less matching number it may help to know what the other "
            f"side wants: {'; '.join(wishes)}."
        )
    return section(
        "fits-people", "People who may feel easy to be with", paragraphs,
        cards=cards,
    )


def fits_days_section(facts: dict) -> dict:
    """Gives the weekdays and the colours that go with the numbers."""
    birth = facts["birth"]
    main, _ = date_numbers(birth, facts["name_number"].single)
    rows = []
    for day, name in enumerate(DAY_NAMES):
        numbers = []
        for number, days in WEEKDAYS.items():
            if day in days:
                numbers.append(number)
        result = ""
        if day in WEEKDAYS[main]:
            result = "one of your days"
        rows.append([name, list_text(numbers), result or "an ordinary day"])
    return section(
        "fits-days", "Weekdays and colours that go with you",
        [
            "Cheiro gives each number two or three weekdays. The table turns "
            "his lists round and shows which numbers belong to which day. "
            f"Yours are {weekday_list(main)}.",
            f"The colours he names for {a_number(birth)} are "
            f"{NUMBERS[birth].colours}. Wear them if you like them.",
            "There is no list of days to avoid in this report. An exam, a "
            "wedding or a train does not wait for a digit.",
        ],
        table={"head": ["Weekday", "Numbers", "For you"], "rows": rows},
        rewrite=False,
        found=[f"Your days go by the number {main}."],
    )


# --- How we worked this out ------------------------------------------------

METHOD_TEXT = [
    "One system is used for all letters: the values called Chaldean, as "
    "printed in Cheiro's Book of Numbers (London, Herbert Jenkins), page 70. "
    "The Pythagorean table, where A to I are 1 to 9, is a different system. We "
    "never mix the two.",
    "The birth number is the day of birth, added up to one digit. The destiny "
    "number, or bhagyank, adds all digits of the date. It is later Indian "
    "practice and not from Cheiro. The date is the one in the calendar, from "
    "midnight to midnight.",
    "For the name, accents and apostrophes are left out, a hyphen or a dot "
    "separates words, and an initial counts as a word. Titles such as Dr or "
    "Mrs are not counted. Each word becomes one digit, and the digits are "
    "added.",
    "The meanings of 1 to 9 and of the double numbers 10 to 52 follow the same "
    "book, in our own calm words. The notes on daily life carry his short "
    "descriptions a little further. That step is ours. The link of 4 with Rahu "
    "and of 7 with Ketu is Indian practice.",
    "The matching table is put together from many places in that book. Where "
    "it has two opinions about 4 and 8, we follow the one that it repeats "
    "more often. For a phone or a house, 4 counts as neutral for a birth "
    "number 1 (page 90).",
    "The search for other spellings is our own program. It changes only the "
    "first full word of a name, in at most two small places, and only in ways "
    "that keep the sound, such as a and aa, t and th, or a doubled last l, "
    "m, n or r. It never doubles a letter in the middle of a word and never "
    "adds an h at the end, because such spellings look like typing errors. A "
    "short list of spellings that are really used, such as Lakshmi and "
    "Laxmi or Venkat and Venkata, is added; Sri, Shri, Sree and Shree only "
    "for a business name. The family name and holy names stay. What sounds "
    "the same in one language may not in another, so your ear decides.",
    "The spellings you gave yourself are added in exactly the same way as "
    "the main name, word by word. The comparison names the group of each "
    "and leaves the choice to you.",
    "Personal years are a modern method (A. Y. Taylor, 1926). Personal months "
    "follow the same idea, but we found no old source for them. Adding up "
    "phone numbers is a habit of our own time.",
    "Not in this report: promises of money or luck, stones, days to avoid, a "
    "score for couples, and any advice to change a name, a number or a home.",
]

CHART_METHOD_TEXT = [
    "The Vedic chapter is calculated from your birth time and place with "
    "Swiss Ephemeris and the Lahiri ayanamsha. A planet gets points for the "
    "houses it rules: 4 for the 1st, and 2 each for the 2nd, 3rd and 10th. It "
    "gets 3 if it sits in the 1st house, 2 if it sits with the lord of that "
    "house, and 1 if it aspects the house. Mercury has 2 more for speech, and "
    "the Sun 1 more for the self.",
    "Rahu and Ketu rule no sign. They get half the points of the planet they "
    "act for. The points are our own weighting of the old rules. They order "
    "the months and say nothing about how much will happen in them.",
]


def method_sections(facts: dict) -> list[dict]:
    """Gives the two explanations at the end, one for each tradition."""
    links = facts["book"]["links"]
    rows = []
    for name in PLANET_NAMES:
        texts = []
        for link in links[name]:
            texts.append(f"{link.text} ({link.points:g})")
        if texts:
            points = f"{link_total(links[name]):g}"
            rows.append([name, "; ".join(texts), points])
    rows.sort(key=lambda row: -float(row[2]))
    return [
        section("method", "The numbers", list(METHOD_TEXT), rewrite=False),
        section(
            "method-chart", "The dates from your birth chart",
            list(CHART_METHOD_TEXT), rewrite=False,
            table={"head": ["Planet", "Links to name and voice", "Points"],
                   "rows": rows},
        ),
    ]


# --- Drawings --------------------------------------------------------------

MATCH_LINES = {
    FRIENDLY: "line-marigold", NEUTRAL: "line-soft", LESS: "line-dots",
}
# Grey, not "paper", for neutral: paper is nearly the colour of the page on
# the dark website, and grey is grey on both looks.
MATCH_FILLS = {FRIENDLY: "marigold", NEUTRAL: "field", LESS: "open"}
# The keys under the drawings, as (look, label).
LINE_KEY = [
    (MATCH_LINES[FRIENDLY], "Friendly"), (MATCH_LINES[NEUTRAL], "Neutral"),
    (MATCH_LINES[LESS], "Less matching"),
]
FILL_KEY = [
    (MATCH_FILLS[FRIENDLY], "Friendly"), (MATCH_FILLS[NEUTRAL], "Neutral"),
    (MATCH_FILLS[LESS], "Less matching"),
]


def numbers_scene(facts: dict) -> dict:
    """Draws the three numbers, with a line from the birth number to each.

    Each number has the icon of its planet, with the planet's name.
    """
    birth = facts["birth"]
    single = facts["name_number"].single
    full = facts["full"]
    scene = Scene(284)
    sides = (
        (66, full, "Destiny number", match(birth, full), 112),
        (254, single, "Name number", facts["name_match"], 208),
    )
    for x, _, _, result, _ in sides:
        scene.line(160, 62, x, 178, MATCH_LINES[result], 5, "trace", 3)
    scene.circle(160, 62, 46, "marigold", move="pop")
    scene.words(160, 80, str(birth), 52, bold=True)
    scene.planet(NUMBERS[birth].planet, 240, 40, 40, "pop", 1)
    scene.words(240, 80, NUMBERS[birth].planet, look="muted")
    scene.words(14, 38, "Birth number", 15, bold=True, side="start")
    scene.words(14, 56, "your main one", look="muted", side="start")
    for x, number, name, result, planet_x in sides:
        scene.circle(x, 178, 34, "pale", move="pop", step=5)
        scene.circle(x, 178, 34, "line-marigold", 2)
        scene.words(x, 192, str(number), 38, bold=True)
        scene.planet(NUMBERS[number].planet, planet_x, 206, 26, "pop", 6)
        scene.words(x, 234, name, 14, bold=True)
        scene.words(x, 252, result, look="muted")
        scene.words(x, 272, f"planet: {NUMBERS[number].planet}",
                    look="muted")
    return scene.finish(
        "answer", "Your three numbers",
        "A line leads from your birth number to each of the other two; the "
        "key shows what each kind of line means. The small signs are the "
        "planets of the numbers in Indian numerology.",
        f"Birth number {birth}, planet {NUMBERS[birth].planet}. Destiny "
        f"number {full}, {sides[0][3]}. Name number {single}, "
        f"{sides[1][3]}.",
        legend=LINE_KEY,
    )


def zones_scene(facts: dict) -> dict:
    """Draws name, phone, house and destiny number on a scale of three parts."""
    rows = check_rows(facts)
    zones = (LESS, NEUTRAL, FRIENDLY)
    looks = ("paper", "pale", "marigold")
    scene = Scene(len(rows) * 54 + 30)
    for place, zone in enumerate(zones):
        scene.words(60 + place * 100, 16, zone, look="muted")
    texts = []
    for number, row in enumerate(rows):
        top = 26 + number * 54
        scene.words(10, top + 15, row["name"], 14, bold=True, side="start")
        for place, look in enumerate(looks):
            scene.box(11 + place * 100, top + 26, 98, 12, look, 6)
        x = 60 + zones.index(row["match"]) * 100
        scene.circle(x, top + 32, 14, "ink", move="pop", step=number * 2)
        scene.words(x, top + 38, str(row["single"]), 17, "light", True)
        texts.append(f"{row['name']}: {row['single']}, {row['match']}")
    return scene.finish(
        "checks", f"How they go with your {facts['birth']}",
        "The filled point holds the number and stands on its result: less "
        "matching on the left, neutral in the middle, friendly on the right.",
        f"{'. '.join(texts)}.",
    )


def digits_row(scene: Scene, top: float, digits: str, step: int) -> None:
    """Draws digits in small boxes with a plus between them."""
    for place, digit in enumerate(digits):
        x = 10 + place * 31
        if place:
            scene.words(x - 3, top + 21, "+", look="muted")
        scene.box(x + 2, top, 22, 30, "paper", 4, "fade", step + place)
        scene.words(x + 13, top + 21, digit, 17, bold=True)


def date_scene(facts: dict) -> dict:
    """Draws how the day and the whole date are added up."""
    born = facts["born"]
    scene = Scene(194)
    rows = (
        (0, "The day", str(born.day), digit_sum(born.day), facts["birth"],
         "marigold"),
        (98, "The whole date", f"{born.day}{born.month}{born.year}",
         facts["full_total"], facts["full"], "pale"),
    )
    for top, name, digits, total, single, look in rows:
        scene.words(12, top + 14, name, look="muted", side="start")
        digits_row(scene, top + 22, digits, 0)
        scene.words(12, top + 74, f"= {reduction_text(total)}", 14, bold=True,
                    side="start")
        scene.circle(288, top + 38, 21, look, move="pop", step=9)
        scene.words(288, top + 47, str(single), 25, bold=True)
    return scene.finish(
        "birth", "How your date adds up",
        "Above, the birth number from the day. Below, the destiny number from "
        "the whole date.",
        f"The day gives {facts['birth']}. The whole date gives "
        f"{facts['full']}.",
    )


def letters_scene(facts: dict) -> dict:
    """Draws the letter table. The letters of the typed name are marked."""
    used = set()
    for word in facts["name_number"].words:
        used.update(word.word)
    scene = Scene(204)
    wide = 37.5
    texts = []
    for value, letters in LETTERS_OF_VALUE.items():
        x = 10 + (value - 1) * wide + wide / 2
        scene.circle(x, 18, 15, "ink")
        scene.words(x, 24, str(value), 17, "light", True)
        for place, letter in enumerate(letters):
            y = 56 + place * 31
            look = "paper"
            if letter in used:
                look = "marigold"
            scene.box(x - 14, y - 13, 28, 26, look, 5, "fade", value)
            scene.words(x, y + 6, letter, 17, bold=letter in used)
        texts.append(f"{value}: {', '.join(letters)}")
    return scene.finish(
        "name", "The letter table",
        "The number on top is the value of the letters below it. Yellow marks "
        "the letters of your name.",
        f"{'. '.join(texts)}.",
    )


LETTERS_IN_ROW = 8
LONGEST_SUM = 36  # letters of the last line that fit beside the circle


def rows_of_letters(word: str) -> list[str]:
    """Takes a word. Gives it in rows of about equal length for the drawing."""
    count = (len(word) - 1) // LETTERS_IN_ROW + 1
    length = (len(word) - 1) // count + 1
    rows = []
    for start in range(0, len(word), length):
        rows.append(word[start:start + length])
    return rows


def name_scene(facts: dict) -> dict:
    """Draws the name letter by letter, with the value under each letter."""
    in_numbers = facts["name_number"]
    rows = 0
    for word in in_numbers.words:
        rows += len(rows_of_letters(word.word))
    scene = Scene(rows * 50 + 48)
    top = 0
    step = 0
    texts = []
    for word in in_numbers.words:
        for row in rows_of_letters(word.word):
            for column, letter in enumerate(row):
                x = 10 + column * 29
                scene.box(x, top + 2, 26, 42, "paper", 4, "fade", step)
                scene.words(x + 13, top + 20, letter, 16, bold=True)
                scene.words(x + 13, top + 38, str(letter_value(letter)),
                            look="muted")
            top += 50
        word_text = str(word.total)
        if word.total > 9:
            word_text = f"{word.total} = {word.single}"
        # The sum stands beside the last row of the word.
        scene.words(310, top - 21, word_text, 16, bold=True, side="end")
        texts.append(f"{word.word} {word.total}")
        step += 2
    total_text = reduction_text(in_numbers.total)
    if len(total_text) > LONGEST_SUM:
        total_text = f"{in_numbers.total} = {in_numbers.single}"
    scene.line(10, top + 2, 310, top + 2, "line-ink", 1.5, "trace", step)
    scene.words(10, top + 28, f"The name: {total_text}", 14, bold=True,
                side="start")
    scene.circle(292, top + 25, 17, "marigold", move="pop", step=step + 1)
    scene.words(292, top + 32, str(in_numbers.single), 21, bold=True)
    return scene.finish(
        "name", "Your name, letter by letter",
        "Below each letter is its value. The sum of each word stands at the "
        "right.",
        f"{'. '.join(texts)}. The whole name gives {in_numbers.single}.",
    )


# A spelling is cut after this many letters, so that it stays inside the
# drawing. Even 20 wide letters such as W stay inside.
LONGEST_DRAWN_NAME = 22


def drawn_name(name: str) -> str:
    """Takes a spelling. Gives it short enough for the drawing."""
    if len(name) > LONGEST_DRAWN_NAME:
        return f"{name[:LONGEST_DRAWN_NAME]}..."
    return name


def compare_scene(facts: dict) -> dict:
    """Draws the spellings of the comparison, one row each, with their
    number in a circle that shows the group.

    Every buyer gets this drawing. Without other spellings it shows the name
    alone and says that no other spelling was given or found.
    """
    rows = compare_rows(facts)
    shown = len(rows)
    if shown == 1:
        shown = 2  # one more row for the words "no other spelling"
    scene = Scene(shown * 54 + 2)
    texts = []
    size = 18  # one size for every row, so no spelling looks more important
    if any(len(drawn_name(row["name"])) > 14 for row in rows):
        size = 13
    for number, row in enumerate(rows):
        top = number * 54
        look = "paper"
        if number == 0:
            look = "pale"
        single = row["number"].single
        name = drawn_name(row["name"])
        scene.box(10, top + 2, 300, 48, look, 8, "fade", number * 2)
        scene.circle(38, top + 26, 18, MATCH_FILLS[row["match"]], move="pop",
                     step=number * 2 + 1)
        scene.words(38, top + 34, str(single), 22, bold=True)
        scene.words(68, top + 22, name, size, bold=True, side="start")
        # The circle already shows the group, so "own number" stands alone.
        group = row["match"]
        if group_cell(facts["birth"], single, group) == OWN_NUMBER:
            group = "own number"
        scene.words(68, top + 41, f"{row['note']}, {group}",
                    look="muted", side="start")
        texts.append(f"{name} {single}, {group}")
    if len(rows) == 1:
        scene.box(10, 56, 300, 48, "paper", 8, "fade", 2)
        scene.words(24, 76, "No other spelling shown", 15, bold=True,
                    side="start")
        scene.words(24, 95, "No other was given or found.",
                    look="muted", side="start")
        texts.append("No other spelling was given or found")
    return scene.finish(
        "compare", "Your spellings side by side",
        "The number in each circle belongs to the whole spelling. The key "
        "shows the group of each number for your birth number.",
        f"{'. '.join(texts)}.",
        legend=FILL_KEY,
    )


def cycle_scene(facts: dict) -> dict:
    """Draws the wheel of nine personal years with this year marked."""
    scene = Scene(300)
    x, y = 160, 150
    part = 360 / ROUND
    texts = []
    this_year = facts["years"][0]
    for row in facts["years"]:
        place = row["number"] - 1
        start = place * part - part / 2
        # Only this year is coloured, so no colour asks for a meaning
        # that is not there.
        look = "paper"
        year_look = "muted"
        if row is this_year:
            look = "marigold"
            year_look = "text"
        scene.ring(x, y, 58, 106, start + 0.8, start + part - 0.8, look,
                   "fade", place)
        middle = point_at(x, y, 82, place * part)
        scene.words(middle[0], middle[1] + 8, str(row["number"]), 23,
                    bold=True)
        outside = point_at(x, y, 128, place * part)
        scene.words(outside[0], outside[1] + 5, str(row["year"]),
                    look=year_look, bold=row is this_year)
        texts.append(f"{row['year']}: {row['number']}")
    angle = (this_year["number"] - 1) * part
    tip = point_at(x, y, 56, angle)
    tail = point_at(x, y, 40, angle)
    scene.line(tail[0], tail[1], tip[0], tip[1], "line-red", 4, "trace", 9)
    scene.words(x, y - 4, str(this_year["year"]), 19, bold=True)
    scene.words(x, y + 15, "now", 14, "muted")
    return scene.finish(
        "cycle", "Your wheel of nine years",
        "The large numbers are the personal years, and the calendar years "
        "stand outside. The yellow part is this year; the red line points to "
        "it.",
        f"{', '.join(texts)}.",
    )


def dates_scene(facts: dict) -> dict:
    """Draws the next six strongest dates as six small calendar cards."""
    days = facts["strong_days"]
    scene = Scene(170)
    texts = []
    for place, day in enumerate(days):
        column = place % 3
        row = place // 3
        left = 8 + column * 104
        top = 4 + row * 82
        look = "paper"
        if place == 0:
            look = "pale"
        scene.box(left, top, 100, 74, look, 8, "fade", place)
        scene.words(left + 50, top + 18, DAY_NAMES[day.weekday()], 13,
                    bold=True)
        scene.words(left + 50, top + 50, str(day.day), 28, bold=True)
        scene.words(left + 50, top + 67, f"{day:%B %Y}", look="muted")
        texts.append(day_words(day))
    return scene.finish(
        "dates", "Your next six strongest dates",
        "Each card is one date: a day of your number that falls on one of its "
        "weekdays. The first one is filled in pale gold.",
        f"{'; '.join(texts)}.",
    )


def planet_list() -> str:
    """Gives the planets of the nine numbers: "1 Sun, 2 Moon ... 9 Mars"."""
    parts = []
    for number, texts in NUMBERS.items():
        parts.append(f"{number} {texts.planet}")
    return join_words(parts)


def friends_scene(facts: dict) -> dict:
    """Draws the nine numbers around the birth number."""
    birth = facts["birth"]
    scene = Scene(314)
    x, y = 160, 157
    wide = {FRIENDLY: 5, NEUTRAL: 2, LESS: 3}
    texts = []
    for number in range(1, 10):
        angle = (number - 1) * 40
        result = match(birth, number)
        point = point_at(x, y, 98, angle)
        scene.line(x, y, point[0], point[1], MATCH_LINES[result],
                   wide[result], "trace", number)
        texts.append(f"{number} {result}")
    for number in range(1, 10):
        angle = (number - 1) * 40
        point = point_at(x, y, 98, angle)
        scene.circle(point[0], point[1], 19,
                     MATCH_FILLS[match(birth, number)], move="pop",
                     step=number)
        scene.words(point[0], point[1] + 8, str(number), 22, bold=True)
        planet = point_at(x, y, 137, angle)
        scene.planet(NUMBERS[number].planet, planet[0], planet[1], 25, "fade",
                     number)
    scene.circle(x, y, 32, "ink")
    scene.words(x, y - 8, "you", 13, "light")
    scene.words(x, y + 17, str(birth), 27, "light", True)
    return scene.finish(
        "fits", f"The friends of your {birth}",
        "Each line leads from your birth number to one of the nine numbers; "
        "the key shows what each kind of line means. The circles show the "
        "same groups: yellow is friendly, grey neutral and empty less "
        f"matching. The small signs are their planets: {planet_list()}.",
        f"{', '.join(texts)}.",
        legend=LINE_KEY,
    )


# --- The whole report ------------------------------------------------------

# At most this many key points, each at most this long
# (tests/test_key_points.py).
MOST_KEY_POINTS = 6
LONGEST_POINT = 120
# A strongest stretch further away than this many months shares its key
# point with the nearest good stretch.
FAR_STRONGEST = 12
# A short form of timing_words.low_support_line, for the key points.
LOW_SUPPORT_POINT = (
    "No six months reach 5.5 of 10 on our scale, so effort counts more than "
    "timing."
)


def compared_point(facts: dict) -> str:
    """Gives the key point on the spellings the buyer gave, or ""."""
    rows = facts["compared"]
    if not rows:
        return ""
    own = []
    for row in rows:
        if facts["birth"] == FIVE and row["number"].single == FIVE:
            own.append(row["name"])
    if own and len(own) < len(rows):
        verb = "gives" if len(own) == 1 else "give"
        choices = [
            f"Of the other spellings you gave, {join_words(own)} {verb} 5, "
            "your own number, the closest for a 5.",
            f"Of the other spellings you gave, {join_words(own)} {verb} 5, "
            "your own number.",
            f"Of the other spellings you gave, {count_text(len(own))} {verb} "
            "5, your own number; all are friendly.",
        ]
        for line in choices:
            if len(line) <= LONGEST_POINT:
                return line
    parts = []
    for result in (FRIENDLY, NEUTRAL, LESS):
        count = 0
        for row in rows:
            if row["match"] == result:
                count += 1
        if count:
            verb = "is" if count == 1 else "are"
            parts.append(f"{count_text(count)} {verb} {result}")
    return (
        f"Of the other spellings you gave, {join_words(parts)} for your "
        f"{facts['birth']}."
    )


def checked_point(facts: dict) -> str:
    """Gives the key point on the phone and the house, or ""."""
    checked = []
    if facts["phone"]:
        checked.append(f"your phone is {facts['phone']['match']}")
    if facts["house"]:
        checked.append(f"your house is {facts['house']['match']}")
    if not checked:
        return ""
    return f"By the same table, {join_words(checked)}."


def chart_point(facts: dict) -> str:
    """Gives the key point on the strongest stretch of the birth chart, with
    the age at its start (key points never go to an AI).
    """
    book = facts["book"]
    best = book["timing"].best
    age = age_text(book, best.start)
    age_part = f", from {age}" if age else ""
    return (
        f"Your Vedic chart's strongest stretch for a name: {best.dates}"
        f"{age_part}."
    )


def nearest_and_strongest_point(facts: dict) -> str:
    """Gives one key point with the nearest good stretch and the strongest
    one, or "" when there is no nearer stretch or the strongest one begins
    within FAR_STRONGEST months.

    A buyer who reads only "strongest stretch: May 2030" may think that he
    has to wait years (customer review), so the nearer stretch comes first.
    "By a small margin" is said only when the two averages are close.
    """
    book = facts["book"]
    timing = book["timing"]
    today = book["today"]
    best = timing.best
    if best.start - today <= FAR_STRONGEST:
        return ""
    near = nearest_stretch(timing, today)
    if near is None or near.start == best.start:
        return ""
    near_dates = from_to(near.start, near.end)
    best_dates = from_to(best.start, best.end)
    margin = ""
    if best.average - near.average < CLOSE_MARGIN:
        margin = ", by a small margin,"
    choices = [
        f"Your Vedic chart's nearest good stretch: {near_dates}; strongest"
        f"{margin} {best_dates}.",
        f"Your Vedic chart's nearest good stretch: {near_dates}; strongest "
        f"{best_dates}.",
        f"Your Vedic chart: nearest good stretch {near_dates}; strongest "
        f"{best_dates}.",
    ]
    for line in choices:
        if len(line) <= LONGEST_POINT:
            return line
    return ""


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in four to six short lines.

    Four lines are always there: the numbers, the name, the coming personal
    year and the strongest stretch of the birth chart. When the strongest
    stretch is more than FAR_STRONGEST months away and a nearer good stretch
    exists, that line names both. The rest fill up to six, in this order:
    the compared spellings, a new mahadasha, the line on the next twelve
    months (when the strongest stretch is not open or near and the timing
    line does not name the nearer stretch already), the phone and house and
    the low-support line.
    """
    birth = facts["birth"]
    year = facts["years"][1]
    book = facts["book"]
    timing = book["timing"]
    single = facts["name_number"].single
    name = facts["name"]
    if facts["business"]:
        name_point = (
            f"The business name {name} gives the number {single}: "
            f"{facts['name_match']} for your {birth}."
        )
    else:
        name_point = (
            f"{name} gives the number {single}, which is "
            f"{facts['name_match']} for your {birth}."
        )
    if birth == FIVE and single == FIVE:
        name_point = (
            f"{'The business name ' if facts['business'] else ''}{name} gives "
            "the number 5, your own number."
        )
    month_text = NUMBERS[year["number"]].month
    first = [
        f"Your birth number is {birth}, linked with "
        f"{with_the(NUMBERS[birth].planet)}, and your destiny number is "
        f"{facts['full']}.",
        name_point,
    ]
    both = nearest_and_strongest_point(facts)
    later = [
        f"{year['year']} is a personal year {year['number']} for you: "
        f"{month_text[0].lower()}{month_text[1:]}",
        both or chart_point(facts),
    ]
    extra = [compared_point(facts)]
    extra.extend(maha_change_points(book))
    # When the strongest stretch is open or near, chart_point says it all;
    # when the nearer stretch is in the timing line, so does that line.
    if not both and not strongest_is_soon(timing, book["today"]):
        extra.append(next_year_line(
            timing, book["today"], book, book["topic"].names, short=True
        ))
    extra.append(checked_point(facts))
    if low_support_line(timing, book["topic"].names):
        extra.append(LOW_SUPPORT_POINT)
    room = MOST_KEY_POINTS - len(first) - len(later)
    chosen = []
    for line in extra:
        if line and len(chosen) < room and len(line) <= LONGEST_POINT:
            chosen.append(line)
    return first + chosen + later


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the planets to mark in the birth chart."""
    lords = {}
    for house in facts["book"]["houses"]:
        lords[house["house"]] = house["lord"]
    return pick_focus([
        (lords[1], "rules your 1st house of self"),
        ("Mercury", "is the planet of speech"),
        (lords[2], "rules your 2nd house of speech"),
        (lords[10], "rules your 10th house of public name"),
        (lords[3], "rules your 3rd house of messages"),
    ])


def highlight_note(facts: dict) -> str:
    """Gives the line under the main number at the top of the report."""
    friendly = numbers_that(facts["birth"], FRIENDLY)
    planet = start_with_the(NUMBERS[facts["birth"]].planet)
    if len(friendly) == 9:
        return f"{planet}. Goes with every number"
    return f"{planet}. Friendly numbers: {list_text(friendly)}"


def number_reasons(facts: dict) -> list[dict]:
    """Says why the planets of the two numbers of the birth date open the
    chapter on remedies."""
    reasons = []
    for name, number in (
        ("birth", facts["birth"]), ("destiny", facts["full"])
    ):
        planet = NUMBERS[number].planet
        reasons.append(reason(
            planet, "Your numbers",
            f"Indian numerology, a modern custom, links your {name} number "
            f"{number} with {with_the(planet)}.",
        ))
    return reasons


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, key points, drawings and sections.

    Of the shared Vedic chapters only the dates are kept: the windows, the
    periods now, the changes ahead, the sky and the twelve months, all in
    one chapter, WHEN. The planets, houses and D9 chapters are left out.
    """
    answer = [
        answer_section(facts), checks_section(facts), traditions_section(),
    ]
    numbers = [
        birth_section(facts), birth_meaning_section(facts),
        date_section(facts), date_meaning_section(facts),
        together_section(facts), nine_section(),
    ]
    name = [name_section(facts)]
    words = words_section(facts)
    if words:
        name.append(words)
    name += [
        spelling_section(facts), phone_section(facts), house_section(facts),
    ]
    compare = [
        compare_section(facts), things_section(facts),
        worksheet_section(facts),
    ]
    years = [
        cycle_section(facts), year_now_section(facts),
        years_after_section(facts), months_section(facts),
        dates_section(facts),
    ]
    fits = [
        fits_section(facts), people_section(facts), fits_days_section(facts),
    ]

    drawings = [
        zones_scene(facts), date_scene(facts), letters_scene(facts),
        name_scene(facts), compare_scene(facts), cycle_scene(facts),
        dates_scene(facts), friends_scene(facts),
    ]
    when_sections, when_drawings = when_chapter(facts["book"])
    year_sections, year_drawings = year_chapter(facts["book"])
    sections = [
        *chapter(ANSWER, answer),
        *chapter(NUMBERS_CHAPTER, numbers),
        *chapter(NAME_CHAPTER, name),
        *chapter(COMPARE_CHAPTER, compare),
        *chapter(YEARS_CHAPTER, years),
        *chapter(WHEN, [
            bridge_section(facts), *when_sections, *year_sections,
        ]),
        *chapter(FITS, fits), *questions_chapter(facts["book"]),
        *remedies_chapter(
            "numerology", facts["book"], number_reasons(facts),
            whose="your numbers and your chart", listed=False,
            strength_table=False,
        ),
        *chapter(METHOD_CHAPTER, method_sections(facts)),
    ]
    # The numbers come from the birth date and the typed name, so no section
    # goes to an AI service. The whole report keeps its standard wording.
    for item in sections:
        item["rewrite"] = False
    return {
        "highlight": {
            "small": "Your main number", "big": str(facts["birth"]),
            "note": highlight_note(facts),
        },
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": numbers_scene(facts),
        "more_graphics": drawings + when_drawings + year_drawings,
        "sections": sections,
    }


REPORT = ReportType(
    id="numerology",
    icon="number",
    title="Numerology Report",
    subtitle="Your birth, destiny and name numbers, and a check of your name "
             "spelling, phone and house number",
    group="Self & Destiny",
    promise="Your numbers, and what they say about your name.",
    details="Your birth, destiny and name numbers with every sum shown, for "
            "your own name or a business name, with up to four spellings of "
            "your choice compared side by side. A search for natural "
            "spellings with a friendly number. Many names have none, and the "
            "report then says so plainly. A check of your phone and house "
            "number, your personal years and months, your next strongest "
            "dates, and one chapter from your birth chart on when a name "
            "tends to carry.",
    calculated="the numbers of the date, the name, the spellings, the phone "
               "and the house, the matching numbers and dates, and, from the "
               "birth chart, the dasha periods and time windows",
    calculate=calculate,
    build_text=build_text,
    price=MIDDLE_PRICE,
    method_label="A separate tradition",
    method_note="Numerology is not part of Vedic astrology and is not proven "
                "by science. It only adds up letters and digits. This report "
                "follows one system, the letter values called Chaldean, as "
                "printed by Cheiro. The time windows from your birth chart "
                "stand in a chapter of their own.",
    charts=("d1",),
    inside=(
        "Birth, destiny and name numbers, every sum shown",
        "Your own or a business name, up to four spellings compared",
        "Natural spellings with a friendly number, if any exist",
        "Phone and house number check, and a worksheet",
        "Personal years, months and your next strongest dates",
    ),
    needs="numbers",
    pages=41,  # the median of 9 random charts; the sample has 40
    graphics=14,
)
