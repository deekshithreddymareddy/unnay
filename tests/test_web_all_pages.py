"""Checks on every kind of page: AI claims, links, repeated text, wording."""

import re
import sqlite3
from collections import Counter
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

import pytest
from book_checks import EXACT_SENTENCES
from test_web_shop import Shop

from vama.brand import SITE_NAME
from vama.price_offers import OFFERS
from vama.reports import EVERY_REPORT
from vama.writer import SampleWriter
from vama_web.bundle import BUNDLE_ID, least_percent_off
from vama_web.payments import TestPayments
from vama_web.rate_limit import WINDOW
from vama_web.settings import SOURCE_PLACEHOLDER

TEMPLATES = Path(__file__).resolve().parent.parent / "vama_web" / "templates"
# The owner's key, so the crawl also reads /owner/stats (owner_page.py).
OWNER_KEY = "5c0e8d2f9a7b4c3e1d6f8a9b0c7e2d4f1a3b"

PUBLIC_PAGES = (
    "/", "/sample-report",
    # "/sample-report" itself shows the Marriage Timing Report.
    *[f"/sample-report/{kind.id}" for kind in EVERY_REPORT
      if kind.id != "spouse"],
    "/method", "/about", "/privacy", "/terms", "/refund-policy", "/contact",
    "/guna-milan", "/love-or-arranged",
    "/star-match", "/star-match?groom=rohini-2&bride=hasta-1",
    "/compare-matches",
    "/compare-matches?side=bride&own=rohini-2&p1=hasta-1&p2=magha-3",
    "/wedding-dates", "/wedding-dates/2027/hyderabad",
    "/wedding-dates/for-two",
    "/wedding-dates/for-two?one=rohini-2&two=hasta-1&city=pune",
    "/panchang", "/panchang/hyderabad?star=rohini-2",
    "/panchang/chennai/2027-01-14",
    "/rashi-nakshatra", "/job-or-business", "/which-career",
    "/raj-yoga", "/kaal-sarp", "/money-style", "/life-abroad",
    "/numerology", "/free-tools", "/love-compatibility", "/reviews",
    "/grahan", "/grahan?city=chennai",
    "/ekadashi", "/pradosh", "/sankashti?city=kolkata",
    "/purnima?city=pune", "/amavasya", "/festivals",
    "/gochar", "/gochar/2026", "/gochar/2027",
    "/when-will-i-marry", "/future-spouse", "/mangal-dosha", "/varshphal",
    "/marriage-delay", "/government-job", "/mahadasha", "/upapada-lagna",
    "/when-will-i-get-a-job", "/exam-timing", "/pitra-dosh",
    "/horoscope-by-date-of-birth", "/when-will-i-find-love",
    "/will-my-parents-agree", "/kundli-without-birth-time",
    "/marriage-in-sade-sati", "/rashifal/today", "/rashifal/today/karka",
    "/rashi-match", "/rashi-match/mesha-vrishabha",
    "/star-match/rohini", "/star-match/uttara-phalguni",
    "/nadi-dosha", "/nadi-dosha?groom=krittika-1&bride=krittika-2",
    "/bhakoot-dosha", "/bhakoot-dosha?groom=bharani-1&bride=hasta-1",
    "/guna-milan/meaning", "/guna-milan/meaning?score=25",
    "/guna-milan/check-your-app", "/papasamyam",
    "/kundli-not-matching",
    "/guna-milan/by-name", "/guna-milan/by-name?groom=ra&bride=pa",
    "/guna-milan/by-name?change=1", "/rashi-by-name",
    "/rashi-by-name?sound=pa", "/rashi-by-name?change=1",
    "/baby-name-letters", "/muhurat/naming-ceremony/2027/delhi",
    "/sade-sati", "/sade-sati/mesha", "/sade-sati/vrishabha",
    "/muhurat", "/muhurat/griha-pravesh/2027/delhi",
    "/kharmas", "/kharmas?city=chennai",
    "/chaturmas", "/chaturmas?city=chennai",
    "/muhurat/vehicle-purchase/2026/chennai",
    "/muhurat/job-joining/2027/delhi",
    "/rashifal", "/rashifal/2027/mesha", "/rashifal/2026/meena",
    "/find-report", "/biodata",
)


def offer_pages(shop) -> list[str]:
    """Takes a shop. Gives the pages of the offers (see offers.py).

    Other birth details, because the whole set is already bought for the first.
    Later, because the orders before used up the limit of new orders.
    """
    shop.now += WINDOW
    token = shop.kundli(year="1990").rsplit("/", 1)[1]
    # An unpaid order from before the price went down offers today's price.
    dearer = shop.client.post(
        "/order", data={"kundli": token, "report": "wealth"}
    ).location
    with sqlite3.connect(shop.database) as db:
        db.execute("UPDATE orders SET amount = 69900 WHERE token = ?",
                   (dearer.rsplit("/", 1)[1],))
    db.close()
    pair = shop.client.post(
        f"{shop.order('career')}/second", data={"second": "yogas"}
    ).location.split("#")[0]
    single = shop.client.post(
        "/order", data={"kundli": token, "report": "career"}
    ).location
    shop.client.post(shop.start(single), data={"result": "paid"})
    shop.page(single)
    shop.client.post(f"{single}/report")
    upgrade = shop.client.post(f"{single}/upgrade").location.split("#")[0]
    return [dearer, pair, single, upgrade]


def gift_pages(shop) -> list[str]:
    """Takes a shop. Gives the pages of gifts (see gifts.py): choosing one,
    the giver's page before paying, after paying and after the gift was
    opened, the receiver's page to open it and the receiver's order.

    The pages are read at the end, so the gift that is opened here and the
    one that is not are two different gifts.
    """
    pages = ["/gift"]
    pages.append(
        shop.client.post("/gift/order", data={"report": "milan"}).location
    )
    codes = []
    for report in ("bundle", "spouse"):
        paid = shop.client.post("/gift/order", data={"report": report})
        paid = paid.location
        checkout = shop.client.post(f"{paid}/pay").location
        shop.client.post(checkout, data={"result": "paid"})
        # The giver's page sees the payment.
        shop.page(paid)
        pages.append(paid)
        codes.append(shop.saved(paid).gift_code)
    opened = shop.client.post(f"/gift/{codes[0]}", data={
        "day": "23", "month": "9", "year": "1991", "hour": "7",
        "minute": "15", "ampm": "AM", "place": "1259229", "adult": "yes",
    }).location
    pages += [opened, f"/gift/{codes[1]}"]
    return pages


def pack_pages(shop) -> list[str]:
    """Takes a shop. Gives the pages of packs (see packs.py): /packs, a
    pack's page before paying and after a credit was used, and the order
    the credit paid, written.

    Later, because the orders before used up the limit of new orders.
    """
    shop.now += WINDOW
    unpaid = shop.client.post(
        "/packs/order", data={"pack": "bureau50", "accept": "yes"}
    ).location
    paid = shop.client.post(
        "/packs/order", data={"pack": "pack25", "accept": "yes"}
    ).location
    checkout = shop.client.post(f"{paid}/pay").location
    shop.client.post(checkout, data={"result": "paid"})
    shop.page(paid)
    made = shop.client.post(f"{shop.order('career')}/pack", data={
        "code": shop.saved(paid).pack_code, "permission": "yes",
        "name": "Asha",
    }).location
    shop.client.post(f"{made}/report")
    return ["/packs", unpaid, paid, made]


def make_pages(shop) -> dict[str, str]:
    """Takes a shop. Gives {address: page} for every kind of page it has."""
    addresses = list(PUBLIC_PAGES)
    kundli = shop.kundli()
    addresses += [kundli, f"{kundli}?style=south"]
    unpaid = shop.order()
    addresses += [unpaid, shop.start(unpaid)]
    addresses.append(shop.paid_order())  # paid, not written yet
    for kind in EVERY_REPORT:
        order = shop.order(kind.id)
        if kind.needs:
            addresses.append(order)
            addresses.append(f"{order}/details/{kind.needs}")
    # The same reports as alone, and the pages that only a bundle has.
    addresses.append(shop.order(BUNDLE_ID))
    waiting = shop.paid_order(BUNDLE_ID)
    shop.client.post(f"{waiting}/report")
    addresses.append(waiting)
    finished = shop.paid_order(BUNDLE_ID)
    shop.answer(finished)
    shop.client.post(f"{finished}/report")
    addresses.append(finished)
    for kind in EVERY_REPORT:
        addresses.append(f"{finished}/read/{kind.id}")
    single = shop.paid_order("milan")
    shop.client.post(f"{single}/report")
    addresses.append(single)
    addresses += offer_pages(shop)
    addresses += gift_pages(shop)
    addresses += pack_pages(shop)
    if shop.app.config["OWNER_KEY"]:
        addresses.append(f"/owner/stats?key={shop.app.config['OWNER_KEY']}")
        addresses.append(f"/owner/orders?key={shop.app.config['OWNER_KEY']}")
    addresses.append("/nothing-here")

    pages = {}
    for address in addresses:
        pages[address] = shop.page(address)
    return pages


@pytest.fixture
def pages(database, monkeypatch):
    """Every kind of page, on a site without an AI service."""
    monkeypatch.setenv("VAMA_OWNER_KEY", OWNER_KEY)
    return make_pages(Shop(database, TestPayments(), SampleWriter()))


class TextReader(HTMLParser):
    """Collects the text blocks of a page. Scripts and drawings are left out.

    The notes under drawings are figcaptions, so a sentence repeated in them
    is found too.
    """

    BLOCKS = {
        "p", "li", "h1", "h2", "h3", "td", "th", "dt", "dd", "summary",
        "figcaption",
    }
    SKIP = {"script", "style", "svg"}

    def __init__(self):
        super().__init__()
        self.blocks = [""]
        self.skipping = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skipping += 1
        if tag in self.BLOCKS:
            self.blocks.append("")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skipping -= 1
        if tag in self.BLOCKS:
            self.blocks.append("")

    def handle_data(self, data):
        if not self.skipping:
            self.blocks[-1] += data


def sentences_of(page: str) -> list[str]:
    """Takes a page. Gives the sentences a visitor can read in it."""
    reader = TextReader()
    reader.feed(page)
    sentences = []
    for block in reader.blocks:
        text = " ".join(block.split())
        for sentence in re.split(r"(?<=[.!?]) +", text):
            if sentence:
                sentences.append(sentence)
    return sentences


# What may be said about AI while no AI service is connected.
HONEST = re.compile(
    r"No AI |nothing is sent to (?:an )?AI|What is sent to an AI service"
    r"|Does AI write the reports\?|every report will say which parts AI"
    r"|[Nn]ever sent to an AI service"
    r"|Nothing about [^.]* is sent to an AI service"
)


def test_no_page_claims_ai_wrote_something(pages):
    """The brand name is the only other place for "AI"."""
    for address, page in pages.items():
        descriptions = re.findall(r'content="([^"]*)"', page)
        for sentence in sentences_of(page) + descriptions:
            text = unescape(sentence).replace(SITE_NAME, "")
            if re.search(r"\bAI\b|artificial intelligence|Claude", text):
                assert HONEST.search(text), (address, sentence)


def test_links_to_a_place_on_a_page_have_a_target(pages):
    checked = 0
    for address, page in pages.items():
        targets = set(re.findall(r'\bid="([^"]+)"', page))
        for link in re.findall(r'(?:href|src|action)="([^"]*)"', page):
            link = unescape(link)
            if link.startswith("#"):
                assert link[1:] in targets, (address, link)
                checked += 1
            elif link.startswith("/") and "#" in link:
                path, name = link.split("#")
                if path in pages:
                    assert f'id="{name}"' in pages[path], (address, link)
                    checked += 1
    assert checked > 40


def test_every_link_and_file_opens(database, monkeypatch):
    monkeypatch.setenv("VAMA_OWNER_KEY", OWNER_KEY)
    shop = Shop(database, TestPayments(), SampleWriter())
    opened = 0
    seen = set()
    for address, page in make_pages(shop).items():
        for link in re.findall(r'(?:href|src)="(/[^"]*)"', page):
            path = unescape(link).split("#")[0]
            if path in seen:
                continue
            seen.add(path)
            response = shop.client.get(path)
            if response.status_code == 429:
                # The download limit counts this crawl too (a bundle page
                # links an A4 and a phone PDF for each of 13 reports). After
                # the limit's window the same file must open.
                response.close()
                shop.now += WINDOW
                response = shop.client.get(path)
            assert response.status_code == 200, (address, path)
            response.close()
            opened += 1
    assert opened > 20


def test_no_text_is_repeated_on_a_page(pages):
    """A sentence over 30 characters comes at most twice on one page.

    Names and dates may come more often, for example in a drawing, a heading
    and a table. tests/test_books.py also checks the fact lines of reports.
    """
    for address, page in pages.items():
        for sentence, times in Counter(sentences_of(page)).items():
            # The owner asked for these word for word, near the top and at
            # the end, and the method note at the top may hold one as well.
            if any(sentence in exact for exact in EXACT_SENTENCES):
                continue
            if len(sentence) > 30 and sentence[-1] in ".!?":
                assert times <= 2, (address, times, sentence)


# Promises, and words that are meant to frighten.
PROMISE_OR_FEAR = re.compile(
    r"\b(guarantee\w*|definitely|surely|100% accurate|never wrong|destined|"
    r"fated|you will (?:get|meet|marry|become|earn|find|lose|fail)|danger\w*|"
    r"beware|disaster|ruin\w*|curse\w*|suffer\w*|death|accident\w*|evil)\b",
    re.I,
)


def test_no_page_promises_or_frightens(pages):
    for address, page in pages.items():
        descriptions = re.findall(r'content="([^"]*)"', page)
        for sentence in sentences_of(page) + descriptions:
            found = PROMISE_OR_FEAR.search(sentence)
            assert not found, (address, sentence)


# --- The source code (AGPL, section 13) ------------------------------------

def source_links(page: str) -> list[str]:
    """Takes a page. Gives the addresses of the "Source code" links in it."""
    footer = page.split("<footer")[1]
    return re.findall(r'<a href="([^"]+)"[^>]*>Source code</a>', footer)


def test_every_page_links_to_the_source_code(pages):
    for address, page in pages.items():
        assert source_links(page) == [SOURCE_PLACEHOLDER], address


def test_the_link_follows_the_setting(monkeypatch, database):
    monkeypatch.setenv("SOURCE_URL", "https://example.org/my-code")
    shop = Shop(database, TestPayments(), SampleWriter())
    for address, page in make_pages(shop).items():
        assert source_links(page) == ["https://example.org/my-code"], address


def test_error_pages_have_the_link_too(database):
    shop = Shop(database, TestPayments(), SampleWriter())
    answers = {
        404: shop.client.get("/nothing-here"),
        405: shop.client.get("/places"),
        413: shop.client.post("/kundli", data={"name": "a" * 300_000}),
    }
    for code, answer in answers.items():
        assert answer.status_code == code
        assert source_links(answer.text) == [SOURCE_PLACEHOLDER], code


def test_every_template_of_a_page_uses_the_common_frame():
    """The frame has the footer. Files with _ are parts of a page."""
    checked = 0
    for path in TEMPLATES.glob("*.html"):
        if path.name.startswith("_") or path.name == "base.html":
            continue
        text = path.read_text("utf-8")
        assert '{% extends "base.html" %}' in text, path.name
        assert "block footer" not in text, path.name
        checked += 1
    assert checked > 12


def test_open_source_is_only_claimed_once_it_is_true(monkeypatch, database):
    home = Shop(database, TestPayments(), SampleWriter()).page("/")
    assert "Soon open source" in home
    monkeypatch.setenv("SOURCE_URL", "https://example.org/my-code")
    home = Shop(database, TestPayments(), SampleWriter()).page("/")
    assert "Soon open source" not in home
    assert "Open source" in home


def test_every_page_can_pause_its_animation(pages):
    """The stars twinkle on every page, so every page has one Pause switch,
    and the script that keeps the choice from page to page."""
    for address, page in pages.items():
        assert page.count('id="still"') == 1, address
        assert page.count("motion.js") == 1, address


TYPED_BIRTH_FIELDS = {"day", "year", "hour", "minute"}
A_FIELD = re.compile(r"<input\b[^>]*>")


def test_no_birth_field_offers_what_was_typed_before(pages):
    """A browser keeps what was typed into a field and offers it to the next
    person at the same computer or phone. Birth details are private, and
    many people type their family's here, so the typed fields of a birth
    tell the browser not to do that."""
    checked = set()
    for address, page in pages.items():
        for field in A_FIELD.findall(page):
            name = re.search(r'\bname="([^"]*)"', field)
            if name is None or name.group(1) not in TYPED_BIRTH_FIELDS:
                continue
            if re.search(r'\btype="(hidden|date)"', field):
                # A chosen calendar day, not a typed birth.
                continue
            assert 'autocomplete="off"' in field, (address, field)
            checked.add(name.group(1))
        assert "bday-" not in page, address
    assert checked == TYPED_BIRTH_FIELDS


# --- Dark patterns (Guidelines of 2023; LAUNCH_LEGAL.md has the yearly check)

# Words that hurry a buyer or shame one who says no.
PRESSURE = re.compile(
    r"\bhurry up\b|\bonly \d+ (?:left|remain)|last chance|limited (?:time|offer)"
    r"|(?:offer|price|sale) ends|ends (?:today|tonight|soon)|\bact now"
    r"|\bbook now|\bbuy now|don.t miss|miss(?:ing)? out|selling fast|in demand"
    r"|people are (?:viewing|looking)|no thanks|i don.t (?:want|care)"
    r"|% off\b|\bwas ₹|instead of ₹|\bworth ₹",
    re.I,
)
# The one discount that is named: that of today's price offer. It is worked out
# from real prices, and tests/test_price_offers.py checks that it is true.
TODAYS_OFFER = f"New Year offer: at least {least_percent_off(OFFERS[0])}% off"
# Which parts a buyer's own PDF for the family has. It is no agreement.
TICKED_ON_PURPOSE = {"show"}
# The receiver of a gift has nothing to pay any more.
NOTHING_TO_PAY = re.compile(r"/gift/GIFT-")


def test_no_page_has_a_dark_pattern(pages):
    """What a reader of the pages can find. "How we sell" promises it."""
    samples = 0
    for address, page in pages.items():
        for sentence in sentences_of(page):
            said = unescape(sentence).replace(TODAYS_OFFER, "")
            assert not PRESSURE.search(said), (address, sentence)
        for box in re.findall(r"<input[^>]*type=\"checkbox\"[^>]*>", page):
            if re.search(r"\schecked\b", box):
                name = re.search(r'name="([^"]*)"', box)[1]
                assert name in TICKED_ON_PURPOSE, (address, box)
        assert not re.search(r"<(?:dialog|iframe|video|audio)\b", page)
        if "<main" not in page or NOTHING_TO_PAY.match(address):
            continue
        main = page.split("<main")[1].split("</main>")[0]
        if 'href="/sample-report' in main:
            samples += 1
            words = " ".join(sentences_of(f"<main{main}"))
            assert re.search(r"\b[Pp]aid\b|₹", words), (
                address, "names a paid report without saying so")
    assert samples > 40


def test_no_script_interrupts_a_visitor():
    """No pop-ups, no notifications, nothing that holds a visitor back."""
    scripts = list((TEMPLATES.parent / "static").glob("*.js"))
    assert len(scripts) > 10
    for script in scripts:
        text = script.read_text(encoding="utf-8")
        assert not re.search(
            r"\b(?:alert|confirm|prompt)\(|Notification\b|beforeunload"
            r"|showModal|window\.open", text), script.name
