"""The engine against charts published by other people.

Expected values are copied from the sources, never from our own output.
"""

from datetime import date, datetime, timedelta

import pytest

from vama import calculate_chart
from vama.constants import SIGNS

ARCSECOND = 1 / 3600
ARCMINUTE = 1 / 60


def degrees(sign: str, d: int, m: int, s: float) -> float:
    return SIGNS.index(sign) * 30 + d + m / 60 + s / 3600


# --- Independence of India, 15 August 1947, 00:00 IST, Delhi ---------------
# Future Point, Lahiri ayanamsha, 28N39 77E13:
# https://www.futurepointindia.com/celebrity-horoscope/all-states-of-india/independence-day-horoscope
# The page does not name its node type; its Rahu fits the true node.

INDIA_1947 = {
    "Lagna": ("Taurus", 7, 45, 37, "Krittika", 4, 1),
    "Sun": ("Cancer", 27, 59, 21, "Ashlesha", 4, 3),
    "Moon": ("Cancer", 3, 59, 1, "Pushya", 1, 3),
    "Mars": ("Gemini", 7, 27, 23, "Ardra", 1, 2),
    "Mercury": ("Cancer", 13, 40, 28, "Pushya", 4, 3),
    "Jupiter": ("Libra", 25, 52, 40, "Vishakha", 2, 6),
    "Venus": ("Cancer", 22, 33, 40, "Ashlesha", 2, 3),
    "Saturn": ("Cancer", 20, 28, 23, "Ashlesha", 2, 3),
    "Rahu": ("Taurus", 5, 44, 33, "Krittika", 3, 1),
    "Ketu": ("Scorpio", 5, 44, 33, "Anuradha", 1, 7),
}
# The house (last column) is not printed as a number on the page. It is the
# sign counted from Taurus.

# Antardasha end dates (dd/mm/yyyy), in order, for each mahadasha.
INDIA_1947_DASHA = {
    "Saturn": "13/09/1949 23/05/1952 02/07/1953 31/08/1956 13/08/1957 "
              "15/03/1959 23/04/1960 28/02/1963 10/09/1965",
    "Mercury": "06/02/1968 03/02/1969 05/12/1971 10/10/1972 11/03/1974 "
               "09/03/1975 25/09/1977 01/01/1980 10/09/1982",
    "Ketu": "06/02/1983 07/04/1984 13/08/1984 14/03/1985 10/08/1985 "
            "29/08/1986 05/08/1987 13/09/1988 10/09/1989",
    "Venus": "09/01/1993 10/01/1994 10/09/1995 09/11/1996 10/11/1999 "
             "11/07/2002 10/09/2005 11/07/2008 10/09/2009",
    "Sun": "28/12/2009 29/06/2010 04/11/2010 29/09/2011 17/07/2012 "
           "29/06/2013 05/05/2014 10/09/2014 10/09/2015",
    "Moon": "11/07/2016 09/02/2017 11/08/2018 11/12/2019 11/07/2021 "
            "10/12/2022 11/07/2023 11/03/2025 10/09/2025",
    "Mars": "06/02/2026 24/02/2027 31/01/2028 11/03/2029 08/03/2030 "
            "05/08/2030 05/10/2031 09/02/2032 10/09/2032",
    "Rahu": "24/05/2035 16/10/2037 22/08/2040 12/03/2043 29/03/2044 "
            "30/03/2047 22/02/2048 23/08/2049 10/09/2050",
    "Jupiter": "28/10/2052 12/05/2055 16/08/2057 23/07/2058 23/03/2061 "
               "10/01/2062 12/05/2063 16/04/2064 10/09/2066",
}


@pytest.fixture(scope="module")
def india_1947():
    return calculate_chart(
        datetime(1947, 8, 15), 28 + 39 / 60, 77 + 13 / 60,
        tz="Asia/Kolkata", node_type="true",
    )


@pytest.mark.parametrize("name", INDIA_1947)
def test_india_1947_positions(india_1947, name):
    sign, d, m, s, nakshatra, pada, house = INDIA_1947[name]
    placement = (
        india_1947.lagna if name == "Lagna" else india_1947.planets[name]
    )
    tolerance = 15 if name in ("Rahu", "Ketu") else 2
    assert placement.point.longitude == pytest.approx(
        degrees(sign, d, m, s), abs=tolerance * ARCSECOND
    )
    assert placement.point.sign == sign
    assert placement.point.nakshatra == nakshatra
    assert placement.point.pada == pada
    assert placement.house == house
    assert placement.retrograde == (name in ("Rahu", "Ketu"))


def test_india_1947_ayanamsha(india_1947):
    # Printed as 23:07:18.
    assert india_1947.ayanamsha == pytest.approx(
        23 + 7 / 60 + 18 / 3600, abs=2 * ARCSECOND
    )


def test_india_1947_dasha(india_1947):
    dasha = india_1947.to_dict()["dasha"]
    assert dasha["birth_lord"] == "Saturn"
    # Printed as 18 years 0 months 26 days.
    assert dasha["balance_years"] == pytest.approx(18 + 26 / 365.25, abs=0.003)

    ours = dasha["mahadashas"][:9]
    assert [m["lord"] for m in ours] == list(INDIA_1947_DASHA)
    for maha in ours:
        published = [
            datetime.strptime(text, "%d/%m/%Y").date()
            for text in INDIA_1947_DASHA[maha["lord"]].split()
        ]
        calculated = [
            date.fromisoformat(a["end"]) for a in maha["antardashas"]
        ]
        assert len(calculated) == len(published)
        for mine, theirs in zip(calculated, published):
            assert abs(mine - theirs) <= timedelta(days=1)


# --- Republic of India, 26 January 1950, 10:15 IST, New Delhi --------------
# Drik Panchang, 28N38'08" 77E13'28". Its Lahiri value is 26 arcseconds away
# from Swiss Ephemeris's, hence the one-arcminute tolerance. This chart adds
# three retrograde planets and the mean node.
# https://www.drikpanchang.com/planet/position/planetary-positions-sidereal.html?date=26/01/1950&time=10:15:00

REPUBLIC_1950 = {
    "Sun": ("Capricorn", 12, 30, 12.29, "Shravana", 1, False),
    "Moon": ("Aries", 12, 32, 41.78, "Ashwini", 4, False),
    "Mars": ("Virgo", 16, 13, 13.77, "Hasta", 2, False),
    "Mercury": ("Sagittarius", 25, 31, 0.29, "Purva Ashadha", 4, True),
    "Jupiter": ("Capricorn", 19, 12, 7.83, "Shravana", 3, False),
    "Venus": ("Capricorn", 20, 43, 54.34, "Shravana", 4, True),
    "Saturn": ("Leo", 25, 37, 20.93, "Purva Phalguni", 4, True),
    "Rahu": ("Pisces", 17, 36, 45.04, "Revati", 1, True),
    "Ketu": ("Virgo", 17, 36, 45.04, "Hasta", 3, True),
}


@pytest.fixture(scope="module")
def republic_1950():
    return calculate_chart(
        datetime(1950, 1, 26, 10, 15),
        28 + 38 / 60 + 8 / 3600, 77 + 13 / 60 + 28 / 3600,
        tz="Asia/Kolkata",
    )


@pytest.mark.parametrize("name", REPUBLIC_1950)
def test_republic_1950_positions(republic_1950, name):
    sign, d, m, s, nakshatra, pada, retrograde = REPUBLIC_1950[name]
    placement = republic_1950.planets[name]
    assert placement.point.longitude == pytest.approx(
        degrees(sign, d, m, s), abs=ARCMINUTE
    )
    assert placement.point.nakshatra == nakshatra
    assert placement.point.pada == pada
    assert placement.retrograde == retrograde


def test_republic_1950_lagna(republic_1950):
    # Edith Hathaway prints 11:39 Pisces (Lahiri) without coordinates:
    # https://saptarishisastrology.com/fixed-stars-interview-with-diana-k-rosenberg-by-edith-hathaway/
    # Drik Panchang prints 11:58 for this moment, about 50 seconds of birth
    # time later. The 1947 chart and the JPL-based check support our value.
    assert republic_1950.lagna.point.longitude == pytest.approx(
        degrees("Pisces", 11, 39, 0), abs=3 * ARCMINUTE
    )
