# SPDX-License-Identifier: AGPL-3.0-or-later
"""Put a backup of the orders back in place on the server.

    sudo .venv/bin/python scripts/restore_backup.py            # shows them
    sudo .venv/bin/python scripts/restore_backup.py backups/orders-....db

It checks the copy, stops the site, moves the present database to the backup
folder (it goes from there like every old copy), puts the copy in place and
starts the site again. Doing this by hand has two traps: a "-wal" file that a
crash left behind damages the new database, and a file that belongs to root
cannot be written by the site.
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from scripts.backup_database import SIDE_FILES, is_whole  # noqa: E402
from vama_web.cleanup import delete_old_charts  # noqa: E402

DATABASE = PROJECT / "instance" / "orders.db"
BACKUPS = PROJECT / "backups"
INDIA = timezone(timedelta(hours=5, minutes=30))
STARTED = Path("/etc/systemd/system/multi-user.target.wants")


def put_back(copy: Path, database: Path, folder: Path, now: datetime) -> Path:
    """Takes a good copy, the database file, the backup folder and the time.
    The site must not run. Puts the copy in place of the database.

    Gives where the old database went. Its owner, or that of its folder, gets
    the new file. The copy itself stays where it is.
    """
    owner = database if database.exists() else database.parent
    owner = owner.stat()
    new = database.with_name(database.name + ".new")
    shutil.copyfile(copy, new)
    # So that nothing older than the privacy page promises comes back.
    delete_old_charts(new, now)
    had_one = database.exists()
    old = folder / f"{database.stem}-before-restore-{now:%Y-%m-%d-%H%M%S}.db"
    if not had_one:
        for end in SIDE_FILES:  # of no use without their database
            database.with_name(database.name + end).unlink(missing_ok=True)
    for end in ("", *SIDE_FILES):
        file = database.with_name(database.name + end)
        if file.exists():
            shutil.move(file, f"{old}{end}")
            # The backup script deletes copies by this time.
            os.utime(f"{old}{end}")
    for end in SIDE_FILES:
        # Left by the cleanup above, and empty after it.
        new.with_name(new.name + end).unlink(missing_ok=True)
    new.replace(database)
    if hasattr(os, "chown"):
        os.chown(database, owner.st_uid, owner.st_gid)
    return old


def made_at(copy: Path) -> str:
    """Takes a copy. Gives when it was made, in the time of India like the
    PayU Dashboard."""
    made = datetime.fromtimestamp(copy.stat().st_mtime, INDIA)
    return f"{made:%d %B %Y, %H:%M} in India"


def show(folder: Path) -> None:
    """Takes the backup folder. Prints its copies, the newest first."""
    copies = sorted(folder.glob("orders-*.db"),
                    key=lambda path: path.stat().st_mtime, reverse=True)
    if not copies:
        raise SystemExit(f"There is no copy in {folder}.")
    print("The copies, newest first. Run this again with the one you want:")
    for path in copies:
        print(f"{made_at(path)}  {path}")


def services() -> list[str]:
    """Gives the names of the site's services on this server."""
    return sorted(path.name for path in STARTED.glob("unnay@*.service"))


def main(argv: list[str] | None = None) -> None:
    """Shows the copies, or puts one back."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("copy", type=Path, nargs="?")
    copy = parser.parse_args(argv).copy
    if copy is None:
        show(BACKUPS)
        return
    if not copy.is_file():
        raise SystemExit(f"There is no file {copy}.")
    if not is_whole(copy):
        raise SystemExit("This copy is damaged. Nothing was changed. "
                         "Take another one.")
    names = services()
    if not names:
        raise SystemExit("The services of the site were not found. This is "
                         "for a server set up with setup_server.py.")
    if os.geteuid() != 0:
        raise SystemExit("Start it with sudo.")
    made = made_at(copy)
    subprocess.run(["systemctl", "stop", *names], check=True)
    try:
        old = put_back(copy, DATABASE, BACKUPS, datetime.now(timezone.utc))
    finally:
        subprocess.run(["systemctl", "start", *names], check=True)
    time.sleep(1)
    print(f"The orders are as they were on {made}.")
    if old.exists():
        print(f"The database from before is now {old}")
    print("Look in the PayU Dashboard for payments after that time: the site")
    print("does not know those orders now. Refund them, or ask the buyers to")
    print("write to you.")


if __name__ == "__main__":
    main()
