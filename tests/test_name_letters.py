"""The birth star of the first sound of a name (vama/name_letters.py)."""

import pytest

from vama.constants import NAKSHATRAS, RASHIS
from vama.name_letters import (
    LATIN, ROWS, VOWELS, read_name, sounds, sounds_of_star,
)

# The list as panchangs print it, star by star from Ashwini. Compared with
# "List of Nakshatras" on Wikipedia, with short vowels written long there.
PRINTED = """
चू चे चो ल   ली लू ले लो   अ इ उ ए     ओ व वी वू    वे वो क की
कू घ ङ छ    के को ह ही    हू हे हो ड    डी डू डे डो    म मी मू मे
मो ट टी टू    टे टो प पी    पू ष ण ठ    पे पो र री    रू रे रो त
ती तू ते तो    न नी नू ने    नो य यी यू    ये यो भ भी    भू ध फ ढ
भे भो ज जी   खी खू खे खो   ग गी गू गे    गो स सी सू    से सो द दी
दू थ झ ञ    दे दो च ची
""".split()


def test_the_table_is_the_one_of_the_panchangs():
    found = []
    for star in range(27):
        four = sounds_of_star(star)
        assert [sound.moon.pada for sound in four] == [1, 2, 3, 4]
        assert {sound.moon.star for sound in four} == {star}
        found.extend(sound.letter for sound in four)
    assert found == PRINTED


def test_the_table_has_112_sounds_with_abhijit():
    table = sounds()
    assert len(table) == 112
    assert set(LATIN) >= set("".join(ROWS))
    assert len({sound.letter for sound in table.values()}) == 112
    # The four sounds of Abhijit are the only ones that are not in the list
    # of the 27 stars. They stay in Makara.
    others = [sound for sound in table.values()
              if sound.letter not in PRINTED]
    assert [sound.id for sound in others] == ["ju", "je", "jo", "kha"]
    for sound in others:
        assert NAKSHATRAS[sound.moon.star] == "Shravana"
        assert RASHIS[sound.moon.sign] == "Makara"


@pytest.mark.parametrize("name, ids", [
    ("Ravi", "ra"), ("priya", "pa"), ("  Anil  Kumar ", "a"),
    ("Aishwarya", "e"), ("Ekta", "e"), ("Oorja", "u"), ("Om", "o"),
    ("Deepak", "di"), ("Gauri", "go"), ("Sourav", "so"), ("Kailash", "ke"),
    ("Pooja", "pu"), ("Bala", "va"), ("Wasim", "va"), ("Farhan", "pha"),
    ("Zoya", "jo"), ("Khushi", "khu"), ("Kshitij", "ka"), ("Chhaya", "chha"),
    ("Ghanshyam", "gha"), ("Jhanvi", "jha"), ("Bhim", "bhi"),
    ("Dr. Meera", "mi"), ("Shri Ram", "ra"), ("Smt. Sita", "si"),
    ("Dolly", "do ddo"), ("Tina", "ti tti"), ("Tarun", "ta"),
    ("Tharun", "ta tha ttha"), ("Shiva", "sha si"), ("Shri", "sha sa"),
    ("Gyan", "ja ga"), ("Dnyanesh", "ja ga"), ("Jaideep", "ja je"),
    ("Eshwar", "i e"), ("Hrithik", "ha ri"), ("Chavan", "cha chha"),
])
def test_names_in_english_letters(name, ids):
    assert [sound.id for sound in read_name(name)] == ids.split()


@pytest.mark.parametrize("name, ids", [
    ("रवि", "ra"), ("प्रिया", "pa"), ("आरती", "a"), ("ऋषि", "ri"),
    ("ऐश्वर्या", "e"), ("टीना", "tti"), ("तिलक", "ti"), ("बाला", "va"),
    ("शिव", "sha si"), ("श्रेया", "sha sa"), ("ज्ञानेश", "ja ga"),
    ("ज़ोया", "jo"), ("फ़ातिमा", "pha"), ("छाया", "chha"),
    # Telugu, Kannada, Gujarati, Bengali, Malayalam.
    ("రవి", "ra"), ("ಕವಿತಾ", "ka"), ("હેતલ", "he"), ("রিয়া", "ri"),
    ("ലീല", "li"), ("కోమలి", "ko"),
    # o and au are two signs side by side in some scripts.
    ("মোহন", "mo"), ("ମୋହନ", "mo"), ("ಮೋಹನ್", "mo"), ("മോഹൻ", "mo"),
    ("গৌরী", "go"), ("ಗೌರಿ", "go"), ("ഗൗരി", "go"), ("ಗೀತಾ", "gi"),
    # The dot below a letter, and letters of one language only.
    ("ਸ਼ੋਭਾ", "sha so"), ("ਸ਼ਿਵ", "sha si"), ("ਖ਼ੁਸ਼ੀ", "khu"), ("ফ়ৈজ", "pha"),
    ("ৰাহুল", "ra"),
])
def test_names_in_indian_scripts(name, ids):
    assert [sound.id for sound in read_name(name)] == ids.split()


@pytest.mark.parametrize("name", [
    "", " ", "-", "123", "...", "Xavier", "ரவி", "李", "\u093c", "\u200d",
    "\u094d", "ा",
])
def test_what_cannot_be_read_gives_nothing(name):
    """Tamil writes several sounds with one letter, so it is not guessed."""
    assert read_name(name) == ()


def test_every_beginning_in_english_letters_is_safe():
    letters = "abcdefghijklmnopqrstuvwxyz"
    for first in letters:
        for second in letters:
            for third in ["", *letters]:
                found = read_name(first + second + third)
                assert len(found) == len({sound.id for sound in found})
                assert found or first == "x"
    for vowel in VOWELS:
        assert read_name(vowel)[0].id == vowel
