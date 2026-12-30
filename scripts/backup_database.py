# SPDX-License-Identifier: AGPL-3.0-or-later
"""Make a safe copy of the database while the site keeps running.

    python scripts/backup_database.py instance/orders.db backups/

The database uses WAL (see vama_web/database.py), so the newest changes may
still be in orders.db-wal. Copying orders.db alone can miss them or catch a
half-written moment. SQLite's own backup copies a consistent state, also
while visitors are buying.

The copy is named orders-YYYY-MM-DD-HHMM.db. Copies older than --keep-days
(default 14) in the same folder are deleted, and of the days before
yesterday only the last copy of each day stays. Birth details are in the copy,
so keep the backup folder as private as the database itself.

Birth details must not stay in a backup after the site has deleted them
(DPDP; the privacy page promises when they go). So each copy is cleaned
before it is kept:
- The cleanup of vama_web/cleanup.py runs on the copy as if it were already
  the day the copy itself is deleted (--keep-days and one day more). So the
  copy holds no free kundli, no partner details of an unpaid order and
  nothing else that the site deletes before the copy is gone.
- Email addresses that wait for an order link (mail_to) are left out
  altogether, because the buyer can delete one at any moment.
- The copy is then rebuilt (VACUUM), so the deleted rows are not left in
  its free pages.

After deleting an order or a kundli by hand, on request, run it once with
--after-deletion: it makes a new copy and deletes every older one, so the
deleted details are in no backup (see DEPLOY.md, "Deleting details on
request"). Details deleted with the button on /owner/orders need no such
run: the next copy finds out by itself and deletes the copies from before.
"""

import argparse
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vama_web.cleanup import delete_old_charts  # noqa: E402

DEFAULT_KEEP_DAYS = 14
# A daily timer does not start at the same second each day, so a copy may
# be deleted up to a day after it is keep_days old.
TIMER_SLACK = timedelta(days=1)
# Today and yesterday keep all their copies, older days only the last one.
WHOLE_DAYS = 2
# The files SQLite keeps beside a database that is in use.
SIDE_FILES = ("-wal", "-shm")


def back_up(database: Path, folder: Path, now: datetime,
            keep_days: int = DEFAULT_KEEP_DAYS) -> Path:
    """Takes the database file, the backup folder, the time and how many
    days the copy is kept. Gives the path of the new, cleaned copy.

    A time without a time zone counts as the computer's local time.
    """
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{database.stem}-{now:%Y-%m-%d-%H%M}.db"
    source = sqlite3.connect(database, timeout=15)
    copy = sqlite3.connect(target)
    try:
        with copy:
            source.backup(copy)
    finally:
        copy.close()
        source.close()
    deleted_by = now.astimezone(timezone.utc) + timedelta(days=keep_days)
    clean_copy(target, deleted_by + TIMER_SLACK)
    if not is_whole(target):
        target.unlink()
        raise SystemExit("The copy is damaged and was deleted. The older "
                         "copies are still there. Look at the disk.")
    return target


def clean_copy(copy: Path, last_day: datetime) -> None:
    """Takes a fresh copy and the last moment it may still exist.

    Deletes from it what the site deletes before that moment, and every
    waiting email address. Rebuilds the file without the deleted rows and
    leaves it as one file, without -wal and -shm files.
    """
    delete_old_charts(copy, last_day)
    db = sqlite3.connect(copy)
    try:
        with db:
            db.execute("UPDATE orders SET mail_to = NULL, mail_at = NULL"
                       " WHERE mail_to IS NOT NULL")
        db.execute("VACUUM")
        db.execute("PRAGMA journal_mode = DELETE")
    finally:
        db.close()


def is_whole(copy: Path) -> bool:
    """Takes a copy. Tells whether SQLite can read every page of it."""
    db = sqlite3.connect(copy)
    try:
        return db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    except sqlite3.DatabaseError:
        return False
    finally:
        db.close()


def delete_copy(path: Path) -> None:
    """Takes a copy. Deletes it. A database that restore_backup.py put aside
    can have two more files."""
    for end in ("", *SIDE_FILES):
        path.with_name(path.name + end).unlink(missing_ok=True)


def last_erased(copy: Path) -> float:
    """Takes a copy. Gives when details were last deleted on request
    (vama_web/care.py), in seconds, or 0."""
    db = sqlite3.connect(copy)
    try:
        newest = db.execute("SELECT MAX(erased_at) FROM orders").fetchone()[0]
    finally:
        db.close()
    return datetime.fromisoformat(newest).timestamp() if newest else 0


def delete_copies_before(moment: float, database: Path, folder: Path,
                         keep: Path) -> int:
    """Takes a time in seconds, the database file, the backup folder and the
    new copy. Deletes the copies made before that time: they still hold what
    was deleted then. Gives how many went."""
    deleted = 0
    for path in folder.glob(f"{database.stem}-*.db"):
        if path != keep and path.stat().st_mtime < moment:
            delete_copy(path)
            deleted += 1
    return deleted


def delete_old_copies(database: Path, folder: Path, keep_days: int,
                      keep: Path | None = None) -> int:
    """Takes the database file, the backup folder, how many days to keep,
    and optionally one copy that must stay. Deletes older copies of that
    database. With keep_days 0 every other copy goes. Gives how many went."""
    oldest = time.time() - keep_days * 24 * 3600
    deleted = 0
    for path in folder.glob(f"{database.stem}-*.db"):
        if keep is not None and path == keep:
            continue
        if keep_days == 0 or path.stat().st_mtime < oldest:
            delete_copy(path)
            deleted += 1
    return deleted


def thin_out(database: Path, folder: Path, now: datetime) -> int:
    """Takes the database file, the backup folder and the time. Of the days
    before yesterday only the last copy of each day stays, so that a copy
    every hour does not fill the disk. Gives how many went."""
    newest_first = sorted(
        folder.glob(f"{database.stem}-*.db"),
        key=lambda path: path.stat().st_mtime, reverse=True,
    )
    seen = set()
    deleted = 0
    for path in newest_first:
        day = datetime.fromtimestamp(path.stat().st_mtime).date()
        if (now.date() - day).days < WHOLE_DAYS:
            continue
        if day in seen:
            delete_copy(path)
            deleted += 1
        seen.add(day)
    return deleted


def main(argv: list[str] | None = None) -> None:
    """Reads the command line, makes the copy and deletes old ones."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("database", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--keep-days", type=int, default=DEFAULT_KEEP_DAYS)
    parser.add_argument(
        "--after-deletion", action="store_true",
        help="after deleting details on request: keep only the new copy",
    )
    arguments = parser.parse_args(argv)
    if not arguments.database.is_file():
        sys.exit(f"No database at {arguments.database}")
    if arguments.keep_days < 1:
        sys.exit("--keep-days must be 1 or more.")
    target = back_up(arguments.database, arguments.folder, datetime.now(),
                     arguments.keep_days)
    keep_days = 0 if arguments.after_deletion else arguments.keep_days
    gone = delete_old_copies(
        arguments.database, arguments.folder, keep_days, keep=target
    )
    gone += delete_copies_before(
        last_erased(target), arguments.database, arguments.folder, target
    )
    gone += thin_out(arguments.database, arguments.folder, datetime.now())
    print(f"Saved {target}. Deleted {gone} older copies.")


if __name__ == "__main__":
    main()
