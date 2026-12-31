"""The order number that people see, such as VA-7K3M-9QX2.

It is random. With a running number, anyone could try 1, 2, 3 and so on at
"Find my report".
"""

import re
import secrets

# No 0 O 1 I L U, because they are easy to mix up when read or written down.
ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"
LENGTH = 8
PREFIX = "VA"
# A payment has the order number and this many random letters behind it, such
# as VA-7K3M-9QX2-4F7HQ2XK9MPA (new_txnid in payments.py).
PAYMENT_LETTERS = 12

CODE_SHAPE = re.compile(f"[{ALPHABET}]{{{LENGTH}}}")
# Spaces and every kind of hyphen that a phone may write.
SEPARATORS = re.compile(r"[\s\-‐-―]")

# What gets copied along with a number, as in "Order number VA-7K3M-9QX2.".
WORDS_BEFORE = re.compile(r"^(?:ORDER)?\s*(?:NUMBER|NO\b)?[\s.:#(]*")
SIGNS_AFTER = re.compile(r"[\s.,;)]*$")


def with_hyphens(letters: str) -> str:
    """Takes "7K3M9QX2". Gives "VA-7K3M-9QX2"."""
    half = LENGTH // 2
    return f"{PREFIX}-{letters[:half]}-{letters[half:]}"


def new_code() -> str:
    """Gives a new random order number. There are 656 billion of them."""
    letters = ""
    for _ in range(LENGTH):
        letters += secrets.choice(ALPHABET)
    return with_hyphens(letters)


def read_code(typed: str) -> str:
    """Takes a typed order number. Gives it as it is saved, or "" if it is bad.

    Small letters are fine, and "VA" and the hyphens can be left out. "Order
    number" before it and a full stop after it do not matter. The number of a
    payment, which a message about it may show, gives its order number.
    """
    typed = WORDS_BEFORE.sub("", typed[:40].upper().strip())
    letters = SEPARATORS.sub("", SIGNS_AFTER.sub("", typed))
    # The length is checked too, because the random part can begin with VA.
    if len(letters) == len(PREFIX) + LENGTH and letters.startswith(PREFIX):
        letters = letters[len(PREFIX):]
    elif len(letters) == len(PREFIX) + LENGTH + PAYMENT_LETTERS and (
        letters.startswith(PREFIX)
    ):
        letters = letters[len(PREFIX):len(PREFIX) + LENGTH]
    if not CODE_SHAPE.fullmatch(letters):
        return ""
    return with_hyphens(letters)
