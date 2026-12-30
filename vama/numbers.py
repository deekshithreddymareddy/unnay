"""Numerology: the numbers of a name, a date, a phone and a house.

This is not Vedic astrology and uses no planet positions. One system only: the
letter values that are called Chaldean, as printed in Cheiro's Book of Numbers
(London, Herbert Jenkins). The page numbers below are from that book. What comes
from elsewhere is marked:

- The number of the full date (bhagyank) is later Indian practice.
- Personal years are a modern method (Ariel Yvon Taylor, Numerology Made Plain,
  1926, page 68). Personal months follow the same idea; no old source is known.
- Counting a phone number is a modern custom.
- The search for other spellings is our own. The idea of changing a letter is
  Cheiro's (pages 88, 93 and 123).

Nothing here is a fact about a person. It is a sum of letters and digits.
"""

import calendar
import re
import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import combinations

# --- Letters ---------------------------------------------------------------

# Page 70. No letter has the value 9.
LETTERS_OF_VALUE = {
    1: "AIJQY", 2: "BKR", 3: "CGLS", 4: "DMT", 5: "EHNX", 6: "UVW", 7: "OZ",
    8: "FP",
}


def values_by_letter() -> dict[str, int]:
    """Turns the table round. Gives {"A": 1, "B": 2} and so on."""
    values = {}
    for value, letters in LETTERS_OF_VALUE.items():
        for letter in letters:
            values[letter] = value
    return values


LETTER_VALUES = values_by_letter()

# Letters that do not fall apart into a plain letter and an accent.
SPECIAL_LETTERS = {
    "ß": "ss", "ø": "o", "æ": "ae", "œ": "oe", "ł": "l", "đ": "d", "ð": "d",
    "þ": "th", "ı": "i",
}
APOSTROPHES = "'’‘`´ʼ"
SEPARATORS = " .,-‐‑–"
TITLES = ("mr", "mrs", "ms", "miss", "dr", "prof", "smt")
MOST_WORDS = 6
MOST_LETTERS = 40

NAME_EMPTY = "Please write the name that should be checked."
NAME_NOT_LATIN = (
    "This method counts English letters. Please write the name in English "
    "letters, as you usually spell it."
)
NAME_DIGITS = "Please write the name with letters only, without numbers."
NAME_SYMBOLS = (
    "Please use only letters, spaces, dots, hyphens and apostrophes in the "
    "name."
)
NAME_TOO_LONG = (
    f"Please write the name in at most {MOST_WORDS} words and {MOST_LETTERS} "
    "letters."
)


def plain_letters(text: str) -> str:
    """Takes a piece of a name. Gives it in the letters a to z.

    Accents and apostrophes disappear: "José" gives "jose". Raises ValueError
    for letters of other scripts, for digits and for symbols.
    """
    text = unicodedata.normalize("NFC", text).casefold()
    result = []
    for letter in text:
        letter = SPECIAL_LETTERS.get(letter, letter)
        for part in unicodedata.normalize("NFKD", letter):
            if "a" <= part <= "z":
                result.append(part)
                continue
            if part in APOSTROPHES:
                continue
            kind = unicodedata.category(part)
            is_accent = unicodedata.name(part, "").startswith("COMBINING")
            if kind == "Mn" and is_accent:
                continue
            if kind[0] in "LM":
                raise ValueError(NAME_NOT_LATIN)
            if kind[0] == "N":
                raise ValueError(NAME_DIGITS)
            raise ValueError(NAME_SYMBOLS)
    return "".join(result)


def split_name(text: str) -> list[str]:
    """Takes a name. Gives its words and what stands between them, in order.

    "Anne-Marie Rao" gives "Anne", "-", "Marie", " ", "Rao". Every second piece
    is a word.
    """
    return re.split(f"([{re.escape(SEPARATORS)}]+)", text)


def clean_name(text: str) -> str:
    """Takes a typed name. Gives it tidied up, ready to be shown and counted.

    Extra spaces and titles such as "Dr." are removed. The web form can call
    this before anybody pays: it raises ValueError with a message for the
    visitor if the name has no English letters or cannot be counted.
    """
    text = unicodedata.normalize("NFC", text)
    for apostrophe in APOSTROPHES:
        text = text.replace(apostrophe, "'")
    text = " ".join(text.split()).strip(SEPARATORS + "'")

    # Each word is read here, so that a wrong letter is found at once.
    pieces = split_name(text)
    words = []
    for word in pieces[::2]:
        words.append(plain_letters(word))
    while len(words) > 1 and words[0] in TITLES:
        words = words[1:]
        pieces = pieces[2:]

    letters = "".join(words)
    if not letters:
        raise ValueError(NAME_EMPTY)
    if len(words) > MOST_WORDS or len(letters) > MOST_LETTERS:
        raise ValueError(NAME_TOO_LONG)
    if "" in words:
        raise ValueError(NAME_SYMBOLS)
    return "".join(pieces)


def name_words(name: str) -> list[str]:
    """Takes a name. Gives its words in capitals: ["ANNE", "MARIE", "RAO"]."""
    words = []
    for word in split_name(clean_name(name))[::2]:
        words.append(plain_letters(word).upper())
    return words


# --- Adding up -------------------------------------------------------------

def digit_sum(number: int) -> int:
    """Takes a number. Gives the sum of its digits: 27 gives 9."""
    total = 0
    for digit in str(number):
        total += int(digit)
    return total


def reduce_number(number: int) -> int:
    """Takes a number from 1 up. Gives the single digit, 1 to 9 (page 35).

    11 and 22 become 2 and 4. Keeping them as "master numbers" belongs to
    another system.
    """
    if number < 1:
        raise ValueError("Only numbers from 1 up have a single digit")
    while number > 9:
        number = digit_sum(number)
    return number


@dataclass(frozen=True)
class WordNumber:
    """One word of a name with its letters added up."""

    word: str  # in capitals
    total: int
    single: int


@dataclass(frozen=True)
class NameNumber:
    """A whole name in numbers."""

    words: tuple[WordNumber, ...]
    total: int  # 17 for John Smith
    single: int


def name_number(words: list[str]) -> NameNumber:
    """Takes words in capitals. Gives the number of the name.

    Each word becomes a single digit first, and these are added (pages 71, 72,
    86 and 87). A name of one word keeps the sum of its letters.
    """
    parts = []
    for word in words:
        total = 0
        for letter in word:
            total += LETTER_VALUES[letter]
        parts.append(WordNumber(word, total, reduce_number(total)))
    if len(parts) == 1:
        total = parts[0].total
    else:
        total = 0
        for part in parts:
            total += part.single
    return NameNumber(tuple(parts), total, reduce_number(total))


def birth_number(born: date) -> int:
    """Takes a birth date. Gives the number of the day (pages 35 and 90)."""
    return reduce_number(born.day)


def full_date_total(born: date) -> int:
    """Takes a birth date. Gives the sum of all its digits.

    Its single digit is the destiny number or bhagyank. This is later Indian
    practice. Cheiro keeps day, month and year apart (page 93).
    """
    return digit_sum(born.day) + digit_sum(born.month) + digit_sum(born.year)


# --- House and phone -------------------------------------------------------

MOST_HOUSE_DIGITS = 12
MOST_HOUSE_LETTERS = 40
PHONE_DIGITS = 10

HOUSE_NO_DIGIT = (
    "Please write a house number with at least one digit from 1 to 9, or "
    "leave the field empty."
)
HOUSE_TOO_LONG = (
    "Please write only the number of the house or flat, without the street "
    "and the PIN code."
)
PHONE_WRONG = (
    "Please write the phone number with its 10 digits, or leave the field "
    "empty."
)


def only_digits(text: str) -> str:
    """Takes a text. Gives its digits as 0 to 9, also those of other scripts."""
    digits = []
    for letter in text:
        value = unicodedata.decimal(letter, None)
        if value is not None:
            digits.append(str(value))
    return "".join(digits)


def house_digits(text: str) -> str:
    """Takes a typed house number. Gives its digits: "12-B/4" gives "124".

    Letters are ignored, as is usual today. An empty field gives "". Raises
    ValueError with a message for the visitor if there is nothing to add up.
    The web form can call this before anybody pays.
    """
    text = " ".join(text.split())
    if not text:
        return ""
    digits = only_digits(text)
    if len(digits) > MOST_HOUSE_DIGITS or len(text) > MOST_HOUSE_LETTERS:
        raise ValueError(HOUSE_TOO_LONG)
    if not digits.strip("0"):
        raise ValueError(HOUSE_NO_DIGIT)
    return digits


def sum_of_digits(digits: str) -> int:
    """Takes digits as text. Gives their sum: "221" gives 5."""
    total = 0
    for digit in digits:
        total += int(digit)
    return total


def phone_facts(text: str) -> dict | None:
    """Takes a typed phone number. Gives {"total": 45, "last": "10"}.

    Only these two are ever kept, so the number cannot be read from a report.
    The code of India and a leading 0 are left out, because everybody shares
    them. An empty field gives None. Anything that is not a number with ten
    digits raises ValueError with a message for the visitor.
    """
    text = text.strip()
    if not text:
        return None
    if not re.fullmatch(r"\+?[\d\s().\-]+", text):
        raise ValueError(PHONE_WRONG)
    digits = only_digits(text)
    if digits.startswith("0091") and len(digits) == PHONE_DIGITS + 4:
        digits = digits[4:]
    elif digits.startswith("91") and len(digits) == PHONE_DIGITS + 2:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == PHONE_DIGITS + 1:
        digits = digits[1:]
    if len(digits) != PHONE_DIGITS or not digits.strip("0"):
        raise ValueError(PHONE_WRONG)
    return {"total": sum_of_digits(digits), "last": digits[-2:]}


# --- Which numbers match ---------------------------------------------------

FRIENDLY = "friendly"
NEUTRAL = "neutral"
LESS = "less matching"


@dataclass(frozen=True)
class Match:
    """Which numbers go with one birth number.

    Each dictionary has the number and where Cheiro says so. A number that is
    in none of them is neutral: he says nothing clear about the pair.
    """

    friendly: dict[int, str]
    less: dict[int, str]


EVERY_NUMBER = "goes with all numbers, p. 149"

MATCHES = {
    1: Match(
        {1: "your own number", 2: "pages 34 and 38", 4: "pages 34 and 38",
         5: EVERY_NUMBER, 7: "pages 34 and 38"}, {},
    ),
    2: Match(
        {1: "pages 34 and 40", 2: "your own number", 4: "pages 34 and 40",
         5: EVERY_NUMBER, 7: "pages 34 and 40"},
        {8: "page 136", 9: "page 138"},
    ),
    3: Match(
        {3: "your own number", 5: EVERY_NUMBER, 6: "pages 43 and 44",
         9: "pages 43 and 44"}, {},
    ),
    4: Match(
        {1: "pages 46 and 47", 2: "pages 46 and 47", 3: "pages 91 and 132",
         5: EVERY_NUMBER, 6: "pages 91 and 132", 7: "pages 46 and 47"},
        {8: "pages 91 and 133", 9: "page 92"},
    ),
    5: Match(
        {1: "pages 49 and 149", 2: "pages 49 and 149", 3: "pages 49 and 149",
         4: "pages 49 and 149", 5: "your own number", 6: "pages 49 and 149",
         7: "pages 49 and 149", 8: "pages 49 and 149", 9: "pages 49 and 149"},
        {},
    ),
    6: Match(
        {3: "pages 52 and 53", 5: EVERY_NUMBER, 6: "your own number",
         9: "pages 52 and 53"}, {},
    ),
    7: Match(
        {1: "pages 55 and 56", 2: "pages 55 and 56", 4: "pages 55 and 56",
         5: EVERY_NUMBER, 7: "your own number"},
        {9: "page 138"},
    ),
    8: Match(
        {1: "pages 91 and 132", 3: "pages 91 and 132", 5: EVERY_NUMBER,
         6: "pages 91 and 132"},
        {2: "page 136, turned round", 4: "pages 90 and 133", 9: "page 92"},
    ),
    9: Match(
        {3: "pages 65 and 66", 5: EVERY_NUMBER, 6: "pages 65 and 66",
         9: "your own number"},
        {2: "page 138", 4: "page 92", 7: "page 138", 8: "page 92"},
    ),
}


def match(birth: int, other: int) -> str:
    """Takes a birth number and another number. Says how the two match.

    Read it only in this direction. The table is not the same the other way
    round, so it is no score for two people.
    """
    if other in MATCHES[birth].friendly:
        return FRIENDLY
    if other in MATCHES[birth].less:
        return LESS
    return NEUTRAL


def match_reason(birth: int, other: int) -> str:
    """Takes the same two numbers. Gives where the book says it."""
    row = MATCHES[birth]
    if other in row.friendly:
        return row.friendly[other]
    if other in row.less:
        return row.less[other]
    if other == birth:
        # 4 and 8: pages 47, 59 and 87 use the own number, pages 91 and 132
        # do not.
        return "the book has two opinions"
    return "nothing clear in the book"


def match_thing(birth: int, other: int) -> str:
    """The same for a house or a phone, with one exception.

    Cheiro does not advise a house with the number 4 to somebody of number 1
    (page 90), although the two get on as people. Using this for a phone too
    is our own step.
    """
    if birth == 1 and other == 4:
        return NEUTRAL
    return match(birth, other)


def numbers_that(birth: int, result: str) -> list[int]:
    """Takes a birth number and "friendly" or so. Gives those numbers."""
    found = []
    for number in range(1, 10):
        if match(birth, number) == result:
            found.append(number)
    return found


# --- Dates -----------------------------------------------------------------

# The main number of the dates for each birth number, and the second ones
# (pages 37 to 66, 90, 91, 133 and 134). Days go by their single digit.
DATE_NUMBERS = {
    1: (1, (2, 7)), 2: (2, (1, 4, 7)), 3: (3, (6, 9)), 4: (1, (2, 7)),
    5: (5, ()), 6: (6, (3, 9)), 7: (7, (1, 2, 4)), 8: (8, ()), 9: (9, (3, 6)),
}
# The numbers that Cheiro advises to people of number 4 and 8 (page 91).
ADVISED_FOR_EIGHT = (1, 3, 5, 6)

# The weekdays of each number, from the same chapters. 0 is Monday.
WEEKDAYS = {
    1: (6, 0), 2: (6, 0, 4), 3: (1, 3, 4), 4: (5, 6, 0), 5: (2, 4),
    6: (1, 3, 4), 7: (6, 0), 8: (5, 6, 0), 9: (1, 3, 4),
}


def date_numbers(birth: int, name_single: int) -> tuple[int, tuple[int, ...]]:
    """Takes the birth and the name number. Gives the main and second numbers.

    With birth number 8 the name number is used if it is 1, 3, 5 or 6 (pages
    91, 132 and 134).
    """
    main, second = DATE_NUMBERS[birth]
    if birth == 8 and name_single in ADVISED_FOR_EIGHT:
        main = name_single
    return main, second


@dataclass(frozen=True)
class MonthDays:
    """The days of one month that match."""

    main: tuple[int, ...]
    second: tuple[int, ...]
    strongest: tuple[int, ...]  # main days that fall on a matching weekday


def matching_days(
    birth: int, name_single: int, year: int, month: int
) -> MonthDays:
    """Takes the two numbers and a month. Gives its matching days."""
    main_number, second_numbers = date_numbers(birth, name_single)
    main = []
    second = []
    strongest = []
    for day in range(1, calendar.monthrange(year, month)[1] + 1):
        single = reduce_number(day)
        if single == main_number:
            main.append(day)
            if date(year, month, day).weekday() in WEEKDAYS[main_number]:
                strongest.append(day)
        elif single in second_numbers:
            second.append(day)
    return MonthDays(tuple(main), tuple(second), tuple(strongest))


def next_strongest_days(
    birth: int, name_single: int, today: date, count: int
) -> list[date]:
    """Takes a day. Gives the next main dates on a matching weekday."""
    main_number, _ = date_numbers(birth, name_single)
    found = []
    day = today
    while len(found) < count:
        day += timedelta(days=1)
        if reduce_number(day.day) != main_number:
            continue
        if day.weekday() in WEEKDAYS[main_number]:
            found.append(day)
    return found


def personal_year(born: date, year: int) -> int:
    """Takes a birth date and a year. Gives the number from 1 January on."""
    return reduce_number(
        reduce_number(born.day) + reduce_number(born.month)
        + reduce_number(year)
    )


def personal_month(born: date, year: int, month: int) -> int:
    """Takes a birth date and a month. Gives the number of that month."""
    return reduce_number(personal_year(born, year) + reduce_number(month))


# --- Other spellings -------------------------------------------------------

# The numbers a name may aim at, in three steps. Step one is Cheiro's: the name
# gives the birth number (pages 87 and 93), but 1, 3, 5 or 6 for people of
# number 4 and 8 (pages 91 and 132). The other two are ours: more friendly
# numbers without 4 and 8, and 5 last, because it goes with every number.
NAME_TARGETS = {
    1: ((1,), (2, 7), (5,)), 2: ((2,), (1, 7), (5,)),
    3: ((3,), (6, 9), (5,)), 4: ((1, 3, 5, 6), (2, 7), ()),
    5: ((5,), (1, 3, 6), (2, 7, 9)), 6: ((6,), (3, 9), (5,)),
    7: ((7,), (1, 2), (5,)), 8: ((1, 3, 5, 6), (), ()),
    9: ((9,), (3, 6), (5,)),
}

MOST_SPELLINGS = 3
MOST_CHANGES = 2
MOST_COST = 5
MOST_EXTRA_LETTERS = 2
DOUBLE = "double"  # write the letter twice
ONCE = "once"  # write the double letter once


@dataclass(frozen=True)
class SpellingRule:
    """One natural change of spelling that keeps the sound.

    pattern is read on the word in small letters, and the group x is replaced.
    The lower the cost, the more usual the change is in India. The costs are
    our own judgement.
    """

    pattern: str
    new: str
    cost: int


# i and y, v and w, or i and ee are not here: they never change the number.
SPELLING_RULES = (
    SpellingRule(r"(?P<x>aa)", "a", 1),  # Aarav, Arav
    SpellingRule(  # Rahul, Raahul
        r"^[^aeiou]+(?P<x>a)(?=(?:[^aeiou]|[bcdgkpst]h|[^aeiou][yv])[aeiou])",
        "aa", 2,
    ),
    SpellingRule(  # Imran, Imraan; Akash, Akaash
        r"(?<=[^aeiou])(?P<x>a)(?=(?:[dlmnrst]|sh)$)", "aa", 2,
    ),
    SpellingRule(r"(?<=[^aeiou])(?P<x>a)(?=ksh[aeiou])", "aa", 3),  # Saakshi
    SpellingRule(r"^(?P<x>a)(?=[^aeiou]h?[aeiou])", "aa", 3),  # Asha, Aasha
    SpellingRule(r"(?<=[^aeou])(?P<x>a)$", "aa", 3),  # Priya, Priyaa
    SpellingRule(r"(?<=[^aeiou]a)(?P<x>h)$", "", 1),  # Sarah, Sara
    # No "a becomes ah" at the end of a word (Ashah): few Indian names are
    # written so. Such a spelling is only made from KNOWN_VARIANTS below.
    SpellingRule(r"(?<=[aeiounr])(?P<x>t)(?=[aeiouyr])", "th", 2),  # Geetha
    SpellingRule(r"(?<=[aeiounr])(?P<x>th)(?=[aeiouyr])", "t", 2),  # Kartik
    SpellingRule(r"(?<=[aeiou])(?P<x>t)$", "th", 2),  # Rohit, Rohith
    SpellingRule(r"(?<=[aeiou])(?P<x>th)$", "t", 2),  # Ajith, Ajit
    SpellingRule(r"(?<=[aeioun])(?P<x>d)(?=[aeiouy])", "dh", 2),  # Vidhya
    SpellingRule(r"^(?P<x>d)(?=[aeiou])", "dh", 3),  # Deepak, Dheepak
    SpellingRule(r"^[^aeiou]+(?P<x>u)(?=[^aeiou]a$)", "oo", 2),  # Puja, Pooja
    SpellingRule(r"(?P<x>oo)", "u", 1),  # Pooja, Puja
    SpellingRule(r"(?<=[^aeiou])(?P<x>u)(?=[ln]$)", "oo", 3),  # Varoon
    SpellingRule(r"(?<=[^aeiou])(?P<x>u)$", "oo", 3),  # Madhu, Madhoo
    SpellingRule(r"(?<=[^aeiou])(?P<x>i)(?=l$)", "ie", 3),  # Sunil, Suniel
    SpellingRule(r"(?P<x>ia)", "iya", 1),  # Sonia, Soniya
    SpellingRule(r"(?P<x>iya)", "ia", 2),  # Priya, Pria
    SpellingRule(r"(?<=[^aeiou])(?P<x>au)(?=[^aeiou])", "ou", 2),  # Gourav
    SpellingRule(r"(?<=[^aeiou])(?P<x>au)(?=[^aeiou])", "ow", 3),  # Gowtam
    SpellingRule(r"(?<=[^aeiou])(?P<x>ow)(?=[^aeiou])", "au", 3),  # Gauri
    SpellingRule(r"(?<=[aeiou])(?P<x>ksh)(?=m)", "x", 1),  # Lakshmi, Laxmi
    SpellingRule(r"(?<=[aeiou])(?P<x>x)(?=m)", "ksh", 1),  # Laxmi, Lakshmi
    SpellingRule(r"(?<![sc])(?P<x>c)(?=[aoulrt])", "k", 2),  # Viktor
    SpellingRule(r"(?<=[aeiou])(?P<x>k)$", "ck", 2),  # Kartik, Kartick
    SpellingRule(r"(?<=[aeiou])(?P<x>ck)$", "k", 1),  # Patrick, Patrik
    SpellingRule(r"(?<=[aeiou])(?P<x>f)(?=[aeiou])", "ph", 3),  # Sophia
    SpellingRule(r"(?<=[aeiou])(?P<x>ph)", "f", 3),  # Joseph, Josef
    SpellingRule(  # Rohan, Rohann; not t or s, because Rohitt looks wrong
        r"(?:(?<=^[aeiou])|(?<=[^aeiou][aeiou]))(?P<x>[lmnr])$", DOUBLE, 2,
    ),
    # No doubled letter in the middle of a word (Surresh, Kirran): such
    # spellings look like typing errors to most readers.
    SpellingRule(r"(?<=[^aeiou])(?P<x>a)(?=y$)", "aa", 3),  # Sanjay, Sanjaay
    SpellingRule(r"(?<=[^aeiou])(?P<x>a)(?=y$)", "e", 3),  # Vijay, Vijey
    SpellingRule(  # Siddharth, Sidharth; but Anne stays
        r"(?P<x>dd|kk|ll|mm|nn|pp|rr|ss|tt)(?!e$)", ONCE, 2,
    ),
)

# Names that are holy to many people are never changed.
PROTECTED_WORDS = ("OM", "AUM", "ALLAH", "MUHAMMAD", "MOHAMMAD", "MOHAMMED",
                   "MOHAMED", "MOHD", "MD")

# Whole words that Indians really write in more than one way. A word of a
# group may become any other word of its group. The list is ours, from common
# use; the rules above cannot make these spellings.
KNOWN_VARIANTS = (
    ("LAKSHMI", "LAXMI"),
    ("VENKAT", "VENKATA"),
    ("ROHIT", "ROHITH"),
    ("AKASH", "AAKASH"),
    ("SAI", "SAAI"),
)
# Only for a business or shop name, where the buyer chose to see them: the
# honorific Sri is part of many shop names, and of no person's own name.
BUSINESS_VARIANTS = (
    ("SRI", "SHRI", "SREE", "SHREE"),
)

# A new spelling must not contain a rude or unkind word of English or of an
# Indian language that the old one did not contain.
UNWANTED_PIECES = (
    "anal arse ass bastard bitch bloody boob bum butt cock crap cum cunt damn "
    "dead devil dick die dumb evil fart fat fool fuck hell homo idiot kill mad "
    "moron nazi piss poop porn pussy rape satan sex shit slut suck tit toilet "
    "turd ugly wank whore bhosd bhadw chut chod choot gaand gand gadha haram "
    "hijra jhant kamin kutta kutti kuthi lauda lavda lund maal marja murda "
    "paagal pagal raand rand saala saali suar tatti ullu dengu erri lanja "
    "modda munda pichi puku sulli koothi mayir ootha otha pundai punda sunni "
    "thevdi naayi patti myre thayoli boli sule tika mannish umma shock"
).split()

# How Cheiro speaks of a compound number. It only puts spellings in order and
# is never shown to anybody.
WARM_COMPOUNDS = (10, 15, 17, 19, 21, 23, 24, 27, 32, 33, 36, 37, 41, 42, 45,
                  46, 50)
COOL_COMPOUNDS = (11, 12, 16, 18, 22, 26, 28, 29, 35, 38, 43, 44, 47, 52)


@dataclass(frozen=True)
class Spelling:
    """Another spelling of a name that gives a friendly number."""

    name: str  # the whole name: "Meeraa Rao"
    changes: tuple[str, ...]  # "a becomes aa"
    total: int
    single: int


@dataclass(frozen=True)
class Edit:
    """One change at one place of a word."""

    start: int
    end: int
    old: str
    new: str
    cost: int


def possible_edits(word: str) -> list[Edit]:
    """Takes a word in small letters. Gives every single change of it."""
    edits = []
    for rule in SPELLING_RULES:
        for found in re.finditer(rule.pattern, word):
            old = found.group("x")
            new = rule.new
            if new == DOUBLE:
                new = old * 2
            elif new == ONCE:
                new = old[0]
            start, end = found.span("x")
            edits.append(Edit(start, end, old, new, rule.cost))
    edits.sort(key=lambda edit: (edit.start, edit.end, edit.new))
    return edits


def variant_edits(word: str, business: bool = False) -> list[Edit]:
    """Takes a word in small letters. Gives the whole-word changes of
    KNOWN_VARIANTS, and of BUSINESS_VARIANTS for a business name.

    "venkat" gives one change to "venkata". Each has the lowest cost, because
    people really write the word both ways.
    """
    groups = KNOWN_VARIANTS
    if business:
        groups = KNOWN_VARIANTS + BUSINESS_VARIANTS
    edits = []
    for group in groups:
        if word.upper() not in group:
            continue
        for other in group:
            if other != word.upper():
                edits.append(Edit(0, len(word), word, other.lower(), 1))
    return edits


def fit_together(first: Edit, second: Edit) -> bool:
    """Takes two changes of a word. Gives False if they must not be joined.

    They must not touch, and only one of them may double a letter: Aanill and
    Kallamm do not look like a name any more.
    """
    if second.start <= first.end:
        return False
    both_double = first.new == first.old * 2 and second.new == second.old * 2
    return not both_double


def apply_edits(word: str, edits: tuple[Edit, ...]) -> str:
    """Takes a word and changes. Gives the new word.

    The last change is made first, so that the places of the others stay true.
    """
    for edit in reversed(edits):
        word = word[:edit.start] + edit.new + word[edit.end:]
    return word


def looks_natural(new: str, old: str) -> bool:
    """Takes the new and the old word. Gives False for a spelling we refuse."""
    if re.search(r"(.)\1\1", new):
        return False
    if len(new) > len(old) + MOST_EXTRA_LETTERS:
        return False
    for piece in UNWANTED_PIECES:
        # A piece that was there before must not grow: Shital, Shittal.
        for unwanted in (piece, piece + piece[-1]):
            if unwanted in new and unwanted not in old:
                return False
    return True


def change_words(edit: Edit) -> str:
    """Takes a change. Gives it in words: "a becomes aa"."""
    if not edit.new:
        return f"without the last {edit.old}"
    return f"{edit.old} becomes {edit.new}"


def word_to_change(words: list[str]) -> int | None:
    """Takes the words of a name. Gives the place of the one that may change.

    That is the first full word, usually the person's own name. The last word
    is often the name of a family, so it stays, unless it is the only full one
    ("K. Ramesh"). Initials and holy names stay too.
    """
    full = []
    for place, word in enumerate(words):
        if len(word) > 1:
            full.append(place)
    if len(full) == 1:
        if words[full[0]] in PROTECTED_WORDS:
            return None
        return full[0]
    for place in full[:-1]:
        if words[place] not in PROTECTED_WORDS:
            return place
    return None


def in_style_of(new: str, old: str) -> str:
    """Takes a new word in small letters. Gives it capitals like the old one."""
    if old.isupper():
        return new.upper()
    if old[0].isupper():
        return new.capitalize()
    return new


def compound_order(total: int) -> int:
    """Takes a total. Gives 0, 1 or 2: the spelling with 0 is shown first."""
    if total in WARM_COMPOUNDS:
        return 0
    if total in COOL_COMPOUNDS:
        return 2
    return 1


def other_spellings(
    name: str, birth: int, business: bool = False
) -> list[Spelling]:
    """Takes a name and the birth number. Gives up to three other spellings.

    Each one sounds the same, has at most two small changes in one word, and
    gives a number that goes with the birth number. The same name always gives
    the same list. It can be empty, and for many names it is. business is
    True for a business or shop name: then Sri may also become Shri, Sree or
    Shree.
    """
    name = clean_name(name)
    pieces = split_name(name)
    words = name_words(name)
    place = word_to_change(words)
    if place is None:
        return []
    typed = pieces[place * 2]
    old = words[place].lower()
    if typed.lower() != old:
        return []  # it has an accent or an apostrophe, so it is left alone

    edits = possible_edits(old) + variant_edits(old, business)
    groups = []
    for count in range(1, MOST_CHANGES + 1):
        groups.extend(combinations(edits, count))

    found = {}
    for group in groups:
        if len(group) == 2 and not fit_together(*group):
            continue
        cost = 0
        for edit in group:
            cost += edit.cost
        if cost > MOST_COST:
            continue
        new = apply_edits(old, group)
        if new == old or not looks_natural(new, old):
            continue
        new_words = list(words)
        new_words[place] = new.upper()
        if len("".join(new_words)) > MOST_LETTERS:
            continue  # clean_name would refuse this spelling
        number = name_number(new_words)
        step = target_step(birth, number.single)
        if step is None:
            continue
        new_pieces = list(pieces)
        new_pieces[place * 2] = in_style_of(new, typed)
        spelling = Spelling(
            "".join(new_pieces), tuple(change_words(edit) for edit in group),
            number.total, number.single,
        )
        order = (
            step, cost, compound_order(number.total), len(group),
            spelling.name,
        )
        # Two ways can lead to the same spelling. The simpler one counts.
        if spelling.name not in found or order < found[spelling.name][0]:
            found[spelling.name] = (order, spelling, set(group))

    # A spelling that only adds a second change to one already taken waits.
    chosen = []
    waiting = []
    taken = []
    for _, spelling, group in sorted(found.values(), key=lambda row: row[0]):
        is_longer_form = False
        for other in taken:
            if other < group:
                is_longer_form = True
        if is_longer_form:
            waiting.append(spelling)
        else:
            chosen.append(spelling)
            taken.append(group)
    return (chosen + waiting)[:MOST_SPELLINGS]


def target_step(birth: int, single: int) -> int | None:
    """Takes a name number. Gives 0, 1 or 2 if a name may aim at it."""
    for step, numbers in enumerate(NAME_TARGETS[birth]):
        if single in numbers:
            return step
    return None


def target_numbers(birth: int) -> list[int]:
    """Takes a birth number. Gives all numbers a name may aim at, best first."""
    numbers = []
    for step in NAME_TARGETS[birth]:
        numbers.extend(step)
    return numbers


def is_honorific(word: str) -> bool:
    """True for Sri, Shri, Sree or Shree, in any case."""
    return word.upper() in BUSINESS_VARIANTS[0]


def business_choices(typed: list[str]) -> list[list[int]]:
    """Takes the typed words of a business name. Gives the places of the
    words of its shorter forms.

    Nobody calls a shop just "Sri", so a lone honorific is never a form.
    Without its leading honorifics the name is one form ("Sai Enterprises");
    the first word after them is another ("Sai"), if more words follow.
    """
    first = 0
    while first < len(typed) and is_honorific(typed[first]):
        first += 1
    rest = list(range(first, len(typed)))
    choices = []
    if first and rest:
        choices.append(rest)
    if len(rest) > 1:
        choices.append(rest[:1])
    return choices


def shorter_forms(
    name: str, birth: int, every: bool = False, business: bool = False
) -> list[Spelling]:
    """Takes a name. Gives shorter forms of it that match, without new letters.

    These are the first word, the last word, and the two together (Cheiro,
    pages 71 to 73 and 77). For a business name (business=True) they are the
    name without a leading Sri, Shri, Sree or Shree and its first word after
    that (see business_choices). every=True gives them whether they match or
    not, for a table that compares them.
    """
    name = clean_name(name)
    typed = split_name(name)[::2]
    words = name_words(name)
    if len(words) == 1:
        return []
    choices = [[0], [len(words) - 1]]
    if len(words) > 2:
        choices.append([0, len(words) - 1])
    if business:
        choices = business_choices(typed)
    forms = []
    for places in choices:
        if len(words[places[0]]) == 1:
            continue  # one letter is no name
        number = name_number([words[place] for place in places])
        if not every and target_step(birth, number.single) is None:
            continue
        shown = " ".join(typed[place] for place in places)
        forms.append(Spelling(shown, (), number.total, number.single))
    return forms


def helpful_initials(single: int, birth: int) -> list[tuple[int, str]]:
    """Takes the name number. Gives initials that would lead to a match.

    Each row has the new number and the letters: (1, "FP"). An extra initial
    is Cheiro's own example, John C. Smith (page 88).
    """
    rows = []
    for target in target_numbers(birth):
        value = (target - single) % 9
        if value == 0:
            continue  # the name has this number already
        rows.append((target, LETTERS_OF_VALUE[value]))
    return rows
