"""The offers: Any 3 Reports, a second report at checkout, the upgrade.

Every price is calculated in vama_web/offers.py. A saving is only ever the
plain sum of today's single prices minus the price, and an order never changes
after it was made: adding or removing a report makes a new order.
"""

import re
import sqlite3
from dataclasses import replace
from datetime import datetime, timezone
from html import unescape

import pytest
from test_web_shop import ANSWERS, ReportMaker, Shop

from vama.reports import REPORTS, find_report
from vama_web.bundle import BUNDLE, BUNDLE_ID, rupees_text
from vama_web.offers import (
    ANY_THREE, ANY_THREE_ID, ANY_THREE_PRICE, SECOND_ID,
    UPGRADE_ID, any_three_basket, card_basket, cheaper_basket, find_product,
    product_as_sold, read_picks, second_amount, second_choices, upgrade_offer,
    with_second_basket, without_second_basket,
)
from vama_web.orders import OrderStore
from vama_web.payments import TestPayments

# What all 13 reports cost in the New Year offer (conftest.py sets the day).
OFFER_PRICE = 99900

ALL_IDS = [kind.id for kind in REPORTS]
# Three reports for Any 3, in the order of the shop: ₹297 one by one.
THREE = ["career", "spouse", "wealth"]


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


class RecordingMailer:
    """Stands in for the mail account. Keeps what would have been sent."""

    def __init__(self):
        """Starts without messages."""
        self.sent = []

    def send(self, address, subject, text, now):
        """Takes what Mailer.send takes. Keeps the text."""
        self.sent.append(text)


def kundli_token(shop, **changes) -> str:
    """Makes a free kundli. Gives its secret token."""
    return shop.kundli(**changes).rsplit("/", 1)[1]


def pick(shop, token: str, ids: list[str]):
    """Sends the page of Any 3 with these reports ticked. Gives the answer."""
    return shop.client.post("/order", data={
        "kundli": token, "report": ANY_THREE_ID, "pick": ids,
    })


def order_count(shop) -> int:
    """Gives how many orders the database has."""
    with sqlite3.connect(shop.database) as db:
        count = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    db.close()
    return count


def saved_rows(shop) -> list[tuple]:
    """Gives what every order saved: token, product, report ids and amount."""
    with sqlite3.connect(shop.database) as db:
        rows = db.execute(
            "SELECT token, product, report_ids, amount, paid_at FROM orders"
            " ORDER BY number"
        ).fetchall()
    db.close()
    return rows


def pay(shop, order: str) -> None:
    """Pays an order. Its page then sees the payment, as a buyer's would."""
    shop.client.post(shop.start(order), data={"result": "paid"})
    assert "Payment received" in shop.page(order)


def finished(shop, report="spouse") -> str:
    """Gives the address of a paid order whose reports are all written.

    A report that could not be written is stood in for by a copy of one
    that was, so these tests do not depend on how each report is written.
    """
    order = shop.paid_order(report)
    write_all(shop, order)
    return order


def write_all(shop, order: str) -> None:
    """Writes the reports of a paid order. See finished."""
    shop.answer(order)
    shop.client.post(f"{order}/report")
    saved = shop.saved(order)
    for kind in saved.missing:
        copy = replace(saved.reports[0], report_id=kind.id, title=kind.title)
        OrderStore(shop.database).save_report(saved, copy)
    assert shop.saved(order).is_done


def watch_payments(shop, monkeypatch) -> list[tuple]:
    """Records the amount and the title of every payment that is opened."""
    started = []
    start = shop.payments.start

    def watch(code, amount, title, return_url):
        started.append((amount, title))
        return start(code, amount, title, return_url)

    monkeypatch.setattr(shop.payments, "start", watch)
    return started


# --- The prices --------------------------------------------------------------

def test_prices_are_in_paise_and_the_saving_is_a_plain_sum():
    assert {kind.price for kind in REPORTS} == {9900}
    assert BUNDLE.price == OFFER_PRICE
    # Three reports cost less one by one, so that is the price.
    three = any_three_basket(tuple(find_report(i) for i in THREE))
    assert three.amount == three.one_by_one == 29700 and three.saving == 0
    with pytest.raises(ValueError):
        any_three_basket((REPORTS[0], REPORTS[0], REPORTS[1]))


def test_any_three_is_offered_only_while_it_saves_money(any_three_on):
    assert ANY_THREE.is_offered and find_product(ANY_THREE_ID) is ANY_THREE
    three = any_three_basket(tuple(find_report(i) for i in THREE))
    assert three.amount == 24900 and three.saving == 4800
    for price, offered in ((29600, True), (29700, False), (99900, False)):
        vars(ANY_THREE)["price"] = price
        assert ANY_THREE.is_offered is offered


def test_today_any_three_is_nowhere(shop):
    """At ₹99 a report, ₹999 for three would be a bad buy."""
    assert ANY_THREE_PRICE == 99900 and not ANY_THREE.is_offered
    token = kundli_token(shop)
    for address in ("/", f"/kundli/{token}", "/gift", "/terms", "/packs"):
        page = unescape(shop.page(address))
        assert "Any 3" not in page and "any3" not in page, address
    # Old links lead to the reports, and a saved form orders nothing.
    answer = shop.client.get(f"/kundli/{token}/any-3")
    assert answer.location == f"/kundli/{token}#reports"
    assert shop.client.get("/gift/any-3").location == "/gift"
    assert pick(shop, token, THREE).status_code == 404
    assert shop.client.post(
        "/gift/order", data={"report": ANY_THREE_ID, "pick": THREE}
    ).status_code == 400
    assert order_count(shop) == 0


def test_what_can_be_ticked():
    kinds, error = read_picks(["wealth", "spouse", "career"])
    # In the order of the shop, whatever order they were ticked in.
    assert [kind.id for kind in kinds] == ["career", "spouse", "wealth"]
    assert error == ""
    for picked, expected in (
        ([], "None is ticked."),
        (["spouse"], "You ticked 1."),
        (["spouse", "spouse", "career"], "You ticked 2."),
        (["spouse", "career", "wealth", "love"], "You ticked 4."),
        (["spouse", "career", "luck"], "not on sale"),
    ):
        kinds, error = read_picks(picked)
        assert kinds == () and expected in error


def test_the_cards_and_their_baskets():
    assert find_product(ANY_THREE_ID) is None
    assert find_product(BUNDLE_ID) is BUNDLE
    assert find_product("spouse") is find_report("spouse")
    assert find_product("luck") is None
    assert card_basket(ANY_THREE_ID) is None and card_basket("luck") is None
    assert card_basket("love").amount == find_report("love").price
    everything = card_basket(BUNDLE_ID)
    assert everything.report_ids == ALL_IDS
    assert everything.amount == OFFER_PRICE


def test_second_report_rules():
    spouse = find_report("spouse")
    choices = second_choices("spouse", ["spouse"])
    assert len(choices) == len(REPORTS) - 1 and spouse not in choices
    # Only an order of one report alone.
    assert second_choices(BUNDLE_ID, ALL_IDS) == []
    assert second_choices(ANY_THREE_ID, THREE) == []
    assert second_choices(SECOND_ID, ["spouse", "love"]) == []
    pair = with_second_basket("spouse", ["spouse"], "muhurta")
    assert pair.product == SECOND_ID
    assert pair.report_ids == ["spouse", "muhurta"]
    assert pair.amount == 9900 + 9900
    assert with_second_basket("spouse", ["spouse"], "spouse") is None
    assert with_second_basket("spouse", ["spouse"], "luck") is None
    alone = without_second_basket(SECOND_ID, ["spouse", "muhurta"])
    assert alone.product == "spouse" and alone.amount == 9900
    assert without_second_basket("spouse", ["spouse"]) is None
    # What the second one cost in an order of today and in an earlier one.
    assert second_amount(19800) == 9900
    assert second_amount(39800) == 19900
    for first in (29900, 39900, 49900, 59900, 69900):
        assert second_amount(first + 29900) == 29900


def test_an_unpaid_order_can_move_to_a_lower_price():
    assert cheaper_basket("career", 69900).amount == 9900
    assert cheaper_basket(BUNDLE_ID, 199900).amount == OFFER_PRICE
    assert cheaper_basket("career", 9900) is None
    assert cheaper_basket(BUNDLE_ID, 29900) is None  # an earlier, lower price
    for product in (SECOND_ID, UPGRADE_ID, ANY_THREE_ID, "gift", "pack25"):
        assert cheaper_basket(product, 999900) is None


def test_upgrade_price():
    offer = upgrade_offer(9900, {"spouse"})
    assert offer.basket.product == UPGRADE_ID
    assert offer.basket.amount == OFFER_PRICE - 9900 == 90000
    assert offer.count == 12 and "spouse" not in offer.basket.report_ids
    assert offer.basket.saving == (128700 - 9900) - 90000
    assert offer.already_paid == 9900 and offer.full_price == OFFER_PRICE
    # Not at 0 or less, and not when nothing is missing.
    assert upgrade_offer(OFFER_PRICE, {"spouse"}) is None
    assert upgrade_offer(OFFER_PRICE + 100, set()) is None
    assert upgrade_offer(9900, set(ALL_IDS)) is None
    # Not when the missing reports cost no more one by one: here only one
    # report at ₹99 is missing and ₹100 is left to pay.
    owned = set(ALL_IDS) - {"muhurta"}
    assert upgrade_offer(OFFER_PRICE - 10000, owned) is None


def test_saved_offers_read_back_as_they_were_sold():
    # An order of Any 3 from before it was taken off still says so.
    any_three = product_as_sold(ANY_THREE_ID, THREE, 99900)
    assert (any_three.title, any_three.saving) == ("Any 3 Reports", 0)
    pair = product_as_sold(SECOND_ID, ["spouse", "muhurta"], 19800)
    assert pair.title == "2 Reports" and pair.count == 2
    upgrade = product_as_sold(UPGRADE_ID, ALL_IDS[1:], 90000)
    assert upgrade.title == "Upgrade to all reports"
    assert upgrade.count == 12
    # Reports and bundles go on as before.
    assert product_as_sold("spouse", ["spouse"], 9900) is find_report("spouse")
    assert product_as_sold(BUNDLE_ID, ALL_IDS, OFFER_PRICE) is BUNDLE


# --- Any 3 Reports -----------------------------------------------------------

def test_the_price_is_shown_before_any_detail_is_asked(shop, any_three_on):
    home = unescape(shop.page("/"))
    card = home.split('class="card paid any-three"')[1]
    card = card.split("</div>")[0]
    assert "Any 3 Reports" in card and "₹249" in card
    assert 'href="/?report=any3#birth"' in card
    # The birth form then says what comes after the kundli.
    form = unescape(shop.page("/?report=any3"))
    assert "Then you can get any 3 reports from it." in form
    assert 'name="report" value="any3"' in form
    assert shop.kundli(report=ANY_THREE_ID).endswith("#report-any3")


def test_kundli_card_leads_to_the_page_to_tick_three(shop, any_three_on):
    token = kundli_token(shop)
    kundli = shop.page(f"/kundli/{token}")
    assert 'id="report-any3"' in kundli
    address = f"/kundli/{token}/any-3"
    assert f'href="{address}"' in kundli
    page = unescape(shop.page(address))
    assert "<h1>Any 3 Reports for ₹249</h1>" in page
    boxes = re.findall(
        r'<input type="checkbox" name="pick" value="(\w+)"', page
    )
    assert sorted(boxes) == sorted(ALL_IDS)
    for report_id in ALL_IDS:
        assert f'href="#cover-{report_id}"' in page
        assert f'id="cover-{report_id}"' in page
    # Nothing is ticked in advance, and no birth detail is asked.
    assert not re.search(r"<input[^>]* checked", page)
    assert 'name="day"' not in page and "1 June 1995" in page
    for kind in REPORTS:
        assert f"{rupees_text(kind.price)} alone" in page
    assert "you pay only their sum" in page
    assert "AI-generated guidance" in page or "standard wording" in page


def test_three_reports_with_one_payment(
    shop, maker, monkeypatch, any_three_on
):
    started = watch_payments(shop, monkeypatch)
    response = pick(shop, kundli_token(shop), ["wealth", "spouse", "career"])
    assert response.status_code == 303
    order = response.location
    saved = shop.saved(order)
    assert saved.product == ANY_THREE_ID
    assert saved.report_ids == THREE and saved.amount == 24900
    page = unescape(shop.page(order))
    assert '<h1 class="hook">Any 3 Reports</h1>' in page
    assert "Pay ₹249" in page
    assert "₹48 less than one by one (₹297)" in page
    inside = page.split("What's inside")[1].split("Your order")[0]
    assert inside.count("<details") == 3
    # A second report is only for an order of one report.
    assert "Add one more report" not in page

    pay(shop, order)
    shop.client.post(f"{order}/report")
    assert maker.made == THREE and shop.saved(order).is_done
    assert started == [(24900, "Any 3 Reports")]


@pytest.mark.parametrize("ids", [
    [], ["spouse"], ["spouse", "career"], THREE + ["love"],
    ["spouse", "x", "y"],
])
def test_exactly_three_must_be_ticked(shop, ids, any_three_on):
    token = kundli_token(shop)
    response = pick(shop, token, ids)
    assert response.status_code == 400
    page = unescape(response.get_data(as_text=True))
    assert 'role="alert"' in page and "tick" in page
    # The ticks are kept and nothing was ordered.
    for report_id in ids:
        if find_report(report_id):
            assert f'value="{report_id}" checked' in page
    assert order_count(shop) == 0


def test_any_three_is_only_for_adults_and_known_kundlis(shop, any_three_on):
    young = kundli_token(shop, year="2015")
    assert shop.client.get(f"/kundli/{young}/any-3").status_code == 403
    assert pick(shop, young, THREE).status_code == 403
    assert shop.client.get("/kundli/nothing/any-3").status_code == 404
    assert pick(shop, "nothing", THREE).status_code == 404
    assert order_count(shop) == 0


def test_the_price_cannot_be_chosen_by_the_buyer(shop, any_three_on):
    response = shop.client.post("/order", data={
        "kundli": kundli_token(shop), "report": ANY_THREE_ID, "pick": THREE,
        "amount": "100", "price": "100",
    })
    assert shop.saved(response.location).amount == 24900


# --- A second report at checkout ---------------------------------------------

def test_the_choice_is_optional_and_unticked(shop):
    order = shop.order("spouse")
    page = unescape(shop.page(order))
    part = page.split('id="add-one"')[1].split("</section>")[0]
    assert "Add one more report for ₹99" in part
    assert "<details" in part and "<details open" not in part
    radios = re.findall(r'<input type="radio" name="second" value="(\w+)"',
                        part)
    assert sorted(radios) == sorted(set(ALL_IDS) - {"spouse"})
    assert not re.search(r"<input[^>]* checked", part)
    assert "Your order would then cost ₹198 in all." in part
    # The pay button still has the price of the one report.
    assert "Pay ₹99<" in page or "Pay ₹99\n" in page


def test_adding_makes_a_new_order_and_removing_too(shop, monkeypatch):
    order = shop.order("harmony")
    shop.answer(order)
    shop.client.post(f"{order}/pay", data={"name": "Asha"})
    before = saved_rows(shop)
    started = watch_payments(shop, monkeypatch)

    response = shop.client.post(f"{order}/second", data={"second": "muhurta"})
    assert response.status_code == 303
    pair = response.location.split("#")[0]
    assert response.location.endswith("#pay")
    # The first order is as it was.
    assert saved_rows(shop)[:len(before)] == before
    saved = shop.saved(pair)
    assert saved.product == SECOND_ID
    assert saved.report_ids == ["harmony", "muhurta"]
    assert saved.amount == 9900 + 9900
    # The same checkout: the name and the partner's details stay.
    assert saved.name == "Asha" and "partner" in saved.extras
    page = unescape(shop.page(pair))
    assert "Pay ₹198" in page and "Added for ₹99" in page
    assert "Remove " in page and "Add one more report" not in page

    response = shop.client.post(f"{pair}/second/remove")
    alone = response.location.split("#")[0]
    saved_alone = shop.saved(alone)
    assert saved_alone.product == "harmony" and saved_alone.amount == 9900
    assert saved_alone.report_ids == ["harmony"]
    assert "partner" in saved_alone.extras
    assert "Pay ₹99" in unescape(shop.page(alone))
    assert shop.saved(pair).amount == 19800  # also kept as it was

    pay(shop, pair)
    assert "Payment received" in shop.page(pair)
    assert started == [(19800, "2 Reports")]


def test_a_second_report_must_be_chosen(shop):
    order = shop.order("spouse")
    count = order_count(shop)
    for choice in ({}, {"second": "spouse"}, {"second": "luck"}):
        response = shop.client.post(f"{order}/second", data=choice)
        assert response.status_code == 400
        page = unescape(response.get_data(as_text=True))
        assert "<details class=\"as-list\" open>" in page
        assert "Please choose the report to add" in page
    assert order_count(shop) == count


def test_a_second_report_is_never_added_to_a_paid_order(shop):
    order = shop.paid_order("spouse")
    response = shop.client.post(f"{order}/second", data={"second": "love"})
    assert response.location == order
    assert "Add one more report" not in shop.page(order)
    bundle = shop.order(BUNDLE_ID)
    response = shop.client.post(f"{bundle}/second", data={"second": "love"})
    assert response.location == bundle
    assert "Add one more report" not in shop.page(bundle)
    pair = shop.client.post(
        f"{shop.order('love')}/second", data={"second": "yogas"}
    ).location.split("#")[0]
    pay(shop, pair)
    count = order_count(shop)
    assert shop.client.post(f"{pair}/second/remove").location == pair
    assert order_count(shop) == count


def test_both_reports_are_written_after_one_payment(shop, maker):
    order = shop.order("career")
    pair = shop.client.post(
        f"{order}/second", data={"second": "yogas"}
    ).location.split("#")[0]
    pay(shop, pair)
    shop.client.post(f"{pair}/report")
    assert maker.made == ["career", "yogas"]
    page = shop.page(pair)
    for report_id in ("career", "yogas"):
        assert f'href="{pair}/read/{report_id}"' in page


# --- An unpaid order from before a price went down ---------------------------

def old_price(shop, order: str, amount: int) -> None:
    """Gives a saved order the amount it was made with earlier."""
    token = order.rsplit("/", 1)[1]
    with sqlite3.connect(shop.database) as db:
        db.execute("UPDATE orders SET amount = ? WHERE token = ?",
                   (amount, token))
    db.close()


def test_an_old_unpaid_order_says_that_it_costs_less_now(shop):
    """Somebody who comes back to an order of ₹699 must not pay that."""
    order = shop.order("harmony")
    assert 'id="cheaper"' not in shop.page(order)
    shop.answer(order)
    old_price(shop, order, 69900)
    page = unescape(shop.page(order))
    part = page.split('id="cheaper"')[1].split("</section>")[0]
    assert "This costs ₹99 now" in part and "when it cost ₹699" in part
    assert "Order it for ₹99" in part
    answer = shop.client.post(f"{order}/price-today")
    new = answer.location.split("#")[0]
    assert new != order and shop.saved(new).amount == 9900
    # The answers come along, and the old order stays as it was.
    assert "partner" in shop.saved(new).extras
    assert shop.saved(order).amount == 69900
    assert 'id="cheaper"' not in shop.page(new)
    # An order at today's price, or a paid one, makes no new order.
    count = order_count(shop)
    assert shop.client.post(f"{new}/price-today").location == new
    pay(shop, order)
    assert shop.client.post(f"{order}/price-today").location == order
    assert 'id="cheaper"' not in shop.page(order)
    assert order_count(shop) == count


# --- The upgrade to all reports ----------------------------------------------

def test_finished_order_offers_the_rest_of_all_reports(shop, maker):
    order = finished(shop, "spouse")
    page = unescape(shop.page(order))
    part = page.split('id="upgrade"')[1].split("</section>")[0]
    assert "All 13 Reports cost ₹999" in part
    assert "You paid ₹99 for this order" in part
    assert "the other 12 cost ₹900" in part
    assert "Only this order counts" in part
    assert "add up to ₹1,188" in part
    assert "New Year offer, until 15 January" in part
    assert "Get the other 12 for ₹900" in part

    response = shop.client.post(f"{order}/upgrade")
    upgrade = response.location.split("#")[0]
    saved = shop.saved(upgrade)
    assert saved.product == UPGRADE_ID and saved.amount == 90000
    assert saved.report_ids == [i for i in ALL_IDS if i != "spouse"]
    # A partner's details belong to the earlier order only.
    assert saved.extras == {}
    page = unescape(shop.page(upgrade))
    assert "Upgrade to all reports" in page and "Pay ₹900" in page
    assert "You have already paid ₹99 for the order this upgrade comes from" \
        in page
    assert "Together with that order, they make all reports" in page
    assert "₹288 less than one by one (₹1,188)" in page
    assert shop.saved(upgrade).number != shop.saved(order).number

    # Once everything is bought, nothing more is offered.
    pay(shop, upgrade)
    write_all(shop, upgrade)
    assert 'id="upgrade"' not in shop.page(upgrade)
    assert 'id="upgrade"' not in shop.page(order)


def test_only_the_order_itself_counts(shop, maker, any_three_on):
    """Anyone who knows the birth details can order for them, so other
    orders for the same birth details never lower the price or show."""
    first = finished(shop, "love")
    shop.order("career")
    other = shop.kundli(year="1990").rsplit("/", 1)[1]
    pay(shop, shop.client.post(
        "/order", data={"kundli": other, "report": "wealth"}
    ).location)
    second = pick(shop, kundli_token(shop), THREE).location
    pay(shop, second)
    shop.client.post(f"{second}/report")
    # ₹99 was paid for this order, and only that counts.
    page = unescape(shop.page(first))
    assert "You paid ₹99 for this order" in page
    assert "Get the other 12 for ₹900" in page
    assert "₹348" not in page
    # The ₹249 order counts only on its own page.
    upgrade = shop.client.post(f"{second}/upgrade").location.split("#")[0]
    saved = shop.saved(upgrade)
    assert saved.amount == 75000 and len(saved.report_ids) == 10
    assert not set(saved.report_ids) & set(THREE)
    assert "love" in saved.report_ids
    # Paying that upgrade completes the set for the Any 3 order only.
    pay(shop, upgrade)
    write_all(shop, upgrade)
    assert 'id="upgrade"' not in shop.page(second)
    assert "Get the other 12 for ₹900" in unescape(shop.page(first))


def test_an_upgrade_counts_only_the_upgrades_made_from_it(shop, maker):
    order = finished(shop, "spouse")
    count = order_count(shop)
    # An upgrade that was made but not paid changes nothing.
    unpaid = shop.client.post(f"{order}/upgrade").location.split("#")[0]
    assert order_count(shop) == count + 1
    assert "Get the other 12 for ₹900" in unescape(shop.page(order))
    # An unpaid upgrade's own order offers no further upgrade.
    assert shop.client.post(f"{unpaid}/upgrade").location == unpaid
    pay(shop, unpaid)
    # Paid, it offers nothing either: with its order it is the whole set.
    assert shop.client.post(f"{unpaid}/upgrade").location == unpaid
    assert order_count(shop) == count + 1


def test_a_second_press_of_upgrade_opens_the_same_order(shop, maker):
    """Each press made one more payable order for the same reports, so a
    buyer with two open pages could pay for them twice."""
    order = finished(shop, "spouse")
    count = order_count(shop)
    first = shop.client.post(f"{order}/upgrade").location
    assert first.endswith("#pay")
    assert shop.client.post(f"{order}/upgrade").location == first
    assert order_count(shop) == count + 1
    # Once it is paid, there is nothing left to upgrade to.
    pay(shop, first.split("#")[0])
    assert shop.client.post(f"{order}/upgrade").location == order
    assert order_count(shop) == count + 1


def test_two_presses_at_the_same_moment_make_one_upgrade(database):
    """The order is looked for once more inside the lock that makes it."""
    store = OrderStore(database)
    made = datetime(2026, 12, 25, tzinfo=timezone.utc)
    details = (UPGRADE_ID, 100000, {"year": 1990}, made)
    first = store.create(*details, report_ids=["career"], upgrade_of=7)
    again = store.create(*details, report_ids=["career"], upgrade_of=7)
    assert again == first
    # Another paid order, or other reports, is another upgrade.
    assert store.create(
        *details, report_ids=["career"], upgrade_of=8
    ) != first
    assert store.create(
        *details, report_ids=["wealth"], upgrade_of=7
    ) != first
    # Orders that are no upgrade are never joined.
    plain = store.create(*details, report_ids=["career"])
    assert store.create(*details, report_ids=["career"]) != plain


def test_a_pack_credit_and_a_client_see_only_their_own_orders(
    database, maker
):
    """An astrologer uses a credit on a client's birth details; the client
    later buys a report for the same details with their own money."""
    from test_packs import paid_pack, use

    shop = Shop(database, TestPayments())
    _, code = paid_pack(shop)
    unpaid = shop.order("career")
    credit = use(shop, unpaid, code).location.split("#")[0]
    assert shop.saved(credit).paid and shop.saved(credit).amount == 0
    write_all(shop, credit)
    client = shop.paid_order("spouse")
    write_all(shop, client)
    page = unescape(shop.page(client))
    assert "You paid ₹99 for this order" in page
    assert "Get the other 12 for ₹900" in page
    upgrade = shop.client.post(f"{client}/upgrade").location.split("#")[0]
    # The client's upgrade holds every report they do not have, career too.
    saved = shop.saved(upgrade)
    assert saved.amount == 90000 and "career" in saved.report_ids
    assert set(saved.report_ids) | {"spouse"} == set(ALL_IDS)
    # The astrologer paid nothing for the credit's order: no upgrade, and
    # nothing about the client's ₹99.
    page = unescape(shop.page(credit))
    assert 'id="upgrade"' not in page and "You paid" not in page
    assert shop.client.post(f"{credit}/upgrade").location == credit


def test_a_gift_receiver_and_the_giver_see_only_their_own_orders(
    database, maker
):
    """A parent pays for a report on the child's birth details, then gives
    the child a gift that the child opens with the same details."""
    from test_gifts import RECEIVER, open_gift, paid_gift

    shop = Shop(database, TestPayments())
    kundli = shop.kundli(**RECEIVER).rsplit("/", 1)[1]
    parent = shop.client.post(
        "/order", data={"kundli": kundli, "report": "spouse"}
    ).location
    pay(shop, parent)
    write_all(shop, parent)
    before = unescape(shop.page(parent))
    assert "Get the other 12 for ₹900" in before
    _, code = paid_gift(shop, "career")
    child = open_gift(shop, code).location.split("#")[0]
    assert shop.saved(child).from_gift
    write_all(shop, child)
    # The child paid nothing, so is told nothing about the parent's ₹99.
    page = unescape(shop.page(child))
    assert 'id="upgrade"' not in page and "You paid" not in page
    # The parent's page does not change when the gift is opened, so it
    # says nothing about the child's birth details or reports.
    after = unescape(shop.page(parent))
    assert "Get the other 12 for ₹900" in after
    # Nor when the child later buys a report with the same details.
    child_buys = shop.client.post(
        "/order", data={"kundli": kundli, "report": "places"}
    ).location
    pay(shop, child_buys)
    write_all(shop, child_buys)
    assert "Get the other 12 for ₹900" in unescape(shop.page(parent))
    assert "Get the other 12 for ₹900" in unescape(shop.page(child_buys))


def test_no_upgrade_without_a_saving(shop, maker):
    order = finished(shop, BUNDLE_ID)
    assert 'id="upgrade"' not in shop.page(order)
    count = order_count(shop)
    assert shop.client.post(f"{order}/upgrade").location == order
    unpaid = shop.order("spouse")
    assert shop.client.post(f"{unpaid}/upgrade").location == unpaid
    assert order_count(shop) == count + 1


def test_the_email_names_the_upgrade(shop, maker):
    mailer = RecordingMailer()
    shop.app.config["MAILER"] = mailer
    order = finished(shop, "spouse")
    response = shop.client.post(
        f"{order}/email", data={"email": "asha@example.com"}
    )
    assert response.status_code == 303
    text = mailer.sent[0]
    assert "the other 12 reports for ₹900 (₹999 less the ₹99" in text
    assert "from 16 January All 13 Reports cost ₹1,999" in text
    # Without an upgrade, the email has the order and the link only.
    everything = finished(shop, BUNDLE_ID)
    shop.client.post(f"{everything}/email", data={"email": "a@example.com"})
    assert mailer.sent[1].startswith("All 13 Reports\nOrder number: VA-")
    assert "less the" not in mailer.sent[1]


def test_nothing_is_offered_when_sales_are_off(database):
    shop = Shop(database, TestPayments())
    order = finished(shop, "spouse")
    token = kundli_token(shop)
    off = Shop(database, None)
    assert off.client.get(f"/kundli/{token}/any-3").status_code == 404
    for action in ("second", "second/remove", "upgrade"):
        assert off.client.post(f"{order}/{action}").status_code == 404
    assert 'href="/?report=any3#birth"' not in off.page("/")


def test_answers_for_a_pair_can_come_after_paying(shop, maker):
    """Like a bundle, an order of two can be paid before its answers."""
    order = shop.order("career")
    pair = shop.client.post(
        f"{order}/second", data={"second": "harmony"}
    ).location.split("#")[0]
    response = shop.client.post(f"{pair}/pay")
    assert response.status_code == 303
    shop.client.post(response.location, data={"result": "paid"})
    assert "Payment received" in shop.page(pair)
    shop.client.post(f"{pair}/report")
    assert maker.made == ["career"]
    shop.client.post(f"{pair}/details/partner", data=ANSWERS["partner"])
    shop.client.post(f"{pair}/report")
    assert maker.made == ["career", "harmony"]


def test_the_terms_name_the_offers(shop):
    terms = unescape(shop.page("/terms"))
    assert "you can add one more for ₹99" in terms
    assert "cost ₹999 minus what was paid for that order" in terms
    assert "not other orders for the same birth details" in terms
