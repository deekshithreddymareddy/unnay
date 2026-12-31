"""Who sells, the complaint page, receipts, and the end of unpaid orders."""

from datetime import date, timedelta
from html import unescape

import pytest
from test_packs import paid_pack, use
from test_web_shop import Shop

from vama_web import create_app
from vama_web.business import (
    Business, business_from_environment, long_day,
)
from vama_web.cleanup import UNPAID_DAYS, delete_old_charts
from vama_web.database import open_database
from vama_web.payments import TestPayments

SELLER = Business(
    name="Asha Example", address="1 Test Street, Pune 411001",
    phone="+91 90000 00000", officer="Ravi Example",
    officer_contact="ravi@example.com",
)


@pytest.fixture
def shop(database):
    """Gives the website with an empty database and test payments."""
    return Shop(database, payments=TestPayments())


def page(database, path, **config):
    """Takes a path and settings. Gives the page as text."""
    app = create_app({"ORDERS_DB": database, **config})
    return unescape(app.test_client().get(path).text)


def test_visitors_see_who_sells(database):
    text = page(database, "/contact", BUSINESS=SELLER,
                CONTACT="help@example.com")
    for words in (
        "Asha Example", "1 Test Street", "+91 90000 00000", "Ravi Example",
        "mailto:ravi@example.com", "48 hours", "one month", "1915",
    ):
        assert words in text, words
    assert "GSTIN" not in text
    for path in ("/", "/terms", "/privacy", "/refund-policy"):
        assert "Asha Example" in page(database, path, BUSINESS=SELLER)
    # Nothing is invented while the settings are empty.
    assert "Who you buy from" not in page(database, "/contact")
    assert "Sold by" not in page(database, "/")


def test_the_officer_is_the_owner_unless_named(monkeypatch):
    monkeypatch.setenv("VAMA_LEGAL_NAME", "Asha Example")
    monkeypatch.setenv("VAMA_CONTACT", "help@example.com")
    business = business_from_environment()
    assert business.officer == "Asha Example"
    assert business.officer_contact == "help@example.com"
    assert not business.is_named  # the address is missing


@pytest.mark.parametrize("name, value", [
    ("VAMA_GSTIN", "123"), ("VAMA_AUDIT_DATE", "yesterday"),
])
def test_wrong_details_stop_the_site(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeError, match=name):
        business_from_environment()


def test_the_certificate_needs_a_fresh_audit(database):
    today = date.today()
    for days, shown in ((0, True), (300, True), (400, False), (-3, False)):
        seller = Business(name="Asha", address="Pune",
                          audit_day=today - timedelta(days=days))
        text = page(database, "/fair-selling", BUSINESS=seller)
        assert ("I found no dark patterns" in text) == shown, days
        # Every page leads to it, in words that say what it is.
        link = 'href="/fair-selling#certificate">Certificate: no dark'
        assert (link in page(database, "/", BUSINESS=seller)) == shown, days
    assert "I found no dark patterns" not in page(database, "/fair-selling")


def test_the_certificate_says_what_was_checked_and_until_when(database):
    seller = Business(name="Asha", address="Pune", audit_day=date.today())
    text = page(database, "/fair-selling", BUSINESS=seller)
    due = date.today() + timedelta(days=365)
    assert f"The next one is due by {long_day(due)}." in text
    assert "the payment step on our site" in text


def test_the_two_hard_facts_stand_above_the_pay_button(shop):
    """No buyer should read only after paying that a report is not returned
    and not a certain prediction. "How we sell" says they stand there."""
    gift = shop.client.post("/gift/order", data={"report": "milan"}).location
    pack = shop.client.post(
        "/packs/order", data={"pack": "pack25", "accept": "yes"}).location
    for address in (shop.order(), shop.order("bundle"), gift, pack):
        text = unescape(shop.page(address))
        form = text.split('id="pay"')[1].split("</form>")[0]
        facts, button = form.index('id="before-paying"'), form.index(">Pay ₹")
        assert facts < button, address
        said = form[facts:button].split("</p>")[0]
        assert "cannot be returned" in said and "certain prediction" in said
        assert "/refund-policy" in said


def test_security_txt(database):
    text = page(database, "/.well-known/security.txt",
                CONTACT="help@example.com")
    assert "Contact: mailto:help@example.com" in text and "Expires: " in text


def test_a_paid_order_has_a_receipt(shop):
    unpaid = shop.order("spouse")
    assert shop.client.get(f"{unpaid}/receipt").status_code == 404
    paid = shop.paid_order("bundle")
    assert f"{paid}/receipt" in shop.page(paid)
    answer = shop.client.get(f"{paid}/receipt")
    text = unescape(answer.text)
    assert shop.saved(paid).code in text and "All 12 Reports" in text
    assert "Kundli Matching Report" in text and "₹1,999" in text
    assert answer.headers["Cache-Control"] == "private, no-store"
    assert "noindex" in text


def test_a_pack_has_one_receipt_and_its_reports_none(shop):
    pack, code = paid_pack(shop)
    assert "₹999" in unescape(shop.client.get(f"{pack}/receipt").text)
    made = use(shop, shop.order("career"), code).location
    assert "/receipt" not in shop.page(made)
    assert shop.client.get(f"{made}/receipt").status_code == 404


def count(database, table):
    """Takes a table. Gives how many rows it has."""
    with open_database(database) as db:
        return db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_unpaid_orders_go_after_90_days(shop):
    paid = shop.paid_order("spouse")
    shop.order("spouse")
    started = shop.order("career")
    shop.now += timedelta(days=UNPAID_DAYS - 10)
    shop.start(started)
    delete_old_charts(shop.database, shop.now)
    assert count(shop.database, "orders") == 3

    shop.now += timedelta(days=11)
    delete_old_charts(shop.database, shop.now)
    assert count(shop.database, "orders") == 2  # one payment is still young
    assert shop.saved(started).birth

    shop.now += timedelta(days=UNPAID_DAYS)
    delete_old_charts(shop.database, shop.now)
    assert count(shop.database, "orders") == 1
    assert count(shop.database, "payments") == 1
    assert shop.saved(paid).is_done or shop.saved(paid).paid
