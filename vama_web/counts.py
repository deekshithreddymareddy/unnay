"""Daily counts for the owner: how many visitors reach each step of buying.

Only numbers per day are kept, in the table "daily_counts" of the same SQLite
file as the orders: no birth details, no internet address, no visitor id and
no cookie. A row says, for example, "on 10 December 2026, 3 payments were
done for the Spouse Report through the referral code PRIYA".

The steps (EVENTS):
- home: the first page was opened (GET /). Known search robots are left out.
- kundli: a free kundli was made (the birth form was accepted).
- order: a new order was made, so its order page opened. Adding or removing
  the second report makes a new order too, but it is the same checkout and is
  not counted again.
- payment_started: a new payment was opened with the payment company.
- payment_done: an order was paid (once per order).

The steps of an order are counted per product (product_key) and per referral
code (referrals.py). The days are days in India.

Beside the steps stand the free pages (FREE_PAGES), so that the owner sees
which of them people look for and which of them bring orders:
- page: a free page was opened. Known search robots are left out.
- begun: somebody typed the first thing into a birth form (form.js tells it,
  once per opened page, and never what was typed). Beside "page" and "result"
  it shows whether people leave before the form or in the middle of it.
- result: a free check showed its answer.
- page_order: a new order was made with the button under that answer.
- mistake: a birth form came back because one part of it was wrong, with the
  part as the product (FORM_PARTS), never what was typed.

And where the visits come from (arrivals.py):
- arrival: a visit began on one of the public pages. Known search robots and
  Meta's own computers, which check the page of an ad, are left out.
"""

import logging
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address, ip_network
from pathlib import Path

from flask import Flask, current_app, g, request
from werkzeug.exceptions import MethodNotAllowed, NotFound
from werkzeug.routing import RequestRedirect

from .arrivals import is_arrival, source_of
from .database import open_database
from .referrals import current_ref, typed_ref

log = logging.getLogger(__name__)

INDIA = timezone(timedelta(hours=5, minutes=30), "IST")

HOME = "home"
KUNDLI = "kundli"
ORDER = "order"
PAYMENT_STARTED = "payment_started"
PAYMENT_DONE = "payment_done"
# In the order of the steps, with the words of the owner's page.
EVENTS = {
    HOME: "Home page visits",
    KUNDLI: "Kundlis made",
    ORDER: "Order pages opened",
    PAYMENT_STARTED: "Payments started",
    PAYMENT_DONE: "Payments done",
}
# The steps that belong to an order, and so to a product.
ORDER_EVENTS = (ORDER, PAYMENT_STARTED, PAYMENT_DONE)
# What is counted for a free page, with its name in the column "product".
PAGE = "page"
BEGUN = "begun"
RESULT = "result"
PAGE_ORDER = "page_order"
PAGE_EVENTS = (PAGE, BEGUN, RESULT, PAGE_ORDER)
# What is counted when a birth form comes back, with the part that was wrong in
# the column "product" and the words of the owner's page.
MISTAKE = "mistake"
OTHER_PART = "other"
FORM_PARTS = {
    "date": "date", "time": "time", "place": "place",
    "coordinates": "latitude and longitude", OTHER_PART: "something else",
}
# What is counted for a new visit, with its source in the column "product".
ARRIVAL = "arrival"


@dataclass(frozen=True)
class FreePage:
    """One kind of free page: the name in the table, the words of the owner's
    page, the endpoints that open it, the endpoint that gives its answer, or
    "", and whether a button to an order page stands under the answer."""
    name: str
    label: str
    opens: tuple[str, ...]
    answer: str = ""
    sells: bool = False


FREE_PAGES = (
    FreePage("guna-milan", "Guna Milan score", ("guna_milan",),
             "guna_milan_score", True),
    FreePage("love-match", "Love compatibility", ("love_match",),
             "love_match_answer", True),
    FreePage("papasamyam", "Papasamyam and Dasa Sandhi", ("papasamyam",)),
    FreePage("not-matching", "Kundli not matching?", ("not_matching",),
             "not_matching_answer", True),
    FreePage("score", "What does your score mean?", ("guna_meaning",)),
    FreePage("app-check", "Is your matching app right?", ("app_check",)),
    FreePage("names", "Match by name", ("name_match",)),
    FreePage("stars", "Star match and proposals",
             ("star_match", "star_partners", "compare_matches")),
    FreePage("rashi-match", "Rashi match", ("rashi_match", "rashi_pair")),
    FreePage("nadi-dosha", "Nadi and Bhakoot dosha checks",
             ("nadi_dosha", "bhakoot_dosha")),
    FreePage("marriage", "When will I get married?", ("marriage_age",),
             "marriage_age_answer", True),
    FreePage("future-spouse", "Future spouse", ("future_spouse",),
             "future_spouse_answer", True),
    FreePage("marriage-delay", "Why is my marriage delayed?",
             ("marriage_delay",), "marriage_delay_answer", True),
    FreePage("sade-sati-marriage", "Can I marry during Sade Sati?",
             ("sade_sati_marriage",), "sade_sati_marriage_answer", True),
    FreePage("upapada", "Upapada lagna", ("upapada",), "upapada_answer",
             True),
    FreePage("mangal-dosha", "Mangal dosha check", ("mangal_dosha",),
             "mangal_dosha_answer", True),
    FreePage("love", "Love or arranged marriage?", ("love_or_arranged",),
             "love_or_arranged_lean", True),
    FreePage("find-love", "When will I find love?", ("find_love",),
             "find_love_answer", True),
    FreePage("parents", "Will my parents agree?", ("parents_agree",),
             "parents_agree_answer", True),
    FreePage("money", "Money and Dhan Yoga", ("money_style",),
             "money_style_answer", True),
    FreePage("abroad", "Will I settle abroad?", ("life_abroad",),
             "life_abroad_answer", True),
    FreePage("raj-yoga", "Raj Yoga check", ("raj_yoga",),
             "raj_yoga_answer", True),
    FreePage("kaal-sarp", "Kaal Sarp check", ("kaal_sarp",),
             "kaal_sarp_answer", True),
    FreePage("pitra-dosh", "Pitra dosh check", ("pitra_dosh",),
             "pitra_dosh_answer", True),
    FreePage("job-or-business", "Job or business?", ("job_or_business",),
             "job_or_business_answer", True),
    FreePage("career", "Which career suits me?", ("which_career",),
             "which_career_answer", True),
    FreePage("job-time", "When will I get a job?", ("job_timing",),
             "job_timing_answer", True),
    FreePage("my-year", "Horoscope by date of birth", ("my_year",),
             "my_year_answer", True),
    FreePage("exam-time", "When should I sit my exam?", ("exam_timing",),
             "exam_timing_answer", True),
    FreePage("government-job", "Government job check", ("government_job",),
             "government_job_answer", True),
    FreePage("weddings", "Wedding dates",
             ("wedding_dates_start", "wedding_dates", "wedding_dates_two")),
    FreePage("biodata", "Marriage biodata",
             ("biodata", "biodata_from_kundli"), "biodata_file"),
    FreePage("muhurat", "Good dates", ("muhurat_index", "muhurat")),
    FreePage("kharmas", "Kharmas dates", ("kharmas",)),
    FreePage("chaturmas", "When weddings wait", ("chaturmas",)),
    FreePage("grahan", "Grahan dates", ("eclipses",)),
    FreePage("festivals", "Festival dates", ("festivals",)),
    FreePage("ekadashi", "Ekadashi dates", ("ekadashi",)),
    FreePage("pradosh", "Pradosh dates", ("pradosh",)),
    FreePage("sankashti", "Sankashti dates", ("sankashti",)),
    FreePage("purnima", "Purnima dates", ("purnima",)),
    FreePage("amavasya", "Amavasya dates", ("amavasya",)),
    FreePage("varshphal", "Varshphal", ("varshphal",), "varshphal_answer",
             True),
    FreePage("transits", "Planet transits", ("transits_start", "transits")),
    FreePage("rashifal", "Rashifal", ("rashifal_start", "rashifal")),
    FreePage("rashifal-today", "Aaj ka rashifal",
             ("rashifal_today", "rashifal_today_sign")),
    FreePage("birth-signs", "Rashi and nakshatra", ("birth_signs",),
             "birth_signs_answer", True),
    FreePage("no-time", "Kundli without birth time", ("no_birth_time",),
             "no_birth_time_answer"),
    FreePage("mahadasha", "Which mahadasha am I in?", ("mahadasha",),
             "mahadasha_answer", True),
    FreePage("name-rashi", "Rashi by name", ("name_rashi",)),
    FreePage("numbers", "Numerology", ("numerology",), "numerology_answer"),
    FreePage("baby", "Baby name letters", ("baby_letters",),
             "baby_letters_answer"),
    FreePage("sade-sati", "Sade Sati dates", ("sade_sati", "sade_sati_sign")),
    FreePage("panchang", "Panchang",
             ("panchang_start", "panchang_today", "panchang_day")),
    FreePage("tools", "All free tools", ("free_tool_list",)),
    FreePage("learn", "Learning pages", ("learn_index", "learn_page")),
    FreePage("samples", "Sample reports", ("sample_report",)),
)
PAGE_OF_ENDPOINT = {
    endpoint: page.name for page in FREE_PAGES for endpoint in page.opens
}
PAGE_OF_ANSWER = {page.answer: page.name for page in FREE_PAGES if page.answer}
# A product key of a gift starts with this, such as "gift:spouse".
GIFT_PREFIX = "gift:"
# Words in the browser name of search engines and link previews. The browser
# name is only looked at, never stored.
ROBOT_WORDS = (
    "bot", "crawl", "spider", "slurp", "preview", "fetch", "monitor",
    "facebookexternalhit", "headless", "python", "curl", "wget",
    "meta-external", "meta-webindexer",
    "site watch",  # our own scripts/watch_site.py, every ten minutes
)
# The computers of Meta (AS32934, from https://ipinfo.io/AS32934 and
# https://bgp.he.net/as32934 on 31 December 2026). They open the page of an ad
# again and again to check it, with the names of normal browsers. People who
# tap an ad come from the network of their phone company, never from these.
META_NETWORKS = tuple(ip_network(network) for network in (
    "31.13.24.0/21", "31.13.64.0/18", "45.64.40.0/22", "57.141.0.0/16",
    "57.144.0.0/14", "66.220.144.0/20", "69.63.176.0/20", "69.171.224.0/19",
    "74.119.76.0/22", "102.132.96.0/20", "103.4.96.0/22", "129.134.0.0/16",
    "157.240.0.0/16", "163.70.128.0/17", "173.252.64.0/18",
    "179.60.192.0/22", "185.60.216.0/22", "185.89.216.0/22",
    "2620:0:1c00::/40", "2a03:2880::/32",
))

SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_counts (
    day TEXT NOT NULL,  -- such as 2026-12-10, in India
    event TEXT NOT NULL,  -- one of EVENTS or PAGE_EVENTS, or ARRIVAL
    product TEXT NOT NULL DEFAULT '',  -- see product_key, FREE_PAGES and SOURCES
    ref_code TEXT NOT NULL DEFAULT '',  -- see referrals.py, or ''
    count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, event, product, ref_code)
);
"""


def india_day(moment: datetime) -> str:
    """Takes a time. Gives its day in India, such as "2026-12-10"."""
    return moment.astimezone(INDIA).date().isoformat()


def product_key(product: str, is_gift: bool) -> str:
    """Takes the product id of an order and whether it is a gift's own order.
    Gives the name it is counted under, such as "spouse" or "gift:spouse".
    """
    if is_gift:
        return GIFT_PREFIX + product
    return product


def is_robot(browser: str) -> bool:
    """Takes the browser name a request came with. Gives True for a search
    robot or a script."""
    browser = browser.lower()
    if not browser:
        return True
    return any(word in browser for word in ROBOT_WORDS)


def is_from_meta(address: str | None) -> bool:
    """Takes the internet address of a request. Gives True if it is one of
    Meta's own computers. The address is only looked at, never stored."""
    try:
        visitor = ip_address(address or "")
    except ValueError:
        return False
    # An IPv4 address can come written as an IPv6 one, such as ::ffff:1.2.3.4.
    visitor = getattr(visitor, "ipv4_mapped", None) or visitor
    return any(visitor in network for network in META_NETWORKS
               if network.version == visitor.version)


@dataclass(frozen=True)
class CountRow:
    """One row of the daily counts."""
    day: str
    event: str
    product: str
    ref_code: str
    count: int


class CountStore:
    def __init__(self, path: Path | str):
        """Takes the database file path. Creates the table if needed."""
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open_database(self._path) as db:
            db.executescript(SCHEMA)

    def add(self, event: str, now: datetime, product: str = "",
            ref_code: str = "") -> None:
        """Takes a step, the time, and the product or free page and the
        referral code if any. Adds one to its count of that day."""
        if event not in (*EVENTS, *PAGE_EVENTS, MISTAKE, ARRIVAL):
            raise ValueError(f"Unknown event {event!r}")
        with open_database(self._path) as db:
            db.execute(
                "INSERT INTO daily_counts"
                " (day, event, product, ref_code, count)"
                " VALUES (?, ?, ?, ?, 1)"
                " ON CONFLICT (day, event, product, ref_code)"
                " DO UPDATE SET count = count + 1",
                (india_day(now), event, product, ref_code),
            )

    def since(self, first_day: str) -> list[CountRow]:
        """Takes a day such as "2026-11-11". Gives every row from that day
        on, the newest day first."""
        with open_database(self._path) as db:
            rows = db.execute(
                "SELECT day, event, product, ref_code, count"
                " FROM daily_counts WHERE day >= ?"
                " ORDER BY day DESC, event, product, ref_code",
                (first_day,),
            ).fetchall()
        return [CountRow(**dict(row)) for row in rows]


def count(event: str, product: str = "", ref_code: str = "") -> None:
    """Inside a request: adds one to a step of today. Never stops the page.

    Without a referral code, the visitor's own one is taken (referrals.py).
    """
    store: CountStore | None = current_app.extensions.get("counts")
    if store is None:
        return
    try:
        store.add(event, current_app.config["NOW"](), product,
                  ref_code or current_ref())
    except sqlite3.Error:
        # The visitor's page matters more than one count.
        log.exception("Could not count %s", event)


def note_mistakes(errors: Mapping[str, str]) -> None:
    """Inside a request: takes the errors of a birth form that is shown
    again. Its parts are counted once the page is ready (count_steps)."""
    g.wrong_parts = {
        part if part in FORM_PARTS else OTHER_PART for part in errors
    }


def add_counts(app: Flask, store: CountStore) -> None:
    """Takes the app and the counts. Counts visits of the first page and of
    the free pages, their answers, and kundlis made. The steps of orders are
    counted where they happen (shop.py, tool_orders.py, offers_page.py,
    gifts_page.py, packs_page.py)."""
    app.extensions["counts"] = store

    @app.post("/form-begun")
    def form_begun():
        """Takes the path of a page with a birth form. Counts that somebody
        began to fill it in. The answer is empty, for form.js needs none."""
        try:
            endpoint, _ = app.url_map.bind("").match(
                request.form.get("path", ""), method="GET")
        except (NotFound, MethodNotAllowed, RequestRedirect):
            return "", 204
        is_known = endpoint == "home" or endpoint in PAGE_OF_ENDPOINT
        if (is_known and not is_robot(request.headers.get("User-Agent", ""))
                and not is_from_meta(request.remote_addr)):
            count(BEGUN, PAGE_OF_ENDPOINT.get(endpoint, HOME))
        return "", 204

    @app.after_request
    def count_steps(response):
        """Counts a new visit, an opened page, a free answer or a kundli
        that was made."""
        endpoint = request.endpoint
        if (response.status_code == 400 and not is_from_meta(
                request.remote_addr)
                and not is_robot(request.headers.get("User-Agent", ""))):
            for part in sorted(g.get("wrong_parts", ())):
                count(MISTAKE, part)
        if endpoint == "save_kundli":
            # The birth form goes on to the new kundli only if it was right.
            if response.status_code == 303:
                count(KUNDLI)
        elif response.status_code != 200:
            return response
        elif endpoint in PAGE_OF_ANSWER and request.method == "POST":
            # A form with mistakes comes back with another status.
            count(RESULT, PAGE_OF_ANSWER[endpoint])
        elif request.method == "GET" and response.mimetype == "text/html":
            if (is_robot(request.headers.get("User-Agent", ""))
                    or is_from_meta(request.remote_addr)):
                return response
            if is_arrival(request, brings_code=bool(typed_ref())):
                count(ARRIVAL, source_of(request.headers, request.args))
            if endpoint == "home":
                count(HOME)
            elif endpoint in PAGE_OF_ENDPOINT:
                count(PAGE, PAGE_OF_ENDPOINT[endpoint])
        return response
