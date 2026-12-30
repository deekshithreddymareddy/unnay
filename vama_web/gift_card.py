"""The gift card: one page that the giver prints or sends with a gift.

The giver picks an occasion and can add two names and one line of their own.
These go only onto the card: nothing typed here is saved or logged. The card
is drawn by exports/gift_card_file.py, and gifts_page.py has its address.
"""

from .buyer_name import LONGEST_NAME
from .exports.look import can_print

LONGEST_LINE = 120

# The occasions to choose from: the value in the form, its name in the list,
# and the greeting on the card. The first one is chosen in advance.
OCCASIONS = (
    ("any", "Any day", "A gift for you"),
    ("birthday", "Birthday", "Happy birthday"),
    ("wedding", "Wedding", "For your wedding"),
    ("anniversary", "Anniversary", "Happy anniversary"),
    ("home", "New home", "For your new home"),
    ("thanks", "Thank you", "Thank you"),
    ("new-year", "New Year", "Happy New Year"),
    ("valentine", "Valentine's Day", "Happy Valentine's Day"),
    ("holi", "Holi", "Happy Holi"),
    ("rakhi", "Raksha Bandhan", "Happy Raksha Bandhan"),
    ("karwa-chauth", "Karwa Chauth", "Happy Karwa Chauth"),
    ("diwali", "Diwali", "Happy Diwali"),
)
GREETINGS = {value: greeting for value, _name, greeting in OCCASIONS}

# The typed fields: the name in the form, the label, and the longest length.
FIELDS = (
    ("to", "For (optional)", LONGEST_NAME),
    ("from", "From (optional)", LONGEST_NAME),
    ("line", "Your own line (optional)", LONGEST_LINE),
)
LETTERS = "Please use English letters here. Our PDF fonts have no others yet."


def empty_card() -> dict:
    """Gives the values of a card form that nobody has filled in."""
    values = {name: "" for name, _label, _most in FIELDS}
    values["occasion"] = OCCASIONS[0][0]
    return values


def read_card(form) -> tuple[dict, dict]:
    """Takes the sent form. Gives the typed values and the errors by field."""
    values, errors = empty_card(), {}
    for name, _label, most in FIELDS:
        value = " ".join(form.get(name, "").split())
        values[name] = value[:most]
        if len(value) > most:
            errors[name] = f"Please use at most {most} letters."
        elif not can_print(value):
            errors[name] = LETTERS
    occasion = form.get("occasion", "")
    if occasion in GREETINGS:
        values["occasion"] = occasion
    return values, errors
