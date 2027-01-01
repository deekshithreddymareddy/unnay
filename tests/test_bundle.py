"""All reports in one order: one payment, thirteen reports, nothing lost.

The answers that some of them need are tested in test_extras.py.
"""

import re
import sqlite3
import threading
from dataclasses import replace
from datetime import timedelta
from html import unescape

import pytest
from test_web_shop import ReportMaker, Shop

from vama.reports import REPORTS
from vama.reports.base import MAIN_PRICE
from vama_web import bundle as bundle_module
from vama_web.bundle import (
    BUNDLE, BUNDLE_ID, EARLIER_BUNDLE_PRICE, find_product,
    rupees_text, single_prices_text,
)
from vama_web.orders import WRITING_LIMIT, OrderStore
from vama_web.payments import Payment, TestPayments

# What all 13 reports cost in the New Year offer (conftest.py sets the day).
OFFER_PRICE = 99900

ALL_IDS = [kind.id for kind in REPORTS]
COUNT = 13
# "All 12 Reports" of before 1 January 2027: without the Year Ahead Report.
TWELVE = [report_id for report_id in ALL_IDS if report_id != "year"]


@pytest.fixture
def shop(database):
    """Gives the website with an empty database and test payments."""
    return Shop(database, TestPayments())


@pytest.fixture
def maker(monkeypatch):
    """Gives control over how reports are written in this test."""
    maker = ReportMaker()
    monkeypatch.setattr("vama_web.shop.create_report", maker)
    return maker


def states(page: str) -> list[str]:
    """Takes a paid order page. Gives the state of each report in its list."""
    part = page.split('<ul class="progress">')[1].split("</ul>")[0]
    return re.findall("<strong>(.*?)</strong>", part)


def paid_and_answered(shop) -> str:
    """Gives the address of a paid bundle that lacks no answers."""
    order = shop.paid_order("bundle")
    shop.answer(order)
    return order


# --- The offer -------------------------------------------------------------

def test_price_and_saving_are_calculated():
    assert BUNDLE_ID == "bundle"
    assert BUNDLE.count == len(REPORTS) == COUNT
    # The plain sum of today's single prices, each report its own.
    assert BUNDLE.one_by_one == sum(kind.price for kind in REPORTS) == 128700
    assert OFFER_PRICE == BUNDLE.price == 99900
    assert BUNDLE.full_price == 199900
    assert BUNDLE.saving == BUNDLE.one_by_one - OFFER_PRICE == 28800
    assert BUNDLE.title == "All 13 Reports"
    assert rupees_text(BUNDLE.saving) == "₹288"
    assert rupees_text(BUNDLE.one_by_one) == "₹1,287"
    assert single_prices_text(REPORTS) == "₹99"
    assert find_product("bundle") is BUNDLE
    assert find_product("career") is REPORTS[0]
    assert find_product("luck") is None


def test_order_page_shows_all_reports_before_paying(shop):
    page = unescape(shop.page(shop.order("bundle")))
    assert "All 13 Reports" in page
    assert f"Pay ₹{OFFER_PRICE // 100:,}" in page
    saving = (
        f"{rupees_text(BUNDLE.saving)} less than one by one "
        f"({rupees_text(BUNDLE.one_by_one)})"
    )
    assert saving == "₹288 less than one by one (₹1,287)"
    assert saving in page
    inside = page.split("What's inside")[1].split("Your order")[0]
    assert inside.count("<details") == COUNT
    for kind in REPORTS:
        assert f"<h3>{kind.title}</h3>" in inside
        # Its cover stands beside its name, and in the row at the top.
        assert page.count(f'href="#cover-{kind.id}"') == 2
        assert kind.subtitle in inside
        for line in kind.inside:
            assert line in inside
    # The modern methods are named outside the closed boxes too.
    open_part = re.sub(
        '<div class="inside-reports">.*</details>', "", inside, flags=re.DOTALL
    )
    assert "<details" not in open_part
    for kind in REPORTS:
        if kind.method_label:
            assert f"{kind.method_label}: {kind.title}" in open_part
            assert kind.method_note in open_part


# --- The normal path -------------------------------------------------------

def test_one_payment_gives_all_reports(shop, maker):
    order = shop.order("bundle")
    shop.answer(order)
    checkout = shop.start(order)
    assert f"₹{OFFER_PRICE // 100:,}" in shop.page(checkout)
    shop.client.post(checkout, data={"result": "paid"})
    page = shop.page(order)
    assert "Payment received" in page and "data-auto" in page
    assert states(page) == ["Waiting"] * COUNT

    shop.client.post(f"{order}/report")
    assert maker.made == ALL_IDS
    saved = shop.saved(order)
    assert saved.is_done and not saved.writing
    assert [report.report_id for report in saved.reports] == ALL_IDS

    # The order page is a shelf. Every report has a page and a file.
    page = unescape(shop.page(order))
    assert '<article class="sheet report' not in page
    for report in saved.reports:
        address = f"{order}/read/{report.report_id}"
        assert page.count(f'href="#cover-{report.report_id}"') == 1
        assert page.count(f'href="{address}"') == 1
        file = f'href="{order}/report.pdf?report={report.report_id}"'
        assert page.count(file) == 1
        reading = unescape(shop.page(address))
        # One report, even when it is a book with a sheet for each chapter.
        assert reading.count('<div class="one-report">') == 1
        assert report.title in reading and report.subtitle in reading
        # The same honest labels as alone.
        assert report.label in reading
        assert report.method_note in reading

    shop.client.post(f"{order}/report")
    assert maker.calls == COUNT


def test_reading_pages_are_private_and_lead_on(shop, maker):
    order = paid_and_answered(shop)
    first = f"{order}/read/{ALL_IDS[0]}"
    assert shop.client.get(first).status_code == 404  # not written yet
    shop.client.post(f"{order}/report")
    response = shop.client.get(first)
    assert response.headers["Cache-Control"] == "private, no-store"
    assert 'content="noindex"' in response.text
    assert f'href="{order}/read/{ALL_IDS[1]}"' in response.text
    last = shop.page(f"{order}/read/{ALL_IDS[-1]}")
    assert "Next:" not in last
    for path in (f"{order}/read/luck", f"/order/{'x' * 32}/read/spouse"):
        assert shop.client.get(path).status_code == 404

    # A single report stays on its order page.
    single = shop.paid_order("spouse")
    shop.client.post(f"{single}/report")
    assert shop.client.get(f"{single}/read/spouse").location == single


def test_every_part_can_be_reached(shop, maker):
    order = paid_and_answered(shop)
    shop.client.post(f"{order}/report")
    addresses = [order]
    for report_id in ALL_IDS:
        addresses.append(f"{order}/read/{report_id}")
    for address in addresses:
        page = shop.page(address)
        names = re.findall(r'\bid="([^"]+)"', page)
        doubled = {name for name in names if names.count(name) > 1}
        assert doubled == set(), address
        for link in re.findall(r'href="#([^"]+)"', page):
            assert link in names, address


def test_headings_are_in_order(shop, maker):
    unpaid = shop.order("bundle")
    half = paid_and_answered(shop)
    maker.error, maker.fail_on = KeyError("bug"), "business"
    shop.client.post(f"{half}/report")
    maker.error = None
    done = paid_and_answered(shop)
    shop.client.post(f"{done}/report")
    pages = [unpaid, half, done]
    for report_id in ALL_IDS:
        pages.append(f"{done}/read/{report_id}")
    for path in pages:
        main = shop.page(path).split("<main")[1].split("</main>")[0]
        levels = [int(level) for level in re.findall("<h([1-6])", main)]
        assert levels[0] == 1 and levels.count(1) == 1
        for before, after in zip(levels, levels[1:]):
            assert after <= before + 1, (path, levels)


# --- Money -----------------------------------------------------------------

@pytest.mark.parametrize("amount", [
    EARLIER_BUNDLE_PRICE, MAIN_PRICE, OFFER_PRICE - 1, OFFER_PRICE + 1,
    BUNDLE.one_by_one, 0,
])
def test_wrong_amount_does_not_count(shop, monkeypatch, maker, amount):
    order = shop.order("bundle")
    payment_id = shop.start(order).rsplit("/", 1)[1]
    paid = Payment(payment_id, amount, "paid")
    monkeypatch.setattr(shop.payments, "fetch", lambda _id: paid)
    response = shop.client.get(order)
    assert response.status_code == 503
    assert "do not pay again" in response.text
    shop.client.post(f"{order}/report")
    assert maker.calls == 0
    monkeypatch.setattr(
        shop.payments, "fetch", lambda _id: replace(paid, amount=OFFER_PRICE)
    )
    assert "Payment received" in shop.page(order)


def test_payment_for_one_report_does_not_open_the_bundle(shop, maker):
    single = shop.paid_order("spouse")
    bundle = shop.order("bundle")
    assert "Payment received" not in shop.page(bundle)
    for path in (bundle, single):
        shop.client.post(f"{path}/report")
    assert maker.made == ["spouse"]


def test_price_cannot_be_chosen_by_the_buyer(shop):
    token = shop.kundli().rsplit("/", 1)[1]
    order = shop.client.post("/order", data={
        "kundli": token, "report": "bundle", "amount": "1", "price": "1",
    }).location
    assert shop.saved(order).amount == OFFER_PRICE


def test_two_tabs_open_one_payment(shop, monkeypatch):
    order = shop.order("bundle")
    started, go_on = threading.Event(), threading.Event()
    calls, start = [], shop.payments.start

    def slow_start(*details):
        calls.append(details)
        started.set()
        go_on.wait(10)
        return start(*details)

    monkeypatch.setattr(shop.payments, "start", slow_start)
    results = []

    def click(name):
        client = shop.app.test_client()
        response = client.post(f"{order}/pay", data={"name": name})
        results.append(response.location)

    tabs = []
    for name in ("Asha", "Ravi"):
        tabs.append(threading.Thread(target=click, args=(name,)))
    tabs[0].start()
    assert started.wait(10)
    tabs[1].start()
    tabs[1].join(0.5)
    go_on.set()
    for tab in tabs:
        tab.join(10)
    assert len(calls) == 1 and calls[0][1] == OFFER_PRICE
    assert len(results) == 2 and len(set(results)) == 1
    # The name that was typed last counts.
    assert shop.saved(order).name == "Ravi"


def test_bundle_is_only_for_adults(shop):
    token = shop.kundli(year="2010").rsplit("/", 1)[1]
    response = shop.client.post(
        "/order", data={"kundli": token, "report": "bundle"}
    )
    assert response.status_code == 403


# --- Trouble while writing -------------------------------------------------

def test_a_failure_half_way_keeps_the_finished_reports(shop, maker):
    order = paid_and_answered(shop)
    maker.error, maker.fail_on = KeyError("bug"), "business"
    shop.client.post(f"{order}/report")
    # The ones after it are written too.
    others = [report_id for report_id in ALL_IDS if report_id != "business"]
    assert maker.made == others
    saved = shop.saved(order)
    assert not saved.is_done and not saved.writing
    first = saved.reports

    page = shop.page(order)
    assert "will not be charged again" in page
    assert "Try again" in page and "data-auto" not in page
    assert "12 of 13 reports are ready" in page
    expected = ["Ready"] * COUNT
    expected[ALL_IDS.index("business")] = "Waiting"
    assert states(page) == expected
    # The finished ones can be read already.
    assert page.count(f'href="{order}/read/') == 12
    assert shop.start(order) == order  # it cannot be paid again

    maker.error = None
    shop.now += timedelta(days=40)
    shop.client.post(f"{order}/report")
    # Nothing was written twice.
    assert maker.made == others + ["business"]
    saved = shop.saved(order)
    assert saved.is_done
    for report in first:
        assert report in saved.reports


def test_two_clicks_write_each_report_once(shop, maker):
    order = paid_and_answered(shop)
    maker.gate = threading.Event()

    def ask():
        shop.app.test_client().post(f"{order}/report")

    threads = [threading.Thread(target=ask) for _ in range(5)]
    for thread in threads:
        thread.start()
    for _ in range(200):
        if sum(t.is_alive() for t in threads) == 1:
            break
        threading.Event().wait(0.05)
    page = shop.page(order)
    assert "Writing your reports" in page and "data-writing" in page
    assert states(page) == ["Being written"] + ["Waiting"] * 12
    maker.gate.set()
    for thread in threads:
        thread.join(20)
    assert maker.made == ALL_IDS


def test_the_claim_is_renewed_for_each_report(shop, monkeypatch, maker):
    """Thirteen slow reports take longer than the limit for one."""
    order = paid_and_answered(shop)
    store = OrderStore(shop.database)
    write = maker.__call__
    refused = []

    def slow(kind, chart, now, writer, details):
        report = write(kind, chart, now, writer, details)
        shop.now += WRITING_LIMIT - timedelta(seconds=1)
        # A second tab asks just before this report is saved.
        refused.append(not store.claim_writing(shop.saved(order), shop.now))
        return report

    monkeypatch.setattr("vama_web.shop.create_report", slow)
    shop.client.post(f"{order}/report")
    assert refused == [True] * COUNT
    assert shop.saved(order).is_done
    assert maker.made == ALL_IDS


def test_a_writer_that_lost_its_turn_stops(shop, monkeypatch, maker):
    """After the limit someone else may go on. The first one must not."""
    order = paid_and_answered(shop)
    store = OrderStore(shop.database)
    write = maker.__call__

    def too_slow(kind, chart, now, writer, details):
        report = write(kind, chart, now, writer, details)
        if kind.id == ALL_IDS[1]:
            shop.now += WRITING_LIMIT
            assert store.claim_writing(shop.saved(order), shop.now)
        return report

    monkeypatch.setattr("vama_web.shop.create_report", too_slow)
    shop.client.post(f"{order}/report")
    # What it had written by then is kept, and the newer claim still stands.
    assert maker.made == ALL_IDS[:2]
    saved = shop.saved(order)
    assert len(saved.reports) == 2 and saved.writing


def test_a_report_added_later_does_not_change_old_bundles(
    shop, maker, monkeypatch
):
    order = paid_and_answered(shop)
    shop.client.post(f"{order}/report")
    more = REPORTS + (replace(REPORTS[0], id="new"),)
    monkeypatch.setattr(
        bundle_module, "BUNDLE", replace(BUNDLE, reports=more)
    )
    assert len(shop.saved(shop.order("bundle")).report_ids) == COUNT + 1
    assert shop.saved(order).is_done


def test_an_old_bundle_keeps_its_own_name_count_and_price(
    shop, maker, monkeypatch
):
    """Bundles from before Phase 6 had five reports. They stay five."""
    order = shop.order("bundle")
    old_ids = ["spouse", "career", "business", "love", "yogas"]
    with sqlite3.connect(shop.database) as db:
        db.execute(
            "UPDATE orders SET report_ids = ?, amount = ? WHERE token = ?",
            (",".join(old_ids), 29900, order.rsplit("/", 1)[1]),
        )
    db.close()

    page = unescape(shop.page(order))
    assert "All 5 reports" in page and "All 13 Reports" not in page
    # Five reports alone cost ₹495 then, so the saving is ₹196. Today's
    # prices of the same five do not count for this order.
    assert "₹196 less than one by one (₹495)" in page
    assert "Pay ₹299" in page
    inside = page.split("What's inside")[1].split("Your order")[0]
    assert inside.count("<details") == 5

    titles = []
    start = shop.payments.start

    def watch(code, amount, title, return_url):
        titles.append((amount, title))
        return start(code, amount, title, return_url)

    monkeypatch.setattr(shop.payments, "start", watch)
    shop.client.post(shop.start(order), data={"result": "paid"})
    assert titles == [(29900, "All 5 reports")]
    shop.page(order)
    shop.client.post(f"{order}/report")
    assert maker.made == old_ids
    page = unescape(shop.page(order))
    assert "<h1 class=\"hook\">All 5 reports</h1>" in page


def test_all_twelve_for_1999_stays_as_it_was_sold(shop, maker):
    """The price from 29 December 2026 to 1 January 2027."""
    order = shop.paid_order("bundle")
    with sqlite3.connect(shop.database) as db:
        db.execute(
            "UPDATE orders SET amount = ?, report_ids = ? WHERE token = ?",
            (199900, ",".join(TWELVE), order.rsplit("/", 1)[1]),
        )
    db.close()
    shop.answer(order)
    shop.client.post(f"{order}/report")
    assert maker.made == TWELVE and shop.saved(order).is_done
    page = unescape(shop.page(order))
    assert "All 12 Reports" in page and "All 13" not in page
    assert shop.saved(order).amount == 199900


def test_a_bundle_of_twelve_started_at_the_earlier_price_keeps_it(
    shop, maker, monkeypatch
):
    """Before 9 December 2026 all twelve cost ₹299, and each report ₹99."""
    order = shop.order("bundle")
    with sqlite3.connect(shop.database) as db:
        db.execute(
            "UPDATE orders SET amount = ?, report_ids = ? WHERE token = ?",
            (EARLIER_BUNDLE_PRICE, ",".join(TWELVE), order.rsplit("/", 1)[1]),
        )
    db.close()

    page = unescape(shop.page(order))
    assert "All 12 reports" in page
    # The numbers of that time: 12 × ₹99 = ₹1,188, and ₹889 less.
    assert "₹889 less than one by one (₹1,188)" in page
    assert "Pay ₹299" in page
    assert "₹999" not in page and "₹1,287" not in page

    amounts = []
    start = shop.payments.start

    def watch(code, amount, title, return_url):
        amounts.append(amount)
        return start(code, amount, title, return_url)

    monkeypatch.setattr(shop.payments, "start", watch)
    shop.client.post(shop.start(order), data={"result": "paid"})
    assert amounts == [EARLIER_BUNDLE_PRICE]
    assert "Payment received" in shop.page(order)
    assert shop.saved(order).amount == EARLIER_BUNDLE_PRICE
