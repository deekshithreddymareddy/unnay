# SPDX-License-Identifier: AGPL-3.0-or-later
"""The birth star that belongs to the first sound of a name.

Panchangs print a table, the Avakahada chakra, with one sound for each quarter
(pada) of each nakshatra. A child was named with the sound of its birth star,
so the first sound of such a name leads back to the star.

The table is built here as the panchangs describe it: four rows of five
letters, each letter with the vowels a, i, u, e and o, counted from Krittika.
After ku, pu, bhu and du stand three letters that count with every vowel. That
makes 112 sounds for 28 stars, because the old list also counts Abhijit. Its
four sounds, ju, je, jo and kha, are read as Shravana, as lists with 27 stars
do. Both stand in Makara.

read_name takes a name in English letters or in an Indian script and gives the
sounds it can begin with. English letters leave some of them open: "Tina" and
"Tilak" begin with two different letters. Then every choice is given, and the
person who knows the name decides. The customs used here:
- short and long vowels count as one, ai as e and au as o;
- of two consonants together only the first counts, with the vowel a;
- b counts as v;
- sh is read as the letter of Hasta in some lists and as s in others, so both
  are given.
"""

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache

from .matching import MoonPlace, place_of_pada

ROWS = ("अवकहड", "मटपरत", "नयभजख", "गसदचल")
VOWELS = "aiueo"
# After the vowel u of the first letter stand the other three.
SINGLE_LETTERS = {"क": "घङछ", "प": "षणठ", "भ": "धफढ", "द": "थझञ"}

# How each letter is written in English letters. Doubled ones are spoken with
# the tongue turned back, and have a name of their own in addresses.
LATIN = {
    "अ": "", "व": "v", "क": "k", "ह": "h", "ड": "dd",
    "म": "m", "ट": "tt", "प": "p", "र": "r", "त": "t",
    "न": "n", "य": "y", "भ": "bh", "ज": "j", "ख": "kh",
    "ग": "g", "स": "s", "द": "d", "च": "ch", "ल": "l",
    "घ": "gh", "ङ": "ng", "छ": "chh", "ष": "sh", "ण": "nn", "ठ": "tth",
    "ध": "dh", "फ": "ph", "ढ": "ddh", "थ": "th", "झ": "jh", "ञ": "ny",
}
SHOWN_AS = {"dd": "d", "tt": "t", "nn": "n", "tth": "th", "ddh": "dh"}
FULL_VOWELS = {"a": "अ", "i": "इ", "u": "उ", "e": "ए", "o": "ओ"}
VOWEL_SIGNS = {"a": "", "i": "ी", "u": "ू", "e": "े", "o": "ो"}

FIRST_STAR = 2  # Krittika
ABHIJIT = 19  # counted from Krittika
SHRAVANA = 21


@dataclass(frozen=True)
class Sound:
    """One sound of the table with the quarter of the star it belongs to."""
    id: str  # such as "ra" or "tta"
    letter: str  # such as "रा"
    text: str  # such as "Ra"
    moon: MoonPlace


def star_of_place(place: int) -> int:
    """Takes a place in the list of 28 stars from Krittika, from 0. Gives the
    number of the nakshatra, 0 = Ashwini. Abhijit counts as Shravana."""
    if place == ABHIJIT:
        return SHRAVANA
    if place > ABHIJIT:
        place -= 1
    return (place + FIRST_STAR) % 27


def letters_in_order() -> list[tuple[str, str]]:
    """Gives the 112 sounds as (letter, vowel), from Krittika on."""
    found = []
    for row in ROWS:
        for letter in row:
            for vowel in VOWELS:
                found.append((letter, vowel))
                if vowel == "u":
                    for single in SINGLE_LETTERS.get(letter, ""):
                        found.append((single, "a"))
    return found


@lru_cache(maxsize=1)
def sounds() -> dict[str, Sound]:
    """Gives the whole table, {id: Sound}, from Krittika on."""
    table = {}
    for number, (letter, vowel) in enumerate(letters_in_order()):
        place, quarter = divmod(number, 4)
        latin = LATIN[letter]
        written = FULL_VOWELS[vowel]
        if letter != "अ":
            written = letter + VOWEL_SIGNS[vowel]
        sound_id = latin + vowel
        table[sound_id] = Sound(
            sound_id, written,
            (SHOWN_AS.get(latin, latin) + vowel).capitalize(),
            place_of_pada(star_of_place(place), quarter + 1),
        )
    return table


def sounds_of_star(star: int) -> tuple[Sound, ...]:
    """Takes a nakshatra, 0 = Ashwini. Gives its four sounds, pada by pada.
    Shravana has those of its own row, not those of Abhijit."""
    own = {}
    for sound in sounds().values():
        if sound.moon.star == star:
            # Abhijit stands before Shravana, so the later row stays.
            own[sound.moon.pada] = sound
    return tuple(own[pada] for pada in sorted(own))


def sound_of(latin: str, vowel: str) -> Sound:
    """Takes a letter as in LATIN and a vowel. Gives its sound. Some letters
    have one sound for all vowels."""
    table = sounds()
    return table.get(latin + vowel) or table[latin + "a"]


# --- Reading a name ----------------------------------------------------------

# In front of a name. "Shri" and "Sri" are names as well, so they are left out
# only if another word follows.
TITLES = {"mr", "mrs", "ms", "miss", "dr", "smt", "shri", "sri", "shree",
          "kumari", "km", "chi", "sau"}

# How a letter can be written in English, the longest first.
SPELLINGS = (
    ("chh", ("chh",)), ("ddh", ("ddh",)), ("tth", ("tth",)),
    ("sh", ("sh", "s")), ("ch", ("ch",)), ("kh", ("kh",)), ("gh", ("gh",)),
    ("jh", ("jh",)), ("dh", ("dh",)), ("bh", ("bh",)), ("ph", ("ph",)),
    # In the south "th" is mostly the soft t: Tharun, Thulasi.
    ("th", ("t", "th", "tth")),
    ("b", ("v",)), ("w", ("v",)), ("v", ("v",)), ("k", ("k",)),
    ("q", ("k",)), ("h", ("h",)), ("m", ("m",)), ("p", ("p",)),
    ("f", ("ph",)), ("r", ("r",)), ("n", ("n",)), ("y", ("y",)),
    ("j", ("j",)), ("z", ("j",)), ("g", ("g",)), ("s", ("s",)),
    ("l", ("l",)), ("t", ("t",)), ("d", ("d",)),
)
# The letter of "Gyan" and "Dnyanesh": written as j and ny, often spoken as gy.
GYA = re.compile(r"(gy|gn|jn|jny|dny|dn)[aeiou]")
VOWEL_SPELLINGS = (
    ("aa", "a"), ("ai", "e"), ("ae", "e"), ("au", "o"), ("ee", "i"),
    ("ii", "i"), ("oo", "u"), ("ou", "o"), ("uu", "u"),
    ("a", "a"), ("i", "i"), ("u", "u"), ("e", "e"), ("o", "o"),
)

# Indian scripts lie in blocks of the same order, so a letter of one is moved
# to Devanagari by its distance. Tamil writes k and g, or t and d, with one
# letter, so it is not read.
DEVANAGARI = 0x0900
BLOCK = 0x80
OTHER_SCRIPTS = (0x0980, 0x0A00, 0x0A80, 0x0B00, 0x0C00, 0x0C80, 0x0D00)
NUKTA = "\u093c"  # the dot below a letter; each script has its own
NUKTAS = str.maketrans("", "", "".join(
    chr(start + ord(NUKTA) - DEVANAGARI)
    for start in (DEVANAGARI, *OTHER_SCRIPTS)
))
# Letters that do not stand at the same distance: the Punjabi sha, which is
# written as s with a dot, and the Assamese ra and the Assamese and Odia va.
OTHER_PLACE = {
    "\u0a38\u0a3c": "श", "\u09f0": "र", "\u09f1": "व", "\u0b71": "व",
}
VIRAMA = "\u094d"
VOWEL_LETTERS = {
    "अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u",
    "ए": "e", "ऐ": "e", "ऎ": "e", "ऍ": "e",
    "ओ": "o", "औ": "o", "ऒ": "o", "ऑ": "o",
}
SIGNS_READ = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u",
    "े": "e", "ै": "e", "ॆ": "e", "ॅ": "e",
    "ो": "o", "ौ": "o", "ॊ": "o", "ॉ": "o",
    "\u0957": "o",  # how Malayalam writes au today
}
SAME_LETTER = {"ब": ("v",), "श": ("sh", "s"), "ळ": ("l",)}


def first_word(name: str) -> str:
    """Takes what was typed. Gives the first word of the name in small
    letters, without a title such as "Dr."."""
    words = re.findall(r"[^\s.,()]+", name.lower())
    while len(words) > 1 and words[0] in TITLES:
        words.pop(0)
    return words[0] if words else ""


def to_devanagari(word: str) -> str:
    """Takes a word. Moves letters of other Indian scripts to Devanagari."""
    moved = []
    for letter in word:
        code = ord(letter)
        for start in OTHER_SCRIPTS:
            if start <= code < start + BLOCK:
                code = code - start + DEVANAGARI
        moved.append(chr(code))
    return "".join(moved)


def read_indian(word: str) -> tuple[Sound, ...]:
    """Takes a word in Devanagari. Gives the sounds it can begin with."""
    if word[0] in "ऋॠ":
        return (sound_of("r", "i"),)
    if word[0] in VOWEL_LETTERS:
        return (sound_of("", VOWEL_LETTERS[word[0]]),)
    if word.startswith("ज" + VIRAMA + "ञ"):
        return (sound_of("j", "a"), sound_of("g", "a"))
    letters = SAME_LETTER.get(word[0])
    if letters is None and word[0] in LATIN:
        letters = (LATIN[word[0]],)
    if letters is None:
        return ()
    vowel = SIGNS_READ.get(word[1:2], "a")
    return tuple(sound_of(letter, vowel) for letter in letters)


def read_vowel(rest: str) -> str:
    """Takes what follows the first letter. Gives its vowel, one of VOWELS,
    or "a" if another consonant follows."""
    for spelling, vowel in VOWEL_SPELLINGS:
        if rest.startswith(spelling):
            return vowel
    return "a"


def read_english(word: str) -> tuple[Sound, ...]:
    """Takes a word in small English letters. Gives the sounds it can begin
    with, the most likely one first."""
    if word[0] in VOWELS:
        vowel = read_vowel(word)
        if word.startswith("esh"):
            # "Eshwar" begins with a long i, "Esha" with either of the two.
            return (sound_of("", "i"), sound_of("", "e"))
        return (sound_of("", vowel),)
    if GYA.match(word):
        return (sound_of("j", "a"), sound_of("g", "a"))
    if word.startswith("hr"):
        # "Hriday" begins with h, "Hrithik" is mostly said with r.
        return (sound_of("h", "a"), sound_of("r", "i"))
    if word.startswith("jai"):
        # "Jaideep" begins with ja, "Jaimin" with jai.
        return (sound_of("j", "a"), sound_of("j", "e"))
    if re.match(r"c[eiy]", word):
        return (sound_of("s", read_vowel(word[1:])),)
    if word[0] == "c" and not word.startswith("ch"):
        word = "k" + word[1:]
    for spelling, letters in SPELLINGS:
        if not word.startswith(spelling):
            continue
        rest = word[len(spelling):]
        vowel = read_vowel(rest)
        if spelling == "t" and re.match(r"[io]|ee", rest):
            letters = ("t", "tt")  # Tilak and Tina, Toral and Tony
        elif spelling == "d" and rest.startswith("o"):
            letters = ("d", "dd")  # Dolat and Dolly
        elif spelling == "ch" and re.match(r"a[yv]", rest):
            letters = ("ch", "chh")  # Chavan and Chhavi
        return tuple(sound_of(letter, vowel) for letter in letters)
    return ()


def read_name(name: str) -> tuple[Sound, ...]:
    """Takes a name as it was typed. Gives the sounds it can begin with, the
    most likely one first, or () if it cannot be read."""
    word = first_word(name)
    plain = unicodedata.normalize("NFD", word)
    indian = plain
    for letter, same in OTHER_PLACE.items():
        indian = indian.replace(letter, same)
    # Bengali, Odia, Kannada and Malayalam write o with two signs. NFC makes
    # one of them again, because the first alone would be read as e.
    indian = to_devanagari(
        unicodedata.normalize("NFC", indian.translate(NUKTAS))
    )
    if indian and DEVANAGARI <= ord(indian[0]) < DEVANAGARI + BLOCK:
        return read_indian(indian)
    english = re.sub(r"[^a-z]", "", plain)
    # A letter of another script in front is not skipped.
    if not english or not plain[0].isascii():
        return ()
    return read_english(english)
