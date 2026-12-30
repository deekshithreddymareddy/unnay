"""Referral codes: which partner sent a buyer, so the owner can pay them.

1. The owner makes a code for each partner, such as an astrologer or a
   wedding creator, with "python -m vama_web.referrals add PRIYA Priya,
   Instagram". The codes are kept in the table "referral_codes" of the same
   SQLite file as the orders. Nothing about the partner is shown on the site.
2. The partner shares a link with the code, such as https://example.com/
   ?ref=PRIYA. The forms on the pages where a visitor can start (the birth
   form, the free tools, /gift and /packs) carry the code in a hidden field.
3. When the visitor sends one of those forms, the site keeps the code in a
   first-party cookie (REF_COOKIE) for REF_DAYS days. The cookie holds only
   the code. It is set after the visitor's own action, never on simply
   opening a page, and no outside service sees it. Only a code in the hidden
   field of one of our own forms counts for the cookie, and only on a page
   that checks the form token (csrf.py), so another website cannot set or
   replace it by sending a form or a link to us.
4. An order made while a code is known saves it in the column "ref_code"
   (orders.py). The owner's page /owner/stats shows the counts and sales of
   each code (owner_page.py). Payouts are not automated: the owner pays
   partners by hand, after the refund window.

A code changes no price. A closed code is ignored from then on, and orders
that already saved it keep it.
"""

import re
import sqlite3
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask, current_app, g, has_request_context, request
from werkzeug.exceptions import HTTPException

from .csrf import EXEMPT_PAGES
from .database import open_database
from .settings import DEVELOPMENT

# The name of the field in forms and of the part of a link: ?ref=PRIYA.
REF_FIELD = "ref"
REF_COOKIE = "vama_ref"
# BUSINESS_PLAN.md 4 (week 9): affiliate codes count for 30 days.
REF_DAYS = 30
# 3 to 20 letters, digits and hyphens, starting and ending with a letter or a
# digit. Saved in capitals, so "priya" and "PRIYA" are the same code.
CODE_SHAPE = re.compile(r"[A-Z0-9][A-Z0-9-]{1,18}[A-Z0-9]")
# Longer than any name with a few words about where the partner posts.
LONGEST_LABEL = 80

SCHEMA = """
CREATE TABLE IF NOT EXISTS referral_codes (
    code TEXT PRIMARY KEY,
    label TEXT NOT NULL DEFAULT '',  -- who the code is for; the owner's note
    created_at TEXT NOT NULL,
    closed_at TEXT  -- from then on the code is ignored
);
"""


def read_ref_code(typed: str) -> str:
    """Takes a typed code. Gives it as it is saved, or "" if it is not one.

    Small letters and spaces around it are fine.
    """
    code = typed[:40].strip().upper()
    if not CODE_SHAPE.fullmatch(code):
        return ""
    return code


@dataclass(frozen=True)
class Referral:
    """One referral code as the owner made it."""
    code: str
    label: str
    created_at: str  # ISO time
    closed_at: str  # ISO time, or "" while it is open

    @property
    def is_open(self) -> bool:
        """True while orders can still save the code."""
        return not self.closed_at


class ReferralStore:
    def __init__(self, path: Path | str):
        """Takes the database file path. Creates the table if needed."""
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open_database(self._path) as db:
            db.executescript(SCHEMA)

    def add(self, code: str, label: str, now: datetime) -> bool:
        """Takes a code as read_ref_code gives it, a note and the time.

        Gives False if the code already exists, open or closed, so a code
        never comes to mean another partner.
        """
        try:
            with open_database(self._path) as db:
                db.execute(
                    "INSERT INTO referral_codes (code, label, created_at)"
                    " VALUES (?, ?, ?)",
                    (code, label[:LONGEST_LABEL], now.isoformat()),
                )
        except sqlite3.IntegrityError:
            return False
        return True

    def close(self, code: str, now: datetime) -> bool:
        """Takes a code. Closes it if it is open. Gives True if it was."""
        with open_database(self._path) as db:
            return db.execute(
                "UPDATE referral_codes SET closed_at = ?"
                " WHERE code = ? AND closed_at IS NULL",
                (now.isoformat(), code),
            ).rowcount == 1

    def is_open(self, code: str) -> bool:
        """Takes a code. Gives True if it exists and is not closed."""
        if not code:
            return False
        with open_database(self._path) as db:
            row = db.execute(
                "SELECT 1 FROM referral_codes"
                " WHERE code = ? AND closed_at IS NULL",
                (code,),
            ).fetchone()
        return row is not None

    def all(self) -> list[Referral]:
        """Gives every code, the oldest first."""
        with open_database(self._path) as db:
            rows = db.execute(
                "SELECT code, label, created_at, closed_at"
                " FROM referral_codes ORDER BY created_at, code"
            ).fetchall()
        referrals = []
        for row in rows:
            referrals.append(Referral(
                code=row["code"], label=row["label"],
                created_at=row["created_at"], closed_at=row["closed_at"] or "",
            ))
        return referrals


# --- Inside a request --------------------------------------------------------

def sent_codes() -> list[str]:
    """Inside a request: what came as a code in its form and its address."""
    sent = []
    if request.method == "POST":
        try:
            sent.append(request.form.get(REF_FIELD, ""))
        except HTTPException:
            # A form too large to read. Its error page must still show.
            pass
    sent.append(request.args.get(REF_FIELD, ""))
    return sent


def form_ref() -> str:
    """Inside a request: the code in the hidden field of the form sent with
    it, read but not checked, or "". The code in the address is left out."""
    if request.method != "POST":
        return ""
    try:
        return read_ref_code(request.form.get(REF_FIELD, ""))
    except HTTPException:
        # A form too large to read.
        return ""


def typed_ref() -> str:
    """Inside a request: the open code sent with it in a form or in the
    address (?ref=), or "". It is worked out once per request."""
    if "typed_ref" not in g:
        store: ReferralStore = current_app.extensions["referrals"]
        g.typed_ref = ""
        for typed in sent_codes():
            code = read_ref_code(typed)
            if code and store.is_open(code):
                g.typed_ref = code
                break
    return g.typed_ref


def current_ref() -> str:
    """Inside a request: the open code that sent this visitor, or "".
    Outside one, such as in payment_watch.py, always "".

    A code sent with the request wins over the one in the cookie, so the
    latest partner's link counts. It is worked out once per request.
    """
    if not has_request_context():
        return ""
    if "ref_code" not in g:
        code = typed_ref()
        if not code:
            store: ReferralStore = current_app.extensions["referrals"]
            kept = read_ref_code(request.cookies.get(REF_COOKIE, ""))
            if kept and store.is_open(kept):
                code = kept
        g.ref_code = code
    return g.ref_code


def add_referrals(app: Flask, store: ReferralStore) -> None:
    """Takes the app and the codes. Lets forms carry a code, and keeps it in
    a cookie once the visitor sends a form."""
    app.extensions["referrals"] = store
    is_public = app.config["ENV_NAME"] != DEVELOPMENT

    @app.context_processor
    def referral_facts() -> dict:
        """Gives the forms the code that came with this page, or "", and
        the privacy page how long the cookie keeps it."""
        return {
            "ref_code": typed_ref(), "ref_field": REF_FIELD,
            "ref_days": REF_DAYS,
        }

    @app.after_request
    def keep_ref(response):
        """After one of our own forms with an open code was sent and
        accepted, keeps the code in the cookie.

        The code must be in the form's hidden field, not only in the
        address, and the page must check the form token. The pages that
        do not (csrf.EXEMPT_PAGES) answer requests that any website can
        make a browser send, so they never set the cookie.
        """
        if request.method != "POST" or response.status_code >= 400:
            return response
        if request.endpoint is None or request.endpoint in EXEMPT_PAGES:
            return response
        code = typed_ref()
        if not code or code != form_ref():
            return response
        if request.cookies.get(REF_COOKIE) != code:
            response.set_cookie(
                REF_COOKIE, code,
                max_age=int(timedelta(days=REF_DAYS).total_seconds()),
                httponly=True, samesite="Lax",
                # On a public site always, also if a proxy hides the https.
                secure=is_public or request.is_secure,
            )
        return response


# --- The owner's command -----------------------------------------------------

USE = (
    "Use one of:\n"
    "  python -m vama_web.referrals add CODE who it is for\n"
    "  python -m vama_web.referrals close CODE\n"
    "  python -m vama_web.referrals list"
)


def main(arguments: list[str], database: Path | str | None = None) -> int:
    """Adds, closes or lists referral codes. Gives the exit status.

    Without a database file it uses the site's own (instance/orders.db).
    """
    if not arguments or arguments[0] not in ("add", "close", "list"):
        print(USE)
        return 2
    action = arguments[0]
    code = ""
    if action in ("add", "close"):
        if len(arguments) < 2:
            print(USE)
            return 2
        code = read_ref_code(arguments[1])
        if not code:
            print("A code has 3 to 20 letters, digits and hyphens, such as "
                  "PRIYA or SHAADI-2.")
            return 2
    elif len(arguments) != 1:
        print(USE)
        return 2

    if database is None:
        from . import create_app
        from .settings import load_env_file

        load_env_file()
        # Nobody visits this copy of the site, so it needs no SECRET_KEY.
        app = create_app({"ENV_NAME": DEVELOPMENT})
        database = app.config["ORDERS_DB"]
    store = ReferralStore(database)
    now = datetime.now().astimezone()

    if action == "add":
        label = " ".join(arguments[2:])
        if store.add(code, label, now):
            print(f"{code} is ready. Links with ?ref={code} now count for it.")
            return 0
        print(f"{code} already exists. Choose another code.")
        return 1
    if action == "close":
        if store.close(code, now):
            print(f"{code} is closed. New orders no longer save it; orders "
                  "that saved it keep it.")
            return 0
        print(f"{code} was not closed: it is unknown or already closed.")
        return 1
    referrals = store.all()
    if not referrals:
        print("No referral codes yet.")
    for referral in referrals:
        state = "open" if referral.is_open else "closed"
        print(f"{referral.code}  {state}  {referral.label}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
