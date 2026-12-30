"""The free good dates of a year (vama/good_days.py) and their pages."""

import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama.constants import NAKSHATRAS
from vama.good_days import good_days
from vama.muhurta import LISTS, Person, Place, judge_day
from vama.wedding_year import wedding_days, wedding_days_among
from vama_web import year_dates
from vama_web.muhurat_pages import OCCASIONS, next_date
from vama_web.star_tools import CITIES

DELHI = Place(28.6139, 77.209, "Asia/Kolkata", "Delhi")
ACTIVITIES = [item.activity for item in OCCASIONS.values()]


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- The dates ---------------------------------------------------------------

@pytest.mark.parametrize("activity", ACTIVITIES)
def test_every_date_keeps_the_lists_of_the_books(activity):
    lists = LISTS[activity]
    days = good_days(activity, DELHI, 2027)
    assert 40 < len(days) < 200
    assert [found.day for found in days] == sorted(
        {found.day for found in days}
    )
    for found in days:
        window = found.window
        assert not window.breaks and window.minutes >= 45
        assert window.start.date() == window.end.date() == found.day
        for piece in window.pieces:
            assert piece.star in lists.good_stars + lists.fair_stars
            assert piece.tithi in lists.good_tithis + lists.fair_tithis
            if found.first_choice:
                assert piece.star in lists.good_stars
                assert piece.tithi in lists.good_tithis
                assert piece.lagna in lists.good_lagnas
        if found.first_choice:
            assert found.day.weekday() in lists.good_weekdays


@pytest.mark.parametrize("activity", ACTIVITIES)
def test_the_report_never_finds_a_date_that_the_page_leaves_out(activity):
    """The page knows no birth star, so it can only have more dates."""
    shown = {found.day for found in good_days(activity, DELHI, 2027)}
    person = Person(3, 1, 4)
    fewer = 0
    for number in range(1, 32):
        day = date(2027, 5, number)
        result = judge_day(activity, person, DELHI, day)
        if result.windows:
            assert day in shown
        elif day in shown:
            fewer += 1
    assert fewer > 0


def test_some_dates_are_also_on_a_published_list():
    """11 of the 18 dates for Delhi on kundligpt.com, read on 24 December
    2026, keep our rules too. Its rules are not the same as ours."""
    published = [
        (1, 15), (1, 20), (2, 11), (2, 19), (3, 10), (3, 11), (3, 15),
        (4, 19), (5, 12), (5, 17), (6, 14), (7, 5), (11, 10), (11, 11),
        (11, 12), (12, 2), (12, 3), (12, 9),
    ]
    ours = {(found.day.month, found.day.day): found
            for found in good_days("home", DELHI, 2027)}
    both = [day for day in published if day in ours]
    assert len(both) == 11
    star = NAKSHATRAS[ours[2, 19].window.piece.star]
    assert star == "Pushya"


def test_a_new_home_has_hours_of_its_own():
    days = good_days("home", DELHI, 2027)
    lists = LISTS["new home"]
    strict = [found for found in days if found.new_home]
    assert 0 < len(strict) < len(days)
    for found in strict:
        assert not found.new_home.breaks
        for piece in found.new_home.pieces:
            assert piece.star in lists.good_stars + lists.fair_stars
    for activity in ("vehicle", "business", "property"):
        assert not any(item.new_home
                       for item in good_days(activity, DELHI, 2027))


def test_the_next_date_is_not_in_the_past():
    days = good_days("vehicle", DELHI, 2027)
    firsts = [found.day for found in days
              if found.first_choice and not found.in_kharmas]
    months = year_dates.months_of("vehicle", DELHI, 2027)
    assert next_date(months, date(2026, 12, 24))["iso"] == str(firsts[0])
    assert next_date(months, firsts[3])["iso"] == str(firsts[3])
    assert next_date(months, date(2028, 1, 1)) is None


# --- One calculation for everybody -------------------------------------------

def test_visitors_who_come_together_wait_for_one_calculation(monkeypatch):
    asked = []

    def slow_year(place, year):
        """Notes the question and takes a moment, as the real one does."""
        asked.append((place.name, year))
        time.sleep(0.05)
        return tuple(((), ("combust",)) for _ in range(12))

    monkeypatch.setattr(year_dates, "kept_years", {})
    monkeypatch.setattr(year_dates, "wedding_year", slow_year)
    monkeypatch.setattr(year_dates, "good_days", lambda *asked: ())
    monkeypatch.setattr(year_dates, "month_reasons", lambda *asked: [])
    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(
            lambda number: year_dates.months_of("home", DELHI, 2027), range(8)
        ))
    assert asked == [("Delhi", 2027)]
    assert all(answer is answers[0] for answer in answers)
    assert answers[0][0]["why"] == [year_dates.NO_DAY_TEXT]


def test_the_background_work_makes_two_years_ready(monkeypatch):
    asked = []
    monkeypatch.setattr(year_dates, "PAUSE", 0)
    monkeypatch.setattr(year_dates, "kept_years", {(DELHI, 2025): {}})
    monkeypatch.setattr(
        year_dates, "wedding_year",
        lambda place, year: asked.append(year) or (),
    )
    monkeypatch.setattr(year_dates, "good_days", lambda *asked: ())
    monkeypatch.setattr(year_dates, "month_reasons", lambda *asked: [])
    assert year_dates.make_dates_ready([DELHI], 2026) == 2
    assert asked == [2026, 2027]
    # The next day there is nothing to do, and after New Year one year.
    assert year_dates.make_dates_ready([DELHI], 2026) == 2
    assert year_dates.make_dates_ready([DELHI], 2027) == 2
    assert asked == [2026, 2027, 2028]
    assert (DELHI, 2026) not in year_dates.kept_years


def test_two_people_are_searched_only_on_open_dates():
    """The short way gives the same dates and hours as the long one."""
    dates = year_dates.open_wedding_dates(DELHI, 2027)
    for one, two in ((3, 12), (0, 26), (9, 21)):
        people = (Person(one, one * 4 // 9, 0), Person(two, two * 4 // 9, 0))
        short = wedding_days_among(DELHI, dates, people)
        assert short == wedding_days(DELHI, date(2027, 1, 1), 365, people)


# --- The pages ---------------------------------------------------------------

def test_every_page_opens_and_keeps_the_wording_rules(site):
    paths = ["/muhurat"]
    for name in OCCASIONS:
        paths += [f"/muhurat/{name}/2026/delhi", f"/muhurat/{name}/2027/kochi"]
    titles = set()
    for path in paths:
        response = site.client.get(path)
        assert response.status_code == 200
        check_wording(response.text)
        titles.add(re.search("<title>(.*?)</title>", response.text).group(1))
        assert 'content="noindex"' not in response.text
    assert len(titles) == len(paths)


def test_the_page_shows_each_date_once(site):
    page = unescape(site.client.get("/muhurat/shop-opening/2027/delhi").text)
    shown = re.findall(r'<time datetime="([\d-]+)"', page)
    assert len(shown) == len(set(shown))
    assert len(shown) == len(good_days("business", DELHI, 2027))
    assert "For a newly built home" not in page
    home = site.client.get("/muhurat/griha-pravesh/2027/delhi").text
    assert "For a newly built home: 4:23 PM to 6:40 PM" in home
    assert "Also for a newly built home" in home


def test_the_form_leads_to_the_page(site):
    start = "/muhurat/vehicle-purchase"
    for query, target in (
        ("", "/2027/delhi"), ("?city=pune&year=2026", "/2026/pune"),
        ("?city=<b>&year=x", "/2027/delhi"),
    ):
        answer = site.client.get(start + query)
        assert answer.status_code == 302
        assert answer.location == start + target


@pytest.mark.parametrize("path", [
    "/muhurat/surgery", "/muhurat/surgery/2027/delhi",
    "/muhurat/griha-pravesh/2027/atlantis",
    "/muhurat/griha-pravesh/2025/delhi", "/muhurat/griha-pravesh/2028/delhi",
])
def test_other_addresses_are_not_found(site, path):
    assert site.client.get(path).status_code == 404


def test_a_link_to_last_year_leads_on(database):
    later = Site(database, NOW=lambda: datetime(2027, 1, 2, tzinfo=UTC))
    answer = later.client.get("/muhurat/griha-pravesh/2026/pune")
    assert answer.location == "/muhurat/griha-pravesh/2027/pune"


def test_the_pages_lead_to_the_muhurat_report(site, database):
    path = "/muhurat/property-registration/2027/delhi"
    page = unescape(site.client.get(path).text)
    assert "report=muhurta" in page and "/sample-report/muhurta" in page
    assert "between 9 AM and 6 PM" in page
    without = Site(database, PAYMENT_MODE="off")
    assert "₹" not in without.client.get(path).text


def test_a_naming_day_is_for_a_child_so_no_report_is_offered(site):
    """The star that counts is the child's, and reports are for adults."""
    page = unescape(site.client.get(
        "/muhurat/naming-ceremony/2027/delhi").text)
    assert "₹" not in page and "report=" not in page
    assert "/sample-report/muhurta" not in page
    assert "/baby-name-letters" in page and "before noon" in page
    assert "11th or 12th day" in page
    for found in good_days("naming", DELHI, 2027):
        assert found.window.end.hour < 12 or found.window.end.minute == 0


def test_a_job_has_no_muhurat_report_so_the_page_leads_elsewhere(
    site, database
):
    """Nobody can order the Muhurat Report for a job (NOT_FOR_ORDERS)."""
    path = "/muhurat/job-joining/2027/delhi"
    page = unescape(site.client.get(path).text)
    assert "report=" not in page and "/sample-report/muhurta" not in page
    assert 'href="/when-will-i-get-a-job"' in page
    assert 'href="/sample-report/career"' in page and "₹" in page
    assert 'href="/panchang/delhi">daily panchang</a>' in page
    assert "between 9 AM and 6 PM" in page
    assert "few offices open then" in page
    assert "We did not find the verse itself" in page
    # The lists name no rising sign, and the page does not pretend a rule.
    rules = page.split('id="rules-title"')[1]
    assert "the lists we read name no rising sign" in rules
    assert "Aries" not in rules and "rising sign are all" not in page
    without = Site(database, PAYMENT_MODE="off")
    assert "₹" not in without.client.get(path).text


def test_job_dates_keep_office_hours_and_the_days_of_the_list():
    days = good_days("job", DELHI, 2027)
    firsts = [found for found in days if found.first_choice]
    assert 10 < len(firsts) < 60
    for found in days:
        assert found.window.start.hour >= 9
        assert (found.window.end.hour, found.window.end.minute) <= (18, 0)
        # No Tuesday and no Saturday, and Kharmas does not count for a job.
        assert found.day.weekday() not in (1, 5) and not found.in_kharmas
    assert {found.day.weekday() for found in firsts} <= {2, 3, 4, 6}
    assert any(found.day.weekday() == 0 for found in days)


def test_naming_days_are_also_on_a_published_list():
    """6 of our 7 dates for Delhi from January to March 2027 are among the
    dates of astrosage.com, read on 24 December 2026, at the same hours."""
    published = {(1, 8), (1, 20), (2, 11), (2, 19), (3, 10), (3, 24)}
    ours = [(found.day.month, found.day.day)
            for found in good_days("naming", DELHI, 2027)
            if found.day.month <= 3]
    assert len(ours) == 7 and len(published & set(ours)) == 6
    assert (3, 17) in ours


def test_the_sitemap_has_one_city_for_each_page(site):
    sitemap = site.client.get("/sitemap.xml").text
    assert sitemap.count("/muhurat/") == 2 * len(OCCASIONS)
    assert "/muhurat</loc>" in sitemap and len(CITIES) == 20
