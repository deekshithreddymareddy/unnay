"""Checks on the interpretation tables in vama/meanings.

They are long, so a program looks for gaps, for sentences that occur twice and
for words that this site does not use.
"""

import importlib
import re

import pytest

from vama.constants import DASHA_SEQUENCE, NAKSHATRAS, PLANET_NAMES, SIGNS
from vama.meanings import Meaning
from vama.reports.checks import FORBIDDEN, count_words
from vama.reports.fact_order import split_sentences

HOUSES = tuple(range(1, 13))
SLOW = ("Jupiter", "Saturn", "Rahu", "Ketu")
FAST = ("Sun", "Mercury", "Venus", "Mars")

# The tables describe. They give no orders, no promises and no money advice.
WRONG_TONE = re.compile(
    r"\b(you should|you must|you need to|you have to|you ought to|recommend\w*"
    r"|loans?|invest\w*|stocks?|shares|crypto|quit|resign|guarantee\w*|certain"
    r"|certainly|definitely|surely|destined|destiny|fated|will|always|never"
    r"|danger\w*|beware|warning|ruin\w*|suffer\w*|evil|enem(?:y|ies)|past li\w+"
    r"|karm\w+|pregnan\w+|fertil\w+|childbirth|his|her|he|she|husband|wife"
    r"|caste|native)\b", re.I
)
# No dashes between words, no digits, no curly quotes, no American spelling.
WRONG_FORM = re.compile(
    r"[–—“”‘’;]| - |\d|\b(?:color|favor|honor|labor|behavior|center)\w*\b|  "
)
ONE_HEDGE = re.compile(
    r"\b(?:may|might|can|could|tends?|often|usually|sometimes|seems?|leans?"
    r"|likely|likes?|suggests?|points? to|is said|are said)\b", re.I
)


def table(module: str, name: str):
    """Takes a file and a table in it. Skips the test if it is not there yet."""
    return getattr(importlib.import_module(f"vama.meanings.{module}"), name)


def check_text(where: str, words: str, least: int, most: int) -> None:
    """Takes one text and how long it may be. Fails if something is wrong."""
    assert words == words.strip() and words[0].isupper(), where
    assert words[-1] == ".", where
    found = count_words(words)
    assert least <= found <= most, f"{where}: {found} words"
    for pattern in (FORBIDDEN, WRONG_TONE, WRONG_FORM):
        match = pattern.search(words)
        assert not match, f"{where}: {match.group()!r} in {words!r}"


def check_meaning(where: str, entry: Meaning) -> None:
    """Takes one entry of a table and checks both of its texts."""
    assert isinstance(entry, Meaning), where
    check_text(where, entry.means, 28, 60)
    assert ONE_HEDGE.search(entry.means), f"{where} sounds too sure"
    check_text(f"{where}, helps", entry.helps, 9, 26)


def test_planet_in_house():
    entries = table("planet_in_house", "PLANET_IN_HOUSE")
    assert tuple(entries) == PLANET_NAMES
    for planet in PLANET_NAMES:
        assert tuple(entries[planet]) == HOUSES
        for house in HOUSES:
            check_meaning(f"{planet} in house {house}", entries[planet][house])


def test_planet_in_sign():
    entries = table("planet_in_sign", "PLANET_IN_SIGN")
    assert tuple(entries) == PLANET_NAMES
    for planet in PLANET_NAMES:
        assert tuple(entries[planet]) == SIGNS
        for sign in SIGNS:
            check_meaning(f"{planet} in {sign}", entries[planet][sign])


def test_lord_in_house():
    entries = table("lord_in_house", "LORD_IN_HOUSE")
    assert tuple(entries) == HOUSES
    for ruled in HOUSES:
        assert tuple(entries[ruled]) == HOUSES
        for house in HOUSES:
            check_meaning(f"lord {ruled} in house {house}",
                          entries[ruled][house])


def test_nakshatras():
    stars = table("nakshatras", "NAKSHATRA_MEANINGS")
    assert tuple(stars) == NAKSHATRAS
    for number, name in enumerate(NAKSHATRAS):
        star = stars[name]
        assert star.lord == DASHA_SEQUENCE[number % 9][0], name
        assert star.symbol and star.deity, name
        check_text(f"{name} moon", star.moon, 55, 95)
        check_text(f"{name} helps", star.helps, 9, 26)
        # Goes on after "themes tend to work", such as "through patient care".
        assert 3 <= count_words(star.way) <= 10, name
        assert star.way[0].islower() and star.way[-1].isalpha(), name
        assert len(star.padas) == 4, name
        for pada in star.padas:
            check_text(f"{name} pada", pada, 14, 34)


def test_signs():
    signs = table("signs", "SIGN_MEANINGS")
    assert tuple(signs) == SIGNS
    for name in SIGNS:
        sign = signs[name]
        check_text(f"{name} lagna", sign.lagna, 50, 85)
        check_text(f"{name} moon", sign.moon, 35, 65)
        check_text(f"{name} d9", sign.d9_lagna, 22, 48)
        check_text(f"{name} d10", sign.d10_lagna, 22, 48)
        # Goes on after "the matters of this house tend to move in a way that
        # is", such as "steady, practical and slow to change".
        assert 4 <= count_words(sign.style) <= 13, name
        assert sign.style[0].islower() and sign.style[-1].isalpha(), name


def test_transits():
    from_moon = table("transits", "FROM_MOON")
    from_lagna = table("transits", "FROM_LAGNA")
    passing = table("transits", "PASSING")
    assert tuple(from_moon) == tuple(from_lagna) == SLOW
    assert tuple(passing) == FAST
    for planet in SLOW:
        assert tuple(from_moon[planet]) == HOUSES
        assert tuple(from_lagna[planet]) == HOUSES
        for house in HOUSES:
            where = f"{planet} {house} from the Moon"
            check_meaning(where, from_moon[planet][house])
            check_text(f"{planet} {house} from the lagna",
                       from_lagna[planet][house], 14, 34)
    for planet in FAST:
        assert tuple(passing[planet]) == HOUSES
        for house in HOUSES:
            # Goes on after "Venus enters Aries, your 5th house:".
            words = passing[planet][house]
            assert 5 <= count_words(words) <= 14, f"{planet} {house}"
            assert words[0].islower() and words[-1].isalpha(), words
            assert not WRONG_TONE.search(words), words
            assert not WRONG_FORM.search(words), words
            assert not FORBIDDEN.search(words), words


def all_texts(value) -> list[str]:
    """Takes a table. Gives every text in it."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        value = value.values()
    texts = []
    for item in value:
        texts.extend(all_texts(item))
    return texts


TABLES = (
    ("planet_in_house", "PLANET_IN_HOUSE"), ("planet_in_sign", "PLANET_IN_SIGN"),
    ("lord_in_house", "LORD_IN_HOUSE"), ("nakshatras", "NAKSHATRA_MEANINGS"),
    ("signs", "SIGN_MEANINGS"), ("transits", "FROM_MOON"),
    ("transits", "FROM_LAGNA"), ("transits", "PASSING"),
)


def test_no_sentence_occurs_twice_in_all_tables():
    """One report can use any of them, so they are compared with each other."""
    seen = {}
    for module, name in TABLES:
        for words in all_texts(table(module, name)):
            for sentence in split_sentences(words):
                if len(sentence) > 30:
                    assert sentence not in seen, (name, seen[sentence], sentence)
                    seen[sentence] = name


@pytest.mark.parametrize("module, name", TABLES)
def test_sentences_begin_in_many_ways(module, name):
    """A table in which every entry starts the same reads like a machine."""
    starts = {}
    total = 0
    for words in all_texts(table(module, name)):
        for sentence in split_sentences(words):
            start = " ".join(sentence.split()[:3])
            starts[start] = starts.get(start, 0) + 1
            total += 1
    for start, count in starts.items():
        assert count <= max(4, total * 0.05), f"{start!r} starts {count} times"


# Words that worry about money or the future without giving an action
# (PLAN S2.3). The transit lines are printed next to dated windows, so they
# must stay calm and useful.
TRANSIT_WORRY = re.compile(
    r"\b(?:slip\w*|leak\w*|loss|losses|fog|foggy|reserves?|suspicion\w*"
    r"|suspicious|harsh\w*|bamboo|fruitless)\b|may not stay"
    r"|far away for a time",
    re.I,
)


def test_transit_texts_carry_no_worry_words():
    for name in ("FROM_MOON", "FROM_LAGNA", "PASSING"):
        for words in all_texts(table("transits", name)):
            match = TRANSIT_WORRY.search(words)
            assert not match, f"{name}: {match.group()!r} in {words!r}"
