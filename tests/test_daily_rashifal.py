"""Aaj ka rashifal: the Moon from each rashi (vama/rashi_day.py) and the
pages /rashifal/today."""

from datetime import date, datetime, timedelta, timezone
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama.constants import RASHIS
from vama.daily_panchang import daily_panchang
from vama.meanings.moon_day import MOON_DAY, STAR_DAYS
from vama.muhurta import STAR_KINDS, moon_points
from vama.rashi_day import (
    HELPFUL, MIXED, QUIET, level_of, moon_parts, rashi_parts, star_kind,
)
from vama_web.daily_rashifal import (
    channel_text, day_line, message, moon_text, part_row, slow_text, star_text,
)
from vama_web.places import default_index
from vama_web.rashifal import RASHI_IDS
from vama_web.star_tools import city_places

CHRISTMAS = date(2026, 12, 25)
DELHI = city_places(default_index())["delhi"]


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def site_at(database, *moment):
    """Gives the website at a moment in UTC."""
    now = datetime(*moment, tzinfo=timezone.utc)
    return Site(database, NOW=lambda: now)


# --- The calculation ---------------------------------------------------------

def test_the_parts_fill_each_day_and_match_the_panchang():
    changes = 0
    for number in range(120):
        day = CHRISTMAS + timedelta(days=number)
        parts = moon_parts(day)
        assert len(parts) in (1, 2)
        assert parts[0].start.date() == day and parts[0].start.hour == 0
        assert parts[-1].end - parts[0].start == timedelta(days=1)
        for before, after in zip(parts, parts[1:]):
            changes += 1
            assert after.start == before.end
            assert after.sign_index == (before.sign_index + 1) % 12
        # The sign at sunrise is the one of the daily panchang.
        panchang = daily_panchang(DELHI, day)
        at_sunrise = next(part for part in parts
                          if part.start <= panchang.sunrise < part.end)
        assert at_sunrise.sign_index == panchang.moon_signs[0].kind
    # The Moon needs about 27.3 days for the twelve signs.
    assert 50 <= changes <= 55


def test_the_levels_agree_with_the_wedding_and_muhurat_rules():
    levels = {house: level_of(house) for house in range(1, 13)}
    assert [house for house in levels if levels[house] == HELPFUL] == [
        1, 3, 6, 7, 10, 11
    ]
    assert [house for house in levels if levels[house] == QUIET] == [4, 8, 12]
    for house, level in levels.items():
        bright, dark = moon_points(house, 10), moon_points(house, 25)
        assert (bright == dark > 0) == (level == HELPFUL)
        assert (bright == 0) == (level == QUIET)
        assert (bright > dark) == (level == MIXED)


def test_every_day_has_each_house_once():
    for part in range(len(moon_parts(CHRISTMAS))):
        houses = [rashi_parts(sign, CHRISTMAS)[part].house
                  for sign in range(12)]
        assert sorted(houses) == list(range(1, 13))


def test_the_kind_of_the_star():
    kinds = {star_kind(CHRISTMAS + timedelta(days=number))[1]
             for number in range(28)}
    assert kinds == set(STAR_KINDS) == set(STAR_DAYS)


# --- The words ---------------------------------------------------------------

def test_the_texts_are_calm_and_short():
    assert set(MOON_DAY) == set(range(1, 13))
    for meaning in MOON_DAY.values():
        assert len(meaning.theme) <= 30 and not meaning.theme.endswith(".")
        for text in (meaning.reading, meaning.helps, meaning.later):
            assert text.endswith(".")
            for word in ("ill", "sick", "fear", "loss", "lucky", "enemy"):
                assert word not in text.lower().replace(".", "").split()


def test_the_lines_of_a_day_with_a_change():
    # On 25 December 2026 the Moon goes from Gemini into Cancer.
    first, second = rashi_parts(0, CHRISTMAS)
    assert (first.house, second.house) == (3, 4)
    assert part_row(first)["when"] == "until 5:33 PM"
    assert part_row(second)["when"] == "from 5:33 PM"
    assert day_line([first, second]) == (
        "Courage pays. From 5:33 PM: home first"
    )
    assert moon_text(CHRISTMAS) == (
        "The Moon is in Mithuna (Gemini) until 5:33 PM, then in Karka "
        "(Cancer)"
    )
    whole = CHRISTMAS + timedelta(days=1)
    assert day_line(rashi_parts(0, whole)) == "Home first"
    assert moon_text(whole).endswith("Karka (Cancer) all day")


def test_a_change_at_night_is_left_out():
    """On 1 January 2027 the Moon changes its sign at 4:47 AM."""
    early = date(2027, 1, 1)
    assert "until 4:47 AM" in moon_text(early)
    parts = rashi_parts(0, early)
    assert [part.house for part in parts] == [7]
    assert parts[0].alone and part_row(parts[0])["when"] == ""
    for number in range(60):
        for part in rashi_parts(3, early + timedelta(days=number)):
            if not part.alone:
                changed = min(part.part.end, part.part.start + timedelta(1))
                start = part.part.start
                hour = start.hour if start.hour else changed.hour
                assert 6 <= hour < 22


def test_the_message_for_a_channel():
    text = channel_text(CHRISTMAS, DELHI, "Delhi", "https://unnay.example")
    lines = text.splitlines()
    assert lines[0] == "*Aaj ka rashifal, Friday, 25 December 2026*"
    assert [line.split(":")[0] for line in lines[3:15]] == list(RASHIS)
    assert lines[-2].startswith("Rahu Kaal in Delhi: ")
    assert len(text) < 1200
    # No day says the same as the day before.
    days = [channel_text(CHRISTMAS + timedelta(days=number), DELHI, "", "")
            for number in range(40)]
    for before, after in zip(days, days[1:]):
        assert before.splitlines()[3:15] != after.splitlines()[3:15]


def test_the_message_names_the_rashis_with_a_helpful_moon():
    text = message(CHRISTMAS, "https://unnay.example/rashifal/today")
    for sign, rashi in enumerate(RASHIS):
        good = all(level_of(part.house) == HELPFUL
                   for part in rashi_parts(sign, CHRISTMAS))
        assert (rashi in text.split("helpful")[1]) == good
    assert text.endswith("https://unnay.example/rashifal/today")


def test_the_lines_on_the_star_and_the_month():
    assert star_text(CHRISTMAS).startswith("At noon it stands in ")
    seen = set()
    for month in range(1, 13):
        for sign in range(12):
            text = slow_text(sign, date(2027, month, 10))
            assert "None" not in text and "  " not in text
            seen.add(text.split(" of the four")[0].split()[-1])
    assert {"none", "one", "two"} <= seen


# --- The pages ---------------------------------------------------------------

def test_the_page_for_all_rashis(database):
    site = site_at(database, 2026, 12, 25, 6)
    page = unescape(site.client.get("/rashifal/today").text)
    check_wording(page)
    assert "Friday, 25 December 2026" in page
    for name, rashi in zip(RASHI_IDS, RASHIS):
        assert f'href="/rashifal/today/{name}"' in page and rashi in page
    assert "https://wa.me/" in page or "whatsapp" in page
    assert '"datePublished": "2026-12-25"' in page


@pytest.mark.parametrize("rashi", RASHI_IDS)
def test_the_page_of_each_rashi(database, rashi):
    site = site_at(database, 2027, 3, 14, 6)
    page = unescape(site.client.get(f"/rashifal/today/{rashi}").text)
    check_wording(page)
    assert "None" not in page
    assert "Rahu Kaal:" in page and "Good for today:" in page
    assert "Mon, 15\u00a0Mar" in page and "Sun, 21\u00a0Mar" in page
    assert f'href="/rashifal/2027/{rashi}"' in page


def test_the_day_begins_at_midnight_in_india(database):
    """18:29 UTC is 11:59 PM in India, and 18:30 is the next day."""
    before = site_at(database, 2026, 12, 25, 18, 29)
    after = site_at(database, 2026, 12, 25, 18, 30)
    assert "25 December 2026" in before.client.get("/rashifal/today").text
    assert "26 December 2026" in after.client.get("/rashifal/today").text


def test_the_last_day_of_the_year(database):
    site = site_at(database, 2026, 12, 31, 12)
    page = site.client.get("/rashifal/today/mesha").text
    assert "Thu, 7\u00a0Jan" in page


def test_an_unknown_rashi_and_the_ways_in(site):
    assert site.client.get("/rashifal/today/aries").status_code == 404
    for path in ("/rashifal", "/rashifal/2027/mesha", "/free-tools"):
        assert "/rashifal/today" in site.client.get(path).text
    assert "/rashifal/today/meena" in site.client.get("/sitemap.xml").text
