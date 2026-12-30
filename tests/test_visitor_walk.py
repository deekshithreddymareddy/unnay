"""What a visitor met on a walk through the whole site: Back, reopened
addresses, forms opened before a restart, and
jumps in long pages."""

import logging
import re
import threading
import uuid

import pytest
from flask.testing import FlaskClient
from test_security import BIRTH, Site
from werkzeug.serving import make_server

from vama_web import create_app
from vama_web.button_addresses import ORDER_BUTTONS, START_PAGES
from vama_web.rate_limit import DEFAULT_LIMITS


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- Addresses that only work from a button --------------------------------

@pytest.mark.parametrize("path", START_PAGES)
def test_a_form_address_leads_to_the_page_with_the_form(site, path):
    answer = site.client.get(path)
    assert answer.status_code == 303, path
    assert site.client.get(answer.location).status_code == 200, path


@pytest.mark.parametrize("button", ORDER_BUTTONS)
def test_a_button_address_leads_to_the_order(site, button):
    order = site.order(site.kundli())
    button = button.replace("<report_id>", "spouse")
    answer = site.client.get(f"{order}/{button}")
    assert (answer.status_code, answer.location) == (303, order)


# --- Forms from our own pages ----------------------------------------------

def plain_client(site) -> FlaskClient:
    """Gives a test browser that adds no token by itself."""
    return FlaskClient(site.app, site.app.response_class, use_cookies=True)


def test_a_form_opened_before_a_restart_still_works(site):
    """The browser itself says that the form came from our page."""
    answer = plain_client(site).post(
        "/kundli", data=BIRTH | {"csrf_token": "from-before"},
        headers={"Sec-Fetch-Site": "same-origin"},
    )
    assert answer.status_code == 303 and "/kundli/" in answer.location


@pytest.mark.parametrize("sender", ["cross-site", "same-site", "none", ""])
def test_a_form_from_elsewhere_needs_the_token(site, sender):
    answer = plain_client(site).post(
        "/kundli", data=BIRTH | {"csrf_token": "from-before"},
        headers={"Sec-Fetch-Site": sender},
    )
    assert answer.status_code == 400
    assert site.chart_count() == 0


def test_only_the_guessing_forms_have_a_low_limit():
    """Many people on mobile internet share one address."""
    for name in (
        "enter_gift_code", "open_gift", "use_pack", "owner_stats",
        "check_find_report",
    ):
        assert DEFAULT_LIMITS[name] <= 20, name
    for name in ("save_kundli", "new_order", "guna_milan_score"):
        assert DEFAULT_LIMITS[name] >= 150, name


# --- Jumps in a long page --------------------------------------------------

def test_long_pages_are_laid_out_in_parts_only_with_the_script(site):
    """A jump over parts that are not laid out ends in the wrong place, so
    phone.js lays out the whole page first. Without it nothing is left out."""
    for name in ("style.css", "book.css"):
        style = site.client.get(f"/static/{name}").text
        for before in style.split("content-visibility: auto")[:-1]:
            rule = before.rsplit("@media", 1)[-1]
            assert "scripting: enabled" in rule, name
            assert re.search(r":root:not\(\.whole\)[^{}]*\{[^{}]*$", rule), name
    assert '"whole"' in site.client.get("/static/phone.js").text


# --- The same in a real browser --------------------------------------------

@pytest.fixture(scope="module")
def walk():
    """Runs the site. Gives its address and Microsoft Edge without a window."""
    playwright_api = pytest.importorskip("playwright.sync_api")
    from conftest import INSTANCE

    INSTANCE.mkdir(exist_ok=True)
    database = INSTANCE / f"test-{uuid.uuid4().hex}.db"
    app = create_app({"ORDERS_DB": database, "PAYMENT_MODE": "test"})
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with playwright_api.sync_playwright() as playwright:
        try:
            edge = playwright.chromium.launch(channel="msedge")
        except playwright_api.Error:
            pytest.skip("Microsoft Edge is not installed")
        yield f"http://127.0.0.1:{server.server_port}", edge
        edge.close()
    server.shutdown()
    database.unlink(missing_ok=True)


@pytest.mark.parametrize("width", [360, 1280])
def test_chapter_links_of_a_long_report_land_on_the_chapter(walk, width):
    address, edge = walk
    page = edge.new_page(viewport={"width": width, "height": 740})
    page.emulate_media(reduced_motion="reduce")  # jump at once
    page.goto(f"{address}/sample-report/spouse")
    links = page.evaluate("""() => [...document.querySelectorAll("a")]
      .filter((a) => a.pathname === location.pathname && a.hash.length > 1
        && document.querySelector(a.hash)?.matches(".chapter"))
      .map((a) => a.hash)""")
    assert len(set(links)) > 5
    for goal in (links[len(links) // 2], links[-1]):
        for from_outside in (False, True):
            page.goto("about:blank")
            if from_outside:
                page.goto(f"{address}/sample-report/spouse{goal}")
            else:
                page.goto(f"{address}/sample-report/spouse")
                page.evaluate("""(hash) => [...document.querySelectorAll("a")]
                  .find((a) => a.hash === hash).click()""", goal)
            page.wait_for_timeout(500)
            top = page.locator(goal).bounding_box()["y"]
            at_end = page.evaluate(
                "innerHeight + scrollY >= document.body.scrollHeight - 3"
            )
            assert -5 <= top <= 200 or at_end, (goal, from_outside, top)
    page.close()


@pytest.mark.parametrize("width", [360, 1280])
def test_back_from_an_order_shows_the_free_answer_again(walk, width):
    address, edge = walk
    page = edge.new_page(viewport={"width": width, "height": 740})
    page.goto(f"{address}/when-will-i-marry")
    fields = {"day": "14", "year": "1996", "hour": "10", "minute": "20"}
    for name, value in fields.items():
        page.fill(f"[name={name}]", value)
    page.select_option("[name=month]", "2")
    page.click("label[for=am]")
    page.fill("[name=place_text]", "Nagpur")
    with page.expect_navigation():
        page.click("main form button[type=submit]")
    answer = page.locator("h1").inner_text()
    with page.expect_navigation():
        page.locator("form[action*='from-tool'] button").first.evaluate(
            "(button) => button.click()"
        )
    assert "/order/" in page.url
    page.go_back()
    assert page.locator("h1").inner_text() == answer
    page.close()
