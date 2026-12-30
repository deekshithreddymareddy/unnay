"""Buying a report: order, payment, writing once, private link."""

import re
import threading
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path

import pytest

from vama.reports import EVERY_REPORT, REPORTS, find_report
from vama.reports.base import create_report
from vama.writer import SampleWriter
from vama_web import create_app
from vama_web.buyer_name import NAME_SHAPE
from vama_web.orders import (
    BUILT_IN_LIMIT, MAX_TRIES, TRIES_PAUSE, WRITING_LIMIT, OrderStore,
)
from vama_web.payments import Payment, PaymentError, TestPayments
from vama_web.samples import sample_report_for

BIRTH = {
    "day": "1", "month": "6", "year": "1995", "hour": "2", "minute": "30",
    "ampm": "PM", "place": "1269843",
}
# What some reports need besides the birth details (see vama_web/extras.py).
ANSWERS = {
    "partner": {
        "day": "14", "month": "3", "year": "1993", "hour": "6",
        "minute": "20", "ampm": "PM", "place": "1259229", "buyer_is": "bride",
        "permission": "yes",
    },
    "occasion": {"activity": "vehicle", "place": "1269843"},
    "numbers": {
        "numbers_name": "Asha Rao", "phone": "+91 98765 43210",
        "house": "12-4",
    },
}
FONTS = Path(__file__).resolve().parent.parent / "vama_web/exports/fonts"
# No 0 O 1 I L U.
CODE = r"VA-[2-9A-HJKMNP-TV-Z]{4}-[2-9A-HJKMNP-TV-Z]{4}"
each_report = pytest.mark.parametrize("kind", REPORTS, ids=lambda r: r.id)
# Their facts come too close to the birth date and place, so they always
# keep the standard wording.
NEVER_REWRITTEN = {"places", "numerology"}


class CountingWriter(SampleWriter):
    """The sample text, as if an AI service had written it. Counts calls."""

    name, is_sample = "counting", False

    def __init__(self):
        self.calls = 0

    def write(self, system, brief, note, schema):
        self.calls += 1
        return super().write(system, brief, note, schema)


class ReportMaker:
    """Stands in front of create_report, with failures and delays."""

    def __init__(self):
        self.made = []  # the ids of the finished reports
        self.calls = 0
        self.error = None  # raised for every report, or only for fail_on
        self.fail_on = None
        self.gate = None  # an Event to wait for

    def __call__(self, kind, chart, now, writer, details=None, answers=None):
        """Takes what create_report takes. Gives the report."""
        self.calls += 1
        if self.gate:
            self.gate.wait(10)
        if self.error and self.fail_on in (None, kind.id):
            raise self.error
        report = create_report(kind, chart, now, writer, details, answers)
        self.made.append(kind.id)
        return report


class Shop:
    def __init__(self, database, payments, writer=None):
        self.now = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
        self.payments, self.writer = payments, writer or CountingWriter()
        self.database = database
        self.app = create_app({
            "TESTING": True, "NOW": lambda: self.now, "WRITER": self.writer,
            "PAYMENTS": payments, "ORDERS_DB": database,
            "PAYMENT_MODE": "test",
        })
        self.client = self.app.test_client()

    def kundli(self, **changes) -> str:
        response = self.client.post("/kundli", data=BIRTH | changes)
        assert response.status_code == 303
        return response.location

    def order(self, report="spouse") -> str:
        token = self.kundli().rsplit("/", 1)[1]
        response = self.client.post(
            "/order", data={"kundli": token, "report": report}
        )
        assert response.status_code == 303
        return response.location

    def answer(self, order) -> None:
        """Takes the address of an order. Fills in what its reports need."""
        for need in self.saved(order).open_needs:
            response = self.client.post(
                f"{order}/details/{need}", data=ANSWERS[need]
            )
            assert response.status_code == 303

    def start(self, order) -> str:
        """Gives the payment page. A single report gets its answers first."""
        if self.saved(order).product != "bundle":
            self.answer(order)
        response = self.client.post(f"{order}/pay")
        assert response.status_code == 303
        return response.location

    def paid_order(self, report="spouse") -> str:
        order = self.order(report)
        self.client.post(self.start(order), data={"result": "paid"})
        assert "Payment received" in self.page(order)
        return order

    def page(self, path) -> str:
        return self.client.get(path).get_data(as_text=True)

    def saved(self, path):
        """Takes the address of an order. Gives it from the database."""
        token = path.rsplit("/", 1)[1]
        return OrderStore(self.database).get(token, self.now)


@pytest.fixture
def shop(database):
    return Shop(database, TestPayments())


@pytest.fixture
def maker(monkeypatch):
    """Gives control over how reports are written in this test."""
    maker = ReportMaker()
    monkeypatch.setattr("vama_web.shop.create_report", maker)
    return maker


# --- The normal path -------------------------------------------------------

@each_report
def test_buying_every_report_from_start_to_finish(shop, kind):
    kundli = shop.kundli()
    page = shop.page(kundli)
    card = page.split(f'id="report-{kind.id}"')[1].split("</form>")[0]
    price = f"₹{kind.price // 100}"
    assert kind.title in unescape(card) and f"<strong>{price}</strong>" in card
    fields = dict(re.findall(
        r'<input type="hidden" name="(\w+)" value="([^"]*)">', card
    ))
    # Only the secret token, the report and the form token, no birth details.
    assert fields.pop("csrf_token")
    assert fields == {
        "kundli": kundli.rsplit("/", 1)[1], "report": kind.id,
    }

    order = shop.client.post("/order", data=fields).location
    page = shop.page(order)
    assert kind.title in unescape(page)
    assert "1 June 1995, 2:30 PM" in page
    assert "Hyderabad, Telangana, India" in page
    assert f"Pay {price}" in page and "Test mode" in page
    # The amount of the order is the report's own price.
    assert shop.saved(order).amount == kind.price

    checkout = shop.start(order)
    assert "No money moves" in shop.page(checkout)
    back = shop.client.post(checkout, data={"result": "paid"})
    assert back.location == f"http://localhost{order}/return"
    assert shop.client.get(back.location).location == order

    assert "data-auto" in shop.page(order)
    assert shop.writer.calls == 0
    assert shop.client.post(f"{order}/report").location == order
    page = shop.page(order)
    assert kind.title in unescape(page)
    assert shop.saved(order).report.label in unescape(page)
    assert "From your chart" in page
    assert "Copy link" in page and "Download my report (PDF)" in page
    assert "Sample text" not in page
    # Two reports are never sent to an AI service (see DECISIONS.md).
    assert shop.writer.calls == (0 if kind.id in NEVER_REWRITTEN else 1)


def test_paid_report_in_fixed_wording_is_labelled_honestly(database):
    shop = Shop(database, TestPayments(), SampleWriter())
    assert "nothing is sent to an AI service" in shop.page(shop.order())
    order = shop.paid_order()
    shop.client.post(f"{order}/report")
    page = shop.page(order)
    assert "Most favourable time" in page
    assert "Sample text" not in page
    assert "AI-generated" not in page
    assert "No AI is used when your report is made" in page


def test_report_is_written_once_and_never_changes(shop, maker):
    order = shop.paid_order()
    shop.client.post(f"{order}/report")
    first = shop.saved(order).reports
    shop.now += timedelta(days=400)
    shop.client.post(f"{order}/report")
    assert shop.saved(order).reports == first
    # Not even by a second writer who was slower.
    changed = replace(first[0], title="Something else")
    OrderStore(shop.database).save_report(shop.saved(order), changed)
    assert shop.saved(order).reports == first
    assert maker.calls == 1


def test_reports_survive_a_restart(shop):
    order = shop.paid_order()
    shop.client.post(f"{order}/report")
    again = Shop(shop.database, TestPayments())
    assert "Most favourable time" in again.page(order)


@each_report
def test_every_report_survives_a_failed_payment_and_a_failed_writer(
    shop, maker, kind
):
    order = shop.order(kind.id)
    shop.client.post(shop.start(order), data={"result": "failed"})
    assert "did not go through" in shop.page(order)
    shop.client.post(shop.start(order), data={"result": "paid"})
    assert "Payment received" in shop.page(order)
    maker.error = RuntimeError("bug")
    shop.client.post(f"{order}/report")
    assert "will not be charged again" in shop.page(order)
    maker.error = None
    shop.client.post(f"{order}/report")
    assert "From your chart" in shop.page(order)

def test_the_remedy_of_the_kundli_page_agrees_with_its_point_table(shop):
    """The remedy called Mercury the least strong planet while the answer
    further down called Venus the weakest, with no word on why."""
    page = unescape(shop.page(shop.kundli()))
    assert "<span>Weakest</span><strong>Venus</strong>" in page
    remedies = page.split('<section class="sheet" id="remedies"')[1]
    remedies = remedies.split("</section>")[0]
    assert "Mercury has the least strength: 94% of what" in remedies
    assert (
        'Our point table, shown under "Which is my strongest planet?", goes '
        "mainly by sign and house, and it gives Venus the fewest points."
    ) in remedies



def test_the_line_above_the_report_cards_counts_the_cards(shop):
    """The home page and the kundli page said "12 paid reports" above 13
    cards: the Year Ahead Report is sold apart from All 12 and has a card
    too (30 December 2026). The number is now that of the cards."""
    for page, words in (
        (shop.page("/"), "paid reports from your own birth chart."),
        (shop.page(shop.kundli()), "paid reports from this chart."),
    ):
        cards = len(re.findall(r'<li class="card paid book ', page))
        assert cards == 13 == len({kind.id for kind in EVERY_REPORT})
        assert f'<p class="lead">{cards} {words}' in page


def test_modern_method_is_shown_before_payment(shop):
    page = shop.page(shop.kundli())
    for kind in REPORTS:
        card = page.split(f'id="report-{kind.id}"')[1].split("</form>")[0]
        order = shop.order(kind.id)
        assert ("Modern method" in card) == (kind.id == "love")
        assert ("No classical verse" in shop.page(order)) == (
            kind.id == "love"
        )
    paid = shop.paid_order("love")
    shop.client.post(f"{paid}/report")
    assert "Modern method" in shop.page(paid)


def test_the_buyer_reads_that_nothing_renews(shop):
    """Some astrology apps turn a small trial into a monthly autopay. Here
    every price is paid once, and the page says so before the button."""
    assert "no subscription, no autopay" in shop.page(shop.order())
    first = shop.page("/")
    assert "Will you take money again later?" in first
    assert "pay once without any autopay" in first
    assert "never set up a UPI autopay" in shop.page("/terms")


# --- No report without payment ---------------------------------------------

def test_unpaid_order_gets_no_report(shop, maker):
    order = shop.order()
    shop.client.post(f"{order}/report")
    shop.start(order)
    shop.client.post(f"{order}/report")
    page = shop.page(f"{order}?status=paid&result=paid")
    assert "not complete yet" in page
    assert maker.calls == 0


def test_failed_payment_can_be_tried_again(shop):
    order = shop.order()
    first = shop.start(order)
    shop.client.post(first, data={"result": "failed"})
    assert "did not go through" in shop.page(order)
    second = shop.start(order)
    assert second != first
    shop.client.post(second, data={"result": "paid"})
    assert "Payment received" in shop.page(order)


def test_open_payment_is_used_again(shop):
    order = shop.order()
    assert shop.start(order) == shop.start(order)


def test_paid_order_cannot_be_paid_again(shop):
    order = shop.paid_order()
    assert shop.start(order) == order


def test_payment_counts_even_if_the_buyer_never_returned(shop):
    order = shop.order()
    shop.payments.finish(shop.start(order).rsplit("/", 1)[1], paid=True)
    assert shop.start(order) == order
    assert "Payment received" in shop.page(order)


def test_payment_for_another_order_does_not_count(shop):
    other = shop.order()
    shop.paid_order()
    assert "Payment received" not in shop.page(other)


def test_wrong_amount_does_not_count(shop, monkeypatch):
    order = shop.order()
    payment_id = shop.start(order).rsplit("/", 1)[1]
    paid = Payment(payment_id, 100, "paid")
    monkeypatch.setattr(shop.payments, "fetch", lambda _id: paid)
    response = shop.client.get(order)
    assert response.status_code == 503
    assert "do not pay again" in response.get_data(as_text=True)
    price = find_report("spouse").price
    monkeypatch.setattr(
        shop.payments, "fetch", lambda _id: replace(paid, amount=price)
    )
    assert "Payment received" in shop.page(order)


def test_payment_service_down(shop, monkeypatch):
    order = shop.order()

    def broken(*_):
        raise PaymentError("down")

    monkeypatch.setattr(shop.payments, "start", broken)
    response = shop.client.post(f"{order}/pay")
    assert response.status_code == 503
    assert "could not check your payment" in response.get_data(as_text=True)


def test_return_by_form_post(shop):
    order = shop.order()
    payment_id = shop.start(order).rsplit("/", 1)[1]
    shop.payments.finish(payment_id, paid=True)
    back = shop.client.post(shop.payments.return_urls[payment_id])
    assert (back.status_code, back.location) == (303, order)


def test_unreadable_old_payment_does_not_hide_a_good_one(shop, monkeypatch):
    order = shop.order()
    first = shop.start(order)
    shop.client.post(first, data={"result": "failed"})
    shop.client.post(shop.start(order), data={"result": "paid"})
    fetch = shop.payments.fetch

    def partly_broken(payment_id):
        if first.endswith(payment_id):
            raise PaymentError("gone")
        return fetch(payment_id)

    monkeypatch.setattr(shop.payments, "fetch", partly_broken)
    assert "Payment received" in shop.page(order)


def test_double_click_opens_one_payment_and_reaches_it(shop, monkeypatch):
    order = shop.order()
    started, go_on = threading.Event(), threading.Event()
    calls, start = [], shop.payments.start

    def slow_start(*details):
        calls.append(details)
        started.set()
        go_on.wait(10)
        return start(*details)

    monkeypatch.setattr(shop.payments, "start", slow_start)
    results = []

    def click():
        results.append(shop.app.test_client().post(f"{order}/pay").location)

    clicks = [threading.Thread(target=click) for _ in range(2)]
    clicks[0].start()
    assert started.wait(10)
    clicks[1].start()
    clicks[1].join(0.5)
    assert results == []  # the second one waits for the first
    go_on.set()
    for thread in clicks:
        thread.join(10)
    assert len(calls) == 1
    assert len(results) == 2 and len(set(results)) == 1
    assert results[0].startswith("/test-payment/")


def test_waiting_to_pay_has_an_end(shop, monkeypatch):
    path = shop.order()
    store = OrderStore(shop.database)
    order = store.get(path.rsplit("/", 1)[1], shop.now)
    monkeypatch.setattr("vama_web.shop.PAY_WAIT_SECONDS", 0)
    early = shop.now - timedelta(seconds=5)
    assert store.claim_starting(order, early)
    for name in ("Asha", "Ravi"):
        answer = shop.client.post(f"{path}/pay", data={"name": name})
        assert answer.status_code == 503
        assert "We could not check your payment" in answer.text
        assert shop.saved(path).name == name
        store.finish_starting(order, shop.now)  # not the owner of the claim
    store.finish_starting(order, early)
    assert shop.start(path).startswith("/test-payment/")


def test_the_way_back_from_a_real_payment_is_our_own_address(shop):
    """It is SITE_URL, not the address in the request ("localhost" here)."""
    token = shop.order().rsplit("/", 1)[1]
    given = []

    def start(code, amount, title, return_url):
        given.append(return_url)
        raise PaymentError("seen enough")

    shop.payments.start = start
    shop.payments.is_test = False
    shop.app.config["SITE_URL"] = "https://vama.example/"
    shop.client.post(f"/order/{token}/pay")
    assert given == [f"https://vama.example/order/{token}/return"]


@pytest.mark.parametrize("place, moment, old_enough", [
    # 7 December begins at 18:30 UTC in India and at 5:00 UTC in New York.
    ("1269843", datetime(2026, 12, 6, 18, 29, tzinfo=timezone.utc), False),
    ("1269843", datetime(2026, 12, 6, 18, 31, tzinfo=timezone.utc), True),
    ("5128581", datetime(2026, 12, 7, 4, 59, tzinfo=timezone.utc), False),
    ("5128581", datetime(2026, 12, 7, 5, 1, tzinfo=timezone.utc), True),
])
def test_the_18th_birthday_begins_at_the_birth_place(
    shop, place, moment, old_enough
):
    born = {"day": "7", "month": "12", "year": "2008", "place": place}
    shop.now = moment
    kundli = shop.kundli(**born)
    answer = shop.client.post(
        "/order", data={"kundli": kundli.rsplit("/", 1)[1], "report": "love"}
    )
    assert answer.status_code == (303 if old_enough else 403)
    if old_enough:
        # What can be bought can also be written.
        order = answer.location
        shop.client.post(shop.start(order), data={"result": "paid"})
        assert "Payment received" in shop.page(order)
        shop.client.post(f"{order}/report")
        assert shop.saved(order).is_done


def test_unpaid_order_leads_to_the_payment_and_back_to_the_form(shop):
    order = shop.order("career")
    page = shop.page(order)
    top = page.split("What&#39;s inside")[0].split("What's inside")[0]
    price = find_report("career").price // 100
    assert price == 699
    assert f'href="#pay">Go to payment: ₹{price}</a>' in top
    assert 'href="/?report=career#birth">enter the details again' in top
    shop.start(order)  # and the buyer comes back without paying
    top = shop.page(order).split("Check the birth details")[0]
    assert "The payment is not complete yet" in top
    assert "Continue payment" in top and f'action="{order}/pay"' in top


def test_notice_marks_an_order_paid_without_the_buyer(shop):
    path = shop.order()
    payment_id = shop.start(path).rsplit("/", 1)[1]
    token = path.rsplit("/", 1)[1]

    def notice(**data):
        return shop.client.post("/payment-notice", data=data).status_code

    def paid():
        return OrderStore(shop.database).get(token, shop.now).paid

    # A forged notice changes nothing, because the company is asked.
    assert notice(payment_id=payment_id, status="paid") == 204
    assert not paid()
    assert notice() == notice(payment_id="unknown") == 204
    shop.payments.finish(payment_id, paid=True)
    assert notice(payment_id=payment_id) == 204
    assert paid()


def test_notice_is_repeated_if_the_check_fails(shop, monkeypatch):
    payment_id = shop.start(shop.order()).rsplit("/", 1)[1]

    def broken(_id):
        raise PaymentError("down")

    monkeypatch.setattr(shop.payments, "fetch", broken)
    response = shop.client.post(
        "/payment-notice", data={"payment_id": payment_id}
    )
    assert response.status_code == 503


def test_notice_about_an_unreadable_second_payment_is_repeated(
    shop, monkeypatch
):
    order = shop.order()
    first = shop.start(order).rsplit("/", 1)[1]
    shop.payments.finish(first, paid=False)
    shop.client.post(shop.start(order), data={"result": "paid"})
    assert "Payment received" in shop.page(order)
    fetch = shop.payments.fetch

    def partly_broken(payment_id):
        if payment_id == first:
            raise PaymentError("down")
        return fetch(payment_id)

    monkeypatch.setattr(shop.payments, "fetch", partly_broken)
    response = shop.client.post("/payment-notice", data={"payment_id": first})
    assert response.status_code == 503


def test_late_second_payment_is_logged_for_a_refund(shop, caplog):
    order = shop.order()
    first = shop.start(order).rsplit("/", 1)[1]
    shop.payments.finish(first, paid=False)
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    assert "Refund" not in caplog.text
    # The first payment goes through after all.
    price = find_report("spouse").price
    shop.payments._payments[first] = Payment(first, price, "paid")
    shop.client.post("/payment-notice", data={"payment_id": first})
    assert "Refund all but one" in caplog.text and first in caplog.text


# --- Trouble while writing -------------------------------------------------

def test_failed_report_keeps_the_payment(shop, maker):
    order = shop.paid_order()
    maker.error = KeyError("bug")
    shop.client.post(f"{order}/report")
    page = shop.page(order)
    assert "will not be charged again" in page
    assert "Try again" in page
    # No automatic retry, or an open page would try for ever.
    assert "data-auto" not in page
    maker.error = None
    shop.client.post(f"{order}/report")
    assert "Most favourable time" in shop.page(order)


def test_tries_are_limited(shop, maker):
    order = shop.paid_order()
    maker.error = KeyError("bug")
    for _ in range(MAX_TRIES + 3):
        shop.client.post(f"{order}/report")
    assert maker.calls == MAX_TRIES
    page = shop.page(order)
    assert "open it again in an hour" in page
    assert f'action="{order}/report"' not in page

    # An outage must not lock a paid order for ever.
    maker.error = None
    shop.now += TRIES_PAUSE
    assert "Try again" in shop.page(order)
    shop.client.post(f"{order}/report")
    assert "Most favourable time" in shop.page(order)


def test_simultaneous_requests_write_one_report(shop, maker):
    order = shop.paid_order()
    maker.gate = threading.Event()

    def ask():
        shop.app.test_client().post(f"{order}/report")

    threads = [threading.Thread(target=ask) for _ in range(6)]
    for thread in threads:
        thread.start()
    # All but the one that is writing return without waiting.
    for _ in range(200):
        if sum(t.is_alive() for t in threads) == 1:
            break
        threading.Event().wait(0.05)
    page = shop.page(order)
    assert "Writing your report" in page and 'http-equiv="refresh"' in page
    assert "data-writing" in page and "data-auto" not in page
    maker.gate.set()
    for thread in threads:
        thread.join(10)
    assert maker.calls == 1
    assert "Most favourable time" in shop.page(order)


def test_interrupted_writing_can_be_restarted(shop):
    path = shop.paid_order()
    store = OrderStore(shop.database)
    order = shop.saved(path)
    assert store.claim_writing(order, shop.now)
    assert not store.claim_writing(order, shop.now)
    shop.now += WRITING_LIMIT
    assert "data-auto" in shop.page(path)
    shop.client.post(f"{path}/report")
    assert "Most favourable time" in shop.page(path)


def test_built_in_text_is_free_again_after_two_minutes(shop):
    """The site stopped while a report was written: the page goes on alone."""
    path = shop.paid_order()
    store = OrderStore(shop.database, BUILT_IN_LIMIT)
    order, token = shop.saved(path), path.rsplit("/", 1)[1]
    assert store.claim_writing(order, shop.now) and not order.cut_off
    soon = store.get(token, shop.now + BUILT_IN_LIMIT - timedelta(seconds=1))
    assert soon.writing and not soon.cut_off
    late = store.get(token, shop.now + BUILT_IN_LIMIT)
    assert late.cut_off and not late.writing
    assert BUILT_IN_LIMIT < WRITING_LIMIT


def test_a_try_that_failed_is_not_cut_off(shop):
    """Then the buyer gets the button, and the page does not try for ever."""
    path = shop.paid_order()
    store = OrderStore(shop.database, BUILT_IN_LIMIT)
    order, token = shop.saved(path), path.rsplit("/", 1)[1]
    assert store.claim_writing(order, shop.now)
    store.finish_writing(order, shop.now)
    assert not store.get(token, shop.now + WRITING_LIMIT).cut_off


def test_late_failure_does_not_end_a_newer_claim(shop):
    path = shop.paid_order()
    store = OrderStore(shop.database)
    token, early = path.rsplit("/", 1)[1], shop.now
    order = store.get(token, early)
    late = early + WRITING_LIMIT
    assert store.claim_writing(order, early)
    assert store.claim_writing(order, late)
    store.finish_writing(order, early)
    assert store.get(token, late).writing
    store.finish_writing(order, late)
    assert not store.get(token, late).writing


# --- The order number that people see --------------------------------------

def test_order_number_is_random_and_on_every_page(shop, maker):
    order = shop.order()
    code = shop.saved(order).code
    assert re.fullmatch(CODE, code)
    assert code in shop.page(order)
    checkout = shop.start(order)
    shop.client.post(checkout, data={"result": "failed"})
    assert code in shop.page(order)
    shop.client.post(shop.start(order), data={"result": "paid"})
    assert code in shop.page(order)
    maker.error = KeyError("bug")
    shop.client.post(f"{order}/report")
    assert code in shop.page(order)
    maker.error = None
    shop.client.post(f"{order}/report")
    page = shop.page(order)
    assert code in page
    # Unlike the running number, which stays inside the program.
    assert shop.saved(order).number == 1
    assert not re.search(r"[Oo]rder (number )?1\b", page)
    other = shop.saved(shop.order()).code
    assert other != code


def test_log_and_payment_company_get_the_order_number(
    shop, monkeypatch, caplog
):
    order = shop.order()
    code = shop.saved(order).code
    given = []
    start = shop.payments.start

    def watch(*details):
        given.append(details)
        return start(*details)

    monkeypatch.setattr(shop.payments, "start", watch)
    payment_id = shop.start(order).rsplit("/", 1)[1]
    assert given[0][0] == code
    paid = Payment(payment_id, 100, "paid")
    monkeypatch.setattr(shop.payments, "fetch", lambda _id: paid)
    shop.page(order)
    assert f"Order {code}: payment {payment_id} has the wrong" in caplog.text


# --- The optional name -----------------------------------------------------

def name_field(page) -> str:
    """Takes an order page. Gives what stands in its name field."""
    field = re.search(r'<input id="name"[^>]*>', page)[0]
    return unescape(re.search(r'value="([^"]*)"', field)[1])


def test_name_is_kept_after_a_failed_payment_and_fixed_once_paid(shop):
    order = shop.order()
    assert name_field(shop.page(order)) == ""
    checkout = shop.client.post(f"{order}/pay", data={"name": " Asha "})
    shop.client.post(checkout.location, data={"result": "failed"})
    page = shop.page(order)
    assert name_field(page) == "Asha"
    assert "For Asha" not in page

    # It can still be changed, also while a payment is open.
    shop.client.post(f"{order}/pay", data={"name": ""})
    assert shop.saved(order).name == ""
    curved = {"name": "Asha D\u2019Souza"}
    again = shop.client.post(f"{order}/pay", data=curved)
    shop.client.post(again.location, data={"result": "paid"})
    assert "For Asha D&#39;Souza" in shop.page(order)

    shop.client.post(f"{order}/pay", data={"name": "Ravi"})
    OrderStore(shop.database).set_name(shop.saved(order), "Ravi")
    shop.client.post(f"{order}/report")
    page = shop.page(order)
    assert "For Asha D&#39;Souza" in page and "Ravi" not in page


def test_name_cannot_be_changed_once_the_company_has_the_money(shop):
    """The buyer paid, but this site has not heard of it yet."""
    order = shop.order()
    checkout = shop.client.post(f"{order}/pay", data={"name": "Asha"})
    shop.payments.finish(checkout.location.rsplit("/", 1)[1], paid=True)
    assert shop.client.post(
        f"{order}/pay", data={"name": "Ravi"}
    ).location == order
    assert shop.saved(order).name == "Asha"


@pytest.mark.parametrize("name", [
    "Asha", "Jos\u00e9 \u00c1lvarez", "K. R. Rao", "D'Souza", "Anne-Marie",
    "K\u1e5b\u1e63\u1e47a", "A" * 40, "", "   ",
])
def test_names_we_can_print(shop, name):
    order = shop.order()
    response = shop.client.post(f"{order}/pay", data={"name": name})
    assert response.location.startswith("/test-payment/")
    assert shop.saved(order).name == name.strip()


@pytest.mark.parametrize("name", [
    "<script>alert(1)</script>", '"><img src=x>', 'Asha" autofocus="',
    "{{ config }}", "\u0906\u0936\u093e", "Asha \U0001f600", "Asha1", "---",
    "Asha\x00", "A" * 41, "Asha & Ravi", "%s", "x" * 100_000,
])
def test_other_names_are_harmless_and_nothing_is_paid(shop, name, monkeypatch):
    def forbidden(*_):
        raise AssertionError("A payment was started")

    monkeypatch.setattr(shop.payments, "start", forbidden)
    order = shop.order()
    response = shop.client.post(f"{order}/pay", data={"name": name})
    page = response.get_data(as_text=True)
    assert response.status_code == 400
    assert "or leave it empty" in page
    if len(name) <= 40:
        assert "Please write the name in English letters" in page
    assert name_field(page) == name[:300]
    for tag in ("<script>alert", "<img", 'autofocus="'):
        assert tag not in page
    assert len(page) < 200_000
    assert shop.saved(order).name == ""


def test_name_is_never_sent_to_the_ai_or_put_into_an_address(shop):
    briefs = []
    write = shop.writer.write

    def watch(system, brief, note, schema):
        briefs.append(f"{system}{brief}{note}")
        return write(system, brief, note, schema)

    shop.writer.write = watch
    order = shop.order()
    checkout = shop.client.post(f"{order}/pay", data={"name": "Ashalata"})
    assert "Ashalata" not in checkout.location
    shop.client.post(checkout.location, data={"result": "paid"})
    assert "Payment received" in shop.page(order)
    shop.client.post(f"{order}/report")
    assert len(briefs) == 1 and "Ashalata" not in briefs[0]
    page = shop.page(order)
    assert page.count("Ashalata") == 1
    assert "Ashalata" not in shop.saved(order).report.to_json()


def test_fonts_have_all_letters_of_a_name():
    """The PDF would show a box for a letter that is missing in its fonts."""
    ttfonts = pytest.importorskip("reportlab.pdfbase.ttfonts")
    files = list(FONTS.glob("*.ttf"))
    if not files:
        pytest.skip("There are no PDF fonts")
    letters = [chr(code) for code in range(0x2000) if NAME_SHAPE.fullmatch(
        chr(code)
    )]
    assert len(letters) > 200
    for file in files:
        known = ttfonts.TTFontFile(str(file)).charToGlyph
        missing = [letter for letter in letters if ord(letter) not in known]
        assert missing == [], file.name


# --- What the page shows before and after paying ---------------------------

@each_report
def test_whats_inside_is_shown_before_paying(shop, kind):
    order = shop.order(kind.id)
    page = unescape(shop.page(order))
    inside = page.split("What's inside")[1].split("Your order")[0]
    sample = sample_report_for(kind, shop.now)
    # The promise lines of the card, and every chapter of the sample.
    for line in kind.inside:
        assert line in inside
    for part in sample.chapters:
        assert part["title"] in inside
    assert "ample drawing" in inside and "<svg" in inside
    assert "Your dates and results will be different" in inside
    link = f'href="/sample-report/{kind.id}"'
    if kind.id == "spouse":
        # The first report keeps the old short address of its sample.
        link = 'href="/sample-report"'
    assert link in inside
    shop.client.post(shop.start(order), data={"result": "paid"})
    assert "What's inside" not in unescape(shop.page(order))


def test_failed_payment_says_whether_money_was_taken(shop):
    order = shop.order()
    shop.client.post(shop.start(order), data={"result": "failed"})
    page = shop.page(order)
    assert "The payment did not go through" in page
    assert "test mode, so no money was taken" in page
    shop.app.config["PAYMENT_MODE"] = "live"
    page = shop.page(order)
    assert "did not go through, so this order is not paid" in page
    assert "no money was taken" not in page


def test_page_right_after_paying_says_what_happens_next(shop):
    page = shop.page(shop.paid_order())
    assert "Payment received" in page
    assert "What happens next" in page
    assert "Keep your report" in page
    assert 'aria-live="polite"' in page
    # Nothing is written yet, so there is nothing to wait for.
    assert 'http-equiv="refresh"' not in page
    assert "Print or save as PDF" not in page


# --- Who can buy, and what is private --------------------------------------

def test_under_18_cannot_buy(shop):
    young = shop.kundli(year="2010")
    page = shop.client.get(young)
    assert page.status_code == 200
    assert 'action="/order"' not in page.get_data(as_text=True)
    assert "18" in page.get_data(as_text=True)
    token = young.rsplit("/", 1)[1]
    for kind in REPORTS:
        response = shop.client.post(
            "/order", data={"kundli": token, "report": kind.id}
        )
        assert response.status_code == 403
        assert "18 and over" in response.get_data(as_text=True)


@pytest.mark.parametrize("data", [{}, {"kundli": ""}, {"kundli": "x"}, BIRTH])
def test_unknown_kundli_creates_no_order(shop, data):
    data = data | {"report": "career"}
    assert shop.client.post("/order", data=data).status_code == 404


@pytest.mark.parametrize("report", [None, "", "luck", "../spouse"])
def test_unknown_report_creates_no_order(shop, report):
    data = {"kundli": shop.kundli().rsplit("/", 1)[1]}
    if report is not None:
        data["report"] = report
    assert shop.client.post("/order", data=data).status_code == 404


def test_reopened_button_address_leads_to_the_order(shop):
    order = shop.order()
    for button in ("pay", "report", "email"):
        response = shop.client.get(f"{order}/{button}")
        assert (response.status_code, response.location) == (303, order)


def test_links_are_secret(shop):
    first, second = shop.order(), shop.order()
    assert first != second
    code = shop.saved(first).code
    assert len(first.rsplit("/", 1)[1]) >= 32
    # The order number is not enough to open an order.
    for path in ("/order/1", "/order/x", f"/order/{code}"):
        assert shop.client.get(path).status_code == 404
        for button in ("pay", "report", "email"):
            assert shop.client.post(f"{path}/{button}").status_code == 404
    response = shop.client.get(first)
    assert response.headers["Cache-Control"] == "private, no-store"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert 'content="noindex"' in response.get_data(as_text=True)


# --- Set-up ----------------------------------------------------------------

def test_nothing_is_on_sale_without_a_provider(database):
    client = create_app({
        "TESTING": True, "ORDERS_DB": database,
    }).test_client()
    kundli = client.post("/kundli", data=BIRTH).location
    assert "₹" not in client.get(kundli).get_data(as_text=True)
    token = kundli.rsplit("/", 1)[1]
    order = {"kundli": token, "report": "spouse"}
    assert client.post("/order", data=order).status_code == 404
    assert client.get("/test-payment/x").status_code == 404


class RealPayments:
    is_test, checkout_origin = False, "https://pay.example.com"


@pytest.mark.parametrize("writer", [SampleWriter(), CountingWriter()])
def test_real_payments_need_a_contact_but_no_ai(database, writer):
    config = {
        "PAYMENTS": RealPayments(), "ORDERS_DB": database, "WRITER": writer,
    }
    with pytest.raises(RuntimeError, match="VAMA_CONTACT"):
        create_app(config | {"CONTACT": ""})
    config["CONTACT"] = "help@example.com"
    client = create_app(config).test_client()
    assert "help@example.com" in client.get("/contact").get_data(as_text=True)
    policy = client.get("/").headers["Content-Security-Policy"]
    assert "form-action 'self' https://pay.example.com;" in policy
    assert client.get("/test-payment/x").status_code == 404


# --- When sales are switched off -------------------------------------------

def test_bought_reports_stay_when_sales_are_switched_off(shop, database):
    finished = shop.paid_order()
    shop.client.post(f"{finished}/report")
    waiting = shop.paid_order("love")
    unpaid = shop.order("yogas")
    kundli = shop.kundli().rsplit("/", 1)[1]

    closed = Shop(database, None)
    assert '<article class="sheet report' in closed.page(finished)
    # A paid report that was not written yet is still written.
    assert closed.client.post(f"{waiting}/report").status_code == 303
    assert closed.saved(waiting).is_done

    found = closed.client.post("/find-report", data={
        "order_number": closed.saved(finished).code, "day": BIRTH["day"],
        "month": BIRTH["month"], "year": BIRTH["year"],
    })
    assert found.location == finished

    # Nothing can be ordered or paid.
    page = closed.client.get(unpaid)
    assert page.status_code == 503
    assert "Reports are not on sale" in page.get_data(as_text=True)
    details = {"kundli": kundli, "report": "spouse"}
    assert closed.client.post("/order", data=details).status_code == 404
    assert closed.client.post(f"{unpaid}/pay").status_code == 404
    assert closed.client.post("/payment-notice").status_code == 404
    assert not closed.saved(unpaid).paid
