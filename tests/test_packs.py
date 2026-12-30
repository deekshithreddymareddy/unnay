"""Packs of report credits for astrologers and marriage bureaus.

A pack is paid once. Its code, entered on the order page of one report with
an unticked permission box, pays for that order with one credit. A Bureau
Pack only pays for the Kundli Matching Report. The orders a credit pays never
show the pack code, and keep the label of every other report.
"""

import json
import re
import sqlite3
from datetime import datetime, timezone
from html import unescape

import pytest
from test_gifts import (
    RecordingMailer, RecordingPayments, gift_code_of, give, ticked,
)
from test_gifts import pay as pay_gift
from test_old_orders import BIRTH as OLD_BIRTH
from test_old_orders import OLD_SCHEMA, read_orders
from test_web_shop import BIRTH, CODE, Shop

from vama.brand import SITE_NAME
from vama.reports import find_report
from vama_web.bundle import BUNDLE_PRICE
from vama_web.offers import (
    PACKS, Pack, credit_basket, find_pack, pack_basket, product_as_sold,
)
from vama_web.orders import OrderStore
from vama_web.packs import (
    ACCEPT, CLOSED, NO_CODE, NO_PACK, NO_PERMISSION, NOT_ACCEPTED, ONE_REPORT,
    PACK_LENGTH, PER_PERSON, PERMISSION, PERSON_LIMIT, STARTED, UNKNOWN_CODE, USED_UP, credit_error,
    main, new_pack_code, pack_mail_text, paise_text, read_pack_code,
    unused_refund,
)
from vama_web.payments import TestPayments

PACK_CODE = (
    r"PACK-[2-9A-HJKMNP-TV-Z]{4}-[2-9A-HJKMNP-TV-Z]{4}-[2-9A-HJKMNP-TV-Z]{4}"
)


@pytest.fixture
def shop(database):
    """Gives the website with an empty database and test payments."""
    return Shop(database, RecordingPayments())


def buy(shop, pack_id="pack25") -> str:
    """Chooses a pack on /packs. Gives the address of the pack's order."""
    response = shop.client.post(
        "/packs/order", data={"pack": pack_id, "accept": "yes"}
    )
    assert response.status_code == 303
    return response.location


def pay(shop, order: str) -> None:
    """Pays an order with the pretend payment."""
    checkout = shop.client.post(f"{order}/pay").location
    shop.client.post(checkout, data={"result": "paid"})
    shop.page(order)  # the page asks the payment company, as a buyer's would
    assert shop.saved(order).paid


def paid_pack(shop, pack_id="pack25") -> tuple[str, str]:
    """Gives the address of a paid pack's order and its pack code."""
    order = buy(shop, pack_id)
    pay(shop, order)
    return order, shop.saved(order).pack_code


def use(shop, order: str, code: str, **changes):
    """Pays an order with one credit. Gives the answer."""
    data = {"code": code, "permission": "yes"} | changes
    return shop.client.post(f"{order}/pack", data=data)


def order_count(shop) -> int:
    """Gives how many orders the database has."""
    db = sqlite3.connect(shop.database)
    count = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    db.close()
    return count


def pack_form(page: str) -> str:
    """Takes an order page. Gives its form for a pack code, or ""."""
    if 'id="pack-pay"' not in page:
        return ""
    return page.split('id="pack-pay"')[1].split("</section>")[0]


# --- Codes and prices --------------------------------------------------------

def test_pack_codes_are_random_and_easy_to_type():
    codes = {new_pack_code() for _ in range(50)}
    assert len(codes) == 50
    for code in codes:
        assert re.fullmatch(PACK_CODE, code)
        assert read_pack_code(code) == code
    code = "PACK-7K3M-9QX2-ABCD"
    for typed in ("pack-7k3m-9qx2-abcd", "7K3M9QX2ABCD", " PACK 7K3M 9QX2 ABCD "):
        assert read_pack_code(typed) == code, typed
    for typed in ("", "PACK-7K3M-9QX", "GIFT-7K3M-9QX2-ABCD", "VA-7K3M-9QX2",
                  "PACK-0K3M-9QX2-ABCD", "x" * 500):
        assert read_pack_code(typed) == "", typed
    assert PACK_LENGTH == 12


def test_the_packs_and_their_prices():
    """BUSINESS_PLAN.md 4.1: 25 for ₹999, 100 for ₹2,999, 50 matching for
    ₹2,499. All 12 Reports costs ₹1,999."""
    found = {pack.id: (pack.size, pack.price, pack.only) for pack in PACKS}
    assert found == {
        "pack25": (25, 99900, ""), "pack100": (100, 299900, ""),
        "bureau50": (50, 249900, "milan"),
    }
    assert [pack.each for pack in PACKS] == ["₹39.96", "₹29.99", "₹49.98"]
    for pack in PACKS:
        basket = pack_basket(pack.id)
        assert basket.product == pack.id and basket.amount == pack.price
        assert basket.reports == ()
        assert product_as_sold(pack.id, [pack.id], pack.price) == pack
    assert pack_basket("bundle") is None and find_pack("nothing") is None
    assert BUNDLE_PRICE == 199900
    credit = credit_basket(find_report("spouse"))
    assert credit.amount == 0 and credit.report_ids == ["spouse"]


def test_which_orders_a_credit_can_pay():
    astrologer, bureau = find_pack("pack25"), find_pack("bureau50")
    assert credit_error(astrologer, ["spouse"]) == ""
    assert credit_error(astrologer, ["milan"]) == ""
    assert credit_error(bureau, ["milan"]) == ""
    assert "only pays for the Kundli Matching Report" in credit_error(
        bureau, ["spouse"]
    )
    assert credit_error(astrologer, ["spouse", "career"]) == ONE_REPORT
    assert credit_error(astrologer, ["pack25"]) == ONE_REPORT


# --- The page /packs ---------------------------------------------------------

def test_the_packs_page_explains_and_sells(shop):
    page = unescape(shop.page("/packs"))
    assert "Report packs for astrologers and marriage bureaus" in page
    for price in ("₹999", "₹2,999", "₹2,499", "₹39.96", "₹29.99", "₹49.98"):
        assert price in page, price
    # Nothing is chosen or ticked in advance.
    assert not ticked(page)
    assert PERMISSION in page and ACCEPT in page
    for rule in ("written permission", f"prepared with {SITE_NAME}",
                 "remedies, gemstones, pujas", "Keep the code private",
                 "Not for hiring", "Credits do not expire"):
        assert rule in page, rule
    assert 'rel="canonical" href="http://localhost/packs"' in page
    # No savings against single prices are claimed.
    assert "less than" not in page

    response = shop.client.post("/packs/order", data={"pack": "pack25"})
    assert response.status_code == 400
    assert NOT_ACCEPTED in response.text
    # The choice stays, the box stays empty, and the page is not public.
    assert ticked(response.text) == 1
    assert 'rel="canonical"' not in response.text
    response = shop.client.post("/packs/order", data={"accept": "yes"})
    assert response.status_code == 400 and NO_PACK in response.text
    response = shop.client.post(
        "/packs/order", data={"pack": "bundle", "accept": "yes"}
    )
    assert response.status_code == 400
    assert order_count(shop) == 0


def test_the_packs_page_is_in_the_footer_and_sitemap(shop):
    sitemap = shop.page("/sitemap.xml")
    assert "<loc>http://localhost/packs</loc>" in sitemap
    for path in ("/", "/privacy", "/terms", shop.kundli()):
        page = shop.page(path)
        assert 'href="/packs">For astrologers and bureaus</a>' in page, path
    # Not pushed on normal buyers: the home and kundli pages have only the
    # footer link.
    assert shop.page("/").count('href="/packs"') == 1


# --- Buying a pack -----------------------------------------------------------

def test_buying_a_pack(shop):
    order = buy(shop, "pack25")
    saved = shop.saved(order)
    assert saved.is_pack and not saved.has_birth and saved.birth == {}
    assert saved.product == "pack25" and saved.amount == 99900
    assert re.fullmatch(CODE, saved.code)
    assert re.fullmatch(PACK_CODE, saved.pack_code)
    page = unescape(shop.page(order))
    assert "Astrologer Pack, 25 reports" in page and "Pay ₹999" in page
    assert "25 credits" in page and "₹39.96 a report" in page
    assert "Check the birth details" not in page
    # The code is only shown after the payment.
    assert saved.pack_code not in page

    pay(shop, order)
    assert shop.payments.descriptions[-1] == "Astrologer Pack, 25 reports"
    page = unescape(shop.page(order))
    assert saved.pack_code in page
    assert "25 of 25 credits left" in page
    assert "Reports made with this pack" in page and "None yet." in page
    # Nothing is written, asked or offered for the pack's own order.
    shop.client.post(f"{order}/report")
    assert shop.saved(order).reports == []
    count = order_count(shop)
    shop.client.post(f"{order}/upgrade")
    shop.client.post(f"{order}/second", data={"second": "spouse"})
    shop.client.post(f"{order}/pack", data={
        "code": saved.pack_code, "permission": "yes",
    })
    assert order_count(shop) == count
    assert shop.client.get(f"{order}/details/partner").status_code == 404
    assert not pack_form(page)


# --- Using a credit ------------------------------------------------------------

def test_paying_a_report_with_a_credit(shop):
    pack, code = paid_pack(shop)
    order = shop.order("spouse")
    page = unescape(shop.page(order))
    form = pack_form(page)
    assert "Pay with a pack code" in form and PERMISSION in form
    assert not ticked(form)
    # The normal payment stays first and open.
    assert page.index('id="pay"') < page.index('id="pack-pay"')

    count = order_count(shop)
    response = use(shop, order, code, permission="")
    assert response.status_code == 400
    assert NO_PERMISSION in unescape(response.text)
    assert 'value="' + code + '"' in response.text
    assert not ticked(pack_form(response.text))
    response = use(shop, order, "")
    assert response.status_code == 400 and NO_CODE in unescape(response.text)
    response = use(shop, order, code, name="Asha<1>")
    assert response.status_code == 400
    assert "English letters" in response.text
    assert order_count(shop) == count

    response = use(shop, order, code.lower().replace("-", ""), name="Asha Rao")
    assert response.status_code == 303
    mine = response.location
    made = shop.saved(mine)
    assert made.paid and made.from_pack and not made.is_pack
    assert made.amount == 0 and made.report_ids == ["spouse"]
    assert made.product == "spouse" and made.name == "Asha Rao"
    assert made.birth == shop.saved(order).birth
    assert made.code != shop.saved(order).code
    # The order the credit came from stays as it was.
    assert not shop.saved(order).paid
    assert shop.saved(order).amount == find_report("spouse").price

    page = unescape(shop.page(mine))
    assert "Payment received" in page and f"Prepared with {SITE_NAME}" in page
    assert code not in page
    shop.client.post(f"{mine}/report")
    made = shop.saved(mine)
    assert made.is_done
    page = unescape(shop.page(mine))
    assert made.report.label in page and f"Prepared with {SITE_NAME}" in page
    assert code not in page
    # Nothing was paid for these birth details, so no upgrade is offered.
    assert 'id="upgrade"' not in page

    page = unescape(shop.page(pack))
    assert "24 of 25 credits left" in page
    assert find_report("spouse").title in page and "For Asha Rao" in page
    assert made.code in page and mine in page


def test_the_day_of_a_credit_is_the_day_in_india(shop):
    pack, code = paid_pack(shop)
    # 01:00 on 11 December in India is 19:30 on 10 December UTC.
    shop.now = datetime(2026, 12, 10, 19, 30, tzinfo=timezone.utc)
    assert use(shop, shop.order("spouse"), code).status_code == 303
    page = unescape(shop.page(pack))
    assert "11 December 2026. Order number" in page
    assert "10 December 2026" not in page


def test_a_bureau_pack_pays_only_for_kundli_matching(shop):
    _, code = paid_pack(shop, "bureau50")
    spouse = shop.order("spouse")
    response = use(shop, spouse, code)
    assert response.status_code == 400
    assert "A Bureau Pack only pays for the Kundli Matching Report" in (
        unescape(response.text)
    )
    matching = shop.order("milan")
    # The partner's details (with their permission box) come first.
    response = use(shop, matching, code)
    assert response.status_code == 400
    assert "Please answer the question below before you pay" in response.text
    shop.answer(matching)
    response = use(shop, matching, code)
    assert response.status_code == 303
    made = shop.saved(response.location)
    assert made.paid and made.report_ids == ["milan"]
    # The partner's details come over from the order.
    assert made.extras == shop.saved(matching).extras
    assert made.extras["partner"]
    shop.client.post(f"{response.location}/report")
    assert shop.saved(response.location).is_done


def test_credits_run_out(shop):
    store = OrderStore(shop.database)
    token = store.create_pack(pack_basket("pack25"), 2, shop.now)
    pack = store.get(token, shop.now)
    store.mark_paid(pack, shop.now)
    code = pack.pack_code
    for _ in range(2):
        assert use(shop, shop.order("career"), code).status_code == 303
    count = order_count(shop)
    response = use(shop, shop.order("career"), code)
    assert response.status_code == 400 and USED_UP in response.text
    assert order_count(shop) == count + 1  # only the new unpaid order
    assert store.pack_state(store.get(token, shop.now)).left == 0
    # The store refuses too, as for two clicks at the same moment.
    order = store.get(shop.order("career").rsplit("/", 1)[1], shop.now)
    basket = credit_basket(find_report("career"))
    assert store.use_pack(pack, order, basket, shop.now) is None
    assert "Every credit has been used" in shop.page(f"/order/{token}")


def order_for(shop, report: str, **birth) -> str:
    """Makes a kundli with other birth details and orders one report for
    it. Gives the address of the order."""
    token = shop.kundli(**birth).rsplit("/", 1)[1]
    response = shop.client.post(
        "/order", data={"kundli": token, "report": report}
    )
    assert response.status_code == 303
    return response.location


def test_a_pack_pays_at_most_two_reports_for_one_person(shop):
    """A pack is for many people: it is never a cheaper way to buy All 12
    Reports for oneself."""
    assert PER_PERSON == 2
    _, code = paid_pack(shop)
    for report in ("career", "wealth"):
        assert use(shop, shop.order(report), code).status_code == 303
    count = order_count(shop)
    response = use(shop, shop.order("yogas"), code)
    assert response.status_code == 400 and PERSON_LIMIT in response.text
    assert order_count(shop) == count + 1  # only the new unpaid order
    # Another person's report still takes a credit.
    other = order_for(shop, "yogas", year="1990")
    assert use(shop, other, code).status_code == 303
    # The packs page states the rule before anyone pays.
    page = shop.page("/packs")
    assert "at most 2 reports about the same person" in page
    assert "at most 2 reports about the same person" in shop.page("/terms")


def test_closed_unpaid_and_unknown_packs(shop):
    pack, code = paid_pack(shop)
    store = OrderStore(shop.database)
    assert store.close_pack(code, shop.now)
    assert not store.close_pack(code, shop.now)
    response = use(shop, shop.order(), code)
    assert response.status_code == 400 and CLOSED in response.text
    page = shop.page(pack)
    assert "This pack is closed" in page and code not in page

    unpaid = buy(shop)
    unpaid_code = shop.saved(unpaid).pack_code
    assert not store.close_pack(unpaid_code, shop.now)
    response = use(shop, shop.order(), unpaid_code)
    assert response.status_code == 400 and UNKNOWN_CODE in response.text
    response = use(shop, shop.order(), "PACK-2222-3333-4444")
    assert response.status_code == 400 and UNKNOWN_CODE in response.text
    # A gift code is not a pack code.
    gift = give(shop)
    pay_gift(shop, gift)
    response = use(shop, shop.order(), gift_code_of(shop, gift))
    assert response.status_code == 400 and NO_CODE in response.text


def test_not_while_a_payment_is_open(shop):
    _, code = paid_pack(shop)
    order = shop.order("career")
    shop.client.post(f"{order}/pay")
    page = shop.page(order)
    assert "Continue payment" in page and "Pay with a pack code" not in page
    response = use(shop, order, code)
    assert response.status_code == 400 and STARTED in unescape(response.text)
    # After a failed payment it can be used.
    failed = shop.order("career")
    checkout = shop.client.post(f"{failed}/pay").location
    shop.client.post(checkout, data={"result": "failed"})
    assert use(shop, failed, code).status_code == 303


def test_only_orders_of_one_report_take_a_credit(shop):
    _, code = paid_pack(shop)
    kundli = shop.kundli().rsplit("/", 1)[1]
    several = [
        shop.client.post(
            "/order", data={"kundli": kundli, "report": "bundle"}
        ).location,
        shop.client.post("/order", data={
            "kundli": kundli, "report": "any3",
            "pick": ["spouse", "career", "wealth"],
        }).location,
        shop.client.post(
            f"{shop.order('career')}/second", data={"second": "yogas"}
        ).location.split("#")[0],
        give(shop),
    ]
    for order in several:
        assert "Pay with a pack code" not in shop.page(order), order
        count = order_count(shop)
        assert use(shop, order, code).status_code == 303
        assert order_count(shop) == count
        assert not shop.saved(order).paid
    paid = shop.paid_order("spouse")
    assert "Pay with a pack code" not in shop.page(paid)


def test_the_email_has_the_pack_code(shop):
    pack, code = paid_pack(shop)
    use(shop, shop.order(), code)
    mailer = RecordingMailer()
    shop.app.config["MAILER"] = mailer
    assert "Send me the link and code" in shop.page(pack)
    response = shop.client.post(f"{pack}/email", data={"email": "a@example.com"})
    assert response.status_code == 303
    text = mailer.sent[0]
    assert shop.saved(pack).code in text
    assert f"Pack code: {code}" in text and "Credits left: 24" in text
    assert pack_mail_text("C", 3).startswith("\nPack code: C\nCredits left: 3")


def test_find_my_report_does_not_open_a_pack(shop):
    pack, code = paid_pack(shop)
    response = shop.client.post("/find-report", data={
        "order_number": shop.saved(pack).code, "day": "1", "month": "1",
        "year": "2000",
    })
    assert response.status_code != 303
    # An order paid with a credit is found with its own birth date.
    mine = use(shop, shop.order(), code).location
    response = shop.client.post("/find-report", data={
        "order_number": shop.saved(mine).code, "day": BIRTH["day"],
        "month": BIRTH["month"], "year": BIRTH["year"],
    })
    assert response.location == mine


def test_no_packs_while_nothing_is_on_sale(database):
    shop = Shop(database, None)
    assert shop.client.get("/packs").status_code == 404
    assert shop.client.post("/packs/order", data={
        "pack": "pack25", "accept": "yes",
    }).status_code == 404
    assert "For astrologers and bureaus" not in shop.page("/")
    assert "/packs" not in shop.page("/sitemap.xml")


def test_policies_explain_packs(shop):
    terms = unescape(shop.page("/terms"))
    assert "Report packs for astrologers and bureaus" in terms
    assert PERMISSION in terms
    assert "remedies, gemstones, pujas or any other paid fix" in terms
    assert "Astrologer Pack, 25 reports for ₹999" in terms
    assert "Bureau Pack, 50 Kundli Matching reports for ₹2,499." in terms
    privacy = unescape(shop.page("/privacy"))
    assert "If you buy a report pack" in privacy
    assert "never show the pack code" in privacy
    refund = unescape(shop.page("/refund-policy"))
    assert "none of its credits has been used yet" in refund


def test_every_page_says_what_a_closed_pack_refunds(shop):
    """A pack closed for breaking its rules refunds its unused credits, and
    the buyer is told so before buying."""
    page = unescape(shop.page("/packs"))
    # A claim that was not true: a credit pays for any report, so a pack can
    # also be cheaper for one person's own chart.
    assert "only worth it" not in page
    rule = page.split("Closing a pack.")[1].split("</li>")[0]
    assert "refund the credits not yet used" in rule
    assert ("10 unused credits of the Astrologer Pack, 25 reports come to "
            "₹399.60") in rule
    terms = unescape(shop.page("/terms"))
    assert "we refund the credits not yet used, each at the price paid"         in terms
    refund = unescape(shop.page("/refund-policy"))
    assert "You get part of the money back if" in refund
    assert "we close your report pack because its rules were broken"         in refund


def test_the_refund_of_unused_credits_is_a_plain_share():
    assert unused_refund(99900, 25, 25) == 99900
    assert unused_refund(99900, 25, 10) == 39960
    assert unused_refund(299900, 100, 1) == 2999
    assert unused_refund(249900, 50, 49) == 244902
    assert unused_refund(99900, 25, 0) == 0
    assert unused_refund(99900, 0, 3) == 0
    # Never more than was paid.
    assert unused_refund(99900, 25, 30) == 99900
    assert paise_text(39960) == "₹399.60"
    assert paise_text(99900) == "₹999"
    assert paise_text(299905) == "₹2,999.05"


def test_the_close_command_closes_and_names_the_refund(shop, capsys):
    pack, code = paid_pack(shop)
    for year in ("1990", "1991", "1992"):  # three people
        order = order_for(shop, "career", year=year)
        assert use(shop, order, code).status_code == 303
    assert main(["close", code.lower()], shop.database, shop.now) == 0
    out = capsys.readouterr().out
    assert f"{code} is closed" in out
    assert "22 of 25 credits were not used" in out
    assert "Refund ₹879.12 of the ₹999 paid" in out
    assert OrderStore(shop.database).pack_state(shop.saved(pack)).closed
    # Closing again, or an unknown or unpaid pack, changes nothing.
    assert main(["close", code], shop.database, shop.now) == 1
    assert main(["close", "PACK-2222-3333-4444"], shop.database,
                shop.now) == 1
    unpaid = shop.saved(buy(shop)).pack_code
    assert main(["close", unpaid], shop.database, shop.now) == 1


def test_the_close_command_checks_its_words():
    """The command itself uses the real database, so only its checks run."""
    assert main([]) == 2
    assert main(["close"]) == 2
    assert main(["delete", "PACK-2222-3333-4444"]) == 2
    assert main(["close", "not a code"]) == 2


# --- Old orders --------------------------------------------------------------

def test_old_orders_get_empty_pack_columns(database):
    """A file from before order numbers, with an unpaid and a paid order."""
    db = sqlite3.connect(database)
    db.executescript(OLD_SCHEMA)
    for token, paid_at in (("unpaid-token", None),
                           ("paid-token", "2026-11-01T10:00:00+00:00")):
        db.execute(
            "INSERT INTO orders (token, product, amount, birth, created_at,"
            " paid_at) VALUES (?, 'spouse', 9900, ?, ?, ?)",
            (token, json.dumps(OLD_BIRTH), "2026-11-01T10:00:00+00:00",
             paid_at),
        )
    db.commit()
    db.close()
    before = read_orders(database)
    store = OrderStore(database)
    # Opening the file again changes nothing.
    OrderStore(database)
    db = sqlite3.connect(database)
    rows = db.execute(
        "SELECT pack_code, pack_size, pack_closed_at, paid_by_pack"
        " FROM orders"
    ).fetchall()
    db.close()
    assert rows == [(None, None, None, None)] * 2
    assert read_orders(database) == before
    shop = Shop(database, TestPayments())
    order = store.get("paid-token", shop.now)
    assert not order.is_pack and not order.from_pack and order.has_birth
    assert "Payment received" in shop.page("/order/paid-token")
    assert "Pay with a pack code" in shop.page("/order/unpaid-token")


def test_a_pack_keeps_its_id_after_the_file_is_opened_again(shop):
    """An old file update fills empty report_ids with the product."""
    order = buy(shop)
    OrderStore(shop.database)
    saved = shop.saved(order)
    assert saved.report_ids == ["pack25"] and saved.is_pack
    assert isinstance(product_as_sold(saved.product, saved.report_ids,
                                      saved.amount), Pack)
