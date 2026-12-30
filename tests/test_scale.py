"""Serving many visitors: kept PDF files, cache headers, SQLite settings,
the background writing and serve.py."""

import os
import re
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from test_exports import FORM, NOW, make_app, make_order

import serve
from vama.reports.base import create_report
from vama_web import downloads, file_cache
from vama_web.cleanup import KEEP_DAYS, delete_old_charts, tidy_kept_files
from vama_web.database import BUSY_SECONDS, open_database
from vama_web.file_cache import FileCache, cache_folder, write_whole

PRIVATE = "private, no-store"


@pytest.fixture
def drawn(monkeypatch):
    """Stands in for the PDF drawing. Gives the list of drawn days.

    Each "PDF" holds the date it was drawn with, so a test can see which
    day a file was first made.
    """
    days = []

    def fake_report_pdf(reports, chart, name, day, **options):
        """Takes what report_pdf takes. Gives a small stand-in file."""
        days.append(day)
        time.sleep(0.2)  # long enough for others to come at the same time
        ids = ",".join(report.report_id for report in reports)
        return f"%PDF {ids} {options.get('layout')} {day}".encode()

    monkeypatch.setattr("vama_web.downloads.report_pdf", fake_report_pdf)
    return days


def finished_order(client) -> str:
    """Buys a love report and writes it. Gives the order's address."""
    order = make_order(client, "love")
    client.post(f"{order}/report")
    return order


def kept_files(folder: Path) -> list[Path]:
    """Takes the cache folder. Gives every file in it."""
    return [path for path in folder.rglob("*") if path.is_file()]


def order_number(database: Path, order: str) -> int:
    """Takes the database and an order's address. Gives its number."""
    token = order.rsplit("/", 1)[1]
    with open_database(database) as db:
        return db.execute(
            "SELECT number FROM orders WHERE token = ?", (token,)
        ).fetchone()["number"]


# --- Kept PDF files ---------------------------------------------------------

def test_report_pdf_is_drawn_once_and_keeps_its_first_date(database, drawn):
    times = [NOW]
    app = make_app(database, NOW=lambda: times[0])
    client = app.test_client()
    order = finished_order(client)
    first = client.get(f"{order}/report.pdf")
    again = client.get(f"{order}/report.pdf")
    assert first.status_code == again.status_code == 200
    assert first.data == again.data and len(drawn) == 1
    assert first.headers["Cache-Control"] == PRIVATE

    # The next day the same file comes, with the date it was first made.
    times[0] += timedelta(days=1)
    later = client.get(f"{order}/report.pdf")
    assert later.data == first.data and len(drawn) == 1
    assert b"2026-12-07" in later.data

    # Another layout or style is another file.
    phone = client.get(f"{order}/report.pdf?size=phone")
    south = client.get(f"{order}/report.pdf?style=south")
    assert phone.data != first.data and len(drawn) == 3
    assert south.status_code == 200
    folder = cache_folder(app.config)
    number = order_number(database, order)
    assert len(list((folder / "orders" / str(number)).iterdir())) == 3


def test_a_new_report_in_the_order_gets_a_new_file(database, drawn):
    app = make_app(database)
    client = app.test_client()
    order = finished_order(client)
    client.get(f"{order}/report.pdf")
    # As if the report were written again, for example after a fix.
    with open_database(database) as db:
        db.execute("UPDATE orders SET name = 'Someone else'")
    client.get(f"{order}/report.pdf")
    assert len(drawn) == 2


def test_two_downloads_at_once_draw_one_file(database, drawn):
    app = make_app(database)
    order = finished_order(app.test_client())
    answers = []

    def download():
        """Downloads the report like a visitor."""
        answers.append(app.test_client().get(f"{order}/report.pdf").data)

    threads = [threading.Thread(target=download) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert len(answers) == 6 and len(set(answers)) == 1
    assert len(drawn) == 1
    names = [path.name for path in kept_files(cache_folder(app.config))]
    assert not [name for name in names if name.startswith(".part-")]


def test_no_half_file_is_ever_kept(database, monkeypatch):
    cache = FileCache(database.with_name(f"{database.stem}-files"))
    name = cache.order_name(1, "key")

    def broken_draw():
        """Fails while drawing."""
        raise RuntimeError("drawing failed")

    with pytest.raises(RuntimeError):
        cache.get_or_make(name, broken_draw)
    assert kept_files(cache.folder) == []

    real_fdopen = os.fdopen

    class BrokenFile:
        """A file that breaks halfway through writing."""

        def __init__(self, handle, mode):
            self.real = real_fdopen(handle, mode)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            self.real.close()

        def write(self, data):
            self.real.write(data[:10])
            raise OSError("disk full")

    monkeypatch.setattr(file_cache.os, "fdopen", BrokenFile)
    # The visitor still gets the file, but nothing is kept.
    assert cache.get_or_make(name, lambda: b"%PDF whole file") == (
        b"%PDF whole file"
    )
    assert kept_files(cache.folder) == []
    monkeypatch.undo()
    write_whole(cache.folder / name, b"%PDF whole file")
    assert (cache.folder / name).read_bytes() == b"%PDF whole file"
    assert [path.name for path in kept_files(cache.folder)] == [
        Path(name).name
    ]


def test_kept_files_of_an_order_go_with_it_and_after_keep_days(
    database, drawn
):
    app = make_app(database)
    client = app.test_client()
    cache = app.extensions["file_cache"]
    order = finished_order(client)
    client.get(f"{order}/report.pdf")
    number = order_number(database, order)
    folder = cache.folder / "orders" / str(number)
    assert len(list(folder.iterdir())) == 1

    # Nothing goes while it is fresh.
    real_now = datetime.now(timezone.utc)
    assert tidy_kept_files(cache, database, real_now) == 0
    # After KEEP_DAYS it goes.
    later = real_now + timedelta(days=KEEP_DAYS + 1)
    assert tidy_kept_files(cache, database, later) == 1
    assert not folder.exists()

    # And at once when the order itself is no longer there.
    client.get(f"{order}/report.pdf")
    assert folder.exists()
    with open_database(database) as db:
        db.execute("DELETE FROM reports WHERE order_number = ?", (number,))
        db.execute("DELETE FROM orders WHERE number = ?", (number,))
    assert tidy_kept_files(cache, database, real_now) == 1
    assert not folder.exists()


def test_the_cleanup_command_deletes_the_files_of_a_deleted_order_at_once(
    database, drawn, monkeypatch, capsys
):
    """DEPLOY.md, "Deleting details on request": after an order is deleted
    by hand, python -m vama_web.cleanup deletes its PDF files at once, not
    at the next daily tidy."""
    import vama_web
    from vama_web import cleanup

    app = make_app(database)
    client = app.test_client()
    order = finished_order(client)
    client.get(f"{order}/report.pdf")
    number = order_number(database, order)
    folder = app.extensions["file_cache"].folder / "orders" / str(number)
    assert folder.exists()
    with open_database(database) as db:
        db.execute("DELETE FROM reports WHERE order_number = ?", (number,))
        db.execute("DELETE FROM orders WHERE number = ?", (number,))

    real_create_app = vama_web.create_app

    def create_app_for_this_test(config):
        """Makes the cleanup's app with the test's database."""
        return real_create_app(config | {"ORDERS_DB": database})

    monkeypatch.setattr(vama_web, "create_app", create_app_for_this_test)
    monkeypatch.setattr("vama_web.settings.load_env_file", lambda: None)
    cleanup.main()
    assert not folder.exists()
    assert "Deleted 1 kept files" in capsys.readouterr().out


def test_kept_kundli_files_go_with_the_chart_and_the_day(
    database, monkeypatch
):
    calls = []

    def fake_kundli_pdf(view, birth, day, **options):
        """Takes what kundli_pdf takes. Gives a small stand-in file."""
        calls.append(day)
        return f"%PDF kundli {day} {options['style']}".encode()

    monkeypatch.setattr("vama_web.downloads.kundli_pdf", fake_kundli_pdf)
    app = make_app(database)
    client = app.test_client()
    cache = app.extensions["file_cache"]
    kundli = client.post("/kundli", data=FORM).location
    first = client.get(f"{kundli}/kundli.pdf")
    assert client.get(f"{kundli}/kundli.pdf").data == first.data
    assert len(calls) == 1
    picture = client.get(f"{kundli}/chart.png")
    assert client.get(f"{kundli}/chart.png").data == picture.data
    assert picture.headers["Cache-Control"] == PRIVATE
    token = kundli.rsplit("/", 1)[1]
    folder = cache.folder / "kundli" / file_cache.token_folder(token)
    assert len(list(folder.iterdir())) == 2
    # The token itself is never written to the disk.
    assert token not in str(kept_files(cache.folder))

    real_now = datetime.now(timezone.utc)
    assert tidy_kept_files(cache, database, real_now) == 0
    # The cleanup deletes the chart after KEEP_DAYS, and its files with it.
    assert delete_old_charts(database, NOW + timedelta(days=KEEP_DAYS + 1))
    assert tidy_kept_files(cache, database, real_now) == 2
    assert not folder.exists()


def test_old_samples_go_when_the_code_or_the_day_changes(database):
    cache = FileCache(database.with_name(f"{database.stem}-files"))
    now = datetime.now(timezone.utc)
    today = file_cache.day_in_india(now)
    current = cache.sample_name("love", "a4", "", today)
    old_version = f"samples/0123456789ab/{today.isoformat()}/love-a4-x.pdf"
    old_day = cache.sample_name("love", "a4", "", today - timedelta(days=1))
    order_file = cache.order_name(7, "a")
    for name in (current, old_version, old_day, order_file):
        write_whole(cache.folder / name, b"%PDF")
    # Half a file, left by a process that stopped two hours ago.
    left = cache.folder / "orders" / "7" / ".part-abc"
    left.write_bytes(b"%P")
    two_hours_ago = (now - timedelta(hours=2)).timestamp()
    os.utime(left, (two_hours_ago, two_hours_ago))
    assert cache.tidy(now, KEEP_DAYS, {7}, []) == 3
    assert sorted(path.relative_to(cache.folder).as_posix()
                  for path in kept_files(cache.folder)) == sorted(
        [current, order_file]
    )


def test_sample_pdf_is_kept_on_disk_for_the_day(database, drawn, monkeypatch):
    monkeypatch.setattr(
        "vama_web.downloads.samples", {"day": None, "files": {}, "pages": {}}
    )
    app = make_app(database)
    client = app.test_client()
    first = client.get("/sample-report/love/sample.pdf")
    assert first.headers["Cache-Control"] == "public, max-age=3600"
    # A restart forgets the files in memory, but not those on disk.
    monkeypatch.setattr(
        "vama_web.downloads.samples", {"day": None, "files": {}, "pages": {}}
    )
    again = make_app(database).test_client()
    assert again.get("/sample-report/love/sample.pdf").data == first.data
    assert len(drawn) == 1


def test_sample_page_counts_the_pages_once_a_day(database, monkeypatch):
    counted = []
    real_count = downloads.page_count

    def counting(data):
        """Counts how often a PDF is read."""
        counted.append(1)
        return real_count(data)

    monkeypatch.setattr("vama_web.downloads.page_count", counting)
    monkeypatch.setattr(
        "vama_web.downloads.samples", {"day": None, "files": {}, "pages": {}}
    )
    client = make_app(database).test_client()
    first = client.get("/sample-report/love").get_data(as_text=True)
    second = client.get("/sample-report/love").get_data(as_text=True)
    assert first == second and len(counted) == 1


def test_samples_are_made_ready_in_the_background(database, drawn,
                                                  monkeypatch):
    from vama.reports import EVERY_REPORT

    monkeypatch.setattr(
        "vama_web.downloads.samples", {"day": None, "files": {}, "pages": {}}
    )
    monkeypatch.setattr("vama_web.downloads.page_count", lambda data: 7)
    app = make_app(database, DRAWING_SLOTS=1, DRAWING_SLOT_WAIT_SECONDS=0)
    assert downloads.make_samples_ready(app) == len(EVERY_REPORT)
    assert len(drawn) == len(EVERY_REPORT)
    # Visitors of the sample pages then draw nothing.
    page = app.test_client().get("/sample-report/career")
    assert page.status_code == 200
    assert "This sample has 7 pages" in page.get_data(as_text=True)
    assert len(drawn) == len(EVERY_REPORT)
    # Next time: one minute after midnight in India (18:30 UTC).
    assert downloads.seconds_to_next_day(NOW) == 6 * 3600 + 31 * 60


def test_a_crowd_of_first_downloads_leaves_threads_for_everyone_else(
    database, monkeypatch
):
    """Only DRAWING_SLOTS requests may wait to draw a file. Others are asked
    to try again at once, so kept files and pages are never stuck behind a
    queue of PDFs."""
    gate = threading.Event()
    entered = threading.Event()

    def slow_report_pdf(reports, chart, name, day, **options):
        """Draws a stand-in file once the gate opens."""
        entered.set()
        gate.wait(20)
        return f"%PDF {options.get('layout')}".encode()

    monkeypatch.setattr("vama_web.downloads.report_pdf", slow_report_pdf)
    app = make_app(database, DRAWING_SLOTS=1, DRAWING_SLOT_WAIT_SECONDS=0.1)
    client = app.test_client()
    kept_order = finished_order(client)
    new_order = finished_order(client)
    gate.set()
    assert client.get(f"{kept_order}/report.pdf").status_code == 200
    gate.clear()
    entered.clear()

    answers = {}

    def first_download() -> None:
        """Takes the only drawing slot and waits for the gate."""
        answers["first"] = app.test_client().get(f"{new_order}/report.pdf")

    waiting = threading.Thread(target=first_download)
    waiting.start()
    try:
        assert entered.wait(10)
        # A kept file and a page come at once.
        start = time.monotonic()
        assert client.get(f"{kept_order}/report.pdf").status_code == 200
        assert client.get("/learn").status_code == 200
        assert time.monotonic() - start < 5
        # Another first download is asked to try again by itself.
        busy = client.get(f"{new_order}/report.pdf?size=phone")
        assert busy.status_code == 503
        assert busy.headers["Retry-After"] == "5"
        assert "public" not in busy.headers.get("Cache-Control", "")
        page = busy.get_data(as_text=True)
        assert '<meta http-equiv="refresh" content="5">' in page
        assert "tries again by itself" in page
    finally:
        gate.set()
        waiting.join(20)
    assert answers["first"].status_code == 200
    again = client.get(f"{new_order}/report.pdf?size=phone")
    assert again.status_code == 200 and again.data == b"%PDF phone"


def test_files_made_in_advance_leave_room_for_a_real_tap(tmp_path):
    """The order page has the PDF made before anyone taps. However many pages
    do so, only one drawing slot is taken by them."""
    cache = FileCache(tmp_path, drawing_slots=2, slot_wait=0.1)
    gate = threading.Event()
    entered = threading.Event()

    def slow() -> bytes:
        """Draws a stand-in file once the gate opens."""
        entered.set()
        gate.wait(20)
        return b"early"

    waiting = threading.Thread(
        target=cache.get_or_make, args=("a.pdf", slow), kwargs={"early": True}
    )
    waiting.start()
    try:
        assert entered.wait(10)
        with pytest.raises(file_cache.DrawingBusy):
            cache.get_or_make("b.pdf", lambda: b"b", early=True)
        # Someone who taps gets a file at once.
        assert cache.get_or_make("b.pdf", lambda: b"b") == b"b"
        # A file that is there already is never refused.
        assert cache.get_or_make("b.pdf", slow, early=True) == b"b"
    finally:
        gate.set()
        waiting.join(20)
    assert cache.get_or_make("a.pdf", lambda: b"late") == b"early"
    # The place is free again.
    assert cache.get_or_make("c.pdf", lambda: b"c", early=True) == b"c"


def test_asking_for_the_head_of_a_pdf_makes_it_ready(database, drawn):
    client = make_app(database).test_client()
    order = finished_order(client)
    head = client.head(f"{order}/report.pdf")
    assert head.status_code == 200 and not head.data
    assert len(drawn) == 1
    assert client.get(f"{order}/report.pdf").status_code == 200
    assert len(drawn) == 1


# --- Cache headers ----------------------------------------------------------

@pytest.mark.parametrize("path", [
    "/learn", "/method", "/sample-report", "/sample-report/love", "/about",
    "/privacy", "/terms", "/refund-policy",
])
def test_public_pages_may_be_kept_for_a_while(database, path):
    client = make_app(database).test_client()
    page = client.get(path)
    assert page.status_code == 200
    assert page.headers["Cache-Control"] == "public, max-age=300"
    # Nothing in it belongs to one visitor.
    assert "csrf_token" not in page.get_data(as_text=True)
    assert "Set-Cookie" not in page.headers


def test_learn_articles_and_the_sitemap_are_public(database):
    client = make_app(database).test_client()
    index = client.get("/learn").get_data(as_text=True)
    article = re.findall(r'href="(/learn/[a-z0-9-]+)"', index)[0]
    assert client.get(article).headers["Cache-Control"] == (
        "public, max-age=300"
    )
    assert client.get("/sitemap.xml").headers["Cache-Control"] == (
        "public, max-age=3600"
    )


def test_pages_with_a_form_or_private_data_stay_private(database, drawn):
    client = make_app(database).test_client()
    # The first page has the birth form, with this visitor's token.
    home = client.get("/")
    assert "csrf_token" in home.get_data(as_text=True)
    assert home.headers["Cache-Control"] == PRIVATE
    kundli = client.post("/kundli", data=FORM).location
    assert client.get(kundli).headers["Cache-Control"] == PRIVATE
    order = finished_order(client)
    for path in (order, f"{order}/report.pdf", f"{kundli}/chart.png",
                 "/find-report", "/no-such-page"):
        assert client.get(path).headers["Cache-Control"] == PRIVATE, path
    # A form with errors may be shown again by the Back button.
    wrong = client.post("/kundli", data=FORM | {"day": "40"})
    assert wrong.headers["Cache-Control"] == "private, no-cache"


def test_style_sheet_has_a_versioned_address_kept_for_a_year(database):
    client = make_app(database).test_client()
    page = client.get("/learn").get_data(as_text=True)
    address = re.search(r'href="(/static/style\.css\?v=[0-9a-f]{10})"', page)
    assert address
    kept = client.get(address.group(1))
    assert kept.status_code == 200
    assert kept.headers["Cache-Control"] == (
        "public, max-age=31536000, immutable"
    )
    # Without the version, or with an old one, only for an hour.
    for path in ("/static/style.css", "/static/style.css?v=0000000000",
                 "/static/icon.svg", "/favicon.ico"):
        assert client.get(path).headers["Cache-Control"] == (
            "public, max-age=3600"
        ), path


# --- SQLite -----------------------------------------------------------------

def test_database_uses_wal_and_waits_for_a_busy_writer(database):
    with open_database(database) as db:
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        # 1 is NORMAL.
        assert db.execute("PRAGMA synchronous").fetchone()[0] == 1
        busy = db.execute("PRAGMA busy_timeout").fetchone()[0]
        assert busy == BUSY_SECONDS * 1000


def test_readers_do_not_wait_for_a_writer(database):
    with open_database(database) as db:
        db.execute("CREATE TABLE things (name TEXT)")
        db.execute("INSERT INTO things VALUES ('first')")
    writer = sqlite3.connect(database)
    try:
        writer.execute("BEGIN IMMEDIATE")
        writer.execute("INSERT INTO things VALUES ('second')")
        # The writer has not finished, and a reader sees the saved state.
        with open_database(database) as db:
            names = [row["name"] for row in db.execute("SELECT * FROM things")]
        assert names == ["first"]
    finally:
        writer.rollback()
        writer.close()


def test_backup_copies_what_is_still_in_the_wal_file(database):
    from scripts.backup_database import back_up

    with open_database(database) as db:
        db.execute("CREATE TABLE things (name TEXT)")
        db.execute("INSERT INTO things VALUES ('kept')")
    # A reader that stays open keeps the change in orders.db-wal.
    reader = sqlite3.connect(database)
    reader.execute("SELECT * FROM things").fetchall()
    folder = database.with_name(f"{database.stem}-files")
    try:
        copy = back_up(database, folder, datetime(2026, 12, 7, 9, 30))
    finally:
        reader.close()
    assert copy.name == f"{database.stem}-2026-12-07-0930.db"
    saved = sqlite3.connect(copy)
    try:
        assert saved.execute("SELECT name FROM things").fetchall() == [
            ("kept",)
        ]
    finally:
        saved.close()


def test_a_backup_holds_nothing_the_site_deletes_before_the_backup(database):
    """A copy kept for 14 days must not hold a kundli that the site deletes
    within those days, nor a waiting email address, not even in its free
    pages."""
    from scripts.backup_database import back_up

    clock = {"now": NOW - timedelta(days=20)}
    app = make_app(database, NOW=lambda: clock["now"])
    client = app.test_client()
    client.post("/kundli", data=FORM | {"year": "1980"})  # 20 days old
    clock["now"] = NOW
    order = make_order(client, "love")
    with open_database(database) as db:
        old_birth = db.execute(
            "SELECT birth FROM charts WHERE birth LIKE '%1980%'"
        ).fetchone()["birth"]
        db.execute(
            "UPDATE orders SET mail_to = 'waiting-for-a-link'"
            " WHERE number = ?", (order_number(database, order),),
        )
    folder = database.with_name(f"{database.stem}-files")
    copy = back_up(database, folder, NOW, keep_days=14)
    # The site deletes the old kundli on day 30, before the copy goes on
    # day 15, so the copy leaves it out. The live database keeps it.
    with open_database(database) as db:
        assert db.execute("SELECT COUNT(*) FROM charts").fetchone()[0] == 2
    saved = sqlite3.connect(copy)
    try:
        assert saved.execute("SELECT COUNT(*) FROM charts").fetchone()[0] == 1
        assert saved.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 1
        assert saved.execute("SELECT mail_to FROM orders").fetchone() == (
            None,
        )
        assert saved.execute("PRAGMA journal_mode").fetchone() == ("delete",)
    finally:
        saved.close()
    data = copy.read_bytes()
    assert old_birth.encode() not in data
    assert b"waiting-for-a-link" not in data


def test_after_a_deletion_only_the_new_backup_stays(database, monkeypatch):
    from scripts import backup_database

    with open_database(database) as db:
        db.execute("CREATE TABLE things (name TEXT)")
    folder = database.with_name(f"{database.stem}-files")
    folder.mkdir()
    older = folder / f"{database.stem}-2026-12-01-0315.db"
    older.write_bytes(b"an older copy")
    backup_database.main([str(database), str(folder)])
    assert older.exists()  # younger than 14 days
    backup_database.main([str(database), str(folder), "--after-deletion"])
    left = list(folder.glob(f"{database.stem}-*.db"))
    assert len(left) == 1 and left[0] != older


# --- Writing in the background ----------------------------------------------

def test_slow_writing_runs_in_the_background_and_only_once(
    database, monkeypatch
):
    gate = threading.Event()
    calls = []

    def slow_create_report(*args, **kwargs):
        """Writes the report after the gate opens, like a slow model."""
        calls.append(1)
        gate.wait(20)
        return create_report(*args, **kwargs)

    monkeypatch.setattr("vama_web.shop.create_report", slow_create_report)
    app = make_app(database, WRITING_WAIT_SECONDS=0.2, WRITERS=2)
    client = app.test_client()
    order = make_order(client, "love")
    start = time.monotonic()
    answer = client.post(f"{order}/report")
    assert answer.status_code == 303
    assert time.monotonic() - start < 5
    page = client.get(order).get_data(as_text=True)
    assert "data-writing" in page and 'http-equiv="refresh"' in page
    # Another click while it is being written starts nothing.
    client.post(f"{order}/report")
    gate.set()
    for _ in range(200):
        page = client.get(order).get_data(as_text=True)
        if "data-writing" not in page:
            break
        time.sleep(0.05)
    assert "data-writing" not in page
    assert len(calls) == 1
    assert client.get(f"{order}/report.pdf").status_code == 200


def test_a_queued_job_keeps_its_claim_while_it_waits(database, monkeypatch):
    """With every writer busy for longer than the claim lasts, an order in
    the queue still says "being written" and offers no button."""
    gate = threading.Event()
    calls = []
    clock = {"now": NOW}

    def slow_create_report(kind, *args, **kwargs):
        """Writes the report after the gate opens, like a slow model."""
        calls.append(kind.id)
        gate.wait(20)
        return create_report(kind, *args, **kwargs)

    monkeypatch.setattr("vama_web.shop.create_report", slow_create_report)
    app = make_app(
        database, NOW=lambda: clock["now"], WRITERS=1,
        WRITING_WAIT_SECONDS=0.1, WRITING_KEEP_ALIVE_SECONDS=0.05,
    )
    client = app.test_client()
    first = make_order(client, "love")
    second = make_order(client, "career")
    client.post(f"{first}/report")  # takes the only writer
    client.post(f"{second}/report")  # waits in the queue
    assert app.extensions["writing_pool"].waiting_count() == 1
    # Eleven minutes later the first job is still busy: longer than the
    # ten minutes a claim lasts (orders.WRITING_LIMIT).
    clock["now"] = NOW + timedelta(minutes=11)
    time.sleep(0.5)  # the keeper renews the claim a few times
    page = client.get(second).get_data(as_text=True)
    assert "data-writing" in page
    assert "Write my report" not in page and "Try again" not in page
    # A second click starts nothing and does not count as a try.
    client.post(f"{second}/report")
    with open_database(database) as db:
        tries = db.execute(
            "SELECT tries FROM orders WHERE number = ?",
            (order_number(database, second),),
        ).fetchone()["tries"]
    assert tries == 1
    gate.set()
    for _ in range(200):
        page = client.get(second).get_data(as_text=True)
        if "data-writing" not in page:
            break
        time.sleep(0.05)
    assert "data-writing" not in page
    assert calls == ["love", "career"]
    assert app.extensions["writing_pool"].waiting_count() == 0


def test_fast_writing_shows_the_report_at_once(database):
    app = make_app(database)
    client = app.test_client()
    order = make_order(client, "love")
    client.post(f"{order}/report")
    page = client.get(order).get_data(as_text=True)
    assert "data-writing" not in page
    assert client.get(f"{order}/report.pdf").status_code == 200


# --- serve.py -----------------------------------------------------------------

def test_serve_defaults_are_for_a_server_behind_a_proxy():
    options = serve.server_options({}, "linux")
    assert options["host"] == "127.0.0.1" and options["port"] == 8000
    assert options["threads"] == 8
    assert options["asyncore_use_poll"] is True
    # ProxyFix in the app reads X-Forwarded-For, so waitress must keep it.
    assert options["clear_untrusted_proxy_headers"] is False
    assert options["ident"] == ""
    assert serve.server_options({}, "win32")["asyncore_use_poll"] is False


def test_serve_reads_its_settings_and_the_command_line():
    settings = {"VAMA_THREADS": "16", "VAMA_PORT": "9000", "VAMA_HOST": ""}
    settings.update(serve.read_arguments(["--threads", "4"]))
    options = serve.server_options(settings, "linux")
    assert options["threads"] == 4 and options["port"] == 9000
    assert options["host"] == "127.0.0.1"
    assert serve.app_settings(
        {"VAMA_WRITERS": "3", "VAMA_DRAWING_SLOTS": "2",
         "VAMA_SAMPLES_READY": "0"}
    ) == {"WRITERS": 3, "DRAWING_SLOTS": 2, "SAMPLES_READY": False}
    assert serve.app_settings({}) == {
        "WRITERS": 8, "DRAWING_SLOTS": 3, "SAMPLES_READY": True,
    }
    with pytest.raises(RuntimeError):
        serve.app_settings({"VAMA_SAMPLES_READY": "yes"})
    for wrong in ("0", "many", "-1"):
        with pytest.raises(RuntimeError):
            serve.server_options({"VAMA_THREADS": wrong}, "linux")


def test_serve_makes_an_app_with_its_writers(database, monkeypatch):
    monkeypatch.setenv("VAMA_WRITERS", "3")
    monkeypatch.setenv("VAMA_SAMPLES_READY", "0")
    app = serve.make_app({"ORDERS_DB": database})
    assert app.extensions["writing_pool"].workers == 3


def test_serve_refuses_test_payments_on_a_public_site(monkeypatch):
    monkeypatch.setenv("VAMA_ENV", "production")
    monkeypatch.setenv("PAYMENT_MODE", "test")
    monkeypatch.setenv("SECRET_KEY", "k3Y" * 12 + "q9Zx")
    monkeypatch.setenv("SOURCE_URL", "https://example.org/code")
    with pytest.raises(RuntimeError, match="PAYMENT_MODE=test"):
        serve.make_app()
