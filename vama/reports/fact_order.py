"""Compares the facts in a text by the AI with the facts in its draft.

The rule is simple and strict. Read from start to end, both texts must name the
same facts in the same order: dates, numbers, houses, planets, signs, yogas and
a few words such as "strong". Then no fact can be new, lost, changed or given
to another planet by swapping two names.

Two kinds of facts also keep the word they belong to:
- A house keeps the word "rules" or "aspects".
- A percentage keeps its side, such as "business" or "job".

A text that changes the order is refused even if it is true. Then the buyer
gets the draft, which is always true.
"""

import calendar
import re

from ..constants import PLANET_NAMES, RASHIS, SIGNS

# --- Writing numbers in one way --------------------------------------------

_SMALL = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9,
}
_TEENS = {
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19,
}
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}
_ORDINALS = {
    "first": "1st", "second": "2nd", "third": "3rd", "fourth": "4th",
    "fifth": "5th", "sixth": "6th", "seventh": "7th", "eighth": "8th",
    "ninth": "9th", "tenth": "10th", "eleventh": "11th", "twelfth": "12th",
}

_HALVES = re.compile(rf"\b({'|'.join(_SMALL)}) and a half\b", re.I)
_COMPOUND = re.compile(
    rf"\b({'|'.join(_TENS)})[- ]({'|'.join(_SMALL)})\b", re.I
)
# "One" and "two" are also ordinary words ("one of them", "the two of you"),
# so they only count as numbers before a unit.
_LOW_WORD = re.compile(
    r"\b(one|two)(?= (?:percent|per cent|years?|months?|weeks?|days?)\b)"
    r"|\b(two)(?= (?:points?|signals?|rules?|yogas?)\b)", re.I
)
_HIGH_WORD = re.compile(
    rf"\b({'|'.join([*_SMALL, *_TEENS, *_TENS][2:])})\b", re.I
)
# "First", "second" and "third" are also ordinary words ("the second window"),
# so they need "house" or "lord", or "rules", beside them. The others are
# always read as houses.
_HIGH_ORDINALS = (
    "fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth"
)
_ORDINAL_WORD = re.compile(
    rf"\b(?:{_HIGH_ORDINALS})\b"
    r"|\b(?:first|second|third)(?=(?: and \w+)? (?:house|lord))"
    r"|\b(?:first|second|third)"
    rf"(?= and (?:the |your )?(?:{_HIGH_ORDINALS})\b)"
    r"|(?:(?<=rules the )|(?<=rules your )|(?<=lord of the )"
    r"|(?<=lord of your )|(?<=sits in the )|(?<=sits in your ))"
    r"(?:first|second|third)(?=[.,;]| and )",
    re.I,
)


def write_numbers_in_digits(text: str) -> str:
    """Takes a text. Gives it with "seventh house" as "7th house" and so on."""
    values = {**_SMALL, **_TEENS, **_TENS}

    def half(match: re.Match) -> str:
        """Takes "two and a half". Gives "2.5"."""
        return f"{values[match.group(1).lower()]}.5"

    def compound(match: re.Match) -> str:
        """Takes "fifty-seven". Gives "57"."""
        tens, small = match.groups()
        return str(values[tens.lower()] + values[small.lower()])

    def one_word(match: re.Match) -> str:
        """Takes "seven". Gives "7"."""
        return str(values[match.group().lower()])

    text = _HALVES.sub(half, text)
    text = _COMPOUND.sub(compound, text)
    text = re.sub(r"\b(?:a|one) hundred\b", "100", text, flags=re.I)
    text = re.sub(r"\ba dozen\b", "12", text, flags=re.I)
    text = _LOW_WORD.sub(one_word, text)
    text = _HIGH_WORD.sub(one_word, text)
    text = _ORDINAL_WORD.sub(
        lambda match: _ORDINALS[match.group().lower()], text
    )
    text = re.sub(r"(\d) ?(?:percent|per cent)\b", r"\1%", text, flags=re.I)
    text = re.sub(r"(?:\bminus |−)(?=\d)", "-", text, flags=re.I)
    return re.sub(r"\bplus (?=\d)", "+", text, flags=re.I)


# --- Finding the facts ------------------------------------------------------

# Planets are also known by Indian names. The drafts do not use them, so a text
# with one of them is refused.
INDIAN_PLANETS = (
    "Surya", "Chandra", "Mangal", "Budh", "Budha", "Guru", "Shukra", "Shani",
)
YOGA_NAMES = (
    "Gajakesari", "Mahapurusha", "Ruchaka", "Bhadra", "Hamsa", "Malavya",
    "Sasa", "Raja", "Yogakaraka", "Dhana", "Viparita", "Harsha", "Sarala",
    "Vimala", "Neecha", "Budhaditya", "Sunapha", "Anapha", "Durudhara", "Adhi",
    "Amala", "Kemadruma",
)
# Words that say how a planet or a period is.
CONDITIONS = (
    "strong", "medium", "weak", "mild", "steady", "supportive", "exalted",
    "debilitated", "retrograde", "combust", "vargottama", "moolatrikona",
)

_MONTHS = "|".join(list(calendar.month_name)[1:])
_PLANET = "|".join(PLANET_NAMES)
_NAME = "|".join(INDIAN_PLANETS + SIGNS + RASHIS + YOGA_NAMES)

# The first kind that fits is used, so "June 2030" is never read as a number.
# Names need their capital letter: "the sun came out" is not the planet.
_FACT = re.compile(
    rf"(?P<date>\b(?:{_MONTHS}) \d{{4}}\b)"
    r"|(?P<chart>\bD\d+\b)"
    r"|(?P<house>\b\d+(?:st|nd|rd|th)\b)"
    r"|(?P<percent>\b\d+(?:\.\d+)?%)"
    r"|(?P<number>(?:(?<![\w.])[+-])?\d+(?:\.\d+)?)"
    rf"|(?P<planet>\b(?:{_PLANET})\b)"
    rf"|(?P<name>\b(?:{_NAME})\b)"
    r"|(?P<dasha>\b(?i:mahadasha|antardasha)\b)"
    rf"|(?P<condition>\b(?i:{'|'.join(CONDITIONS)})\b)"
)

# What a planet does with a house. A house that a planet sits in, and a house
# that is only named, count as the same.
_HOUSE_WORDS = {
    "rules": r"rule[sd]?|ruling|lords?",
    "": r"sits?|sitting|placed|stands?|passes|in",
    "aspects": r"aspects?|aspecting",
}
# The side that a percentage belongs to.
_SIDES = {
    "business": r"business", "job": r"jobs?",
    "own choice": r"own choice", "family": r"family",
}


def last_word(text: str, words: dict[str, str]) -> str:
    """Takes a text and {name: pattern}. Gives the name that comes last."""
    last = ""
    last_place = -1
    for name, pattern in words.items():
        for match in re.finditer(rf"\b(?:{pattern})\b", text, re.I):
            if match.start() > last_place:
                last = name
                last_place = match.start()
    return last


def house_word(before: str, after: str) -> str:
    """Takes the words before and after a house. Gives what is done with it.

    "The 7th lord" has its word behind it. All others have it before.
    """
    if re.match(r" lords?\b", after):
        return "rules"
    return last_word(before, _HOUSE_WORDS)


def percent_side(before: str, after: str) -> str:
    """Takes the words before and after a percentage. Gives its side.

    It is the one in "29% for business", or else the last one before it.
    """
    for name, pattern in _SIDES.items():
        if re.match(rf" (?:for|to) (?:an? |your )?(?:{pattern})\b", after):
            return name
    return last_word(before, _SIDES)


def split_sentences(text: str) -> list[str]:
    """Takes a text. Gives its sentences."""
    return re.split(r"(?<=[.!?])\s+", " ".join(text.split()))


def find_facts(text: str) -> list[str]:
    """Takes a text. Gives its facts from start to end."""
    facts = []
    for sentence in split_sentences(write_numbers_in_digits(text)):
        for match in _FACT.finditer(sentence):
            kind = match.lastgroup
            fact = match.group()
            if kind in ("dasha", "condition"):
                fact = fact.lower()
            elif kind == "house":
                before = sentence[:match.start()]
                after = sentence[match.end():]
                fact = f"{house_word(before, after)} {fact}".strip()
            elif kind == "percent":
                before = sentence[:match.start()]
                after = sentence[match.end():]
                fact = f"{fact} {percent_side(before, after)}".strip()
            facts.append(fact)
    return facts


def fact_problem(text: str, draft: str) -> str:
    """Takes the new text and its draft. Gives the first difference, or ""."""
    found = find_facts(text)
    wanted = find_facts(draft)
    for place in range(max(len(found), len(wanted))):
        new = found[place] if place < len(found) else "nothing more"
        old = wanted[place] if place < len(wanted) else "nothing more"
        if new != old:
            before = "at the start"
            if place:
                before = f'after "{wanted[place - 1]}"'
            return (
                f'the facts must be the same and in the same order: {before} '
                f'the draft has "{old}" and the new text has "{new}"'
            )
    return ""
