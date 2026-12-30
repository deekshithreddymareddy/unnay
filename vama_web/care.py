"""What the owner needs to help a buyer: one order at a time.

owner_orders.py shows it on /owner/orders, and scripts/watch_site.py mails
the owner when something waits for them. Four things are kept or found here:

- Money to give back (table "money_back"): a second payment for one order, or
  a payment with a wrong amount. The shop used to write these only into the
  server's log, where nobody saw them.
- Paid orders whose report could not be written (stuck_orders).
- Refunds of ordinary orders (orders.refunded_at). The money itself goes back
  in the payment company's dashboard; here it is only written down, so that
  the sums are right and the buyer's page says so. Gifts and packs keep their
  own columns (gift_refunded_at, pack_closed_at).
- Deleting a person's details on request (orders.erased_at), as the privacy
  page promises. The payment record stays, without anything about the person.
"""

import json
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from .database import open_database
from .file_cache import ORDERS, FileCache, remove_folder
from .orders import Order, OrderStore

PAID_TWICE = "twice"
WRONG_AMOUNT = "amount"
# A report that is still missing this long after the last try is stuck. Every
# try has ended by then (orders.WRITING_LIMIT).
STUCK_AFTER = timedelta(minutes=15)
# A payment that was started may still finish for this long
# (payment_watch.WATCH_DAYS), so the order cannot be deleted before.
PAYMENT_MAY_FINISH = timedelta(days=5)
MOST_LISTED = 50

SCHEMA = """
CREATE TABLE IF NOT EXISTS money_back (
    payment_id TEXT PRIMARY KEY,
    order_number INTEGER NOT NULL REFERENCES orders (number),
    amount INTEGER,  -- in paise, or NULL if it is not known
    reason TEXT NOT NULL,  -- PAID_TWICE or WRONG_AMOUNT
    noted_at TEXT NOT NULL,
    returned_at TEXT  -- when the owner said that it was refunded
);
"""


@dataclass(frozen=True)
class MoneyBack:
    """One payment that has to go back to a buyer."""
    payment_id: str
    code: str  # the order number that people see
    amount: int | None  # in paise
    reason: str
    noted_at: str


@dataclass(frozen=True)
class OrderFacts:
    """An order as the owner sees it. No birth details, name or answers."""
    order: Order | None  # None once the details are deleted
    number: int
    code: str
    product: str
    report_ids: list[str]
    amount: int
    created_at: str
    paid_at: str  # or ""
    refunded_at: str  # or ""
    erased_at: str  # or ""
    # {"id", "started_at", "takes", "failed_why"}, the newest first.
    payments: list[dict]
    # The numbers of other paid orders with the same birth details.
    same_person: list[str]


class CareStore:
    def __init__(self, path: Path | str, orders: OrderStore):
        """Takes the database file path and its orders. Creates the table."""
        self._path = Path(path)
        self._orders = orders
        with open_database(self._path) as db:
            db.executescript(SCHEMA)

    # --- Money to give back -------------------------------------------------

    def note_money_back(self, order: Order, payment_id: str,
                        amount: int | None, reason: str,
                        now: datetime) -> None:
        """Remembers a payment that has to go back. The first note is kept."""
        with open_database(self._path) as db:
            db.execute(
                "INSERT OR IGNORE INTO money_back"
                " (payment_id, order_number, amount, reason, noted_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (payment_id, order.number, amount, reason, now.isoformat()),
            )

    def money_back(self) -> list[MoneyBack]:
        """Gives the payments that still have to go back, the oldest first."""
        with open_database(self._path) as db:
            return waiting_money(db)

    def was_returned(self, payment_id: str, now: datetime) -> bool:
        """Takes a payment id. Remembers that the owner refunded it. Gives
        False if nothing was waiting for it."""
        with open_database(self._path) as db:
            return db.execute(
                "UPDATE money_back SET returned_at = ?"
                " WHERE payment_id = ? AND returned_at IS NULL",
                (now.isoformat(), payment_id),
            ).rowcount == 1

    # --- Reports that are missing -------------------------------------------

    def stuck_orders(self, now: datetime) -> list[str]:
        """Takes the time. Gives the numbers of paid orders whose report
        could not be written, the oldest first."""
        with open_database(self._path) as db:
            return stuck_codes(db, now)

    def allow_new_try(self, order: Order) -> None:
        """Lets an order be written again at once, after its tries were used
        up or a try was cut off."""
        with open_database(self._path) as db:
            db.execute(
                "UPDATE orders SET tries = 0 WHERE number = ?", (order.number,)
            )

    # --- One order ----------------------------------------------------------

    def facts(self, code: str, now: datetime) -> OrderFacts | None:
        """Takes an order number as people see it. Gives the order, or
        None."""
        with open_database(self._path) as db:
            row = db.execute(
                "SELECT number, token, code, product, report_ids, amount,"
                " birth, created_at, paid_at, erased_at,"
                " COALESCE(refunded_at, gift_refunded_at) AS refunded_at"
                " FROM orders WHERE code = ?", (code,),
            ).fetchone()
            if row is None:
                return None
            payments = [dict(line) for line in db.execute(
                "SELECT id, started_at, takes, failed_why FROM payments"
                " WHERE order_number = ? ORDER BY rowid DESC",
                (row["number"],),
            )]
            same = []
            if row["birth"] != json.dumps({}):
                family = related_orders(db, row["number"])
                same = [line["code"] for line in db.execute(
                    "SELECT number, code FROM orders WHERE birth = ?"
                    " AND paid_at IS NOT NULL ORDER BY number",
                    (row["birth"],),
                ) if line["number"] not in family]
        return OrderFacts(
            order=self._orders.get(row["token"], now), number=row["number"],
            code=row["code"], product=row["product"],
            report_ids=row["report_ids"].split(","), amount=row["amount"],
            created_at=row["created_at"], paid_at=row["paid_at"] or "",
            refunded_at=row["refunded_at"] or "",
            erased_at=row["erased_at"] or "", payments=payments,
            same_person=same,
        )

    def refund(self, order: Order, now: datetime) -> bool:
        """Takes an order. Writes down that its money went back. Gives False
        if that is not possible: it is not paid with money, was refunded
        before, is an opened gift or a pack with used credits."""
        if order.is_gift:
            return self._orders.refund_gift(order.gift_code, now)
        if order.is_pack and self._orders.pack_state(order).used:
            return False
        with open_database(self._path) as db:
            return db.execute(
                "UPDATE orders SET refunded_at = :now,"
                " pack_closed_at = CASE WHEN pack_code IS NULL THEN NULL"
                "  ELSE COALESCE(pack_closed_at, :now) END"
                " WHERE number = :number AND paid_at IS NOT NULL"
                " AND amount > 0 AND refunded_at IS NULL"
                # Again inside the write: a credit may be used right now.
                " AND NOT EXISTS (SELECT 1 FROM orders AS used"
                "                 WHERE used.paid_by_pack = orders.number)",
                {"now": now.isoformat(), "number": order.number},
            ).rowcount == 1

    # --- Deleting a person's details ----------------------------------------

    def erase(self, order: Order, now: datetime,
              cache: FileCache | None = None) -> list[str]:
        """Takes an order. Deletes everything about the person in it: the
        birth details, name, answers, reports, reviews and kept files, and the
        free kundli of the same birth details.

        The same goes for the orders that belong to it: an upgrade and the
        order it was made from, and unpaid orders for the same birth details.
        Other paid orders for the same birth details may be someone else's and
        stay; facts().same_person names them. What stays of an order is what
        a payment record needs: number, product, amount and times. Its
        private link stops working for good.

        Gives the order numbers it deleted from, or [] if a payment of one of
        them may still finish.
        """
        recent = (now - PAYMENT_MAY_FINISH).isoformat()
        with open_database(self._path) as db:
            # Nobody may start a payment or save a report in between.
            db.execute("BEGIN IMMEDIATE")
            birth = db.execute(
                "SELECT birth FROM orders WHERE number = ?", (order.number,)
            ).fetchone()["birth"]
            if birth == json.dumps({}):
                return []
            numbers = related_orders(db, order.number)
            numbers |= {row["number"] for row in db.execute(
                "SELECT number FROM orders WHERE birth = ?"
                " AND paid_at IS NULL", (birth,),
            )}
            codes = []
            for number in sorted(numbers):
                row = db.execute(
                    "SELECT code, paid_at, EXISTS (SELECT 1 FROM payments"
                    "  WHERE order_number = number AND started_at >= ?)"
                    " AS may_finish FROM orders WHERE number = ?",
                    (recent, number),
                ).fetchone()
                if row["paid_at"] is None and row["may_finish"]:
                    return []
                codes.append(row["code"])
            has_reviews = db.execute(
                "SELECT 1 FROM sqlite_master WHERE name = 'reviews'"
            ).fetchone()
            for number in numbers:
                db.execute("DELETE FROM reports WHERE order_number = ?",
                           (number,))
                if has_reviews:
                    db.execute("DELETE FROM reviews WHERE order_number = ?",
                               (number,))
                db.execute(
                    "UPDATE orders SET birth = '{}', name = '', extras = '',"
                    " report = NULL, mail_to = NULL, mail_at = NULL,"
                    " writing_since = NULL, token = ?, erased_at = ?"
                    " WHERE number = ?",
                    (secrets.token_urlsafe(24), now.isoformat(), number),
                )
            db.execute(
                "DELETE FROM charts WHERE birth = ?"
                " AND birth NOT IN (SELECT birth FROM orders)", (birth,),
            )
        if cache is not None:
            for number in numbers:
                remove_folder(cache.folder / ORDERS / str(number))
        return codes


def related_orders(db: sqlite3.Connection, number: int) -> set[int]:
    """Takes the database and an order. Gives its number and those of the
    order it upgrades and of all upgrades made from either."""
    first = db.execute(
        "SELECT COALESCE(upgrade_of, number) AS first FROM orders"
        " WHERE number = ?", (number,),
    ).fetchone()["first"]
    found = db.execute(
        "SELECT number FROM orders WHERE number = ? OR upgrade_of = ?",
        (first, first),
    )
    return {row["number"] for row in found} | {number}


def waiting_money(db: sqlite3.Connection) -> list[MoneyBack]:
    """Takes the database. Gives the payments that have to go back."""
    return [MoneyBack(**dict(row)) for row in db.execute(
        "SELECT payment_id, code, money_back.amount AS amount, reason,"
        " noted_at FROM money_back JOIN orders ON number = order_number"
        " WHERE returned_at IS NULL ORDER BY noted_at LIMIT ?",
        (MOST_LISTED,),
    )]


def stuck_codes(db: sqlite3.Connection, now: datetime) -> list[str]:
    """Takes the database and the time. Gives the numbers of the paid orders
    that were tried and still lack a report. An order that only waits for an
    answer of the buyer is not one of them: its last try left nothing to
    write (see Order.ready_to_write)."""
    from vama.reports import find_report

    before = (now - STUCK_AFTER).timestamp()
    stuck = []
    for row in db.execute(
        "SELECT number, code, report_ids, extras FROM orders"
        " WHERE paid_at IS NOT NULL AND refunded_at IS NULL"
        " AND erased_at IS NULL AND gift_code IS NULL AND pack_code IS NULL"
        " AND tries > 0 AND last_try <= ?"
        " AND (writing_since IS NULL OR writing_since <= ?)"
        " AND (SELECT COUNT(*) FROM reports WHERE order_number = number)"
        "  < 1 + length(report_ids) - length(replace(report_ids, ',', ''))"
        " ORDER BY number", (before, before),
    ).fetchall():
        written = {line["report_id"] for line in db.execute(
            "SELECT report_id FROM reports WHERE order_number = ?",
            (row["number"],),
        )}
        answered = json.loads(row["extras"]) if row["extras"] else {}
        for report_id in row["report_ids"].split(","):
            kind = find_report(report_id)
            if kind is None or report_id in written:
                continue
            if not kind.needs or kind.needs in answered:
                stuck.append(row["code"])
                break
        if len(stuck) == MOST_LISTED:
            break
    return stuck


def waiting_for_owner(path: Path, now: datetime) -> list[str]:
    """Takes the database file and the time. Gives a sentence for each thing
    that waits for the owner, for the mail of scripts/watch_site.py. Order
    numbers only: a mail must hold nothing about a person."""
    if not path.is_file():
        return []
    found = []
    try:
        with open_database(path) as db:
            for code in stuck_codes(db, now):
                found.append(f"Order {code} is paid, but its report could "
                             "not be written.")
            for money in waiting_money(db):
                why = "was paid twice"
                if money.reason == WRONG_AMOUNT:
                    why = "was paid with a wrong amount"
                found.append(f"Order {money.code} {why}. Refund the payment "
                             f"{money.payment_id}.")
    except sqlite3.OperationalError as error:
        if "no such" in str(error):
            return []  # the site has not started with this version yet
        return [f"The orders cannot be read ({error})."]
    except sqlite3.DatabaseError as error:
        return [f"The file with the orders is damaged ({error})."]
    return found
