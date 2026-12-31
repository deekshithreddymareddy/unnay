"""The free pages in a real browser: they fit the screen, and on a wide one
the form stands at the top. Skipped like test_browser.py."""

import pytest
from test_browser import (  # noqa: F401 (fixtures)
    DESKTOP, PHONE, SMALL_PHONE, address, browser, open_home,
)
from test_free_tools import BIRTH
from test_next_step import ANSWERS
from test_web_all_pages import PUBLIC_PAGES

FREE_PAGES = [path for path in PUBLIC_PAGES
              if not path.startswith("/sample-report")]
BIG_PHONE = 412
TOO_WIDE = "document.documentElement.scrollWidth - innerWidth"
# Fills the birth form of the page like a visitor and sends it.
SEND = """(birth) => {
    const form = document.querySelector("form.birth");
    for (const [name, value] of Object.entries(birth)) {
        let fields = [...form.querySelectorAll(`[name="${name}"]`)];
        if (!fields.length) {
            const field = document.createElement("input");
            field.type = "hidden";
            field.name = name;
            form.append(field);
            fields = [field];
        }
        for (const field of fields) {
            if (field.type === "radio") field.checked = field.value === value;
            else field.value = value;
        }
    }
    form.submit();
}"""
TOPS = """() => {
    const top = (item) => item.getBoundingClientRect().top + scrollY;
    const main = document.querySelector("main");
    return [top(main.querySelector("form.birth")),
            top(main.firstElementChild)];
}"""


@pytest.mark.parametrize("width", [SMALL_PHONE, PHONE, DESKTOP])
def test_every_free_page_fits(open_home, width):  # noqa: F811
    page = open_home(width)
    start = page.url.rstrip("/")
    wide = []
    for path in FREE_PAGES:
        page.goto(start + path)
        if page.evaluate(TOO_WIDE) > 0:
            wide.append(path)
    assert wide == []


@pytest.mark.parametrize("width", [SMALL_PHONE, PHONE, DESKTOP])
def test_every_free_answer_fits(open_home, width):  # noqa: F811
    page = open_home(width)
    start = page.url.rstrip("/")
    wide = []
    for path in ANSWERS:
        page.goto(start + path)
        with page.expect_navigation():
            page.evaluate(SEND, BIRTH)
        assert page.locator("form.birth").count() == 0, path
        if page.evaluate(TOO_WIDE) > 0:
            wide.append(path)
    assert wide == []


# Gives every date, time and span of a table that runs over two lines.
IN_TWO = r"""() => {
    const months = "(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*";
    const piece = new RegExp(
        `\\d{1,2}\\s${months}(?:\\s\\d{4})?|${months}\\s\\d{4}` +
        "|\\d{1,2}:\\d\\d\\s[AP]M", "g");
    const found = [];
    for (const cell of document.querySelectorAll("main :is(td, th, dd)")) {
        const walk = document.createTreeWalker(cell, NodeFilter.SHOW_TEXT);
        while (walk.nextNode()) for (const part of walk.currentNode.data.matchAll(piece)) {
            const range = document.createRange();
            range.setStart(walk.currentNode, part.index);
            range.setEnd(walk.currentNode, part.index + part[0].length);
            const tops = [...range.getClientRects()].map((box) => Math.round(box.top));
            if (new Set(tops).size > 1) found.push(part[0]);
        }
    }
    return found;
}"""


@pytest.mark.parametrize("path", [
    "/mahadasha", "/kundli-without-birth-time", "/rashi-nakshatra",
])
def test_a_phone_breaks_no_date_in_two(open_home, path):  # noqa: F811
    page = open_home(PHONE)
    page.goto(page.url.rstrip("/") + path)
    with page.expect_navigation():
        page.evaluate(SEND, BIRTH | {"part": "day"})
    page.evaluate("document.querySelectorAll('details').forEach((one) => { one.open = true; })")
    assert page.locator("main table").count() > 0
    assert page.evaluate(IN_TWO) == []


def test_the_links_of_an_answer_stand_in_one_column(open_home):  # noqa: F811
    """On a phone two stood in one row and one in the next."""
    page = open_home(BIG_PHONE)
    page.goto(page.url.rstrip("/") + "/bhakoot-dosha?groom=ashwini-2&bride=ashwini-2")
    links = page.locator(".more").first.locator("a").evaluate_all(
        "links => links.map((link) => Math.round(link.getBoundingClientRect().left))")
    assert len(links) > 2 and len(set(links)) == 1


def test_the_form_stands_at_the_top_of_a_wide_screen(open_home):  # noqa: F811
    """In the middle of a long text beside it, its button was far below the
    first screen."""
    page = open_home(DESKTOP)
    start = page.url.rstrip("/")
    for path in (*ANSWERS, "/star-match", "/nadi-dosha", "/bhakoot-dosha",
                 "/numerology"):
        page.goto(start + path)
        form, first = page.evaluate(TOPS)
        assert form == first, path
        assert form < 120, path
