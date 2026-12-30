"""Turn a sidereal longitude into sign, nakshatra and pada."""

from dataclasses import dataclass

from .constants import DASHA_SEQUENCE, NAKSHATRAS, RASHIS, SIGN_LORDS, SIGNS

PADAS_IN_ZODIAC = 108  # 27 nakshatras x 4 padas; also 12 signs x 9 padas


@dataclass(frozen=True)
class ZodiacPoint:
    longitude: float  # sidereal, 0 <= x < 360
    sign_index: int  # 0 = Aries
    nakshatra_index: int  # 0 = Ashwini
    pada: int  # 1 to 4

    @property
    def sign(self) -> str:
        return SIGNS[self.sign_index]

    @property
    def rashi(self) -> str:
        return RASHIS[self.sign_index]

    @property
    def sign_lord(self) -> str:
        return SIGN_LORDS[self.sign_index]

    @property
    def degree_in_sign(self) -> float:
        return self.longitude - 30 * self.sign_index

    @property
    def nakshatra(self) -> str:
        return NAKSHATRAS[self.nakshatra_index]

    @property
    def nakshatra_lord(self) -> str:
        return DASHA_SEQUENCE[self.nakshatra_index % 9][0]


def locate(longitude: float) -> ZodiacPoint:
    longitude %= 360.0
    # A tiny negative input can come out of % as exactly 360.0.
    if longitude >= 360.0:
        longitude = 0.0
    # Sign, nakshatra and pada all come from one integer, so they can never
    # disagree with each other at a boundary.
    pada_index = int(longitude * PADAS_IN_ZODIAC / 360.0)
    return ZodiacPoint(
        longitude=longitude,
        sign_index=pada_index // 9,
        nakshatra_index=pada_index // 4,
        pada=pada_index % 4 + 1,
    )


def format_degree(degree_in_sign: float) -> str:
    """27.9961 -> 27°59'46". Truncates, so it never prints 30°00'00"."""
    total_seconds = int(degree_in_sign * 3600)
    degrees, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{degrees:02d}°{minutes:02d}'{seconds:02d}\""
