"""Where visits come from (arrivals.py) and the owner's links."""

import re

import pytest
from test_owner_stats import BROWSER, KEY, counted, shop, table  # noqa: F401

from vama_web.arrivals import SOURCES, source_of, source_of_site
from vama_web.counts import ARRIVAL

FROM_OUTSIDE = BROWSER | {"Sec-Fetch-Site": "cross-site"}
INSTAGRAM = "Mozilla/5.0 (Linux; Android 15) Chrome/143 Instagram 400.0"


def arrivals(shop) -> dict:  # noqa: F811
    """Gives {(source, code): visits}."""
    return {(product, code): number for (event, product, code), number
            in counted(shop).items() if event == ARRIVAL}


@pytest.mark.parametrize("address, source", [
    ("https://www.google.com/", "google"),
    ("https://www.google.co.in/search?q=kundli", "google"),
    ("android-app://com.google.android.googlequicksearchbox/", "google"),
    ("android-app://com.google.android.gm/", "other"),
    ("https://mail.google.com/", "other"),
    ("https://gemini.google.com/", "ai"),
    ("https://google.example.com/", "other"),
    ("https://notgoogle.com/", "other"),
    ("https://l.instagram.com/?u=x", "instagram"),
    ("https://lm.facebook.com/l.php", "facebook"),
    ("https://m.youtube.com/watch?v=1", "youtube"),
    ("https://t.co/abc", "x"), ("https://attack.co/", "other"),
    ("https://in.search.yahoo.com/", "search"),
    ("https://WEB.WhatsApp.com./", "whatsapp"),
    ("", "none"), ("no address", "none"), ("http://[broken", "other"),
])
def test_the_name_of_a_site(address, source):
    assert source_of_site(address) == source and source in SOURCES


def test_an_ad_and_the_browser_inside_an_app():
    google = {"Referer": "https://www.google.com/"}
    assert source_of(google, {"gclid": "x"}) == "google-ads"
    assert source_of({"User-Agent": INSTAGRAM}, {}) == "instagram"
    assert source_of({"User-Agent": INSTAGRAM}, {"fbclid": "x"}) == \
        "instagram"
    assert source_of({}, {"fbclid": "x"}) == "facebook"


def new_visitor(shop):  # noqa: F811
    """Gives a way to open pages as somebody without a cookie."""
    def get(path, **details):
        return shop.app.test_client().get(path, **details)
    return get


def test_back_and_reload_are_no_new_visit(shop):  # noqa: F811
    visitor = shop.app.test_client()
    for _ in range(3):
        visitor.get("/", headers=FROM_OUTSIDE)
    assert arrivals(shop) == {("none", ""): 1}
    shop.app.test_client().get("/", headers=FROM_OUTSIDE)
    assert arrivals(shop) == {("none", ""): 2}


def test_a_visit_counts_only_from_outside(shop):  # noqa: F811
    get = new_visitor(shop)
    get("/", headers=FROM_OUTSIDE | {"Referer": "https://www.google.com/"})
    # Going on inside the site, and coming back to the first page.
    get("/when-will-i-marry", headers=BROWSER | {
        "Sec-Fetch-Site": "same-origin"})
    get("/", headers=BROWSER | {"Sec-Fetch-Site": "same-origin"})
    # Straight onto a page that has no count of its own.
    get("/about", headers=BROWSER | {"Sec-Fetch-Site": "none"})
    # No visits: a robot, a missing page, a page loaded in advance, a file.
    get("/", headers=FROM_OUTSIDE | {"User-Agent": "Googlebot/2.1"})
    get("/no-such-page", headers=FROM_OUTSIDE)
    get("/", headers=FROM_OUTSIDE | {"Sec-Purpose": "prefetch;prerender"})
    get("/static/style.css", headers=FROM_OUTSIDE)
    assert arrivals(shop) == {("google", ""): 1, ("none", ""): 1}


def test_an_old_browser_counts_only_when_it_is_sure(shop):  # noqa: F811
    get = new_visitor(shop)
    get("/", headers=BROWSER)
    get("/", headers=BROWSER | {"Referer": "http://localhost/about"})
    assert arrivals(shop) == {}
    get("/", headers=BROWSER | {"Referer": "https://www.bing.com/"})
    assert arrivals(shop) == {("search", ""): 1}


def test_private_pages_and_the_owner_are_no_visits(shop):  # noqa: F811
    order = shop.paid_order()
    for path in (order, f"/owner/stats?key={KEY}"):
        assert new_visitor(shop)(
            path, headers=FROM_OUTSIDE).status_code == 200
    assert arrivals(shop) == {}


def press(shop, **fields) -> str:  # noqa: F811
    """Sends a button of the owner's links. Gives the page after it."""
    answer = shop.client.post(f"/owner/links?key={KEY}", data=fields)
    assert answer.status_code == 303
    return shop.page(answer.location)


def test_the_owner_makes_uses_and_closes_a_link(shop):  # noqa: F811
    page = press(shop, action="make", code=" diwali-reel ",
                 label="Reel,  5 <January>")
    assert "The link is ready" in page
    assert "http://localhost/?ref=DIWALI-REEL" in page
    assert "Reel, 5 &lt;January&gt;" in page

    # It counts on every page, not only the first one.
    new_visitor(shop)("/when-will-i-marry?ref=diwali-reel",
                      headers=BROWSER | {"User-Agent": INSTAGRAM,
                                         "Sec-Fetch-Site": "none"})
    assert arrivals(shop) == {("instagram", "DIWALI-REEL"): 1}
    page = shop.page(f"/owner/stats?key={KEY}")
    assert table(page, "sources-title")["Instagram"] == ["1", "100%"]
    [row] = [cells for name, cells in table(page, "codes-title").items()
             if name.startswith("DIWALI-REEL")]
    assert row[0] == "1"

    assert "already exists" in press(shop, action="make", code="DIWALI-REEL")
    assert "is closed" in press(shop, action="close", code="DIWALI-REEL")
    assert "already closed" in press(
        shop, action="close", code="DIWALI-REEL")
    for wrong in ("", "ab", "two words", "x" * 30, "<b>"):
        assert "Nothing was made" in press(shop, action="make", code=wrong)


def test_the_links_need_the_key(shop):  # noqa: F811
    for key in ("", "wrong"):
        answer = shop.client.post(f"/owner/links?key={key}",
                                  data={"action": "make", "code": "ABC"})
        assert answer.status_code == 404
    page = shop.page(f"/owner/stats?key={KEY}")
    assert "?ref=ABC" not in page
    assert re.search(r'name="code"[^>]*required', page)
