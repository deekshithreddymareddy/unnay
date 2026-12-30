"""The optional name on a report ("For Asha").

It is only printed at the top of the report. It is never sent to the AI service
and never part of an address.
"""

import re
import unicodedata

LONGEST_NAME = 40

# The letters that the fonts of the site and of the PDF have: A to Z, letters
# with accents, and the dotted letters used for Sanskrit names.
LETTERS = "A-Za-zÀ-ÖØ-öø-ķĹ-žḌḍḤḥḶḷṂṃṄṅṆṇṚṛṜṝṢṣṬṭ"
NAME_SHAPE = re.compile(f"[{LETTERS} .'-]*")
ANY_LETTER = re.compile(f"[{LETTERS}]")

WRONG_LETTERS = "Please write the name in English letters, or leave it empty."
TOO_LONG = (
    f"Please keep the name to {LONGEST_NAME} letters, or leave it empty."
)


def read_name(typed: str) -> tuple[str, str]:
    """Takes the typed name. Gives the name to save and an error, or "".

    An empty name is fine.
    """
    # Some phones send an accent as a separate sign. This joins the two.
    name = unicodedata.normalize("NFC", typed)
    # Phones write a curved apostrophe in names such as D'Souza.
    name = name.replace("’", "'")
    name = " ".join(name.split())
    if not name:
        return "", ""
    if len(name) > LONGEST_NAME:
        return "", TOO_LONG
    if not NAME_SHAPE.fullmatch(name) or not ANY_LETTER.search(name):
        return "", WRONG_LETTERS
    return name, ""
