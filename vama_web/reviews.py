"""Reviews by people who bought a report, kept in the orders' SQLite file.

Only the private page of a paid order can send one, for a report that is
finished, and one per report. The owner looks at each review before the site
shows it (reviews_page.py). Few stars are never a reason to leave one out: the
only reasons are those in REASONS, the page with all reviews names them, and
it says how many reviews were left out. This follows the ideas of the Indian
standard IS 19000:2022 on online reviews: real buyers, no choosing by the
number of stars, and the rules open to everybody.

A review from an order that was paid with a pretend payment is marked as a
test. The site shows those only while it runs in test mode itself.
"""

import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .database import open_database

MOST_STARS = 5
LONGEST_WORDS = 600
LONGEST_ANSWER = 400
# An average of one or two reviews says nothing, so it is not shown.
AVERAGE_FROM = 3

WAITING, SHOWN, HIDDEN = "waiting", "shown", "hidden"

STAR_WORDS = {5: "Very good", 4: "Good", 3: "All right", 2: "Weak", 1: "Poor"}

# The only reasons to leave a review out.
REASONS = {
    "personal": "It has personal details, such as a phone number or a "
                "birth date.",
    "insult": "It has insults or threats.",
    "other": "It is not about the report or this site.",
    "advert": "It is advertising.",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS reviews (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number INTEGER NOT NULL REFERENCES orders (number),
    report_id TEXT NOT NULL,
    stars INTEGER NOT NULL,
    words TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL DEFAULT '',  -- the one to show, "" for none
    written_at TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'waiting',  -- waiting, shown or hidden
    reason TEXT NOT NULL DEFAULT '',  -- a key of REASONS if hidden
    answer TEXT NOT NULL DEFAULT '',  -- the owner's public answer
    is_test INTEGER NOT NULL DEFAULT 0,
    UNIQUE (order_number, report_id)
);
"""

STARS_MISSING = "Please choose one to five stars."
WORDS_PRIVATE = (
    "Please leave out phone numbers, email addresses and links, because "
    "everybody can read this."
)
# Nine or more digits, also with spaces or dashes between them. A date such as
# 24.12.2026 has eight.
PHONE_SHAPE = re.compile(r"\d(?:[ .()/-]{0,2}\d){8,}")
LINK_SHAPE = re.compile(r"https?:|www\.|\S@\S|\w\.(?:com|in|net|org)\b", re.I)


@dataclass(frozen=True)
class Review:
    number: int
    report_id: str
    stars: int
    words: str
    name: str
    written_at: datetime
    state: str
    reason: str
    answer: str


@dataclass(frozen=True)
class Rating:
    """How many reviews are shown for one report, or for all, and their
    stars added up."""
    count: int = 0
    stars: int = 0

    @property
    def average(self) -> str:
        """Gives the average such as "4.6", or "" if there are too few."""
        if self.count < AVERAGE_FROM:
            return ""
        # Rounded down, so that 4.96 does not turn into a perfect 5.0.
        tenths = self.stars * 10 // self.count
        return f"{tenths // 10}.{tenths % 10}"


def read_stars(typed: str) -> int:
    """Takes the chosen stars. Gives 1 to 5, or 0 for anything else."""
    if typed in {str(number) for number in STAR_WORDS}:
        return int(typed)
    return 0


def read_words(typed: str, longest: int = LONGEST_WORDS) -> tuple[str, str]:
    """Takes the typed words. Gives the words to save and an error, or "".

    No words at all are fine. Line breaks become spaces.
    """
    words = " ".join(typed.split())
    if len(words) > longest:
        return "", f"Please keep your words to {longest} letters."
    if PHONE_SHAPE.search(words) or LINK_SHAPE.search(words):
        return "", WORDS_PRIVATE
    return words, ""


def review_from(row: sqlite3.Row) -> Review:
    """Takes a row of the table. Gives the review."""
    return Review(
        number=row["number"], report_id=row["report_id"], stars=row["stars"],
        words=row["words"], name=row["name"],
        written_at=datetime.fromisoformat(row["written_at"]),
        state=row["state"], reason=row["reason"], answer=row["answer"],
    )


class ReviewStore:
    def __init__(self, path: Path | str):
        """Takes the database file of the orders. Creates the table."""
        self._path = Path(path)
        with self._open() as db:
            db.executescript(SCHEMA)

    def _open(self):
        """Gives a database connection to use in a "with" block."""
        return open_database(self._path)

    # --- The buyer ---------------------------------------------------------

    def find(self, order_number: int, report_id: str) -> Review | None:
        """Takes an order and one of its reports. Gives its review."""
        with self._open() as db:
            row = db.execute(
                "SELECT * FROM reviews"
                " WHERE order_number = ? AND report_id = ?",
                (order_number, report_id),
            ).fetchone()
        return review_from(row) if row else None

    def save(
        self, order_number: int, report_id: str, stars: int, words: str,
        name: str, now: datetime,
    ) -> None:
        """Saves the review of one report. It waits for the owner's look.

        A second one for the same report takes the place of the first, and
        is looked at again.
        """
        with self._open() as db:
            db.execute(
                "INSERT INTO reviews (order_number, report_id, stars, words,"
                " name, written_at, is_test)"
                " VALUES (:order, :report, :stars, :words, :name, :now,"
                # Paid with a pretend payment: the order itself, or the gift
                # or pack behind it.
                " EXISTS (SELECT 1 FROM payments JOIN orders"
                "  ON payments.order_number IN"
                "  (orders.number, orders.gift_of, orders.paid_by_pack)"
                "  WHERE orders.number = :order"
                "  AND substr(payments.id, 1, 5) = 'test_'))"
                " ON CONFLICT (order_number, report_id) DO UPDATE SET"
                " stars = :stars, words = :words, name = :name,"
                " written_at = :now, state = 'waiting', reason = '',"
                " answer = ''",
                {"order": order_number, "report": report_id, "stars": stars,
                 "words": words, "name": name, "now": now.isoformat()},
            )

    def delete(self, order_number: int, report_id: str) -> None:
        """Takes an order and one of its reports. Deletes its review."""
        with self._open() as db:
            db.execute(
                "DELETE FROM reviews"
                " WHERE order_number = ? AND report_id = ?",
                (order_number, report_id),
            )

    # --- Every visitor -----------------------------------------------------

    def ratings(self, is_test: bool) -> dict[str, Rating]:
        """Takes whether test reviews are wanted. Gives the shown reviews
        added up, by report id."""
        with self._open() as db:
            return {
                row["report_id"]: Rating(row["count"], row["stars"])
                for row in db.execute(
                    "SELECT report_id, COUNT(*) AS count, SUM(stars) AS stars"
                    " FROM reviews WHERE state = 'shown' AND is_test = ?"
                    " GROUP BY report_id", (is_test,),
                )
            }

    def shown(
        self, is_test: bool, report_id: str = "", most: int = 20,
        skip: int = 0, with_words: bool = False,
    ) -> list[Review]:
        """Gives the shown reviews, the newest first, never the best first.

        Takes whether test reviews are wanted, one report or "" for all, how
        many at most, how many to skip and whether they must have words.
        """
        with self._open() as db:
            return [review_from(row) for row in db.execute(
                "SELECT * FROM reviews WHERE state = 'shown'"
                " AND is_test = ? AND (? = '' OR report_id = ?)"
                " AND (NOT ? OR words != '')"
                " ORDER BY written_at DESC, number DESC LIMIT ? OFFSET ?",
                (is_test, report_id, report_id, with_words, most, skip),
            )]

    # --- The owner ---------------------------------------------------------

    def in_state(self, state: str, is_test: bool, most: int) -> list[Review]:
        """Takes a state. Gives its reviews, the newest first."""
        with self._open() as db:
            return [review_from(row) for row in db.execute(
                "SELECT * FROM reviews WHERE state = ? AND is_test = ?"
                " ORDER BY written_at DESC, number DESC LIMIT ?",
                (state, is_test, most),
            )]

    def count(self, state: str, is_test: bool) -> int:
        """Takes a state. Gives how many reviews are in it."""
        with self._open() as db:
            return db.execute(
                "SELECT COUNT(*) FROM reviews"
                " WHERE state = ? AND is_test = ?", (state, is_test),
            ).fetchone()[0]

    def show(self, number: int, written_at: str, answer: str = "") -> bool:
        """Takes a review, the time at which the words were written that the
        owner has read, and the owner's answer, or "". Shows both on the site.
        Gives False if there is no such review with these words."""
        return self._decide(number, written_at, SHOWN, "", answer)

    def hide(self, number: int, written_at: str, reason: str) -> bool:
        """Takes a review, as show does, and a key of REASONS. Leaves the
        review out."""
        if reason not in REASONS:
            raise ValueError(f"No such reason: {reason}")
        return self._decide(number, written_at, HIDDEN, reason, "")

    def _decide(
        self, number: int, written_at: str, state: str, reason: str,
        answer: str,
    ) -> bool:
        """Saves what the owner chose. Gives False if the review is gone, or
        if the buyer has changed it since the owner's page was opened: words
        that nobody has read must not appear on the site."""
        with self._open() as db:
            return db.execute(
                "UPDATE reviews SET state = ?, reason = ?, answer = ?"
                " WHERE number = ? AND written_at = ?",
                (state, reason, answer, number, written_at),
            ).rowcount == 1
