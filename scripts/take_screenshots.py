r"""Takes pictures of every page of the site in a real browser (Edge).

    .venv\Scripts\python scripts/take_screenshots.py
    .venv\Scripts\python scripts/take_screenshots.py another_folder

The pictures go to screenshots/ or to the folder you name. All of them
show a made-up person. The script runs its own copy of the site with its own
empty database and test payments, so real orders are never touched. It stops
with an error if a page is wider than the screen or if the browser reports a
problem.
"""

import logging
import sys
import threading
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from vama.reports import EVERY_REPORT  # noqa: E402
from vama.reports.base import create_report  # noqa: E402
from vama.writer import SampleWriter  # noqa: E402
from vama_web import create_app, shop  # noqa: E402
from vama_web.bundle import BUNDLE_ID  # noqa: E402

DEFAULT_FOLDER = PROJECT / "screenshots"
WIDTHS = (360, 1440)

INFO_PAGES = (
    "method", "about", "privacy", "terms", "refund-policy", "contact",
    "find-report",
)

# A made-up person.
BIRTH = {
    "day": "14", "year": "1996", "hour": "10", "minute": "20",
    "place_text": "Nagpur",
}
BIRTH_MONTH = "2"
NAME = "Asha"


# While this is cleared, the site waits before it writes a report. Without it,
# nobody could take a picture of the waiting page.
go_on = threading.Event()
go_on.set()


def create_report_later(*arguments, **named):
    """Takes what create_report takes. Waits for go_on, gives the report."""
    go_on.wait(60)
    return create_report(*arguments, **named)


def start_site(database: Path, limits: dict):
    """Takes a new database and the limits. Gives the running server."""
    app = create_app({
        "ENV_NAME": "development", "ORDERS_DB": database,
        "PAYMENT_MODE": "test", "WRITER": SampleWriter(), "MAILER": None,
        "RATE_LIMITS": limits,
    })
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class Visit:
    """One walk through the site at one width."""

    def __init__(self, page, address: str, width: int, folder: Path):
        """Takes the browser page, the site's address and the folder."""
        self.page = page
        self.address = address
        self.width = width
        self.folder = folder

    def save(self, name: str, part: str = "") -> None:
        """Saves the whole page, or one part of it, as name-width.png."""
        page = self.page
        page.evaluate("document.fonts.ready.then(() => true)")
        extra = page.evaluate(
            "document.documentElement.scrollWidth - innerWidth"
        )
        if extra > 0:
            raise SystemExit(
                f"{name} is {extra} pixels too wide at {self.width}"
            )
        path = self.folder / f"{name}-{self.width}.png"
        if part:
            page.locator(part).screenshot(path=path)
        else:
            page.screenshot(path=path, full_page=True)
        print(path.name)

    def save_print(self, name: str) -> None:
        """Saves the page once as it is printed, as wide as A4 paper."""
        if self.width != WIDTHS[-1]:
            return
        size = self.page.viewport_size
        self.page.set_viewport_size({"width": 794, "height": 1123})
        self.page.emulate_media(media="print")
        self.save(name)
        self.page.emulate_media(media="screen")
        self.page.set_viewport_size(size)

    def make_kundli(self) -> None:
        """Starts on the first page. Fills in the form, opens the kundli."""
        for field, value in BIRTH.items():
            self.page.fill(f"[name={field}]", value)
        self.page.select_option("[name=month]", BIRTH_MONTH)
        self.page.click("label[for=am]")
        with self.page.expect_navigation():
            self.page.click(".birth button[type=submit]")

    def public_pages(self) -> None:
        """Saves the pages that everybody can open."""
        self.page.goto(self.address)
        self.save("home")
        with self.page.expect_navigation():
            self.page.evaluate("document.querySelector('.birth').submit()")
        self.save("home-with-errors")
        for path in INFO_PAGES:
            self.page.goto(f"{self.address}/{path}")
            self.save(path)
        for kind in EVERY_REPORT:
            self.page.goto(f"{self.address}/sample-report/{kind.id}")
            self.save(f"sample-{kind.id}")
        self.page.goto(f"{self.address}/no-such-page")
        self.save("error-404")

    def kundli_pages(self) -> str:
        """Saves the free kundli. Gives its address."""
        self.page.goto(self.address)
        self.make_kundli()
        kundli = self.page.url
        self.save("kundli-north")
        self.page.click("label[for=style-south]")
        self.save("kundli-south")
        self.save_print("kundli-print")
        return kundli

    def buy(self, kundli: str, product: str) -> None:
        """Takes the kundli's address and a product. Buys and saves it."""
        page = self.page
        page.goto(kundli)
        page.click(f"#report-{product} .get")
        page.fill("#name", NAME)
        self.save(f"order-{product}")
        page.click("#pay button.wide")
        if product == "career":
            # The payment fails first and is then tried again.
            self.save("test-payment")
            page.click("text=Payment fails")
            self.save("payment-failed")
            page.click(".state-bad button")
        go_on.clear()
        page.click("text=Payment succeeds")
        if product in ("career", BUNDLE_ID):
            page.wait_for_selector(".writing-sky", timeout=20000)
            self.save(f"writing-{product}")
        go_on.set()
        page.wait_for_selector(".state-good a.button", timeout=60000)
        self.save(f"report-{product}")
        if product == "career":
            self.save_print("report-print")

    def without_scripts(self) -> None:
        """Buys one report in a browser without JavaScript."""
        self.page.goto(self.address)
        self.make_kundli()
        self.save("no-javascript-kundli")
        self.page.click("#report-spouse .get")
        self.page.click("#pay button.wide")
        self.page.click("text=Payment succeeds")
        self.save("no-javascript-paid")
        self.page.click("text=Write my report")
        self.page.wait_for_selector("article.report", timeout=20000)
        self.save("no-javascript-report")


def open_page(browser, width: int, problems: list, scripts: bool = True):
    """Takes the browser and a width. Gives a new, empty page."""
    context = browser.new_context(
        viewport={"width": width, "height": 800}, reduced_motion="reduce",
        java_script_enabled=scripts,
    )
    page = context.new_page()
    page.on("pageerror", lambda error: problems.append(str(error)))

    def note(message):
        """Keeps what the browser reports, except pages we expect to fail."""
        if "the server responded with a status of 4" not in message.text:
            problems.append(message.text)

    page.on("console", note)
    return page


def main() -> None:
    """Takes all pictures."""
    folder = DEFAULT_FOLDER
    if len(sys.argv) > 1:
        folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True)
    (PROJECT / "instance").mkdir(exist_ok=True)
    shop.create_report = create_report_later
    databases = []
    servers = []
    # The second site lets nobody make a kundli, for the picture of that page.
    for limits in ({}, {"save_kundli": 0}):
        database = PROJECT / "instance" / f"test-{uuid.uuid4().hex}.db"
        databases.append(database)
        servers.append(start_site(database, limits))
    address = f"http://127.0.0.1:{servers[0].server_port}"
    closed_address = f"http://127.0.0.1:{servers[1].server_port}"

    problems = []
    products = [kind.id for kind in EVERY_REPORT] + [BUNDLE_ID]
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge")
            for width in WIDTHS:
                page = open_page(browser, width, problems)
                visit = Visit(page, address, width, folder)
                visit.public_pages()
                kundli = visit.kundli_pages()
                for product in products:
                    visit.buy(kundli, product)
                page.goto(closed_address)
                visit.make_kundli()
                visit.save("error-too-many")
                page.context.close()

            page = open_page(browser, 360, problems, scripts=False)
            Visit(page, address, 360, folder).without_scripts()
            browser.close()
    finally:
        go_on.set()
        for server in servers:
            server.shutdown()
        for database in databases:
            database.unlink(missing_ok=True)
    if problems:
        raise SystemExit(f"The browser reported: {problems}")


if __name__ == "__main__":
    main()
