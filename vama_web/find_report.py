"""Find my report: for buyers who lost the link of their order.

They enter the order number and the birth date. If both are right and the order
is paid, the page leads to it. An order that is not marked paid yet is checked
with the payment company first: the buyer may have closed the tab after paying. In every other case the answer is the same, so
nobody can find out which order numbers exist.

The details are sent by POST, so they are never part of an address, and they
are never written to the log.
"""

import calendar
import secrets
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

from flask import Flask, redirect, render_template, request, url_for

from .database import open_database
from .order_code import read_code
from .orders import FoundOrder, OrderStore
from .plain_digits import plain_digits

# The limit per internet address is in rate_limit.py. This one is for a single
# order number, whoever asks, so a birth date cannot be found by trying.
MOST_WRONG_TRIES = 5
TRIES_WINDOW = timedelta(hours=1)

FIELDS = ("order_number", "day", "month", "year")

# Looked at when a number does not exist, so that the same work is done.
NOBODY = FoundOrder(token="", birth_date="0000-00-00", paid=False)

SCHEMA = """
CREATE TABLE IF NOT EXISTS find_tries (
    code TEXT NOT NULL,
    tried_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS find_tries_code ON find_tries (code);
"""


class FindTries:
    """Counts the wrong tries for each order number.

    They are kept in the database, so the limit also holds after a restart and
    if the site runs as several processes.
    """

    def __init__(self, path: Path | str):
        """Takes the database file path and creates the table if needed."""
        self._path = Path(path)
        with open_database(self._path) as db:
            db.executescript(SCHEMA)

    def start(self, code: str, now: datetime) -> int | None:
        """Takes an order number. Gives the id of this try, or None if closed.

        The try is counted before the answer is looked at. Otherwise many
        requests at the same moment could all slip through.
        """
        oldest = (now - TRIES_WINDOW).timestamp()
        with open_database(self._path) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM find_tries WHERE tried_at <= ?", (oldest,))
            row = db.execute(
                "SELECT COUNT(*) AS tries FROM find_tries WHERE code = ?",
                (code,),
            ).fetchone()
            if row["tries"] >= MOST_WRONG_TRIES:
                return None
            added = db.execute(
                "INSERT INTO find_tries (code, tried_at) VALUES (?, ?)",
                (code, now.timestamp()),
            )
            return added.lastrowid

    def was_right(self, try_id: int) -> None:
        """Takes the id of a try that was right, so it does not count."""
        with open_database(self._path) as db:
            db.execute("DELETE FROM find_tries WHERE rowid = ?", (try_id,))


def read_birth_date(values: dict[str, str]) -> str:
    """Takes the typed day, month and year. Gives "1995-06-01", or ""."""
    values = {name: plain_digits(typed) for name, typed in values.items()}
    for name in ("day", "month", "year"):
        if not values[name].isascii() or not values[name].isdigit():
            return ""
    try:
        born = date(
            int(values["year"]), int(values["month"]), int(values["day"])
        )
    except (ValueError, OverflowError):  # no such day, or a huge number
        return ""
    return born.isoformat()


def find_token(
    orders: OrderStore, tries: FindTries, values: dict[str, str],
    now: datetime, check_again: Callable[[str], str],
) -> str:
    """Takes the typed values and the function that asks the payment company
    about an order. Gives the secret token of the order, or ""."""
    code = read_code(values["order_number"])
    birth_date = read_birth_date(values)
    if not code or not birth_date:
        return ""
    try_id = tries.start(code, now)
    if try_id is None:
        return ""
    order = orders.find_by_code(code) or NOBODY
    # Takes the same time however many characters are right.
    is_right = secrets.compare_digest(order.birth_date, birth_date)
    if not is_right:
        return ""
    if not order.paid and check_again(order.token) != "paid":
        return ""
    tries.was_right(try_id)
    return order.token


def add_find_report(
    app: Flask, orders: OrderStore, check_again: Callable[[str], str]
) -> None:
    """Takes the app, the orders and the function that checks an order's
    payments again (shop.py), and adds the page "Find my report"."""
    tries = FindTries(app.config["ORDERS_DB"])

    def find_page(values: dict[str, str], failed: bool):
        """Takes what was typed. Gives the page with the form."""
        return render_template(
            "find_report.html", values=values, failed=failed,
            months=list(calendar.month_name)[1:], most_tries=MOST_WRONG_TRIES,
        )

    @app.get("/find-report")
    def find_report():
        """Gives the page with an empty form."""
        return find_page({}, False)

    @app.post("/find-report")
    def check_find_report():
        """Takes an order number and a birth date. Goes to that order."""
        values = {}
        for name in FIELDS:
            values[name] = request.form.get(name, "").strip()[:40]
        token = find_token(
            orders, tries, values, app.config["NOW"](), check_again
        )
        if token:
            return redirect(url_for("show_order", token=token), 303)
        return find_page(values, True), 400
