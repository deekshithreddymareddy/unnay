"""Gifts: the giver pays, the receiver enters their own birth details.

The giver never sees the receiver's birth details or reports. A gift opens
once, has no end date and can be refunded while it is unopened. Its price is
the price of the same reports bought for oneself (vama_web/offers.py).
"""

import json
import re
import sqlite3
from html import unescape
from io import BytesIO

import pytest
from pypdf import PdfReader
from test_old_orders import BIRTH as OLD_BIRTH
from test_old_orders import OLD_SCHEMA, read_orders
from test_web_shop import ANSWERS, CODE, Shop

from vama.reports import REPORTS, find_report
from vama_web.bundle import BUNDLE, BUNDLE_PRICE
from vama_web.gifts import (
    GIFT_LENGTH, NO_CHOICE, NOT_ADULT, gift_basket, gift_mail_text, main,
    new_gift_code, read_gift_code,
)
from vama_web.gifts_page import TOO_YOUNG
from vama_web.offers import ANY_THREE_PRICE
from vama_web.orders import OrderStore
from vama_web.payments import TestPayments

GIFT_CODE = r"GIFT-[2-9A-HJKMNP-TV-Z]{4}-[2-9A-HJKMNP-TV-Z]{4}-[2-9A-HJKMNP-TV-Z]{4}"
# Three dear reports and three cheap ones (see tests/test_offers.py).
DEAR = ["career", "spouse", "wealth"]
CHEAP = ["muhurta", "karmic", "numerology"]
# The receiver: another person than the one in BIRTH of tests/test_web_shop.
RECEIVER = {
    "day": "23", "month": "9", "year": "1991", "hour": "7", "minute": "15",
    "ampm": "AM", "place": "1259229",
}


class RecordingPayments(TestPayments):
    """Test payments that keep the description of every payment opened."""

    def __init__(self):
        """Starts without payments."""
        super().__init__()
        self.descriptions = []

    def start(self, order_code, amount, description, return_url):
        """Takes what TestPayments.start takes. Keeps the description."""
        self.descriptions.append(description)
        return super().start(order_code, amount, description, return_url)


class RecordingMailer:
    """Stands in for the mail account. Keeps what would have been sent."""

    def __init__(self):
        """Starts without messages."""
        self.sent = []

    def send(self, address, subject, text, now):
        """Takes what Mailer.send takes. Keeps the text."""
        self.sent.append(text)


@pytest.fixture
def shop(database):
    """Gives the website with an empty database and test payments."""
    return Shop(database, RecordingPayments())


def give(shop, report="spouse", picks=None) -> str:
    """Chooses a gift on /gift. Gives the address of the giver's order."""
    data = {"report": report}
    if picks:
        data["pick"] = picks
    response = shop.client.post("/gift/order", data=data)
    assert response.status_code == 303
    return response.location


def pay(shop, order: str) -> None:
    """Pays the giver's order with the pretend payment."""
    checkout = shop.client.post(f"{order}/pay").location
    shop.client.post(checkout, data={"result": "paid"})
    shop.page(order)  # the page asks the payment company, as a buyer's would
    assert shop.saved(order).paid


def gift_code_of(shop, order: str) -> str:
    """Takes the giver's order. Gives its gift code."""
    return shop.saved(order).gift_code


def open_gift(shop, code: str, **changes):
    """Opens a gift as the receiver. Gives the answer."""
    data = RECEIVER | {"adult": "yes"} | changes
    return shop.client.post(f"/gift/{code}", data=data)


def paid_gift(shop, report="spouse", picks=None) -> tuple[str, str]:
    """Gives the address of a paid gift's order and its gift code."""
    order = give(shop, report, picks)
    pay(shop, order)
    return order, gift_code_of(shop, order)


def ticked(page: str) -> int:
    """Takes a page. Gives how many boxes and buttons in it are ticked."""
    return len(re.findall(r"<input[^>]* checked", page))


def order_count(shop) -> int:
    """Gives how many orders the database has."""
    db = sqlite3.connect(shop.database)
    count = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    db.close()
    return count


# --- Codes and prices --------------------------------------------------------

def test_gift_codes_are_random_and_easy_to_type():
    codes = {new_gift_code() for _ in range(50)}
    assert len(codes) == 50
    for code in codes:
        assert re.fullmatch(GIFT_CODE, code)
        assert read_gift_code(code) == code
    code = "GIFT-7K3M-9QX2-ABCD"
    for typed in ("gift-7k3m-9qx2-abcd", "7K3M9QX2ABCD", " GIFT 7K3M 9QX2 ABCD ",
                  "GIFT–7K3M–9QX2–ABCD"):
        assert read_gift_code(typed) == code, typed
    # Too short, an order number, letters that are never used.
    for typed in ("", "GIFT-7K3M-9QX2", "VA-7K3M-9QX2", "GIFT-0K3M-9QX2-ABCD",
                  "GIFT-7K3M-9QX2-ABCDE", "x" * 500):
        assert read_gift_code(typed) == "", typed
    assert GIFT_LENGTH == 12


def test_a_gift_costs_what_the_same_reports_cost():
    for kind in REPORTS:
        basket, error = gift_basket(kind.id, [])
        assert error == "" and basket.amount == kind.price
        assert basket.report_ids == [kind.id]
    basket, _ = gift_basket("bundle", [])
    assert basket.amount == BUNDLE_PRICE == 199900
    assert basket.report_ids == [kind.id for kind in BUNDLE.reports]
    basket, _ = gift_basket("any3", DEAR)
    assert basket.amount == ANY_THREE_PRICE
    # Three cheap reports cost only their sum, as for oneself.
    basket, _ = gift_basket("any3", CHEAP)
    assert basket.amount == sum(find_report(i).price for i in CHEAP) == 99700
    assert gift_basket("", []) == (None, NO_CHOICE)
    assert gift_basket("nothing", []) == (None, NO_CHOICE)
    assert gift_basket("any3", DEAR[:2])[0] is None


# --- The whole way -----------------------------------------------------------

def test_giving_a_report_from_start_to_finish(shop):
    page = shop.page("/gift")
    assert "Give a report as a gift" in page
    # Nothing is chosen in advance, and the prices come before any detail.
    assert not ticked(page)
    assert "₹1,999" in page and "₹999" in page and "₹499" in page
    assert 'rel="canonical"' in page

    order = give(shop, "spouse")
    page = unescape(shop.page(order))
    assert f"Gift: {find_report('spouse').title}" in page
    assert "Pay ₹499" in page and "Test mode" in page
    # The gift's order has no birth details and asks for none.
    assert "Check the birth details" not in page
    assert 'name="day"' not in page
    saved = shop.saved(order)
    assert saved.is_gift and saved.birth == {} and not saved.paid
    assert re.fullmatch(CODE, saved.code)
    assert re.fullmatch(GIFT_CODE, saved.gift_code)
    # The gift code is only shown after the payment.
    assert saved.gift_code not in page

    pay(shop, order)
    assert shop.payments.descriptions[-1].startswith("Gift: ")
    page = unescape(shop.page(order))
    code = saved.gift_code
    assert "Your gift is ready to pass on" in page
    assert f"http://localhost/gift/{code}" in page
    assert code in page and "wa.me" in page
    # Nothing is written for the gift's own order.
    shop.client.post(f"{order}/report")
    assert shop.saved(order).reports == []

    # The receiver opens it with their own details.
    page = shop.page(f"/gift/{code}")
    assert "A gift for you" in page and 'name="adult"' in page
    assert not ticked(page)
    response = open_gift(shop, code, name="Meera")
    assert response.status_code == 303
    mine = response.location
    received = shop.saved(mine)
    assert received.paid and received.from_gift and not received.is_gift
    assert received.amount == 0 and received.report_ids == ["spouse"]
    assert received.birth["born"] == "23 September 1991, 7:15 AM"
    assert received.name == "Meera"
    assert re.fullmatch(CODE, received.code) and received.code != saved.code
    page = shop.page(mine)
    assert "This order is a gift" in page and "Payment received" in page
    shop.client.post(f"{mine}/report")
    assert shop.saved(mine).is_done
    page = shop.page(mine)
    assert "From your chart" in page
    # Nothing was paid for these birth details, so no upgrade is offered.
    assert 'id="upgrade"' not in page

    # The giver sees that it was opened, and nothing of the receiver.
    page = unescape(shop.page(order))
    assert "The gift has been opened" in page
    for private in ("23 September 1991", "7:15 AM", "Meera",
                    mine.rsplit("/", 1)[1], received.code, "From your chart"):
        assert private not in page, private
    # The gift link is no longer shown, and it opens nothing now.
    assert code not in page
    response = shop.client.get(f"/gift/{code}")
    assert response.status_code == 410
    assert "already been opened" in response.text


def test_a_gift_code_can_be_typed(shop):
    _, code = paid_gift(shop)
    typed = code.lower().replace("-", " ")
    response = shop.client.post("/gift/code", data={"code": typed})
    assert response.location == f"/gift/{code}"
    # A code in small letters in the address leads to the right one.
    assert shop.client.get(f"/gift/{code.lower()}").location == f"/gift/{code}"
    response = shop.client.post("/gift/code", data={"code": "hello"})
    assert response.status_code == 400
    assert "Please enter the gift code" in response.text
    assert 'value="hello"' in response.text
    # A well-made code that nobody bought.
    response = shop.client.get("/gift/GIFT-2222-3333-4444")
    assert response.status_code == 404
    assert "not known" in response.text
    assert shop.client.get("/gift/nothing").status_code == 404


def test_any_three_and_all_twelve_as_gifts(shop):
    page = shop.page("/gift/any-3")
    assert not ticked(page) and "Continue with these 3" in page
    response = shop.client.post(
        "/gift/order", data={"report": "any3", "pick": DEAR[:2]}
    )
    assert response.status_code == 400
    assert "Please tick exactly 3 reports" in response.text
    # The ticks stay.
    assert ticked(response.text) == 2

    order, code = paid_gift(shop, "any3", DEAR)
    assert shop.saved(order).amount == ANY_THREE_PRICE
    mine = open_gift(shop, code).location
    assert shop.saved(mine).report_ids == DEAR

    cheap = give(shop, "any3", CHEAP)
    page = unescape(shop.page(cheap))
    assert "Pay ₹997" in page
    assert "less than one by one" not in page

    order = give(shop, "bundle")
    assert "Pay ₹1,999" in shop.page(order)
    assert "less than one by one" in unescape(shop.page(order))
    pay(shop, order)
    mine = open_gift(shop, gift_code_of(shop, order)).location
    received = shop.saved(mine)
    assert received.report_ids == [kind.id for kind in BUNDLE.reports]
    assert received.product == "bundle" and received.amount == 0

    response = shop.client.post("/gift/order", data={"report": ""})
    assert response.status_code == 400 and NO_CHOICE in response.text


def test_the_receiver_must_be_an_adult_and_say_so(shop):
    order, code = paid_gift(shop)
    response = open_gift(shop, code, adult="")
    assert response.status_code == 400
    assert NOT_ADULT in response.text
    # What was typed stays, and the box stays empty.
    assert 'value="23"' in response.text
    assert 'name="adult" value="yes" required' in response.text
    assert 'value="yes" required aria-describedby="adult-error" aria-invalid="true">' in response.text

    response = open_gift(shop, code, year="2012")
    assert response.status_code == 400
    assert unescape(TOO_YOUNG) in unescape(response.text)

    response = open_gift(shop, code, name="Meera<1>")
    assert response.status_code == 400
    assert "English letters" in response.text
    # None of these opened the gift.
    assert not OrderStore(shop.database).gift_state(shop.saved(order)).opened
    assert open_gift(shop, code).status_code == 303


def test_a_gift_opens_once(shop):
    order, code = paid_gift(shop)
    first = open_gift(shop, code)
    assert first.status_code == 303
    count = order_count(shop)
    second = open_gift(shop, code, day="24")
    assert second.status_code == 410
    assert order_count(shop) == count
    store = OrderStore(shop.database)
    gift = shop.saved(order)
    assert store.open_gift(gift, {"born": "x"}, shop.now) is None
    assert store.gift_state(gift).opened


def test_an_unpaid_gift_cannot_be_opened(shop):
    order = give(shop)
    code = gift_code_of(shop, order)
    response = shop.client.get(f"/gift/{code}")
    assert response.status_code == 404
    assert "not ready yet" in response.text
    assert open_gift(shop, code).status_code == 404
    store = OrderStore(shop.database)
    assert store.open_gift(shop.saved(order), {}, shop.now) is None


def test_an_unopened_gift_can_be_refunded(shop):
    order, code = paid_gift(shop)
    store = OrderStore(shop.database)
    assert store.refund_gift(code, shop.now)
    # Only once.
    assert not store.refund_gift(code, shop.now)
    response = shop.client.get(f"/gift/{code}")
    assert response.status_code == 410 and "refunded" in response.text
    assert open_gift(shop, code).status_code == 410
    page = shop.page(order)
    assert "This gift was refunded" in page and code not in page

    # An opened gift and an unpaid one cannot be refunded.
    _, opened = paid_gift(shop)
    open_gift(shop, opened)
    assert not store.refund_gift(opened, shop.now)
    unpaid = gift_code_of(shop, give(shop))
    assert not store.refund_gift(unpaid, shop.now)
    assert not store.refund_gift("GIFT-2222-3333-4444", shop.now)


def test_the_refund_command_checks_its_words():
    """The command itself uses the real database, so only its checks run."""
    assert main([]) == 2
    assert main(["refund"]) == 2
    assert main(["delete", "GIFT-2222-3333-4444"]) == 2
    assert main(["refund", "not a code"]) == 2


# --- The gift's own order asks for nothing and writes nothing -----------------

def test_the_gift_order_never_asks_or_writes(shop):
    order = give(shop, "milan")
    # A report that needs a partner can be paid as a gift without one: the
    # receiver gives it.
    assert shop.client.get(f"{order}/details/partner").status_code == 404
    assert shop.client.post(
        f"{order}/details/partner", data=ANSWERS["partner"]
    ).status_code == 404
    count = order_count(shop)
    # No second report and no upgrade for an order without birth details.
    shop.client.post(f"{order}/second", data={"second": "spouse"})
    pay(shop, order)
    shop.client.post(f"{order}/upgrade")
    assert order_count(shop) == count
    assert shop.client.post(f"{order}/report").status_code == 303
    assert shop.saved(order).reports == []
    assert shop.client.get(f"{order}/report.pdf").status_code == 303
    assert shop.client.get(f"{order}/read/milan").status_code == 404

    # The receiver gives the partner's details on their own order, and is
    # told so before opening the gift.
    code = gift_code_of(shop, order)
    assert "also asks for what this report needs" in shop.page(f"/gift/{code}")
    assert "also asks" not in shop.page(f"/gift/{paid_gift(shop)[1]}")
    mine = open_gift(shop, code).location
    page = unescape(shop.page(mine))
    assert "needs an answer from you" in page
    # Spoken to the receiver, who ordered nothing: the first chart is theirs.
    gift_words = ("yours, from the details you entered when you opened the "
                  "gift, and your partner's")
    assert gift_words in page
    assert "the couple you are ordering for" not in page
    form = unescape(shop.page(f"{mine}/details/partner"))
    assert gift_words in form
    assert "The first chart is yours, from the details you entered" in form
    assert "the couple you are ordering for" not in form
    assert "your son or daughter" not in form
    assert "Count you as the" in form
    # A buyer's own order keeps the words for a buyer.
    bought = shop.order("milan")
    form = unescape(shop.page(f"{bought}/details/partner"))
    assert "the couple you are ordering for" in form
    assert "your son or daughter" in form and gift_words not in form
    # The first person is named by the birth date, so nobody mixes them up.
    born = re.search(r"written for <strong>([^<]+)</strong>",
                     shop.page(bought))[1]
    assert f"Count the person born {born} as the" in form
    shop.answer(mine)
    shop.client.post(f"{mine}/report")
    assert shop.saved(mine).is_done


def test_find_my_report_does_not_open_a_gift_by_date(shop):
    order, code = paid_gift(shop)
    number = shop.saved(order).code
    response = shop.client.post("/find-report", data={
        "order_number": number, "day": "1", "month": "1", "year": "2000",
    })
    assert response.status_code != 303
    # The receiver finds their own order with its number and birth date.
    mine = open_gift(shop, code).location
    response = shop.client.post("/find-report", data={
        "order_number": shop.saved(mine).code, "day": "23", "month": "9",
        "year": "1991",
    })
    assert response.location == mine


def test_the_email_has_the_gift_link_and_code(shop):
    order, code = paid_gift(shop)
    mailer = RecordingMailer()
    shop.app.config["MAILER"] = mailer
    page = shop.page(order)
    assert "Send me the links" in page
    response = shop.client.post(f"{order}/email", data={"email": "a@example.com"})
    assert response.status_code == 303
    text = mailer.sent[0]
    assert shop.saved(order).code in text
    assert f"http://localhost/gift/{code}" in text and f"Gift code: {code}" in text
    assert gift_mail_text("L", "C").startswith("\nGift link to pass on: L")


def test_no_gifts_while_nothing_is_on_sale(database):
    shop = Shop(database, None)
    for path in ("/gift/any-3", "/gift/GIFT-2222-3333-4444"):
        assert shop.client.get(path).status_code == 404, path
    page = shop.page("/gift")
    assert "Open a gift" in page and "noindex" in page
    assert "/gift/order" not in page and "₹" not in page
    assert shop.client.post("/gift/order", data={
        "report": "spouse"
    }).status_code == 404
    assert "Give a report as a gift" not in shop.page("/privacy")
    sitemap = shop.page("/sitemap.xml")
    assert "/gift" not in sitemap


def test_a_paid_gift_opens_while_nothing_is_on_sale(shop, database):
    order, code = paid_gift(shop)
    # The owner switches the payments off, for example after a problem.
    closed = Shop(database, None)
    assert "Your gift is ready to pass on" in closed.page(order)
    answer = closed.client.post("/gift/code", data={"code": code.lower()})
    assert answer.location == f"/gift/{code}"
    assert "A gift for you" in closed.page(f"/gift/{code}")
    mine = open_gift(closed, code)
    assert mine.status_code == 303
    assert closed.saved(mine.location).paid


def card_of(shop, order: str, **typed):
    """Sends the form of the gift card. Gives the answer."""
    return shop.client.post(f"{order}/gift-card.pdf", data=typed)


def test_the_gift_card_has_the_greeting_the_names_and_the_code(shop):
    order, code = paid_gift(shop)
    assert "A gift card to print or send" in shop.page(order)
    answer = card_of(shop, order, occasion="diwali", line="With love",
                     **{"to": "Asha  Example", "from": "Ravi Example"})
    assert answer.mimetype == "application/pdf"
    assert "no-store" in answer.headers["Cache-Control"]
    pages = PdfReader(BytesIO(answer.data)).pages
    assert len(pages) == 1
    assert pages[0].mediabox.width > pages[0].mediabox.height
    words = " ".join(pages[0].extract_text().split())
    for part in ("Happy Diwali", "For Asha Example", "With love",
                 "From Ravi Example", find_report("spouse").title, code,
                 "localhost/gift"):
        assert part in words, part


def test_an_empty_card_and_a_full_one(shop):
    order, code = paid_gift(shop, "bundle")
    words = PdfReader(BytesIO(card_of(shop, order).data)).pages[0]
    text = " ".join(words.extract_text().split())
    assert "A gift for you" in text and "12 personal reports" in text
    assert "For From" in text  # two lines to write on by hand
    full = card_of(shop, order, occasion="karwa-chauth", line="W" * 120,
                   **{"to": "W" * 40, "from": "W" * 40})
    assert full.mimetype == "application/pdf"


def test_the_gift_card_form_shows_its_errors(shop):
    order, code = paid_gift(shop)
    answer = card_of(shop, order, occasion="moon", line="x" * 121,
                     **{"to": "आशा"})
    assert answer.status_code == 400
    page = unescape(answer.text)
    assert "at most 120 letters" in page
    assert "Please use English letters here" in page
    assert "Send on WhatsApp" in page  # the rest of the page is still there


def test_no_card_without_a_gift_to_pass_on(shop):
    unpaid = give(shop)
    assert "gift-card.pdf" not in shop.page(unpaid)
    assert card_of(shop, unpaid).status_code == 303
    order, code = paid_gift(shop)
    open_gift(shop, code)
    assert "gift-card.pdf" not in shop.page(order)
    assert card_of(shop, order).status_code == 303
    bought = shop.order("spouse")
    assert card_of(shop, bought).status_code == 404
    assert card_of(shop, "/order/nothing").status_code == 404


def test_the_gift_page_is_listed_while_on_sale(shop):
    sitemap = shop.page("/sitemap.xml")
    assert "<loc>http://localhost/gift</loc>" in sitemap
    for path in ("/", "/privacy", "/terms", "/refund-policy"):
        assert 'href="/gift"' in shop.page(path), path
    assert "gift" in shop.page(shop.kundli())


def test_policies_explain_gifts(shop):
    privacy = unescape(shop.page("/privacy"))
    assert "If you give a report as a gift" in privacy
    assert "never the birth details or the reports" in privacy
    terms = unescape(shop.page("/terms"))
    assert "as a gift, at the same price" in terms
    assert "A gift opens once and has no end date." in terms
    refund = unescape(shop.page("/refund-policy"))
    assert "it has not been opened yet" in refund


# --- Old orders --------------------------------------------------------------

def test_old_orders_get_empty_gift_columns(database):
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
    db = sqlite3.connect(database)
    rows = db.execute(
        "SELECT gift_code, gift_of, gift_refunded_at FROM orders"
    ).fetchall()
    db.close()
    assert rows == [(None, None, None)] * 2
    assert read_orders(database) == before
    shop = Shop(database, TestPayments())
    order = store.get("paid-token", shop.now)
    assert not order.is_gift and not order.from_gift
    assert "Payment received" in shop.page("/order/paid-token")
