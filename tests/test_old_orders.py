"""A database from before order numbers, names and bundles still works."""

import json
import re
import sqlite3
import subprocess
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

import pytest
from test_web_shop import CODE, Shop

from vama import calculate_chart
from vama.reports import find_report
from vama.reports.base import create_report
from vama.writer import SampleWriter
from vama_web import orders as orders_module
from vama_web.orders import OrderStore
from vama_web.payments import TestPayments

PROJECT = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)

# Word for word as the earlier version made it.
OLD_SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE,
    product TEXT NOT NULL,
    amount INTEGER NOT NULL,
    birth TEXT NOT NULL,
    created_at TEXT NOT NULL,
    paid_at TEXT,
    starting_since REAL,
    tries INTEGER NOT NULL DEFAULT 0,
    last_try REAL,
    writing_since REAL,
    report TEXT
);
CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY,
    order_number INTEGER NOT NULL REFERENCES orders (number),
    url TEXT NOT NULL,
    started_at TEXT NOT NULL
);
"""

BIRTH = {
    "local_time": "1995-06-01T14:30:00", "latitude": 17.38405,
    "longitude": 78.45636, "tz": "Asia/Kolkata",
    "born": "1 June 1995, 2:30 PM", "place": "Hyderabad, Telangana, India",
    "nearest_town": "",
}

# A spouse report in the very first format.
FIRST_FORMAT = {
    "main": {"from": "June 2030", "to": "November 2030", "strength": "strong",
             "offset": 41},
    "second": {"from": "March 2028", "to": "August 2028", "strength": "good",
               "offset": 14},
    "first_month": "January 2027", "last_month": "December 2033",
    "answer": {
        "headline": "The middle of 2030 stands out",
        "answer": "The first old text.", "why": "The second old text.",
        "meeting": "The third.", "partner": "The fourth.",
        "second_window": "The fifth.", "until_then": "The sixth.",
    },
    "writer": "sample", "is_sample": True,
}


def saved_report(report_id: str) -> str:
    """Gives a finished report as an earlier version saved it."""
    chart = calculate_chart(
        datetime.fromisoformat(BIRTH["local_time"]), BIRTH["latitude"],
        BIRTH["longitude"], tz=BIRTH["tz"],
    )
    report = create_report(find_report(report_id), chart, NOW, SampleWriter())
    text = json.loads(report.to_json())
    # These came later.
    for name in ("key_points", "focus", "charts", "more_graphics"):
        del text[name]
    return json.dumps(text, ensure_ascii=False)


def read_orders(path) -> list[tuple]:
    """Takes a database. Gives the old columns of all orders."""
    db = sqlite3.connect(path)
    rows = db.execute(
        "SELECT number, token, product, amount, birth, created_at, paid_at,"
        " starting_since, tries, last_try, writing_since, report"
        " FROM orders ORDER BY number"
    ).fetchall()
    db.close()
    return rows


def read_codes(path) -> list[str]:
    """Takes an updated database. Gives the order numbers people see."""
    db = sqlite3.connect(path)
    rows = db.execute("SELECT code FROM orders ORDER BY number").fetchall()
    db.close()
    return [row[0] for row in rows]


@pytest.fixture
def old_database(database):
    """Gives a database of the earlier version with every kind of order."""
    day = "2026-11-01T10:00:00+00:00"
    moment = NOW.timestamp() - 5000
    db = sqlite3.connect(database)
    db.executescript(OLD_SCHEMA)
    for token, product, paid_at, tries, report in (
        ("unpaid-token", "love", None, 0, None),
        ("paid-token", "business", day, 0, None),
        ("failed-token", "yogas", day, 2, None),
        ("first-token", "spouse", day, 1, json.dumps(FIRST_FORMAT)),
        ("spouse-token", "spouse", day, 1, saved_report("spouse")),
        ("career-token", "career", day, 1, saved_report("career")),
    ):
        db.execute(
            "INSERT INTO orders (token, product, amount, birth, created_at,"
            " paid_at, tries, last_try, report) VALUES (?,?,?,?,?,?,?,?,?)",
            (token, product, 9900, json.dumps(BIRTH), day, paid_at, tries,
             moment if tries else None, report),
        )
    db.execute(
        "INSERT INTO payments VALUES ('old-1', 1, '/test-payment/old-1', ?)",
        (day,),
    )
    db.commit()
    db.close()
    return database


def test_every_old_link_still_opens(old_database):
    before = read_orders(old_database)
    shop = Shop(old_database, TestPayments())
    codes = read_codes(old_database)
    assert len(set(codes)) == 6
    for code in codes:
        assert re.fullmatch(CODE, code)

    tokens = [row[1] for row in before]
    for token, code in zip(tokens, codes):
        response = shop.client.get(f"/order/{token}")
        assert response.status_code == 200, token
        assert code in response.text
    assert "The first old text." in shop.page("/order/first-token")
    assert "June 2030" in shop.page("/order/first-token")
    assert "Most favourable time" in shop.page("/order/spouse-token")
    career = shop.page("/order/career-token")
    assert "Five years, month by month" in career

    # Nothing in the old columns changed, above all not the reports.
    assert read_orders(old_database) == before


def test_unfinished_old_orders_go_on(old_database):
    shop = Shop(old_database, TestPayments())
    for token in ("paid-token", "failed-token"):
        shop.client.post(f"/order/{token}/report")
        assert "From your chart" in shop.page(f"/order/{token}")
    order = "/order/unpaid-token"
    assert "Pay ₹99" in shop.page(order)
    shop.client.post(shop.start(order), data={"result": "paid"})
    assert "Payment received" in shop.page(order)
    shop.client.post(f"{order}/report")
    assert "From your chart" in shop.page(order)


def test_old_buyers_can_use_the_find_page(old_database):
    shop = Shop(old_database, TestPayments())
    codes = read_codes(old_database)
    born = {"day": "1", "month": "6", "year": "1995"}
    for code, expected in ((codes[0], None), (codes[3], "/order/first-token")):
        response = shop.client.post(
            "/find-report", data=born | {"order_number": code}
        )
        assert response.location == expected


def test_updating_again_changes_nothing(old_database):
    OrderStore(old_database)
    db = sqlite3.connect(old_database)
    first = list(db.iterdump())
    for _ in range(3):
        OrderStore(old_database)
    assert list(db.iterdump()) == first
    db.close()


def test_processes_that_start_together(old_database):
    """A server often starts several copies of the site at once."""
    before = read_orders(old_database)
    command = [
        sys.executable, "-c",
        "import sys; from vama_web.orders import OrderStore;"
        " OrderStore(sys.argv[1])", str(old_database),
    ]
    processes = []
    for _ in range(4):
        processes.append(subprocess.Popen(
            command, cwd=PROJECT, stderr=subprocess.PIPE
        ))
    for process in processes:
        _, errors = process.communicate(timeout=60)
        assert process.returncode == 0, errors
    assert len(set(read_codes(old_database))) == 6
    assert read_orders(old_database) == before


@pytest.mark.parametrize("is_old", [True, False])
def test_many_starts_at_the_same_moment(old_database, is_old):
    path = old_database
    if not is_old:
        path.unlink()
    ready = threading.Barrier(8)
    errors = []

    def start():
        ready.wait(10)
        try:
            OrderStore(path)
        except Exception as error:
            errors.append(error)

    threads = [threading.Thread(target=start) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert errors == []
    if is_old:
        assert len(set(read_codes(path))) == 6


def test_an_update_that_is_cut_off_leaves_the_old_file(
    old_database, monkeypatch
):
    before = read_orders(old_database)
    given = []

    def broken(db):
        if len(given) == 3:
            raise sqlite3.OperationalError("disk full")
        given.append(1)
        return f"VA-{len(given)}"

    monkeypatch.setattr(orders_module, "unused_code", broken)
    with pytest.raises(sqlite3.OperationalError):
        OrderStore(old_database)
    db = sqlite3.connect(old_database)
    columns = [row[1] for row in db.execute("PRAGMA table_info(orders)")]
    copied = db.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
    db.close()
    assert "code" not in columns and copied == 0
    assert read_orders(old_database) == before

    monkeypatch.undo()
    OrderStore(old_database)
    assert len(set(read_codes(old_database))) == 6


def test_the_same_code_is_never_given_twice(database, monkeypatch):
    codes = iter(["VA-AAAA-AAAA", "VA-AAAA-AAAA", "VA-BBBB-BBBB"])
    monkeypatch.setattr(orders_module, "new_code", lambda: next(codes))
    store = OrderStore(database)
    for _ in range(2):
        store.create("spouse", 9900, BIRTH, NOW)
    assert read_codes(database) == ["VA-AAAA-AAAA", "VA-BBBB-BBBB"]


def test_old_orders_offer_the_upgrade_and_stay_as_they_were(old_database):
    """Five orders of ₹99 were paid for these birth details, but only the
    order itself counts for its upgrade: other orders for the same birth
    details may be someone else's."""
    before = read_orders(old_database)
    shop = Shop(old_database, TestPayments())
    page = shop.page("/order/spouse-token")
    assert "You paid ₹99 for this order" in page
    assert "Get the other 11 for ₹1,900" in page
    # An unpaid old order offers a second report at its own price.
    assert "Your order would then cost ₹398 in all." in shop.page(
        "/order/unpaid-token"
    )
    upgrade = shop.client.post("/order/spouse-token/upgrade").location
    saved = shop.saved(upgrade.split("#")[0])
    assert saved.amount == 190000 and len(saved.report_ids) == 11
    assert "spouse" not in saved.report_ids
    assert {"career", "business", "yogas"} <= set(saved.report_ids)
    # The old orders did not change. Only the new one was added.
    assert read_orders(old_database)[:len(before)] == before
