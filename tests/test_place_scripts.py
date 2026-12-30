"""A town typed in an Indian script is offered by its sound."""

from datetime import datetime, timezone

import pytest

from vama_web.birth_form import read_form
from vama_web.place_scripts import sounds_of_english, sounds_of_indian
from vama_web.places import default_index

PLACES = default_index()


@pytest.mark.parametrize("typed, name", [
    ("हैदराबाद", "Hyderabad"), ("హైదరాబాద్", "Hyderabad"),
    ("दिल्ली", "Delhi"), ("मुंबई", "Mumbai"), ("मुम्बई", "Mumbai"),
    ("लखनऊ", "Lucknow"), ("चंडीगढ़", "Chandigarh"),
    ("चंडीगढ", "Chandigarh"), ("वाराणसी", "Varanasi"),
    ("इलाहाबाद", "Prayagraj"), ("కరీంనగర్", "Karimnagar"),
    ("వరంగల్", "Warangal"), ("విజయవాడ", "Vijayawada"),
    ("ಬೆಂಗಳೂರು", "Bengaluru"), ("ಮೈಸೂರು", "Mysuru"),
    ("சென்னை", "Chennai"), ("மதுரை", "Madurai"), ("சேலம்", "Salem"),
    ("কলকাতা", "Kolkata"), ("સુરત", "Surat"), ("ਅੰਮ੍ਰਿਤਸਰ", "Amritsar"),
    ("ଭୁବନେଶ୍ୱର", "Bhubaneswar"), ("തിരുവനന്തപുരം", "Thiruvananthapuram"),
    ("हैदराबाद, तेलंगाना", "Hyderabad"),
])
def test_the_town_is_offered_first(typed, name):
    assert PLACES.suggest(typed)[0].name == name


def test_it_is_offered_but_never_taken_by_itself():
    fields = {
        "day": "5", "month": "3", "year": "1996", "hour": "7",
        "minute": "45", "ampm": "PM", "place_text": "वाराणसी",
    }
    now = datetime(2026, 12, 29, tzinfo=timezone.utc)
    form = read_form(fields, PLACES, now)
    assert form.place is None and form.choices[0].name == "Varanasi"
    fields["place_choice"] = form.choices[0].id
    assert read_form(fields, PLACES, now).place.name == "Varanasi"


@pytest.mark.parametrize("typed", ["क", "गोवा", "॥", "झलमटकप"])
def test_what_fits_nothing_or_too_much_gives_nothing(typed):
    assert PLACES.suggest(typed) == []


def test_both_spellings_give_the_same_sounds():
    assert sounds_of_english("hyderabad") == sounds_of_indian("हैदराबाद")
    assert sounds_of_english("ahmedabad") == sounds_of_indian("अहमदाबाद")
