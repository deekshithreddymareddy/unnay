"""The town box finds a town the way people write it."""

from datetime import datetime, timezone

import pytest

from vama_web.birth_form import read_form
from vama_web.places import default_index, is_one_slip

PLACES = default_index()
NOW = datetime(2026, 12, 26, tzinfo=timezone.utc)


def labels(text: str) -> list[str]:
    """Takes typed text. Gives the names the town box offers."""
    return [place.label for place in PLACES.suggest(text)]


@pytest.mark.parametrize("typed, label", [
    ("Hyderabad, India", "Hyderabad, Telangana, India"),
    ("Hyderabad, Andhra Pradesh", "Hyderabad, Telangana, India"),
    ("Bangalore, Karnataka", "Bengaluru, Karnataka, India"),
    ("Bangalore, Karnataka, India", "Bengaluru, Karnataka, India"),
    ("Vizag, AP", "Visakhapatnam, Andhra Pradesh, India"),
    ("Chennai, TN", "Chennai, Tamil Nadu, India"),
    ("Karimnagar district", "Karimnagar, Telangana, India"),
    ("London, UK", "London, England, United Kingdom"),
    ("Mumbai Maharastra", "Mumbai, Maharashtra, India"),
    ("Dubai UAE", "Dubai, United Arab Emirates"),
])
def test_a_town_with_its_state_or_country_is_found(typed, label):
    assert labels(typed) == [label]


@pytest.mark.parametrize("typed, label", [
    ("Banglore", "Bengaluru, Karnataka, India"),
    ("Hyderbad", "Hyderabad, Telangana, India"),
    ("Vijaywada", "Vijayawada, Andhra Pradesh, India"),
    ("Hyderbad, India", "Hyderabad, Telangana, India"),
    ("Khamam", "Khammam, Telangana, India"),
])
def test_a_slip_is_offered_but_never_taken_by_itself(typed, label):
    assert labels(typed)[0] == label
    fields = {
        "day": "5", "month": "3", "year": "1996", "hour": "7",
        "minute": "45", "ampm": "PM", "place_text": typed,
    }
    form = read_form(fields, PLACES, NOW)
    assert form.place is None and form.errors["place"]
    fields["place_choice"] = form.choices[0].id
    form = read_form(fields, PLACES, NOW)
    assert form.place.label == label and not form.errors


@pytest.mark.parametrize("typed", [
    "Goa, India", "Pune, Kerala", "Hyderabad, Secunderabad", "Xyzzyq", "Rme",
])
def test_a_town_in_the_wrong_state_is_not_invented(typed):
    assert labels(typed) == []


def test_a_large_city_abroad_comes_before_villages_of_its_name():
    assert labels("Dubai")[0] == "Dubai, United Arab Emirates"
    assert labels("Doha")[0].endswith("Qatar")
    assert labels("Hyderabad")[0] == "Hyderabad, Telangana, India"
    assert labels("Salem")[0] == "Salem, Tamil Nadu, India"
    assert "Male, Kaafu Atoll, Maldives" in labels("Male")


@pytest.mark.parametrize("typed, name, expected", [
    ("abcd", "abcd", False), ("abd", "abcd", True), ("abcdd", "abcd", True),
    ("abxd", "abcd", True), ("abdc", "abcd", True), ("abcx", "abcd", True),
    ("bacd", "abcd", True), ("badc", "abcd", False), ("ab", "abcd", False),
])
def test_one_slip(typed, name, expected):
    assert is_one_slip(typed, name) is expected
