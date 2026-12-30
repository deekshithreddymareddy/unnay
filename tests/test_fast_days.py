"""Tests for Ekadashi, Purnima and Amavasya: the rules (vama/fast_days.py)
and the three free pages (vama_web/fast_pages.py).

The days and times to compare with are those that two published almanacs gave
for New Delhi for 2027 (hindutone.com and panchangbodh.com, read on 25
December 2026).
"""

from datetime import date, datetime, timedelta, timezone

import pytest

from test_free_tools import Site, check_wording
from vama.fast_days import AMAVASYA, PURNIMA, ekadashis, moon_tithis
from vama.muhurta import Place

DELHI = Place(28.6139, 77.2090, "Asia/Kolkata", "Delhi")
YEAR = (date(2027, 1, 1), date(2028, 1, 1))

# The day of the fast for families, for Vaishnavas, and when it is broken.
EKADASHIS = """
Saphala 01-03 01-03 01-04 07:14 09:18
Pausha Putrada 01-18 01-19 01-19 13:34 15:41
Shattila 02-02 02-02 02-03 07:08 09:19
Jaya 02-17 02-17 02-18 06:57 09:12
Vijaya 03-04 03-04 03-05 06:42 09:02
Amalaki 03-18 03-18 03-19 07:14 08:52
Papamochani 04-02 04-02 04-03 13:39 16:09
Kamada 04-17 04-17 04-18 05:53 07:43
Varuthini 05-02 05-02 05-03 05:39 08:18
Mohini 05-16 05-16 05-17 05:29 08:12
Apara 06-01 06-01 06-02 05:23 08:09
Nirjala 06-14 06-14 06-15 13:45 16:32
Yogini 06-30 06-30 07-01 05:26 08:13
Devshayani 07-14 07-14 07-15 05:32 08:18
Kamika 07-29 07-30 07-30 13:48 16:31
Shravana Putrada 08-12 08-12 08-13 13:45 16:24
Aja 08-28 08-28 08-29 05:57 08:31
Parivartini 09-11 09-11 09-12 06:04 08:33
Indira 09-26 09-26 09-27 06:11 08:35
Papankusha 10-11 10-11 10-12 06:19 08:38
Rama 10-25 10-26 10-26 13:12 15:26
Devutthana 11-10 11-10 11-11 06:40 08:50
Utpanna 11-24 11-24 11-25 06:51 08:58
Mokshada 12-09 12-09 12-10 13:15 15:20
Saphala 12-23 12-23 12-24 07:10 09:14
""".strip().splitlines()

# The month, the day of the bath, the day of the fast, and the tithi.
PURNIMAS = """
Pausha 01-22 01-22 01-21T21:29 01-22T17:46
Magha 02-20 02-20 02-20T07:59 02-21T04:52
Phalguna 03-22 03-22 03-21T18:21 03-22T16:13
Chaitra 04-20 04-20 04-20T04:51 04-21T03:56
Vaishakha 05-20 05-20 05-19T16:02 05-20T16:28
Jyeshtha 06-18 06-18 06-18T04:34 06-19T06:13
Ashadha 07-18 07-18 07-17T18:48 07-18T21:14
Shravana 08-17 08-16 08-16T10:28 08-17T12:58
Bhadrapada 09-15 09-15 09-15T02:48 09-16T04:32
Ashwina 10-15 10-15 10-14T18:49 10-15T19:16
Kartika 11-14 11-13 11-13T09:55 11-14T08:55
Margashirsha 12-13 12-13 12-12T23:54 12-13T21:38
""".strip().splitlines()

# The month, the day of the bath, the day for the ancestors, and the tithi.
AMAVASYAS = """
Pausha 01-07 01-07 01-06T23:13 01-08T01:53
Magha 02-06 02-06 02-05T19:05 02-06T21:25
Phalguna 03-08 03-07 03-07T13:46 03-08T14:58
Chaitra 04-06 04-06 04-06T05:40 04-07T05:20
Vaishakha 05-06 05-06 05-05T18:16 05-06T16:27
Jyeshtha 06-04 06-04 06-04T04:05 06-05T01:09
Ashadha 07-04 07-03 07-03T12:05 07-04T08:31
Shravana 08-02 08-02 08-01T19:19 08-02T15:34
Bhadrapada 08-31 08-31 08-31T02:40 08-31T23:10
Ashwina 09-30 09-29 09-29T10:54 09-30T08:05
Kartika 10-29 10-29 10-28T20:47 10-29T19:05
Margashirsha 11-28 11-27 11-27T09:07 11-28T08:53
Pausha 12-27 12-27 12-27T00:22 12-28T01:41
""".strip().splitlines()


def near(moment: datetime, text: str) -> bool:
    """True if a local moment is within two minutes of "01-04T07:14"."""
    wanted = datetime.fromisoformat(f"2027-{text}").replace(
        tzinfo=moment.tzinfo
    )
    return abs(moment - wanted) <= timedelta(minutes=2)


def test_every_ekadashi_of_2027_agrees_with_the_almanacs():
    found = ekadashis(DELHI, *YEAR)
    assert len(found) == len(EKADASHIS) == 25
    for item, line in zip(found, EKADASHIS):
        name, fast, other, broken, start, end = line.rsplit(" ", 5)
        assert item.name == name
        assert item.fast.day == date.fromisoformat(f"2027-{fast}"), line
        vaishnava = item.vaishnava or item.fast
        assert vaishnava.day == date.fromisoformat(f"2027-{other}"), line
        assert near(item.fast.break_from, f"{broken}T{start}"), line
        assert near(item.fast.break_until, f"{broken}T{end}"), line


@pytest.mark.parametrize("kind, lines", [
    (PURNIMA, PURNIMAS), (AMAVASYA, AMAVASYAS),
])
def test_every_full_and_new_moon_of_2027_agrees(kind, lines):
    found = moon_tithis(kind, DELHI, *YEAR)
    assert len(found) == len(lines)
    for item, line in zip(found, lines):
        month, day, other, start, end = line.split()
        assert item.month == month
        assert item.day == date.fromisoformat(f"2027-{day}"), line
        assert item.other_day == date.fromisoformat(f"2027-{other}"), line
        assert near(item.start, start) and near(item.end, end), line
        assert (item.moonrise is not None) == (kind == PURNIMA)


def test_an_extra_month_has_its_own_names():
    """In 2026 an extra Jyeshtha ran from 17 May to 15 June."""
    names = [item.name for item in ekadashis(
        DELHI, date(2026, 5, 1), date(2026, 7, 1)
    )]
    assert names == ["Apara", "Padmini", "Parama", "Nirjala"]
    moons = moon_tithis(PURNIMA, DELHI, date(2026, 5, 1), date(2026, 7, 1))
    assert [item.extra for item in moons] == [False, True, False]


def test_the_rules_hold_for_many_years_and_places():
    """The fast is never broken before it is over, and a Vaishnava day is the
    same day or the next one."""
    for place in (DELHI, Place(8.5, 76.95, "Asia/Kolkata", "Kochi"),
                  Place(51.5, -0.13, "Europe/London", "London")):
        for year in range(2020, 2040, 3):
            found = ekadashis(place, date(year, 1, 1), date(year + 1, 1, 1))
            assert 23 <= len(found) <= 26
            for item in found:
                for fast in (item.fast, item.vaishnava or item.fast):
                    assert fast.break_from < fast.break_until
                    assert fast.break_from.date() == (
                        fast.day + timedelta(days=1)
                    )
                    assert fast.break_from > item.end
                if item.vaishnava:
                    assert item.vaishnava.day - item.fast.day == (
                        timedelta(days=1)
                    )


# --- The pages ---------------------------------------------------------------

@pytest.fixture
def site(tmp_path):
    """Gives the site with a new database."""
    return Site(tmp_path / "orders.db", SITE_URL="https://vama.example/")


@pytest.mark.parametrize("path, words", [
    ("/ekadashi", ("Pausha Putrada Ekadashi", "Vaishnava fast: Tuesday, 19",
                   "Break the fast on 4 January, 7:14 AM to 9:19 AM.")),
    ("/purnima", ("Kartika Purnima (Dev Deepawali)", "The Moon rises at",
                  "Fast: Saturday, 13 November 2027.")),
    ("/amavasya", ("Magha Amavasya (Mauni Amavasya, Shani Amavasya)",
                   "Phalguna Amavasya (Somvati)", "Kartika Amavasya (Diwali)",
                   "Tithi: 31 August, 2:41 AM to 11:11 PM.")),
])
def test_each_page_lists_the_year(site, path, words):
    page = site.client.get(path).text
    for text in words:
        assert text in page
    check_wording(page)
    assert "Delhi</h1>" in site.client.get(f"{path}?city=nowhere").text
    assert "Chennai</h1>" in site.client.get(f"{path}?city=chennai").text
    assert f"https://vama.example{path}</loc>" in site.client.get(
        "/sitemap.xml"
    ).text


def test_the_next_year_appears_in_october(tmp_path):
    for month, years in ((9, "Ekadashi 2027 in"),
                         (10, "Ekadashi 2027 and 2028 in")):
        now = datetime(2027, month, 5, tzinfo=timezone.utc)
        site = Site(tmp_path / f"{month}.db", NOW=lambda now=now: now)
        assert years in site.client.get("/ekadashi").text


def test_the_calendar_file_holds_every_day_once(site):
    answer = site.client.get("/ekadashi.ics?city=pune")
    assert answer.mimetype == "text/calendar"
    assert 'filename="ekadashi-pune.ics"' in (
        answer.headers["Content-Disposition"]
    )
    lines = answer.text.replace("\r\n ", "").split("\r\n")
    ids = [line for line in lines if line.startswith("UID:")]
    assert len(ids) == len(set(ids)) >= 25
    assert "UID:ekadashi-pune-2027-01-03@unnay" in ids
    assert "SUMMARY:Saphala Ekadashi" in lines
    assert all(len(line.encode()) <= 75 for line in answer.text.split("\r\n"))
