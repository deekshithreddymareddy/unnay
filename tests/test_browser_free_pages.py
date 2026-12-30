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
