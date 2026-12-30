"""Tests for the festivals: the rules (vama/festivals.py) and the free page
/festivals (vama_web/festival_page.py).

The days of 2027 are those of three published lists for New Delhi
(astrosage.com, kundligpt.com and jagannathhora.com), read on 25 December
2026. For Janmashtami only the last one has 24 August, the day of the
midnight; the others have the day after. The days of 2026 are those of
calendarlabs.com, but for Ram Navami that of hindutone.com, a day earlier.
"""

from datetime import date, datetime, timedelta, timezone

import pytest

from test_free_tools import Site, check_wording
from vama.festivals import FESTIVALS, festivals
from vama.muhurta import Place

DELHI = Place(28.6139, 77.2090, "Asia/Kolkata", "Delhi")
KOLKATA = Place(22.5626, 88.3630, "Asia/Kolkata", "Kolkata")
IN_2027 = {
    "Makar Sankranti and Pongal": "01-15", "Vasant Panchami": "02-11",
    "Maha Shivaratri": "03-06", "Holika Dahan": "03-21", "Holi": "03-22",
    "Chaitra Navratri, Ugadi and Gudi Padwa": "04-07",
    "Ram Navami": "04-15", "Hanuman Jayanti": "04-20",
    "Akshaya Tritiya": "05-09", "Buddha Purnima": "05-20",
    "Vat Savitri": "06-04", "Guru Purnima": "07-18",
    "Hariyali Teej": "08-04", "Nag Panchami": "08-06",
    "Raksha Bandhan": "08-17", "Janmashtami": "08-24",
    "Ganesh Chaturthi": "09-04", "Pitru Paksha begins": "09-16",
    "Sharad Navratri begins": "09-30", "Durga Ashtami": "10-07",
    "Dussehra": "10-09", "Karwa Chauth": "10-18", "Dhanteras": "10-27",
    "Diwali": "10-29", "Govardhan Puja": "10-30", "Bhai Dooj": "10-31",
    "Chhath Puja": "11-04",
}
IN_2026 = {
    "Makar Sankranti and Pongal": "01-14", "Vasant Panchami": "01-23",
    "Maha Shivaratri": "02-15", "Holika Dahan": "03-03", "Holi": "03-04",
    "Chaitra Navratri, Ugadi and Gudi Padwa": "03-19",
    "Ram Navami": "03-26", "Hanuman Jayanti": "04-02",
    "Akshaya Tritiya": "04-19", "Vat Savitri": "05-16",
    "Guru Purnima": "07-29", "Nag Panchami": "08-17",
    "Raksha Bandhan": "08-28", "Janmashtami": "09-04",
    "Ganesh Chaturthi": "09-14", "Sharad Navratri begins": "10-11",
    "Dussehra": "10-20", "Karwa Chauth": "10-29", "Dhanteras": "11-06",
    "Diwali": "11-08", "Bhai Dooj": "11-11", "Chhath Puja": "11-15",
}


def days_of(year: int, place: Place = DELHI) -> dict:
    """Takes a year. Gives the day of each festival in it, by its name."""
    found = festivals(place, date(year, 1, 1), date(year + 1, 1, 1))
    return {item.name: item for item in found}


@pytest.mark.parametrize("year, wanted", [(2027, IN_2027), (2026, IN_2026)])
def test_the_days_are_those_of_the_published_lists(year, wanted):
    found = days_of(year)
    for name, day in wanted.items():
        assert found[name].day == date.fromisoformat(f"{year}-{day}"), name


def test_every_year_has_every_festival_once():
    for year in range(2022, 2036):
        found = festivals(DELHI, date(year, 1, 1), date(year + 1, 1, 1))
        # The list, Makar Sankranti and Holi.
        assert len(found) == len(FESTIVALS) + 2
        assert len({item.name for item in found}) == len(found)
        assert [item.day for item in found] == sorted(
            item.day for item in found
        )
        for item in found:
            assert item.hours is None or item.hours[0] < item.hours[1]


def test_a_festival_can_differ_between_two_cities():
    """On 1 October 2027 the first tithi still runs at the early sunrise of
    Kolkata, but no longer at that of Delhi."""
    name = "Sharad Navratri begins"
    assert days_of(2027)[name].day == date(2027, 9, 30)
    assert days_of(2027, KOLKATA)[name].day == date(2027, 10, 1)


def test_the_hours_of_some_festivals():
    found = days_of(2027)
    for name, start, end in (
        ("Diwali", "10-29T17:38", "10-29T19:06"),
        ("Raksha Bandhan", "08-17T05:51", "08-17T12:58"),
        ("Ganesh Chaturthi", "09-04T11:04", "09-04T12:26"),
    ):
        for moment, text in zip(found[name].hours, (start, end)):
            wanted = datetime.fromisoformat(f"2027-{text}").replace(
                tzinfo=moment.tzinfo
            )
            assert abs(moment - wanted) < timedelta(minutes=2), name
    rise = found["Karwa Chauth"].moment
    assert (rise.hour, rise.minute) == (19, 30)


def test_a_late_bhadra_moves_the_rakhi_to_the_evening():
    """In 2023 the tithi ended an hour after sunrise on 31 August."""
    rakhi = days_of(2023)["Raksha Bandhan"]
    assert rakhi.day == date(2023, 8, 30)
    assert rakhi.hours[0].hour in (20, 21)


# --- The page ----------------------------------------------------------------

@pytest.fixture
def site(tmp_path):
    """Gives the site with a new database."""
    return Site(tmp_path / "orders.db", SITE_URL="https://vama.example/")


def test_the_page_lists_them_and_leads_to_a_gift(site):
    page = site.client.get("/festivals").text
    for text in (
        "Hindu festivals 2027 in Delhi", "Friday, 15 January 2027",
        "The Sun enters Makara on 14 January, 9:10 PM.",
        "Tie the rakhi: 5:51 AM to 12:58 PM.", "The Moon rises at 7:30 PM.",
        "Lakshmi Puja, in the evening: 5:38 PM to 7:06 PM.",
        'href="/gift"', "Many Vaishnava temples keep it on the day after.",
    ):
        assert text in page
    check_wording(page)
    assert "https://vama.example/festivals</loc>" in site.client.get(
        "/sitemap.xml"
    ).text


def test_no_gift_without_sales(tmp_path):
    site = Site(tmp_path / "orders.db", PAYMENT_MODE="off")
    assert "Give a report</a>" not in site.client.get("/festivals").text


def test_two_festivals_of_one_day_have_two_ids(tmp_path):
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    site = Site(tmp_path / "orders.db", NOW=lambda: now)
    for city in ("delhi", "chennai"):
        text = site.client.get(f"/festivals.ics?city={city}").text
        ids = [line for line in text.split("\r\n") if line[:4] == "UID:"]
        assert len(ids) == len(set(ids)) >= 25
