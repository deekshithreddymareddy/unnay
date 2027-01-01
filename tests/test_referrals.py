"""Referral codes: a partner's link with ?ref=CODE, carried by the forms and a
first-party cookie, and saved on the order (vama_web/referrals.py).

The cookie is set only after the visitor sends a form, holds only the code,
and a code changes no price. Opened gifts and orders paid with a pack credit
bring no new money, so they save no code.
"""

import json
import sqlite3
from datetime import datetime, timezone

import pytest
from test_gifts import RecordingPayments, open_gift, paid_gift
from test_old_orders import BIRTH as OLD_BIRTH
from test_old_orders import OLD_SCHEMA, read_orders
from test_packs import paid_pack, use
from test_web_shop import BIRTH, Shop

from vama.reports import find_report
from vama_web.orders import OrderStore
from vama_web.payments import TestPayments
from vama_web.referrals import (
    REF_COOKIE, REF_DAYS, ReferralStore, main, read_ref_code,
)

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)


@pytest.fixture
def shop(database):
    """Gives the website with an empty database, test payments and two
    open codes and one closed one."""
    shop = Shop(database, RecordingPayments())
    codes = ReferralStore(database)
    assert codes.add("PRIYA", "Priya, Instagram", NOW)
    assert codes.add("SHAADI-2", "", NOW)
    assert codes.add("OLD", "", NOW)
    assert codes.close("OLD", NOW)
    return shop


def kundli_with(shop, code: str) -> str:
    """Sends the birth form with a referral code. Gives the kundli's
    address."""
    response = shop.client.post("/kundli", data=BIRTH | {"ref": code})
    assert response.status_code == 303
    return response.location


def order_from(shop, kundli: str, report: str = "spouse") -> str:
    """Takes a kundli's address. Orders a report from it. Gives the order's
    address."""
    token = kundli.rsplit("/", 1)[1]
    response = shop.client.post(
        "/order", data={"kundli": token, "report": report}
    )
    assert response.status_code == 303
    return response.location


def hidden_ref(page: str) -> list[str]:
    """Takes a page. Gives the values of its hidden referral fields."""
    found = []
    for part in page.split('<input type="hidden" name="ref" value="')[1:]:
        found.append(part.split('"')[0])
    return found


# --- Codes -----------------------------------------------------------------

def test_codes_are_short_plain_words():
    assert read_ref_code("PRIYA") == "PRIYA"
    assert read_ref_code(" priya ") == "PRIYA"
    assert read_ref_code("shaadi-2") == "SHAADI-2"
    for typed in ("", "AB", "-PRIYA", "PRIYA-", "PRI YA", "PRIYA!",
                  "A" * 21, "<script>", "x" * 500):
        assert read_ref_code(typed) == "", typed


def test_the_owner_adds_lists_and_closes_codes(database, capsys):
    assert main(["add", "priya", "Priya,", "Instagram"], database) == 0
    assert main(["add", "PRIYA", "someone else"], database) == 1
    assert main(["list"], database) == 0
    assert "PRIYA  open  Priya, Instagram" in capsys.readouterr().out
    assert main(["close", "Priya"], database) == 0
    assert main(["close", "PRIYA"], database) == 1
    assert main(["list"], database) == 0
    assert "PRIYA  closed" in capsys.readouterr().out
    # A closed code is never given to another partner.
    assert main(["add", "PRIYA"], database) == 1
    store = ReferralStore(database)
    assert not store.is_open("PRIYA") and not store.is_open("NOBODY")
    [referral] = store.all()
    assert referral.label == "Priya, Instagram" and not referral.is_open


def test_the_command_checks_what_it_is_given(database):
    assert main([], database) == 2
    assert main(["delete", "PRIYA"], database) == 2
    assert main(["add"], database) == 2
    assert main(["add", "no!"], database) == 2
    assert main(["close", "x"], database) == 2
    assert main(["list", "more"], database) == 2
    assert ReferralStore(database).all() == []


# --- Carrying the code ------------------------------------------------------

def test_a_link_puts_the_code_in_the_forms_but_sets_no_cookie(
    shop, any_three_on
):
    response = shop.client.get("/?ref=priya")
    assert hidden_ref(response.text) == ["PRIYA"]
    assert REF_COOKIE not in str(response.headers.getlist("Set-Cookie"))
    assert shop.client.get_cookie(REF_COOKIE) is None
    # The pages where a visitor can start carry it too.
    for path in ("/gift", "/gift/any-3", "/packs", "/guna-milan",
                 "/love-or-arranged"):
        page = shop.page(f"{path}?ref=PRIYA")
        assert hidden_ref(page) and set(hidden_ref(page)) == {"PRIYA"}, path
    assert 'href="/gift/any-3?ref=PRIYA"' in shop.page("/gift?ref=PRIYA")
    # Unknown and closed codes are ignored.
    for code in ("NOBODY", "OLD", "no!"):
        assert hidden_ref(shop.page(f"/?ref={code}")) == [], code
    assert hidden_ref(shop.page("/")) == []


def test_sending_a_form_keeps_the_code_and_the_order_saves_it(shop):
    response = shop.client.post("/kundli", data=BIRTH | {"ref": "priya"})
    assert response.status_code == 303
    cookie = [line for line in response.headers.getlist("Set-Cookie")
              if line.startswith(f"{REF_COOKIE}=")]
    assert len(cookie) == 1
    assert cookie[0].startswith(f"{REF_COOKIE}=PRIYA;")
    assert f"Max-Age={REF_DAYS * 24 * 3600}" in cookie[0]
    assert "HttpOnly" in cookie[0] and "SameSite=Lax" in cookie[0]
    # The kundli page and the order come later, without the code in the
    # form: the cookie brings it.
    order = order_from(shop, response.location)
    saved = shop.saved(order)
    assert saved.ref_code == "PRIYA"
    # A code changes no price.
    assert saved.amount == find_report("spouse").price
    assert shop.saved(shop.paid_order()).ref_code == "PRIYA"


def test_a_form_with_errors_keeps_the_code_but_sets_no_cookie(shop):
    response = shop.client.post(
        "/kundli", data=BIRTH | {"ref": "PRIYA", "year": ""}
    )
    assert response.status_code == 400
    assert hidden_ref(response.text) == ["PRIYA"]
    assert shop.client.get_cookie(REF_COOKIE) is None


def test_without_a_code_nothing_is_kept(shop):
    order = shop.order()
    assert shop.client.get_cookie(REF_COOKIE) is None
    assert shop.saved(order).ref_code == ""
    for code in ("NOBODY", "OLD"):
        order = order_from(shop, kundli_with(shop, code))
        assert shop.saved(order).ref_code == "", code
    assert shop.client.get_cookie(REF_COOKIE) is None


def test_the_latest_partner_counts_and_a_closed_code_stops(shop):
    kundli_with(shop, "PRIYA")
    kundli = kundli_with(shop, "SHAADI-2")
    assert shop.client.get_cookie(REF_COOKIE).value == "SHAADI-2"
    assert shop.saved(order_from(shop, kundli)).ref_code == "SHAADI-2"
    ReferralStore(shop.database).close("SHAADI-2", NOW)
    assert shop.saved(order_from(shop, kundli)).ref_code == ""
    # A changed cookie with a code that does not exist counts for nothing.
    shop.client.set_cookie(REF_COOKIE, "NOBODY")
    assert shop.saved(order_from(shop, kundli)).ref_code == ""


def test_the_cookie_is_secure_on_a_public_address(shop):
    response = shop.client.post(
        "/kundli", data=BIRTH | {"ref": "PRIYA"},
        base_url="https://localhost",
    )
    cookie = [line for line in response.headers.getlist("Set-Cookie")
              if line.startswith(f"{REF_COOKIE}=")]
    assert "Secure" in cookie[0]


def test_another_website_cannot_set_or_replace_the_cookie(shop):
    """Cookie stuffing: a page elsewhere makes the browser send a form or
    follow a link to us with its own code."""
    # The pages that do not check the form token, such as the return from
    # the payment company, never keep a code: not from the address, not
    # from a form.
    for endpoint in ("/order/anything/return?ref=PRIYA",
                     "/payment-notice?ref=PRIYA"):
        response = shop.client.post(endpoint, data={"ref": "PRIYA"})
        # Both answer without an error, which used to set the cookie.
        assert response.status_code in (204, 303), endpoint
        assert shop.client.get_cookie(REF_COOKIE) is None, endpoint
    # A code only in the address of a form that is sent does not count for
    # the cookie either: only the hidden field of our own forms does.
    response = shop.client.post("/kundli?ref=PRIYA", data=BIRTH)
    assert response.status_code == 303
    assert shop.client.get_cookie(REF_COOKIE) is None
    # So a partner's cookie cannot be replaced that way.
    kundli_with(shop, "PRIYA")
    shop.client.post("/order/anything/return?ref=SHAADI-2",
                     data={"ref": "SHAADI-2"})
    shop.client.post("/kundli?ref=SHAADI-2", data=BIRTH)
    assert shop.client.get_cookie(REF_COOKIE).value == "PRIYA"


def test_a_form_too_large_still_gets_its_page(shop):
    response = shop.client.post(
        "/kundli", data=BIRTH | {"ref": "PRIYA", "more": "x" * 300_000}
    )
    assert response.status_code == 413
    assert shop.client.get_cookie(REF_COOKIE) is None


# --- Which orders save it ---------------------------------------------------

def test_offers_keep_the_code_of_the_order_they_start_from(shop):
    order = order_from(shop, kundli_with(shop, "PRIYA"), "career")
    # Even if the cookie is gone by then.
    shop.client.delete_cookie(REF_COOKIE)
    pair = shop.client.post(f"{order}/second", data={"second": "yogas"})
    pair = pair.location.split("#")[0]
    assert shop.saved(pair).ref_code == "PRIYA"
    alone = shop.client.post(f"{pair}/second/remove").location.split("#")[0]
    assert shop.saved(alone).ref_code == "PRIYA"
    shop.client.post(shop.start(alone), data={"result": "paid"})
    shop.page(alone)
    shop.client.post(f"{alone}/report")
    upgrade = shop.client.post(f"{alone}/upgrade").location.split("#")[0]
    assert shop.saved(upgrade).ref_code == "PRIYA"


def test_gifts_and_packs_save_the_code_but_not_what_they_pay_for(shop):
    kundli_with(shop, "PRIYA")
    gift, code = paid_gift(shop)
    assert shop.saved(gift).ref_code == "PRIYA"
    opened = open_gift(shop, code).location
    assert shop.saved(opened).ref_code == ""
    pack, pack_code = paid_pack(shop)
    assert shop.saved(pack).ref_code == "PRIYA"
    order = shop.order()
    shop.answer(order)
    paid_by_credit = use(shop, order, pack_code).location
    assert shop.saved(paid_by_credit).from_pack
    assert shop.saved(paid_by_credit).ref_code == ""


# --- Old orders --------------------------------------------------------------

def test_old_orders_get_an_empty_code(database):
    db = sqlite3.connect(database)
    db.executescript(OLD_SCHEMA)
    db.execute(
        "INSERT INTO orders (token, product, amount, birth, created_at,"
        " paid_at) VALUES ('old-token', 'spouse', 9900, ?, ?, ?)",
        (json.dumps(OLD_BIRTH), "2026-11-01T10:00:00+00:00",
         "2026-11-01T10:00:00+00:00"),
    )
    db.commit()
    db.close()
    before = read_orders(database)
    store = OrderStore(database)
    OrderStore(database)
    db = sqlite3.connect(database)
    assert db.execute("SELECT ref_code FROM orders").fetchall() == [(None,)]
    db.close()
    assert read_orders(database) == before
    shop = Shop(database, TestPayments())
    assert store.get("old-token", shop.now).ref_code == ""
    assert "Payment received" in shop.page("/order/old-token")
