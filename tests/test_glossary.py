"""The word list that explains the Indian terms."""

import re

import pytest

from vama.glossary import GLOSSARY, REPORT_MEANINGS, find_terms


def found(text):
    """Takes a text. Gives the ids of the terms in it."""
    return [entry["id"] for entry in find_terms(text)]


def test_entries_are_complete_and_short():
    ids = [entry["id"] for entry in GLOSSARY]
    assert len(ids) == len(set(ids))
    assert 18 <= len(ids) <= 70
    for entry in GLOSSARY:
        assert entry["forms"] and entry["term"]
        assert 30 <= len(entry["meaning"]) <= 260, entry["id"]
        assert entry["meaning"].endswith(".")
        assert "—" not in entry["meaning"]


def test_no_form_belongs_to_two_terms():
    forms = []
    for entry in GLOSSARY:
        forms.extend(form.lower() for form in entry["forms"])
    assert len(forms) == len(set(forms))


def test_every_form_finds_its_own_term():
    for entry in GLOSSARY:
        for form in entry["forms"]:
            assert entry["id"] in found(f"Here is {form} in a text."), form


@pytest.mark.parametrize("text, expected", [
    ("The Venus antardasha runs.", ["antardasha"]),
    ("A dasha is a planet's turn.", ["dasha"]),
    ("The Jupiter mahadasha and its antardashas", ["mahadasha", "antardasha"]),
    ("Your Lagna is Leo. The lagna counts.", ["lagna"]),
    ("Nothing to explain here.", []),
    ("", []),
])
def test_terms_are_found_once_and_in_order(text, expected):
    assert found(text) == expected


def test_only_whole_words_count():
    for text in ("The landlord came.", "Yogaville", "Rahul and Ketua"):
        assert found(text) == []


def test_aspect_only_as_the_astrology_word():
    assert "aspect" in found("Saturn aspects your 7th house.")
    assert "aspect" in found("Mars and Jupiter aspect each other.")
    assert "aspect" not in found("This aspect of life is calm.")
    assert "aspect" not in found("Other aspects of your work matter too.")


def test_meanings_frighten_nobody_and_sell_nothing():
    for entry in GLOSSARY:
        assert not re.search(
            r"\b(?:death|illness|accident|remed\w+|gemstones?|curse\w*)\b",
            entry["meaning"], re.I,
        )


NEW_TERMS = (
    "sarvashtakavarga", "moolatrikona", "yogakaraka", "vargottama", "exalted",
    "debilitated", "combust", "kendra", "trikona", "kind_planet",
    "dhana_yoga", "gana", "guna", "koota", "graha_maitri", "bhakoot", "nadi",
    "yoni", "tara", "vashya", "varna", "manglik", "shukla", "krishna",
    "vishti", "siddhi_yoga", "durmuhurtam", "varjyam", "sade_sati",
)


def test_the_new_terms_are_there():
    ids = {entry["id"] for entry in GLOSSARY}
    for term in NEW_TERMS:
        assert term in ids, term


@pytest.mark.parametrize("text, expected", [
    ("Your sarvashtakavarga has 30 points.", ["sarvashtakavarga"]),
    ("The ashtakavarga of Saturn", ["ashtakavarga"]),
    ("Saturn is your yogakaraka and vargottama.",
     ["yogakaraka", "vargottama"]),
    ("Two kind planets form a Dhana yoga.", ["kind_planet", "dhana_yoga"]),
    ("Your 36-guna match: Nadi and Bhakoot.", ["guna", "nadi", "bhakoot"]),
    ("Shukla Tritiya, a Siddhi yoga and no Vishti.",
     ["shukla", "siddhi_yoga", "vishti"]),
    ("Leave out Durmuhurtam and Varjyam.", ["durmuhurtam", "varjyam"]),
])
def test_the_new_terms_are_found(text, expected):
    assert found(text) == expected


def test_a_book_title_alone_adds_no_term():
    assert found("Muhurta Chintamani 1.34 and Brihat Parashara Hora Shastra "
                 "41.16, with Phaladeepika 26.") == []
    assert found("Muhurta Chintamani names the muhurta.") == ["muhurta"]


def test_a_report_can_give_a_word_its_own_meaning():
    usual = {entry["id"]: entry["meaning"] for entry in GLOSSARY}
    text = "Abhijit and the yoga of the day"
    for entry in find_terms(text):
        assert entry["meaning"] == usual[entry["id"]]
    milan = {entry["id"]: entry["meaning"]
             for entry in find_terms(text, ("milan",))}
    assert milan["abhijit"] == REPORT_MEANINGS["milan"]["abhijit"]
    assert milan["yoga"] == usual["yoga"]
    muhurta = {entry["id"]: entry["meaning"]
               for entry in find_terms(text, ("muhurta",))}
    assert muhurta["yoga"] == REPORT_MEANINGS["muhurta"]["yoga"]
    assert muhurta["abhijit"] == usual["abhijit"]
    # The table itself is never changed by an override.
    assert {entry["id"]: entry["meaning"] for entry in GLOSSARY} == usual


def test_report_meanings_are_complete_and_calm():
    ids = {entry["id"] for entry in GLOSSARY}
    for meanings in REPORT_MEANINGS.values():
        for term, meaning in meanings.items():
            assert term in ids, term
            assert 30 <= len(meaning) <= 260 and meaning.endswith(".")
            assert not re.search(
                r"\b(?:death|illness|accident|remed\w+|gemstones?|curse\w*"
                r"|dosha\w*)\b", meaning, re.I,
            )


def test_matching_words_stay_calm():
    """Manglik, Varna and Sade Sati are explained without fear or caste."""
    entries = {entry["id"]: entry for entry in GLOSSARY}
    for term in ("manglik", "varna", "sade_sati", "gana"):
        meaning = entries[term]["meaning"]
        assert not re.search(
            r"\b(?:curse\w*|remed\w+|dosha\w*|bad|danger\w*|fear\w*|demon\w*"
            r"|unlucky|inauspicious)\b", meaning, re.I,
        ), term
    assert "not caste" in entries["varna"]["term"]
