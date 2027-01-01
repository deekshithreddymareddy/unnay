"""Reviews by buyers (vama_web/reviews.py and reviews_page.py).

A review comes only from a paid order with a finished report. The owner looks
at it before anybody else sees it, and few stars are no reason to hide it.
"""

import re
import sqlite3
from datetime import datetime, timedelta, timezone
from html import unescape

import pytest

from test_owner_stats import KEY
from test_web_shop import Shop
from vama.reports import find_report
from vama_web.orders import OrderStore
from vama_web.payments import TestPayments
from vama_web.reviews import (
    AVERAGE_FROM, LONGEST_WORDS, REASONS, Rating, ReviewStore, read_stars,
    read_words,
)
from vama_web.structured_data import product_data


@pytest.fixture
def shop(database, monkeypatch):
    """Gives the website with test payments and the owner's key."""
    monkeypatch.setenv("VAMA_OWNER_KEY", KEY)
    return Shop(database, TestPayments())


def finished(shop, report="spouse") -> str:
    """Buys a report. Gives the address of the order once it is written."""
    order = shop.paid_order(report)
    shop.client.post(f"{order}/report")
    return order


def send(shop, order, report="spouse", **fields):
    """Sends a review. Gives the answer of the site."""
    return shop.client.post(
        f"{order}/review/{report}", data={"stars": "4"} | fields
    )


def numbers(shop) -> list[int]:
    """Gives the numbers of the reviews on the owner's page, once each."""
    page = shop.page(f"/owner/reviews?key={KEY}")
    found = re.findall(r'name="number" value="(\d+)"', page)
    return list(dict.fromkeys(int(number) for number in found))


def owner_form(shop, number) -> dict:
    """Gives what the owner's page sends back for a review: its number and
    the time at which its words were written."""
    page = shop.page(f"/owner/reviews?key={KEY}")
    found = re.search(
        rf'name="number" value="{number}">\s*'
        r'<input type="hidden" name="written_at" value="([^"]+)"', page,
    )
    return {"number": number, "written_at": found[1] if found else ""}


def decide(shop, number, **fields):
    """Presses a button on the owner's page. Gives the answer."""
    return shop.client.post(
        f"/owner/reviews?key={KEY}", data=owner_form(shop, number) | fields
    )


# --- The rules ---------------------------------------------------------------

def test_stars_are_one_to_five():
    assert [read_stars(str(number)) for number in range(7)] == [
        0, 1, 2, 3, 4, 5, 0,
    ]
    for typed in ("", "five", "-1", "4.5", " 4", "٤", "04"):
        assert read_stars(typed) == 0, typed


@pytest.mark.parametrize("typed", [
    "Call me on 98765 43210", "+91-98765-43210", "me@example.com",
    "see https://example.com", "www.example.com is better", "visit abc.in now",
])
def test_private_details_and_links_are_refused(typed):
    words, error = read_words(typed)
    assert words == "" and "leave out phone numbers" in error


@pytest.mark.parametrize("typed", [
    "Clear dates for 2027 and 2028.", "मुझे रिपोर्ट अच्छी लगी",
    "10/10. It says 14 Feb 2027 to 3 May 2027.", "Good.In my view too short",
    "Paid 499 on 24.12.2026",
])
def test_normal_words_are_fine(typed):
    if typed.startswith("Good.In"):
        # A missing space looks like an address, and the buyer is told.
        assert read_words(typed)[1]
        return
    assert read_words(typed) == (typed, "")


def test_words_have_a_length_and_no_line_breaks():
    assert read_words(" a \n\n b\t") == ("a b", "")
    assert read_words("x" * LONGEST_WORDS)[1] == ""
    assert str(LONGEST_WORDS) in read_words("x" * (LONGEST_WORDS + 1))[1]


def test_the_average_needs_some_reviews_and_is_never_rounded_up():
    assert Rating(AVERAGE_FROM - 1, 10).average == ""
    assert Rating(3, 14).average == "4.6"
    assert Rating(100, 499).average == "4.9"
    assert Rating(100, 500).average == "5.0"
    assert Rating().average == ""


# --- The buyer ---------------------------------------------------------------

def test_the_whole_way_of_a_review(shop):
    order = finished(shop)
    assert "How was your report?" in shop.page(order)
    # Nothing on the site leads to an empty list of reviews.
    assert "/reviews" not in shop.page("/")
    assert "/reviews" not in shop.page("/sitemap.xml")

    answer = send(shop, order, stars="2", name="Asha",
                  words="Clear, but <b>too long</b> for me.")
    assert answer.status_code == 303
    assert answer.location == f"{order}#review"
    page = shop.page(order)
    assert "It appears on the site after a short check" in page
    # Nobody else sees it before the owner has looked at it.
    assert "too long" not in shop.page("/reviews")
    assert "too long" not in shop.page("/sample-report")
    assert "Reviews to check (1)" in shop.page(f"/owner/stats?key={KEY}")

    number, = numbers(shop)
    done = decide(shop, number, choice="show", answer="Thank you, we listen.")
    assert done.status_code == 303
    for path in ("/reviews", "/reviews?report=spouse",
                 "/sample-report", shop.order("spouse")):
        page = shop.page(path)
        assert "Clear, but &lt;b&gt;too long&lt;/b&gt; for me." in page, path
        assert "Asha" in page and "Thank you, we listen." in page
        assert 'aria-label="2 of 5 stars"' in page
        assert "of 5 stars</strong> from" not in page  # no average of one
    assert "too long" not in shop.page("/reviews?report=career")
    assert "too long" not in shop.page("/sample-report/career")
    assert "/reviews" in shop.page("/sitemap.xml")
    assert 'href="/reviews"' in shop.page("/about")
    assert "It is on the site." in shop.page(order)


def test_a_review_shows_nothing_about_the_order(shop):
    order = finished(shop)
    send(shop, order, words="Good")
    code = shop.saved(order).code
    owner = shop.page(f"/owner/reviews?key={KEY}")
    decide(shop, numbers(shop)[0], choice="show")
    for page in (owner, shop.page("/reviews")):
        for secret in (code, order.rsplit("/", 1)[1], "1995", "Hyderabad"):
            assert secret not in page
        assert "A buyer" in page


def test_a_change_is_looked_at_again(shop):
    order = finished(shop)
    send(shop, order, words="First words")
    decide(shop, numbers(shop)[0], choice="show", answer="Our words")
    send(shop, order, stars="5", words="Second words")
    page = shop.page("/reviews")
    assert "First words" not in page and "Second words" not in page
    assert "Our words" not in page
    assert len(numbers(shop)) == 1
    review = ReviewStore(shop.database).find(
        shop.saved(order).number, "spouse")
    assert (review.stars, review.state, review.answer) == (5, "waiting", "")


def test_words_that_the_owner_has_not_read_never_appear(shop):
    """The buyer changes the review while the owner's page is open."""
    order = finished(shop)
    send(shop, order, words="Calm words")
    read = owner_form(shop, numbers(shop)[0])
    shop.now += timedelta(seconds=5)
    send(shop, order, words="Other words")
    for button in ({"choice": "show"}, {"choice": "hide", "reason": "other"}):
        late = shop.client.post(
            f"/owner/reviews?key={KEY}", data=read | button
        )
        assert late.status_code == 400
        assert "Please read it again" in late.text
    page = shop.page("/reviews")
    assert "Calm words" not in page and "Other words" not in page
    review = ReviewStore(shop.database).find(
        shop.saved(order).number, "spouse")
    assert review.state == "waiting"
    assert decide(shop, review.number, choice="show").status_code == 303
    assert "Other words" in shop.page("/reviews")


def test_the_buyer_can_delete_it(shop):
    order = finished(shop)
    send(shop, order, words="Take this back")
    decide(shop, numbers(shop)[0], choice="show")
    assert "Take this back" in shop.page("/reviews")
    assert send(shop, order, delete="yes").status_code == 303
    assert "Take this back" not in shop.page("/reviews")
    assert "How was your report?" in shop.page(order)
    assert numbers(shop) == []


def test_mistakes_keep_what_was_typed(shop):
    order = finished(shop)
    answer = send(shop, order, stars="", name="आशा", words="My 9876543210")
    assert answer.status_code == 400
    page = unescape(answer.text)
    assert "Please choose one to five stars." in page
    assert "leave out phone numbers" in page
    assert "in English letters" in page
    assert ">My 9876543210</textarea>" in page and 'value="आशा"' in page
    assert numbers(shop) == []


def test_only_a_paid_and_finished_report_can_have_one(shop):
    unpaid = shop.order()
    assert "How was your report?" not in shop.page(unpaid)
    assert send(shop, unpaid).status_code == 404
    paid = shop.paid_order()
    assert send(shop, paid).status_code == 404  # not written yet
    shop.client.post(f"{paid}/report")
    assert send(shop, paid, "career").status_code == 404
    assert send(shop, paid, "nothing").status_code == 404
    assert send(shop, "/order/wrong-token").status_code == 404
    assert shop.client.get(f"{paid}/review/spouse").location == paid
    assert send(shop, paid).status_code == 303


def test_without_the_owners_key_there_is_no_form(database, monkeypatch):
    """Nobody could look at a review then, so none is asked for."""
    monkeypatch.setenv("VAMA_OWNER_KEY", KEY)
    first = Shop(database, TestPayments())
    order = finished(first)
    send(first, order, words="Sent before")
    monkeypatch.delenv("VAMA_OWNER_KEY")
    shop = Shop(database, TestPayments())
    assert send(shop, order).status_code == 404
    assert "Sent before" in shop.page(order)  # it can still be deleted
    assert send(shop, order, delete="yes").status_code == 303
    assert "How was your report?" not in shop.page(order)


def test_each_report_of_a_bundle_has_its_own(shop):
    order = shop.paid_order("bundle")
    shop.answer(order)
    shop.client.post(f"{order}/report")
    page = shop.page(f"{order}/read/career")
    assert "How was your report?" in page
    answer = send(shop, order, "career", words="About the career one")
    assert answer.location == f"{order}/read/career#review"
    assert "About the career one" in shop.page(f"{order}/read/career")
    assert "How was your report?" in shop.page(f"{order}/read/wealth")
    wrong = send(shop, order, "wealth", stars="9")
    assert wrong.status_code == 400
    assert "Please choose one to five stars." in wrong.text


# --- Many reviews ----------------------------------------------------------

def fill(shop, stars, report="spouse", words="Words") -> None:
    """Puts shown reviews with these stars into the file, one for each
    made-up order number, an hour apart."""
    store = ReviewStore(shop.database)
    for place, number in enumerate(stars):
        order_number = 1000 + place
        store.save(order_number, report, number, f"{words} {place}", "",
                   shop.now + timedelta(hours=place))
        review = store.find(order_number, report)
        store.show(review.number, review.written_at.isoformat())
    with sqlite3.connect(shop.database) as db:
        db.execute("UPDATE reviews SET is_test = 1")
    shop.app.extensions["reviews"].forget()


def test_the_average_appears_from_three_reviews_on(shop):
    fill(shop, [5, 4])
    assert "stars from" not in shop.page("/")
    assert "What buyers say" not in shop.page("/")
    fill(shop, [5, 4, 5, 1])
    page = shop.page("/")
    assert "What buyers say" in page and "3.7 of 5 stars" in page
    assert "3.7 of 5 stars from 4 buyers" in page  # on the card
    kundli = shop.page(shop.kundli())
    assert "3.7 of 5 stars from 4 buyers" in kundli
    # The newest first, not the best.
    reviews = shop.page("/reviews")
    assert reviews.index("Words 3") < reviews.index("Words 0")


def test_search_engines_get_the_average_only_from_real_reviews():
    kind = find_report("spouse")
    for really_sold, rating, expected in (
        (True, Rating(3, 14), {"ratingValue": "4.6", "reviewCount": 3}),
        (True, Rating(2, 10), None), (False, Rating(3, 14), None),
    ):
        data = product_data(kind, "/a", "/b", really_sold, rating, "/c")
        # Google asks for these two of every offer (1 January 2027). They
        # say what the refund policy says: no returns, and nothing to pay
        # for the delivery.
        offer = data["offers"]
        assert offer["price"] == "99"
        assert offer["shippingDetails"]["shippingRate"]["value"] == "0"
        returns = offer["hasMerchantReturnPolicy"]
        assert returns["returnPolicyCategory"].endswith("NotPermitted")
        assert returns["merchantReturnLink"] == "/c"
        found = data.get("aggregateRating")
        assert found is expected or expected.items() <= found.items()


def test_long_lists_have_pages(shop):
    fill(shop, [3] * 45)
    first = shop.page("/reviews")
    assert "Words 44" in first and "Older reviews" in first
    assert "Newer reviews" not in first
    last = shop.page("/reviews?page=3")
    assert "Words 0" in last and "Older reviews" not in last
    assert "Newer reviews" in last
    for path in ("/reviews?page=4", "/reviews?page=99999999999999999999",
                 "/reviews?report=nothing"):
        assert shop.client.get(path).status_code == 404, path
    for path in ("/reviews?page=0", "/reviews?page=-4", "/reviews?page=x"):
        assert "Words 44" in shop.page(path), path


def test_reviews_of_test_orders_stay_out_of_a_real_site(shop):
    """A file that was first used in test mode must not show its tries."""
    order = finished(shop)
    send(shop, order, words="Only a try")
    store = ReviewStore(shop.database)
    review = store.find(shop.saved(order).number, "spouse")
    store.show(review.number, review.written_at.isoformat())
    assert store.shown(is_test=True) and not store.shown(is_test=False)
    assert store.ratings(is_test=False) == {}


def test_a_gift_and_a_pack_know_the_payment_behind_them(database):
    """The order of an opened gift has no payment of its own."""
    OrderStore(database)
    store = ReviewStore(database)
    with sqlite3.connect(database) as db:
        for number, gift_of, pack in ((1, None, None), (2, 1, None),
                                      (3, None, 1), (4, None, None),
                                      (5, 4, None)):
            db.execute(
                "INSERT INTO orders (number, token, product, amount, birth,"
                " created_at, gift_of, paid_by_pack)"
                " VALUES (?, ?, 'spouse', 1, '{}', '', ?, ?)",
                (number, str(number), gift_of, pack),
            )
        db.execute("INSERT INTO payments (id, order_number, url, started_at)"
                   " VALUES ('test_1', 1, '', '')")
        db.execute("INSERT INTO payments (id, order_number, url, started_at)"
                   " VALUES ('real_1', 4, '', '')")
    now = datetime(2027, 1, 5, tzinfo=timezone.utc)
    for number in range(1, 6):
        store.save(number, "spouse", 5, "", "", now)
    with sqlite3.connect(database) as db:
        found = [row[0] for row in db.execute(
            "SELECT is_test FROM reviews ORDER BY order_number")]
    assert found == [1, 1, 1, 0, 0]


# --- The owner -------------------------------------------------------------

def test_only_the_key_opens_the_owners_page(shop):
    order = finished(shop)
    send(shop, order)
    for path in ("/owner/reviews", "/owner/reviews?key=wrong"):
        assert shop.client.get(path).status_code == 404
        assert shop.client.post(
            path, data={"number": 1, "choice": "show"}
        ).status_code == 404
    assert "/owner" not in shop.page("/reviews")


def test_a_review_is_left_out_only_for_a_named_reason(shop):
    order = finished(shop)
    send(shop, order, stars="1", words="Rude words")
    number, = numbers(shop)
    wrong = decide(shop, number, choice="hide", reason="few stars")
    assert wrong.status_code == 400
    assert "Few stars are not one" in wrong.text
    assert decide(shop, number, choice="hide",
                  reason="insult").status_code == 303
    page = shop.page("/reviews")
    assert "Rude words" not in page
    assert "So far we left out 1 review." in page
    for reason in REASONS.values():
        assert reason in page
    assert "We do not show it." in shop.page(order)
    assert REASONS["insult"] in shop.page(order)
    # The owner can think again.
    decide(shop, number, choice="show")
    assert "Rude words" in shop.page("/reviews")


def test_odd_answers_of_the_owner(shop):
    order = finished(shop)
    send(shop, order)
    number, = numbers(shop)
    assert decide(shop, 999, choice="show").status_code == 400
    assert decide(shop, number, choice="").status_code == 400
    assert decide(shop, "x", choice="show").status_code == 400
    long = decide(shop, number, choice="show", answer="y" * 500)
    assert long.status_code == 400 and "y" * 500 in long.text
    assert numbers(shop) == [number]
