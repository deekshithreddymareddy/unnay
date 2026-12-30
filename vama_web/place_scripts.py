"""Read an Indian town that was typed in an Indian script.

The list of places has English letters only. Here both spellings are turned
into the consonants that are heard, so "हैदराबाद", "హైదరాబాద్" and
"Hyderabad" all give "hdrbd". Different towns can sound alike, so what is
found this way is only offered, and the person picks (birth_form.py).
"""

import re

from vama.name_letters import LATIN, to_devanagari

FIRST_LETTER, LAST_LETTER = "\u0900", "\u0d7f"  # the Indian scripts
FIRST_TAMIL, LAST_TAMIL = "\u0b80", "\u0bff"
TAMIL_TO_DEVANAGARI = {
    code: code - 0x0b80 + 0x0900 for code in range(0x0b80, 0x0c00)
}
# The dots for an n or m, and the Punjabi one after it is moved.
NASALS = "\u0901\u0902\u0970"
LIP_LETTERS = "पफबभम"
VOWEL_LETTERS = re.compile("[\u0904-\u0914\u0960]")
# Letters that LATIN leaves out, because it reads them as another one.
MORE_LETTERS = {
    "ब": "b", "श": "s", "ळ": "l", "ऴ": "l", "ऱ": "r", "ऩ": "n", "ऋ": "r",
    "\u0943": "r",  # the sign of the vowel ri
    "\u0971": "v",  # the Odia va after it is moved
}
# Spellings of one sound, longer ones first. The big C keeps "ch" apart from
# the c of "Calicut".
ENGLISH_SOUNDS = (
    ("chh", "C"), ("ch", "C"), ("c", "k"), ("C", "c"), ("sh", "s"),
    ("ph", "p"), ("f", "p"), ("q", "k"), ("x", "ks"), ("z", "j"),
)
# The r of "garh", with its dot and as it is often typed without one.
TURNED_R = re.compile("[\u095c\u095d]|[डढ]\u093c|(?<=ग)ढ")
# Tamil has one letter each for k and g, t and d, p and b, and s and ch.
AS_IN_TAMIL = str.maketrans("gdbjs", "ktpcc")


def in_indian_script(text: str) -> bool:
    """Takes typed text. Gives True if a letter of it is in Indian script."""
    return any(FIRST_LETTER <= letter <= LAST_LETTER for letter in text)


def in_tamil(text: str) -> bool:
    """Takes typed text. Gives True if a letter of it is Tamil."""
    return any(FIRST_TAMIL <= letter <= LAST_TAMIL for letter in text)


def heard(consonants: str) -> str:
    """Takes consonants in English letters. Gives them without the breath in
    kh or dh and without doubled ones."""
    plain = consonants[:1] + consonants[1:].replace("h", "")
    return re.sub(r"(.)\1+", r"\1", plain)


def sounds_of_english(name: str) -> str:
    """Takes a name in small English letters. Gives its consonants, with "a"
    in front if it begins with a vowel."""
    text = name.replace(" ", "")
    for letters, sound in ENGLISH_SOUNDS:
        text = text.replace(letters, sound)
    # The w of "Lucknow" is part of the vowel.
    text = re.sub(r"w(?![aeiouy])", "", text).replace("w", "v")
    start = "a" if text[:1] in tuple("aeiou") else ""
    return start + heard(re.sub("[aeiouy]", "", text))


def sounds_of_indian(typed: str, nasal: str = "n") -> str:
    """Takes a name in an Indian script, and how to read the nasal dot where
    it can be n or m, as in "Karimnagar". Gives its consonants in the same
    way as sounds_of_english."""
    text = to_devanagari(typed.strip().translate(TAMIL_TO_DEVANAGARI))
    text = TURNED_R.sub("र", text)
    found = ""
    for place, letter in enumerate(text):
        if letter in NASALS:
            after = text[place + 1:place + 2]
            found += "m" if not after or after in LIP_LETTERS else nasal
        elif letter == "य":
            continue  # y counts as a vowel in English too
        else:
            found += MORE_LETTERS.get(letter) or LATIN.get(letter, "")
    found = found.replace("chh", "c").replace("ch", "c").replace("sh", "s")
    start = "a" if VOWEL_LETTERS.match(text) else ""
    return start + heard(found)
