"""PAYMENT_MODE=payu: PayU's hosted checkout.

PayU is never called: a fake HTTP layer stands in for its Verify Payment API,
and the tests write PayU's sealed answers themselves, with the formulas from
docs.payu.in. Only an answer of the Verify Payment API can mark an order paid.
"""

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from html import unescape

import pytest
from flask import request
from flask.testing import FlaskClient
from test_payment_links import CONTACT, GOOD_KEY, LinkShop
from test_web_shop import BIRTH

from vama.brand import SITE_NAME
from vama_web import create_app
from vama_web.counts import PAYMENT_DONE, CountStore, india_day
from vama_web.csrf import COOKIE_NAME as CSRF_COOKIE
from vama_web.payments import (
    PaymentError, PayUCheckout, answer_hash_text, first_name, new_txnid,
    paise_from, payment_hash_text, product_info, rupees_text, send_https,
)
from vama_web.payu_page import pass_value, read_phone

# Made-up key and salt, written in parts so that the secrets check of
# test_publishing.py does not take them for real ones.
KEY = "tEst" + "K3y"
SALT = "made" + "UpSaltThatMustNeverBeLogged"
OTHER_SALT = "another" + "SaltOfSomeoneElse"
TEST_VERIFY = "https://test.payu.in/merchant/postservice.php?form=2"
LIVE_VERIFY = "https://info.payu.in/merchant/postservice.php?form=2"
EMAIL = "asha.buyer@example.com"
PHONE = "98765 43210"
PHONE_DIGITS = "9876543210"
HIDDEN_FIELD = re.compile(
    r'<input type="hidden" name="(\w+)" value="([^"]*)">'
)


def sha512(text: str) -> str:
    """Takes a text. Gives its SHA-512 in small hex letters."""
    return hashlib.sha512(text.encode()).hexdigest()


# --- A fake PayU -------------------------------------------------------------

class FakePayU:
    """Stands in for PayU's Verify Payment API. Keeps payments in memory.

    A txnid it has not heard of is "Not Found", as with PayU. Answers put in
    `queued` come first, whatever was asked.
    """

    def __init__(self, salt=SALT):
        """Starts without payments."""
        self.salt = salt
        self.payments = {}
        self.requests = []
        self.queued = []

    def __call__(self, method, url, headers, body):
        """Takes what payments.send_https takes. Gives (status, body)."""
        sent = dict(
            pair.split("=", 1) for pair in body.decode().split("&")
        )
        self.requests.append(
            {"method": method, "url": url, "headers": headers, "body": sent}
        )
        if self.queued:
            status, answer = self.queued.pop(0)
            if not isinstance(answer, bytes):
                answer = json.dumps(answer).encode()
            return status, answer
        right = sha512(
            f"{sent['key']}|{sent['command']}|{sent['var1']}|{self.salt}"
        )
        if sent["command"] != "verify_payment" or sent["hash"] != right:
            return 200, json.dumps(
                {"status": 0, "msg": "Invalid Hash."}
            ).encode()
        txnid = sent["var1"]
        entry = self.payments.get(txnid)
        if entry is None:
            return 200, json.dumps({
                "status": 0,
                "msg": "0 out of 1 Transactions Fetched Successfully",
                "transaction_details": {
                    txnid: {"mihpayid": "Not Found", "status": "Not Found"}
                },
            }).encode()
        return 200, json.dumps({
            "status": 1,
            "msg": "1 out of 1 Transactions Fetched Successfully",
            "transaction_details": {txnid: entry},
        }).encode()

    def settle(self, txnid, amount, status="success", unmapped="captured"):
        """PayU records a payment of the amount (in rupees, "499.00")."""
        self.payments[txnid] = {
            "mihpayid": "403993715537565049", "txnid": txnid,
            "amt": amount, "transaction_amount": amount,
            "additional_charges": "0.00", "status": status,
            "unmappedstatus": unmapped, "error_code": "E000",
            "mode": "UPI", "net_amount_debit": amount,
        }


def payu(fake=None, env="test") -> PayUCheckout:
    """Gives PayU's checkout talking to a fake PayU."""
    return PayUCheckout(KEY, SALT, env, fake)


def sealed(sent: dict, status="success", salt=SALT, **changes) -> dict:
    """Takes the fields our page sent to PayU. Gives PayU's answer to
    /payu/back, sealed as docs.payu.in describes it."""
    answer = {
        "mihpayid": "403993715537565049", "mode": "UPI", "status": status,
        "unmappedstatus": "captured" if status == "success" else "failed",
        "key": sent["key"], "txnid": sent["txnid"],
        "amount": sent["amount"], "productinfo": sent["productinfo"],
        "firstname": sent["firstname"], "email": sent["email"],
        "phone": sent["phone"], "udf1": "", "udf2": "", "udf3": "",
        "udf4": "", "udf5": "", "error": "E000",
    }
    answer.update(changes)
    answer["hash"] = sha512(
        f"{salt}|{answer['status']}||||||{answer['udf5']}|{answer['udf4']}|"
        f"{answer['udf3']}|{answer['udf2']}|{answer['udf1']}|"
        f"{answer['email']}|{answer['firstname']}|{answer['productinfo']}|"
        f"{answer['amount']}|{answer['txnid']}|{answer['key']}"
    )
    return answer


@pytest.fixture
def fake():
    """Gives a fake PayU."""
    return FakePayU()


@pytest.fixture
def payu_shop(database, fake):
    """Gives the website with PayU and a fake PayU."""
    return LinkShop(database, payu(fake), "payu")


def start_payment(shop) -> tuple[str, str]:
    """Orders a report and presses Pay. Gives the order page and the
    address of our page before PayU."""
    order = shop.order()
    shop.answer(order)
    response = shop.client.post(f"{order}/pay")
    assert response.status_code == 303
    return order, response.location


def test_the_step_names_the_seller_that_payu_shows(payu_shop, monkeypatch):
    """PayU prints the name of the account, which may not be the site's. A
    buyer who is told before does not turn back at a strange name."""
    monkeypatch.delenv("PAYU_SHOWN_NAME", raising=False)
    order, step = start_payment(payu_shop)
    assert "shows the seller as" not in payu_shop.page(step)
    monkeypatch.setenv("PAYU_SHOWN_NAME", "  Payhip ")
    page = " ".join(payu_shop.page(step).split())
    assert "PayU's page shows the seller as “Payhip”." in page
    assert "the payment is for this order at Unnay Astro." in page
    # The same line when the form comes back with a mistake.
    again = payu_shop.client.post(
        step, data={"email": "nobody", "phone": "1"}
    )
    assert again.status_code == 400
    assert "shows the seller as “Payhip”" in again.get_data(as_text=True)
    # Only a plain, short name is shown.
    for wrong in ("<b>Payhip</b>", "x" * 41, "Pay|hip", "-", ""):
        monkeypatch.setenv("PAYU_SHOWN_NAME", wrong)
        assert "shows the seller as" not in payu_shop.page(step)
    monkeypatch.setenv("PAYU_SHOWN_NAME", "M & D's Shop-2")
    assert "“M &amp; D&#39;s Shop-2”" in payu_shop.page(step)


def test_the_order_page_names_the_ways_to_pay(payu_shop):
    page = payu_shop.page(payu_shop.order())
    assert "Pay with UPI, a card or net banking." in page
    assert "can be written in a few seconds" in page


@pytest.mark.parametrize("product, words", [
    ("spouse", ("cannot deliver your report", "it has a fault")),
    ("bundle", ("cannot deliver your reports", "one of them has a fault")),
])
def test_the_money_back_promise_stands_beside_the_button(
        payu_shop, product, words):
    """And the refund policy says the same, so nothing is promised here that
    the owner did not agree to."""
    page = payu_shop.page(payu_shop.order(product))
    promise = page.split('id="money-back"')[1].split("</ul>")[0]
    for line in (*words, "within 7 days", "the extra payment"):
        assert line in promise
    policy = payu_shop.page("/refund-policy")
    for line in ("full refund if", "we could not deliver your report",
                 "cannot put it right within 7 days",
                 "paid more than once for the same order"):
        assert line in policy


def form_for_payu(shop, step, email=EMAIL, phone=PHONE) -> dict:
    """Sends the email and phone on our page. Gives the fields of the form
    that goes to PayU."""
    response = shop.client.post(step, data={"email": email, "phone": phone})
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert 'action="https://test.payu.in/_payment"' in page
    return {name: unescape(value)
            for name, value in HIDDEN_FIELD.findall(page)}


def come_back(shop, answer: dict, browser=None) -> str:
    """PayU posts its answer to /payu/back from its own site, so the browser
    sends none of our Lax cookies (a client without cookies stands in). The
    browser then follows to /payu/back/<txnid> with its cookies. Gives where
    that leads: the order page for the buyer's browser."""
    back = FlaskClient(shop.app).post("/payu/back", data=answer)
    assert back.status_code == 303
    assert back.location == f"/payu/back/{answer['txnid']}"
    return (browser or shop.client).get(back.location).location


# --- The hashes, as docs.payu.in gives them ----------------------------------

def test_the_request_hash_text_is_the_one_in_the_docs():
    # "Example Values" of
    # docs.payu.in/docs/payu-hosted-checkout-build-integration
    fields = {
        "key": "YOUR_KEY", "txnid": "txn_123456", "amount": "10.00",
        "productinfo": "TestProduct", "firstname": "Test",
        "email": "test@example.com",
    }
    assert payment_hash_text(fields, "salt_value") == (
        "YOUR_KEY|txn_123456|10.00|TestProduct|Test|test@example.com"
        "|||||||||||salt_value"
    )


def test_unused_udfs_keep_their_place_in_the_hash():
    # The table "UDF fields sent" of the same page.
    names = ("key", "txnid", "amount", "productinfo", "firstname", "email")
    fields = {name: name for name in names}
    assert payment_hash_text(fields | {"udf2": "udf2", "udf4": "udf4"},
                             "SALT") == (
        "key|txnid|amount|productinfo|firstname|email||udf2||udf4|||||||SALT"
    )
    every = fields | {f"udf{n}": f"udf{n}" for n in range(1, 6)}
    assert payment_hash_text(every, "SALT") == (
        "key|txnid|amount|productinfo|firstname|email|udf1|udf2|udf3|udf4|"
        "udf5||||||SALT"
    )


def test_the_answer_hash_text_is_the_one_in_the_docs():
    names = ("status", "udf1", "udf2", "udf3", "udf4", "udf5", "email",
             "firstname", "productinfo", "amount", "txnid", "key")
    fields = {name: name for name in names}
    assert answer_hash_text(fields, "SALT") == (
        "SALT|status||||||udf5|udf4|udf3|udf2|udf1|email|firstname|"
        "productinfo|amount|txnid|key"
    )
    charged = fields | {"additional_charges": "additional_charges"}
    assert answer_hash_text(charged, "SALT") == (
        "additional_charges|SALT|status||||||udf5|udf4|udf3|udf2|udf1|email|"
        "firstname|productinfo|amount|txnid|key"
    )
    # The older name of the same field.
    older = fields | {"additionalCharges": "additional_charges"}
    assert answer_hash_text(older, "SALT") == answer_hash_text(charged, "SALT")


def test_the_form_holds_the_sha512_of_the_request(fake):
    fields = payu(fake).form_fields(
        "VA-7K3M-9QX2-ABCDEFGHJKMN", 49900, "Spouse Timing Report", "Asha",
        EMAIL, PHONE_DIGITS, "https://vama.example/payu/back",
    )
    assert fields["hash"] == sha512(
        f"{KEY}|VA-7K3M-9QX2-ABCDEFGHJKMN|499.00|Spouse Timing Report|Asha|"
        f"{EMAIL}|||||||||||{SALT}"
    )
    assert fields["phone"] == PHONE_DIGITS
    assert fields["surl"] == fields["furl"] == "https://vama.example/payu/back"
    assert SALT not in json.dumps(fields)


def test_a_pipe_never_reaches_the_hash(fake):
    with pytest.raises(ValueError):
        payu(fake).form_fields("T1", 100, "x", "", "a|b@example.com",
                               PHONE_DIGITS, "https://x/payu/back")


# --- Fields for PayU ---------------------------------------------------------

def test_txnids_are_new_short_and_linked_to_the_order():
    made = {new_txnid("VA-7K3M-9QX2") for _ in range(200)}
    assert len(made) == 200
    for txnid in made:
        assert len(txnid) == 25
        assert re.fullmatch(r"VA-7K3M-9QX2-[2-9A-HJKMNP-TV-Z]{12}", txnid)
    assert len(new_txnid("X" * 40)) == 25
    assert len(new_txnid("")) == 12


def test_start_gives_our_own_page_and_calls_nobody(fake):
    checkout = payu(fake).start(
        "VA-7K3M-9QX2", 49900, "Spouse", "https://vama.example/order/t/return"
    )
    assert checkout.url == f"/payu/pay/{checkout.payment_id}"
    assert checkout.payment_id.startswith("VA-7K3M-9QX2-")
    assert fake.requests == []


@pytest.mark.parametrize("paise, text", [
    (49900, "499.00"), (100, "1.00"), (14950, "149.50"), (5, "0.05"),
])
def test_amounts_as_payu_writes_them(paise, text):
    assert rupees_text(paise) == text
    assert paise_from(text) == paise


@pytest.mark.parametrize("value, paise", [
    ("499", 49900), ("499.5", 49950), (2.0, 200), (499, 49900),
])
def test_amounts_from_payu(value, paise):
    assert paise_from(value) == paise


@pytest.mark.parametrize("value", [
    None, "", "-1.00", "1.001", "abc", "1e3", True, [], "1,000.00",
])
def test_odd_amounts_are_errors(value):
    with pytest.raises(PaymentError):
        paise_from(value)


@pytest.mark.parametrize("name, expected", [
    ("Asha", "Asha"), ("", "Guest"), ("José Dsouza", "Jose Dsouza"),
    ("D'Souza", "D Souza"), ("Śrī Rāma", "Sri Rama"), ("...", "Guest"),
    ("Venkata Lakshmi Narasimha", "Venkata Lakshmi Nara"),
])
def test_the_first_name_for_payu(name, expected):
    assert first_name(name) == expected


@pytest.mark.parametrize("description, expected", [
    ("Gift: Spouse Timing Report", "Gift Spouse Timing Report"),
    ("All 12 Reports", "All 12 Reports"), ("a|b", "a b"),
    ("|", f"{SITE_NAME} report"),
])
def test_the_product_info_for_payu(description, expected):
    assert product_info(description) == expected
    assert len(product_info("x" * 300)) == 100


@pytest.mark.parametrize("typed, expected", [
    ("9876543210", "9876543210"), ("98765 43210", "9876543210"),
    ("+91 98765-43210", "9876543210"), ("919876543210", "9876543210"),
    ("09876543210", "9876543210"), ("(987) 654 3210", "9876543210"),
    ("12345", ""), ("5876543210", ""), ("98765432101", ""), ("", ""),
    ("९८७६५४३२१०", "9876543210"), ("98765abcde", ""), ("+1 415 555 0100", ""),
])
def test_phone_numbers(typed, expected):
    assert read_phone(typed) == expected


# --- Asking PayU about a payment ---------------------------------------------

def test_the_verify_payment_request(fake):
    payu(fake).fetch("VA-7K3M-9QX2-ABCDEFGHJKMN")
    [sent] = fake.requests
    assert sent["method"] == "POST" and sent["url"] == TEST_VERIFY
    assert sent["headers"]["Content-Type"] == (
        "application/x-www-form-urlencoded"
    )
    assert sent["body"] == {
        "key": KEY, "command": "verify_payment",
        "var1": "VA-7K3M-9QX2-ABCDEFGHJKMN",
        "hash": sha512(
            f"{KEY}|verify_payment|VA-7K3M-9QX2-ABCDEFGHJKMN|{SALT}"
        ),
    }


def test_live_payments_use_payus_live_hosts(fake):
    live = payu(fake, env="live")
    live.fetch("T1")
    assert fake.requests[0]["url"] == LIVE_VERIFY
    assert live.payment_url == "https://secure.payu.in/_payment"
    assert live.checkout_origin == "https://secure.payu.in"
    assert live.redirect_origins == ("https://api.payu.in",)
    assert not live.uses_test_host and not live.is_test
    test = payu(fake)
    assert test.payment_url == "https://test.payu.in/_payment"
    assert test.uses_test_host
    with pytest.raises(ValueError):
        payu(fake, env="sandbox")


@pytest.mark.parametrize("status, unmapped, expected", [
    ("success", "captured", "paid"),
    ("success", "auth", "open"),
    ("failure", "failed", "failed"),
    ("failure", "userCancelled", "failed"),
    ("failure", "bounced", "failed"),
    ("failure", "dropped", "failed"),
    ("pending", "pending", "open"),
    ("Pending", "pending", "open"),
    ("initiated", "initiated", "open"),
    ("in progress", "in progress", "open"),
])
def test_payus_states(fake, status, unmapped, expected):
    fake.settle("T1", "499.00", status, unmapped)
    payment = payu(fake).fetch("T1")
    assert payment.status == expected
    assert payment.amount == 49900
    # PayU has seen this txnid, so it must never be sent again.
    if expected == "open":
        assert not payment.reusable


def test_a_txnid_that_never_reached_payu_is_open(fake):
    payment = payu(fake).fetch("T1")
    assert (payment.status, payment.amount) == ("open", 0)
    assert payment.reusable


@pytest.mark.parametrize("charged", ["304.90", "289.00"])
def test_amt_decides_and_another_charged_amount_is_logged(
    fake, caplog, charged
):
    # A convenience fee or a PayU offer: docs.payu.in/reference/
    # verify_payment_api shows amt and transaction_amount apart.
    fake.settle("T1", "499.00")
    fake.payments["T1"]["transaction_amount"] = charged
    payment = payu(fake).fetch("T1")
    assert (payment.status, payment.amount) == ("paid", 49900)
    assert f"amt is 499.00 but transaction_amount is {charged}" in caplog.text
    assert SALT not in caplog.text and KEY not in caplog.text


def test_the_same_amounts_log_nothing(fake, caplog):
    fake.settle("T1", "499.00")
    assert payu(fake).fetch("T1").status == "paid"
    assert "transaction_amount" not in caplog.text


@pytest.mark.parametrize("answer", [
    (500, b"Server error"),
    (200, b"not json"),
    (200, b"[1, 2]"),
    (200, {"status": 0, "msg": "Invalid Hash."}),
    (200, {"status": 1, "transaction_details": []}),
    (200, {"status": 1, "transaction_details": {"OTHER": {
        "status": "success", "txnid": "OTHER", "amt": "499.00"}}}),
    (200, {"status": 1, "transaction_details": {"T1": {
        "status": "success", "txnid": "OTHER", "amt": "499.00",
        "unmappedstatus": "captured"}}}),
    (200, {"status": 1, "transaction_details": {"T1": {
        "txnid": "T1", "amt": "499.00"}}}),
    (200, {"status": 1, "transaction_details": {"T1": {
        "status": "success", "txnid": "T1", "amt": "lots",
        "unmappedstatus": "captured"}}}),
])
def test_odd_answers_are_errors(fake, answer):
    fake.queued.append(answer)
    with pytest.raises(PaymentError):
        payu(fake).fetch("T1")


@pytest.mark.parametrize("charged", ["", "lots", "1,299.00"])
def test_an_unreadable_note_does_not_hold_up_a_paid_order(
    fake, caplog, charged
):
    fake.settle("T1", "499.00")
    fake.payments["T1"]["transaction_amount"] = charged
    payment = payu(fake).fetch("T1")
    assert (payment.status, payment.amount) == ("paid", 49900)
    assert "transaction_amount could not be read" in caplog.text


@pytest.mark.parametrize("amt", ["", None, "lots"])
@pytest.mark.parametrize("status, result", [
    ("failure", "failed"), ("pending", "open"),
])
def test_an_unpaid_try_without_amount_does_not_lock_the_order(
    fake, amt, status, result
):
    fake.settle("T1", amt, status=status, unmapped="dropped")
    payment = payu(fake).fetch("T1")
    assert payment.status == result
    assert result == "failed" or not payment.reusable


@pytest.mark.parametrize("payment_id", ["", "plink_x", "T 1", "T/1", "x" * 26])
def test_only_txnids_are_asked_about(fake, payment_id):
    with pytest.raises(PaymentError):
        payu(fake).fetch(payment_id)
    assert fake.requests == []


def test_requests_go_through_send_https_with_its_30_seconds():
    # send_https is tested in test_payment_links.py: 30 seconds at most, and
    # PaymentError when nothing answers.
    assert PayUCheckout(KEY, SALT, "live")._send is send_https


def test_the_key_and_salt_are_never_in_messages_or_the_log(fake, caplog):
    checkout = payu(fake)
    assert SALT not in repr(checkout) and KEY not in repr(checkout)
    fake.queued.append((401, b"Unauthorized " + SALT.encode()))
    with pytest.raises(PaymentError) as error:
        checkout.fetch("T1")
    assert SALT not in str(error.value) and KEY not in str(error.value)
    assert SALT not in caplog.text


# --- PayU's answers ----------------------------------------------------------

def form_sent(**changes) -> dict:
    """Gives fields as our page sends them to PayU."""
    fields = {
        "key": KEY, "txnid": "VA-7K3M-9QX2-ABCDEFGHJKMN", "amount": "499.00",
        "productinfo": "Spouse Timing Report", "firstname": "Guest",
        "email": EMAIL, "phone": PHONE_DIGITS,
    }
    return fields | changes


def test_a_sealed_answer_gives_its_txnid(fake):
    checkout = payu(fake)
    answer = sealed(form_sent())
    assert checkout.read_answer(answer) == "VA-7K3M-9QX2-ABCDEFGHJKMN"
    answer["hash"] = answer["hash"].upper()
    assert checkout.read_answer(answer) == "VA-7K3M-9QX2-ABCDEFGHJKMN"


def test_an_answer_with_added_charges_is_sealed_with_them(fake):
    answer = sealed(form_sent())
    answer["additional_charges"] = "5.90"
    answer["hash"] = sha512("5.90|" + answer_hash_text(
        {**answer, "additional_charges": ""}, SALT
    ))
    assert payu(fake).read_answer(answer) == answer["txnid"]


@pytest.mark.parametrize("change", [
    lambda answer: answer.update(hash="0" * 128),
    lambda answer: answer.update(hash=""),
    lambda answer: answer.pop("hash"),
    lambda answer: answer.update(hash="ü" * 128),
    lambda answer: answer.update(amount="1.00"),
    lambda answer: answer.update(status="failure"),
    lambda answer: answer.update(txnid="VA-7K3M-9QX2-OTHERTXNIDXX"),
    lambda answer: answer.update(key="otherKey"),
    lambda answer: answer.update(sealed(form_sent(), salt=OTHER_SALT)),
    lambda answer: answer.update(sealed(form_sent(txnid="bad id"))),
])
def test_unsealed_or_odd_answers_give_nothing(fake, change):
    answer = sealed(form_sent())
    change(answer)
    assert payu(fake).read_answer(answer) is None


def test_a_webhook_is_read_like_an_answer(payu_shop):
    answer = sealed(form_sent())
    with payu_shop.app.test_request_context(
        "/payment-notice", method="POST", data=answer,
    ):
        assert payu_shop.payments.read_notice(request) == answer["txnid"]


# --- Buying with PayU --------------------------------------------------------

def test_buying_with_payu(payu_shop, fake):
    order, step = start_payment(payu_shop)
    txnid = step.rsplit("/", 1)[1]
    assert step == f"/payu/pay/{txnid}"
    assert txnid.startswith(payu_shop.saved(order).code + "-")
    # Our page asks for the email and phone, and says why.
    page = payu_shop.page(step)
    assert ("PayU needs an email and a phone number for the payment and its "
            "receipt") in page
    assert 'name="email"' in page and 'name="phone"' in page
    assert "Continue to PayU" in page and "₹499" in page
    # It never leads to the order page, whose address is its key.
    token = order.rsplit("/", 1)[1]
    assert token not in page

    sent = form_for_payu(payu_shop, step)
    amount = payu_shop.saved(order).amount
    assert sent["txnid"] == txnid and sent["key"] == KEY
    assert sent["amount"] == rupees_text(amount) == "499.00"
    assert sent["email"] == EMAIL and sent["phone"] == PHONE_DIGITS
    assert sent["firstname"] == "Guest"
    assert sent["surl"] == sent["furl"] == "http://localhost/payu/back"
    assert sent["hash"] == sha512(payment_hash_text(sent, SALT))
    assert token not in json.dumps(sent)
    # Back before paying: still open.
    assert "The payment is not complete yet" in payu_shop.page(order)

    fake.settle(txnid, "499.00")
    assert come_back(payu_shop, sealed(sent)) == order
    assert "Payment received" in payu_shop.page(order)
    assert payu_shop.saved(order).paid
    # PayU's Verify Payment API decided, not the browser.
    assert fake.requests[-1]["body"]["var1"] == txnid


def test_the_name_for_the_report_goes_to_payu(payu_shop):
    order = payu_shop.order()
    payu_shop.answer(order)
    step = payu_shop.client.post(
        f"{order}/pay", data={"name": "Asha Rani"}
    ).location
    assert form_for_payu(payu_shop, step)["firstname"] == "Asha Rani"


def test_the_email_and_phone_are_never_stored(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    fake.settle(sent["txnid"], sent["amount"])
    FlaskClient(payu_shop.app).post("/payu/back", data=sealed(sent))
    assert "Payment received" in payu_shop.page(order)
    # closing(), because Windows cannot delete a database that is open.
    with closing(sqlite3.connect(payu_shop.database)) as db:
        everything = "\n".join(db.iterdump())
    for typed in (EMAIL, PHONE_DIGITS, PHONE):
        assert typed not in everything


@pytest.mark.parametrize("email, phone, errors", [
    ("not an address", PHONE, ["Please enter one email address"]),
    (EMAIL, "12345", ["10-digit mobile number"]),
    ("", "", ["Please enter one email address", "10-digit mobile number"]),
    ("a" * 45 + "@example.com", PHONE, ["Please enter one email address"]),
])
def test_wrong_email_or_phone_asks_again(payu_shop, email, phone, errors):
    _, step = start_payment(payu_shop)
    response = payu_shop.client.post(
        step, data={"email": email, "phone": phone}
    )
    assert response.status_code == 400
    page = response.get_data(as_text=True)
    for error in errors:
        assert error in page
    assert "_payment" not in page and 'name="hash"' not in page


def test_the_form_to_payu_works_without_javascript(payu_shop):
    _, step = start_payment(payu_shop)
    response = payu_shop.client.post(
        step, data={"email": EMAIL, "phone": PHONE}
    )
    page = response.get_data(as_text=True)
    form = page[page.index('<form id="payu-form"'):]
    form = form[:form.index("</form>")]
    assert 'method="post"' in form and "<button" in form
    # The scripts are our own files: payu.js just presses the button sooner,
    # motion.js keeps the Pause switch that every page has, and phone.js folds
    # the menus of the footer on a phone.
    # Static files carry a version mark (?v=...) so that they can be kept.
    assert sorted(re.findall(r"<script[^>]*>", page)) == sorted(re.findall(
        r'<script src="/static/(?:payu|motion|phone)\.js(?:\?v=[0-9a-f]+)?" defer>',
        page,
    ))
    assert len(re.findall(r"<script[^>]*>", page)) == 3
    assert "/static/payu.js" in page
    assert "onload" not in page and "style=" not in page
    script = payu_shop.client.get("/static/payu.js").get_data(as_text=True)
    assert "submit()" in script


def test_the_browser_may_go_to_payu_only(payu_shop):
    policy = payu_shop.client.get("/").headers["Content-Security-Policy"]
    assert ("form-action 'self' https://test.payu.in https://apitest.payu.in;"
            in policy)
    assert "script-src 'self';" in policy
    assert "secure.payu.in" not in policy


def test_a_forged_answer_changes_nothing(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    forged = sealed(sent, salt=OTHER_SALT)
    response = FlaskClient(payu_shop.app).post("/payu/back", data=forged)
    assert response.status_code == 400
    page = response.get_data(as_text=True)
    assert "could not be checked" in page
    assert order.rsplit("/", 1)[1] not in page and not response.location
    assert not payu_shop.saved(order).paid


def stranger_with_form_token(shop) -> tuple[FlaskClient, str]:
    """Gives another browser that holds a proper form token of its own, and
    the token."""
    stranger = FlaskClient(shop.app)
    stranger.get("/")
    return stranger, stranger.get_cookie(CSRF_COOKIE).value


def test_the_pass_cookie_after_pay(payu_shop):
    order = payu_shop.order()
    payu_shop.answer(order)
    response = payu_shop.client.post(f"{order}/pay")
    txnid = response.location.rsplit("/", 1)[1]
    [cookie] = [line for line in response.headers.getlist("Set-Cookie")
                if line.startswith("vama_payu_")]
    assert cookie.startswith(f"vama_payu_{txnid}=")
    for part in ("HttpOnly", "SameSite=Lax", "Path=/payu", "Max-Age=10800"):
        assert part in cookie
    # A seal made with the order's key, not the key itself.
    token = order.rsplit("/", 1)[1]
    assert token not in cookie
    assert payu_shop.client.get_cookie(
        f"vama_payu_{txnid}", path="/payu"
    ).value == pass_value(token, txnid)


def test_a_txnid_alone_gives_no_form_for_payu(payu_shop):
    # From the review: someone who knows only the txnid (seen by PayU, in
    # its receipts and in the browser's history) opens our page before
    # PayU. Without the pass, there is no form and no hash.
    _, step = start_payment(payu_shop)
    stranger, form_token = stranger_with_form_token(payu_shop)
    page = stranger.get(step)
    assert page.status_code == 403
    assert "Please press Pay again" in page.get_data(as_text=True)
    sent = stranger.post(step, data={
        "email": "attacker@example.com", "phone": PHONE,
        "csrf_token": form_token,
    })
    assert sent.status_code == 403
    text = sent.get_data(as_text=True)
    assert "_payment" not in text and 'name="hash"' not in text
    # A made-up pass does not count either.
    txnid = step.rsplit("/", 1)[1]
    stranger.set_cookie(f"vama_payu_{txnid}", "0" * 64, path="/payu")
    assert stranger.get(step).status_code == 403


def test_a_sealed_answer_alone_does_not_lead_to_the_order(payu_shop, fake):
    # From the review: an outsider gets a form for PayU, presses Cancel, and
    # PayU sends back a failure sealed with the salt. That seal must not
    # lead to the order page, which shows the birth details.
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    token = order.rsplit("/", 1)[1]
    stranger = FlaskClient(payu_shop.app)
    for status in ("failure", "success"):
        back = stranger.post("/payu/back", data=sealed(sent, status=status))
        assert back.status_code == 303 and token not in back.location
        page = stranger.get(back.location)
        assert page.status_code == 200 and not page.location
        text = page.get_data(as_text=True)
        assert "Back from PayU" in text and token not in text
    # The buyer's own browser goes on to the order page.
    assert come_back(payu_shop, sealed(sent)) == order


def test_a_pass_opens_only_its_own_txnid(payu_shop):
    first, first_step = start_payment(payu_shop)
    _, second_step = start_payment(payu_shop)
    # Two orders in one browser: both passes work, side by side.
    form_for_payu(payu_shop, first_step)
    form_for_payu(payu_shop, second_step)
    # Another browser with the first order's pass cannot open the second.
    stranger = FlaskClient(payu_shop.app)
    first_txnid = first_step.rsplit("/", 1)[1]
    second_txnid = second_step.rsplit("/", 1)[1]
    seal = pass_value(first.rsplit("/", 1)[1], first_txnid)
    stranger.set_cookie(f"vama_payu_{second_txnid}", seal, path="/payu")
    assert stranger.get(second_step).status_code == 403
    stranger.set_cookie(f"vama_payu_{first_txnid}", seal, path="/payu")
    assert stranger.get(first_step).status_code == 200


def test_the_way_back_for_an_unknown_txnid_is_not_found(payu_shop):
    response = payu_shop.client.get("/payu/back/VA-2222-2222-ABCDEFGHJKMN")
    assert response.status_code == 404


def test_a_sealed_success_is_not_believed_without_payu(payu_shop, fake):
    # Even a properly sealed "success" only leads to the order page, which
    # asks PayU. PayU knows nothing of it, so nothing is paid.
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    assert come_back(payu_shop, sealed(sent)) == order
    assert not payu_shop.saved(order).paid
    assert "The payment is not complete yet" in payu_shop.page(order)


def test_a_failed_payment_gets_a_new_txnid(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    fake.settle(sent["txnid"], "499.00", "failure", "userCancelled")
    assert come_back(payu_shop, sealed(sent, status="failure")) == order
    assert "The payment did not go through" in payu_shop.page(order)
    again = payu_shop.client.post(f"{order}/pay").location
    assert again != step and again.startswith("/payu/pay/")


def test_a_txnid_that_never_reached_payu_is_used_again(payu_shop, fake):
    order, step = start_payment(payu_shop)
    # The buyer went back before sending the form: PayU says "Not Found",
    # so the txnid has never been tried and may still be sent.
    assert payu_shop.client.post(f"{order}/pay").location == step
    assert form_for_payu(payu_shop, step)["txnid"] == step.rsplit("/", 1)[1]


@pytest.mark.parametrize("status, unmapped", [
    ("pending", "pending"), ("pending", "initiated"),
    ("initiated", "initiated"), ("in progress", "in progress"),
    ("success", "auth"),
])
def test_an_unfinished_payment_gets_a_new_txnid(
    payu_shop, fake, status, unmapped
):
    # PayU refuses a txnid that was tried before ("Duplicate Transaction
    # ID", docs.payu.in/docs/error-handling), so the old one cannot be sent
    # again while PayU has not finished it.
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    fake.settle(sent["txnid"], "499.00", status, unmapped)
    assert "The payment is not complete yet" in payu_shop.page(order)
    again = payu_shop.client.post(f"{order}/pay").location
    assert again != step and again.startswith("/payu/pay/")
    assert form_for_payu(payu_shop, again)["txnid"] != sent["txnid"]
    # The first attempt may still finish, and then it pays the order.
    fake.settle(sent["txnid"], "499.00")
    assert "Payment received" in payu_shop.page(order)


def test_two_finished_attempts_are_logged_for_a_refund(
    payu_shop, fake, caplog
):
    order, step = start_payment(payu_shop)
    first = form_for_payu(payu_shop, step)
    fake.settle(first["txnid"], "499.00", "pending", "pending")
    second = form_for_payu(
        payu_shop, payu_shop.client.post(f"{order}/pay").location
    )
    fake.settle(first["txnid"], "499.00")
    fake.settle(second["txnid"], "499.00")
    assert "Payment received" in payu_shop.page(order)
    assert "was paid 2 times. Refund all but one" in caplog.text


def test_a_tampered_amount_does_not_pay(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    # Someone changed the amount in the form, and PayU took 1 rupee.
    fake.settle(sent["txnid"], "1.00")
    assert come_back(payu_shop, sealed(sent, amount="1.00")) == order
    response = payu_shop.client.get(order)
    assert response.status_code == 503
    assert not payu_shop.saved(order).paid


def test_a_convenience_fee_or_offer_does_not_hold_up_a_paid_order(
    payu_shop, fake, caplog
):
    # PayU may charge more (a convenience fee) or less (an offer) than our
    # request. amt is the amount of our request and decides; the other
    # amount is only written to the log for the owner.
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    fake.settle(sent["txnid"], "499.00")
    fake.payments[sent["txnid"]]["transaction_amount"] = "304.90"
    assert "Payment received" in payu_shop.page(order)
    assert payu_shop.saved(order).paid
    assert ("amt is 499.00 but transaction_amount is 304.90" in caplog.text)
    assert "Turn both off in the PayU Dashboard" in caplog.text


def test_a_replayed_answer_cannot_pay_another_order(payu_shop, fake):
    first, first_step = start_payment(payu_shop)
    paid = form_for_payu(payu_shop, first_step)
    fake.settle(paid["txnid"], "499.00")
    assert come_back(payu_shop, sealed(paid)) == first
    assert "Payment received" in payu_shop.page(first)

    second, _ = start_payment(payu_shop)
    # The same answer again only leads to the order it belongs to.
    assert come_back(payu_shop, sealed(paid)) == first
    assert not payu_shop.saved(second).paid
    assert "Payment received" not in payu_shop.page(second)
    # And the first order is counted as paid once.
    counted = CountStore(payu_shop.database).since(india_day(payu_shop.now))
    assert sum(row.count for row in counted
               if row.event == PAYMENT_DONE) == 1


def test_an_answer_about_an_unknown_txnid_is_not_found(payu_shop):
    answer = sealed(form_sent(txnid="VA-2222-2222-ABCDEFGHJKMN"))
    response = FlaskClient(payu_shop.app).post("/payu/back", data=answer)
    assert response.status_code == 404


def test_when_payu_does_not_answer_nothing_is_paid(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)

    def down(method, url, headers, body):
        """PayU's Verify Payment API cannot be reached."""
        raise PaymentError("The payment company could not be reached")

    payu_shop.payments._send = down
    assert come_back(payu_shop, sealed(sent)) == order
    response = payu_shop.client.get(order)
    assert response.status_code == 503
    assert "We could not check your payment" in response.get_data(as_text=True)
    assert not payu_shop.saved(order).paid
    # Once PayU answers again, the payment is found.
    payu_shop.payments._send = fake
    fake.settle(sent["txnid"], "499.00")
    assert "Payment received" in payu_shop.page(order)


def test_the_page_before_payu_for_unknown_or_paid_orders(payu_shop, fake):
    assert payu_shop.client.get("/payu/pay/VA-2222-2222-XXXX").status_code == (
        404
    )
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    fake.settle(sent["txnid"], "499.00")
    assert "Payment received" in payu_shop.page(order)
    # The buyer's own browser goes to the order page, nobody else does.
    assert payu_shop.client.get(step).location == order
    assert FlaskClient(payu_shop.app).get(step).status_code == 403


def test_the_page_before_payu_needs_the_form_token(payu_shop):
    _, step = start_payment(payu_shop)
    response = FlaskClient(payu_shop.app).post(
        step, data={"email": EMAIL, "phone": PHONE}
    )
    assert response.status_code == 400
    assert "_payment" not in response.get_data(as_text=True)


def test_the_webhook_pays_an_order(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    fake.settle(sent["txnid"], "499.00")
    plain = FlaskClient(payu_shop.app)
    forged = plain.post("/payment-notice",
                        data=sealed(sent, salt=OTHER_SALT))
    assert forged.status_code == 200
    assert not payu_shop.saved(order).paid
    # PayU wants 200, or it sends the webhook again.
    response = plain.post("/payment-notice", data=sealed(sent))
    assert response.status_code == 200
    assert payu_shop.saved(order).paid


def test_a_webhook_that_cannot_be_checked_comes_again(payu_shop, fake):
    _, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    fake.queued.append((502, b"Bad gateway"))
    response = FlaskClient(payu_shop.app).post(
        "/payment-notice", data=sealed(sent)
    )
    assert response.status_code == 503


def test_a_bundle_is_paid_with_payu_too(payu_shop, fake):
    kundli = payu_shop.kundli().rsplit("/", 1)[1]
    response = payu_shop.client.post(
        "/order", data={"kundli": kundli, "report": "bundle"}
    )
    order = response.location
    step = payu_shop.client.post(f"{order}/pay").location
    assert step.startswith("/payu/pay/")
    sent = form_for_payu(payu_shop, step)
    assert sent["amount"] == rupees_text(payu_shop.saved(order).amount)


def test_the_privacy_page_says_what_payu_gets(payu_shop):
    page = payu_shop.page("/privacy")
    assert "Payments are handled by PayU" in page
    assert "email address and a mobile number" in page
    assert "do not store them" in page
    assert "a code made from your order for 3 hours" in page


# --- Settings ----------------------------------------------------------------

def payu_settings(monkeypatch, **values):
    """Sets PAYMENT_MODE=payu and the given PAYU_ settings."""
    monkeypatch.setenv("PAYMENT_MODE", "payu")
    monkeypatch.setenv("VAMA_CONTACT", CONTACT)
    for name, value in values.items():
        monkeypatch.setenv(f"PAYU_{name.upper()}", value)


def test_payu_mode_from_the_settings(monkeypatch, database):
    payu_settings(monkeypatch, key=KEY, salt=SALT, env="test")
    app = create_app({"ORDERS_DB": database})
    payments = app.config["PAYMENTS"]
    assert isinstance(payments, PayUCheckout)
    assert payments.uses_test_host and not payments.is_test


@pytest.mark.parametrize("given, missing", [
    ({}, "PAYU_KEY, PAYU_SALT, PAYU_ENV"),
    ({"key": KEY, "salt": SALT}, "PAYU_ENV"),
    ({"key": KEY, "env": "live"}, "PAYU_SALT"),
    ({"key": " ", "salt": SALT, "env": "live"}, "PAYU_KEY"),
])
def test_payu_mode_needs_all_three_settings(
    monkeypatch, database, given, missing
):
    payu_settings(monkeypatch, **given)
    with pytest.raises(RuntimeError) as error:
        create_app({"ORDERS_DB": database})
    message = str(error.value)
    assert f"needs {missing}." in message and "README.md" in message
    assert SALT not in message and KEY not in message


@pytest.mark.parametrize("given, words", [
    ({"key": "key with spaces"}, "PAYU_KEY"),
    ({"key": "k|y12"}, "PAYU_KEY"),
    ({"salt": "short"}, "PAYU_SALT"),
    ({"salt": "salt with|pipe1234"}, "PAYU_SALT"),
    ({"env": "sandbox"}, "PAYU_ENV must be test or live"),
])
def test_payu_settings_must_look_right(monkeypatch, database, given, words):
    payu_settings(monkeypatch, **({"key": KEY, "salt": SALT, "env": "live"}
                                  | given))
    with pytest.raises(RuntimeError, match=words) as error:
        create_app({"ORDERS_DB": database})
    assert SALT not in str(error.value)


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


def test_a_public_site_refuses_payus_test_system(monkeypatch, public):
    payu_settings(monkeypatch, key=KEY, salt=SALT, env="test")
    with pytest.raises(RuntimeError, match="PAYU_ENV=test") as error:
        public()
    assert SALT not in str(error.value)
    monkeypatch.setenv("PAYU_ENV", "live")
    app = public()
    assert isinstance(app.config["PAYMENTS"], PayUCheckout)
    policy = app.test_client().get("/").headers["Content-Security-Policy"]
    assert ("form-action 'self' https://secure.payu.in https://api.payu.in;"
            in policy)


def test_a_public_site_with_payu_needs_its_address(monkeypatch, public):
    payu_settings(monkeypatch, key=KEY, salt=SALT, env="live")
    monkeypatch.delenv("SITE_URL")
    with pytest.raises(RuntimeError, match="needs SITE_URL"):
        public()


def test_a_public_site_sends_payu_answers_to_its_own_address(
    monkeypatch, public, fake
):
    app = public(PAYMENTS=payu(fake, env="live"), PAYMENT_MODE="payu",
                 CONTACT=CONTACT)
    client = app.test_client()
    # The address in the request is the test client's, not SITE_URL.
    here = "https://localhost"
    kundli = client.post("/kundli", data={**BIRTH}, base_url=here).location
    token = kundli.rsplit("/", 1)[1]
    order = client.post("/order", data={"kundli": token, "report": "love"},
                        base_url=here).location
    paying = client.post(f"{order}/pay", base_url=here)
    step = paying.location
    # The pass is Secure on a public site.
    [cookie] = [line for line in paying.headers.getlist("Set-Cookie")
                if line.startswith("vama_payu_")]
    assert "Secure" in cookie
    page = client.post(step, data={"email": EMAIL, "phone": PHONE},
                       base_url=here).get_data(as_text=True)
    fields = dict(HIDDEN_FIELD.findall(page))
    assert fields["surl"] == "https://vama.example/payu/back"
    assert len(fields["surl"]) <= 50  # PayU's limit for surl and furl
    assert 'action="https://secure.payu.in/_payment"' in page


# --- The owner's trial purchases (VAMA_TRIAL_RUPEES) -------------------------

def test_a_trial_amount_is_charged_but_the_real_price_is_shown(database, fake):
    shop = LinkShop(database, PayUCheckout(KEY, SALT, "test", fake,
                                           trial_paise=100), "payu")
    order, step = start_payment(shop)
    page = shop.client.get(step).get_data(as_text=True)
    assert "₹499" in page and "₹1" not in page.replace("₹1,", "")
    sent = form_for_payu(shop, step)
    assert sent["amount"] == "1.00"
    assert sent["hash"] == sha512(payment_hash_text(sent, SALT))
    assert not shop.saved(order).paid
    assert shop.saved(order).amount == 49900

    fake.settle(sent["txnid"], "1.00")
    assert come_back(shop, sealed(sent)) == order
    assert "Payment received" in shop.page(order)
    assert shop.saved(order).paid


def test_without_a_trial_amount_one_rupee_does_not_count(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    fake.settle(sent["txnid"], "1.00")
    come_back(payu_shop, sealed(sent))
    assert not payu_shop.saved(order).paid


def test_the_trial_setting_is_read_in_paise(monkeypatch):
    from vama_web import settings
    monkeypatch.setattr(settings, "environment_name", lambda: "development")
    monkeypatch.setattr(settings, "read_setting",
                        lambda name: {"VAMA_TRIAL_RUPEES": "1"}.get(name, ""))
    assert settings.trial_paise_from_environment() == 100
    monkeypatch.setattr(settings, "read_setting",
                        lambda name: {"VAMA_TRIAL_RUPEES": "0.5"}.get(name, ""))
    with pytest.raises(RuntimeError):
        settings.trial_paise_from_environment()
    monkeypatch.setattr(settings, "read_setting", lambda name: "")
    assert settings.trial_paise_from_environment() is None


@pytest.mark.parametrize("last_day, paise", [
    ("", None), ("2020-01-01", None), ("soon", None), ("2999-01-01", 100),
])
def test_a_forgotten_trial_ends_by_itself_on_a_public_site(
    monkeypatch, public, last_day, paise
):
    """Otherwise every report would be sold for one rupee."""
    payu_settings(monkeypatch, key=KEY, salt=SALT, env="live")
    monkeypatch.setenv("VAMA_TRIAL_RUPEES", "1")
    monkeypatch.setenv("VAMA_TRIAL_UNTIL", last_day)
    payments = public().config["PAYMENTS"]
    assert payments.charged(49900) == (paise or 49900)
