"""Opening the one SQLite file that holds charts, orders and reports.

Every connection uses these settings, which let many visitors read while one
writes:
- journal_mode=WAL: readers never wait for the writer, and the writer never
  waits for readers. It is stored in the file, so it stays on for good. Back
  the file up with scripts/backup_database.py, not by copying it alone: the
  newest changes may still be in orders.db-wal next to it.
- synchronous=NORMAL: with WAL this is safe after a crash of the site. Only a
  power cut can lose the last moment of changes, never break the file.
- busy_timeout: a writer that finds another writer busy waits up to
  BUSY_SECONDS instead of failing at once.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

BUSY_SECONDS = 15


def apply_settings(db: sqlite3.Connection) -> None:
    """Takes a new connection. Turns on WAL and the settings above."""
    db.execute(f"PRAGMA busy_timeout = {BUSY_SECONDS * 1000}")
    mode = db.execute("PRAGMA journal_mode").fetchone()[0]
    if mode.lower() != "wal":
        try:
            db.execute("PRAGMA journal_mode = WAL")
        except sqlite3.OperationalError:
            # Switching needs the file to itself, and SQLite does not wait
            # for that. Another connection is using it now, and the next
            # connection switches it. This one works in the old mode.
            pass
    db.execute("PRAGMA synchronous = NORMAL")


@contextmanager
def open_database(path: Path) -> Iterator[sqlite3.Connection]:
    """Takes the file path. Gives a connection to use in a "with" block.

    Changes are saved at the end of the block, or undone after an error.
    """
    db = sqlite3.connect(path, timeout=BUSY_SECONDS)
    db.row_factory = sqlite3.Row
    try:
        apply_settings(db)
        with db:
            yield db
    finally:
        db.close()
