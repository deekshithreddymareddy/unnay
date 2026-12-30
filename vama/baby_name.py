# SPDX-License-Identifier: AGPL-3.0-or-later
"""The sound with which a child's name begins, from its birth.

By custom the name takes the sound of the pada in which the Moon stood at
birth. The table of the 108 sounds is in name_letters.py. The Moon needs about
six hours for one pada, so the birth time matters: this file also says from
when to when the sound stays the same.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from . import ephemeris
from .chart import Chart
from .name_letters import Sound, sounds_of_star
from .time_check import first_change

PADAS = 108
PADA_DEGREES = 360 / PADAS
# A slow Moon needs a little less than seven hours for one pada.
LOOK = 0.4  # days
STEP = 0.02  # days


@dataclass(frozen=True)
class NameSounds:
    """What the birth says about the name."""

    own: Sound  # the sound of the pada of the birth Moon
    star: tuple[Sound, ...]  # the four sounds of the whole birth star
    sign: tuple[Sound, ...]  # the nine sounds of the whole Moon sign
    since: datetime  # the own sound holds from here, local time
    until: datetime  # to here
    before: Sound  # the sound of an earlier birth
    after: Sound  # the sound of a later birth


def sound_of_pada(number: int) -> Sound:
    """Takes 0 to 107, counted from the start of Ashwini. Gives its sound."""
    star, pada = divmod(number % PADAS, 4)
    return sounds_of_star(star)[pada]


def name_sounds(chart: Chart) -> NameSounds:
    """Takes a birth chart. Gives the sounds for the name."""
    born = ephemeris.julian_day(chart.utc_time)
    zone = chart.local_time.tzinfo

    def pada_at(julian_day: float) -> int:
        """Gives the pada of the Moon at a moment, 0 to 107."""
        moon = ephemeris.sidereal_longitude(julian_day, "Moon")
        return int(moon / PADA_DEGREES) % PADAS

    def edge(direction: int) -> datetime:
        """Gives the last moment with the same pada, looking back or on."""
        found = first_change(pada_at, born, direction * STEP, LOOK)
        return (
            chart.utc_time + timedelta(days=found - born)
        ).astimezone(zone)

    number = pada_at(born)
    first_of_sign = number // 9 * 9
    own = sound_of_pada(number)
    return NameSounds(
        own=own, star=sounds_of_star(own.moon.star),
        sign=tuple(sound_of_pada(first_of_sign + step) for step in range(9)),
        since=edge(-1), until=edge(1),
        before=sound_of_pada(number - 1), after=sound_of_pada(number + 1),
    )
