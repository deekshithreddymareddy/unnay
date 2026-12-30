"""Putting a backup back, and the hourly copies."""

import os
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from scripts import backup_database as backup
from scripts import restore_backup as restore
from vama_web.orders import OrderStore

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)


def names(path):
    """Gives what is in the little table that marks a database."""
    db = sqlite3.connect(path)
    try:
        return [row[0] for row in db.execute("SELECT name FROM mark")]
    finally:
        db.close()


def make(path, name):
    """Makes a database of the site with a mark in it."""
    path.parent.mkdir(exist_ok=True)
    OrderStore(path)
    db = sqlite3.connect(path)
    with db:
        db.execute("CREATE TABLE mark (name TEXT)")
        db.execute("INSERT INTO mark VALUES (?)", (name,))
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db.close()
    return path


def test_a_file_left_by_a_crash_does_not_get_into_the_copy(tmp_path):
    database = make(tmp_path / "instance" / "orders.db", "present")
    copy = backup.back_up(database, tmp_path / "backups", NOW)
    # The site dies with changes that are only in the -wal file.
    running = sqlite3.connect(database)
    running.execute("PRAGMA wal_autocheckpoint = 0")
    with running:
        running.execute("UPDATE mark SET name = 'after the copy'")
    for end in ("", "-wal"):
        shutil.copy(f"{database}{end}", tmp_path / f"dead{end}")
    running.close()
    for end in ("", "-wal"):
        shutil.copy(tmp_path / f"dead{end}", f"{database}{end}")
    assert (tmp_path / "instance" / "orders.db-wal").stat().st_size

    old = restore.put_back(copy, database, tmp_path / "backups", NOW)

    assert names(database) == ["present"] and backup.is_whole(database)
    assert names(old) == ["after the copy"]  # nothing is thrown away
    assert copy.exists()


def test_a_copy_goes_into_an_empty_folder_of_a_new_server(tmp_path):
    source = make(tmp_path / "old" / "orders.db", "from the old server")
    copy = backup.back_up(source, tmp_path / "backups", NOW)
    (tmp_path / "instance").mkdir()
    (tmp_path / "instance" / "orders.db-wal").write_bytes(b"junk")
    database = tmp_path / "instance" / "orders.db"
    restore.put_back(copy, database, tmp_path / "backups", NOW)
    assert names(database) == ["from the old server"]
    assert database.stat().st_uid == database.parent.stat().st_uid
    assert not list(database.parent.glob("*.new*"))
    assert not list((tmp_path / "backups").glob("*before*"))


def test_a_damaged_copy_changes_nothing(tmp_path, monkeypatch):
    bad = tmp_path / "orders-bad.db"
    bad.write_bytes(b"SQLite format 3\0" + b"x" * 5000)
    monkeypatch.setattr(restore.subprocess, "run",
                        lambda *_, **__: pytest.fail("the site was touched"))
    with pytest.raises(SystemExit, match="damaged"):
        restore.main([str(bad)])


def test_the_site_starts_again_even_if_the_restore_fails(
        tmp_path, monkeypatch):
    copy = make(tmp_path / "orders-1.db", "copy")
    done = []
    monkeypatch.setattr(restore, "services", lambda: ["unnay@8001"])
    monkeypatch.setattr(restore.os, "geteuid", lambda: 0, raising=False)
    monkeypatch.setattr(restore.subprocess, "run",
                        lambda words, check: done.append(words[1]))

    def fail(*_):
        raise OSError("disk full")

    monkeypatch.setattr(restore, "put_back", fail)
    with pytest.raises(OSError):
        restore.main([str(copy)])
    assert done == ["stop", "start"]


def test_hourly_copies_become_one_a_day(tmp_path):
    now = datetime(2026, 12, 29, 12, 0)
    for hours in range(0, 96):
        moment = now - timedelta(hours=hours)
        path = tmp_path / f"orders-{moment:%Y-%m-%d-%H%M}.db"
        path.touch()
        os.utime(path, (moment.timestamp(), moment.timestamp()))
    backup.thin_out(tmp_path / "orders.db", tmp_path, now)
    left = sorted(path.name[7:-3] for path in tmp_path.iterdir())
    assert left[:3] == ["2026-12-25-2300", "2026-12-26-2300",
                        "2026-12-27-2300"]
    assert len(left) == 3 + 24 + 13


def test_a_database_put_aside_goes_with_its_other_files(tmp_path):
    for end in ("", "-wal", "-shm"):
        path = tmp_path / f"orders-before-restore-1.db{end}"
        path.touch()
        os.utime(path, (0, 0))
    assert backup.delete_old_copies(
        tmp_path / "orders.db", tmp_path, 14) == 1
    assert not list(tmp_path.iterdir())
