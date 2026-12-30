"""Validation test: impossible birth details are refused with a clear message.

Plain Python. Run it alone with:  python tests/test_validation.py
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vama_web.birth_form import read_form  # noqa: E402
from vama_web.places import default_index  # noqa: E402

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)

GOOD_DETAILS = {
    "day": "6", "month": "9", "year": "1989",
    "hour": "8", "minute": "40", "ampm": "AM",
    "place_text": "Mysuru, Karnataka, India",
}


def errors_for(changes, now=NOW):
    """Takes the fields to change. Gives the error messages."""
    details = dict(GOOD_DETAILS)
    details.update(changes)
    form = read_form(details, default_index(), now)
    if form.errors:
        assert form.chart is None, "A chart was made from bad details"
    return form.errors


def test_good_details_are_accepted():
    assert errors_for({}) == {}


def test_february_31():
    errors = errors_for({"day": "31", "month": "2"})
    assert list(errors) == ["date"]
    assert "does not exist" in errors["date"]


def test_year_1700():
    errors = errors_for({"year": "1700"})
    assert errors == {"date": "Enter a 4-digit year from 1900 to 2026."}


def test_last_year_follows_the_calendar():
    later = datetime(2031, 5, 1, tzinfo=timezone.utc)
    errors = errors_for({"year": "1700"}, now=later)
    assert errors == {"date": "Enter a 4-digit year from 1900 to 2031."}


def test_hour_13():
    assert list(errors_for({"hour": "13"})) == ["time"]


def test_minute_75():
    assert list(errors_for({"minute": "75"})) == ["time"]


def test_invalid_place_id():
    for place_id in ("999999999", "abc", "-1", "' OR 1=1"):
        errors = errors_for({"place": place_id, "place_text": ""})
        assert list(errors) == ["place"], place_id


if __name__ == "__main__":
    test_good_details_are_accepted()
    test_february_31()
    test_year_1700()
    test_last_year_follows_the_calendar()
    test_hour_13()
    test_minute_75()
    test_invalid_place_id()
    print("Validation tests passed.")
