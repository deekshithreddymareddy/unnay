"""Daily counts (vama_web/counts.py) and the owner's page /owner/stats
(vama_web/owner_page.py).

The counts are numbers per day, step, product and referral code: no birth
details, no internet address, no visitor id. The owner's page is off unless
VAMA_OWNER_KEY is set, and answers a wrong key like an unknown address.
"""

import re
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from flask.testing import FlaskClient
from test_free_tools import BIRTH
from test_gifts import RecordingPayments, open_gift, paid_gift
from test_packs import paid_pack, use
from test_referrals import kundli_with, order_from
from test_web_shop import CODE, Shop

from vama.reports import find_report
from vama_web import create_app
from vama_web.bundle import rupees_text
from vama_web.counts import (
    EVENTS, FREE_PAGES, HOME, KUNDLI, ORDER, PAGE, PAGE_OF_ANSWER, PAGE_ORDER,
    PAYMENT_DONE, PAYMENT_STARTED, RESULT, CountStore, india_day, is_from_meta,
    is_robot, product_key,
)
from vama_web.orders import OrderStore
from vama_web.owner_page import (
    DEFAULT_PERIOD, OWNER_KEY_SETTING, first_day, is_owner_key,
    owner_key_problem, percent, period_label, product_label, read_period,
)
from vama_web.payments import TestPayments
from vama_web.referrals import ReferralStore

KEY = "f3a9c1e07b5d4a2e9c8b7a6d5e4f3c2b1a0"
BROWSER = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) Chrome/131.0"}


@pytest.fixture
def shop(database, monkeypatch):
    """Gives the website with an empty database, test payments, the owner's
    key and one referral code."""
    monkeypatch.setenv(OWNER_KEY_SETTING, KEY)
    shop = Shop(database, RecordingPayments())
    ReferralStore(database).add("PRIYA", "Priya, Instagram", shop.now)
    return shop


def counted(shop) -> dict[tuple[str, str, str], int]:
    """Gives today's counts as {(event, product, code): count}."""
    rows = CountStore(shop.database).since(india_day(shop.now))
    return {(row.event, row.product, row.ref_code): row.count for row in rows}


def total(shop, event: str) -> int:
    """Gives today's count of one step, over all products and codes."""
    return sum(number for (step, _, _), number in counted(shop).items()
               if step == event)


def table(page: str, title_id: str) -> dict[str, list[str]]:
    """Takes the owner's page and the id of a section's title. Gives each
    row of its table as {first cell: the text of the other cells}."""
    section = page.split(f'id="{title_id}"')[1].split("</section>")[0]
    rows = {}
    for row in re.findall(r"<tr>(.*?)</tr>", section, re.DOTALL):
        cells = []
        for cell in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.DOTALL):
            cells.append(" ".join(re.sub(r"<[^>]+>", " ", cell).split()))
        rows[cells[0]] = cells[1:]
    return rows


def stats(shop, **arguments):
    """Opens the owner's page with the key. Gives the answer."""
    query = "&".join(f"{name}={value}" for name, value in
                     ({"key": KEY} | arguments).items())
    return shop.client.get(f"/owner/stats?{query}")


# --- Small parts -----------------------------------------------------------

def test_days_are_days_in_india():
    evening = datetime(2026, 12, 7, 19, 0, tzinfo=timezone.utc)
    assert india_day(evening) == "2026-12-08"
    assert india_day(evening - timedelta(hours=1)) == "2026-12-07"
    assert first_day(evening, 7) == "2026-12-02"
    assert first_day(evening, 1) == "2026-12-08"


def test_robots_and_scripts_are_not_visitors():
    assert not is_robot(BROWSER["User-Agent"])
    for browser in ("", "Googlebot/2.1", "Mozilla/5.0 (compatible; bingbot)",
                    "facebookexternalhit/1.1", "curl/8.0", "python-requests",
                    "Mozilla/5.0 HeadlessChrome/120", "Unnay site watch",
                    "meta-externalads/1.1"):
        assert is_robot(browser), browser


@pytest.mark.parametrize("address, metas", [
    ("173.252.70.12", True), ("31.13.127.9", True), ("57.145.26.1", True),
    ("2a03:2880:f00a::1", True), ("::ffff:69.171.230.5", True),
    ("49.37.10.20", False), ("2409:4070::1", False), ("127.0.0.1", False),
    ("", False), (None, False), ("not an address", False),
])
def test_the_computers_of_meta_are_known(address, metas):
    assert is_from_meta(address) is metas


def test_metas_checks_of_an_ad_are_no_visits(shop):
    """On the first day of the ad Meta opened its page more than a hundred
    times, with the names of normal browsers."""
    for address in ("173.252.70.12", "49.37.10.20"):
        FlaskClient(shop.app).get(
            "/when-will-i-find-love?ref=PRIYA&fbclid=x", headers=BROWSER,
            environ_base={"REMOTE_ADDR": address})
    short = table(stats(shop).text, "short-title")
    assert short["Came to the site"] == ["1", "1"]
    free = table(stats(shop).text, "free-title")
    assert free["When will I find love?"][0] == "1"


def test_names_and_shares():
    assert product_label("spouse") == find_report("spouse").title
    assert product_label("gift:any3") == "Gift: Any 3 Reports"
    assert product_label("bundle") == "All 12 Reports"
    assert product_label("pack25") == "Astrologer Pack, 25 reports"
    assert product_label("upgrade") == "Upgrade to All 12 Reports"
    assert product_label("second").startswith("2 Reports")
    assert product_label("gone") == "gone"
    assert product_key("spouse", True) == "gift:spouse"
    assert product_key("spouse", False) == "spouse"
    assert percent(1, 3) == "33%" and percent(5, 0) == "-"
    assert read_period("7") == 7 and read_period("365") == 365
    assert read_period("1") == 1 and period_label(1) == "today"
    assert period_label(7) == "last 7 days"
    for typed in (None, "", "8", "-7", "seven", "30000"):
        assert read_period(typed) == DEFAULT_PERIOD


def test_the_counts_hold_only_numbers(database):
    store = CountStore(database)
    db = sqlite3.connect(database)
    columns = [row[1] for row in db.execute("PRAGMA table_info(daily_counts)")]
    db.close()
    assert columns == ["day", "event", "product", "ref_code", "count"]
    now = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
    store.add(HOME, now)
    store.add(HOME, now)
    store.add(ORDER, now, "spouse", "PRIYA")
    with pytest.raises(ValueError):
        store.add("birth_date", now)
    rows = store.since("2026-12-07")
    assert [(row.event, row.count) for row in rows] == [(HOME, 2), (ORDER, 1)]
    assert store.since("2026-12-08") == []


# --- Counting ----------------------------------------------------------------

def test_each_step_is_counted_once(shop):
    shop.client.get("/", headers=BROWSER)
    shop.client.get("/?ref=PRIYA", headers=BROWSER)
    shop.client.get("/", headers={"User-Agent": "Googlebot/2.1"})
    shop.client.get("/", headers={"User-Agent": ""})  # a script
    shop.client.head("/", headers=BROWSER)
    assert total(shop, HOME) == 2
    assert counted(shop)[(HOME, "", "PRIYA")] == 1

    # A form with mistakes makes no kundli.
    shop.client.post("/kundli", data={"day": "1"})
    assert total(shop, KUNDLI) == 0
    order = shop.order()
    assert total(shop, KUNDLI) == 1 and total(shop, ORDER) == 1
    # Opening the page again is not a new order.
    shop.page(order)
    shop.page(order)
    assert total(shop, ORDER) == 1
    checkout = shop.start(order)
    # The open payment is used again, so it is not counted again.
    assert shop.client.post(f"{order}/pay").location == checkout
    assert total(shop, PAYMENT_STARTED) == 1
    shop.client.post(checkout, data={"result": "paid"})
    shop.page(order)
    shop.page(order)
    assert counted(shop)[(PAYMENT_DONE, "spouse", "")] == 1


def test_a_failed_payment_starts_again_and_the_second_report_is_the_same_order(
    shop,
):
    order = shop.order("career")
    pair = shop.client.post(f"{order}/second", data={"second": "yogas"})
    pair = pair.location.split("#")[0]
    assert total(shop, ORDER) == 1
    shop.client.post(shop.start(pair), data={"result": "failed"})
    shop.page(pair)
    shop.client.post(shop.start(pair), data={"result": "paid"})
    shop.page(pair)
    assert counted(shop)[(PAYMENT_STARTED, "second", "")] == 2
    assert counted(shop)[(PAYMENT_DONE, "second", "")] == 1


def test_a_notice_counts_a_payment_without_the_buyer(shop):
    order = shop.order()
    checkout = shop.start(order)
    payment_id = checkout.rsplit("/", 1)[1]
    shop.payments.finish(payment_id, True)
    response = shop.client.post(
        "/payment-notice", data={"payment_id": payment_id}
    )
    assert response.status_code == 204
    assert counted(shop)[(PAYMENT_DONE, "spouse", "")] == 1


def test_steps_are_counted_per_product_and_code(shop):
    kundli = kundli_with(shop, "PRIYA")
    assert counted(shop)[(KUNDLI, "", "PRIYA")] == 1
    order = order_from(shop, kundli)
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    gift, _ = paid_gift(shop, "bundle")
    pack, _ = paid_pack(shop, "bureau50")
    found = counted(shop)
    for product in ("spouse", "gift:bundle", "bureau50"):
        for event in (ORDER, PAYMENT_STARTED, PAYMENT_DONE):
            assert found[(event, product, "PRIYA")] == 1, (event, product)


# --- The owner's page -------------------------------------------------------

def test_the_page_is_off_without_a_key(database):
    shop = Shop(database, TestPayments())
    for path in ("/owner/stats", "/owner/stats?key=",
                 f"/owner/stats?key={KEY}"):
        assert shop.client.get(path).status_code == 404, path


def test_a_weak_key_stops_the_site(database, monkeypatch):
    for weak in ("short", "changeme" * 8, "a" * 40):
        monkeypatch.setenv(OWNER_KEY_SETTING, weak)
        with pytest.raises(RuntimeError, match=OWNER_KEY_SETTING):
            create_app({"ORDERS_DB": database})
    monkeypatch.setenv(OWNER_KEY_SETTING, KEY)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app({"ORDERS_DB": database, "SECRET_KEY": KEY})
    assert owner_key_problem(KEY, "another key") == ""
    assert is_owner_key(KEY, KEY)
    for typed in ("", KEY[:-1], KEY + "x", KEY.upper(), "é" * 10):
        assert not is_owner_key(typed, KEY), typed
    assert not is_owner_key("", "")


def test_only_the_right_key_opens_the_page(shop):
    for key in ("", "wrong", KEY[:-1], KEY + "0"):
        response = shop.client.get(f"/owner/stats?key={key}")
        assert response.status_code == 404, key
        assert "Owner stats" not in response.text
    response = stats(shop)
    assert response.status_code == 200
    assert "<h1 id=\"owner-title\">Owner stats</h1>" in response.text
    assert '<meta name="robots" content="noindex">' in response.text
    assert response.headers["Cache-Control"] == "private, no-store"
    assert "/owner" not in shop.page("/sitemap.xml")


def test_guessing_the_key_is_limited(shop):
    for _ in range(20):
        shop.client.get("/owner/stats?key=guess")
    assert stats(shop).status_code == 429


def test_the_page_adds_up_steps_and_sales(shop):
    spouse = find_report("spouse")
    shop.client.get("/?ref=PRIYA", headers=BROWSER)
    order = order_from(shop, kundli_with(shop, "PRIYA"))
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    gift, code = paid_gift(shop, "spouse")
    open_gift(shop, code)
    refunded, refunded_code = paid_gift(shop, "career")
    store = OrderStore(shop.database)
    assert store.refund_gift(refunded_code, shop.now)
    pack, pack_code = paid_pack(shop)
    credit_order = shop.order("career")
    shop.answer(credit_order)
    use(shop, credit_order, pack_code)

    page = stats(shop).text
    # The table at the top: everybody, then the link that brought someone.
    short = table(page, "short-title")
    taken = rupees_text(2 * spouse.price + 99900)
    assert short.pop("Visitors who") == ["Everybody", "PRIYA Priya, Instagram"]
    assert short == {
        "Came to the site": ["1", "1"],
        "Began a birth form": ["0", "0"],
        "Read a free answer or kundli": ["2", "2"],
        "Opened an order page": ["5", "5"], "Paid": ["3", "3"],
        "Money": [taken, taken],
    }
    money = table(page, "money-title")
    paid = rupees_text(2 * spouse.price + 99900)
    career = rupees_text(find_report("career").price)
    assert money["Paid with money"] == [f"3 {paid}", f"3 {paid}"]
    assert money["Refunded (not counted above)"] == [f"1 {career}", f"1 {career}"]
    assert money["Gifts opened (paid by the gift, no new money)"] == [
        "1", "1"
    ]
    assert money["Reports paid with a pack credit (no new money)"] == [
        "1", "1"
    ]

    products = table(page, "products-title")
    price = rupees_text(spouse.price)
    # Order pages, payments started, payments done, sales.
    assert products[spouse.title] == ["1", "1", "1", f"1 {price}"]
    assert products[f"Gift: {spouse.title}"] == ["1", "1", "1", f"1 {price}"]
    # Refunded: paid once, but no sale.
    assert products[f"Gift: {find_report('career').title}"] == [
        "1", "1", "1", "0 ₹0"
    ]
    assert products["Astrologer Pack, 25 reports"] == [
        "1", "1", "1", "1 ₹999"
    ]
    # Ordered, then paid with a credit instead.
    assert products[find_report("career").title] == ["1", "0", "0", "0 ₹0"]

    codes = table(page, "codes-title")
    del codes["Link"]
    [(code, numbers)] = codes.items()
    assert code == "PRIYA Priya, Instagram http://localhost/?ref=PRIYA Close"
    # Visits, kundlis, answers of free tools, order pages and payments done;
    # then the sales of the period and since the start. Everything after the
    # first kundli has the cookie.
    sold = rupees_text(2 * spouse.price + 99900)
    assert numbers == ["1", "2", "0", "5", "4", f"3 {sold}", f"3 {sold}"]

    funnel = table(page, "funnel-title")
    assert list(funnel) == ["Step", *EVENTS.values()]
    assert funnel["Home page visits"] == ["1", "-"]
    assert funnel["Kundlis made"] == ["2", "200%"]
    # A share above 100% is explained on the page.
    assert "A share can pass 100%" in page
    assert "gift, pack and upgrade orders start without a kundli" in page


def test_the_top_of_the_page_shows_today(shop):
    shop.client.get("/?ref=PRIYA", headers=BROWSER)
    shop.now += timedelta(days=1)
    today = shop.client.get("/owner/stats", query_string={
        "key": KEY, "days": "1"}).text
    assert "In short, today" in today and "In short, last 7 days" not in today
    # Nobody came today, so no link has a column.
    assert table(today, "short-title")["Came to the site"] == ["0"]
    week = shop.client.get("/owner/stats", query_string={
        "key": KEY, "days": "7"}).text
    assert table(week, "short-title")["Came to the site"] == ["1", "1"]


def test_free_pages_exist_and_have_one_name(database):
    app = create_app({"TESTING": True, "ORDERS_DB": database})
    endpoints = {rule.endpoint for rule in app.url_map.iter_rules()}
    names = [page.name for page in FREE_PAGES]
    assert len(set(names)) == len(names)
    listed = [endpoint for page in FREE_PAGES for endpoint in page.opens]
    assert len(set(listed)) == len(listed)
    assert set(listed) | set(PAGE_OF_ANSWER) <= endpoints
    # A step of an order and a free page never share a name.
    assert not {PAGE, RESULT, PAGE_ORDER} & set(EVENTS)


def test_the_page_shows_which_free_pages_bring_orders(shop):
    marry = "/when-will-i-marry"
    shop.client.get(marry, headers=BROWSER)
    shop.client.get(marry, headers=BROWSER)
    shop.client.get(marry, headers={"User-Agent": "Googlebot/2.1"})
    shop.client.get("/learn/mars-in-7th-house", headers=BROWSER)
    shop.client.get("/learn/no-such-page", headers=BROWSER)
    assert shop.client.post(marry, data={"day": "1"}).status_code == 400
    page = shop.client.post(marry, data=BIRTH).text
    form = page.split('action="/order/from-tool"')[1].split("</form>")[0]
    fields = dict(re.findall(r'name="(\w+)" value="([^"]*)"', form))
    assert fields["answer"] in PAGE_OF_ANSWER
    made = shop.client.post("/order/from-tool", data=fields)
    assert made.status_code == 303
    # A changed name is not counted, and the order is made all the same.
    fields["answer"] = "something else"
    assert shop.client.post(
        "/order/from-tool", data=fields).status_code == 303

    assert total(shop, HOME) == 0 and total(shop, ORDER) == 2
    free = table(stats(shop).text, "free-title")
    del free["Page"]
    assert free == {
        "When will I get married?": ["2", "0", "1", "1"],
        "Learning pages": ["1", "-", "-", "-"],
    }


def test_the_page_shows_who_began_a_form(shop):
    """form.js tells it once per page, with the path and the link's code, and
    never what was typed. Of 72 people from our ad nobody sent the form, and
    the numbers could not say whether one of them had begun it."""
    love = "/when-will-i-find-love"

    def begin(path, address="49.37.10.20", **headers):
        return shop.client.post(
            "/form-begun", data={"path": path, "ref": "PRIYA"},
            headers={**BROWSER, **headers},
            environ_base={"REMOTE_ADDR": address})

    for path in (love, "/", "/no-such-page", "/owner/stats", "/static/x.js",
                 "", "https://example.com/"):
        answer = begin(path)
        assert (answer.status_code, answer.text) == (204, ""), path
    begin(love, **{"User-Agent": "Googlebot/2.1"})
    begin(love, address="173.252.70.12")  # one of Meta's computers
    # A new visitor, without the cookie of the first one.
    FlaskClient(shop.app).get(love + "?ref=PRIYA", headers=BROWSER)

    page = stats(shop).text
    assert table(page, "short-title")["Began a birth form"] == ["2", "2"]
    assert table(page, "free-title")["When will I find love?"] == [
        "1", "1", "0", "0"]
    assert "how many people began to fill in a birth form" in (
        shop.page("/privacy"))


def test_the_page_shows_which_part_of_a_form_was_wrong(shop):
    """Two people from our ad sent the form again and again, and the numbers
    could not say where they were stuck. Only the part is counted."""
    assert "came back" not in stats(shop).text
    for wrong in ({"place": "", "place_text": "Nowhereville"}, {"ampm": ""},
                  {"place": "", "month": ""}):
        shop.client.post("/kundli", data=BIRTH | wrong, headers=BROWSER)
    shop.client.post("/when-will-i-marry", data=BIRTH | {"ampm": ""},
                     headers=BROWSER)
    # Right forms, a robot and a computer of Meta add nothing.
    shop.client.post("/kundli", data=BIRTH, headers=BROWSER)
    shop.client.post("/kundli", data=BIRTH | {"day": ""},
                     headers={"User-Agent": "Googlebot/2.1"})
    shop.client.post("/kundli", data=BIRTH | {"day": ""}, headers=BROWSER,
                     environ_base={"REMOTE_ADDR": "173.252.70.12"})

    assert {key[1]: number for key, number in counted(shop).items()
            if key[0] == "mistake"} == {"place": 2, "time": 2, "date": 1}
    page = stats(shop).text
    assert "the part that was wrong:</strong> place 2, time 2, date 1." in page
    assert "Nowhereville" not in page


def test_free_pages_alone_make_no_line_by_day(shop):
    assert "No free page was opened" in stats(shop).text
    shop.client.get("/sade-sati", headers=BROWSER)
    page = stats(shop).text
    assert "Nothing was counted in these days." in page
    assert "No free page was opened" not in page


def test_the_page_tells_nothing_about_a_buyer(shop):
    order = shop.paid_order()
    saved = shop.saved(order)
    page = stats(shop).text
    assert saved.code not in page and saved.token not in page
    assert not re.search(CODE, page)
    assert "1995" not in page  # the birth year of the test buyer


def test_periods(shop):
    shop.paid_order()
    page = stats(shop, days="7").text
    assert 'aria-current="page">7 days' in page
    assert "Tue 1 Dec 2026 to Mon 7 Dec 2026" in page
    # The sale is a year ago once the clock moves on.
    shop.now += timedelta(days=400)
    page = stats(shop, days="365").text
    products = page.split('id="products-title"')[1].split("</section>")[0]
    assert "No orders in these days." in products
    paid = rupees_text(find_report("spouse").price)
    assert table(page, "money-title")["Paid with money"] == [
        "0 ₹0", f"1 {paid}"
    ]
    assert stats(shop, days="12").status_code == 200
    assert 'aria-current="page">30 days' in stats(shop, days="12").text


def test_the_privacy_page_explains_codes_and_counts(shop):
    page = shop.page("/privacy")
    assert "partner's link" in page and "?ref=" in page
    assert "30 days" in page
    assert "daily totals" in page
    assert "no internet address" in page


def test_the_privacy_page_is_true_while_advertisements_run(shop):
    """An advertisement on another website leads here by a link with a code.
    The page says so, and the site still loads nothing from anybody else."""
    answer = shop.client.get("/privacy")
    page = " ".join(answer.get_data(as_text=True).split())
    assert "We show no advertising on this site" in page
    assert "We may advertise" in page and "on other websites and apps" in page
    assert "or one of our own advertisements" in page
    # Nothing of an advertising company can run or be loaded here.
    rules = answer.headers["Content-Security-Policy"]
    for part in ("script-src 'self'", "img-src 'self'", "connect-src 'self'"):
        assert part in rules
    # The short promises elsewhere say the same thing.
    assert "no ads on the site" in shop.page("/")
    assert "do not use advertising" not in page

