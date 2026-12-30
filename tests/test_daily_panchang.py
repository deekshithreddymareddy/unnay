"""The daily panchang (vama/daily_panchang.py) and its pages."""

import re
from datetime import UTC, date, datetime, timedelta
from html import unescape
from zoneinfo import ZoneInfo

import pytest
from test_free_tools import BIRTH, NOW, Site, check_wording

from vama import muhurta
from vama.daily_panchang import (
    CHOGHADIYA, DAY_ORDER, DAY_STARTS, NIGHT_ORDER, NIGHT_STARTS, WAITED_FOR,
    coming_tithis, daily_panchang, star_views,
)
from vama.matching import place_of_pada
from vama.wedding_year import person_of_moon
from vama_web.panchang_pages import star_answer
from vama_web.star_tools import CITIES

ZONE = ZoneInfo("Asia/Kolkata")
DELHI = muhurta.Place(28.6139, 77.209, "Asia/Kolkata", "Delhi")
DAY = date(2026, 12, 24)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def near(moment, day, hour, minute):
    """True if a moment is at most two minutes from a printed one."""
    printed = datetime(2026, 12, day, hour, minute, tzinfo=ZONE)
    return abs(moment - printed) <= timedelta(minutes=2)


# --- The calculation ---------------------------------------------------------

def test_the_day_agrees_with_printed_almanacs():
    """New Delhi, 24 December 2026, as kundligpt.com and vedicfeed.com print
    it. Read on 24 December 2026."""
    found = daily_panchang(DELHI, DAY)
    assert near(found.sunrise, 24, 7, 10) and near(found.sunset, 24, 17, 30)
    for spans, name, end in (
        (found.tithis, "Pratipada", (25, 3, 7)),
        (found.stars, "Ardra", (25, 1, 47)),
        (found.yogas, "Shukla", (24, 12, 51)),
        (found.karanas, "Balava", (24, 17, 2)),
    ):
        assert spans[0].name == name and near(spans[0].end, *end)
    assert found.karanas[1].name == "Kaulava"
    assert (found.lunar_month, found.lunar_month_north) == (
        "Margashirsha", "Pausha"
    )
    for span, start, end in (
        (found.rahu, (13, 38), (14, 55)), (found.gulika, (9, 45), (11, 3)),
        (found.yamaganda, (7, 10), (8, 28)),
        (found.abhijit, (11, 59), (12, 41)),
        (found.varjyams[0], (12, 12), (13, 35)),
    ):
        assert near(span.start, 24, *start) and near(span.end, 24, *end)
    printed_day = (
        ("Shubh", 7, 10), ("Rog", 8, 28), ("Udveg", 9, 45), ("Char", 11, 3),
        ("Labh", 12, 20), ("Amrit", 13, 38), ("Kaal", 14, 55),
        ("Shubh", 16, 13),
    )
    for span, (name, hour, minute) in zip(found.day_choghadiya, printed_day):
        assert span.name == name and near(span.start, 24, hour, minute)
    printed_night = (
        ("Amrit", 24, 17, 30), ("Char", 24, 19, 13), ("Rog", 24, 20, 55),
        ("Kaal", 24, 22, 38), ("Labh", 25, 0, 21), ("Udveg", 25, 2, 3),
        ("Shubh", 25, 3, 46), ("Amrit", 25, 5, 28),
    )
    for span, (name, *start) in zip(found.night_choghadiya, printed_night):
        assert span.name == name and near(span.start, *start)


def test_the_parts_cover_every_day_without_a_gap():
    for number in range(0, 400, 9):
        day = date(2026, 6, 1) + timedelta(days=number)
        found = daily_panchang(DELHI, day)
        for spans in (found.tithis, found.stars, found.yogas, found.karanas,
                      found.moon_signs):
            assert spans[0].start == found.sunrise
            assert spans[-1].end >= found.next_sunrise
            for before, after in zip(spans, spans[1:]):
                assert before.end == after.start
                assert before.kind != after.kind
        hours = found.day_choghadiya + found.night_choghadiya
        assert len(hours) == 16
        for before, after in zip(hours, hours[1:]):
            assert abs(before.end - after.start) < timedelta(seconds=1)
        assert abs(hours[-1].end - found.next_sunrise) < timedelta(seconds=1)
        assert (found.abhijit is None) == (day.weekday() == 2)
        # The same Rahu Kaal as in the Muhurat Report.
        start, end = muhurta.part_times(muhurta.read_day(DELHI, day), "rahu")
        assert found.rahu.start == muhurta.local_time(start, DELHI.zone)
        assert found.rahu.end == muhurta.local_time(end, DELHI.zone)


def test_the_choghadiya_tables_are_whole():
    assert set(DAY_ORDER) == set(NIGHT_ORDER) == set(CHOGHADIYA)
    assert set(DAY_STARTS) == set(NIGHT_STARTS) == set(CHOGHADIYA)
    # The last part of a day has the kind of its first.
    found = daily_panchang(DELHI, DAY)
    assert found.day_choghadiya[0].name == found.day_choghadiya[-1].name


def test_a_day_for_one_star_follows_the_muhurta_rules():
    for star in range(27):
        moon = place_of_pada(star, 2)
        person = person_of_moon(moon)
        found = daily_panchang(DELHI, DAY)
        taras, moons = star_views(person, found)
        assert len(taras) == len(found.stars)
        for view in taras:
            assert view.count == (view.span.kind - star) % 9 + 1
            if view.count in muhurta.GOOD_TARAS:
                assert view.suits
        for view in moons:
            assert view.suits == (view.count not in (4, 8, 12))
        assert star_answer(taras, moons, found.sunset).endswith(".")


@pytest.mark.parametrize("day", [
    date(2026, 12, 29), date(2027, 1, 26), date(2027, 1, 31),
    date(2027, 3, 31), date(2027, 7, 31),
])
def test_the_coming_tithis_at_the_end_of_a_month(day):
    # The list reaches into the month after the next one.
    found = coming_tithis(DELHI, day)
    names = {span.name for span in found}
    assert names == set(WAITED_FOR.values())
    for before, after in zip(found, found[1:]):
        assert before.end <= after.start < before.end + timedelta(days=13)
    for span in found:
        assert span.end - span.start < timedelta(hours=28)


def test_the_coming_tithis():
    found = coming_tithis(DELHI, DAY)
    assert {span.kind for span in found} == set(WAITED_FOR)
    assert [span.start for span in found] == sorted(
        span.start for span in found
    )
    for span in found:
        length = span.end - span.start
        assert timedelta(hours=19) < length < timedelta(hours=27)


# --- The pages ---------------------------------------------------------------

@pytest.mark.parametrize("path", [
    "/panchang", *[f"/panchang/{city}" for city in CITIES],
    "/panchang/hyderabad?star=rohini-2", "/panchang/delhi/2026-12-24",
])
def test_the_pages_open_and_keep_the_wording_rules(site, path):
    response = site.client.get(path)
    assert response.status_code == 200
    page = response.text
    assert "Rahu Kaal" in page and "Choghadiya" in page
    listed = "?" not in path and path.count("/") < 3
    assert ('name="robots" content="noindex"' not in page) == listed
    check_wording(page)


def test_the_form_leads_to_the_address_of_the_day(site):
    def goes_to(query):
        """Takes a query. Gives where the form leads."""
        response = site.client.get(f"/panchang?{query}")
        assert response.status_code == 302
        return response.headers["Location"]

    today = NOW.astimezone(ZONE).date()
    later = (today + timedelta(days=9)).isoformat()
    assert goes_to(f"city=pune&day={later}") == f"/panchang/pune/{later}"
    assert goes_to(f"city=pune&day={today}") == "/panchang/pune"
    assert goes_to(f"city=pune&day={later}&star=hasta-1") == (
        f"/panchang/pune/{later}?star=hasta-1"
    )
    for odd in ("city=paris&day=x", "city=&star=<b>", "day=1800-01-01",
                "day=9999-12-31"):
        assert goes_to(odd) == "/panchang/delhi"


@pytest.mark.parametrize("path", [
    "/panchang/paris", "/panchang/pune/2027-1-3", "/panchang/pune/20270103",
    "/panchang/pune/1900-01-01", "/panchang/pune/9999-12-31",
    "/panchang/pune/0001-01-01", "/panchang/pune/x",
])
def test_unknown_days_and_cities_are_not_found(site, path):
    assert site.client.get(path).status_code == 404


def test_an_unknown_star_changes_nothing(site):
    page = site.client.get("/panchang/pune?star=<script>").text
    assert "<script>" not in page.split("<main")[1].split("</main")[0]
    assert "Check my star" in page


def test_the_running_part_is_marked_only_today(site):
    assert site.client.get("/panchang/delhi").text.count(
        'aria-current="time"'
    ) == 1
    later = (NOW.astimezone(ZONE).date() + timedelta(days=3)).isoformat()
    page = site.client.get(f"/panchang/delhi/{later}").text
    assert 'aria-current="time"' not in page


def test_whatsapp_text_names_the_day_but_no_star(site):
    page = unescape(site.client.get("/panchang/delhi?star=rohini-2").text)
    link = re.search(r'https://wa\.me/\?text=([^"]+)', page).group(1)
    assert "Rahu%20Kaal" in link
    assert "rohini" not in link.lower().split("nakshatra")[0]
    assert "star%3D" not in link


def test_the_kundli_page_links_its_own_star(site):
    kundli = site.client.post("/kundli", data=BIRTH).location
    page = unescape(site.client.get(kundli).text)
    link = re.search(
        r'href="(/panchang/delhi\?star=[a-z-]+\d)#your-star"', page
    ).group(1)
    assert site.client.get(link).status_code == 200


def test_before_sunrise_the_page_leads_to_the_night_before(database):
    clock = [datetime(2026, 12, 24, 20, tzinfo=UTC)]
    early = Site(database, NOW=lambda: clock[0])
    page = early.client.get("/panchang/delhi").text
    assert "begins at sunrise" in page and 'aria-current="time"' not in page
    before = early.client.get("/panchang/delhi/2026-12-24").text
    assert before.count('aria-current="time"') == 1
    assert "begins at sunrise" not in before
    clock[0] = datetime(2026, 12, 25, 4, tzinfo=UTC)
    page = early.client.get("/panchang/delhi").text
    assert "begins at sunrise" not in page
    assert page.count('aria-current="time"') == 1
