# SPDX-License-Identifier: AGPL-3.0-or-later
"""Look at the public site from outside, the way a visitor and a buyer do.

    python scripts/check_site.py https://your-site.in
    python scripts/check_site.py https://your-site.in --order

Run it on any computer after the site went online and after every change. It
needs only Python. It opens public pages, makes one free kundli of the made-up
person from the samples (the site deletes it after 30 days) and, with --order,
one order up to the Pay button. It never presses Pay.

Each line starts with "OK", "LOOK" (works, but could be better) or "FIX"
(costs you visitors or sales), and says what to do. The program ends with 1
if there is anything to fix.
"""

import argparse
import gzip
import http.cookiejar
import random
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

OK, LOOK, FIX = "OK", "LOOK", "FIX"
SECONDS = 30  # how long one page may take
SLOW = 2.0  # seconds; a visitor on a phone waits longer still
FEWEST_DAYS = 14  # the certificate renews itself long before that
PAGES_TO_TRY = 25  # of the sitemap, picked at random
# The made-up person of the sample reports, born in Lucknow (samples.py).
BIRTH = {
    "day": "20", "month": "4", "year": "2000", "hour": "3", "minute": "35",
    "ampm": "PM", "place": "1264733",
}
TOKEN_FIELD = re.compile(r'name="csrf_token" value="([^"]+)"')
SHARE_PICTURE = re.compile(r'property="og:image" content="([^"]+)"')
STYLE_SHEET = re.compile(r'href="(/static/style\.css[^"]*)"')
TEST_MODE = "test mode"
# Files that must never be public.
SECRET_FILES = ("/.env", "/.git/config", "/instance/orders.db", "/app.py")
POLICIES = ("/terms", "/privacy", "/refund-policy")
LOCAL = ("127.0.0.1", "localhost")


@dataclass
class Answer:
    status: int  # 0 if the site did not answer at all
    text: str
    headers: dict[str, str]
    address: str  # after all redirects
    seconds: float
    problem: str = ""


@dataclass
class Findings:
    lines: list[tuple[str, str]] = field(default_factory=list)

    def add(self, state: str, text: str) -> None:
        """Takes OK, LOOK or FIX and a sentence. Prints and keeps it."""
        self.lines.append((state, text))
        print(f"{state:<5}{text}", flush=True)

    def judge(self, good: bool, yes: str, no: str, state: str = FIX) -> bool:
        """Takes a result and a sentence for each case. Gives the result."""
        self.add(OK if good else state, yes if good else no)
        return good

    @property
    def to_fix(self) -> int:
        """Gives how many lines are FIX."""
        return sum(1 for state, _ in self.lines if state == FIX)


class Visitor:
    def __init__(self, site: str):
        """Takes the address of the site. Starts without cookies."""
        self.site = site
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

    def open(self, path: str, form: dict | None = None) -> Answer:
        """Takes a path or a full address and, to send a form, its fields.
        Gives the answer, also for an error page."""
        address = urllib.parse.urljoin(self.site, path)
        data = None
        if form is not None:
            data = urllib.parse.urlencode(form).encode()
        request = urllib.request.Request(address, data, {
            "User-Agent": "Mozilla/5.0 (site check; bot)",
            "Accept-Encoding": "gzip",
        })
        start = time.monotonic()
        try:
            try:
                response = self._opener.open(request, timeout=SECONDS)
            except urllib.error.HTTPError as error:
                response = error  # an error page is an answer too
            with response:
                body = response.read()
                headers = {name.lower(): value
                           for name, value in response.headers.items()}
                status, final = response.status, response.geturl()
        except (OSError, ValueError) as error:
            return Answer(0, "", {}, address, time.monotonic() - start,
                          str(getattr(error, "reason", error)))
        if headers.get("content-encoding") == "gzip":
            body = gzip.decompress(body)
        return Answer(status, body.decode("utf-8", "replace"), headers, final,
                      time.monotonic() - start)


def form_token(page: str) -> str:
    """Takes a page. Gives the token its forms need, or ""."""
    found = TOKEN_FIELD.search(page)
    return found[1] if found else ""


def is_local(site: str) -> bool:
    """Takes an address. Gives True for a copy on the own computer."""
    return urllib.parse.urlsplit(site).hostname in LOCAL


def days_left(host: str) -> int:
    """Takes a domain. Gives how many days its certificate is still good."""
    with socket.create_connection((host, 443), timeout=SECONDS) as plain:
        context = ssl.create_default_context()
        with context.wrap_socket(plain, server_hostname=host) as secure:
            ends = secure.getpeercert()["notAfter"]
    return int((ssl.cert_time_to_seconds(ends) - time.time()) // 86400)


# --- The checks --------------------------------------------------------------

def check_https(site: str, visitor: Visitor, found: Findings) -> None:
    """Looks at the certificate, the way from http and the www name."""
    host = urllib.parse.urlsplit(site).hostname
    try:
        days = days_left(host)
        found.judge(
            days >= FEWEST_DAYS, f"The certificate is good for {days} days.",
            f"The certificate ends in {days} days and did not renew itself. "
            "Look at: sudo journalctl -u caddy -n 50",
        )
    except OSError:
        found.add(LOOK, "The certificate could not be read from here.")
    plain = visitor.open(f"http://{host}/")
    found.judge(
        plain.address.startswith("https://"),
        "An http address leads to https.",
        "An http address does not lead to https. Caddy does this by itself; "
        "check that port 80 is open.",
    )
    if not host.startswith("www."):
        www = visitor.open(f"https://www.{host}/")
        found.judge(
            www.status == 200 and www.address.startswith(site),
            "The address with www leads here too.",
            f"www.{host} does not lead here. Add an A record for www at your "
            "domain company and run setup_server.py again.", LOOK,
        )


def check_first_page(visitor: Visitor, found: Findings) -> str:
    """Opens the first page. Gives its text, or "" if there is none."""
    page = visitor.open("/")
    if page.status != 200:
        found.add(FIX, "The first page does not open: "
                       f"{page.problem or page.status}.")
        return ""
    found.judge(
        page.seconds < SLOW, f"The first page opens in {page.seconds:.1f} s.",
        f"The first page took {page.seconds:.1f} s. Run this again; if it "
        "stays slow, see section 7 of DEPLOY.md.", LOOK,
    )
    found.judge(
        TEST_MODE not in page.text,
        "The site is not in test mode.",
        "The site is in test mode, so nobody can really pay.",
    )
    style = STYLE_SHEET.search(page.text)
    found.judge(
        bool(style) and visitor.open(style[1]).status == 200,
        "The style sheet arrives.",
        "The style sheet does not arrive, so the pages look bare.",
    )
    picture = SHARE_PICTURE.search(page.text)
    address = picture[1] if picture else ""
    found.judge(
        address.startswith(visitor.site)
        and visitor.open(address).status == 200,
        "The picture for WhatsApp and other apps arrives.",
        "The picture for WhatsApp leads elsewhere or is missing "
        f"({address or 'no address'}). Set SITE_URL to {visitor.site}.",
    )
    found.judge(
        "content-security-policy" in page.headers,
        "The safety headers are there.",
        "The safety headers are missing. Something in front of the site "
        "takes them away.",
    )
    return page.text


def check_contact(visitor: Visitor, found: Findings) -> None:
    """Looks if buyers can reach somebody."""
    page = visitor.open("/contact")
    found.judge(
        page.status == 200 and "No contact address has been set" not in
        page.text,
        "The contact page has an address.",
        "The contact page has no address. Set VAMA_CONTACT.",
    )
    found.judge(
        'id="seller"' in page.text,
        "The contact page says who sells here.",
        "The contact page does not say who sells here. The law asks for your "
        "legal name and address. Run setup_server.py --details.",
    )
    fair = visitor.open("/fair-selling")
    found.judge(
        'id="certificate"' in fair.text,
        "The yearly dark-pattern certificate is shown.",
        "The yearly dark-pattern certificate is not shown. From 1 January "
        "2027 the law asks for it: do the check in LAUNCH_LEGAL.md, then "
        "run setup_server.py --details.", LOOK,
    )
    missing = [path for path in POLICIES if visitor.open(path).status != 200]
    found.judge(
        not missing, "The terms, privacy and refund pages open.",
        f"These pages do not open: {', '.join(missing)}.",
    )


def check_search(visitor: Visitor, found: Findings) -> None:
    """Looks at what search engines read, and opens some of the pages."""
    robots = visitor.open("/robots.txt")
    wanted = f"Sitemap: {visitor.site}/sitemap.xml"
    found.judge(
        wanted in robots.text and "Disallow: /\n" not in f"{robots.text}\n",
        "Search engines may read the site and find the sitemap.",
        f"robots.txt does not say \"{wanted}\". Set SITE_URL to "
        f"{visitor.site}.",
    )
    sitemap = visitor.open("/sitemap.xml")
    addresses = re.findall(r"<loc>([^<]+)</loc>", sitemap.text)
    if not found.judge(
        bool(addresses), f"The sitemap lists {len(addresses)} pages.",
        "The sitemap is empty or does not open.",
    ):
        return
    wrong, slow = [], []
    for address in random.sample(
        addresses, min(PAGES_TO_TRY, len(addresses))
    ):
        # Opened here even if SITE_URL is wrong, which is named above.
        path = urllib.parse.urlsplit(address)
        page = visitor.open(path.path)
        if page.status != 200:
            wrong.append(f"{path.path} ({page.problem or page.status})")
        elif page.seconds > SLOW:
            slow.append(f"{path.path} ({page.seconds:.1f} s)")
    found.judge(
        not wrong, f"{min(PAGES_TO_TRY, len(addresses))} pages picked at "
        "random open.", f"These pages do not open: {', '.join(wrong)}.",
    )
    if slow:
        found.add(LOOK, f"These pages were slow: {', '.join(slow)}. The "
                        "first minutes after a start are slower.")


def check_private(visitor: Visitor, found: Findings) -> None:
    """Looks that nobody can read what is not public."""
    bad = [path for path in SECRET_FILES
           if visitor.open(path).status not in (403, 404)]
    found.judge(
        not bad, "Settings and orders cannot be downloaded.",
        f"Everybody can open {', '.join(bad)}. Take the site offline and "
        "make all keys new.",
    )
    owner = visitor.open("/owner/stats")
    found.judge(
        owner.status == 404, "The owner's page is closed without its key.",
        "The owner's page opens without its key.",
    )


def check_kundli(
    visitor: Visitor, first_page: str, found: Findings
) -> str:
    """Makes a free kundli like a visitor. Gives its page, or ""."""
    token = form_token(first_page)
    page = visitor.open("/kundli", BIRTH | {"csrf_token": token})
    if not found.judge(
        page.status == 200 and "/kundli/" in page.address,
        f"A free kundli is ready in {page.seconds:.1f} s.",
        "A free kundli cannot be made: "
        f"{page.problem or page.status}. Look at the log of the site.",
    ):
        return ""
    found.judge(
        "no-store" in page.headers.get("cache-control", ""),
        "A kundli page is not kept by servers on the way.",
        "A kundli page may be kept by servers on the way. Switch off "
        "\"cache everything\" at Cloudflare.",
    )
    return page.text


def check_sales(
    visitor: Visitor, kundli: str, with_order: bool, found: Findings
) -> None:
    """Looks if a report can be bought from the kundli page. With an order
    it goes on up to the Pay button."""
    form = re.search(
        r'<form method="post" action="/order">(.*?)</form>', kundli, re.S
    )
    if form is None:
        found.add(LOOK, "Nothing is on sale yet. When PayU has approved the "
                        "account, run setup_server.py --payments.")
        return
    found.add(OK, "The kundli page offers the reports.")
    if not with_order:
        found.add(LOOK, "Run this with --order to look at the order page.")
        return
    fields = dict(re.findall(r'name="(\w+)" value="([^"]*)"', form[1]))
    page = visitor.open("/order", fields)
    button = re.search(r"<button[^>]*>(Pay ₹[^<]+)</button>", page.text)
    found.judge(
        page.status == 200 and bool(button),
        f"The order page opens with the button \"{button and button[1]}\". "
        "Now buy one report yourself.",
        "The order page has no Pay button. Open a report on the site and "
        "look at what it says.",
    )


def check_site(site: str, with_order: bool = False) -> Findings:
    """Takes the address of a site. Prints and gives all findings."""
    site = site.rstrip("/")
    visitor, found = Visitor(site), Findings()
    if not is_local(site):
        check_https(site, visitor, found)
    first_page = check_first_page(visitor, found)
    if not first_page:
        return found
    check_contact(visitor, found)
    check_search(visitor, found)
    check_private(visitor, found)
    kundli = check_kundli(visitor, first_page, found)
    if kundli:
        check_sales(visitor, kundli, with_order, found)
    return found


def main(argv: list[str] | None = None) -> int:
    """Reads the address, looks at the site and gives 1 if there is
    something to fix."""
    parser = argparse.ArgumentParser(
        description="Look at the public site like a visitor and a buyer."
    )
    parser.add_argument("site", help="such as https://your-site.in")
    parser.add_argument(
        "--order", action="store_true",
        help="also make one order, up to the Pay button",
    )
    choice = parser.parse_args(argv)
    site = choice.site if "://" in choice.site else f"https://{choice.site}"
    if not site.startswith("https://") and not is_local(site):
        parser.error("The address of a public site starts with https://")
    found = check_site(site, choice.order)
    print()
    if found.to_fix:
        print(f"{found.to_fix} to fix.")
        return 1
    print("Nothing to fix.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
