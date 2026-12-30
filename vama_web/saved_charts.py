"""Birth details saved under a long random token.

The token is the only thing in the address of a kundli page, so the birth
details never appear in a link. The chart is worked out again from the details
each time, which takes about a millisecond.
"""

import json
import secrets
from datetime import datetime
from pathlib import Path

from vama import Chart, calculate_chart

from .database import open_database

SCHEMA = """
CREATE TABLE IF NOT EXISTS charts (
    token TEXT PRIMARY KEY,
    birth TEXT NOT NULL,
    created_at TEXT NOT NULL  -- moved forward when the same details come again
);
CREATE INDEX IF NOT EXISTS charts_birth ON charts (birth);
"""


def chart_from_birth(birth: dict) -> Chart:
    """Takes saved birth details. Gives the calculated chart."""
    return calculate_chart(
        datetime.fromisoformat(birth["local_time"]),
        birth["latitude"],
        birth["longitude"],
        tz=birth["tz"],
    )


class ChartStore:
    def __init__(self, path: Path | str):
        """Takes the database file path and creates the table if needed."""
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open_database(self._path) as db:
            db.executescript(SCHEMA)

    def save(self, birth: dict, now: datetime) -> str:
        """Takes checked birth details. Gives their secret token.

        The same details always give the same token, so sending the form again
        does not fill the database. The page shows nothing but the chart of
        those details, so sharing it with someone who typed the same is safe.
        """
        birth_text = json.dumps(birth)
        with open_database(self._path) as db:
            # Locks the file, so that a double click cannot save two charts.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT token FROM charts WHERE birth = ?", (birth_text,)
            ).fetchone()
            if row is not None:
                db.execute(
                    "UPDATE charts SET created_at = ? WHERE token = ?",
                    (now.isoformat(), row["token"]),
                )
                return row["token"]
            token = secrets.token_urlsafe(24)
            db.execute(
                "INSERT INTO charts (token, birth, created_at)"
                " VALUES (?, ?, ?)",
                (token, birth_text, now.isoformat()),
            )
        return token

    def get(self, token: str) -> dict | None:
        """Takes a token. Gives the birth details, or None if unknown."""
        with open_database(self._path) as db:
            row = db.execute(
                "SELECT birth FROM charts WHERE token = ?", (token,)
            ).fetchone()
        if row is None:
            return None
        return json.loads(row["birth"])
