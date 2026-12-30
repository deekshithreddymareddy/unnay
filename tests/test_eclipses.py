"""Tests for the eclipses (vama/eclipses.py), the free page /grahan and the
section of the Year Ahead Report.

The times to compare with are those that Indian almanacs and newspapers gave
for these eclipses, to the minute or one beside it.
"""

from datetime import datetime, timedelta, timezone

import pytest

from test_free_tools import NOW, Site, chart_of, BIRTH, check_wording
from vama.eclipses import (
    ANNULAR, LUNAR, PARTIAL, PENUMBRAL, SOLAR, TOTAL, eclipses_between,
    good_rashis, seen_from,
)
from vama.reports.year_eclipses import (
    close_to, eclipse_facts, eclipse_section,
)

INDIA = timezone(timedelta(hours=5, minutes=30))
DELHI = (28.6139, 77.2090)
MUMBAI = (19.0760, 72.8777)


def on(day: str):
    """Takes a day such as "2027-08-02". Gives the eclipse around it."""
    noon = datetime.fromisoformat(day + "T12:00+00:00")
    found = eclipses_between(
        noon - timedelta(days=2), noon + timedelta(days=2)
    )
    assert len(found) == 1
    return found[0]


def near(moment, text: str) -> bool:
    """True if a moment is within two minutes of a time in India."""
    wanted = datetime.fromisoformat(text).replace(tzinfo=INDIA)
    return abs(moment - wanted) <= timedelta(minutes=2)


def test_the_year_2027_has_two_solar_and_three_faint_lunar_eclipses():
    found = eclipses_between(
        datetime(2027, 1, 1, tzinfo=timezone.utc),
        datetime(2028, 1, 1, tzinfo=timezone.utc),
    )
    assert [(item.kind, item.form) for item in found] == [
        (SOLAR, ANNULAR), (LUNAR, PENUMBRAL), (LUNAR, PENUMBRAL),
        (SOLAR, TOTAL), (LUNAR, PENUMBRAL),
    ]
    # Only the one of 2 August counts in India.
    assert [bool(seen_from(item, *DELHI)) for item in found] == [
        False, False, False, True, False,
    ]


def test_the_partial_eclipse_of_august_2027_in_two_cities():
    eclipse = on("2027-08-02")
    delhi = seen_from(eclipse, *DELHI)
    assert near(delhi.start, "2027-08-02T15:53")
    assert near(delhi.middle, "2027-08-02T16:29")
    assert near(delhi.end, "2027-08-02T17:02")
    assert delhi.covered == 8
    assert near(delhi.sutak, "2027-08-02T03:53")
    mumbai = seen_from(eclipse, *MUMBAI)
    assert mumbai.covered > 25
    assert not mumbai.rises and not mumbai.sets


def test_the_sun_can_set_before_the_end():
    seen = seen_from(on("2022-10-25"), *DELHI)
    assert near(seen.start, "2022-10-25T16:29")
    assert near(seen.end, "2022-10-25T17:41")
    assert seen.sets and not seen.rises


def test_the_moon_can_rise_during_an_eclipse():
    eclipse = on("2022-11-08")
    assert eclipse.form == TOTAL
    seen = seen_from(eclipse, *DELHI)
    assert near(seen.start, "2022-11-08T17:29")
    assert near(seen.end, "2022-11-08T18:19")
    assert seen.rises
    # Sutak counts from the real beginning, 2:39 PM, not from moonrise.
    assert near(seen.sutak, "2022-11-08T05:39")


def test_a_whole_lunar_eclipse():
    eclipse = on("2025-09-07")
    seen = seen_from(eclipse, *DELHI)
    assert near(seen.start, "2025-09-07T21:57")
    assert near(seen.end, "2025-09-08T01:26")
    assert seen.covered == 100
    partial = on("2023-10-28")
    assert partial.form == PARTIAL
    assert near(seen_from(partial, *DELHI).start, "2023-10-29T01:05")


def test_the_custom_counts_from_the_moon_sign():
    eclipse = on("2027-08-02")
    assert eclipse.sign_index == 3  # Karka
    # Karka is the 3rd, 6th, 10th and 11th sign from these four.
    assert good_rashis(eclipse) == [1, 5, 6, 10]


# --- The page ----------------------------------------------------------------

@pytest.fixture
def site(tmp_path):
    """Gives the site with a new database."""
    return Site(tmp_path / "orders.db", SITE_URL="https://vama.example/")


def test_the_page_names_the_next_eclipse_of_the_city(site):
    page = site.client.get("/grahan").text
    assert "Grahan 2027 in Delhi" in page
    assert '<p class="result">Surya Grahan, 2 August 2027</p>' in page
    for words in ("3:53 PM", "4:29 PM", "5:02 PM", "3:53 AM", "8% of the Sun"):
        assert words in page
    assert page.count("Too faint to count: no sutak.") == 3
    assert page.count("Not seen in Delhi") == 1
    assert "Surya Grahan, total, partial here" in page
    assert "Vrishabha, Kanya, Tula and Kumbha" in page
    assert "https://vama.example/grahan</loc>" in site.client.get(
        "/sitemap.xml"
    ).text
    check_wording(page)


def test_a_wrong_city_gives_the_first_one(site):
    assert "in Delhi</h1>" in site.client.get("/grahan?city=x").text
    assert "in Chennai</h1>" in site.client.get("/grahan?city=chennai").text


def test_the_page_without_a_visible_eclipse(tmp_path):
    late = datetime(2027, 8, 20, tzinfo=timezone.utc)
    site = Site(tmp_path / "orders.db", NOW=lambda: late)
    page = site.client.get("/grahan").text
    assert "Grahan 2028" in page
    assert "Chandra Grahan, 6 July 2028" in page
    assert "1:00 AM on 7 July" in page
    check_wording(page)


# --- The Year Ahead Report ---------------------------------------------------

def test_the_report_counts_the_house_from_the_lagna():
    chart = chart_of(BIRTH)
    rows = eclipse_facts(chart, NOW, NOW + timedelta(days=365))
    assert [row["date"] for row in rows] == ["6 February 2027",
                                             "2 August 2027"]
    lagna = chart.lagna.point.sign_index
    assert rows[1]["house"] == (3 - lagna) % 12 + 1
    assert rows[1]["seen"] and not rows[0]["seen"]
    part = eclipse_section(rows)
    assert len(part["table"]["rows"]) == 2
    assert "you can see the one of 2 August 2027" in " ".join(
        part["paragraphs"]
    )


def test_a_time_without_eclipses_and_a_planet_nearby():
    part = eclipse_section([])
    assert "None falls into your twelve months" in part["paragraphs"][1]
    chart = chart_of(BIRTH)
    eclipse = on("2027-08-02")
    moved = type(eclipse)(
        eclipse.kind, eclipse.form, eclipse.middle,
        (chart.planets["Moon"].point.longitude + 4) % 360, eclipse.shadow,
    )
    assert "Moon" in close_to(chart, moved)
