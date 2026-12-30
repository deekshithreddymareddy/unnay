"""Checks on the topic tags of the meaning tables (sentence_tags.py).

A book keeps only the sentences whose tags it names. These tests check that
every sentence gets a result, that the hand-made overrides still match the
tables, that pick() never leaves a sentence leaning on one that was dropped,
and how much of each table a book loses.

Run it alone to print the share of empty entries:
    python tests/test_sentence_tags.py
"""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vama.meanings import sentence_tags as st  # noqa: E402
from vama.meanings.lord_in_house import LORD_IN_HOUSE  # noqa: E402
from vama.meanings.nakshatras import NAKSHATRA_MEANINGS  # noqa: E402
from vama.meanings.planet_in_house import PLANET_IN_HOUSE  # noqa: E402
from vama.meanings.planet_in_sign import PLANET_IN_SIGN  # noqa: E402
from vama.meanings.signs import SIGN_MEANINGS  # noqa: E402
from vama.meanings.transits import (  # noqa: E402
    FROM_LAGNA, FROM_MOON, PASSING,
)

# The keeps of the books (PLAN 1.3): marriage books, work books, and the
# books that keep general sentences only.
KEEPS_SETS = (
    frozenset({"love", "home"}),
    frozenset({"work", "money"}),
    frozenset(),
)
TWO_TAG_SETS = KEEPS_SETS[:2]


def meaning_texts(table: dict) -> list[str]:
    """Takes a table of Meaning entries. Gives every "means" text."""
    return [entry.means for row in table.values() for entry in row.values()]


def helps_texts() -> list[str]:
    """Gives every "What helps" line of every table."""
    lines = []
    for table in (PLANET_IN_HOUSE, PLANET_IN_SIGN, LORD_IN_HOUSE, FROM_MOON):
        lines.extend(
            entry.helps for row in table.values() for entry in row.values()
        )
    lines.extend(star.helps for star in NAKSHATRA_MEANINGS.values())
    return lines


def table_texts() -> dict[str, list[str]]:
    """Gives {name: texts} for every text field of every table."""
    stars = NAKSHATRA_MEANINGS.values()
    signs = SIGN_MEANINGS.values()
    return {
        "PLANET_IN_HOUSE": meaning_texts(PLANET_IN_HOUSE),
        "PLANET_IN_SIGN": meaning_texts(PLANET_IN_SIGN),
        "LORD_IN_HOUSE": meaning_texts(LORD_IN_HOUSE),
        "nakshatra moon": [star.moon for star in stars],
        "nakshatra padas": [pada for star in stars for pada in star.padas],
        "nakshatra way": [star.way for star in stars],
        "sign lagna": [sign.lagna for sign in signs],
        "sign moon": [sign.moon for sign in signs],
        "sign style": [sign.style for sign in signs],
        "sign d9": [sign.d9_lagna for sign in signs],
        "sign d10": [sign.d10_lagna for sign in signs],
        "FROM_MOON": meaning_texts(FROM_MOON),
        "FROM_LAGNA": [text for row in FROM_LAGNA.values()
                       for text in row.values()],
        "PASSING": [text for row in PASSING.values()
                    for text in row.values()],
    }


def all_sentences() -> set[str]:
    """Gives every sentence of every table, the helps lines included."""
    sentences = set()
    for texts in table_texts().values():
        for text in texts:
            sentences.update(st.split_sentences(text))
    for line in helps_texts():
        sentences.update(st.split_sentences(line))
    return sentences


# The highest share of entries that may come back empty for a book with two
# tags. FROM_LAGNA and PASSING are one-line sky notes that are only printed
# when they fit, and d9 and d10 belong to marriage and work books alone:
# their shares are printed only. For a book that keeps general sentences only
# (frozenset()), whole entries on partners or trade go empty by design, so
# those shares are printed and not checked (the book chapters keep one
# general sentence in each section).
MOST_EMPTY = {
    "PLANET_IN_HOUSE": 0.10, "PLANET_IN_SIGN": 0.10, "LORD_IN_HOUSE": 0.10,
    "nakshatra moon": 0.10, "nakshatra padas": 0.10, "nakshatra way": 0.10,
    "sign lagna": 0.10, "sign moon": 0.10, "sign style": 0.10,
    "FROM_MOON": 0.10,
}


def empty_shares(keeps) -> dict[str, tuple[int, int]]:
    """Takes the tags a book keeps. Gives {table: (empty entries, entries)}."""
    shares = {}
    for name, texts in table_texts().items():
        empty = sum(1 for text in texts if not st.pick(text, keeps))
        shares[name] = (empty, len(texts))
    helps = helps_texts()
    left_out = sum(1 for line in helps if not st.fits(line, keeps))
    shares["helps lines"] = (left_out, len(helps))
    return shares


def test_every_sentence_of_every_table_gets_a_tag_result():
    for sentence in all_sentences():
        tags = st.tags_of(sentence)
        assert isinstance(tags, frozenset), sentence
        assert tags <= set(st.TAGS), (sentence, tags)


def test_every_override_is_still_a_table_sentence():
    """An override whose sentence was rewritten would do nothing."""
    sentences = all_sentences()
    for sentence, tags in st.OVERRIDES.items():
        assert sentence in sentences, sentence
        assert tags <= set(st.TAGS), sentence


@pytest.mark.parametrize("sentence, expected", [
    ("You may spend time with old friends.", set()),
    ("Patience can earn trust slowly.", set()),
    ("You project confidence in a crowd.", set()),
    ("Being right can pay a price in goodwill.", set()),
    ("A business partner may join you.", {"work"}),
    ("A love of learning tends to stay with you.", set()),
    ("Your own rest tends to be what you trade away for standing.", set()),
    ("Learning tends to pay you back.", set()),
    ("Mars gains strength here.", set()),
])
def test_typical_false_keywords_are_handled(sentence, expected):
    assert st.tags_of(sentence) == expected


@pytest.mark.parametrize("sentence, expected", [
    ("Clients like dealing with you.", {"work"}),
    ("A partner can bring luck.", {"love"}),
    ("Savings may grow slowly.", {"money"}),
    ("Relatives may visit often.", {"home"}),
    ("A quiet house may still be noisy inside your mind.", {"home"}),
    ("The seventh house gives Saturn strength.", set()),
    ("Saturn sits in your 10th house.", set()),
    ("Partners and clients may take steady work.", {"love", "work"}),
])
def test_keywords_find_the_topic(sentence, expected):
    assert st.tags_of(sentence) == expected


def test_pick_keeps_general_sentences_and_drops_others():
    text = ("You like order. Clients trust you. A partner can bring luck. "
            "Savings may grow.")
    assert st.pick(text, {"work"}) == "You like order. Clients trust you."
    assert st.pick(text, {"love", "home"}) == (
        "You like order. A partner can bring luck."
    )
    assert st.pick(text, set()) == "You like order."
    assert st.pick("Clients trust you.", {"love"}) == ""
    assert st.pick("", {"love"}) == ""


def test_pick_drops_a_back_reference_after_a_dropped_sentence():
    text = ("Clients trust you. This can make you calm. They often return. "
            "You like order. This helps.")
    assert st.pick(text, {"love"}) == "You like order. This helps."
    assert st.pick(text, {"work"}) == text


def test_fits_needs_every_sentence_to_fit():
    assert st.fits("Ask a friend for an opinion.", set())
    assert st.fits("Thank a partner for ordinary things.", {"love"})
    assert not st.fits("Thank a partner for ordinary things.", {"work"})
    assert not st.fits("Rest well. Then call a client.", {"love"})


@pytest.mark.parametrize("keeps", KEEPS_SETS, ids=["love-home", "work-money",
                                                   "general"])
def test_pick_never_leaves_a_dangling_back_reference(keeps):
    pattern = st._BACK_REFERENCE
    for texts in table_texts().values():
        for text in texts:
            sentences = st.split_sentences(text)
            kept = st.split_sentences(st.pick(text, keeps))
            for sentence in kept:
                if not pattern.match(sentence):
                    continue
                place = sentences.index(sentence)
                if place == 0:
                    continue
                before = sentences[place - 1]
                position = kept.index(sentence)
                assert position > 0 and kept[position - 1] == before, (
                    keeps, sentence
                )


def test_no_sentence_mixes_marriage_with_clients_or_trade():
    """The rewritten tables give each topic its own sentence (PLAN S2.2)."""
    trade = re.compile(r"\b(?:clients?|customers?|trade|business)\b", re.I)
    for sentence in all_sentences():
        if "love" in st.tags_of(sentence):
            assert not trade.search(sentence), sentence


def test_known_bad_lines_are_gone():
    sentences = all_sentences()
    joined = " ".join(sentences)
    assert "Some time apart often does the bond good." not in sentences
    assert "Shared plans for travel or quiet time can do the bond good." in (
        sentences
    )
    assert "Partners and clients can be a source of cost" not in joined
    assert "second try" not in joined
    assert ("Outer quarrels you tend to settle firmly and quickly."
            in sentences)


@pytest.mark.parametrize("keeps", TWO_TAG_SETS, ids=["love-home",
                                                     "work-money"])
def test_a_two_tag_book_keeps_most_of_each_table(keeps):
    shares = empty_shares(keeps)
    for name, most in MOST_EMPTY.items():
        empty, total = shares[name]
        assert empty <= most * total, (sorted(keeps), name, empty, total)


def test_general_book_shares_are_printed():
    """A general-only book loses whole entries by design: print, not check.

    Run pytest with -s, or this file alone, to see the numbers.
    """
    shares = empty_shares(frozenset())
    for name, (empty, total) in shares.items():
        print(f"general only: {name:18} {empty:4} of {total:4} empty")
    assert all(total for _empty, total in shares.values())


def print_shares() -> None:
    """Prints the share of empty entries for every book's keeps."""
    for keeps in KEEPS_SETS:
        print("keeps", sorted(keeps) or "general only")
        for name, (empty, total) in empty_shares(keeps).items():
            print(f"  {name:18} {empty:4} of {total:4} = {empty / total:4.0%}")


if __name__ == "__main__":
    print_shares()
