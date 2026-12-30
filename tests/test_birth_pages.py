"""The pages of a paid PDF that every printed kundli opens with: the cover,
the birth details, the places of the planets and the mahadasha dates."""

from datetime import date, datetime, timedelta, timezone
from io import BytesIO

import pytest
from made_up_charts import main_chart
from pypdf import PdfReader

from vama import calculate_chart
from vama.constants import PLANET_NAMES, SIGN_LORDS
from vama.dasha import exact_date
from vama.reports import REPORTS
from vama_web.exports import report_pdf
from vama_web.exports.birth_pages import (
    LAST_AGE, Person, dasha_table, degrees_text, joined_rows, month_of,
    person_rows, star_rows, zone_text,
)
from vama_web.exports.look import NOW as NOW_COLOUR, colour
from vama_web.exports.pages import LAYOUTS
from vama_web.samples import (
    PARTNER_PLACE, SAMPLE_PLACE, sample_chart, sample_partner,
    sample_report_for,
)

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
TODAY = date(2026, 12, 7)
KINDS = {kind.id: kind for kind in REPORTS}
both_layouts = pytest.mark.parametrize("layout", sorted(LAYOUTS))


def squeeze(text: str) -> str:
    """Takes a text. Gives it without spaces, as lines may break anywhere."""
    return "".join(text.split())


def pages_of(kind_id: str, **changes) -> list[str]:
    """Makes the sample of a report as a buyer's file. Gives the text of
    every page without spaces."""
    given = {"name": "Asha Rao", "place": SAMPLE_PLACE} | changes
    if KINDS[kind_id].needs == "partner":
        given |= {"partner": sample_partner(), "partner_place": PARTNER_PLACE}
    name = given.pop("name")
    data = report_pdf([sample_report_for(KINDS[kind_id], NOW)],
                      sample_chart(), name, TODAY, **given)
    return [squeeze(page.extract_text()) for page in PdfReader(
        BytesIO(data)).pages]


def rows_of(table) -> list[list[str]]:
    """Takes a drawn table. Gives the words of every cell, "" for a picture."""
    rows = []
    for line in table._cellvalues:
        cells = []
        for cell in line:
            words = getattr(cell, "getPlainText", None)
            cells.append(words() if words else "")
        rows.append(cells)
    return rows


@both_layouts
def test_the_pages_come_in_the_order_of_a_printed_kundli(layout):
    texts = pages_of("spouse", layout=layout)
    places = []
    for words in ("Keypoints", "ContentsKeypoints", "Birthdetails",
                  "Planetpositions", "Mahadashadates", "Chapter1"):
        # From page 2 on, and the headings, not the lines of the contents.
        for number, text in enumerate(texts[1:], start=1):
            if words in text and (
                "ContentsKeypoints" not in text or "Contents" in words
                or words == "Keypoints" and number == 1
            ):
                places.append(number)
                break
    assert len(places) == 6
    assert places == sorted(places)
    assert places[0] == 1


@both_layouts
def test_the_cover_has_the_name_and_the_birth(layout):
    cover = pages_of("career", layout=layout)[0]
    chart = sample_chart()
    born = chart.local_time
    for words in ("Asha Rao", f"{born.day} {born:%B %Y}", SAMPLE_PLACE):
        assert squeeze(words) in cover, words
    # A file without a name or a place has a full cover too.
    bare = pages_of("career", layout=layout, name="", place="")[0]
    assert "Asha" not in bare and squeeze(SAMPLE_PLACE) not in bare
    assert squeeze(f"{born.day} {born:%B %Y}") in bare


def test_the_birth_details_are_those_of_the_chart():
    chart = sample_chart()
    person = Person("You", chart, "Asha Rao", SAMPLE_PLACE)
    details = dict(person_rows(person))
    assert details["Name"] == "Asha Rao"
    assert details["Birth place"] == SAMPLE_PLACE
    assert details["Weekday"] == f"{chart.local_time:%A}"
    assert details["Latitude"].startswith(f"{abs(chart.latitude):.2f}")
    stars = dict(star_rows(person))
    moon = chart.planets["Moon"].point
    assert stars["Rashi"] == f"{moon.rashi} ({moon.sign})"
    assert stars["Rashi lord"] == SIGN_LORDS[moon.sign_index]
    assert stars["Nakshatra"] == f"{moon.nakshatra}, pada {moon.pada}"
    text = "".join(pages_of("career"))
    for value in list(details.values()) + list(stars.values()):
        assert squeeze(value) in text, value
    # What was not given leaves no empty row.
    unnamed = dict(person_rows(Person("You", chart)))
    assert "Name" not in unnamed and "Birth place" not in unnamed


@pytest.mark.parametrize("degrees, names, words", [
    (17.384, "NS", "17.38° N"), (-33.868, "NS", "33.87° S"),
    (-0.127, "EW", "0.13° W"), (0, "EW", "0.00° E"),
])
def test_degrees_in_words(degrees, names, words):
    assert degrees_text(degrees, names) == words


@pytest.mark.parametrize("hours, words", [
    (5.5, "UTC+5:30"), (-3.5, "UTC-3:30"), (0, "UTC+0:00"),
    (5.75, "UTC+5:45"),
])
def test_time_zone_in_words(hours, words):
    zone = timezone(timedelta(hours=hours))
    assert zone_text(datetime(1995, 6, 1, 12, tzinfo=zone)) == words


@both_layouts
def test_the_planet_table_has_all_nine_planets_and_the_lagna(layout):
    chart = sample_chart()
    texts = pages_of("wealth", layout=layout)
    start = 0
    for number, text in enumerate(texts):
        if "Planetpositions" in text and "ContentsKeypoints" not in text:
            start = number
            break
    found = "".join(texts[start:start + 3])
    assert "Lagna" in found
    for name in PLANET_NAMES:
        place = chart.planets[name].point
        assert name in found
        assert squeeze(f"{place.nakshatra}") in found, name


def test_the_mahadashas_follow_each_other_without_a_gap():
    chart = main_chart()
    rows = rows_of(dasha_table(chart, TODAY, TODAY, 499))[1:]
    periods = chart.dasha.mahadashas[:len(rows)]
    zone = chart.local_time.tzinfo
    for row, period in zip(rows, periods):
        assert row[1:4] == [
            period.lord, exact_date(period.start, zone),
            exact_date(period.end, zone),
        ]
    for before, after in zip(rows, rows[1:]):
        assert before[3] == after[2]
        assert int(after[4].split(" to ")[0]) < LAST_AGE
    # The table reaches old age and stops there.
    assert int(rows[-1][4].split(" to ")[1]) >= LAST_AGE - 20


def marked_rows(chart, first, last) -> list[int]:
    """Gives the numbers of the table rows with the colour of "now"."""
    table = dasha_table(chart, first, last, 499)
    rows = []
    for name, start, _end, *values in table._bkgrndcmds:
        if name == "BACKGROUND" and values[0] == colour(NOW_COLOUR):
            rows.append(start[1])
    return rows


def test_the_running_mahadasha_is_marked():
    chart = main_chart()
    for number, period in enumerate(chart.dasha.mahadashas[:5], start=1):
        middle = (period.start + (period.end - period.start) / 2).date()
        assert marked_rows(chart, middle, middle) == [number]
        # In the month of a change both periods run.
        first, last = month_of(f"{period.end:%B %Y}", middle)
        assert marked_rows(chart, first, last) == [number, number + 1]


def test_the_month_of_a_report():
    assert month_of("December 2026", TODAY) == (
        date(2026, 12, 1), date(2027, 1, 1)
    )
    assert month_of("", TODAY) == (TODAY, TODAY)


@both_layouts
def test_a_report_about_two_people_shows_both(layout):
    text = "".join(pages_of("milan", layout=layout))
    for chart in (sample_chart(), sample_partner()):
        born = chart.local_time
        moon = chart.planets["Moon"].point
        assert squeeze(f"{born.day} {born:%B %Y}") in text
        assert squeeze(f"{moon.nakshatra}, pada {moon.pada}") in text
    assert squeeze(SAMPLE_PLACE) in text
    assert squeeze(PARTNER_PLACE) in text


def test_two_people_with_different_details_share_the_rows():
    assert joined_rows(
        [("Name", "A"), ("Tithi", "one"), ("Birth place", "Pune")],
        [("Name", "B"), ("Tithi", "two")],
    ) == [("Tithi", "one", "two"), ("Birth place", "Pune", "")]


@both_layouts
def test_a_birth_far_north_and_long_names_still_make_a_file(layout):
    """In Haparanda the sun hardly sets in June, and a name may be long."""
    chart = calculate_chart(
        datetime(1990, 6, 21, 12), 65.85, 24.15, tz="Europe/Stockholm"
    )
    data = report_pdf(
        [sample_report_for(KINDS["career"], NOW)], chart,
        "Venkata Satyanarayana Lakshmi Narasimha Subrahmanyam Chandrasekhar",
        TODAY, layout=layout,
        place="Thiruvananthapuram International Airport Road, Kerala, India",
    )
    assert len(PdfReader(BytesIO(data)).pages) > 30


@both_layouts
def test_every_page_leads_back_to_the_contents(layout):
    data = report_pdf([sample_report_for(KINDS["love"], NOW)], sample_chart(),
                      "", TODAY, layout=layout)
    reader = PdfReader(BytesIO(data))
    contents = None
    for page in reader.pages[1:]:
        if "ContentsKeypoints" in squeeze(page.extract_text()):
            contents = page.indirect_reference.idnum
    for page in reader.pages[1:]:
        targets = [note.get_object()["/Dest"][0] for note in page["/Annots"]]
        assert contents in [target.idnum for target in targets]


def test_the_words_of_the_new_pages_are_explained():
    last = ""
    for text in pages_of("career"):
        if last or ("Astrologywordsexplained" in text
                    and "ContentsKeypoints" not in text):
            last += text
    for word in ("Ayanamsa", "Tithi", "Nadi", "Yoni", "Karana"):
        assert word in last, word
