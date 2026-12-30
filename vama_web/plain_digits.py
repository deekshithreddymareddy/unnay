"""Digits typed on an Indian keyboard.

A phone set to Hindi or Telugu can type १९९६ or ౧౯౯౬. Forms take them too.
"""

import unicodedata


def plain_digits(text: str) -> str:
    """Takes typed text. Gives it with every digit written as 0 to 9."""
    if text.isascii():
        return text
    return "".join(
        str(unicodedata.decimal(letter, letter)) for letter in text
    )
