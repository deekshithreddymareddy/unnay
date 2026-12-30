"""Helping one buyer: the owner's page /owner/orders (owner_orders.py), money
that has to go back, refunds and deleted details (care.py), and what the
nightly backup and the server watch make of them."""

import os
import sqlite3
import time
from datetime import timedelta
from pathlib import Path

import pytest
from test_gifts import gift_code_of, give, pay
from test_packs import paid_pack
from test_payment_links import LinkShop
from test_payu import FakePayU, form_for_payu, payu, start_payment
from test_web_shop import BIRTH, ReportMaker, Shop

from vama_web.care import STUCK_AFTER, waiting_for_owner
from vama_web.cleanup import delete_old_charts, tidy_kept_files
from vama_web.orders import MAX_TRIES
from vama_web.payment_watch import PaymentWatch
from vama_web.payments import TestPayments

KEY = "9d2b7c4e1f0a8b6c3d5e7f9a1b2c4d6e8f0a"
PAGE = f"/owner/orders?key={KEY}"


@pytest.fixture
def shop(database):
    """Gives the website with pretend payments and the owner's page."""
    shop = Shop(database, TestPayments())
    shop.app.config["OWNER_KEY"] = KEY
    return shop


@pytest.fixture
def fake():
    """Gives a fake PayU."""
    return FakePayU()


@pytest.fixture
def payu_shop(database, fake):
    """Gives the website with a fake PayU and the owner's page."""
    shop = LinkShop(database, payu(fake), "payu")
    shop.app.config["OWNER_KEY"] = KEY
    return shop


def code_of(shop, order: str) -> str:
    """Takes an order's address. Gives the number that people see."""
    return shop.saved(order).code


def look(shop, code: str) -> str:
    """Types an order number on the owner's page. Gives the page."""
    return shop.page(f"{PAGE}&order={code}")


def press(shop, code: str, action: str, **fields):
    """Presses a button of the owner's page. Gives the page after it."""
    return shop.client.post(
        PAGE, data={"order": code, "action": action} | fields,
        follow_redirects=True,
    )


def paid_twice(shop, fake) -> tuple[str, dict, dict]:
    """A buyer pays in two tabs. Gives the order, still seen as unpaid, and
    what went to PayU for both payments."""
    order, step = start_payment(shop)
    first = form_for_payu(shop, step)
    fake.settle(first["txnid"], "499.00", "pending", "pending")
    shop.now += timedelta(minutes=1)
    second = form_for_payu(shop, shop.client.post(f"{order}/pay").location)
    fake.settle(second["txnid"], "499.00", "pending", "pending")
    return order, first, second


# --- Who may see it ----------------------------------------------------------

def test_without_the_key_the_page_does_not_exist(shop):
    order = shop.paid_order()
    code = code_of(shop, order)
    for address in ("/owner/orders", "/owner/orders?key=wrong"):
        assert shop.client.get(address).status_code == 404
        answer = shop.client.post(address, data={
            "order": code, "action": "erase", "sure": "yes",
        })
        assert answer.status_code == 404
    assert shop.saved(order).paid
    shop.app.config["OWNER_KEY"] = ""
    assert shop.client.get("/owner/orders?key=").status_code == 404


def test_the_page_names_no_birth_details_name_or_answers(shop):
    order = shop.order("milan")
    shop.answer(order)
    step = shop.client.post(f"{order}/pay", data={"name": "Asha Rao"})
    shop.client.post(step.location, data={"result": "paid"})
    shop.page(order)
    page = look(shop, code_of(shop, order))
    assert "Kundli Matching" in page and "Paid" in page
    for private in ("Asha", "1995", "1993", "Hyderabad", "Pune"):
        assert private not in page
    assert shop.client.get(PAGE).headers["Cache-Control"] == \
        "private, no-store"


@pytest.mark.parametrize("typed", ["VA-2222-2222", "hello", "<script>", "é"])
def test_an_unknown_number_is_said_calmly(shop, typed):
    answer = shop.client.get(
        "/owner/orders", query_string={"key": KEY, "order": typed}
    )
    assert answer.status_code == 404
    assert "There is no order with that number" in answer.text
    assert "<script>" not in answer.text


# --- The states of an order --------------------------------------------------

def test_the_states_of_an_order(shop):
    order = shop.order()
    code = code_of(shop, order)
    assert "Not paid" in look(shop, code)
    assert "No payment was started" in look(shop, code)
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    assert "written when the buyer opens" in look(shop, code)
    # The number as a buyer may type it in a message.
    assert code in look(shop, f"order number {code.lower()}.")
    shop.client.post(f"{order}/report")
    page = look(shop, code)
    assert "everything is delivered" in page and "1 of 1" in page
    assert order in page and "Write it now" not in page


def test_asking_payu_finds_a_payment(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    code = code_of(payu_shop, order)
    fake.settle(sent["txnid"], "499.00", "pending", "pending")
    assert "no finished payment" in press(payu_shop, code, "check").text
    fake.settle(sent["txnid"], "499.00")
    assert "The order is paid" in press(payu_shop, code, "check").text
    assert payu_shop.saved(order).paid


def test_a_report_that_failed_waits_for_the_owner(shop, monkeypatch):
    maker = ReportMaker()
    maker.error = ValueError("a fault")
    monkeypatch.setattr("vama_web.shop.create_report", maker)
    order = shop.paid_order()
    code = code_of(shop, order)
    path = Path(shop.database)
    assert waiting_for_owner(path, shop.now) == []
    for _ in range(MAX_TRIES):
        shop.client.post(f"{order}/report")
    assert not shop.saved(order).can_try
    assert "Nothing. Every paid report" in shop.page(PAGE)
    shop.now += STUCK_AFTER + timedelta(minutes=1)
    assert f"Open {code}" in shop.page(PAGE)
    assert "(1 waiting)" in shop.page(f"/owner/stats?key={KEY}")
    assert waiting_for_owner(path, shop.now) == [
        f"Order {code} is paid, but its report could not be written."
    ]
    # Still broken: the owner is told so, and nothing is claimed.
    assert "could not be written" in press(shop, code, "write").text
    maker.error = None
    assert "The report is written" in press(shop, code, "write").text
    assert shop.saved(order).is_done
    assert waiting_for_owner(path, shop.now + STUCK_AFTER * 2) == []


def test_an_order_that_waits_for_the_buyer_is_not_stuck(shop):
    order = shop.paid_order("bundle")
    shop.client.post(f"{order}/report")
    assert shop.saved(order).open_needs
    later = shop.now + timedelta(days=1)
    assert waiting_for_owner(Path(shop.database), later) == []
    assert "waits for an answer" in look(shop, code_of(shop, order))


# --- Money that has to go back -----------------------------------------------

def test_a_second_payment_waits_until_it_is_refunded(payu_shop, fake):
    order, first, second = paid_twice(payu_shop, fake)
    fake.settle(first["txnid"], "499.00")
    fake.settle(second["txnid"], "499.00")
    payu_shop.page(order)
    page = payu_shop.page(PAGE)
    waiting = page.split('id="waiting-title"')[1]
    assert second["txnid"] in waiting and first["txnid"] not in waiting
    assert "Paid twice" in waiting and "₹499" in waiting
    told = waiting_for_owner(Path(payu_shop.database), payu_shop.now)
    assert len(told) == 1 and second["txnid"] in told[0]
    answer = press(payu_shop, "", "returned", payment=second["txnid"])
    assert answer.status_code == 400  # the box was not ticked
    press(payu_shop, "", "returned", payment=second["txnid"], sure="yes")
    assert "Nothing. Every paid" in payu_shop.page(PAGE)
    assert payu_shop.saved(order).paid and not payu_shop.saved(order).refunded


def test_the_watch_finds_a_second_payment_that_came_later(payu_shop, fake):
    """The buyer closed the browser and no notice came: only our own question
    can find it. Before, a paid order was never looked at again."""
    order, first, second = paid_twice(payu_shop, fake)
    fake.settle(first["txnid"], "499.00")
    payu_shop.page(order)
    assert payu_shop.saved(order).paid
    fake.settle(second["txnid"], "499.00")
    watch = PaymentWatch(payu_shop.app)
    watch.look()
    assert "Paid twice" not in payu_shop.page(PAGE)  # too early
    payu_shop.now += timedelta(minutes=5)
    watch.look()
    assert "Paid twice" in payu_shop.page(PAGE)
    before = len(fake.requests)
    watch.look()
    assert len(fake.requests) == before  # not asked again at once


def test_an_order_with_one_payment_is_not_asked_about_again(payu_shop, fake):
    order, step = start_payment(payu_shop)
    fake.settle(form_for_payu(payu_shop, step)["txnid"], "499.00")
    payu_shop.page(order)
    payu_shop.now += timedelta(hours=1)
    before = len(fake.requests)
    PaymentWatch(payu_shop.app).look()
    assert len(fake.requests) == before


def test_a_wrong_amount_waits_too(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    fake.settle(sent["txnid"], "1.00")
    payu_shop.page(order)
    payu_shop.page(order)
    page = payu_shop.page(PAGE)
    assert page.count("Paid with a wrong amount") == 1 and "₹1<" in page
    assert not payu_shop.saved(order).paid


# --- Refunds -----------------------------------------------------------------

def test_a_refund_is_written_down(shop):
    order = shop.paid_order()
    code = code_of(shop, order)
    assert press(shop, code, "refund").status_code == 400
    assert not shop.saved(order).refunded
    answer = press(shop, code, "refund", sure="yes")
    assert "The refund is written down" in answer.text
    page = shop.page(order)
    assert "This order was refunded" in page
    assert "Write my report" not in page
    shop.client.post(f"{order}/report")
    assert not shop.saved(order).reports
    receipt = shop.page(f"{order}/receipt")
    assert "<span>Refunded</span><strong>₹499</strong>" in receipt
    stats = shop.page(f"/owner/stats?key={KEY}")
    sold = stats.split("Paid with money")[1].split("</tr>")[0]
    back = stats.split("Refunded (not counted above)")[1].split("</tr>")[0]
    assert ">0<" in sold and ">1<" in back and "₹499" in back
    # A second time changes nothing.
    assert press(shop, code, "refund", sure="yes").status_code == 400


def test_a_refunded_report_offers_no_upgrade_at_the_old_price(shop):
    order = shop.paid_order()
    shop.client.post(f"{order}/report")
    assert f"{order}/upgrade" in shop.page(order)
    press(shop, code_of(shop, order), "refund", sure="yes")
    page = shop.page(order)
    assert "This order was refunded" in page
    assert f"{order}/upgrade" not in page
    assert shop.saved(order).is_done  # it can still be read


def test_refunds_of_gifts(shop):
    order = give(shop)
    pay(shop, order)
    code = code_of(shop, order)
    assert "gift can no longer be opened" in look(shop, code)
    assert "written down" in press(shop, code, "refund", sure="yes").text
    assert "This gift was refunded" in shop.client.get(
        f"/gift/{gift_code_of(shop, order)}"
    ).text
    assert "Refunded" in look(shop, code)
    # A gift that was opened is not refunded.
    second = give(shop)
    pay(shop, second)
    opened = shop.client.post(
        f"/gift/{gift_code_of(shop, second)}",
        data=BIRTH | {"adult": "yes"},
    )
    assert opened.status_code == 303
    code = code_of(shop, second)
    assert "After that it is not refunded" in look(shop, code)
    assert press(shop, code, "refund", sure="yes").status_code == 400
    assert "opened from a gift" in look(shop, code_of(shop, opened.location))


def test_refunds_of_packs(shop):
    pack, pack_code = paid_pack(shop)
    order = shop.order()
    used = shop.client.post(f"{order}/pack", data={
        "code": pack_code, "permission": "yes",
    })
    assert used.status_code == 303, used.text
    code = code_of(shop, pack)
    page = look(shop, code)
    assert "1 of the 25 credits are used" in page
    assert press(shop, code, "refund", sure="yes").status_code == 400
    fresh, _ = paid_pack(shop)
    code = code_of(shop, fresh)
    assert "written down" in press(shop, code, "refund", sure="yes").text
    assert "closed" in shop.page(fresh)


# --- Deleting a person's details ---------------------------------------------

def everything_in(database) -> str:
    """Gives all rows of all tables as one text."""
    db = sqlite3.connect(database)
    tables = [row[0] for row in db.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    )]
    text = "\n".join(
        str(row) for table in tables for row in db.execute(
            f"SELECT * FROM {table}"
        )
    )
    db.close()
    return text


def test_deleting_leaves_only_the_payment_record(shop):
    kundli = shop.kundli()
    order = shop.order("milan")
    shop.answer(order)
    step = shop.client.post(f"{order}/pay", data={"name": "Asha Rao"})
    shop.client.post(step.location, data={"result": "paid"})
    shop.page(order)
    shop.client.post(f"{order}/report")
    shop.order("spouse")  # an unpaid one, for the same person
    saved = shop.saved(order)
    assert shop.client.get(f"{order}/report.pdf").status_code == 200
    cache = shop.app.extensions["file_cache"]
    assert saved.number in cache.kept_order_numbers()
    shop.client.post(f"{order}/review", data={
        "report": "milan", "stars": "5", "words": "Clear and useful words.",
    })
    code = saved.code
    assert press(shop, code, "erase").status_code == 400
    assert shop.saved(order) is not None

    answer = press(shop, code, "erase", sure="yes")
    assert "details are deleted" in answer.text
    assert "Details deleted" in answer.text and "₹599" in answer.text
    left = everything_in(shop.database)
    for private in ("Asha", "1995-06-01", "1993-03-14", "Hyderabad",
                    "useful words", saved.token):
        assert private not in left, private
    assert code in left
    assert shop.client.get(order).status_code == 404
    assert shop.client.get(kundli).status_code == 404
    assert saved.number not in cache.kept_order_numbers()
    # The money still counts, and the site's own cleanup is content.
    assert "₹599" in shop.page(f"/owner/stats?key={KEY}")
    delete_old_charts(shop.database, shop.now)
    tidy_kept_files(cache, shop.database, shop.now)
    assert shop.client.get("/find-report").status_code == 200


def test_another_paid_order_for_the_same_birth_is_named_and_stays(shop):
    first, second = shop.paid_order(), shop.paid_order("career")
    page = look(shop, code_of(shop, first))
    assert code_of(shop, second) in page
    kundli = shop.kundli()
    press(shop, code_of(shop, first), "erase", sure="yes")
    assert shop.saved(first) is None
    assert shop.saved(second) is not None
    assert shop.client.get(kundli).status_code == 200


def test_an_upgrade_goes_with_its_first_order(shop):
    order = shop.paid_order()
    shop.client.post(f"{order}/report")
    upgrade = shop.client.post(f"{order}/upgrade").location.split("#")[0]
    shop.client.post(shop.client.post(f"{upgrade}/pay").location,
                     data={"result": "paid"})
    shop.page(upgrade)
    assert shop.saved(upgrade).paid
    press(shop, code_of(shop, upgrade), "erase", sure="yes")
    assert shop.saved(order) is None and shop.saved(upgrade) is None


def test_nothing_is_deleted_while_a_payment_may_finish(payu_shop, fake):
    order, step = start_payment(payu_shop)
    sent = form_for_payu(payu_shop, step)
    code = code_of(payu_shop, order)
    answer = press(payu_shop, code, "erase", sure="yes")
    assert answer.status_code == 400 and "may still finish" in answer.text
    fake.settle(sent["txnid"], "499.00")
    assert "Payment received" in payu_shop.page(order)


def test_a_report_finished_after_the_deletion_is_not_saved(shop, monkeypatch):
    order = shop.paid_order()
    code = code_of(shop, order)
    maker = ReportMaker()

    def erase_first(*details):
        """The owner deletes the order while its report is written."""
        press(shop, code, "erase", sure="yes")
        return maker(*details)

    monkeypatch.setattr("vama_web.shop.create_report", erase_first)
    shop.client.post(f"{order}/report")
    assert maker.made == ["spouse"]
    db = sqlite3.connect(shop.database)
    assert db.execute("SELECT COUNT(*) FROM reports").fetchone() == (0,)
    db.close()


def test_the_next_backup_drops_copies_that_hold_deleted_details(
    shop, tmp_path
):
    from scripts import backup_database

    order = shop.paid_order()
    old = tmp_path / f"{Path(shop.database).stem}-2026-12-01-0315.db"
    old.write_bytes(b"an older copy")
    before = shop.now.timestamp() - 3600
    os.utime(old, (before, before))
    newer = tmp_path / f"{Path(shop.database).stem}-2026-12-08-0315.db"
    newer.write_bytes(b"made after the deletion")
    arguments = [str(shop.database), str(tmp_path), "--keep-days", "3650"]
    backup_database.main(arguments)
    assert old.exists() and newer.exists()
    press(shop, code_of(shop, order), "erase", sure="yes")
    time.sleep(0.01)
    backup_database.main(arguments)
    assert not old.exists() and newer.exists()


# --- The watch of the server -------------------------------------------------

def test_the_watch_reads_no_orders_that_are_not_there(tmp_path, shop):
    assert waiting_for_owner(tmp_path / "none.db", shop.now) == []
    empty = tmp_path / "empty.db"
    sqlite3.connect(empty).close()
    assert waiting_for_owner(empty, shop.now) == []
    broken = tmp_path / "broken.db"
    broken.write_bytes(b"not a database, but long enough to be read as one" * 9)
    assert "damaged" in waiting_for_owner(broken, shop.now)[0]
