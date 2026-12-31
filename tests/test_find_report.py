"""Find my report: right details lead to the order, all others to one text."""

import logging
import re
import sqlite3
import threading
from datetime import timedelta
from html import unescape

import pytest
from test_web_shop import CODE, Shop

from vama_web.find_report import MOST_WRONG_TRIES, TRIES_WINDOW
from vama_web.order_code import ALPHABET, new_code, read_code
from vama_web.payments import TestPayments, new_txnid
from vama_web.rate_limit import DEFAULT_LIMITS, WINDOW

BORN = {"day": "1", "month": "6", "year": "1995"}
NOT_FOUND = "We could not find a paid order with these details."


@pytest.fixture
def shop(database):
    """Gives the website with an empty database and test payments."""
    return Shop(database, TestPayments())


def ask(shop, code, address="10.0.0.1", **changes):
    """Sends the form from an internet address. Gives the answer."""
    return shop.client.post(
        "/find-report", data={"order_number": code} | BORN | changes,
        environ_base={"REMOTE_ADDR": address},
    )


def answer_text(response) -> str:
    """Takes a page. Gives its main part without what the visitor typed."""
    main = response.text.split("<main")[1].split("</main>")[0]
    main = re.sub(r'name="csrf_token" value="[^"]*"', "", main)
    main = re.sub(r' value="[^"]*"( selected)?', "", main)
    return " ".join(main.split())


# --- The order number ------------------------------------------------------

def test_order_numbers_have_no_lookalikes():
    assert len(ALPHABET) == len(set(ALPHABET)) == 30
    assert not set("0O1ILU") & set(ALPHABET)
    codes = {new_code() for _ in range(500)}
    assert len(codes) == 500
    for code in codes:
        assert re.fullmatch(CODE, code)
        assert read_code(code) == code


@pytest.mark.parametrize("typed", [
    "VA-7K3M-9QX2", "va-7k3m-9qx2", "7K3M9QX2", " 7k3m 9qx2 ", "VA7K3M9QX2",
    "va 7k3m–9qx2", "7K3M-9QX2",
])
def test_order_number_can_be_typed_in_many_ways(typed):
    assert read_code(typed) == "VA-7K3M-9QX2"


def test_order_number_that_begins_with_va():
    assert read_code("VA-VA3M-9QX2") == "VA-VA3M-9QX2"
    assert read_code("va3m9qx2") == "VA-VA3M-9QX2"


@pytest.mark.parametrize("typed", [
    "Order number VA-7K3M-9QX2.", "#VA-7K3M-9QX2", "(va–7k3m–9qx2)",
])
def test_words_around_a_copied_number_do_not_matter(typed):
    assert read_code(typed) == "VA-7K3M-9QX2"


def test_the_number_of_a_payment_gives_its_order_number():
    """PayU knows a payment by the order number with 12 letters behind it. A
    buyer who lost the page may have only that number, in a message."""
    code = new_code()
    number = new_txnid(code)
    assert number.startswith(code) and len(number) == 25
    for typed in (number, number.lower(), number.replace("-", ""),
                  f"{number}."):
        assert read_code(typed) == code
    assert read_code(number[:-1]) == read_code(number + "A") == ""


def test_nothing_is_guessed_between_two_numbers():
    assert read_code("VA-7K3M-9QX2 VA-7K3M-9QX3") == ""


@pytest.mark.parametrize("typed", [
    "", "VA", "1", "VA-7K3M-9QX", "VA-7K3M-9QX22", "VA-7K3M-9QXO", "x" * 9999,
    "VA-7K3M-9QX2' OR 1=1", "%%%%%%%%", "________",
])
def test_bad_order_numbers(typed):
    assert read_code(typed) == ""


@pytest.mark.parametrize("field", ["day", "month", "year"])
@pytest.mark.parametrize("typed", ["", "0", "-1", "٣", "x", "9" * 40])
def test_bad_birth_dates_get_the_usual_answer(shop, field, typed):
    """A number with 40 digits once ended in a server error."""
    details = {"order_number": "VA-7K3M-9QX2", "day": "1", "month": "6",
               "year": "1995", field: typed}
    answer = shop.client.post("/find-report", data=details)
    assert answer.status_code == 400
    assert "We could not find a paid order" in answer.text


# --- Right details ---------------------------------------------------------

def test_the_right_details_lead_to_the_order(shop):
    order = shop.paid_order()
    code = shop.saved(order).code
    page = shop.page("/find-report")
    assert 'action="/find-report"' in page and "Find my report" in page
    for typed in (code, code.lower(), code[3:].replace("-", ""),
                  new_txnid(code)):
        response = ask(shop, typed)
        assert (response.status_code, response.location) == (303, order)
    response = ask(shop, code, day="01", month="06")
    assert response.location == order


def test_the_bundle_is_found_too(shop):
    order = shop.paid_order("bundle")
    assert ask(shop, shop.saved(order).code).location == order


# --- Everything else gives the same answer ---------------------------------

def test_wrong_details_all_look_the_same(shop):
    paid = shop.saved(shop.paid_order()).code
    unpaid = shop.saved(shop.order()).code
    unknown = new_code()
    answers = [
        ask(shop, paid, day="2"), ask(shop, paid, year="1994"),
        ask(shop, unknown), ask(shop, unpaid), ask(shop, unpaid, day="2"),
        ask(shop, "nonsense"), ask(shop, ""), ask(shop, paid, day="31"),
        ask(shop, paid, year="x"), ask(shop, paid, year=""),
    ]
    texts = set()
    for response in answers:
        assert response.status_code == 400
        assert NOT_FOUND in response.text
        assert "Location" not in response.headers
        texts.add(answer_text(response))
    assert len(texts) == 1


def test_typed_text_is_shown_again_harmlessly(shop):
    typed = '"><script>alert(1)</script>'
    response = ask(shop, typed, day='"><b>')
    assert "<script>alert" not in response.text and "<b>" not in response.text
    assert f'value="{typed}"' in unescape(response.text)


def test_nothing_typed_is_in_an_address_or_the_log(shop, caplog):
    caplog.set_level(logging.DEBUG)
    order = shop.paid_order()
    code = shop.saved(order).code
    caplog.clear()
    for response in (ask(shop, code), ask(shop, code, day="2")):
        location = response.headers.get("Location", "")
        assert code not in location and "1995" not in location
        assert "noindex" in shop.page(order)
    for text in (code, code[3:], "1995"):
        assert text not in caplog.text


# --- Limits ----------------------------------------------------------------

def test_limit_per_internet_address(shop):
    code = shop.saved(shop.paid_order()).code
    assert DEFAULT_LIMITS["check_find_report"] == 10
    for _ in range(10):
        assert ask(shop, new_code()).status_code == 400
    response = ask(shop, code)
    assert response.status_code == 429
    assert "Please wait 10 minutes" in response.text
    # Opening the empty form is not a try.
    assert shop.client.get("/find-report").status_code == 200
    assert ask(shop, code, address="10.0.0.2").status_code == 303
    shop.now += WINDOW
    assert ask(shop, code).status_code == 303


def test_limit_per_order_number_whatever_the_address(shop):
    order = shop.paid_order()
    code = shop.saved(order).code
    for number in range(MOST_WRONG_TRIES):
        address = f"10.0.1.{number}"
        # Written in another way each time, but still the same number.
        typed = code.lower() if number % 2 else code
        assert ask(shop, typed, address, day="2").status_code == 400
    # Now even the right date gives the same text as a wrong one.
    closed = ask(shop, code, "10.0.2.1")
    assert closed.status_code == 400
    unknown = ask(shop, new_code(), "10.0.2.2")
    assert answer_text(closed) == answer_text(unknown)
    # A restart changes nothing, and other orders are not affected.
    again = Shop(shop.database, TestPayments())
    assert ask(again, code, "10.0.2.3").status_code == 400
    other = shop.paid_order()
    assert ask(shop, shop.saved(other).code, "10.0.2.4").location == other
    # The private link works all the time.
    assert shop.client.get(order).status_code == 200

    shop.now += TRIES_WINDOW
    assert ask(shop, code, "10.0.2.5").location == order


def test_right_tries_are_not_counted(shop):
    order = shop.paid_order()
    code = shop.saved(order).code
    for number in range(MOST_WRONG_TRIES * 3):
        response = ask(shop, code, f"10.0.3.{number}")
        assert response.location == order
    for number in range(MOST_WRONG_TRIES - 1):
        ask(shop, code, f"10.0.4.{number}", day="2")
    assert ask(shop, code, "10.0.5.1").location == order
    ask(shop, code, "10.0.5.2", day="2")
    assert ask(shop, code, "10.0.5.3").status_code == 400


def test_unknown_numbers_are_closed_in_the_same_way(shop):
    """Otherwise the limit itself would show which numbers exist."""
    code = new_code()
    for number in range(MOST_WRONG_TRIES + 2):
        ask(shop, code, f"10.0.6.{number}")
    db = sqlite3.connect(shop.database)
    count = db.execute("SELECT COUNT(*) FROM find_tries").fetchone()[0]
    db.close()
    assert count == MOST_WRONG_TRIES


def test_many_guesses_at_the_same_moment(shop):
    """Every day of June from its own address. Only five may be looked at."""
    code = shop.saved(shop.paid_order()).code
    ready = threading.Barrier(20)
    found = []

    def guess(day):
        client = shop.app.test_client()
        ready.wait(10)
        response = client.post(
            "/find-report",
            data={"order_number": code} | BORN | {"day": str(day)},
            environ_base={"REMOTE_ADDR": f"10.1.0.{day}"},
        )
        found.append(response.status_code)

    guesses = [
        threading.Thread(target=guess, args=(day,)) for day in range(2, 22)
    ]
    for thread in guesses:
        thread.start()
    for thread in guesses:
        thread.join(20)
    assert found == [400] * 20
    db = sqlite3.connect(shop.database)
    count = db.execute("SELECT COUNT(*) FROM find_tries").fetchone()[0]
    db.close()
    assert count == MOST_WRONG_TRIES


def test_old_tries_are_forgotten(shop):
    ask(shop, new_code())
    shop.now += TRIES_WINDOW + timedelta(seconds=1)
    ask(shop, new_code())
    db = sqlite3.connect(shop.database)
    count = db.execute("SELECT COUNT(*) FROM find_tries").fetchone()[0]
    db.close()
    assert count == 1


def test_page_stays_when_nothing_is_on_sale(database):
    from vama_web import create_app

    client = create_app({"ORDERS_DB": database}).test_client()
    assert client.get("/find-report").status_code == 200
