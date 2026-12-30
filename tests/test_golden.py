"""Golden test: one known chart that must never change.

Birth: 6 September 1989, 8:40 AM IST, Mysuru. The person is made up. The expected
positions come from PyJHora 5.0.6 and are not copied from our own output.

Plain Python. Run it alone with:  python tests/test_golden.py
"""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vama import calculate_chart  # noqa: E402
from vama.constants import SIGNS  # noqa: E402
from vama_web.places import default_index  # noqa: E402

ALLOWED_DIFFERENCE = 0.02  # degrees, a little over one minute of arc

# Planet, sign, degrees, minutes.
EXPECTED = [
    ("Sun", "Leo", 19, 48),
    ("Moon", "Libra", 24, 28),
    ("Mars", "Leo", 27, 37),
    ("Mercury", "Virgo", 15, 18),
    ("Jupiter", "Gemini", 12, 56),
    ("Venus", "Virgo", 28, 49),
    ("Saturn", "Sagittarius", 13, 36),
    ("Rahu", "Aquarius", 0, 56),
    ("Ketu", "Leo", 0, 56),
]


def golden_chart():
    """Gives the chart, with Mysuru taken from the site's own list."""
    mysuru = default_index().search("Mysuru")[0]
    assert mysuru.label == "Mysuru, Karnataka, India"
    return calculate_chart(
        datetime(1989, 9, 6, 8, 40),
        mysuru.latitude,
        mysuru.longitude,
        tz=mysuru.tz,
    )


def test_planet_positions():
    """Every planet is in the right sign and within 0.02 degrees."""
    chart = golden_chart()
    for name, sign, degrees, minutes in EXPECTED:
        point = chart.planets[name].point
        expected = SIGNS.index(sign) * 30 + degrees + minutes / 60
        difference = abs(point.longitude - expected)
        assert point.sign == sign, f"{name} is in {point.sign}, not {sign}"
        assert difference <= ALLOWED_DIFFERENCE, f"{name} is {difference} off"


def test_lagna():
    """The rising degree is 25 degrees 27 minutes of Virgo."""
    point = golden_chart().lagna.point
    assert point.sign == "Virgo"
    assert abs(point.degree_in_sign - (25 + 27 / 60)) <= ALLOWED_DIFFERENCE


if __name__ == "__main__":
    test_planet_positions()
    test_lagna()
    print("Golden test passed.")
