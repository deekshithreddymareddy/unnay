"""Vimshottari dasha: the planet periods, from the Moon's longitude.

A mahadasha has nine antardashas, and each of those has nine pratyantardashas.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, tzinfo

from .constants import DASHA_CYCLE_YEARS, DASHA_SEQUENCE
from .zodiac import locate

# Julian year. Software differs here (some use 360-day or true solar years),
# which shifts dasha dates by months over a lifetime.
DEFAULT_YEAR_DAYS = 365.25


def exact_date(moment: datetime, zone: tzinfo) -> str:
    """Takes a moment and a time zone. Gives a date such as "5 Jan 2020"."""
    local = moment.astimezone(zone)
    return f"{local.day} {local:%b %Y}"


@dataclass(frozen=True)
class Period:
    lord: str
    start: datetime
    end: datetime
    antardashas: tuple["Period", ...] = ()

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment < self.end


@dataclass(frozen=True)
class Vimshottari:
    birth_lord: str
    balance_years: float  # of the first mahadasha, remaining at birth
    year_days: float
    mahadashas: tuple[Period, ...]  # the first one starts at birth

    def at(self, moment: datetime) -> tuple[Period, Period] | None:
        """Return (mahadasha, antardasha) running at an aware datetime."""
        for maha in self.mahadashas:
            if maha.contains(moment):
                for antar in maha.antardashas:
                    if antar.contains(moment):
                        return maha, antar
        return None


def _antardashas(
    maha_index: int, maha_start: datetime, year_days: float, birth: datetime
) -> tuple[Period, ...]:
    """Antardashas of one mahadasha, dropping any that ended before birth.

    maha_start is where the full mahadasha began, which for the first one is
    earlier than birth.
    """
    maha_years = DASHA_SEQUENCE[maha_index][1]
    periods = []
    elapsed = 0  # in units of 1/120 of the mahadasha
    for step in range(9):
        lord, years = DASHA_SEQUENCE[(maha_index + step) % 9]
        start_years = maha_years * elapsed / DASHA_CYCLE_YEARS
        elapsed += years
        end_years = maha_years * elapsed / DASHA_CYCLE_YEARS
        end = maha_start + timedelta(days=end_years * year_days)
        if end <= birth:
            continue
        start = maha_start + timedelta(days=start_years * year_days)
        periods.append(Period(lord, max(start, birth), end))
    return tuple(periods)


def vimshottari(
    moon_longitude: float,
    birth: datetime,
    year_days: float = DEFAULT_YEAR_DAYS,
) -> Vimshottari:
    """Build the dasha timeline covering at least 120 years from birth."""
    moon = locate(moon_longitude)
    position = moon.longitude * 27 / 360.0  # in nakshatras
    # Clamped because rounding can land a hair outside at a boundary.
    elapsed_fraction = min(max(position - moon.nakshatra_index, 0.0), 1.0)

    first = moon.nakshatra_index % 9
    first_lord, first_years = DASHA_SEQUENCE[first]
    cycle_start = birth - timedelta(
        days=elapsed_fraction * first_years * year_days
    )

    mahadashas = []
    elapsed_years = 0
    # Ten periods: the first is partly used up at birth, so the birth lord
    # comes round once more to complete 120 years of cover.
    for step in range(10):
        index = (first + step) % 9
        lord, years = DASHA_SEQUENCE[index]
        # Measured from cycle_start each time, so rounding does not add up.
        start = cycle_start + timedelta(days=elapsed_years * year_days)
        elapsed_years += years
        end = cycle_start + timedelta(days=elapsed_years * year_days)
        mahadashas.append(Period(
            lord=lord,
            start=max(start, birth),
            end=end,
            antardashas=_antardashas(index, start, year_days, birth),
        ))

    return Vimshottari(
        birth_lord=first_lord,
        balance_years=(1 - elapsed_fraction) * first_years,
        year_days=year_days,
        mahadashas=tuple(mahadashas),
    )


def pratyantardashas(
    maha: Period, antar: Period, year_days: float = DEFAULT_YEAR_DAYS
) -> tuple[Period, ...]:
    """Takes a mahadasha and one antardasha inside it.

    Gives the pratyantardashas (third level) of that antardasha in order. There
    are nine. In the first antardasha of a life there can be fewer, because
    those that ended before birth are left out.

    Rule: Brihat Parashara Hora Shastra 51.1-2 and 61.1. Each planet gets its
    own years out of 120, and the lord of the antardasha comes first.
    """
    years_of = dict(DASHA_SEQUENCE)
    lords = list(years_of)
    antar_years = (
        years_of[maha.lord] * years_of[antar.lord] / DASHA_CYCLE_YEARS
    )
    full_length = timedelta(days=antar_years * year_days)
    # The first antardasha of a life is cut off at birth, but its end is the
    # true one. So the full start is the end minus the full length.
    full_start = antar.end - full_length

    first = lords.index(antar.lord)
    periods = []
    elapsed = 0  # in units of 1/120 of the antardasha
    for step in range(9):
        lord = lords[(first + step) % 9]
        elapsed += years_of[lord]
        end = full_start + full_length * elapsed / DASHA_CYCLE_YEARS
        if end <= antar.start:
            continue
        if periods:
            start = periods[-1].end
        else:
            start = antar.start
        periods.append(Period(lord, start, end))
    return tuple(periods)
