"""Price offers with a last day (vama/price_offers.py).

The prices change by themselves, by the calendar in India: on the pages, in
new orders and in what the payment company is asked for. All other tests run
on 5 January 2027, a day of the New Year offer (conftest.py).
"""

import importlib.util
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from html import unescape

import pytest
from test_gifts import RecordingPayments, give
from test_offers import finished
from test_web_shop import Shop

from vama import price_offers
from vama.price_offers import (
    LOOK_BACK_DAYS, OFFERS, PRICES_OF_2026, PriceOffer, offer_on, price_before,
    price_on,
)
from vama.reports import REPORTS, find_report
from vama_web.bundle import BUNDLE, BUNDLE_ID
from vama_web.offers import before_offer, upgrade_offer
from vama_web.offers_page import upgrade_mail_text
from vama_web.structured_data import product_data

NEW_YEAR = OFFERS[0]
LAST_DAY = date(2027, 1, 15)
AFTER = date(2027, 1, 16)


class Payments(RecordingPayments):
    """Test payments that keep every amount they are asked for."""

    def __init__(self):
        """Starts without payments."""
        super().__init__()
        self.amounts = []

    def start(self, order_code, amount, description, return_url):
        """Takes what TestPayments.start takes. Keeps the amount."""
        self.amounts.append(amount)
        return super().start(order_code, amount, description, return_url)


@pytest.fixture
def shop(database):
    """Gives the website with an empty database and test payments."""
    return Shop(database, Payments())


@pytest.fixture
def on(monkeypatch):
    """Gives a function that sets the day whose prices count."""
    def set_day(day: date) -> None:
        monkeypatch.setattr(price_offers, "today", lambda: day)
    return set_day


def words(page: str) -> str:
    """Takes a page. Gives its text in one line, without the tags."""
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", page)).split())


# --- The plan ----------------------------------------------------------------

def test_the_new_year_offer():
    assert NEW_YEAR.name == "New Year offer"
    assert NEW_YEAR.first_day == date(2027, 1, 1)
    assert NEW_YEAR.last_day == LAST_DAY
    assert NEW_YEAR.until == "15 January" and NEW_YEAR.over_on == "16 January"
    assert offer_on(date(2026, 12, 31)) is None
    assert offer_on(NEW_YEAR.first_day) is offer_on(LAST_DAY) is NEW_YEAR
    assert offer_on(AFTER) is None


def least_percent_off(offer):
    """Gives the percent that every product is at least cheaper in an offer:
    against its price before the offer and against the one after it."""
    found = []
    for product in (*REPORTS, BUNDLE):
        normal = product.full_price
        compared = min(price_before(product.id, normal, offer), normal)
        found.append((compared - offer.price_of(product.id)) * 100 // compared)
    return min(found)


def test_every_offer_is_a_real_one():
    """Lower than every price of the 30 days before it, at least a tenth off,
    and with days at the normal price before the next one begins."""
    for offer in OFFERS:
        assert offer.first_day <= offer.last_day
        for product in (*REPORTS, BUNDLE):
            before = price_before(product.id, product.full_price, offer)
            assert offer.price_of(product.id) < before
            assert offer.price_of(product.id) < product.full_price
        assert least_percent_off(offer) >= 10
    for earlier, later in zip(OFFERS, OFFERS[1:]):
        assert (later.first_day - earlier.last_day).days > 7


def test_the_same_offer_a_week_later_would_be_none(monkeypatch):
    """The prior price of 30 days is then the offer price itself."""
    again = PriceOffer(
        "Again", date(2027, 1, 22), date(2027, 1, 24), 9900, 99900
    )
    monkeypatch.setattr(price_offers, "OFFERS", (NEW_YEAR, again))
    assert price_before("spouse", 19900, again) == 9900
    assert least_percent_off(again) == 0
    # From the 31st day on, the normal price is the one before.
    first = LAST_DAY + timedelta(days=LOOK_BACK_DAYS + 1)
    later = PriceOffer("Later", first, first, 9900, 99900)
    monkeypatch.setattr(price_offers, "OFFERS", (NEW_YEAR, later))
    assert price_before("spouse", 19900, later) == 19900


def test_the_prices_of_2026_name_every_product():
    assert set(PRICES_OF_2026) == {kind.id for kind in REPORTS} | {BUNDLE_ID}
    assert price_on("career", 19900, date(2026, 12, 31)) == 69900
    assert price_on("career", 19900, date(2027, 1, 1)) == 9900
    assert price_on("career", 19900, AFTER) == 19900


@pytest.mark.parametrize("utc, day", [
    # Midnight in India is 18:30 UTC. The prices change ten minutes later.
    (datetime(2027, 1, 15, 3, tzinfo=timezone.utc), LAST_DAY),
    (datetime(2027, 1, 15, 18, 39, tzinfo=timezone.utc), LAST_DAY),
    (datetime(2027, 1, 15, 18, 41, tzinfo=timezone.utc), AFTER),
])
def test_the_day_is_the_one_in_india(utc, day):
    """With a fresh copy of the module, because conftest.py sets today."""
    plan = importlib.util.spec_from_file_location(
        "fresh_price_offers", price_offers.__file__
    )
    fresh = importlib.util.module_from_spec(plan)
    sys.modules[plan.name] = fresh
    plan.loader.exec_module(fresh)

    class Clock(datetime):
        """A clock that stands still."""
        @classmethod
        def now(cls, tz=None):
            """Gives the time of this test in the asked time zone."""
            return utc.astimezone(tz)

    fresh.datetime = Clock
    assert fresh.today() == day
    assert (fresh.price_today("spouse", 19900) == 9900) == (day == LAST_DAY)


# --- What things cost --------------------------------------------------------

def test_prices_go_up_by_themselves(on):
    on(LAST_DAY)
    assert {kind.price for kind in REPORTS} == {9900}
    assert BUNDLE.price == 99900 and BUNDLE.price_before == 199900
    assert find_report("career").price_before == 69900
    on(AFTER)
    assert {kind.price for kind in REPORTS} == {19900}
    assert BUNDLE.price == 199900 and BUNDLE.saving == 13 * 19900 - 199900
    assert BUNDLE.price_before == find_report("career").price_before == 0


def test_at_least_half_off():
    assert least_percent_off(NEW_YEAR) == 50


def test_what_the_order_cost_before(on):
    on(LAST_DAY)
    assert before_offer("career", 9900) == 69900
    assert before_offer(BUNDLE_ID, 99900) == 199900
    assert before_offer("career", 69900) == 0  # made at the earlier price
    assert before_offer("second", 19800) == before_offer("upgrade", 90000) == 0
    on(AFTER)
    assert before_offer("career", 9900) == before_offer("career", 19900) == 0


@pytest.mark.parametrize("day, single, everything", [
    (LAST_DAY, 9900, 99900), (AFTER, 19900, 199900),
])
def test_the_payment_company_is_asked_for_the_price_of_the_day(
    shop, on, day, single, everything
):
    on(day)
    order = shop.order("spouse")
    assert shop.saved(order).amount == single
    assert f"Pay ₹{single // 100}" in shop.page(order)
    shop.start(order)
    added = shop.client.post(
        f"{shop.order('spouse')}/second", data={"second": "love"}
    ).location.split("#")[0]
    assert shop.saved(added).amount == 2 * single
    shop.start(added)
    shop.start(shop.order(BUNDLE_ID))
    gift = give(shop, "love")
    assert shop.saved(gift).amount == single
    shop.client.post(f"{gift}/pay")
    assert shop.payments.amounts == [single, 2 * single, everything, single]


def test_an_order_keeps_its_price_after_the_offer(shop, on):
    on(LAST_DAY)
    order = shop.order("spouse")
    page = words(shop.page(order))
    assert "Price before the offer ₹499" in page
    assert "New Year offer Until 15 January, no code needed −₹400" in page
    assert "From 16 January it costs ₹199. This order keeps its price." in page
    on(AFTER)
    page = words(shop.page(order))
    assert "Pay ₹99" in page and "New Year offer" not in page
    assert "now</h2>" not in shop.page(order)
    shop.client.post(shop.start(order), data={"result": "paid"})
    assert "Payment received" in shop.page(order)
    assert shop.payments.amounts == [9900]


def test_the_upgrade_says_how_long_its_price_holds(shop, on):
    on(LAST_DAY)
    order = finished(shop)
    page = words(shop.page(order))
    assert "Get the other 12 for ₹900" in page
    assert "From 16 January All 13 Reports cost ₹1,999." in page
    assert "no deadline" not in page
    upgrade = shop.client.post(f"{order}/upgrade").location.split("#")[0]
    text = upgrade_mail_text(upgrade_offer(9900, {"spouse"}))
    assert "from 16 January All 13 Reports cost ₹1,999" in text
    assert "deadline" not in text
    on(AFTER)
    page = words(shop.page(order))
    assert "Get the other 12 for ₹1,900" in page and "no deadline" in page
    assert "There is no deadline." in upgrade_mail_text(
        upgrade_offer(9900, {"spouse"}))
    # The order made in the offer still counts what was really paid.
    page = words(shop.page(upgrade))
    assert "All 13 Reports cost ₹999. You have already paid ₹99" in page


# --- The words on the pages --------------------------------------------------

def test_the_offer_shows_the_price_before_and_after_it(shop, on):
    """In small print beside the prices. No page has a box for the offer."""
    on(LAST_DAY)
    kundli = shop.kundli()
    for path in ("/", kundli, "/gift"):
        page = words(shop.page(path))
        assert "% off" not in page and "no code needed" not in page
        assert "offer-ticket" not in shop.page(path)
    for path in ("/", kundli):
        page = words(shop.page(path))
        assert "Before ₹1,999. New Year offer until 15 January." in page
    for path in ("/", kundli):
        page = shop.page(path)
        for kind in REPORTS:
            card = page.split(f"See sample: {kind.title}")[-2][-400:]
            assert f"Before ₹{PRICES_OF_2026[kind.id] // 100}" in card
    page = words(shop.page("/sample-report/career"))
    assert "₹99 Before ₹699 New Year offer until 15 January" in page
    page = words(shop.page("/terms"))
    assert "these prices hold until 15 January" in page
    assert "each report cost ₹299 to ₹699" in page


def test_nothing_of_the_offer_is_left_after_it(shop, on):
    on(AFTER)
    kundli = shop.kundli()
    order, gift = shop.order("career"), give(shop, "career")
    for path in (
        "/", kundli, "/gift", "/terms", "/sample-report/career", order, gift,
    ):
        page = words(shop.page(path))
        assert "New Year" not in page, path
        assert not re.search(r"Before ₹|₹99\b|₹999\b(?! or)", page.split(
            "Report packs")[0]), path
    assert "Paid reports, ₹199 each" in words(shop.page("/"))
    assert "All 13 for ₹1,999" in words(shop.page(kundli))


def test_no_pressure_beside_the_offer(shop):
    """A last day, but no countdown and nothing crossed out."""
    order = shop.order("career")
    for path in ("/", "/gift", "/sample-report/career", order):
        page = shop.page(path)
        assert not re.search(r"<(s|del|strike)\b", page)
        assert not re.search(
            r"hurry|last chance|only today|hours left|limited", page, re.I)
    page = words(shop.page("/fair-selling"))
    assert "An offer names its last day" in page


def test_search_engines_read_the_last_day(on):
    def offer_data():
        """Gives the price facts of one report."""
        data = product_data(find_report("career"), "https://x/", "p", True)
        return json.loads(json.dumps(data))["offers"]

    on(LAST_DAY)
    assert offer_data()["price"] == "99"
    assert offer_data()["priceValidUntil"] == "2027-01-15"
    on(AFTER)
    assert offer_data()["price"] == "199"
    assert "priceValidUntil" not in offer_data()
