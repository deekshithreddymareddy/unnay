"""Payment links: PAYMENT_MODE=razorpay_link and PAYMENT_MODE=manual_link.

Razorpay is never called: a fake HTTP layer stands in for its API. The owner's
link of manual_link is only shown, and the owner marks orders paid on
/owner/payments with VAMA_OWNER_KEY.
"""

import base64
import hashlib
import hmac
import http.client
import io
import json
import secrets
import socket
import sqlite3
import urllib.error
from datetime import timedelta
from html import unescape

import pytest
from flask import request
from flask.testing import FlaskClient
from test_gifts import give
from test_packs import buy
from test_web_shop import BIRTH, Shop

from vama.brand import SITE_NAME
from vama.reports import find_report
from vama_web import create_app
from vama_web.cleanup import KEEP_DAYS, delete_old_charts
from vama_web.counts import (
    PAYMENT_DONE, PAYMENT_STARTED, CountStore, india_day,
)
from vama_web.orders import LATER_COLUMNS, OrderStore
from vama_web.payments import (
    RAZORPAY_API, RAZORPAY_TIMEOUT, Checkout, ManualLink, PaymentError,
    RazorpayLinks, TestPayments, send_https, upi_payee,
)

# Made-up keys, written in two parts so that the secrets check of
# test_publishing.py does not take them for real ones.
KEY_ID = "rzp_test_" + "Ab12Cd34Ef56Gh"
KEY_SECRET = "s3cr3tKeyThatMustNeverBeLogged"
WEBHOOK_SECRET = "webhookSecretOfTheOwner42"
LIVE_KEY_ID = "rzp_live_" + "Zy98Xw76Vu54Ts"
OWNER_KEY = "9d2b7c4e1f0a8b6c3d5e7f9a1b2c4d6e8f0a"
PAY_LINK = "upi://pay?pa=unnay@okbank&pn=Unnay%20Shop"
CONTACT = "help@example.com"
GOOD_KEY = "c4e1b7a9f02d5836bd71e0a94c8f3526"


# --- A fake Razorpay ---------------------------------------------------------

class FakeRazorpay:
    """Stands in for Razorpay's API. Keeps Payment Links in memory.

    Like Razorpay, it refuses a reference_id that another link already has.
    Answers put in `queued` come first, whatever was asked.
    """

    def __init__(self):
        """Starts without links."""
        self.links = {}
        self.requests = []
        self.queued = []

    def __call__(self, method, url, headers, body):
        """Takes what payments.send_https takes. Gives (status, body)."""
        sent = json.loads(body) if body else None
        self.requests.append(
            {"method": method, "url": url, "headers": headers, "body": sent}
        )
        if self.queued:
            status, answer = self.queued.pop(0)
            if not isinstance(answer, bytes):
                answer = json.dumps(answer).encode()
            return status, answer
        if method == "POST" and url == f"{RAZORPAY_API}/payment_links":
            return self.create(sent)
        prefix = f"{RAZORPAY_API}/payment_links/"
        if method == "GET" and url.startswith(prefix):
            link = self.links.get(url[len(prefix):])
            if link is None:
                return 400, self.error("The id provided does not exist")
            return 200, json.dumps(link).encode()
        return 404, self.error("Not found")

    @staticmethod
    def error(text):
        """Gives an error body as Razorpay writes it."""
        return json.dumps({"error": {
            "code": "BAD_REQUEST_ERROR", "description": text,
        }}).encode()

    def create(self, sent):
        """Makes a link from the body of the request."""
        for link in self.links.values():
            if link["reference_id"] == sent["reference_id"]:
                return 400, self.error("reference_id already exists")
        link_id = "plink_" + secrets.token_hex(7)
        link = {
            "id": link_id, "amount": sent["amount"], "amount_paid": 0,
            "currency": sent["currency"], "status": "created",
            "reference_id": sent["reference_id"],
            "short_url": f"https://rzp.io/i/{link_id[6:12]}",
        }
        self.links[link_id] = link
        return 200, json.dumps(link).encode()

    def pay(self, link_id, amount=None):
        """The buyer pays the link, with its amount unless another is given."""
        link = self.links[link_id]
        link["status"] = "paid"
        link["amount_paid"] = link["amount"] if amount is None else amount


def razorpay(fake=None) -> RazorpayLinks:
    """Gives Razorpay Payment Links that talk to a fake Razorpay."""
    return RazorpayLinks(KEY_ID, KEY_SECRET, WEBHOOK_SECRET, fake)


def notice(link_id, secret=WEBHOOK_SECRET, event="payment_link.paid"):
    """Gives the body and headers of a webhook message about a link."""
    body = json.dumps({
        "entity": "event", "event": event,
        "payload": {"payment_link": {"entity": {
            "id": link_id, "status": "paid",
        }}},
    }).encode()
    signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return body, {"X-Razorpay-Signature": signature}


class LinkShop(Shop):
    """The website with a payment provider that is not test mode."""

    def __init__(self, database, payments, mode, mailer=None, **config):
        """Takes the database, the provider, its PAYMENT_MODE, an optional
        mailer and more settings."""
        self.now = Shop(database, None).now
        self.payments, self.writer = payments, None
        self.database = database
        self.app = create_app({
            "TESTING": True, "NOW": lambda: self.now,
            "PAYMENTS": payments, "ORDERS_DB": database,
            "PAYMENT_MODE": mode, "CONTACT": CONTACT, "MAILER": mailer,
            **config,
        })
        self.client = self.app.test_client()


@pytest.fixture
def fake():
    """Gives a fake Razorpay."""
    return FakeRazorpay()


@pytest.fixture
def rzp_shop(database, fake):
    """Gives the website with Razorpay Payment Links and a fake Razorpay."""
    return LinkShop(database, razorpay(fake), "razorpay_link")


# --- Razorpay: opening a link ------------------------------------------------

def test_a_link_is_made_for_the_order(fake):
    checkout = razorpay(fake).start(
        "VA-7K3M-9QX2", 19900, "Kundli Matching Report",
        "https://vama.example/order/abc/return",
    )
    assert checkout.payment_id.startswith("plink_")
    assert checkout.url.startswith("https://rzp.io/i/")
    [request] = fake.requests
    assert request["method"] == "POST"
    assert request["url"] == "https://api.razorpay.com/v1/payment_links"
    assert request["body"] == {
        "amount": 19900, "currency": "INR", "accept_partial": False,
        "reference_id": "VA-7K3M-9QX2",
        "description": "Kundli Matching Report",
        "notify": {"sms": False, "email": False}, "reminder_enable": False,
        "notes": {"order": "VA-7K3M-9QX2"},
        "callback_url": "https://vama.example/order/abc/return",
        "callback_method": "get",
    }
    # No contact details of the buyer are sent.
    assert "customer" not in request["body"]
    login = request["headers"]["Authorization"]
    assert login.startswith("Basic ")
    assert base64.b64decode(login[6:]).decode() == f"{KEY_ID}:{KEY_SECRET}"


def test_a_second_link_for_the_same_order_gets_its_own_reference(fake):
    links = razorpay(fake)
    first = links.start("VA-7K3M-9QX2", 14900, "Spouse", "https://x/r")
    fake.links[first.payment_id]["status"] = "expired"
    second = links.start("VA-7K3M-9QX2", 14900, "Spouse", "https://x/r")
    assert second.payment_id != first.payment_id
    reference = fake.links[second.payment_id]["reference_id"]
    assert reference.startswith("VA-7K3M-9QX2-") and len(reference) == 17
    assert fake.links[second.payment_id]["amount"] == 14900


@pytest.mark.parametrize("status", [401, 429, 500, 502])
def test_other_refusals_are_not_tried_again(fake, status):
    fake.queued.append((status, FakeRazorpay.error("No")))
    with pytest.raises(PaymentError, match=str(status)):
        razorpay(fake).start("VA-7K3M-9QX2", 14900, "Spouse", "https://x/r")
    assert len(fake.requests) == 1


@pytest.mark.parametrize("change", [
    {"id": None}, {"id": "pay_123456789"}, {"id": 12},
    {"short_url": "https://evil.example/i/x"}, {"short_url": None},
    {"short_url": "http://rzp.io/i/x"}, {"short_url": "https://rzp.io.x/i"},
    {"amount": 100}, {"amount": "14900"}, {"amount": True},
    {"currency": "USD"},
])
def test_odd_answers_to_a_new_link_are_errors(fake, change):
    link = {
        "id": "plink_Ab12Cd34Ef56Gh", "amount": 14900, "currency": "INR",
        "short_url": "https://rzp.io/i/Ab12Cd", "status": "created",
    }
    fake.queued.append((200, link | change))
    with pytest.raises(PaymentError):
        razorpay(fake).start("VA-7K3M-9QX2", 14900, "Spouse", "https://x/r")


@pytest.mark.parametrize("body", [b"", b"not json", b"[1, 2]", b"\xff\xfe"])
def test_answers_that_are_not_json_are_errors(fake, body):
    fake.queued.append((200, body))
    with pytest.raises(PaymentError):
        razorpay(fake).start("VA-7K3M-9QX2", 14900, "Spouse", "https://x/r")


# --- Razorpay: asking about a link ------------------------------------------

@pytest.mark.parametrize("state, expected", [
    ("created", "open"), ("partially_paid", "open"), ("paid", "paid"),
    ("cancelled", "failed"), ("expired", "failed"), ("something new", "open"),
])
def test_the_state_of_a_link(fake, state, expected):
    links = razorpay(fake)
    checkout = links.start("VA-7K3M-9QX2", 49900, "Career", "https://x/r")
    link = fake.links[checkout.payment_id]
    link["status"] = state
    if state == "paid":
        link["amount_paid"] = 49900
    payment = links.fetch(checkout.payment_id)
    assert payment.status == expected
    assert payment.id == checkout.payment_id
    assert payment.amount == 49900
    request = fake.requests[-1]
    assert request["method"] == "GET" and request["body"] is None
    assert request["url"].endswith(f"/payment_links/{checkout.payment_id}")


@pytest.mark.parametrize("change", [
    {"amount_paid": 100}, {"amount_paid": None}, {"currency": "USD"},
    {"id": "plink_Other123456"}, {"status": None}, {"status": ""},
    {"amount": -5},
])
def test_odd_answers_about_a_paid_link_are_errors(fake, change):
    links = razorpay(fake)
    checkout = links.start("VA-7K3M-9QX2", 49900, "Career", "https://x/r")
    fake.pay(checkout.payment_id)
    fake.links[checkout.payment_id].update(change)
    with pytest.raises(PaymentError):
        links.fetch(checkout.payment_id)


@pytest.mark.parametrize("payment_id", [
    "", "test_abc", "plink_", "plink_../../orders", "plink_a b c d e",
    "manual_x" * 3,
])
def test_only_link_ids_are_asked_about(fake, payment_id):
    with pytest.raises(PaymentError):
        razorpay(fake).fetch(payment_id)
    assert fake.requests == []


def test_an_unknown_link_is_an_error(fake):
    with pytest.raises(PaymentError, match="400"):
        razorpay(fake).fetch("plink_Unknown12345")


# --- Razorpay: the connection -----------------------------------------------

class Answer(io.BytesIO):
    """Stands in for the answer of urlopen."""

    status = 200


def test_requests_wait_30_seconds_at_most(monkeypatch):
    seen = {}

    def urlopen(request, timeout):
        seen["timeout"] = timeout
        seen["method"] = request.get_method()
        seen["url"] = request.full_url
        return Answer(b'{"ok": true}')

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    assert send_https("GET", f"{RAZORPAY_API}/payment_links/plink_x",
                      {}, None) == (200, b'{"ok": true}')
    assert seen == {
        "timeout": 30, "method": "GET",
        "url": "https://api.razorpay.com/v1/payment_links/plink_x",
    }
    assert RAZORPAY_TIMEOUT == 30


def test_error_statuses_are_read(monkeypatch):
    def urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url, 401, "Unauthorized", {},
            io.BytesIO(FakeRazorpay.error("Authentication failed")),
        )

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    status, body = send_https("GET", RAZORPAY_API, {}, None)
    assert status == 401 and b"Authentication failed" in body


@pytest.mark.parametrize("error", [
    urllib.error.URLError("no route"), socket.timeout("timed out"),
    ConnectionResetError(), TimeoutError(),
    # Broken answers are not OSErrors, but must not give a 500 page either.
    http.client.IncompleteRead(b"{"), http.client.BadStatusLine("x"),
    http.client.LineTooLong("header line"),
])
def test_no_connection_is_a_payment_error(monkeypatch, error):
    def urlopen(request, timeout):
        raise error

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    links = RazorpayLinks(KEY_ID, KEY_SECRET, WEBHOOK_SECRET)
    with pytest.raises(PaymentError, match="could not be reached"):
        links.fetch("plink_Ab12Cd34Ef56Gh")


class CutAnswer(Answer):
    """An answer that is cut off half way while it is read."""

    def read(self, *size):
        """Raises what http.client raises for a body cut off early."""
        raise http.client.IncompleteRead(b'{"id": ')


def test_an_answer_cut_off_while_read_is_a_payment_error(monkeypatch):
    monkeypatch.setattr(
        "urllib.request.urlopen", lambda request, timeout: CutAnswer(b"")
    )
    links = RazorpayLinks(KEY_ID, KEY_SECRET, WEBHOOK_SECRET)
    with pytest.raises(PaymentError, match="could not be reached"):
        links.fetch("plink_Ab12Cd34Ef56Gh")


def test_an_error_answer_cut_off_while_read_keeps_its_status(monkeypatch):
    def urlopen(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url, 502, "Bad Gateway", {}, CutAnswer(b"")
        )

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    assert send_https("GET", RAZORPAY_API, {}, None) == (502, b"")


def test_the_keys_are_never_in_messages_or_the_log(fake, caplog):
    links = razorpay(fake)
    assert KEY_SECRET not in repr(links) and KEY_ID not in repr(links)
    fake.queued.append((401, FakeRazorpay.error("Authentication failed")))
    with pytest.raises(PaymentError) as error:
        links.start("VA-7K3M-9QX2", 14900, "Spouse", "https://x/r")
    for secret in (KEY_ID, KEY_SECRET, WEBHOOK_SECRET):
        assert secret not in str(error.value)
        assert secret not in caplog.text


# --- Razorpay: the webhook ------------------------------------------------

def test_a_signed_notice_gives_the_link_id(rzp_shop):
    links = rzp_shop.payments
    body, headers = notice("plink_Ab12Cd34Ef56Gh")
    with rzp_shop.app.test_request_context(
        "/payment-notice", method="POST", data=body, headers=headers,
        content_type="application/json",
    ):
        assert links.read_notice(request) == "plink_Ab12Cd34Ef56Gh"


@pytest.mark.parametrize("make", [
    lambda: notice("plink_Ab12Cd34Ef56Gh", secret="another secret"),
    lambda: (notice("plink_Ab12Cd34Ef56Gh")[0], {}),
    lambda: (notice("plink_Ab12Cd34Ef56Gh")[0] + b" ",
             notice("plink_Ab12Cd34Ef56Gh")[1]),
    lambda: (notice("plink_Ab12Cd34Ef56Gh")[0],
             {"X-Razorpay-Signature": "ü" * 64}),
    lambda: notice("pay_Ab12Cd34Ef56Gh"),
    lambda: notice(None),
])
def test_unsigned_or_odd_notices_give_nothing(rzp_shop, make):
    body, headers = make()
    with rzp_shop.app.test_request_context(
        "/payment-notice", method="POST", data=body, headers=headers,
        content_type="application/json",
    ):
        assert rzp_shop.payments.read_notice(request) is None


def test_a_signed_message_that_is_not_json_gives_nothing(rzp_shop):
    body = b"payload=1"
    signature = hmac.new(WEBHOOK_SECRET.encode(), body,
                         hashlib.sha256).hexdigest()
    with rzp_shop.app.test_request_context(
        "/payment-notice", method="POST", data=body,
        headers={"X-Razorpay-Signature": signature},
        content_type="application/x-www-form-urlencoded",
    ):
        assert rzp_shop.payments.read_notice(request) is None


# --- Razorpay: buying ------------------------------------------------------

def test_buying_with_a_razorpay_link(rzp_shop, fake):
    order = rzp_shop.order()
    rzp_shop.answer(order)
    response = rzp_shop.client.post(f"{order}/pay")
    assert response.status_code == 303
    [link] = fake.links.values()
    assert response.location == link["short_url"]
    assert link["amount"] == rzp_shop.saved(order).amount == 49900
    assert link["reference_id"] == rzp_shop.saved(order).code
    callback = fake.requests[0]["body"]["callback_url"]
    assert callback == f"http://localhost{order}/return"
    # Back on the order page before paying: still open.
    page = rzp_shop.page(order)
    assert "The payment is not complete yet" in page
    # Pressing Pay again goes to the same link: nobody pays twice.
    assert rzp_shop.client.post(f"{order}/pay").location == link["short_url"]
    assert len(fake.links) == 1

    fake.pay(link["id"])
    # Razorpay sends the buyer back with its own fields in the address.
    back = rzp_shop.client.get(
        f"{order}/return?razorpay_payment_id=pay_X&razorpay_payment_link_id="
        f"{link['id']}&razorpay_payment_link_status=paid"
    )
    assert back.status_code == 303 and back.location == order
    assert "Payment received" in rzp_shop.page(order)
    assert rzp_shop.saved(order).paid


def test_a_paid_link_with_another_amount_does_not_pay(rzp_shop, fake):
    order = rzp_shop.order()
    rzp_shop.answer(order)
    rzp_shop.client.post(f"{order}/pay")
    [link] = fake.links.values()
    link["amount"] = link["amount_paid"] = 100
    link["status"] = "paid"
    response = rzp_shop.client.get(order)
    assert response.status_code == 503
    assert not rzp_shop.saved(order).paid


def test_an_expired_link_gets_a_new_one(rzp_shop, fake):
    order = rzp_shop.order()
    rzp_shop.answer(order)
    first = rzp_shop.client.post(f"{order}/pay").location
    [link] = fake.links.values()
    link["status"] = "expired"
    page = rzp_shop.page(order)
    assert "The payment did not go through" in page
    second = rzp_shop.client.post(f"{order}/pay").location
    assert second != first and len(fake.links) == 2


def test_the_webhook_pays_an_order(rzp_shop, fake):
    order = rzp_shop.order()
    rzp_shop.answer(order)
    rzp_shop.client.post(f"{order}/pay")
    [link] = fake.links.values()
    fake.pay(link["id"])
    plain = FlaskClient(rzp_shop.app)

    forged, _ = notice(link["id"])
    response = plain.post(
        "/payment-notice", data=forged, content_type="application/json",
        headers={"X-Razorpay-Signature": "0" * 64},
    )
    assert response.status_code == 204
    assert not rzp_shop.saved(order).paid

    body, headers = notice(link["id"])
    response = plain.post(
        "/payment-notice", data=body, headers=headers,
        content_type="application/json",
    )
    assert response.status_code == 204
    assert rzp_shop.saved(order).paid
    counted = CountStore(rzp_shop.database).since(india_day(rzp_shop.now))
    assert sum(row.count for row in counted
               if row.event == PAYMENT_DONE) == 1


def test_a_notice_that_cannot_be_checked_comes_again(rzp_shop, fake):
    order = rzp_shop.order()
    rzp_shop.answer(order)
    rzp_shop.client.post(f"{order}/pay")
    [link] = fake.links.values()
    fake.queued.append((500, FakeRazorpay.error("Server error")))
    body, headers = notice(link["id"])
    response = FlaskClient(rzp_shop.app).post(
        "/payment-notice", data=body, headers=headers,
        content_type="application/json",
    )
    assert response.status_code == 503


def test_the_browser_may_go_to_razorpay(rzp_shop):
    policy = rzp_shop.client.get("/").headers["Content-Security-Policy"]
    assert ("form-action 'self' https://rzp.io https://razorpay.com "
            "https://*.razorpay.com;") in policy
    assert "script-src 'self';" in policy
    for rule in rzp_shop.app.url_map.iter_rules():
        assert "test-payment" not in rule.rule
    assert "Test mode" not in rzp_shop.page(rzp_shop.order())


# --- Settings ---------------------------------------------------------------

def razorpay_settings(monkeypatch, **values):
    """Sets PAYMENT_MODE=razorpay_link and the given RAZORPAY_ settings."""
    monkeypatch.setenv("PAYMENT_MODE", "razorpay_link")
    monkeypatch.setenv("VAMA_CONTACT", CONTACT)
    for name, value in values.items():
        monkeypatch.setenv(f"RAZORPAY_{name.upper()}", value)


def test_razorpay_mode_from_the_settings(monkeypatch, database):
    razorpay_settings(monkeypatch, key_id=KEY_ID, key_secret=KEY_SECRET,
                      webhook_secret=WEBHOOK_SECRET)
    app = create_app({"ORDERS_DB": database})
    payments = app.config["PAYMENTS"]
    assert isinstance(payments, RazorpayLinks)
    assert not payments.is_test and payments.uses_test_keys
    assert payments.checkout_origin == "https://rzp.io"


@pytest.mark.parametrize("given, missing", [
    ({}, "RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, RAZORPAY_WEBHOOK_SECRET"),
    ({"key_id": KEY_ID, "key_secret": KEY_SECRET}, "RAZORPAY_WEBHOOK_SECRET"),
    ({"key_id": KEY_ID, "webhook_secret": WEBHOOK_SECRET},
     "RAZORPAY_KEY_SECRET"),
    ({"key_id": " ", "key_secret": KEY_SECRET,
      "webhook_secret": WEBHOOK_SECRET}, "RAZORPAY_KEY_ID"),
])
def test_razorpay_mode_needs_all_three_keys(
    monkeypatch, database, given, missing
):
    razorpay_settings(monkeypatch, **given)
    with pytest.raises(RuntimeError) as error:
        create_app({"ORDERS_DB": database})
    message = str(error.value)
    assert f"needs {missing}." in message
    assert "README.md" in message
    for value in given.values():
        if value.strip():
            assert value not in message


def test_razorpay_key_ids_look_like_razorpay_keys(monkeypatch, database):
    razorpay_settings(monkeypatch, key_id="AKIA1234567890",
                      key_secret=KEY_SECRET, webhook_secret=WEBHOOK_SECRET)
    with pytest.raises(RuntimeError, match="rzp_test_ or rzp_live_") as error:
        create_app({"ORDERS_DB": database})
    assert "AKIA" not in str(error.value)


@pytest.fixture
def public(monkeypatch, database):
    """Gives a function that starts the site as a public server would."""
    monkeypatch.delenv("VAMA_ENV")
    monkeypatch.setenv("SECRET_KEY", GOOD_KEY)
    monkeypatch.setenv("SOURCE_URL", "https://example.org/code")
    monkeypatch.setenv("SITE_URL", "https://vama.example")
    monkeypatch.setenv("VAMA_LEGAL_NAME", "Asha Example")
    monkeypatch.setenv("VAMA_ADDRESS", "1 Test Street, Pune 411001")

    def start(**config):
        """Takes extra settings. Gives the app."""
        return create_app({"ORDERS_DB": database, **config})

    return start


def test_a_public_site_refuses_razorpay_test_keys(monkeypatch, public):
    razorpay_settings(monkeypatch, key_id=KEY_ID, key_secret=KEY_SECRET,
                      webhook_secret=WEBHOOK_SECRET)
    with pytest.raises(RuntimeError, match="test key") as error:
        public()
    assert KEY_SECRET not in str(error.value)
    monkeypatch.setenv("RAZORPAY_KEY_ID", LIVE_KEY_ID)
    app = public()
    assert isinstance(app.config["PAYMENTS"], RazorpayLinks)
    assert not app.config["PAYMENTS"].uses_test_keys


def test_a_public_site_sends_buyers_back_to_its_own_address(
    monkeypatch, public, fake
):
    links = RazorpayLinks(LIVE_KEY_ID, KEY_SECRET, WEBHOOK_SECRET, fake)
    app = public(PAYMENTS=links, PAYMENT_MODE="razorpay_link",
                 CONTACT=CONTACT)
    client = app.test_client()
    # The address in the request is the test client's, not SITE_URL.
    here = "https://localhost"
    kundli = client.post("/kundli", data=BIRTH, base_url=here).location
    token = kundli.rsplit("/", 1)[1]
    order = client.post("/order", data={"kundli": token, "report": "love"},
                        base_url=here).location
    assert client.post(f"{order}/pay", base_url=here).status_code == 303
    callback = fake.requests[0]["body"]["callback_url"]
    assert callback == f"https://vama.example{order}/return"


# --- manual_link -------------------------------------------------------------

class RecordingMailer:
    """Stands in for the mail account. Fails while `failing` is True."""

    def __init__(self):
        """Starts without messages."""
        self.sent = []
        self.failing = False

    def send(self, address, subject, text, now):
        """Takes what Mailer.send takes. Keeps the message."""
        from vama_web.mailer import MailError
        if self.failing:
            raise MailError("The mail account did not answer")
        self.sent.append({"to": address, "subject": subject, "text": text})


@pytest.fixture
def owner_key(monkeypatch):
    """Sets VAMA_OWNER_KEY."""
    monkeypatch.setenv("VAMA_OWNER_KEY", OWNER_KEY)
    return OWNER_KEY


@pytest.fixture
def mailer():
    """Gives a pretend mail account."""
    return RecordingMailer()


@pytest.fixture
def by_hand(database, owner_key, mailer):
    """Gives the website with the owner's payment link and email."""
    return LinkShop(database, ManualLink(PAY_LINK), "manual_link", mailer)


def waiting_order(shop, report="spouse") -> str:
    """Makes an order, presses Pay and gives the address of the order."""
    order = shop.order(report)
    shop.answer(order)
    response = shop.client.post(f"{order}/pay")
    assert response.status_code == 303
    assert response.location == f"http://localhost{order}/return#pay-by-link"
    return order


def owner(shop, path="/owner/payments", **query):
    """Opens an owner's page with the key. Gives the answer."""
    return shop.client.get(path, query_string={"key": OWNER_KEY} | query)


def mark(shop, order, received="yes"):
    """Marks an order paid on the owner's page. Gives the answer."""
    data = {"code": shop.saved(order).code}
    if received:
        data["received"] = received
    return shop.client.post(
        f"/owner/payments/paid?key={OWNER_KEY}", data=data
    )


def payments_done(shop) -> int:
    """Gives today's count of payments done."""
    rows = CountStore(shop.database).since(india_day(shop.now))
    return sum(row.count for row in rows if row.event == PAYMENT_DONE)


def test_manual_link_from_the_settings(monkeypatch, database, owner_key):
    monkeypatch.setenv("PAYMENT_MODE", "manual_link")
    monkeypatch.setenv("VAMA_CONTACT", CONTACT)
    for link in (PAY_LINK, "https://pages.example/pay", "https://rzp.io/l/x"):
        monkeypatch.setenv("VAMA_PAYMENT_LINK", link)
        payments = create_app({"ORDERS_DB": database}).config["PAYMENTS"]
        assert isinstance(payments, ManualLink) and payments.link == link
        assert not payments.is_test and payments.checkout_origin == ""


@pytest.mark.parametrize("link", [
    "", "http://pay.example", "javascript:alert(1)", "https://",
    "https://pay.example/a b", "upi://pay", "upi:pay?pa=x", "ftp://x.example",
    "//pay.example",
])
def test_manual_link_needs_a_proper_link(
    monkeypatch, database, owner_key, link
):
    monkeypatch.setenv("PAYMENT_MODE", "manual_link")
    monkeypatch.setenv("VAMA_CONTACT", CONTACT)
    monkeypatch.setenv("VAMA_PAYMENT_LINK", link)
    with pytest.raises(RuntimeError, match="VAMA_PAYMENT_LINK"):
        create_app({"ORDERS_DB": database})


def test_manual_link_needs_the_owner_key(monkeypatch, database):
    monkeypatch.setenv("PAYMENT_MODE", "manual_link")
    monkeypatch.setenv("VAMA_CONTACT", CONTACT)
    monkeypatch.setenv("VAMA_PAYMENT_LINK", PAY_LINK)
    with pytest.raises(RuntimeError, match="VAMA_OWNER_KEY"):
        create_app({"ORDERS_DB": database})


def test_paying_through_the_owners_link(by_hand):
    order = by_hand.order()
    by_hand.answer(order)
    before = by_hand.page(order)
    assert "We check payments by hand, usually within a few hours." in before
    assert "Test mode" not in before
    assert PAY_LINK.replace("&", "&amp;") not in before

    waiting_order_address = by_hand.client.post(f"{order}/pay").location
    assert waiting_order_address.endswith("/return#pay-by-link")
    page = by_hand.page(order)
    code = by_hand.saved(order).code
    assert 'id="pay-by-link"' in page
    assert "Pay ₹499 with our payment link" in page
    assert f'<strong class="order-code">{code}</strong> in the payment note' \
        in page
    assert f'href="{PAY_LINK.replace("&", "&amp;")}"' in page
    assert ("We check payments by hand, usually within a few hours; your "
            "report link comes by email.") in page
    assert "The payment is not complete yet" not in page
    assert not by_hand.saved(order).paid
    # Nothing the buyer or anyone else sends can mark it paid.
    assert by_hand.app.test_client().post(
        "/payment-notice", data={"payment_id": "manual_x"}
    ).status_code == 204
    assert by_hand.client.get(f"{order}/return").status_code == 303
    assert not by_hand.saved(order).paid
    # Pay again keeps the same payment.
    by_hand.client.post(f"{order}/pay")
    assert len(OrderStore(by_hand.database).checkouts(
        by_hand.saved(order))) == 1
    rows = CountStore(by_hand.database).since(india_day(by_hand.now))
    assert sum(row.count for row in rows
               if row.event == PAYMENT_STARTED) == 1


def test_the_owner_marks_an_order_paid(by_hand, mailer):
    order = waiting_order(by_hand)
    other = waiting_order(by_hand, "muhurta")
    code = by_hand.saved(order).code

    page = owner(by_hand).text
    assert "Waiting for payment (2)" in page
    assert code in page and "₹499" in page and "₹299" in page
    assert find_report("spouse").title in page
    # Nothing about the buyer's birth details.
    saved = by_hand.saved(order)
    assert saved.birth["born"] not in page
    assert saved.birth["place"] not in page

    # Without the tick nothing happens.
    response = mark(by_hand, order, received=None)
    assert response.status_code == 400
    assert f"Tick the box for {code}" in response.text
    assert not by_hand.saved(order).paid

    response = mark(by_hand, order)
    assert response.status_code == 303
    assert response.location.startswith("/owner/payments?key=")
    assert by_hand.saved(order).paid
    assert not by_hand.saved(other).paid
    assert payments_done(by_hand) == 1
    done = by_hand.client.get(response.location).text
    assert "No email was sent." in done
    assert "Waiting for payment (1)" in done
    assert "Marked paid in the last 7 days (1)" in done
    # The buyer's page now has the report.
    assert "Payment received" in by_hand.page(order)

    again = mark(by_hand, order)
    assert "mail=already" in again.location
    assert payments_done(by_hand) == 1
    assert mailer.sent == []


def test_the_link_comes_by_email_once_paid(by_hand, mailer):
    order = waiting_order(by_hand)
    wrong = by_hand.client.post(f"{order}/pay-mail", data={"email": "asha"})
    assert wrong.status_code == 400
    assert "Please enter an email address" in wrong.text
    assert 'value="asha"' in wrong.text

    saved = by_hand.client.post(
        f"{order}/pay-mail", data={"email": "asha@example.com"}
    )
    assert saved.status_code == 303
    assert saved.location == f"{order}#pay-by-link"
    assert by_hand.saved(order).mail_waiting
    page = by_hand.page(order)
    assert "We will email the link to the address you gave" in page
    # The address is never shown on the order page.
    assert "asha@example.com" not in page
    assert "asha@example.com" not in owner(by_hand).text

    response = mark(by_hand, order)
    assert "mail=sent" in response.location
    [message] = mailer.sent
    code = by_hand.saved(order).code
    assert message["to"] == "asha@example.com"
    assert message["subject"] == f"Your {SITE_NAME} report, order {code}"
    assert f"Order number: {code}" in message["text"]
    assert order in message["text"]
    assert not by_hand.saved(order).mail_waiting
    assert OrderStore(by_hand.database).mail_to(by_hand.saved(order)) == ""


def test_a_failed_email_can_be_sent_again(by_hand, mailer):
    order = waiting_order(by_hand)
    by_hand.client.post(f"{order}/pay-mail", data={"email": "a@example.com"})
    mailer.failing = True
    response = mark(by_hand, order)
    assert "mail=failed" in response.location
    assert by_hand.saved(order).paid and by_hand.saved(order).mail_waiting
    page = by_hand.client.get(response.location).text
    assert "The email could not be sent." in page
    assert "Email the link again" in page

    mailer.failing = False
    response = by_hand.client.post(
        f"/owner/payments/mail?key={OWNER_KEY}",
        data={"code": by_hand.saved(order).code},
    )
    assert "mail=sent" in response.location
    assert len(mailer.sent) == 1
    assert not by_hand.saved(order).mail_waiting
    # Nothing waits any more.
    again = by_hand.client.post(
        f"/owner/payments/mail?key={OWNER_KEY}",
        data={"code": by_hand.saved(order).code},
    )
    assert again.status_code == 400 and len(mailer.sent) == 1


def test_the_buyer_can_delete_the_address(by_hand):
    order = waiting_order(by_hand)
    by_hand.client.post(f"{order}/pay-mail", data={"email": "a@example.com"})
    response = by_hand.client.post(f"{order}/pay-mail", data={"forget": "yes"})
    assert response.status_code == 303
    assert not by_hand.saved(order).mail_waiting
    assert 'id="pay-mail"' in by_hand.page(order)


def test_an_address_is_only_taken_while_the_order_waits(by_hand):
    order = by_hand.order()
    by_hand.answer(order)
    # Before Pay was pressed.
    response = by_hand.client.post(
        f"{order}/pay-mail", data={"email": "a@example.com"}
    )
    assert response.status_code == 404
    by_hand.client.post(f"{order}/pay")
    mark(by_hand, order)
    # After it was paid.
    by_hand.client.post(f"{order}/pay-mail", data={"email": "a@example.com"})
    assert not by_hand.saved(order).mail_waiting


def test_without_email_the_page_says_to_keep_the_link(database, owner_key):
    shop = LinkShop(database, ManualLink(PAY_LINK), "manual_link")
    order = waiting_order(shop)
    page = shop.page(order)
    assert "We check payments by hand, usually within a few hours." in page
    assert "comes by email" not in page
    assert "save its link now" in page
    assert 'id="pay-mail"' not in page
    response = shop.client.post(
        f"{order}/pay-mail", data={"email": "a@example.com"}
    )
    assert response.status_code == 404


def test_the_owners_page_needs_the_key(by_hand):
    order = waiting_order(by_hand)
    for query in ({}, {"key": ""}, {"key": OWNER_KEY[:-1]},
                  {"key": OWNER_KEY + "x"}):
        response = by_hand.client.get("/owner/payments", query_string=query)
        assert response.status_code == 404
        response = by_hand.client.post(
            "/owner/payments/paid", query_string=query,
            data={"code": by_hand.saved(order).code, "received": "yes"},
        )
        assert response.status_code == 404
    assert not by_hand.saved(order).paid
    page = owner(by_hand)
    assert page.status_code == 200
    assert '<meta name="robots" content="noindex">' in page.text
    assert page.headers["Cache-Control"] == "private, no-store"


def test_the_owners_forms_need_the_form_token(by_hand):
    order = waiting_order(by_hand)
    plain = FlaskClient(by_hand.app)
    response = plain.post(
        f"/owner/payments/paid?key={OWNER_KEY}",
        data={"code": by_hand.saved(order).code, "received": "yes"},
    )
    assert response.status_code == 400
    assert not by_hand.saved(order).paid


@pytest.mark.parametrize("code", ["", "VA-2222-2222", "nonsense", "x" * 500])
def test_only_waiting_orders_can_be_marked(by_hand, code):
    response = by_hand.client.post(
        f"/owner/payments/paid?key={OWNER_KEY}",
        data={"code": code, "received": "yes"},
    )
    assert response.status_code == 400
    assert "No order with that number waits" in response.text


def test_an_order_without_pay_pressed_cannot_be_marked(by_hand):
    order = by_hand.order()
    response = mark(by_hand, order)
    assert response.status_code == 400
    assert not by_hand.saved(order).paid


def test_the_owners_page_shows_only_known_words(by_hand):
    page = owner(by_hand, done="<b>VA</b>", mail="sent").text
    assert "<b>VA</b>" not in page and "The link was emailed" not in page
    page = owner(by_hand, done="VA-2222-2222", mail="<script>").text
    assert "VA-2222-2222" not in page


def test_order_numbers_can_be_typed_loosely(by_hand):
    order = waiting_order(by_hand)
    code = by_hand.saved(order).code
    response = by_hand.client.post(
        f"/owner/payments/paid?key={OWNER_KEY}",
        data={"code": code.lower().replace("-", " "), "received": "yes"},
    )
    assert response.status_code == 303
    assert by_hand.saved(order).paid


def test_gifts_and_packs_are_paid_by_hand_too(by_hand, mailer):
    gift = give(by_hand)
    by_hand.client.post(f"{gift}/pay")
    page = by_hand.page(gift)
    assert 'id="pay-by-link"' in page
    assert "the link to your gift comes by email" in page
    pack = buy(by_hand)
    by_hand.client.post(f"{pack}/pay")
    page = by_hand.page(pack)
    assert 'id="pay-by-link"' in page
    assert "your pack code comes by email" in page
    wrong = by_hand.client.post(f"{pack}/pay-mail", data={"email": "x"})
    assert wrong.status_code == 400 and "Please enter an email" in wrong.text

    owner_page = owner(by_hand).text
    assert f"Gift: {find_report('spouse').title}" in owner_page
    assert "Astrologer Pack" in owner_page
    by_hand.client.post(f"{gift}/pay-mail", data={"email": "g@example.com"})
    mark(by_hand, gift)
    mark(by_hand, pack)
    assert by_hand.saved(gift).paid and by_hand.saved(pack).paid
    [message] = mailer.sent
    assert by_hand.saved(gift).gift_code in message["text"]
    assert by_hand.saved(gift).gift_code in by_hand.page(gift)
    assert by_hand.saved(pack).pack_code in by_hand.page(pack)


def test_a_upi_link_also_shows_its_upi_id_for_computers(by_hand):
    """A computer cannot open upi://, so the UPI ID is written out."""
    order = waiting_order(by_hand)
    page = by_hand.page(order)
    steps = page.split('id="pay-by-link"')[1].split("</section>")[0]
    assert ('by UPI to <strong class="upi-id">unnay@okbank</strong> '
            "(Unnay Shop)") in steps
    assert "Open your UPI app" in steps
    assert "On a computer, open any UPI app on your phone" in steps


def test_a_payment_page_link_is_only_a_button(database, owner_key):
    shop = LinkShop(
        database, ManualLink("https://pages.example/pay"), "manual_link"
    )
    page = shop.page(waiting_order(shop))
    assert 'href="https://pages.example/pay"' in page
    assert "Open the payment link" in page
    assert "upi-id" not in page and "UPI app" not in page


def test_upi_ids_are_read_from_the_link():
    assert upi_payee(PAY_LINK) == ("unnay@okbank", "Unnay Shop")
    assert upi_payee("upi://pay?pa=a.b-c_d@ybl") == ("a.b-c_d@ybl", "")
    assert upi_payee("upi://pay?pn=Name%20%20Two&pa=x1@okaxis&am=1") == (
        "x1@okaxis", "Name Two"
    )
    for link in ("https://pages.example/pay?pa=x@ybl", "upi://pay?pn=Name",
                 "upi://pay?pa=<b>@ybl", "upi://pay?pa=nobank",
                 "upi://pay?pa=x@y%20z"):
        assert upi_payee(link) == ("", ""), link
    assert len(upi_payee("upi://pay?pa=x1@ybl&pn=" + "A" * 99)[1]) == 60


def test_after_pay_nothing_looks_like_a_second_payment(by_hand):
    order = waiting_order(by_hand)
    page = by_hand.page(order)
    assert "Go to payment" not in page
    assert "Continue payment" not in page
    assert "Save and see how to pay" in page
    # The name can still change; the payment is the same one.
    response = by_hand.client.post(f"{order}/pay", data={"name": "Asha"})
    assert response.location.endswith("#pay-by-link")
    assert by_hand.saved(order).name == "Asha"
    assert len(OrderStore(by_hand.database).checkouts(
        by_hand.saved(order))) == 1
    for start in (give, buy):
        other = start(by_hand)
        by_hand.client.post(f"{other}/pay")
        page = by_hand.page(other)
        assert 'id="pay-by-link"' in page
        assert "Continue payment" not in page
        assert 'href="#pay-by-link">payment steps</a>' in page


def test_after_pay_the_page_says_how_to_change_the_order(by_hand):
    """The order is fixed once Pay was pressed. The page says how to add a
    report or use a pack code instead, rather than hiding it silently."""
    order = by_hand.order()
    by_hand.answer(order)
    before = by_hand.page(order)
    assert 'id="add-one"' in before
    assert 'id="pack-pay"' in before and 'id="change-order"' not in before
    by_hand.client.post(f"{order}/pay")
    page = unescape(by_hand.page(order))
    assert 'id="pack-pay"' not in page and 'id="add-one"' not in page
    part = page.split('id="change-order"')[1].split("</section>")[0]
    assert "Add a report or pay with a pack code" in part
    assert "a second report for ₹299 or to pay with a pack code" in part
    assert 'href="/?report=spouse#birth"' in part
    assert "If you have already paid for this one, do not." in part
    # Not in test mode, where an open payment can still be finished.
    shop = Shop(by_hand.database, TestPayments())
    other = shop.order()
    shop.client.post(f"{other}/pay")
    assert 'id="change-order"' not in shop.page(other)


def test_the_owners_page_is_off_in_other_modes(database, owner_key, fake):
    for payments, mode in ((None, ""), (razorpay(fake), "razorpay_link")):
        shop = LinkShop(database, payments, mode)
        assert owner(shop).status_code == 404
        assert shop.client.post(
            f"/owner/payments/paid?key={OWNER_KEY}", data={"code": "x"}
        ).status_code == 404


def test_addresses_are_deleted_by_the_cleanup(by_hand):
    order = waiting_order(by_hand)
    by_hand.client.post(f"{order}/pay-mail", data={"email": "a@example.com"})
    delete_old_charts(by_hand.database, by_hand.now)
    assert by_hand.saved(order).mail_waiting
    later = by_hand.now + timedelta(days=KEEP_DAYS + 1)
    delete_old_charts(by_hand.database, later)
    assert not by_hand.saved(order).mail_waiting


def test_an_address_counts_its_days_from_when_it_was_given(by_hand):
    """The days were counted from the order's date, so an address given for
    an order made long ago went the next day, before the owner's check."""
    order = waiting_order(by_hand)
    by_hand.now += timedelta(days=KEEP_DAYS + 5)
    response = by_hand.client.post(
        f"{order}/pay-mail", data={"email": "a@example.com"}
    )
    assert response.status_code == 303
    assert by_hand.saved(order).mail_waiting
    delete_old_charts(by_hand.database, by_hand.now + timedelta(days=1))
    assert by_hand.saved(order).mail_waiting
    later = by_hand.now + timedelta(days=KEEP_DAYS + 1)
    delete_old_charts(by_hand.database, later)
    assert not by_hand.saved(order).mail_waiting


def test_old_orders_get_an_empty_address(database):
    assert LATER_COLUMNS["mail_to"] == "TEXT"
    OrderStore(database)
    db = sqlite3.connect(database)
    columns = [row[1] for row in db.execute("PRAGMA table_info(orders)")]
    db.close()
    assert "mail_to" in columns


def test_manual_payments_are_always_open():
    links = ManualLink(PAY_LINK)
    checkout = links.start("VA-7K3M-9QX2", 14900, "Spouse",
                           "https://vama.example/order/t/return")
    assert isinstance(checkout, Checkout)
    assert checkout.payment_id.startswith("manual_")
    assert checkout.url == "https://vama.example/order/t/return#pay-by-link"
    assert links.fetch(checkout.payment_id).status == "open"


def test_the_privacy_page_explains_payments_by_hand(by_hand, database):
    page = by_hand.page("/privacy")
    assert "We check the payments that reach our account by hand" in page
    assert "delete it when the email is sent" in page
    shop = LinkShop(database, razorpay(FakeRazorpay()), "razorpay_link")
    page = shop.page("/privacy")
    assert "handled by a payment company on its own page" in page
    assert "by hand" not in page
