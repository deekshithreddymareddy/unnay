"""The free page "Which mahadasha am I in?" and the nine learning pages on the
mahadashas."""

import re
from datetime import timedelta
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording
from test_future_spouse import charts, moved

from vama.constants import DASHA_SEQUENCE
from vama.dasha_marks import CARE_HOUSES, GOOD_HOUSES, dasha_marks, marks_text
from vama.meanings.dashas import DASHA_MEANINGS
from vama_web.dasha_page import dasha_answer
from vama_web.learn import PAGES, antardasha_table, dasha_slug, length_text

PAGE = "/mahadasha"
# What the old verses threaten with, and what we leave out.
HARSH = re.compile(
    r"death|die[sd]?\b|illness|disease|prison|poison|weapon|danger|"
    r"accident|widow|curse|remed", re.I,
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- The texts ---------------------------------------------------------------

def test_there_is_a_text_for_each_of_the_nine():
    assert list(DASHA_MEANINGS) != [] and set(DASHA_MEANINGS) == {
        lord for lord, _ in DASHA_SEQUENCE
    }
    for planet, meaning in DASHA_MEANINGS.items():
        text = " ".join(meaning)
        assert not HARSH.search(text), planet
        assert planet in text
        for sentence in (meaning.themes, meaning.helped, meaning.care,
                         meaning.helps):
            assert sentence.endswith(".") and "  " not in sentence
        first, last = meaning.verses.split(" to ")
        assert int(first) < int(last) <= 89


def test_the_verses_follow_each_other():
    """Chapter 47 goes from the Sun to Venus without a gap of many verses."""
    spans = sorted(
        tuple(int(number) for number in meaning.verses.split(" to "))
        for meaning in DASHA_MEANINGS.values()
    )
    for before, after in zip(spans, spans[1:]):
        assert after[0] == before[1] + 1


def test_the_words_of_the_years_are_right():
    names = {
        6: "Six", 7: "Seven", 10: "Ten", 16: "Sixteen", 17: "Seventeen",
        18: "Eighteen", 19: "Nineteen", 20: "Twenty",
    }
    for lord, years in DASHA_SEQUENCE:
        assert DASHA_MEANINGS[lord].themes.startswith(f"{names[years]} years")


# --- The table of antardashas ------------------------------------------------

def test_lengths_are_those_of_the_old_tables():
    assert length_text(18 * 18) == "2 years 8 months 12 days"
    assert length_text(7 * 7) == "4 months 27 days"
    assert length_text(20 * 6) == "1 year"
    rahu = antardasha_table("Rahu").rows
    assert [row[0].text for row in rahu][:3] == [
        "Rahu and Rahu", "Rahu and Jupiter", "Rahu and Saturn",
    ]
    assert rahu[1][1].text == "2 years 4 months 24 days"
    assert rahu[0][2].text == "at once"
    assert rahu[-1][2].text == "16 years 11 months 12 days"


@pytest.mark.parametrize("lord, years", DASHA_SEQUENCE)
def test_nine_antardashas_fill_the_mahadasha(lord, years):
    lengths = [years * other for _, other in DASHA_SEQUENCE]
    assert sum(lengths) == years * 120
    assert len(antardasha_table(lord).rows) == 9
    page = PAGES[dasha_slug(lord)]
    assert f"{years} years" in page.title


# --- What the old book looks at ----------------------------------------------

@pytest.mark.parametrize("chart", charts(30))
def test_the_marks_fit_the_chart(chart):
    for planet, place in chart.planets.items():
        marks = dasha_marks(chart, planet)
        helps, care = " ".join(marks["helps"]), " ".join(marks["care"])
        assert ("hard houses" in care) == (
            place.house in CARE_HOUSES
            and not (planet == "Ketu" and place.house == 6)
        )
        if place.house in GOOD_HOUSES:
            assert GOOD_HOUSES[place.house] in helps
        if planet in ("Rahu", "Ketu"):
            assert "its own sign" not in helps
            assert "debilitation" not in care
        else:
            assert not ("exaltation" in helps and "debilitation" in care)
        assert f"shares its sign with {planet}" not in helps + care
        assert marks_text(marks)


def test_a_planet_near_the_sun_is_called_combust():
    chart = charts(1)[0]
    sun = chart.planets["Sun"].point.longitude
    near = moved(chart, "Saturn", (sun + 2) % 360)
    assert any("combust" in line for line in dasha_marks(near, "Saturn")["care"])


# --- The page ----------------------------------------------------------------

@pytest.mark.parametrize("chart", charts(12))
def test_the_dates_follow_each_other(chart):
    answer = dasha_answer(chart, NOW)
    maha, antar = chart.dasha.at(NOW)
    assert answer["maha"]["lord"] == maha.lord
    assert answer["antar"]["lord"] == antar.lord
    assert [row["current"] for row in answer["rows"]].count(True) == 1
    assert [row["current"] for row in answer["antars"]].count(True) == 1
    assert answer["next_antar"]["start"] == answer["antar"]["end"]
    if answer["next_maha"]:
        assert answer["next_maha"]["start"] == answer["maha"]["end"]
    for before, after in zip(answer["rows"], answer["rows"][1:]):
        assert before["end"] == after["start"]
        assert before["age_to"] == after["age_from"]
    assert answer["part"]["current"]


def test_somebody_from_1905_gets_no_answer():
    chart = charts(1)[0]
    late = chart.dasha.mahadashas[-1].end + timedelta(days=1)
    assert dasha_answer(chart, late) is None


def test_the_answer_leads_to_the_year_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert not HARSH.search(page.split("<footer")[0])
    assert 'name="report" value="year"' in page
    assert 'name="answer" value="mahadasha_answer"' in page
    lord = re.search(r'class="dates">(\w+) mahadasha', page)[1]
    assert f'href="/learn/{lord.lower()}-mahadasha"' in page
    assert site.chart_count() == 0


def test_the_form_links_to_all_nine_pages(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    for lord, _ in DASHA_SEQUENCE:
        assert f'href="/learn/{lord.lower()}-mahadasha"' in page
        assert DASHA_MEANINGS[lord].themes in page


def test_a_learning_page_names_its_verses(site):
    page = site.client.get("/learn/rahu-mahadasha").text
    assert "Brihat Parashara Hora Shastra, chapter 47, verses 34 to 43" in page
    assert 'href="/mahadasha"' in page


def test_children_and_bad_dates_get_the_form_again(site):
    for changes in (CHILD, {"day": "31", "month": "2"}):
        answer = site.client.post(PAGE, data=BIRTH | changes)
        assert answer.status_code == 400
        assert 'role="alert"' in answer.text
