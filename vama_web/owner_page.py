"""The owner's page /owner/stats: daily counts, sales and referral codes.

It is off unless the setting VAMA_OWNER_KEY holds a long random key (see
README.md). The owner opens /owner/stats?key=<the key>. Without the key, or
with a wrong one, the page answers like an address that does not exist, and
it is rate limited, so the key cannot be found by trying. The key is part of
the address, so the browser history and a server's access log may keep it:
open the page only on your own devices, and make a new key if a log was
shared.

The page shows, for the last 7, 30, 90 or 365 days in India:
- the daily counts of counts.py: home page visits, kundlis made, order pages
  opened, payments started and payments done, in total and per day;
- per product: those steps of an order, and the sales from the orders table;
- per free page: how often it was opened, its answers and the orders from it;
- where the visits come from (arrivals.py);
- per referral code (referrals.py): its link, its counts and its sales, also
  since it was made, so the owner can pay the partner by hand;
- money: paid orders, refunds, opened gifts and pack credits used.

Nothing on the page is about a single buyer: no birth details, names, order
numbers or links.
"""

import secrets
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone

from flask import Flask, abort, render_template, request

from vama.reports import find_report

from .arrivals import SOURCES
from .bundle import BUNDLE, BUNDLE_ID
from .counts import (
    ARRIVAL, BEGUN, EVENTS, FORM_PARTS, FREE_PAGES, GIFT_PREFIX, INDIA,
    KUNDLI, MISTAKE, ORDER, ORDER_EVENTS, PAGE, PAGE_EVENTS, PAGE_ORDER,
    PAYMENT_DONE, PAYMENT_STARTED, RESULT, CountRow, CountStore, add_counts,
    india_day, product_key,
)
from .info_pages import site_address
from .offers import ANY_THREE_ID, SECOND_ID, UPGRADE_ID, find_pack
from .orders import OrderStore, Sale
from .referrals import REF_FIELD, Referral, ReferralStore, add_referrals
from .settings import HOW_TO_MAKE_A_KEY, key_problem, read_setting

OWNER_KEY_SETTING = "VAMA_OWNER_KEY"
# How many days the page can show. The first page shows DEFAULT_PERIOD.
PERIODS = (1, 7, 30, 90, 365)
DEFAULT_PERIOD = 30
# How many links with a code stand beside everybody at the top of the page.
LINKS_IN_SHORT = 3
# Longer than any key. What is longer is not even compared.
LONGEST_KEY = 200


def owner_key_problem(key: str, secret_key: str) -> str:
    """Takes VAMA_OWNER_KEY and SECRET_KEY. Gives what is wrong with the
    owner's key, or ""."""
    problem = key_problem(key)
    if problem:
        problem = problem.replace("SECRET_KEY", OWNER_KEY_SETTING)
        return f"{problem} {HOW_TO_MAKE_A_KEY}"
    if key == secret_key:
        return (f"{OWNER_KEY_SETTING} must not be the same as SECRET_KEY. "
                f"{HOW_TO_MAKE_A_KEY}")
    return ""


def is_owner_key(typed: str, key: str) -> bool:
    """Takes a typed key and VAMA_OWNER_KEY. Gives True if they are equal
    and the owner's key is set."""
    if not key or not typed or len(typed) > LONGEST_KEY:
        return False
    # As bytes, because compare_digest refuses text with unusual letters.
    return secrets.compare_digest(typed.encode(), key.encode())


def check_owner_key(app: Flask) -> str:
    """Inside a request: gives the owner's key if the address has it, or
    the 404 page. Other owner pages can use it too."""
    key = app.config.get("OWNER_KEY", "")
    typed = request.args.get("key", "")
    if not is_owner_key(typed, key):
        abort(404)
    return typed


def read_period(typed: str | None) -> int:
    """Takes the typed number of days. Gives one of PERIODS."""
    if typed and typed.isdigit() and int(typed) in PERIODS:
        return int(typed)
    return DEFAULT_PERIOD


def first_day(now: datetime, days: int) -> str:
    """Takes the time and a number of days. Gives the first day of that
    many days up to today, in India, such as "2026-11-11"."""
    today = now.astimezone(INDIA).date()
    return (today - timedelta(days=days - 1)).isoformat()


def period_label(days: int) -> str:
    """Takes one of PERIODS. Gives it in words, such as "last 7 days"."""
    return "today" if days == 1 else f"last {days} days"


def day_label(day: str) -> str:
    """Takes "2026-12-10". Gives "Thu 10 Dec 2026"."""
    when = datetime.fromisoformat(day)
    return f"{when:%a} {when.day} {when:%b %Y}"


def percent(part: int, whole: int) -> str:
    """Takes two counts. Gives part as a share of whole, such as "12%", or
    "-" when whole is 0."""
    if not whole:
        return "-"
    return f"{round(100 * part / whole)}%"


def product_label(key: str) -> str:
    """Takes a product key (counts.product_key). Gives the product's name,
    such as "Gift: Any 3 Reports"."""
    product = key.removeprefix(GIFT_PREFIX)
    pack = find_pack(product)
    kind = find_report(product)
    if pack is not None:
        title = pack.title
    elif product == ANY_THREE_ID:
        title = "Any 3 Reports"
    elif product == SECOND_ID:
        title = "2 Reports (second report added)"
    elif product == UPGRADE_ID:
        title = "Upgrade to All 12 Reports"
    elif product == BUNDLE_ID:
        title = BUNDLE.title
    elif kind is not None:
        title = kind.title
    else:
        title = product
    if key.startswith(GIFT_PREFIX):
        return f"Gift: {title}"
    return title


def is_money(sale: Sale) -> bool:
    """Takes a paid order. Gives True if money came in for it and did not go
    back (care.py)."""
    return sale.amount > 0 and not sale.refunded


def sale_key(sale: Sale) -> str:
    """Takes a paid order. Gives the product key it is counted under."""
    return product_key(sale.product, sale.is_gift)


# --- Adding up ------------------------------------------------------------

def step_totals(rows: list[CountRow]) -> Counter:
    """Takes count rows. Gives {event: total}."""
    totals = Counter()
    for row in rows:
        totals[row.event] += row.count
    return totals


def funnel(rows: list[CountRow]) -> list[dict]:
    """Takes the count rows of the period. Gives each step with its total
    and its share of the step before it."""
    totals = step_totals(rows)
    steps = []
    before = None
    for event, label in EVENTS.items():
        share = "-"
        if before is not None:
            share = percent(totals[event], totals[before])
        steps.append({"label": label, "count": totals[event], "share": share})
        before = event
    return steps


def daily(rows: list[CountRow]) -> list[dict]:
    """Takes the count rows of the period, the newest day first. Gives one
    line per day that has a count of a step."""
    days: dict[str, Counter] = {}
    for row in rows:
        if row.event not in EVENTS:
            continue
        days.setdefault(row.day, Counter())[row.event] += row.count
    lines = []
    for day, totals in days.items():
        lines.append({
            "day": day_label(day),
            "counts": [totals[event] for event in EVENTS],
        })
    return lines


def by_product(rows: list[CountRow], sales: list[Sale]) -> list[dict]:
    """Takes the count rows and the paid orders of the period. Gives one
    line per product: its order steps and its sales. Most money first."""
    steps: dict[str, Counter] = {}
    for row in rows:
        if row.event in ORDER_EVENTS and row.product:
            steps.setdefault(row.product, Counter())[row.event] += row.count
    sold: Counter = Counter()
    money: Counter = Counter()
    for sale in sales:
        if is_money(sale):
            sold[sale_key(sale)] += 1
            money[sale_key(sale)] += sale.amount
    lines = []
    for key in set(steps) | set(sold):
        counted = steps.get(key, Counter())
        lines.append({
            "label": product_label(key),
            "orders": counted[ORDER],
            "started": counted[PAYMENT_STARTED],
            "done": counted[PAYMENT_DONE],
            "sold": sold[key],
            "money": money[key],
        })
    lines.sort(key=lambda line: (-line["money"], -line["orders"],
                                 line["label"]))
    return lines


def by_free_page(rows: list[CountRow]) -> list[dict]:
    """Takes the count rows of the period. Gives one line per free page that
    was used: opened, forms begun, answers shown and orders made from the
    answer. The last three are None where a page has no answer or no button to
    an order. The most opened page first."""
    totals: dict[str, Counter] = {}
    for row in rows:
        if row.event in PAGE_EVENTS:
            totals.setdefault(row.product, Counter())[row.event] += row.count
    lines = []
    for page in FREE_PAGES:
        if page.name in totals:
            counted = totals[page.name]
            lines.append({
                "label": page.label, "opened": counted[PAGE],
                "begun": counted[BEGUN] if page.answer else None,
                "answers": counted[RESULT] if page.answer else None,
                "orders": counted[PAGE_ORDER] if page.sells else None,
            })
    lines.sort(key=lambda line: -line["opened"])
    return lines


def mistakes_text(rows: list[CountRow]) -> str:
    """Takes the count rows of the period. Gives the parts of the birth forms
    that were wrong, such as "place 5, time 2", or "". The most first."""
    wrong: Counter = Counter()
    for row in rows:
        if row.event == MISTAKE:
            wrong[row.product] += row.count
    return ", ".join(
        f"{FORM_PARTS[part]} {number}" for part, number in wrong.most_common()
    )


def by_source(rows: list[CountRow]) -> list[dict]:
    """Takes the count rows of the period. Gives one line per place that
    visits came from, with its share. The most visits first."""
    visits: Counter = Counter()
    for row in rows:
        if row.event == ARRIVAL:
            visits[row.product] += row.count
    return [
        {"label": SOURCES.get(name, name), "visits": number,
         "share": percent(number, visits.total())}
        for name, number in visits.most_common()
    ]


def money_lines(period: list[Sale], ever: list[Sale]) -> list[dict]:
    """Takes the paid orders of the period and of all time. Gives the lines
    of the money table."""

    def add_up(sales: list[Sale], wanted) -> dict:
        """Gives the number and the sum of the sales that are wanted."""
        chosen = [sale for sale in sales if wanted(sale)]
        return {"count": len(chosen),
                "amount": sum(sale.amount for sale in chosen)}

    kinds = (
        ("Paid with money", is_money, True),
        ("Refunded (not counted above)", lambda sale: sale.refunded, True),
        ("Gifts opened (paid by the gift, no new money)",
         lambda sale: sale.from_gift, False),
        ("Reports paid with a pack credit (no new money)",
         lambda sale: sale.from_pack, False),
    )
    lines = []
    for label, wanted, has_amount in kinds:
        lines.append({
            "label": label, "has_amount": has_amount,
            "period": add_up(period, wanted), "ever": add_up(ever, wanted),
        })
    return lines


def by_referral(
    referrals: list[Referral], rows: list[CountRow], period: list[Sale],
    ever: list[Sale], address: str,
) -> list[dict]:
    """Takes the codes, the count rows and paid orders of the period, all
    paid orders and the site's address. Gives one line per code."""
    steps: dict[str, Counter] = {}
    for row in rows:
        if row.ref_code:
            steps.setdefault(row.ref_code, Counter())[row.event] += row.count
    known = {referral.code: referral for referral in referrals}
    # Open codes first, each group the oldest first.
    codes = [referral.code for referral in referrals if referral.is_open]
    codes += [referral.code for referral in referrals if not referral.is_open]
    for code in sorted(set(steps) | {sale.ref_code for sale in ever}):
        if code and code not in known:
            codes.append(code)
    lines = []
    for code in codes:
        counted = steps.get(code, Counter())
        referral = known.get(code)
        sold = [sale for sale in period
                if sale.ref_code == code and is_money(sale)]
        sold_ever = [sale for sale in ever
                     if sale.ref_code == code and is_money(sale)]
        lines.append({
            "code": code,
            "label": referral.label if referral else "",
            "open": bool(referral and referral.is_open),
            "link": f"{address}/?{REF_FIELD}={code}",
            "visits": counted[ARRIVAL],
            "begun": counted[BEGUN],
            "kundli": counted[KUNDLI],
            "answers": counted[RESULT],
            "orders": counted[ORDER],
            "done": counted[PAYMENT_DONE],
            "sold": len(sold),
            "money": sum(sale.amount for sale in sold),
            "sold_ever": len(sold_ever),
            "money_ever": sum(sale.amount for sale in sold_ever),
        })
    return lines


def in_short(
    rows: list[CountRow], period: list[Sale], links: list[dict],
) -> dict:
    """Takes the count rows, the paid orders and the lines of the codes
    (by_referral), all of the period. Gives the table at the top of the page:
    its heads, and one line per step with everybody's number and that of each
    link that brought someone."""
    totals = step_totals(rows)
    sold = [sale for sale in period if is_money(sale)]
    everybody = {
        "visits": totals[ARRIVAL], "begun": totals[BEGUN],
        "kundli": totals[KUNDLI],
        "answers": totals[RESULT], "orders": totals[ORDER],
        "sold": len(sold), "money": sum(sale.amount for sale in sold),
    }
    used = [link for link in links if link["visits"] or link["sold"]]
    used.sort(key=lambda link: -link["visits"])
    columns = [everybody, *used[:LINKS_IN_SHORT]]
    steps = (
        ("Came to the site", lambda line: line["visits"]),
        ("Began a birth form", lambda line: line["begun"]),
        ("Read a free answer or kundli",
         lambda line: line["answers"] + line["kundli"]),
        ("Opened an order page", lambda line: line["orders"]),
        ("Paid", lambda line: line["sold"]),
    )
    return {
        "links": [{"code": link["code"], "label": link["label"]}
                  for link in columns[1:]],
        "steps": [(label, [number(line) for line in columns])
                  for label, number in steps],
        "money": [line["money"] for line in columns],
    }


# --- The page ---------------------------------------------------------------

def add_owner_pages(
    app: Flask, orders: OrderStore, referrals: ReferralStore,
    counts: CountStore,
) -> None:
    """Takes the app, the orders, the referral codes and the counts. Adds
    /owner/stats, which answers only to the owner's key.

    Stops the site if VAMA_OWNER_KEY is set but weak.
    """
    key = app.config.setdefault("OWNER_KEY", read_setting(OWNER_KEY_SETTING))
    if key:
        problem = owner_key_problem(key, app.config["SECRET_KEY"])
        if problem:
            raise RuntimeError(problem)

    @app.get("/owner/stats")
    def owner_stats():
        """Gives the counts and sales of the chosen period to the owner."""
        owner_key = check_owner_key(app)
        days = read_period(request.args.get("days"))
        now = app.config["NOW"]()
        first = first_day(now, days)
        rows = counts.since(first)
        ever = orders.sales()
        period = [sale for sale in ever if india_day(
            datetime.fromisoformat(sale.paid_at)) >= first]
        links = by_referral(
            referrals.all(), rows, period, ever, site_address(app)
        )
        return render_template(
            "owner_stats.html",
            owner_key=owner_key, days=days, periods=PERIODS,
            when=period_label(days), short=in_short(rows, period, links),
            first=day_label(first), today=day_label(india_day(now)),
            events=list(EVENTS.values()),
            funnel=funnel(rows),
            daily=daily(rows),
            products=by_product(rows, period),
            free_pages=by_free_page(rows),
            sources=by_source(rows),
            mistakes=mistakes_text(rows),
            money=money_lines(period, ever),
            failures=orders.failures_since(
                # In UTC, as the times in the database.
                datetime.combine(date.fromisoformat(first), time(), INDIA)
                .astimezone(timezone.utc)
            ),
            referrals=links,
        )


def add_stats(app: Flask, orders: OrderStore) -> None:
    """Takes the app and the orders. Adds referral codes (referrals.py), the
    daily counts (counts.py) and the owner's page."""
    path = app.config["ORDERS_DB"]
    referrals = ReferralStore(path)
    counts = CountStore(path)
    add_referrals(app, referrals)
    add_counts(app, counts)
    add_owner_pages(app, orders, referrals, counts)
