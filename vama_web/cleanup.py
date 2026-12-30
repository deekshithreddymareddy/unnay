"""Delete saved charts that nobody ordered a report for.

The website does this by itself, at most once a day, when someone visits it.
A server can also run it from a daily timer:  python -m vama_web.cleanup

The kept PDF files and pictures (file_cache.py) are tidied at the same time:
those of deleted charts and orders go, and the others after a while. Paid
orders stay until the owner deletes a person's details on request (care.py,
DEPLOY.md, "Deleting details on request"). The backups are cleaned with the same rules
(scripts/backup_database.py).
"""

import logging
import sqlite3
import threading
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask

from .database import open_database
from .file_cache import FileCache
from .orders import OrderStore
from .saved_charts import ChartStore

log = logging.getLogger(__name__)

KEEP_DAYS = 30
# An order nobody paid goes this long after it was made, or after a payment
# for it was last started. A payment that is still open then never finishes.
UNPAID_DAYS = 90
# How long the server keeps its logs. The directions of CERT-In of 28 April
# 2022 ask for 180 days. scripts/setup_server.py sets this up.
LOG_DAYS = 180
TIME_BETWEEN_RUNS = timedelta(days=1)


def delete_old_charts(path: Path | str, now: datetime) -> int:
    """Takes the database file and the time. Gives how many charts it deleted.

    A chart goes if it was last sent more than KEEP_DAYS ago and no order, paid
    or not, has the same birth details. Paid orders and reports are never
    deleted. An unpaid order goes after UNPAID_DAYS, with everything in it.
    An order that nobody paid in KEEP_DAYS first loses its extra answers, such
    as the birth details of a partner. They can be typed again. An order whose
    payment was started keeps them until it is deleted, because the payment
    may still finish, and a single report cannot be written without its
    answers.
    """
    # Both create their tables if this is a new file.
    ChartStore(path)
    OrderStore(path)
    oldest_kept = now - timedelta(days=KEEP_DAYS)
    with open_database(Path(path)) as db:
        delete_unpaid_orders(db, now)
        deleted = db.execute(
            "DELETE FROM charts WHERE created_at < ?"
            " AND birth NOT IN (SELECT birth FROM orders)",
            (oldest_kept.isoformat(),),
        )
        db.execute(
            "UPDATE orders SET extras = ''"
            " WHERE paid_at IS NULL AND extras != '' AND created_at < ?"
            " AND number NOT IN (SELECT order_number FROM payments)",
            (oldest_kept.isoformat(),),
        )
        # An email address that waits for the link of an order paid by hand
        # (manual_pay_page.py) is not kept longer than a kundli. Its days
        # count from when it was given, so an address for an order made long
        # ago is still there when the owner checks the payment.
        db.execute(
            "UPDATE orders SET mail_to = NULL, mail_at = NULL"
            " WHERE mail_to IS NOT NULL"
            " AND COALESCE(mail_at, created_at) < ?",
            (oldest_kept.isoformat(),),
        )
        return deleted.rowcount


def delete_unpaid_orders(db: sqlite3.Connection, now: datetime) -> None:
    """Takes the open database and the time. Deletes the orders that nobody
    paid for UNPAID_DAYS, and the payments that were started for them.

    What a payment company was asked is still in its own dashboard. Orders
    that belong to a gift or a pack were paid by it, so they never go here.
    """
    oldest = (now - timedelta(days=UNPAID_DAYS)).isoformat()
    # Only one writer at a time, so no payment starts between the two steps.
    db.execute("BEGIN IMMEDIATE")
    old_ones = (
        "SELECT number FROM orders WHERE paid_at IS NULL AND created_at < ?"
        " AND number NOT IN"
        "  (SELECT order_number FROM payments WHERE started_at >= ?)"
        " AND number NOT IN (SELECT order_number FROM reports)"
    )
    numbers = [row["number"] for row in db.execute(old_ones, (oldest,) * 2)]
    for number in numbers:
        db.execute("DELETE FROM payments WHERE order_number = ?", (number,))
        db.execute("DELETE FROM orders WHERE number = ?", (number,))


def tidy_kept_files(cache: FileCache, path: Path | str, now: datetime) -> int:
    """Takes the file cache, the database file and the time.

    Deletes the kept files that are no longer needed (see FileCache.tidy):
    those of kundlis and orders that are gone, order files older than
    KEEP_DAYS and kundli files of an earlier day. Gives how many went.
    """
    folders = cache.kept_order_numbers()
    existing = set()
    tokens = []
    with open_database(Path(path)) as db:
        # A few hundred at a time, below SQLite's limit of 999 per query.
        for start in range(0, len(folders), 500):
            part = folders[start:start + 500]
            marks = ", ".join("?" * len(part))
            for row in db.execute(
                f"SELECT number FROM orders WHERE number IN ({marks})"
                " AND erased_at IS NULL", part,
            ):
                existing.add(row["number"])
        for row in db.execute("SELECT token FROM charts"):
            tokens.append(row["token"])
    return cache.tidy(now, KEEP_DAYS, existing, tokens)


def run_tidy(cache: FileCache, path: Path | str, now: datetime) -> None:
    """Runs tidy_kept_files and logs what happened. Never raises."""
    try:
        count = tidy_kept_files(cache, path, now)
    except (OSError, sqlite3.Error):
        log.exception("Tidying the kept files failed")
        return
    if count:
        log.info("Deleted %s kept files", count)


def add_cleanup(app: Flask) -> None:
    """Takes the app. Runs the cleanup once a day, before a visitor's page."""
    lock = threading.Lock()
    last_run = {"time": None}

    def is_due(now: datetime) -> bool:
        """Takes the time. Gives True to one visitor a day."""
        with lock:
            if last_run["time"] is not None:
                if now < last_run["time"] + TIME_BETWEEN_RUNS:
                    return False
            last_run["time"] = now
            return True

    @app.before_request
    def clean_up():
        """Deletes old charts and kept files once a day."""
        now = app.config["NOW"]()
        if not is_due(now):
            return
        try:
            count = delete_old_charts(app.config["ORDERS_DB"], now)
        except sqlite3.Error:
            # The visitor's page matters more. It is tried again tomorrow.
            log.exception("The cleanup of old charts failed")
            return
        if count:
            log.info("Deleted %s charts older than %s days", count, KEEP_DAYS)
        cache = app.extensions.get("file_cache")
        if cache is not None:
            # A look through the folders. Once a day it does not matter that
            # this visitor waits a fraction of a second for it.
            run_tidy(cache, app.config["ORDERS_DB"], now)


def main() -> None:
    """Runs the cleanup once and prints the result."""
    from . import create_app
    from .settings import DEVELOPMENT, load_env_file

    load_env_file()
    # Nobody visits this copy of the site, so it needs no SECRET_KEY.
    app = create_app({"ENV_NAME": DEVELOPMENT})
    now = app.config["NOW"]()
    count = delete_old_charts(app.config["ORDERS_DB"], now)
    print(f"Deleted {count} charts older than {KEEP_DAYS} days.")
    files = tidy_kept_files(
        app.extensions["file_cache"], app.config["ORDERS_DB"], now
    )
    print(f"Deleted {files} kept files that are no longer needed.")


if __name__ == "__main__":
    main()
