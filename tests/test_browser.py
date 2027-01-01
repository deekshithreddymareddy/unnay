"""Layout and scripts, checked in a real browser (Microsoft Edge).

Skipped if Playwright or Edge is missing. To install Playwright:
python -m pip install playwright
"""

import logging
import re
import threading
import uuid

import pytest
from werkzeug.serving import make_server

from vama.reports import EVERY_REPORT as ALL_REPORTS
from vama.reports import REPORTS
from vama_web import create_app

playwright_api = pytest.importorskip("playwright.sync_api")

SMALL_PHONE = 320
PHONE = 360
DESKTOP = 1440
ALL_WIDTHS = (SMALL_PHONE, PHONE, 390, 768, DESKTOP)
HEIGHT = 780


@pytest.fixture(scope="module")
def address():
    """Runs the site on a free port with its own database. Gives its address."""
    from conftest import INSTANCE

    INSTANCE.mkdir(exist_ok=True)
    database = INSTANCE / f"test-{uuid.uuid4().hex}.db"
    app = create_app({
        "ORDERS_DB": database, "PAYMENT_MODE": "test",
        "RATE_LIMITS": {"save_kundli": 1000, "new_order": 1000},
    })
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    database.unlink(missing_ok=True)


@pytest.fixture(scope="module")
def browser():
    """Gives Microsoft Edge without a window."""
    with playwright_api.sync_playwright() as playwright:
        try:
            edge = playwright.chromium.launch(channel="msedge")
        except playwright_api.Error:
            pytest.skip("Microsoft Edge is not installed")
        yield edge
        edge.close()


@pytest.fixture
def open_home(browser, address):
    """Gives a function that opens the first page at a given width."""
    contexts = []

    def open_page(width, **options):
        """Takes the width in pixels. Gives the open page."""
        context = browser.new_context(
            viewport={"width": width, "height": HEIGHT}, **options
        )
        contexts.append(context)
        page = context.new_page()
        page.goto(address)
        page.evaluate("document.fonts.ready.then(() => true)")
        return page

    yield open_page
    for context in contexts:
        context.close()


def fill_birth(page, town="Nagpur"):
    """Takes the first page. Fills in the details of a made-up person."""
    page.fill("[name=day]", "14")
    page.select_option("[name=month]", "2")
    page.fill("[name=year]", "1996")
    page.fill("[name=hour]", "10")
    page.fill("[name=minute]", "20")
    page.click("label[for=am]")
    page.fill("[name=place_text]", town)


def send(page):
    """Takes the first page. Sends the form and waits for the next page."""
    with page.expect_navigation():
        page.click("button[type=submit]")
    page.evaluate("document.fonts.ready.then(() => true)")


def unfold(page):
    """Takes a page. Opens every part that phone.js folded, as taps would."""
    page.evaluate("""() => document.querySelectorAll(".folded .fold-button")
      .forEach((button) => button.click())""")


def open_kundli(page, folded=False):
    """Takes the first page. Goes on to the kundli, with all its parts open
    unless folded is true."""
    fill_birth(page)
    send(page)
    assert "/kundli/" in page.url
    if not folded:
        unfold(page)


def box(page, selector):
    """Takes a selector. Gives the place and size of that element."""
    return page.locator(selector).first.bounding_box()


# --- Charts: items 1, 2, 3 and 8 -------------------------------------------

@pytest.mark.parametrize("width", [768, DESKTOP])
def test_sign_border_only_around_the_north_indian_chart(open_home, width):
    page = open_home(width)
    open_kundli(page)
    for chart in ("#d1", "#d9", "#d10"):
        assert page.locator(f"{chart} .zodiac-border").is_visible()
    page.click("label[for=style-south]")
    for chart in ("#d1", "#d9", "#d10"):
        assert page.locator(f"{chart} .south").is_visible()
        assert not page.locator(f"{chart} .zodiac-border").is_visible()


@pytest.mark.parametrize("width", [PHONE, 390, 960, DESKTOP])
def test_all_chart_text_is_at_least_12_pixels(open_home, width):
    page = open_home(width)
    open_kundli(page)
    for style in ("north", "south"):
        page.click(f"label[for=style-{style}]")
        sizes = page.evaluate("""(style) => {
          const sizes = [];
          document.querySelectorAll(`.chart-frame .${style}`).forEach((svg) => {
            const scale = svg.getBoundingClientRect().width / 404;
            svg.querySelectorAll("text, tspan").forEach((text) => {
              sizes.push(parseFloat(getComputedStyle(text).fontSize) * scale);
            });
          });
          return sizes;
        }""", style)
        assert len(sizes) > 40
        assert min(sizes) >= 12, (style, min(sizes))


def test_the_planets_stand_beside_the_chart_on_desktop_only(open_home):
    page = open_home(DESKTOP)
    open_kundli(page)
    chart, planets = box(page, "#d1 .chart-frame"), box(page, "#planets")
    assert chart["x"] + chart["width"] < planets["x"]
    assert planets["y"] < chart["y"] + 40
    page.set_viewport_size({"width": PHONE, "height": HEIGHT})
    chart, planets = box(page, "#d1 .chart-frame"), box(page, "#planets")
    assert chart["y"] + chart["height"] < planets["y"]


@pytest.mark.parametrize("width", [PHONE, 768, DESKTOP])
def test_the_kundli_page_reads_from_top_to_bottom(open_home, width):
    """The owner called the old page piled up and mixed: on a computer it had
    twenty screens in two columns, all open (31 December 2026)."""
    page = open_home(width)
    open_kundli(page, folded=True)
    parts = [box(page, f"#{name}") for name in (
        "overview", "meet", "paid", "d1", "ask", "brief", "dasha", "questions",
        "tables", "reports",
    )]
    for above, below in zip(parts, parts[1:]):
        assert above["y"] + above["height"] <= below["y"]
        assert abs(above["x"] - below["x"]) < 1
    # All free parts together, from the birth details to the list of reports.
    shelf = box(page, "#paid")["height"]
    assert parts[-1]["y"] - shelf < 6.5 * HEIGHT


def test_the_dates_of_the_dasha_list_begin_at_one_edge(open_home):
    page = open_home(PHONE)
    open_kundli(page)
    page.locator(".dashas details").nth(1).locator("summary").click()
    edges = page.evaluate("""() => [...document.querySelectorAll(
      ".dashas details[open] li span, .parts li > span")].map((e) => {
        const box = e.getBoundingClientRect();
        const line = parseFloat(getComputedStyle(e).lineHeight);
        return [e.closest("ul, ol").className, Math.round(box.left),
                box.height < 1.5 * line];
      })""")
    assert len(edges) >= 18
    assert [edge for edge in edges if not edge[2]] == []
    assert len({(name, left) for name, left, _ in edges}) == 2


def test_tapping_a_planet_shows_its_details(open_home):
    page = open_home(PHONE, has_touch=True, is_mobile=True)
    open_kundli(page)
    line = page.locator("#d1 .planet-details")
    assert line.inner_text() == "Tap a planet to see its details."
    height = line.bounding_box()["height"]
    for style in ("north", "south"):
        page.tap(f"label[for=style-{style}]")
        planets = page.locator(f"#d1 .{style} .graha")
        assert planets.count() == 9
        for number in range(9):
            planets.nth(number).tap()
            title = planets.nth(number).locator("title").text_content()
            assert line.inner_text() == title
    assert line.bounding_box()["height"] == height


# --- Birth form: items 6, 7, 11 and 12 -------------------------------------

def button_place(page):
    """Gives the place of the button on the page, however far it is scrolled."""
    return page.evaluate(
        "document.querySelector('.birth button[type=submit]')"
        ".getBoundingClientRect().top + scrollY"
    )


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
@pytest.mark.parametrize("wrong, value, right", [
    ("day", "31", "14"), ("year", "1700", "1996"), ("year", "95", "1996"),
    ("hour", "13", "10"), ("place_text", "", "Nagpur"),
])
def test_form_does_not_jump(open_home, width, wrong, value, right):
    """The button stays in place when a message appears and when it goes."""
    page = open_home(width)
    start = button_place(page)
    fill_birth(page)
    page.fill(f"[name={wrong}]", value)
    send(page)
    assert page.locator(".has-error").count() == 1
    assert button_place(page) == pytest.approx(start, abs=1)
    page.fill(f"[name={wrong}]", right)
    assert page.locator(".has-error").count() == 0
    assert not page.locator("#form-error").is_visible()
    assert button_place(page) == pytest.approx(start, abs=1)


def test_date_and_time_errors_stay_until_everything_is_filled(open_home):
    page = open_home(PHONE)
    page.fill("[name=place_text]", "Nagpur")
    send(page)
    date_error = page.locator("#date-error")
    time_error = page.locator("#time-error")
    assert date_error.is_visible() and time_error.is_visible()

    page.fill("[name=day]", "17")
    assert date_error.is_visible()
    page.select_option("[name=month]", "5")
    assert date_error.is_visible()
    page.fill("[name=year]", "199")
    assert date_error.is_visible()
    page.fill("[name=year]", "1992")
    assert not date_error.is_visible()

    page.fill("[name=hour]", "7")
    page.click("label[for=pm]")
    assert time_error.is_visible()
    assert page.locator("#form-error").is_visible()
    page.fill("[name=minute]", "25")
    assert not time_error.is_visible()
    assert not page.locator("#form-error").is_visible()


def test_town_and_coordinates_clear_each_other(open_home):
    page = open_home(PHONE)
    page.locator("#place-text").press_sequentially("Nagpur")
    page.click("#place-list li >> nth=0")
    assert page.input_value("#place-id")
    page.click(".coordinates summary")
    page.fill("#latitude", "40.71")
    assert page.input_value("#place-text") == ""
    assert page.input_value("#place-id") == ""
    page.fill("#longitude", "-74.01")
    page.fill("#place-text", "Nag")
    assert page.input_value("#latitude") == ""
    assert page.input_value("#longitude") == ""


def test_both_together_are_refused_without_javascript(open_home):
    page = open_home(PHONE, java_script_enabled=False)
    fill_birth(page)
    page.click(".coordinates summary")
    page.fill("#latitude", "40.71")
    page.fill("#longitude", "-74.01")
    page.click("button[type=submit]")
    assert "not both" in page.inner_text("#place-error")
    page.fill("#place-text", "")
    page.click("button[type=submit]")
    assert "40.7100° N, 74.0100° W" in page.inner_text(".intro")
    assert "Nagpur" not in page.inner_text("main")


@pytest.mark.parametrize("width", [PHONE, 390])
def test_form_starts_on_the_first_screen_of_a_phone(open_home, width):
    page = open_home(width)
    headline = box(page, "h1")
    date = box(page, "[name=day]")
    assert headline["y"] < date["y"]
    # A small phone shows about 560 pixels below the browser's own bars.
    assert date["y"] + date["height"] < 560
    assert box(page, ".sky")["width"] <= 110


# --- Section bar and cards: items 4, 16 and 17 -----------------------------

@pytest.mark.parametrize("width", [PHONE, 390, 768, DESKTOP])
def test_all_section_links_are_on_the_screen(open_home, width):
    page = open_home(width)
    open_kundli(page)
    links = page.locator(".sections a")
    assert links.count() == 7
    rows = set()
    for number in range(7):
        place = links.nth(number).bounding_box()
        assert place["x"] >= 0
        assert place["x"] + place["width"] <= width
        assert place["height"] >= 44
        rows.add(place["y"])
    assert len(rows) == 1
    page.click(".sections >> text=Reports")
    page.wait_for_timeout(1200)
    bar = box(page, ".sections")
    assert box(page, "#reports")["y"] >= bar["y"] + bar["height"]


@pytest.mark.parametrize("width", [PHONE, 640, 768, 960, DESKTOP])
def test_rows_of_cards_have_no_gap(open_home, width):
    page = open_home(width)
    unfold(page)
    # The twelve tools with their own page, the twelve parts of the kundli and
    # the six reasons to trust.
    for selector, count in (
        (".tools >> nth=0", 12), (".tools >> nth=1", 12), (".reasons", 6),
        (".books", len(ALL_REPORTS)),
    ):
        cards = page.locator(selector).locator(":scope > li")
        assert cards.count() == count, selector
        columns = page.locator(selector).evaluate(
            "list => getComputedStyle(list).gridTemplateColumns.split(' ').length"
        )
        in_row = {}
        for number in range(count):
            place = cards.nth(number).bounding_box()
            top = round(place["y"])
            # The Year Ahead is as wide as its whole row.
            whole = cards.nth(number).evaluate(
                "e => e.offsetWidth > .9 * e.parentElement.offsetWidth"
            )
            in_row[top] = in_row.get(top, 0) + (columns if whole else 1)
        # Every row is full, so no card stands alone beside an empty place.
        assert set(in_row.values()) == {columns}, (selector, in_row, columns)


@pytest.mark.parametrize(
    "width", [SMALL_PHONE, PHONE, 390, 640, 768, 960, DESKTOP]
)
def test_nothing_is_wider_than_the_screen(open_home, width):
    page = open_home(width)
    extra = "document.documentElement.scrollWidth - innerWidth"
    assert page.evaluate(extra) <= 0
    open_kundli(page)
    assert page.evaluate(extra) <= 0
    page.click("label[for=style-south]")
    assert page.evaluate(extra) <= 0


# --- The moving sky --------------------------------------------------------

def moon_moves(page):
    """Takes the first page. True if the Moon changes its place."""
    before = box(page, ".sky .at-Moon")
    page.wait_for_timeout(700)
    after = box(page, ".sky .at-Moon")
    return abs(before["x"] - after["x"]) + abs(before["y"] - after["y"]) > 1


@pytest.mark.parametrize("with_javascript", [True, False])
def test_sky_moves_and_can_be_paused(open_home, with_javascript):
    page = open_home(DESKTOP, java_script_enabled=with_javascript)
    page.wait_for_timeout(1000)
    assert moon_moves(page)
    label = page.locator("label.still")
    assert label.inner_text() == "Pause animation"
    page.click("label.still")
    # A busy computer may still draw a frame from before the click.
    page.wait_for_timeout(500)
    assert not moon_moves(page)
    # The switch says what it will do next.
    assert label.inner_text() == "Resume animation"
    page.click("label.still")
    assert moon_moves(page)
    assert label.inner_text() == "Pause animation"


def test_pause_holds_on_the_other_pages(open_home, address):
    """Pausing on the first page keeps the stars still on the next pages, and
    their own switch, in the footer, says so and can start them again."""
    page = open_home(DESKTOP)
    page.click("label.still")
    page.goto(address + "/love-or-arranged")
    assert page.evaluate("document.documentElement.classList.contains('still-page')")
    label = page.locator("footer label.still")
    assert label.inner_text() == "Resume animation"
    label.click()
    assert label.inner_text() == "Pause animation"
    assert not page.evaluate("document.documentElement.classList.contains('still-page')")


def test_sky_stands_still_for_people_who_want_less_motion(open_home):
    page = open_home(DESKTOP, reduced_motion="reduce")
    page.wait_for_timeout(1000)
    assert not moon_moves(page)


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_planets_stay_on_their_orbit_lines(open_home, width):
    """The distance from the Sun must fit the circle that is drawn."""
    page = open_home(width, reduced_motion="reduce")
    sky = box(page, ".sky")
    middle_x = sky["x"] + sky["width"] / 2
    middle_y = sky["y"] + sky["height"] / 2
    # From the middle of the Sun outwards. Nothing may touch its neighbour.
    reach = box(page, ".sky .sun")["width"] / 2
    for names, radius in ((("Moon", "Mercury"), 50), (("Venus", "Mars"), 75),
                          (("Jupiter", "Rahu"), 107),
                          (("Saturn", "Ketu"), 145)):
        away = radius / 400 * sky["width"]
        largest = max(
            box(page, f".sky .at-{name}")["width"] for name in names
        )
        assert away - largest / 2 >= reach, names
        reach = away + largest / 2
    for name, radius in (("Moon", 50), ("Mars", 75), ("Rahu", 107),
                         ("Ketu", 145)):
        planet = box(page, f".sky .at-{name}")
        across = planet["x"] + planet["width"] / 2 - middle_x
        down = planet["y"] + planet["height"] / 2 - middle_y
        distance = (across ** 2 + down ** 2) ** 0.5
        assert abs(distance - radius / 400 * sky["width"]) < 1.5, name


# --- Paid reports ----------------------------------------------------------

# Reports that need no answers besides the birth details, so they can be bought
# in a few clicks.
REPORT_IDS = ("spouse", "career", "business", "love", "yogas")
OTHER_PAGES = (
    "/", "/method", "/about", "/find-report", "/privacy", "/terms",
    "/refund-policy", "/contact",
)
DRAWINGS = {
    "spouse": ".window svg", "career": ".year svg", "business": ".window svg",
    "love": ".window svg", "yogas": ".yoga-bars svg",
}


def click_card(page, card):
    """Clicks near the top left corner of a card, away from its button."""
    unfold(page)
    card.scroll_into_view_if_needed()
    with page.expect_navigation():
        card.click(position={"x": 12, "y": 60})


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_home_card_is_clickable_and_remembers_the_report(open_home, width):
    page = open_home(width)
    career = page.locator(".books > li").filter(
        has=page.locator("a.get[href*='report=career']")
    )
    click_card(page, career)
    assert "report=career" in page.url
    assert page.locator("strong", has_text="kundli first").is_visible()
    fill_birth(page)
    send(page)
    assert page.url.endswith("#report-career")
    # The page glides down to the card. That takes a second or two.
    page.wait_for_timeout(2500)
    card = box(page, "#report-career")
    assert 0 <= card["y"] < HEIGHT


@pytest.mark.parametrize("width", ALL_WIDTHS)
def test_every_kundli_card_leads_to_its_report(open_home, width):
    page = open_home(width)
    errors = []
    page.on("console", lambda message: errors.append(message.text))
    open_kundli(page)
    kundli = page.url
    for report_id in REPORT_IDS:
        page.goto(kundli)
        click_card(page, page.locator(f"#report-{report_id}"))
        assert "/order/" in page.url
        page.click("button.wide")
        page.click("text=Payment succeeds")
        page.wait_for_selector("article.report", timeout=20000)
        drawing = box(page, DRAWINGS[report_id])
        assert drawing["width"] > 100 and drawing["height"] > 5
        extra = "document.documentElement.scrollWidth - innerWidth"
        assert page.evaluate(extra) <= 0, report_id
    assert errors == []


def test_printed_report_keeps_the_drawing_and_drops_the_buttons(open_home):
    page = open_home(DESKTOP)
    for report_id in REPORT_IDS:
        page.goto(page.url.split("/sample-report")[0].rstrip("/")
                  + f"/sample-report/{report_id}")
        page.emulate_media(media="print")
        assert page.locator(DRAWINGS[report_id]).first.is_visible()
        assert page.locator(".ai-label").first.is_visible()
        for hidden in (".top", "footer", ".contents"):
            assert not page.locator(hidden).first.is_visible()
        page.emulate_media(media="screen")


@pytest.mark.parametrize("with_javascript", [True, False])
def test_failed_payment_can_be_tried_again(open_home, with_javascript):
    """The payment fails, is left, and then succeeds. One report comes."""
    page = open_home(PHONE, java_script_enabled=with_javascript)
    open_kundli(page)
    page.click("#report-business .get")
    order = page.url
    page.click("button.wide")
    page.click("text=Payment fails")
    assert page.url == order
    assert "did not go through" in page.inner_text(".error")
    assert page.locator("article.report").count() == 0

    page.click("button.wide")
    page.click("text=Leave without paying")
    assert page.url.startswith(order)
    assert page.locator("article.report").count() == 0

    page.click("button.wide")
    page.click("text=Payment succeeds")
    if not with_javascript:
        page.click("text=Write my report")
    page.wait_for_selector("article.report", timeout=20000)
    assert page.url == order
    # text_content, because the browser skips chapters far below the screen
    # until they are scrolled to (content-visibility in book.css).
    report = page.locator(".one-report").text_content()
    assert "What your chart leans towards" in report


def test_everything_works_without_javascript(open_home):
    page = open_home(PHONE, java_script_enabled=False)
    open_kundli(page)
    kundli = page.url
    assert page.locator("#d1 svg.north").is_visible()
    page.click("label[for=style-south]")
    assert page.locator("#d1 svg.south").is_visible()
    assert not page.locator("#d1 svg.north").is_visible()
    assert page.locator("#question-manglik").is_visible()
    for report_id in REPORT_IDS:
        page.goto(kundli)
        page.click(f"#report-{report_id} .get")
        page.click("button.wide")
        page.click("text=Payment succeeds")
        page.click("text=Write my report")
        # A report in chapters has an article for each chapter.
        assert page.locator(".one-report").is_visible()
        assert page.locator("article.report").first.is_visible()


def press_tab_until(page, test, most=80):
    """Presses Tab until the JavaScript test is true for the focused element."""
    for _ in range(most):
        page.keyboard.press("Tab")
        if page.evaluate(f"(e => {test})(document.activeElement)"):
            return
    raise AssertionError(f"Tab never reached: {test}")


def focus_is_visible(page):
    """True if the focused element, its label or its ::after has an outline.

    On the report cards the ::after covers the whole card.
    """
    return page.evaluate("""() => {
        const focused = document.activeElement;
        const marked = [focused, focused.parentElement, ...(focused.labels || []),
                        ...document.querySelectorAll(`label[for="${focused.id}"]`)];
        const looks = marked.map((e) => getComputedStyle(e));
        looks.push(getComputedStyle(focused, "::after"));
        return looks.some((look) =>
            look.outlineStyle !== "none" && parseFloat(look.outlineWidth) > 0);
    }""")


def test_the_whole_way_with_the_keyboard_only(open_home):
    page = open_home(DESKTOP)
    press_tab_until(page, 'e.id === "still"')
    assert focus_is_visible(page)
    page.keyboard.press("Space")
    assert page.is_checked("#still")

    press_tab_until(page, 'e.name === "day"')
    assert focus_is_visible(page)
    page.keyboard.type("14")
    page.keyboard.press("Tab")
    page.keyboard.type("Feb")
    page.keyboard.press("Tab")
    page.keyboard.type("1996")
    press_tab_until(page, 'e.name === "hour"')
    page.keyboard.type("10")
    page.keyboard.press("Tab")
    page.keyboard.type("20")
    press_tab_until(page, 'e.name === "ampm"')
    assert focus_is_visible(page)
    page.keyboard.press("Space")
    press_tab_until(page, 'e.id === "place-text"')
    page.keyboard.type("Nagpur")
    page.wait_for_selector("#place-list li")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    assert page.input_value("#place-id")
    press_tab_until(page, 'e.type === "submit"')
    assert focus_is_visible(page)
    with page.expect_navigation():
        page.keyboard.press("Enter")
    assert "14 February 1996, 10:20 AM" in page.inner_text(".intro")

    press_tab_until(page, 'e.name === "style"')
    assert focus_is_visible(page)
    page.keyboard.press("ArrowRight")
    assert page.is_checked("#style-south")

    press_tab_until(page, 'e.closest("#report-yogas") && e.matches(".get")')
    assert focus_is_visible(page)
    with page.expect_navigation():
        page.keyboard.press("Enter")
    press_tab_until(page, 'e.matches("button.wide")')
    assert focus_is_visible(page)
    with page.expect_navigation():
        page.keyboard.press("Enter")
    press_tab_until(page, 'e.value === "paid"')
    page.keyboard.press("Enter")
    page.wait_for_selector("article.report", timeout=20000)
    press_tab_until(page, 'e.matches(".contents a")')
    assert focus_is_visible(page)
    press_tab_until(page, 'e.matches(".pick-north")')
    assert focus_is_visible(page)
    page.keyboard.press("ArrowRight")
    assert page.locator(".chart-row .south").first.is_visible()
    press_tab_until(page, 'e.matches(".term")')
    assert focus_is_visible(page)
    page.keyboard.press("Enter")
    note = page.locator(".word-note:popover-open")
    note.wait_for()
    assert note.is_visible()
    page.keyboard.press("Escape")
    assert note.count() == 0


@pytest.mark.parametrize("width", ALL_WIDTHS)
def test_other_pages_fit_and_have_no_console_errors(open_home, width):
    page = open_home(width)
    errors = []
    page.on("console", lambda message: errors.append(message.text))
    page.on("pageerror", lambda error: errors.append(str(error)))
    start = page.url.rstrip("/")
    # Every sample, because the big line at the top differs: a date range, one
    # long date (muhurta) or a count (yogas).
    samples = [f"/sample-report/{kind.id}" for kind in ALL_REPORTS]
    for path in (*OTHER_PAGES, *samples, "/nothing-here"):
        page.goto(start + path)
        extra = "document.documentElement.scrollWidth - innerWidth"
        assert page.evaluate(extra) <= 0, path
    # The browser itself notes that the last page is a 404.
    assert len(errors) == 1 and "404" in errors[0], errors


# --- Found in a review -----------------------------------------------------

def open_order(page, kind="career"):
    """Takes the first page. Goes on to an unpaid order of that report."""
    open_kundli(page)
    with page.expect_navigation():
        page.click(f"#report-{kind} .get")


def test_a_wrong_form_leads_to_the_first_wrong_field(open_home):
    page = open_home(PHONE)
    fill_birth(page)
    page.fill("[name=hour]", "13")
    page.fill("[name=place_text]", "")
    send(page)
    assert page.evaluate("document.activeElement.name") == "hour"
    wrong = page.locator("[name=hour][aria-invalid=true]")
    assert wrong.get_attribute("aria-describedby") == "time-error"
    page.fill("[name=hour]", "10")
    assert page.locator("fieldset [aria-invalid]").count() == 0
    assert page.locator("#place-text[aria-invalid=true]").count() == 1


def test_a_missing_am_or_pm_is_marked_at_its_buttons(open_home):
    page = open_home(PHONE)
    fill_birth(page)
    page.evaluate("document.querySelector('#am').checked = false")
    send(page)
    assert page.inner_text("#time-error") == "Choose AM or PM."
    colour = "e => getComputedStyle(e).borderTopColor"
    button = page.locator("label[for=am]").evaluate(colour)
    number = page.locator("[name=hour]").evaluate(colour)
    other_number = page.locator("[name=day]").evaluate(colour)
    assert button != number == other_number
    # Numbers alone do not clear the message.
    page.fill("[name=hour]", "11")
    assert page.locator("#time-error").is_visible()
    page.click("label[for=pm]")
    assert not page.locator("#time-error").is_visible()


def test_no_place_found_goes_away_with_the_field(open_home):
    page = open_home(PHONE)
    page.locator("#place-text").press_sequentially("Qqqqxyz")
    page.wait_for_selector("#place-none:not([hidden])")
    page.click(".coordinates summary")
    assert not page.locator("#place-none").is_visible()
    assert page.locator("#latitude").is_visible()


def test_a_sample_leads_back_to_the_order(open_home):
    page = open_home(PHONE)
    open_order(page)
    order = page.url
    with page.expect_navigation():
        page.click("text=See sample")
    button = page.locator("[data-way-back]").first
    assert button.inner_text() == "Back to my order"
    with page.expect_navigation():
        button.click()
    assert page.url == order


def test_a_sample_leads_to_the_card_on_the_own_kundli(open_home):
    """Who has read the sample wants to buy, not to start at the top."""
    page = open_home(PHONE)
    open_kundli(page)
    kundli = page.url.split("#")[0]
    page.goto(kundli.split("/kundli/")[0] + "/sample-report/milan")
    button = page.locator("[data-way-back]").first
    assert button.inner_text() == "Get this report"
    assert not page.locator("[data-first-time]").is_visible()
    with page.expect_navigation():
        button.click()
    assert page.url == kundli + "#report-milan"
    page.wait_for_timeout(2500)
    playwright_api.expect(page.locator("#report-milan")).to_be_in_viewport()


def test_payment_is_one_tap_away_on_a_phone(open_home):
    page = open_home(PHONE)
    open_order(page)
    link = page.locator("a[href='#pay']:visible")
    place = link.bounding_box()
    assert place["y"] + place["height"] < HEIGHT
    link.click()
    pay = page.locator("#pay button.wide")
    playwright_api.expect(pay).to_be_in_viewport()


def test_a_quick_enter_opens_the_note_of_a_word_below_the_screen(
        browser, address):
    """Tab moves the page smoothly. With a quick Enter the word is not on the
    screen yet, and its note was closed again at once."""
    page = browser.new_page(viewport={"width": DESKTOP, "height": HEIGHT})
    page.goto(f"{address}/sample-report/career")
    opened = page.evaluate("""async () => {
        const words = document.querySelectorAll("article.report .term");
        const word = words[words.length - 1];
        const pause = (ms) => new Promise((done) => setTimeout(done, ms));
        scrollTo({ top: 0, behavior: "instant" });
        await pause(100);
        const below = word.getBoundingClientRect().top > innerHeight;
        word.click();
        await pause(100);
        scrollBy({ top: 40, behavior: "instant" });  // on its way there
        await pause(200);
        const open = () => !!document.querySelector(".word-note:popover-open");
        const early = open();
        word.scrollIntoView({ behavior: "instant", block: "center" });
        await pause(200);
        const there = open();
        scrollTo({ top: 0, behavior: "instant" });
        await pause(200);
        return [below, early, there, open()];
    }""")
    page.close()
    # It stays while the page moves to the word, and goes when the word goes.
    assert opened == [True, True, True, False]


def test_a_click_keeps_the_note_of_a_word_open(open_home):
    page = open_home(DESKTOP)
    page.goto(page.url + "sample-report/career")
    assert page.locator(".word-note:visible").count() == 0
    word = page.locator("article.report .term").first
    word.hover()
    note = page.locator(".word-note:popover-open")
    assert note.count() == 1
    word.click()
    page.wait_for_timeout(400)
    assert note.count() == 1
    page.keyboard.press("Escape")
    assert note.count() == 0


def test_the_pdf_links_follow_the_chart_style(open_home):
    page = open_home(PHONE)
    open_order(page, "love")
    with page.expect_navigation():
        page.click("button.wide")
    with page.expect_navigation():
        page.click("[value=paid]")
    page.wait_for_selector("article.report", timeout=20000)
    # One button at the top, one in the bar below and one after the report.
    links = page.locator("a:visible", has_text=re.compile(
        r"^\s*Open (my report \(PDF\)|the PDF)\s*$"
    ))
    assert links.count() == 3
    for number in range(3):
        href = links.nth(number).get_attribute("href")
        assert "size=phone" in href and "style" not in href
    page.click(".styles label >> text=South Indian")
    assert links.count() == 3
    for number in range(3):
        href = links.nth(number).get_attribute("href")
        assert "size=phone" in href and "style=south" in href


@pytest.mark.parametrize("width", [SMALL_PHONE, PHONE, DESKTOP])
def test_a_paid_report_is_handed_over_on_the_first_screen(open_home, width):
    """The buyer sees the cover and the PDF button without scrolling far."""
    page = open_home(width)
    open_order(page, "love")
    with page.expect_navigation():
        page.click("button.wide")
    with page.expect_navigation():
        page.click("[value=paid]")
    page.wait_for_selector("article.report", timeout=20000)
    words = "Download my report (PDF)"
    if width < 640:
        words = "Open my report (PDF)"
    button = page.locator("a:visible", has_text=words)
    assert button.count() == 1
    assert page.locator(".book-cover h1").is_visible()
    box = button.bounding_box()
    assert box["height"] >= 44
    if width < 640:
        # What a small phone shows below the address bar of the browser.
        page.set_viewport_size({"width": width, "height": 640})
        box = button.bounding_box()
        assert box["y"] + box["height"] <= 640
    assert box["y"] + box["height"] <= 900
    # Title, name and chart stand inside the doorway, above its step.
    cover = page.locator(".book-cover").bounding_box()
    for part in ("h1", ".cover-born", ".cover-chart"):
        inside = page.locator(f".book-cover {part}").bounding_box()
        assert inside["x"] >= cover["x"] + cover["width"] * 0.05
        assert (inside["x"] + inside["width"]
                <= cover["x"] + cover["width"] * 0.95)
        assert (inside["y"] + inside["height"]
                <= cover["y"] + cover["height"] - cover["width"] * 0.18)
    assert page.evaluate(
        "document.documentElement.scrollWidth <= innerWidth"
    )


@pytest.mark.parametrize("width", [SMALL_PHONE, PHONE, DESKTOP])
def test_the_way_to_pay_stays_in_reach_on_a_phone(open_home, width):
    """The bar ends above the payment form and never covers its button."""
    page = open_home(width)
    open_order(page, "love")
    bar = page.locator(".phone-bar")
    if width == DESKTOP:
        assert not bar.is_visible()
        assert page.locator("a:has-text('Go to payment')").is_visible()
        return
    assert not page.locator("a:has-text('Go to payment')").is_visible()
    place = bar.bounding_box()
    assert place["y"] + place["height"] <= HEIGHT + 1
    assert place["y"] > HEIGHT / 2
    bar.locator("a").click()
    page.wait_for_timeout(1200)
    pay = page.locator("#pay button.wide")
    pay.scroll_into_view_if_needed()
    on_top = pay.evaluate("""node => {
        const box = node.getBoundingClientRect();
        const middle = [box.x + box.width / 2, box.y + box.height / 2];
        return document.elementFromPoint(...middle) === node;
    }""")
    assert on_top


def test_the_chapters_and_the_pdf_stay_in_reach_on_a_phone(open_home):
    page = open_home(PHONE)
    open_order(page, "love")
    with page.expect_navigation():
        page.click("button.wide")
    with page.expect_navigation():
        page.click("[value=paid]")
    page.wait_for_selector("article.report", timeout=20000)
    page.locator("article.report").nth(2).scroll_into_view_if_needed()
    bar = page.locator(".read-bar")
    place = bar.bounding_box()
    assert HEIGHT / 2 < place["y"] <= HEIGHT + 1 - place["height"]
    assert bar.locator("a:visible").count() == 2
    bar.locator("a", has_text="Chapters").click()
    page.wait_for_function("""half => {
        const top = document.querySelector("#love-contents")
            .getBoundingClientRect().top;
        return top >= 8 && top < half;
    }""", arg=HEIGHT / 2, timeout=5000)


# The share menu of a phone does not exist in the test browser.
SHARE_MENU = """
    window.sent = [];
    navigator.canShare = () => true;
    navigator.share = async (what) => { sent.push(what.files[0].name); };
"""


@pytest.mark.parametrize("trouble", ["busy", "no internet"])
def test_sending_the_pdf_never_ends_in_silence(open_home, trouble):
    """A busy server is asked again. Without internet the button says what
    the next tap will do."""
    page = open_home(PHONE)
    page.add_init_script(SHARE_MENU)
    open_order(page, "love")
    asked = []

    def answer(route):
        """Answers the first two requests for the file with the trouble."""
        if route.request.method == "HEAD":
            route.continue_()
            return
        asked.append(1)
        if trouble == "no internet":
            route.abort()
        elif len(asked) < 3:
            route.fulfill(status=503, headers={"Retry-After": "1"})
        else:
            route.continue_()

    page.route("**/report.pdf*", answer)
    with page.expect_navigation():
        page.click("button.wide")
    with page.expect_navigation():
        page.click("[value=paid]")
    page.wait_for_selector("article.report", timeout=20000)
    button = page.locator("[data-send-file]")
    button.click()
    if trouble == "busy":
        page.wait_for_function("() => sent.length === 1", timeout=20000)
        assert button.inner_text() == "Send the PDF"
        return
    page.wait_for_function(
        "() => document.querySelector('[data-send-file]').textContent"
        " === 'Send the link instead'", timeout=5000,
    )
    # Now it is a plain link again, which opens WhatsApp.
    assert button.evaluate("""link => {
        let stopped;
        document.addEventListener("click", (event) => {
            stopped = event.defaultPrevented;
            event.preventDefault();
        }, { once: true });
        link.click();
        return !stopped && link.href.startsWith("https://wa.me/");
    }""")


@pytest.mark.parametrize("width", [SMALL_PHONE, PHONE, DESKTOP])
def test_shift_tab_never_hides_behind_the_section_links(open_home, width):
    page = open_home(width)
    open_kundli(page)
    page.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
    page.locator("footer a").last.focus()
    hidden = """() => {
        const e = document.activeElement;
        if (!e.closest("main") || e.closest(".sections")) return "";
        if (e.matches(".unseen, .get")) return "";
        const bar = document.querySelector(".sections").getBoundingClientRect();
        const at = e.getBoundingClientRect();
        return at.bottom <= bar.bottom && bar.top <= 0 ? e.textContent : "";
    }"""
    for _ in range(90):
        page.keyboard.press("Shift+Tab")
        assert page.evaluate(hidden) == ""


def test_less_motion_leaves_no_empty_stop_for_the_keyboard(open_home):
    page = open_home(DESKTOP, reduced_motion="reduce")
    for _ in range(12):
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.id") != "still"
        if page.evaluate("document.activeElement.name") == "day":
            return
    raise AssertionError("The form was not reached")


def test_chosen_buttons_can_be_told_apart_in_high_contrast(open_home):
    page = open_home(PHONE, forced_colors="active")
    page.click("label[for=pm]")
    colour = "e => getComputedStyle(e).backgroundColor"
    am = page.locator("label[for=am]").evaluate(colour)
    pm = page.locator("label[for=pm]").evaluate(colour)
    assert am != pm


# --- Kundlis kept on this device (kept.js) ------------------------------------

def kept_names(page):
    """Takes the first page. Gives the names on the list, from the top."""
    return page.locator("#kept a").all_inner_texts()


def test_a_kundli_is_kept_only_if_asked(open_home, address):
    page = open_home(PHONE)
    assert page.locator("#kept").is_hidden()
    open_kundli(page)
    kundli = page.url
    page.goto(address)
    assert page.locator("#kept").is_hidden()

    page.goto(kundli)
    page.click("text=Keep this kundli for later")
    page.fill("#keep-name", " Amma <b> ")
    page.click("#keep-here button >> nth=0")
    assert "Kept as Amma <b>." in page.inner_text("#keep-here")
    page.reload()
    assert page.input_value("#keep-name") == "Amma <b>"
    page.fill("#keep-name", "Nanna")
    page.press("#keep-name", "Enter")

    # Someone who comes back for one report is led straight to it.
    page.goto(f"{address}/?report=year#birth")
    assert kept_names(page) == ["Nanna"]
    page.click("text=Nanna")
    assert page.url == f"{kundli.split('#')[0]}#report-year"

    page.goto(address)
    page.click("[aria-label='Remove Nanna from this device']")
    assert page.locator("#kept").is_hidden()
    assert page.evaluate("document.activeElement.name") == "day"
    assert page.evaluate("localStorage.getItem('kept-kundlis')") is None


def test_the_list_drops_what_is_gone_or_not_ours(open_home, address):
    page = open_home(PHONE)
    page.evaluate("""localStorage.setItem("kept-kundlis", JSON.stringify([
        {name: "Old", path: "/kundli/a-kundli-that-is-gone"},
        {name: "Bad", path: "javascript:alert(1)"},
        {name: "Far", path: "//example.com/kundli/x"}, 5, null]))""")
    page.reload()
    assert kept_names(page) == ["Old"]
    page.click("text=Old")
    page.wait_for_selector("text=This kundli is not here")
    page.goto(address)
    assert page.locator("#kept").is_hidden()


@pytest.mark.parametrize("width", [SMALL_PHONE, PHONE])
def test_planets_that_share_a_place_fit_on_a_phone(open_home, width):
    """In this chart four planets are the strongest together."""
    page = open_home(width)
    fill_birth(page)
    page.fill("[name=day]", "14")
    page.select_option("[name=month]", "5")
    page.fill("[name=year]", "1995")
    page.fill("[name=hour]", "6")
    send(page)
    unfold(page)
    assert "Strongest (tied)" in page.inner_text("#question-strength")
    assert page.locator(
        "#question-strength .now > div:first-child .planet"
    ).count() == 4
    assert page.evaluate(
        "document.documentElement.scrollWidth <= window.innerWidth"
    )


# --- Lower cards and folded reasons on a phone -------------------------------

@pytest.mark.parametrize("width", [SMALL_PHONE, PHONE])
@pytest.mark.parametrize("on_kundli", [False, True])
def test_price_and_button_share_a_line_on_a_phone(open_home, width, on_kundli):
    page = open_home(width)
    if on_kundli:
        open_kundli(page)
    unfold(page)
    # Cards far down get their real size only when they come near.
    page.evaluate("""() => document.querySelectorAll(".offers").forEach(
      (part) => { part.style.contentVisibility = "visible"; })""")
    cards = page.locator(".card.book")
    assert cards.count() == len(ALL_REPORTS)
    for number in range(cards.count()):
        card = cards.nth(number)
        card.scroll_into_view_if_needed()
        price = card.locator(".card-foot strong").bounding_box()
        button = card.locator(".get").bounding_box()
        sample = card.locator(".card-foot a").bounding_box()
        whole = card.bounding_box()
        # On the narrowest phones the button has a line of its own.
        if width == SMALL_PHONE:
            assert price["y"] + price["height"] <= button["y"]
        else:
            assert price["x"] + price["width"] < button["x"]
            middle = price["y"] + price["height"] / 2
            assert button["y"] < middle < button["y"] + button["height"]
            assert sample["x"] + sample["width"] <= price["x"]
        for part in (button, sample):
            assert part["x"] + part["width"] <= whole["x"] + whole["width"]
            assert part["height"] >= 44


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_reasons_open_with_a_tap(open_home, width):
    page = open_home(width)
    open_kundli(page)
    reasons = page.locator("#questions details.why")
    assert reasons.count() == 4
    table = reasons.first.locator("table")
    assert not table.is_visible()
    reasons.first.locator("summary").click()
    assert table.is_visible()


def test_reasons_are_open_without_javascript(open_home):
    page = open_home(PHONE, java_script_enabled=False)
    open_kundli(page)
    assert page.locator("#questions details.why table").first.is_visible()


# --- The order of things on a phone (phone.js and the menu at the bottom) -----

def folded(page):
    """Gives how many parts of the page show only their heading."""
    return page.locator(".folded").count()


def test_long_parts_of_the_first_page_are_folded_on_a_phone_only(open_home):
    assert folded(open_home(DESKTOP)) == 0
    assert folded(open_home(PHONE)) > 0


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_long_parts_of_a_kundli_open_with_a_tap(open_home, width):
    page = open_home(width)
    open_kundli(page, folded=True)
    assert not page.locator("#d9 .north").is_visible()
    # The birth chart is open. On a phone its list of planets is not.
    assert page.locator("#d1 .north").is_visible()
    assert page.locator("#planets .planets").is_visible() == (width == DESKTOP)
    # The line of a closed check already says what was found.
    line = page.locator("#question-manglik .fold-button")
    found = page.locator("#question-manglik .result").text_content()
    assert line.locator("small").inner_text() == found
    assert line.get_attribute("aria-expanded") == "false"
    line.click()
    assert page.locator("#question-manglik .result").is_visible()
    assert line.get_attribute("aria-expanded") == "true"


@pytest.mark.parametrize("on_kundli", [False, True])
def test_no_report_is_hidden_on_a_phone(open_home, on_kundli):
    page = open_home(PHONE)
    if on_kundli:
        open_kundli(page, folded=True)
    page.locator(".books").scroll_into_view_if_needed()
    names = page.locator(".books .hook:visible").all_text_contents()
    assert len(names) == len(ALL_REPORTS)
    # What people buy most stands first.
    assert names[:2] == ["Career Report (5 Years)", "Marriage Timing Report"]
    # Each book has a cover that is really drawn.
    for number in range(len(names)):
        cover = page.locator(".books .cover").nth(number)
        cover.scroll_into_view_if_needed()
        drawn = cover.evaluate(
            "e => e.querySelector('use').getBoundingClientRect().height"
        )
        assert drawn > 80, names[number]


@pytest.mark.parametrize("scripts", [True, False])
def test_topic_buttons_show_one_topic(open_home, scripts):
    page = open_home(PHONE, java_script_enabled=scripts)
    shown = page.locator(".books > li:visible .hook")
    assert shown.count() == len(ALL_REPORTS)
    page.click("label[for=topic-work]")
    assert shown.all_text_contents() == [
        "Career Report (5 Years)", "Money and Wealth Report",
        "Business or Job Report",
    ]
    page.click("label[for=topic-dates]")
    assert shown.all_text_contents() == [
        "Year Ahead Report (Varshphal)", "Muhurat Report (Good Dates)",
    ]
    # The offer for all twelve stays in view, and so does the way back.
    assert page.locator(".card.bundle").is_visible()
    page.click("label[for=topic-all]")
    assert shown.count() == len(ALL_REPORTS)


def test_a_link_shows_a_card_of_another_topic(open_home):
    page = open_home(PHONE)
    open_kundli(page)
    page.click("label[for=topic-work]")
    assert not page.locator("#report-yogas").is_visible()
    page.goto(page.url.split("#")[0] + "#report-yogas")
    playwright_api.expect(page.locator("#report-yogas")).to_be_in_viewport()


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_the_way_to_all_twelve(open_home, width):
    page = open_home(width)
    page.click(".to-bundle")
    playwright_api.expect(page.locator(".card.bundle .hook")).to_be_in_viewport()
    assert page.locator(".bundle-books li:visible").count() == len(REPORTS)


def test_nothing_is_folded_without_javascript(open_home):
    page = open_home(PHONE, java_script_enabled=False)
    assert folded(page) == 0
    assert page.locator(".books .card").last.is_visible()


def test_a_link_opens_the_folded_part_it_leads_to(open_home):
    page = open_home(PHONE)
    open_kundli(page, folded=True)
    assert not page.locator("#planets .planets").is_visible()
    page.goto(page.url.split("#")[0] + "#planets")
    playwright_api.expect(page.locator("#planets .planets")).to_be_visible()
    # The same from another page, and with the Back button.
    address = page.url.split("#")[0]
    page.goto("about:blank")
    page.goto(address + "#report-yogas")
    card = page.locator("#report-yogas")
    playwright_api.expect(card).to_be_in_viewport()
    with page.expect_navigation():
        card.locator("text=See sample").click()
    page.go_back()
    playwright_api.expect(page.locator("#report-yogas")).to_be_visible()


@pytest.mark.parametrize("width", [SMALL_PHONE, PHONE, 390])
def test_the_bottom_menu_stays_in_reach_on_a_phone(open_home, width):
    page = open_home(width)
    links = page.locator(".tabs a")
    assert links.count() == 5
    for number in range(5):
        place = links.nth(number).bounding_box()
        assert place["height"] >= 44
        assert place["y"] + place["height"] <= HEIGHT
        assert links.nth(number).evaluate("e => e.scrollWidth <= e.clientWidth")
    # The end of the page is above the menu.
    page.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
    last = page.locator("footer p").last.bounding_box()
    assert last["y"] + last["height"] <= page.locator(".tabs").bounding_box()["y"]
    page.set_viewport_size({"width": DESKTOP, "height": HEIGHT})
    assert not page.locator(".tabs").is_visible()


def test_pages_with_a_bar_or_a_payment_have_no_bottom_menu(open_home):
    page = open_home(PHONE)
    start = page.url.rstrip("/")
    open_order(page)
    assert page.locator(".tabs").count() == 0
    page.goto(f"{start}/sample-report/spouse")
    assert page.locator(".tabs").count() == 0
    assert page.locator(".buy-bar").is_visible()
