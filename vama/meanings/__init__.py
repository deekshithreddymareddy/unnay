"""The interpretation tables that all paid reports share.

Each table is written once, in plain English, and every report picks the lines
that fit the chart and its own topic:

planet_in_house.py   nine planets in twelve houses
planet_in_sign.py    nine planets in twelve signs
lord_in_house.py     the lords of twelve houses in twelve houses
nakshatras.py        the 27 nakshatras with their lords and four padas
signs.py             the twelve signs as lagna, Moon sign and on a house
transits.py          planets that pass through a house in the sky today

The meanings follow the old texts named in each file, in calm words of our own.
They leave out what the old texts say about illness, death and bad luck.
"""

from typing import NamedTuple


class Meaning(NamedTuple):
    """One entry of a table."""
    means: str  # two or three sentences: what it tends to mean
    helps: str  # one sentence: what tends to help
