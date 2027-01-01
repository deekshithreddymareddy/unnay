"""A simple limit on how often one internet address may use some pages.

The counts are kept in memory, so they start again when the site restarts. If
the site runs as several processes, each one counts for itself.
"""

import ipaddress
import threading
from datetime import datetime, timedelta

from flask import Flask, render_template, request

WINDOW = timedelta(minutes=10)

# How often one address may use a page in that time. The names are those of the
# functions behind the pages. The numbers are generous because many phones on
# one mobile network can share a single address.
# In India thousands of people on mobile internet can share one address, so
# the limits of ordinary forms and files are far above one person's need. They
# only stop programs. Forms where a secret could be guessed keep a low limit.
DEFAULT_LIMITS = {
    "save_kundli": 150,
    "new_order": 150,
    # A free tool leads straight to an order (tool_orders.py).
    "order_from_tool": 150,
    # The offers make new orders too (offers_page.py).
    "add_second": 150,
    "remove_second": 150,
    "order_at_price_today": 150,
    "upgrade": 150,
    # Gifts (gifts_page.py): buying one makes an order, and a gift code
    # must not be found by trying many.
    "new_gift": 150,
    "enter_gift_code": 20,
    "show_gift": 30,
    "open_gift": 20,
    # Packs (packs_page.py): buying one makes an order, using a credit makes
    # a paid order, and a pack code must not be found by trying many.
    "new_pack": 150,
    "use_pack": 20,
    # The owner's page (owner_page.py): its key must not be found by trying.
    "owner_stats": 20,
    # Payments checked by hand (manual_pay_page.py): the owner's page and
    # its buttons answer only to the key, and the buyer's form saves an
    # email address. The owner may mark many orders in a row.
    "owner_payments": 60,
    "mark_paid_by_hand": 60,
    "send_waiting_mail": 20,
    "save_pay_mail": 10,
    # Reviews (reviews_page.py): the buyer's form, and the owner's page,
    # which answers only to the key.
    "send_review": 20,
    "owner_reviews": 60,
    # Helping one buyer (owner_orders.py), only with the key too.
    "owner_orders": 60,
    "help_order": 60,
    # Making and closing links with a code (owner_links.py), with the key.
    "owner_links": 60,
    "decide_review": 60,
    "save_extra": 200,
    # The free tools work out charts like the kundli form (free_tools.py).
    "guna_milan_second": 150,
    "guna_milan_score": 150,
    "love_match_second": 150,
    "love_match_answer": 150,
    "not_matching_second": 150,
    "not_matching_answer": 150,
    "love_or_arranged_lean": 150,
    "marriage_age_answer": 150,
    "future_spouse_answer": 150,
    "marriage_delay_answer": 150,
    "find_love_answer": 150,
    "parents_agree_answer": 150,
    "upapada_answer": 150,
    "birth_signs_answer": 150,
    "no_birth_time_answer": 150,
    "sade_sati_marriage_answer": 150,
    "job_or_business_answer": 150,
    "which_career_answer": 150,
    "government_job_answer": 150,
    "job_timing_answer": 150,
    "exam_timing_answer": 150,
    "my_year_answer": 150,
    "mahadasha_answer": 150,
    "raj_yoga_answer": 150,
    "kaal_sarp_answer": 150,
    "pitra_dosh_answer": 150,
    "money_style_answer": 150,
    "life_abroad_answer": 150,
    "numerology_answer": 300,
    "mangal_dosha_answer": 150,
    "varshphal_answer": 150,
    # Reading a name is quick, but a list of names is not for this form.
    "name_match_read": 60,
    "name_rashi_read": 60,
    "baby_letters_answer": 150,
    # A year of dates for two people takes up to two seconds (star_tools.py).
    "wedding_dates_two": 150,
    # Draw a PDF of one page (biodata.py, family_page.py, gifts_page.py).
    "biodata_file": 200,
    "gift_card": 200,
    "family_page": 200,
    "sample_family_page": 200,
    # Someone who guesses order numbers must not get many tries.
    "check_find_report": 10,
    "email_order_link": 10,
    # Drawing a file takes the server much longer than a page.
    "kundli_pdf": 200,
    "kundli_image": 200,
    "report_pdf": 200,
}

# Above this many addresses, the ones that are no longer needed are removed.
TIDY_ABOVE = 1000


def address_block(address: str | None) -> str:
    """Takes an internet address. Gives the name it is counted under.

    One customer with the newer kind of address (IPv6) owns a whole block of
    them and could use a new one each time, so the block is counted.
    """
    try:
        parsed = ipaddress.ip_address(address or "")
    except ValueError:
        return "unknown"
    if parsed.version == 4:
        return str(parsed)
    if parsed.ipv4_mapped:
        return str(parsed.ipv4_mapped)
    return str(ipaddress.ip_network((parsed, 64), strict=False))


class RateLimiter:
    def __init__(self, limit: int):
        """Takes how many requests one address may make in WINDOW."""
        self._limit = limit
        self._times: dict[str, list[datetime]] = {}
        self._lock = threading.Lock()

    def allow(self, address: str, now: datetime) -> bool:
        """Takes an address and the time. Gives False if over the limit."""
        with self._lock:
            if len(self._times) > TIDY_ABOVE:
                self._forget_old_addresses(now)
            recent = []
            for moment in self._times.get(address, []):
                if moment > now - WINDOW:
                    recent.append(moment)
            allowed = len(recent) < self._limit
            if allowed:
                recent.append(now)
            self._times[address] = recent
            return allowed

    def _forget_old_addresses(self, now: datetime) -> None:
        """Takes the time. Removes addresses with no recent request."""
        for address in list(self._times):
            times = self._times[address]
            if not times or times[-1] <= now - WINDOW:
                del self._times[address]


def add_rate_limits(app: Flask) -> None:
    """Takes the app. Limits the pages named in app.config["RATE_LIMITS"].

    Forms and downloads are counted in the same way. All other pages can be
    opened as often as anyone likes.
    """
    limiters = {}
    for page, limit in app.config["RATE_LIMITS"].items():
        limiters[page] = RateLimiter(limit)

    @app.before_request
    def check_rate():
        """Stops a request if its sender has sent too many of them."""
        if request.endpoint not in limiters:
            return None
        address = address_block(request.remote_addr)
        limiter = limiters[request.endpoint]
        if limiter.allow(address, app.config["NOW"]()):
            return None
        sent = "forms"
        if request.method != "POST":
            sent = "requests for files"
        minutes = int(WINDOW.total_seconds() // 60)
        page = render_template(
            "message.html",
            title="Too many tries",
            text=f"We received many {sent} from your internet connection in a "
                 f"short time. Please wait {minutes} minutes and try again.",
        )
        return page, 429, {"Retry-After": str(minutes * 60)}
