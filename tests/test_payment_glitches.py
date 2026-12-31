"""Payments that do not go the straight way: a closed tab, the Back button on
PayU's page, a late UPI payment, and a trial amount that changes in between.

PayU is never called: the fake one of test_payu.py answers. The last tests
walk through the payment in a real browser, at the width of a phone and of a
desktop, with a page of our own in the place of PayU's.
"""

import logging
import threading
from datetime import timedelta

import pytest
from flask.testing import FlaskClient
from test_payment_links import CONTACT, LinkShop
from test_payu import (
    EMAIL, KEY, PHONE, SALT, FakePayU, come_back, form_for_payu, payu,
    sealed, start_payment,
)
from werkzeug.serving import make_server

from vama_web import create_app
from vama_web.arrivals import app_around
from vama_web.orders import OrderStore
from vama_web.payment_watch import (
    WATCH_DAYS, PaymentWatch, start_payment_watch, wait_for,
)
from vama_web.payments import PayUCheckout, TestPayments


@pytest.fixture
def fake():
    """Gives a fake PayU."""
    return FakePayU()


@pytest.fixture
def shop(database, fake):
    """Gives the website with PayU and a fake PayU."""
    return LinkShop(database, payu(fake), "payu")


def is_paid(shop, order: str) -> bool:
    """Takes an order page's address. Gives whether the order is saved as
    paid, without opening its page, which would ask PayU."""
    token = order.rsplit("/", 1)[1]
    return OrderStore(shop.database).get(token, shop.now).paid


# --- The tab was closed, or another browser came back ------------------------

def test_payus_answer_marks_the_order_paid_in_any_browser(shop, fake):
    order, step = start_payment(shop)
    sent = form_for_payu(shop, step)
    fake.settle(sent["txnid"], "499.00")
    # A UPI app opened another browser, or the tab is closed right after.
    FlaskClient(shop.app).post("/payu/back", data=sealed(sent))
    assert is_paid(shop, order)


def test_a_forged_answer_asks_payu_nothing(shop, fake):
    order, step = start_payment(shop)
    sent = form_for_payu(shop, step)
    fake.settle(sent["txnid"], "499.00")
    before = len(fake.requests)
    answer = FlaskClient(shop.app).post(
        "/payu/back", data=sealed(sent, salt="wrong")
    )
    assert answer.status_code == 400
    assert len(fake.requests) == before and not is_paid(shop, order)


def find(shop, order: str, day: str | None = None):
    """Types the order's number and birth date on Find my report, in a new
    browser. Gives the answer. With day, another day is typed."""
    saved = shop.saved(order)
    year, month, right_day = (
        saved.birth["local_time"][:10].split("-")
    )
    browser = FlaskClient(shop.app)
    page = browser.get("/find-report").get_data(as_text=True)
    token = page.split('name="csrf_token" value="')[1].split('"')[0]
    return browser.post("/find-report", data={
        "order_number": saved.code, "day": day or right_day, "month": month,
        "year": year, "csrf_token": token,
    })


def test_find_my_report_finds_a_payment_nobody_came_back_from(shop, fake):
    order, step = start_payment(shop)
    sent = form_for_payu(shop, step)
    assert find(shop, order).status_code == 400  # nothing is paid yet
    fake.settle(sent["txnid"], "499.00")
    before = len(fake.requests)
    assert find(shop, order, day="29").status_code == 400
    assert len(fake.requests) == before  # a wrong date asks nobody
    answer = find(shop, order)
    assert answer.status_code == 303 and answer.location == order
    assert is_paid(shop, order)


def test_the_watch_finds_it_without_the_buyer(shop, fake):
    order, step = start_payment(shop)
    sent = form_for_payu(shop, step)
    fake.settle(sent["txnid"], "499.00", "pending", "pending")
    watch = PaymentWatch(shop.app)
    before = len(fake.requests)
    assert watch.look() == 0 and len(fake.requests) == before  # too early
    shop.now += timedelta(minutes=3)
    assert watch.look() == 0 and len(fake.requests) == before + 1
    assert watch.look() == 0 and len(fake.requests) == before + 1
    fake.settle(sent["txnid"], "499.00")
    shop.now += timedelta(minutes=3)
    assert watch.look() == 1 and is_paid(shop, order)
    shop.now += timedelta(minutes=30)
    before = len(fake.requests)
    assert watch.look() == 0 and len(fake.requests) == before


def test_the_watch_stops_after_some_days_and_survives_an_outage(shop, fake):
    order, step = start_payment(shop)
    sent = form_for_payu(shop, step)
    watch = PaymentWatch(shop.app)
    shop.now += timedelta(minutes=3)
    fake.queued.append((502, b"Bad gateway"))
    assert watch.look() == 0 and not is_paid(shop, order)
    fake.settle(sent["txnid"], "499.00")
    shop.now += timedelta(days=WATCH_DAYS)
    before = len(fake.requests)
    assert watch.look() == 0 and len(fake.requests) == before


def test_looks_become_rarer():
    assert wait_for(timedelta(minutes=1)) == timedelta(minutes=2)
    assert wait_for(timedelta(hours=2)) == timedelta(minutes=30)
    assert wait_for(timedelta(days=4)) == timedelta(hours=6)


def test_test_payments_need_no_watch(database):
    app = LinkShop(database, TestPayments(), "test").app
    assert start_payment_watch(app) is None


# --- Back on PayU's page -----------------------------------------------------

def test_a_txnid_is_not_sent_to_payu_twice(shop, fake):
    order, step = start_payment(shop)
    before = len(fake.requests)
    sent = form_for_payu(shop, step)
    assert len(fake.requests) == before  # the first time nobody waits
    # Not seen by PayU yet, such as after a lost connection: once more.
    assert form_for_payu(shop, step) == sent
    for status in ("pending", "failure", "success"):
        fake.settle(sent["txnid"], "499.00", status)
        again = shop.client.post(step, data={"email": EMAIL, "phone": PHONE})
        assert again.status_code == 303 and again.location == order


def test_the_step_before_payu_leads_back_to_the_order(shop):
    order, step = start_payment(shop)
    back = step.replace("/pay/", "/back/")
    assert f'href="{back}"' in shop.page(step)
    assert shop.client.get(back).location == order


INSTAGRAM = ("Mozilla/5.0 (Linux; Android 14; SM-A146B; wv) Version/4.0 "
             "Chrome/131.0 Mobile Safari/537.36 Instagram 360.0 Android")


@pytest.mark.parametrize("browser, name", [
    (INSTAGRAM, "the Instagram app"),
    ("Mozilla/5.0 (iPhone) Mobile/15E148 [FBAN/FBIOS;FBAV/490.0]",
     "the Facebook app"),
    ("Mozilla/5.0 (Linux; Android 14; SM-A146B; wv) Chrome/131.0",
     "another app"),
    ("Mozilla/5.0 (Linux; Android 10; K) Chrome/131.0 Mobile", ""),
    ("", ""),
])
def test_the_app_around_a_page_is_known(browser, name):
    assert app_around({"User-Agent": browser} if browser else {}) == name


def test_a_buyer_inside_an_app_reads_what_to_do(shop, fake):
    """A visitor of an ad pays inside Instagram, whose window may not open a
    UPI app from PayU's page."""
    order, step = start_payment(shop)
    assert "You are inside" not in shop.page(step) + shop.page(order)
    shop.client.environ_base["HTTP_USER_AGENT"] = INSTAGRAM
    assert "You are inside the Instagram app." in shop.page(step)
    assert "come back to your order page, open it in Chrome" in (
        shop.page(step))
    # The order page itself is the one to open there.
    sent = form_for_payu(shop, step)
    assert "open this page in Chrome or Safari" in shop.page(order)
    fake.settle(sent["txnid"], "499.00")
    assert "You are inside" not in shop.page(order)


# --- A payment that is not finished ------------------------------------------

def test_a_gift_shows_a_waiting_payment_too(shop, fake):
    page = shop.client.get("/gift").get_data(as_text=True)
    token = page.split('name="csrf_token" value="')[1].split('"')[0]
    store = OrderStore(shop.database)
    from vama_web.offers import card_basket
    gift = f"/order/{store.create_gift(card_basket('love'), shop.now)}"
    step = shop.client.post(
        f"{gift}/pay", data={"csrf_token": token}
    ).location
    sent = form_for_payu(shop, step)
    fake.settle(sent["txnid"], sent["amount"], "pending", "pending")
    page = shop.page(gift)
    assert 'data-payment="waiting"' in page and "I have not paid yet" in page
    fake.settle(sent["txnid"], sent["amount"])
    FlaskClient(shop.app).post("/payu/back", data=sealed(sent))
    assert is_paid(shop, gift)


def test_a_waiting_payment_warns_before_a_second_one(shop, fake):
    order, step = start_payment(shop)
    page = shop.page(order)
    assert 'data-payment="open"' in page and "Continue payment" in page
    sent = form_for_payu(shop, step)
    fake.settle(sent["txnid"], "499.00", "pending", "pending")
    page = shop.page(order)
    assert 'data-payment="waiting"' in page
    assert "do not pay again" in page and "I have not paid yet" in page
    fake.settle(sent["txnid"], "499.00", "failure", "bounced")
    assert "data-payment" not in shop.page(order)


# --- The trial amount changes between the start and the check ----------------

def test_a_payment_brings_the_amount_it_was_started_with(database, fake):
    trial = PayUCheckout(KEY, SALT, "test", fake, trial_paise=100)
    before = LinkShop(database, payu(fake), "payu")
    full_order, full_step = start_payment(before)
    full = form_for_payu(before, full_step)
    during = LinkShop(database, trial, "payu")
    trial_order, trial_step = start_payment(during)
    small = form_for_payu(during, trial_step)
    assert (full["amount"], small["amount"]) == ("499.00", "1.00")
    fake.settle(full["txnid"], "499.00")
    fake.settle(small["txnid"], "1.00")
    # The full price counts while the trial is on, and the trial payment
    # still counts after it has ended.
    assert "Payment received" in during.page(full_order)
    assert "Payment received" in before.page(trial_order)


def test_an_unused_trial_attempt_is_not_used_after_the_trial(database, fake):
    trial = PayUCheckout(KEY, SALT, "test", fake, trial_paise=100)
    during = LinkShop(database, trial, "payu")
    order, step = start_payment(during)
    assert "PayU takes only 1 rupee" in during.page(step)
    after = LinkShop(database, payu(fake), "payu")
    again = after.client.post(f"{order}/pay").location
    assert again != step
    assert form_for_payu(after, again)["amount"] == "499.00"


# --- In a real browser -------------------------------------------------------

PAYU_PAGE = "<!doctype html><title>PayU</title><h1>A page like PayU's</h1>"


@pytest.fixture(scope="module")
def browser():
    """Gives Microsoft Edge without a window."""
    api = pytest.importorskip("playwright.sync_api")
    with api.sync_playwright() as playwright:
        try:
            edge = playwright.chromium.launch(
                channel="msedge",
                # Nothing may reach the real PayU, not even a connection
                # the browser opens in advance.
                args=["--no-proxy-server",
                      "--host-resolver-rules=MAP *.payu.in ~NOTFOUND"],
            )
        except api.Error:
            pytest.skip("Microsoft Edge is not installed")
        yield edge
        edge.close()


@pytest.fixture
def live(database, fake):
    """Runs the site with the fake PayU. Gives the shop and its address."""
    app = create_app({
        "PAYMENTS": payu(fake), "ORDERS_DB": database,
        "PAYMENT_MODE": "payu", "CONTACT": CONTACT,
    })
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield app, f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(params=[360, 1280])
def buyer(request, browser, live, fake):
    """Gives a buyer on the order page: the page, and the fields that
    reached the pretend PayU."""
    app, address = live
    context = browser.new_context(
        viewport={"width": request.param, "height": 740}
    )
    arrived = []

    def payu_page(route):
        """Answers in the place of PayU and keeps the form."""
        from urllib.parse import parse_qsl
        arrived.append(dict(parse_qsl(route.request.post_data or "")))
        route.fulfill(body=PAYU_PAGE, content_type="text/html")

    context.route("https://test.payu.in/**", payu_page)
    store = OrderStore(app.config["ORDERS_DB"])
    from test_web_shop import BIRTH
    from vama_web.offers import card_basket
    birth = saved_birth(app, BIRTH)
    token = store.create_from(
        card_basket("love"), birth, app.config["NOW"]()
    )
    page = context.new_page()
    page.goto(f"{address}/order/{token}")
    yield page, arrived, address
    context.close()


def saved_birth(app, form: dict) -> dict:
    """Types the birth form. Gives the saved birth details."""
    from vama_web.saved_charts import ChartStore
    client = app.test_client()
    page = client.get("/").get_data(as_text=True)
    token = page.split('name="csrf_token" value="')[1].split('"')[0]
    answer = client.post("/kundli", data=form | {"csrf_token": token})
    kundli = answer.location.split("#")[0].rsplit("/", 1)[1]
    return ChartStore(app.config["ORDERS_DB"]).get(kundli)


def go_to_payu(page) -> None:
    """Presses Pay on the order page, types the contact details and lands on
    the pretend PayU."""
    page.locator("form[action$='/pay'] button").first.click()
    page.wait_for_url("**/payu/pay/**")
    assert page.evaluate(
        "document.documentElement.scrollWidth <= innerWidth"
    )
    page.fill("#email", EMAIL)
    page.fill("#phone", PHONE)
    page.click("text=Continue to PayU")
    page.wait_for_url("https://test.payu.in/**")


def answer_from_payu(page, address: str, fields: dict) -> None:
    """PayU's page sends the sealed answer back, as its own form does."""
    page.evaluate(
        """([url, fields]) => {
          const form = document.createElement("form");
          form.method = "post"; form.action = url;
          for (const [name, value] of Object.entries(fields)) {
            const field = document.createElement("input");
            field.type = "hidden"; field.name = name; field.value = value;
            form.append(field);
          }
          document.body.append(form); form.submit();
        }""", [f"{address}/payu/back", fields],
    )


def test_paying_opens_the_report(buyer, fake):
    page, arrived, address = buyer
    go_to_payu(page)
    fake.settle(arrived[0]["txnid"], arrived[0]["amount"])
    answer_from_payu(page, address, sealed(arrived[0]))
    page.wait_for_url("**/order/**")
    page.wait_for_selector("text=Keep your report", timeout=30000)


def test_cancelling_and_paying_again(buyer, fake):
    page, arrived, address = buyer
    go_to_payu(page)
    fake.settle(arrived[0]["txnid"], arrived[0]["amount"], "failure",
                "userCancelled")
    answer_from_payu(page, address, sealed(arrived[0], status="failure"))
    page.wait_for_selector("text=The payment did not go through")
    go_to_payu(page)
    assert arrived[1]["txnid"] != arrived[0]["txnid"]


def test_back_from_payu_and_on_again(buyer, fake):
    page, arrived, address = buyer
    go_to_payu(page)
    fake.settle(arrived[0]["txnid"], arrived[0]["amount"], "pending",
                "initiated")
    page.go_back()
    page.wait_for_url("**/payu/pay/**")
    page.fill("#email", EMAIL)
    page.fill("#phone", PHONE)
    page.click("text=Continue to PayU")
    # The same txnid would end in PayU's error page.
    page.wait_for_url("**/order/**")
    page.wait_for_selector("text=do not pay again")
    assert len(arrived) == 1
    # The UPI payment is confirmed: the page finds out by itself.
    fake.settle(arrived[0]["txnid"], arrived[0]["amount"])
    page.wait_for_selector("text=Keep your report", timeout=30000)
