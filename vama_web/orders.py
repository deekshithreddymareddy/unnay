"""Orders and finished reports, kept in one SQLite file."""

import json
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from vama.reports import find_report
from vama.reports.base import Report, ReportType

from .bundle import find_product, reports_in
from .database import open_database
from .gifts import new_gift_code
from .offers import Basket
from .order_code import new_code
from .packs import new_pack_code
from .payments import Checkout

# A report still unfinished after this long was cut off, for example by a
# restart. It is longer than the slowest possible run of the text model, which
# is two rounds of two requests with two minutes each. In a bundle the time
# starts again with each report.
WRITING_LIMIT = timedelta(minutes=10)
# The same for the built-in text, which takes seconds. When the site is
# restarted while a report is written, its buyer waits this long, not longer.
BUILT_IN_LIMIT = timedelta(minutes=2)
# Stops a report that keeps failing from running up API costs. After the
# pause the buyer can try again, so a long outage never locks a paid order.
MAX_TRIES = 5
TRIES_PAUSE = timedelta(hours=1)
# Longer than checking a few old payments and opening a new one may take.
STARTING_LIMIT = timedelta(minutes=3)

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE,
    product TEXT NOT NULL,  -- the id of a report, or "bundle"
    amount INTEGER NOT NULL,
    birth TEXT NOT NULL,
    created_at TEXT NOT NULL,
    paid_at TEXT,
    starting_since REAL,
    tries INTEGER NOT NULL DEFAULT 0,
    last_try REAL,
    writing_since REAL,
    report TEXT  -- only used before there was a table for reports
);
CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY,
    order_number INTEGER NOT NULL REFERENCES orders (number),
    url TEXT NOT NULL,
    started_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
    order_number INTEGER NOT NULL REFERENCES orders (number),
    report_id TEXT NOT NULL,
    report TEXT NOT NULL,
    PRIMARY KEY (order_number, report_id)
);
"""

# Columns of "orders" that came later. Every file gets them in the same way,
# whether it is new or has been in use for long.
LATER_COLUMNS = {
    "code": "TEXT",  # the order number that people see
    "name": "TEXT NOT NULL DEFAULT ''",
    # What was bought, such as "spouse" or "spouse,career". Kept with the
    # order, so a report added to the shop later does not change old bundles.
    "report_ids": "TEXT NOT NULL DEFAULT ''",
    # What some reports need besides the birth details, such as the partner's
    # (see extras.py). JSON, or empty.
    "extras": "TEXT NOT NULL DEFAULT ''",
    # Gifts (see gifts.py). The order the giver pays has the code to pass on
    # and no birth details. NULL for every other order.
    "gift_code": "TEXT",
    # The order of someone who opened a gift: the number of the gift's order.
    # NULL for every other order.
    "gift_of": "INTEGER",
    # When an unopened gift was refunded. It cannot be opened after that.
    "gift_refunded_at": "TEXT",
    # Packs of report credits (see packs.py). The order the buyer of a pack
    # pays has the code to enter, the number of credits it was bought with,
    # and no birth details. NULL for every other order.
    "pack_code": "TEXT",
    "pack_size": "INTEGER",
    # When a pack was closed, after a refund or because its rules were
    # broken. No credit can be used after that.
    "pack_closed_at": "TEXT",
    # An order paid with one credit of a pack: the number of the pack's
    # order. The buyer ticked the permission box for it (packs.PERMISSION)
    # at its paid_at. NULL for every other order.
    "paid_by_pack": "INTEGER",
    # The referral code of the partner who sent the buyer (referrals.py), or
    # NULL. Only orders that are paid with money save one: not the order of
    # an opened gift, nor one paid with a pack credit.
    "ref_code": "TEXT",
    # The email address that gets the link once the order is paid: with
    # PAYMENT_MODE=manual_link after the owner has checked the payment by
    # hand (manual_pay_page.py), with PayU by itself (paid_mail.py). Deleted
    # when that email is sent, or by the cleanup after KEEP_DAYS. NULL for
    # every other order.
    "mail_to": "TEXT",
    # When that address was given. The cleanup counts its KEEP_DAYS from
    # here, not from the order's date. NULL where there is no address, and
    # for an address saved before this column came (the order's date counts).
    "mail_at": "TEXT",
    # When paid_mail.py last began to send that email. A server runs several
    # copies of the site, and only the one that writes this may send it.
    "mail_tried_at": "TEXT",
    # An order for the rest of the bundle (offers_page.py): the number of
    # the paid order it was made from. The upgrade counts only that order and
    # the upgrades made from it, never other people's orders for the same
    # birth details. NULL for every other order.
    "upgrade_of": "INTEGER",
    # When the owner wrote down that the money of the whole order went back
    # (care.py). Nothing is written for it after that, and it no longer
    # counts as sold. Gifts have gift_refunded_at instead.
    "refunded_at": "TEXT",
    # When the owner deleted the person's details on request (care.py). Only
    # the payment record is left, and the private link is gone.
    "erased_at": "TEXT",
}

# Columns of "payments" that came later, added in the same way.
LATER_PAYMENT_COLUMNS = {
    # What the attempt takes, in paise. NULL for one from before this column.
    # Not named "amount", because queries join this table with "orders".
    "takes": "INTEGER",
    # When our page sent the buyer on to PayU with it (payu_page.py).
    "sent_at": "TEXT",
    # Why it failed, in the payment company's words, or "" if it gave no
    # reason. NULL for one that is not known to have failed.
    "failed_why": "TEXT",
}


class PackPersonLimit(Exception):
    """A pack already paid its most reports for these birth details
    (packs.PER_PERSON)."""


@dataclass(frozen=True)
class Order:
    number: int  # only used inside the program
    code: str  # the order number that people see, such as VA-7K3M-9QX2
    token: str  # the secret part of the private link
    product: str  # the id of a report, "bundle" or an offer (see offers.py)
    amount: int  # in paise
    birth: dict
    name: str  # "" if none was given
    paid: bool
    tries: int
    can_try: bool
    writing: bool
    report_ids: list[str]
    reports: list[Report]  # the finished ones, in the order of report_ids
    # The extra answers, such as {"numbers": {...}}, and the optional ones
    # under "answers", such as {"answers": {"status": "single"}}.
    extras: dict
    # A gift that someone else opens (see gifts.py): the code to pass on.
    gift_code: str = ""
    # True for the order of someone who opened a gift. Paid by the gift.
    from_gift: bool = False
    # A pack of report credits (see packs.py): the code to enter.
    pack_code: str = ""
    # True for an order paid with one credit of a pack.
    from_pack: bool = False
    # The referral code saved with the order (referrals.py), or "".
    ref_code: str = ""
    # True while an email address waits for the link of an order that is
    # paid by hand (manual_pay_page.py). The address itself is not here, so
    # no page can show it.
    mail_waiting: bool = False
    # True if the site stopped while a report was written. Nothing failed, so
    # the order page starts the writing again by itself.
    cut_off: bool = False
    # True once the owner wrote down that the money went back (care.py).
    refunded: bool = False

    @property
    def is_gift(self) -> bool:
        """True for a gift's own order, which the giver pays.

        It has no birth details, so nothing is asked and nothing is written
        for it. The receiver's order asks and gets the reports.
        """
        return bool(self.gift_code)

    @property
    def is_pack(self) -> bool:
        """True for a pack's own order, which the buyer of the pack pays.

        It has no birth details and no reports, so nothing is asked and
        nothing is written for it. Each credit pays an order of its own.
        """
        return bool(self.pack_code)

    @property
    def has_birth(self) -> bool:
        """False for the order of a gift or a pack, which has no birth
        details and for which nothing is asked or written."""
        return not (self.is_gift or self.is_pack)

    @property
    def kinds(self) -> list[ReportType]:
        """The reports that were bought."""
        kinds = []
        for report_id in self.report_ids:
            kind = find_report(report_id)
            if kind is not None:
                kinds.append(kind)
        return kinds

    @property
    def missing(self) -> list[ReportType]:
        """The reports that were bought but are not written yet."""
        finished = [report.report_id for report in self.reports]
        missing = []
        for kind in self.kinds:
            if kind.id not in finished:
                missing.append(kind)
        return missing

    @property
    def needs(self) -> list[str]:
        """What has to be told for the reports, such as ["partner"].

        Nothing for a gift or a pack: the receiver tells it on their own
        order, and so does whoever uses a credit.
        """
        if not self.has_birth:
            return []
        needs = []
        for kind in self.kinds:
            if kind.needs and kind.needs not in needs:
                needs.append(kind.needs)
        return needs

    @property
    def open_needs(self) -> list[str]:
        """What has to be told and is still missing."""
        missing = []
        for need in self.needs:
            if need not in self.extras:
                missing.append(need)
        return missing

    @property
    def ready_to_write(self) -> list[ReportType]:
        """The reports that are not written yet and lack no answers.

        None for a gift or a pack: the reports are written on the orders
        they pay for. None for an order whose money went back.
        """
        if not self.has_birth or self.refunded:
            return []
        ready = []
        for kind in self.missing:
            if not kind.needs or kind.needs in self.extras:
                ready.append(kind)
        return ready

    def is_used(self, need: str) -> bool:
        """True if a finished report was written with these answers."""
        for report in self.reports:
            kind = find_report(report.report_id)
            if kind is not None and kind.needs == need:
                return True
        return False

    def must_wait(self, need: str) -> bool:
        """True if saved answers cannot change now, but can a bit later.

        While reports are being written, the writer may be using the saved
        answers. A first answer can still be saved, because the writer only
        writes the reports whose answers it had when it started.
        """
        if not self.writing:
            return False
        if need not in self.extras:
            return False
        return not self.is_used(need)

    def can_change(self, need: str) -> bool:
        """True until a report was written with these answers."""
        if need not in self.needs:
            return False
        if self.must_wait(need):
            return False
        if self.is_used(need):
            return False
        return True

    # --- Optional questions (see "asks" in vama/reports/base.py) ------------

    @property
    def answers(self) -> dict:
        """The saved optional answers, {question id: value}, or {}."""
        return self.extras.get("answers", {})

    @property
    def questions(self) -> list[str]:
        """The optional questions of the reports bought, each once.

        None for a gift or a pack: they are answered on the orders they pay
        for.
        """
        if not self.has_birth:
            return []
        questions = []
        for kind in self.kinds:
            for question in kind.asks:
                if question not in questions:
                    questions.append(question)
        return questions

    def question_used(self, question: str) -> bool:
        """True if a finished report was written with this answer."""
        for report in self.reports:
            kind = find_report(report.report_id)
            if kind is not None and question in kind.asks:
                return True
        return False

    @property
    def open_questions(self) -> list[str]:
        """The optional questions whose answers can still change.

        That is until a report that asks it is written. While reports are
        being written, the answers must wait too (see extras_page.py), because
        the writer reads them.
        """
        open_ones = []
        for question in self.questions:
            if not self.question_used(question):
                open_ones.append(question)
        return open_ones

    def find_finished(self, report_id: str) -> Report | None:
        """Takes the id of a report. Gives it if it is written, or None."""
        for report in self.reports:
            if report.report_id == report_id:
                return report
        return None

    @property
    def is_done(self) -> bool:
        """True when every report is there."""
        return len(self.reports) == len(self.report_ids)

    @property
    def report(self) -> Report | None:
        """The only or first finished report, or None."""
        if self.reports:
            return self.reports[0]
        return None


@dataclass(frozen=True)
class GiftState:
    """What the giver may know about a gift: whether it was opened or
    refunded. Nothing about the receiver."""
    opened: bool
    refunded: bool


@dataclass(frozen=True)
class PackState:
    """How many credits a pack holds and has used, and whether it was
    closed."""
    size: int
    used: int
    closed: bool

    @property
    def left(self) -> int:
        """How many credits can still be used."""
        return max(0, self.size - self.used)


@dataclass(frozen=True)
class PackUse:
    """One order paid with a credit, as the pack's own page lists it."""
    token: str
    code: str  # the order number that people see
    report_id: str
    name: str  # the name for the report, or ""
    paid_at: str  # ISO time


@dataclass(frozen=True)
class Sale:
    """One paid order, as the owner's page counts it (owner_page.py).

    It holds no birth details, name or answers.
    """
    product: str
    amount: int  # paise; 0 for an opened gift or an order paid by a credit
    paid_at: str  # ISO time
    is_gift: bool  # a gift's own order, which the giver paid
    refunded: bool  # the money went back
    from_gift: bool  # the order of someone who opened a gift
    from_pack: bool  # an order paid with one credit of a pack
    ref_code: str  # or ""


@dataclass(frozen=True)
class HandPayment:
    """An order paid through the owner's fixed link (manual_pay_page.py), as
    the owner's page shows it. It holds no birth details, name or answers.
    """
    code: str  # the order number the buyer writes in the payment note
    product: str
    report_ids: list[str]
    amount: int  # paise
    started_at: str  # ISO time the buyer last pressed Pay
    paid_at: str  # ISO time the owner marked it paid, or ""
    is_gift: bool
    is_pack: bool
    mail_waiting: bool  # an address waits for the link


@dataclass(frozen=True)
class FoundOrder:
    """The little that "Find my report" needs to know about an order."""
    token: str
    birth_date: str  # such as "1995-06-01"
    paid: bool


def unused_code(db: sqlite3.Connection) -> str:
    """Takes a locked database. Gives an order number that is still free."""
    while True:
        code = new_code()
        row = db.execute(
            "SELECT 1 FROM orders WHERE code = ?", (code,)
        ).fetchone()
        if row is None:
            return code


def same_upgrade(
    db: sqlite3.Connection, product: str, amount: int, report_ids: str,
    upgrade_of: int,
) -> str:
    """Takes the database, what an upgrade holds (its product, its price and
    its report ids joined by commas) and the number of the paid order it is
    made from. Gives the token of the newest unpaid order for the very same
    upgrade, or "" if there is none."""
    row = db.execute(
        "SELECT token FROM orders"
        " WHERE upgrade_of = ? AND paid_at IS NULL"
        " AND product = ? AND amount = ? AND report_ids = ?"
        " ORDER BY number DESC LIMIT 1",
        (upgrade_of, product, amount, report_ids),
    ).fetchone()
    if row is None:
        return ""
    return row["token"]


def unused_gift_code(db: sqlite3.Connection) -> str:
    """Takes a locked database. Gives a gift code that is still free."""
    while True:
        code = new_gift_code()
        row = db.execute(
            "SELECT 1 FROM orders WHERE gift_code = ?", (code,)
        ).fetchone()
        if row is None:
            return code


def unused_pack_code(db: sqlite3.Connection) -> str:
    """Takes a locked database. Gives a pack code that is still free."""
    while True:
        code = new_pack_code()
        row = db.execute(
            "SELECT 1 FROM orders WHERE pack_code = ?", (code,)
        ).fetchone()
        if row is None:
            return code


class OrderStore:
    def __init__(
        self, path: Path | str, writing_limit: timedelta = WRITING_LIMIT
    ):
        """Takes the database file path, and how long the writing of one
        report may take before another try may start. Creates or updates
        the tables."""
        self._path = Path(path)
        self._writing_limit = writing_limit
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._open() as db:
            db.executescript(SCHEMA)
        self._update_old_file()

    def _open(self):
        """Gives a database connection to use in a "with" block."""
        return open_database(self._path)

    def _update_old_file(self) -> None:
        """Brings a file from an earlier version up to date.

        It only adds things and never changes or deletes an old report. All of
        it happens together or not at all, and doing it again changes nothing.
        """
        with self._open() as db:
            # Locks the file, so a second process waits until this is done.
            db.execute("BEGIN IMMEDIATE")
            existing = []
            for column in db.execute("PRAGMA table_info(orders)"):
                existing.append(column["name"])
            for name, kind in LATER_COLUMNS.items():
                if name not in existing:
                    db.execute(f"ALTER TABLE orders ADD COLUMN {name} {kind}")
            existing = [column["name"] for column in
                        db.execute("PRAGMA table_info(payments)")]
            for name, kind in LATER_PAYMENT_COLUMNS.items():
                if name not in existing:
                    db.execute(
                        f"ALTER TABLE payments ADD COLUMN {name} {kind}"
                    )
            db.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS orders_code"
                " ON orders (code)"
            )
            # A gift code belongs to one gift, and a gift opens one order.
            # Old orders have NULL in both, which a unique index allows.
            db.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS orders_gift_code"
                " ON orders (gift_code)"
            )
            db.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS orders_gift_of"
                " ON orders (gift_of)"
            )
            # A pack code belongs to one pack. Credits are counted by the
            # orders they paid.
            db.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS orders_pack_code"
                " ON orders (pack_code)"
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS orders_paid_by_pack"
                " ON orders (paid_by_pack)"
            )
            # The owner's page adds up the sales of each referral code.
            db.execute(
                "CREATE INDEX IF NOT EXISTS orders_ref_code"
                " ON orders (ref_code)"
            )

            # Until then, every order was for one report.
            db.execute(
                "UPDATE orders SET report_ids = product WHERE report_ids = ''"
            )
            without_code = db.execute(
                "SELECT number FROM orders WHERE code IS NULL"
            ).fetchall()
            for row in without_code:
                db.execute(
                    "UPDATE orders SET code = ? WHERE number = ?",
                    (unused_code(db), row["number"]),
                )
            db.execute(
                "INSERT OR IGNORE INTO reports"
                " (order_number, report_id, report)"
                " SELECT number, product, report FROM orders"
                " WHERE report IS NOT NULL"
            )

    # --- Finding and making orders -----------------------------------------

    def create(
        self, product: str, amount: int, birth: dict, now: datetime,
        report_ids: list[str] | None = None, name: str = "",
        extras: dict | None = None, ref_code: str = "",
        upgrade_of: int | None = None,
    ) -> str:
        """Takes the details of a new order. Gives its secret token.

        product is the id of a report, of the bundle or of an offer. Without
        report_ids, the reports are those of the report or the bundle. The
        name and the extra answers can be taken over from an earlier order.
        ref_code is an open referral code (referrals.py), or "". upgrade_of
        is the number of the paid order an upgrade is made from, or None.
        New orders are made with create_from (see offers.py).

        An upgrade that was already made from the same paid order, for the
        same reports and price, and is not paid yet is given again instead
        of a second order (see same_upgrade).
        """
        if report_ids is None:
            report_ids = []
            for kind in reports_in(find_product(product)):
                report_ids.append(kind.id)
        extras_text = ""
        if extras:
            extras_text = json.dumps(extras)
        token = secrets.token_urlsafe(24)
        with self._open() as db:
            # Locks the file, so that nobody else can take the same code.
            db.execute("BEGIN IMMEDIATE")
            if upgrade_of is not None:
                # Looked for inside the lock, so two presses at the same
                # moment still make one order.
                again = same_upgrade(
                    db, product, amount, ",".join(report_ids), upgrade_of
                )
                if again:
                    return again
            db.execute(
                "INSERT INTO orders"
                " (token, code, product, report_ids, amount, birth,"
                "  created_at, name, extras, ref_code, upgrade_of)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (token, unused_code(db), product, ",".join(report_ids), amount,
                 json.dumps(birth), now.isoformat(), name, extras_text,
                 ref_code or None, upgrade_of),
            )
        return token

    def create_from(
        self, basket: Basket, birth: dict, now: datetime, name: str = "",
        extras: dict | None = None, ref_code: str = "",
        upgrade_of: int | None = None,
    ) -> str:
        """Takes a basket (see offers.py) and the birth details.

        Gives the token of the new order, which saves the basket's product,
        reports and amount, the referral code if there is one, and for an
        upgrade the number of the order it is made from.
        """
        return self.create(
            basket.product, basket.amount, birth, now,
            report_ids=basket.report_ids, name=name, extras=extras,
            ref_code=ref_code, upgrade_of=upgrade_of,
        )

    def open_upgrade(self, basket: Basket, upgrade_of: int) -> str:
        """Takes the basket of an upgrade and the number of the paid order
        it is made from. Gives the token of the unpaid order that was already
        made for this upgrade, or "" if there is none."""
        with self._open() as db:
            return same_upgrade(
                db, basket.product, basket.amount,
                ",".join(basket.report_ids), upgrade_of,
            )

    def get(self, token: str, now: datetime) -> Order | None:
        """Takes the secret token. Gives the order, or None if it is unknown
        or its details were deleted (care.py)."""
        with self._open() as db:
            row = db.execute(
                "SELECT * FROM orders WHERE token = ? AND erased_at IS NULL",
                (token,),
            ).fetchone()
            if row is None:
                return None
            saved = db.execute(
                "SELECT report_id, report FROM reports WHERE order_number = ?",
                (row["number"],),
            ).fetchall()
        texts = {}
        for line in saved:
            texts[line["report_id"]] = line["report"]
        report_ids = row["report_ids"].split(",")
        reports = []
        for report_id in report_ids:
            if report_id in texts:
                reports.append(Report.from_json(texts[report_id]))

        extras = {}
        if row["extras"]:
            extras = json.loads(row["extras"])
        can_try = True
        if row["tries"] >= MAX_TRIES:
            can_try = row["last_try"] <= (now - TRIES_PAUSE).timestamp()
        writing = False
        if row["writing_since"] is not None:
            oldest = (now - self._writing_limit).timestamp()
            writing = row["writing_since"] > oldest
        # A try that ends, well or badly, takes its claim away.
        cut_off = row["writing_since"] is not None and not writing
        return Order(
            number=row["number"], code=row["code"], token=row["token"],
            product=row["product"], amount=row["amount"],
            birth=json.loads(row["birth"]), name=row["name"],
            paid=row["paid_at"] is not None, tries=row["tries"],
            can_try=can_try, writing=writing, report_ids=report_ids,
            reports=reports, extras=extras,
            gift_code=row["gift_code"] or "",
            from_gift=row["gift_of"] is not None,
            pack_code=row["pack_code"] or "",
            from_pack=row["paid_by_pack"] is not None,
            ref_code=row["ref_code"] or "",
            mail_waiting=row["mail_to"] is not None, cut_off=cut_off,
            refunded=bool(row["refunded_at"] or row["gift_refunded_at"]),
        )

    def get_by_code(self, code: str, now: datetime) -> Order | None:
        """Takes an order number as people see it. Gives the order, or
        None. Only for the owner's pages: the order number alone is not a
        key for buyers."""
        with self._open() as db:
            row = db.execute(
                "SELECT token FROM orders WHERE code = ?", (code,)
            ).fetchone()
        if row is None:
            return None
        return self.get(row["token"], now)

    def paid_for_order(self, order: Order) -> tuple[int, set[str]]:
        """Takes an order. Gives what was paid for it and the reports it
        bought, for the upgrade to all reports (offers_page.py).

        That is the order itself and the paid upgrades made from it: the sum
        of their amounts, in paise, and the ids of their reports. Other
        orders for the same birth details never count, even though the
        birth details are the same text: they may belong to someone else,
        such as the receiver of a gift, an astrologer's client or a parent,
        and counting them would show one person what another bought. An
        order opened from a gift or paid with a pack credit has the amount 0,
        so nothing counts as paid for it. Money that went back does not
        count either.
        """
        with self._open() as db:
            rows = db.execute(
                "SELECT amount, report_ids FROM orders"
                " WHERE paid_at IS NOT NULL AND refunded_at IS NULL"
                " AND (number = :first"
                " OR upgrade_of = :first)",
                {"first": order.number},
            ).fetchall()
        paid = 0
        owned = set()
        for row in rows:
            paid += row["amount"]
            owned.update(row["report_ids"].split(","))
        return paid, owned

    def paid_before(self, order: Order) -> int:
        """Takes the order of an upgrade. Gives what was paid, in paise, for
        the order it is made from and for earlier upgrades of that one: what
        was taken off the price of the bundle. 0 for every other order."""
        with self._open() as db:
            row = db.execute(
                "SELECT SUM(paid.amount) AS paid FROM orders AS upgrade"
                " JOIN orders AS paid ON paid.number = upgrade.upgrade_of"
                " OR (paid.upgrade_of = upgrade.upgrade_of"
                " AND paid.number < upgrade.number)"
                " WHERE upgrade.number = ? AND paid.paid_at IS NOT NULL"
                " AND paid.refunded_at IS NULL",
                (order.number,),
            ).fetchone()
        return row["paid"] or 0

    def find_by_code(self, code: str) -> FoundOrder | None:
        """Takes an order number as people see it. Gives the order, or None."""
        with self._open() as db:
            row = db.execute(
                "SELECT token, birth, paid_at FROM orders WHERE code = ?",
                (code,),
            ).fetchone()
        if row is None:
            return None
        # A gift's own order has no birth details, so no date matches it.
        return FoundOrder(
            token=row["token"],
            birth_date=json.loads(row["birth"]).get("local_time", "")[:10],
            paid=row["paid_at"] is not None,
        )

    def sales(self) -> list[Sale]:
        """Gives every paid order for the owner's page, the oldest first.

        Only what is needed to add up sales is read: no birth details, names
        or answers.
        """
        with self._open() as db:
            rows = db.execute(
                "SELECT product, amount, paid_at, gift_code, gift_of,"
                " COALESCE(refunded_at, gift_refunded_at) AS back_at,"
                " paid_by_pack, ref_code FROM orders"
                " WHERE paid_at IS NOT NULL ORDER BY paid_at, number"
            ).fetchall()
        sales = []
        for row in rows:
            sales.append(Sale(
                product=row["product"], amount=row["amount"],
                paid_at=row["paid_at"],
                is_gift=row["gift_code"] is not None,
                refunded=row["back_at"] is not None,
                from_gift=row["gift_of"] is not None,
                from_pack=row["paid_by_pack"] is not None,
                ref_code=row["ref_code"] or "",
            ))
        return sales

    # --- Gifts (see gifts.py) ----------------------------------------------

    def create_gift(
        self, basket: Basket, now: datetime, ref_code: str = ""
    ) -> str:
        """Takes the basket of a gift and the referral code, or "". Gives
        the token of the giver's order.

        The order has no birth details (an empty JSON object) and a new gift
        code. It is paid like any other order.
        """
        token = secrets.token_urlsafe(24)
        with self._open() as db:
            # Locks the file, so that nobody else can take the same codes.
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "INSERT INTO orders"
                " (token, code, product, report_ids, amount, birth,"
                "  created_at, gift_code, ref_code)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (token, unused_code(db), basket.product,
                 ",".join(basket.report_ids), basket.amount, json.dumps({}),
                 now.isoformat(), unused_gift_code(db), ref_code or None),
            )
        return token

    def find_gift(self, code: str, now: datetime) -> Order | None:
        """Takes a gift code as it is saved. Gives the gift's order, or
        None."""
        with self._open() as db:
            row = db.execute(
                "SELECT token FROM orders WHERE gift_code = ?", (code,)
            ).fetchone()
        if row is None:
            return None
        return self.get(row["token"], now)

    def gift_state(self, gift: Order) -> GiftState:
        """Takes a gift's order. Gives whether it was opened or refunded."""
        with self._open() as db:
            row = db.execute(
                "SELECT gift_refunded_at,"
                " EXISTS (SELECT 1 FROM orders AS opened"
                "         WHERE opened.gift_of = orders.number) AS opened"
                " FROM orders WHERE number = ?",
                (gift.number,),
            ).fetchone()
        return GiftState(
            opened=bool(row["opened"]),
            refunded=row["gift_refunded_at"] is not None,
        )

    def open_gift(
        self, gift: Order, birth: dict, now: datetime, name: str = ""
    ) -> str | None:
        """Takes a gift's order, the receiver's birth details and name.

        Gives the token of the receiver's new order, which is paid by the
        gift and has the gift's reports. Gives None if the gift is not paid,
        was refunded or was already opened: a gift opens once.
        """
        token = secrets.token_urlsafe(24)
        with self._open() as db:
            # Locks the file, so that two people cannot open one gift.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT product, report_ids FROM orders"
                " WHERE number = ? AND gift_code IS NOT NULL"
                " AND paid_at IS NOT NULL AND gift_refunded_at IS NULL"
                " AND NOT EXISTS (SELECT 1 FROM orders AS opened"
                "                 WHERE opened.gift_of = orders.number)",
                (gift.number,),
            ).fetchone()
            if row is None:
                return None
            # The amount is 0: the receiver pays nothing, so their order
            # offers no upgrade (see paid_for_order).
            db.execute(
                "INSERT INTO orders"
                " (token, code, product, report_ids, amount, birth,"
                "  created_at, paid_at, name, gift_of)"
                " VALUES (?, ?, ?, ?, 0, ?, ?, ?, ?, ?)",
                (token, unused_code(db), row["product"], row["report_ids"],
                 json.dumps(birth), now.isoformat(), now.isoformat(), name,
                 gift.number),
            )
        return token

    def refund_gift(self, code: str, now: datetime) -> bool:
        """Takes a gift code. Closes the gift if it is paid and unopened.

        Gives True if it was closed. The money itself is refunded with the
        payment company.
        """
        with self._open() as db:
            return db.execute(
                "UPDATE orders SET gift_refunded_at = ?"
                " WHERE gift_code = ? AND paid_at IS NOT NULL"
                " AND gift_refunded_at IS NULL"
                " AND NOT EXISTS (SELECT 1 FROM orders AS opened"
                "                 WHERE opened.gift_of = orders.number)",
                (now.isoformat(), code),
            ).rowcount == 1

    # --- Packs of report credits (see packs.py) ------------------------------

    def create_pack(
        self, basket: Basket, size: int, now: datetime, ref_code: str = ""
    ) -> str:
        """Takes the basket of a pack, its number of credits and the
        referral code, or "". Gives the token of the pack's order.

        The order has no birth details (an empty JSON object), a new pack
        code and the number of credits. Its report_ids is the pack's id, as
        a file update would set it (see _update_old_file). It is paid like
        any other order.
        """
        token = secrets.token_urlsafe(24)
        with self._open() as db:
            # Locks the file, so that nobody else can take the same codes.
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "INSERT INTO orders"
                " (token, code, product, report_ids, amount, birth,"
                "  created_at, pack_code, pack_size, ref_code)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (token, unused_code(db), basket.product, basket.product,
                 basket.amount, json.dumps({}), now.isoformat(),
                 unused_pack_code(db), size, ref_code or None),
            )
        return token

    def find_pack(self, code: str, now: datetime) -> Order | None:
        """Takes a pack code as it is saved. Gives the pack's order, or
        None."""
        with self._open() as db:
            row = db.execute(
                "SELECT token FROM orders WHERE pack_code = ?", (code,)
            ).fetchone()
        if row is None:
            return None
        return self.get(row["token"], now)

    def pack_state(self, pack: Order) -> PackState:
        """Takes a pack's order. Gives its credits and whether it is
        closed."""
        with self._open() as db:
            row = db.execute(
                "SELECT pack_size, pack_closed_at,"
                " (SELECT COUNT(*) FROM orders AS used"
                "  WHERE used.paid_by_pack = orders.number) AS used"
                " FROM orders WHERE number = ?",
                (pack.number,),
            ).fetchone()
        return PackState(
            size=row["pack_size"] or 0, used=row["used"],
            closed=row["pack_closed_at"] is not None,
        )

    def pack_uses(self, pack: Order) -> list[PackUse]:
        """Takes a pack's order. Gives the orders its credits paid, newest
        first, without those whose details were deleted."""
        with self._open() as db:
            rows = db.execute(
                "SELECT token, code, report_ids, name, paid_at FROM orders"
                " WHERE paid_by_pack = ? AND erased_at IS NULL"
                " ORDER BY number DESC",
                (pack.number,),
            ).fetchall()
        uses = []
        for row in rows:
            uses.append(PackUse(
                token=row["token"], code=row["code"],
                report_id=row["report_ids"], name=row["name"],
                paid_at=row["paid_at"],
            ))
        return uses

    def use_pack(
        self, pack: Order, order: Order, basket: Basket, now: datetime,
        name: str = "", per_person: int = 0,
    ) -> str | None:
        """Takes a pack, the unpaid order to pay with one of its credits,
        the basket of the new order (offers.credit_basket) and the name.

        Gives the token of a new order with the same birth details and
        answers, paid by the pack. Gives None if the pack is not paid, is
        closed or has no credit left. Raises PackPersonLimit if per_person
        is more than 0 and the pack already paid that many reports for the
        same birth details. The order it came from stays as it was, so a
        payment already open for it never changes.
        """
        token = secrets.token_urlsafe(24)
        with self._open() as db:
            # Locks the file, so that two orders cannot take the last credit.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT 1 FROM orders"
                " WHERE number = ? AND pack_code IS NOT NULL"
                " AND paid_at IS NOT NULL AND pack_closed_at IS NULL"
                " AND (SELECT COUNT(*) FROM orders AS used"
                "      WHERE used.paid_by_pack = orders.number) < pack_size",
                (pack.number,),
            ).fetchone()
            if row is None:
                return None
            # The birth details and answers as they are saved, so that the
            # report is made from exactly what was checked for the order.
            saved = db.execute(
                "SELECT birth, extras FROM orders WHERE number = ?",
                (order.number,),
            ).fetchone()
            if per_person > 0:
                same = db.execute(
                    "SELECT COUNT(*) FROM orders"
                    " WHERE paid_by_pack = ? AND birth = ?",
                    (pack.number, saved["birth"]),
                ).fetchone()[0]
                if same >= per_person:
                    raise PackPersonLimit()
            db.execute(
                "INSERT INTO orders"
                " (token, code, product, report_ids, amount, birth,"
                "  created_at, paid_at, name, extras, paid_by_pack)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (token, unused_code(db), basket.product,
                 ",".join(basket.report_ids), basket.amount,
                 saved["birth"], now.isoformat(), now.isoformat(), name,
                 saved["extras"], pack.number),
            )
        return token

    def close_pack(self, code: str, now: datetime) -> bool:
        """Takes a pack code. Closes the pack if it is paid and still open.

        Gives True if it was closed. Orders it already paid stay as they
        are. A refund itself is made with the payment company.
        """
        with self._open() as db:
            return db.execute(
                "UPDATE orders SET pack_closed_at = ?"
                " WHERE pack_code = ? AND paid_at IS NOT NULL"
                " AND pack_closed_at IS NULL",
                (now.isoformat(), code),
            ).rowcount == 1

    def set_name(self, order: Order, name: str) -> None:
        """Saves the name for the report, unless the order is paid."""
        with self._open() as db:
            db.execute(
                "UPDATE orders SET name = ?"
                " WHERE number = ? AND paid_at IS NULL",
                (name, order.number),
            )

    def set_extra(self, order: Order, need: str, answers: dict) -> None:
        """Saves the answers for one kind of need, such as "partner"."""
        with self._open() as db:
            # Locks the file, so that two answers at once are both kept.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT extras FROM orders WHERE number = ?", (order.number,)
            ).fetchone()
            extras = {}
            if row["extras"]:
                extras = json.loads(row["extras"])
            extras[need] = answers
            db.execute(
                # With new answers, the tries are counted from the start.
                "UPDATE orders SET extras = ?, tries = 0 WHERE number = ?",
                (json.dumps(extras), order.number),
            )

    def set_answers(self, order: Order, answers: dict) -> None:
        """Saves optional answers, {question id: value or None}.

        A question given None is taken out. Questions not given keep their
        saved answer, such as one whose report is already written. Unlike
        set_extra, the tries are not counted again: these answers never hold
        a report back.
        """
        with self._open() as db:
            # Locks the file, so that two answers at once are both kept.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT extras FROM orders WHERE number = ?", (order.number,)
            ).fetchone()
            extras = {}
            if row["extras"]:
                extras = json.loads(row["extras"])
            saved = extras.get("answers", {})
            for question, value in answers.items():
                if value is None:
                    saved.pop(question, None)
                else:
                    saved[question] = value
            extras["answers"] = saved
            if not saved:
                del extras["answers"]
            db.execute(
                "UPDATE orders SET extras = ? WHERE number = ?",
                (json.dumps(extras), order.number),
            )

    # --- Payments ----------------------------------------------------------

    def claim_starting(self, order: Order, now: datetime) -> bool:
        """True for one caller at a time, so two tabs open one payment."""
        with self._open() as db:
            return db.execute(
                "UPDATE orders SET starting_since = ? WHERE number = ?"
                " AND (starting_since IS NULL OR starting_since <= ?)",
                (now.timestamp(), order.number,
                 (now - STARTING_LIMIT).timestamp()),
            ).rowcount == 1

    def finish_starting(self, order: Order, claimed: datetime) -> None:
        """Let the next caller open a payment. Takes the claim's own time."""
        with self._open() as db:
            db.execute(
                "UPDATE orders SET starting_since = NULL"
                " WHERE number = ? AND starting_since = ?",
                (order.number, claimed.timestamp()),
            )

    def add_payment(
        self, order: Order, checkout: Checkout, now: datetime
    ) -> None:
        """Remember a payment that was started for this order, with the
        amount it takes (checkout.amount)."""
        with self._open() as db:
            db.execute(
                "INSERT INTO payments"
                " (id, order_number, url, started_at, takes)"
                " VALUES (?, ?, ?, ?, ?)",
                (checkout.payment_id, order.number, checkout.url,
                 now.isoformat(), checkout.amount),
            )

    def checkouts(self, order: Order) -> list[Checkout]:
        """Payments started for this order, newest first."""
        with self._open() as db:
            return [
                Checkout(row["id"], row["url"], row["takes"],
                         row["sent_at"] is not None)
                for row in db.execute(
                    "SELECT id, url, takes, sent_at FROM payments"
                    " WHERE order_number = ? ORDER BY rowid DESC",
                    (order.number,),
                )
            ]

    def mark_sent(self, payment_id: str, now: datetime) -> None:
        """Takes a payment id. Remembers that our page sent the buyer on to
        the payment company with it. The first time is kept."""
        with self._open() as db:
            db.execute(
                "UPDATE payments SET sent_at = ?"
                " WHERE id = ? AND sent_at IS NULL",
                (now.isoformat(), payment_id),
            )

    def note_failure(self, payment_id: str, reason: str) -> None:
        """Takes the id of a payment that failed, and why (or "")."""
        with self._open() as db:
            db.execute(
                "UPDATE payments SET failed_why = ?"
                " WHERE id = ? AND failed_why IS NOT ?",
                (reason, payment_id, reason),
            )

    def last_failure(self, order: Order) -> str:
        """Gives why the newest payment of the order failed, or ""."""
        with self._open() as db:
            row = db.execute(
                "SELECT failed_why FROM payments WHERE order_number = ?"
                " ORDER BY rowid DESC LIMIT 1", (order.number,),
            ).fetchone()
        return (row and row["failed_why"]) or ""

    def failures_since(self, oldest: datetime) -> list[tuple[str, int, int]]:
        """Takes a time. Gives each reason why payments started since then
        failed, how often, and how many of these orders were paid later. The
        most frequent comes first."""
        with self._open() as db:
            return [
                (row["failed_why"], row["times"], row["saved"])
                for row in db.execute(
                    "SELECT failed_why, COUNT(*) AS times,"
                    " COUNT(DISTINCT CASE WHEN paid_at IS NOT NULL"
                    " THEN number END) AS saved"
                    " FROM payments JOIN orders ON order_number = number"
                    " WHERE failed_why IS NOT NULL AND started_at >= ?"
                    " GROUP BY failed_why ORDER BY times DESC, failed_why",
                    (oldest.isoformat(),),
                )
            ]

    def unpaid_since(self, oldest: datetime) -> list[tuple[str, datetime]]:
        """Takes a time. Gives the unpaid orders with a payment started
        since then: the token and when the newest payment was started."""
        with self._open() as db:
            return [
                (row["token"], datetime.fromisoformat(row["started"]))
                for row in db.execute(
                    "SELECT token, MAX(started_at) AS started FROM orders"
                    " JOIN payments ON order_number = number"
                    " WHERE paid_at IS NULL AND started_at >= ?"
                    " GROUP BY number", (oldest.isoformat(),)
                )
            ]

    def paid_with_more_tries(
        self, oldest: datetime
    ) -> list[tuple[str, datetime]]:
        """Takes a time. Gives the paid orders for which the buyer was sent to
        the payment company more than once since then: the token and when the
        newest payment was started. Both payments may have gone through."""
        with self._open() as db:
            return [
                (row["token"], datetime.fromisoformat(row["started"]))
                for row in db.execute(
                    "SELECT token, MAX(started_at) AS started FROM orders"
                    " JOIN payments ON order_number = number"
                    " WHERE paid_at IS NOT NULL AND erased_at IS NULL"
                    " AND sent_at IS NOT NULL"
                    " GROUP BY number"
                    " HAVING COUNT(*) > 1 AND MAX(started_at) >= ?",
                    (oldest.isoformat(),),
                )
            ]

    def token_for_payment(self, payment_id: str) -> str | None:
        """Takes a payment id. Gives the token of its order, or None."""
        with self._open() as db:
            row = db.execute(
                "SELECT token FROM orders JOIN payments"
                " ON order_number = number WHERE id = ?", (payment_id,)
            ).fetchone()
        return row and row["token"]

    def mark_paid(self, order: Order, now: datetime) -> bool:
        """Record that the order is paid. The first time is kept.

        Gives True only the first time, so a payment is counted once.
        """
        with self._open() as db:
            return db.execute(
                "UPDATE orders SET paid_at = ?"
                " WHERE number = ? AND paid_at IS NULL",
                (now.isoformat(), order.number),
            ).rowcount == 1

    # --- Payments checked by hand (manual_pay_page.py) --------------------

    def by_hand(self, prefix: str, paid: bool) -> list[HandPayment]:
        """Takes the start of the payment ids of the owner's link, and
        whether the paid or the unpaid orders are wanted. Gives the orders
        with such a payment, the newest payment first.

        Only what the owner needs to find a payment is read: no birth
        details, names or answers.
        """
        paid_test = "IS NOT NULL" if paid else "IS NULL"
        with self._open() as db:
            rows = db.execute(
                "SELECT code, product, report_ids, amount, paid_at,"
                " gift_code, pack_code, mail_to,"
                " MAX(payments.started_at) AS started_at"
                " FROM orders JOIN payments ON order_number = number"
                f" WHERE paid_at {paid_test}"
                " AND substr(payments.id, 1, ?) = ?"
                " GROUP BY number ORDER BY started_at DESC, number DESC",
                (len(prefix), prefix),
            ).fetchall()
        found = []
        for row in rows:
            found.append(HandPayment(
                code=row["code"], product=row["product"],
                report_ids=row["report_ids"].split(","),
                amount=row["amount"], started_at=row["started_at"],
                paid_at=row["paid_at"] or "",
                is_gift=row["gift_code"] is not None,
                is_pack=row["pack_code"] is not None,
                mail_waiting=row["mail_to"] is not None,
            ))
        return found

    def set_mail_to(self, order: Order, address: str, now: datetime) -> bool:
        """Saves the address that gets the link once the order is paid, and
        the time it was given. Gives False if the order is
        already paid."""
        with self._open() as db:
            return db.execute(
                "UPDATE orders SET mail_to = ?, mail_at = ?,"
                " mail_tried_at = NULL"
                " WHERE number = ? AND paid_at IS NULL",
                (address, now.isoformat(), order.number),
            ).rowcount == 1

    def mail_to(self, order: Order) -> str:
        """Gives the address waiting for the link of the order, or ""."""
        with self._open() as db:
            row = db.execute(
                "SELECT mail_to FROM orders WHERE number = ?",
                (order.number,),
            ).fetchone()
        return (row and row["mail_to"]) or ""

    def paid_with_address(self) -> list[tuple[str, datetime, str | None]]:
        """Gives the paid orders whose link still has to be sent to an
        address (paid_mail.py): the token, when each was paid, and when the
        email was last tried, as it is saved, or None."""
        with self._open() as db:
            return [
                (row["token"], datetime.fromisoformat(row["paid_at"]),
                 row["mail_tried_at"])
                for row in db.execute(
                    "SELECT token, paid_at, mail_tried_at FROM orders"
                    " WHERE mail_to IS NOT NULL AND paid_at IS NOT NULL"
                    " AND refunded_at IS NULL AND erased_at IS NULL"
                    " ORDER BY paid_at"
                )
            ]

    def claim_mail(self, token: str, last: str | None, now: datetime) -> bool:
        """Takes an order from paid_with_address with its last try. True for
        one caller only, who must then send the email."""
        with self._open() as db:
            return db.execute(
                "UPDATE orders SET mail_tried_at = ?"
                " WHERE token = ? AND mail_to IS NOT NULL"
                " AND mail_tried_at IS ?",
                (now.isoformat(), token, last),
            ).rowcount == 1

    def forget_mail_to(self, order: Order) -> None:
        """Deletes the address of the order, after its email was sent."""
        with self._open() as db:
            db.execute(
                "UPDATE orders SET mail_to = NULL, mail_at = NULL,"
                " mail_tried_at = NULL"
                " WHERE number = ?",
                (order.number,),
            )

    # --- Writing the reports -----------------------------------------------

    def claim_writing(self, order: Order, now: datetime) -> bool:
        """True for one caller only, who must then write what is missing."""
        moment = now.timestamp()
        pause_over = (now - TRIES_PAUSE).timestamp()
        with self._open() as db:
            return db.execute(
                "UPDATE orders SET writing_since = ?, last_try = ?,"
                " tries = CASE WHEN tries < ? THEN tries + 1 ELSE 1 END"
                " WHERE number = ? AND paid_at IS NOT NULL"
                " AND gift_code IS NULL AND pack_code IS NULL"
                " AND refunded_at IS NULL AND erased_at IS NULL"
                " AND (SELECT COUNT(*) FROM reports"
                "      WHERE order_number = orders.number) < ?"
                " AND (tries < ? OR last_try <= ?)"
                " AND (writing_since IS NULL OR writing_since <= ?)",
                (moment, moment, MAX_TRIES, order.number,
                 len(order.report_ids), MAX_TRIES, pause_over,
                 (now - self._writing_limit).timestamp()),
            ).rowcount == 1

    def save_report(self, order: Order, report: Report) -> None:
        """Saves one finished report. One that is already there is kept, and
        nothing is saved if the details were deleted in the meantime."""
        with self._open() as db:
            db.execute(
                "INSERT OR IGNORE INTO reports"
                " (order_number, report_id, report)"
                " SELECT number, ?, ? FROM orders"
                " WHERE number = ? AND erased_at IS NULL",
                (report.report_id, report.to_json(), order.number),
            )

    def renew_writing(
        self, order: Order, claimed: datetime, now: datetime
    ) -> bool:
        """Gives the writer more time for the next report of a bundle.

        Takes the time of the claim and the new time. False means that the
        claim ran out and someone else is writing now.
        """
        with self._open() as db:
            return db.execute(
                "UPDATE orders SET writing_since = ?"
                " WHERE number = ? AND writing_since = ?",
                (now.timestamp(), order.number, claimed.timestamp()),
            ).rowcount == 1

    def finish_writing(self, order: Order, claimed: datetime) -> None:
        """Ends this claim, but not a newer one by someone else."""
        with self._open() as db:
            db.execute(
                "UPDATE orders SET writing_since = NULL"
                " WHERE number = ? AND writing_since = ?",
                (order.number, claimed.timestamp()),
            )
