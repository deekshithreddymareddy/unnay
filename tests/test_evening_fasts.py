"""Tests for Pradosh and Sankashti Chaturthi: the rules
(vama/evening_fasts.py) and the two free pages (vama_web/fast_pages.py).

The days and times to compare with are those that two published almanacs gave
for New Delhi for 2027 (hindutone.com and panchangbodh.com, read on 25
December 2026).
"""

from datetime import date, datetime, timedelta

import pytest

from test_free_tools import Site, check_wording
from vama.evening_fasts import pradosh_time, pradoshes, sankashtis
from vama.muhurta import Place

DELHI = Place(28.6139, 77.2090, "Asia/Kolkata", "Delhi")
KOLKATA = Place(22.5726, 88.3639, "Asia/Kolkata", "Kolkata")
YEAR = (date(2027, 1, 1), date(2028, 1, 1))

# The day of each Pradosh and the hours of the worship.
PRADOSHES = """
01-05 17:38 20:21 | 01-20 17:50 20:31 | 02-03 18:02 20:39 | 02-18 18:13 20:46
03-05 18:23 20:51 | 03-20 18:32 20:45 | 04-04 18:41 20:58 | 04-18 18:48 21:01
05-03 20:03 21:06 | 05-17 19:06 21:10 | 06-02 19:15 21:17 | 06-16 19:21 21:21
07-01 19:23 21:24 | 07-15 19:21 21:23 | 07-31 19:13 21:19 | 08-14 19:02 21:11
08-29 18:47 21:01 | 09-13 18:29 20:48 | 09-27 18:12 20:36 | 10-12 17:55 20:24
10-27 17:40 20:14 | 11-11 17:30 20:08 | 11-25 17:24 20:06 | 12-11 17:25 20:09
12-25 17:31 20:15
"""

# The form of Ganesha, the day and the moonrise of the Moon's centre.
SANKASHTIS = """
Lambodara 01-25 21:16
Dwijapriya 02-24 22:03
Bhalachandra 03-25 21:49
Vikata 04-24 22:32
Ekadanta 05-23 22:03
Krishnapingala 06-22 21:57
Gajanana 07-22 21:27
Heramba 08-20 20:27
Vighnaraja 09-19 20:08
Vakratunda 10-18 19:35
Ganadhipa 11-17 20:26
Akhuratha 12-16 20:30
""".strip().splitlines()


def minutes_from(moment: datetime, day: str, clock: str) -> float:
    """Gives how many minutes a local moment is after a day and an hour."""
    wanted = datetime.fromisoformat(f"2027-{day}T{clock}").replace(
        tzinfo=moment.tzinfo
    )
    return (moment - wanted) / timedelta(minutes=1)


def test_every_pradosh_of_2027_agrees_with_the_almanacs():
    found = pradoshes(DELHI, *YEAR)
    lines = [line.split() for line in PRADOSHES.replace("\n", "|").split("|")
             if line.strip()]
    assert len(found) == len(lines) == 25
    for item, (day, opens, closes) in zip(found, lines):
        assert item.day == date.fromisoformat(f"2027-{day}")
        assert abs(minutes_from(item.worship_from, day, opens)) <= 2, day
        assert abs(minutes_from(item.worship_until, day, closes)) <= 2, day


def test_every_sankashti_of_2027_agrees_with_the_almanacs():
    found = sankashtis(DELHI, *YEAR)
    assert len(found) == len(SANKASHTIS) == 12
    for item, line in zip(found, SANKASHTIS):
        name, day, rise = line.split()
        assert item.name == name
        assert item.day == date.fromisoformat(f"2027-{day}")
        # The page says that ours is about five minutes earlier.
        assert -7 <= minutes_from(item.moonrise, day, rise) <= -2, line


def test_two_cities_can_have_different_days():
    """In December 2026 Kolkata fasted a day after Delhi."""
    span = (date(2026, 12, 20), date(2027, 1, 1))
    assert [item.day.day for item in sankashtis(DELHI, *span)] == [26]
    assert [item.day.day for item in sankashtis(KOLKATA, *span)] == [27]


def test_an_extra_month_has_its_own_ganesha():
    """In 2026 an extra Jyeshtha ran from 17 May to 15 June."""
    found = sankashtis(DELHI, date(2026, 5, 1), date(2026, 8, 1))
    assert [item.name for item in found] == [
        "Ekadanta", "Vibhuvana", "Krishnapingala",
    ]


@pytest.mark.parametrize("place", [
    DELHI, KOLKATA, Place(8.5, 76.95, "Asia/Kolkata", "Kochi"),
    Place(51.5, -0.13, "Europe/London", "London"),
])
def test_the_rules_hold_for_many_years(place):
    """No day comes twice, none is left out, and the worship is in the
    evening of its day."""
    for year in range(2020, 2040, 4):
        span = (date(year, 1, 1), date(year + 1, 1, 1))
        found = pradoshes(place, *span)
        assert 24 <= len(found) <= 26
        for item in found:
            opens, closes = pradosh_time(place, item.day)
            assert item.worship_from < item.worship_until
            assert item.worship_from.date() == item.day
            length = (item.worship_until - item.worship_from).total_seconds()
            assert length / 86400 <= closes - opens + 1e-6
        days = [item.day for item in found]
        gaps = [(after - day).days for day, after in zip(days, days[1:])]
        assert min(gaps) >= 13 and max(gaps) <= 17
        moons = sankashtis(place, *span)
        assert 12 <= len(moons) <= 13
        assert all(item.moonrise for item in moons)


# --- The pages ---------------------------------------------------------------

@pytest.fixture
def site(tmp_path):
    """Gives the site with a new database."""
    return Site(tmp_path / "orders.db", SITE_URL="https://vama.example/")


@pytest.mark.parametrize("path, words", [
    ("/pradosh", ("Bhaum Pradosh", "Shani Pradosh",
                  "Worship from 8:04 PM to 9:05 PM.")),
    ("/sankashti", ("Lambodara Sankashti (Sakat Chauth)",
                    "Vakratunda Sankashti (Karwa Chauth)",
                    "Krishnapingala Sankashti (Angarki)",
                    "The Moon rises at")),
])
def test_each_page_lists_the_year(site, path, words):
    page = site.client.get(path).text
    for text in words:
        assert text in page
    check_wording(page)
    assert "Chennai</h1>" in site.client.get(f"{path}?city=chennai").text
    assert f"https://vama.example{path}</loc>" in site.client.get(
        "/sitemap.xml"
    ).text
    answer = site.client.get(f"{path}.ics?city=pune")
    assert answer.mimetype == "text/calendar"
    assert answer.text.count("BEGIN:VEVENT") >= 12
