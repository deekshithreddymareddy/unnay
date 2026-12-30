"""Kharmas: the two times of a year in which many families begin nothing new.

They last while the Sun stands in Sagittarius (about mid December to mid
January) and in Pisces (about mid March to mid April), counted in the sidereal
zodiac. Newspapers and almanacs name weddings, moving into a home, a new
business and large purchases such as property or a vehicle.

For weddings the two signs are missing in the list of Muhurta Chintamani 6.13
too, so our wedding dates never fall in Kharmas. For the other occasions we
found no such verse in our two books, only the custom. So nothing is closed:
a date in Kharmas keeps its points, and the dates outside it come first.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from . import sky

SAGITTARIUS = 8
PISCES = 11
KHARMAS_SIGNS = (SAGITTARIUS, PISCES)
# The activities of muhurta.py for which many families wait. A wedding has
# its own list of signs.
WAITING = ("business", "home", "new home", "vehicle", "property")
# The Sun needs about 30 days for a sign.
LONGEST = timedelta(days=33)


@dataclass(frozen=True)
class Kharmas:
    """One time of Kharmas."""

    sign_index: int  # where the Sun stands, 0 is Aries
    start: datetime  # in UTC
    end: datetime


def is_kharmas(activity: str, sun_sign: int) -> bool:
    """Takes an activity of muhurta.py and the sign of the Sun, 0 to 11. True
    if many families wait with this activity while the Sun stands there."""
    return activity in WAITING and sun_sign in KHARMAS_SIGNS


def kharmas_between(start: datetime, end: datetime) -> list[Kharmas]:
    """Takes two moments. Gives each Kharmas that touches the time between
    them, in full length and in time order."""
    found = []
    changes = sky.sign_changes("Sun", start - LONGEST, end + LONGEST)
    for entry, leave in zip(changes, changes[1:]):
        if entry.sign_index not in KHARMAS_SIGNS:
            continue
        if entry.moment < end and leave.moment > start:
            found.append(Kharmas(
                entry.sign_index, entry.moment, leave.moment
            ))
    return found
