# SPDX-License-Identifier: AGPL-3.0-or-later
"""Look after the server: is the site up, is there a backup, is there room?

    .venv/bin/python scripts/watch_site.py

scripts/setup_server.py starts it every 10 minutes. It opens the first page
at SITE_URL the way a visitor does, and looks at the https certificate, the
newest backup, the free disk space, a forgotten trial price, and at orders
that need the owner: a paid report that could not be written, or a payment
that has to go back (/owner/orders shows them). If something is wrong, it
writes to VAMA_ALERT_EMAIL through the mail account of the MAIL_ settings:
once when it starts, once a day while it lasts, and once when
all is well again. Without a mail account it only writes to the server's log
("journalctl -u unnay-watch").

A server that is switched off cannot send this mail. So let a free service
such as UptimeRobot open the first page from outside too (DEPLOY.md).
"""

import argparse
import json
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from scripts.check_site import days_left  # noqa: E402
from vama_web.care import waiting_for_owner  # noqa: E402
from vama_web.mailer import (  # noqa: E402
    MailError, mailer_from_environment, read_address,
)
from vama_web.settings import read_setting, trial_is_over  # noqa: E402

STATE_FILE = PROJECT / "instance" / "watch-state.json"
BACKUPS = PROJECT / "backups"
ORDERS = PROJECT / "instance" / "orders.db"
SECONDS = 30
TRIES = 3  # one lost request is no reason for a mail
FEWEST_DAYS = 14  # Caddy renews a certificate about 30 days before its end
OLDEST_BACKUP_HOURS = 3  # one is made every hour
LEAST_ROOM = 0.10  # part of the disk
REMIND_AFTER = 24 * 3600


def page_problem(site: str) -> str:
    """Takes the address of the site. Gives what is wrong, or ""."""
    problem = ""
    for attempt in range(TRIES):
        if attempt:
            time.sleep(5)
        request = urllib.request.Request(
            f"{site}/", headers={"User-Agent": "Unnay site watch"}
        )
        try:
            with urllib.request.urlopen(request, timeout=SECONDS) as answer:
                if b"</html>" in answer.read():
                    return ""
                problem = "The first page is cut off."
        except (OSError, ValueError) as error:
            problem = f"The site does not open ({error})."
    return problem


def certificate_problem(site: str) -> str:
    """Takes the address of the site. Gives what is wrong, or ""."""
    try:
        days = days_left(urllib.parse.urlsplit(site).hostname)
    except OSError:
        return ""  # then the page does not open either, which is said above
    if days < FEWEST_DAYS:
        return f"The https certificate ends in {days} days."
    return ""


def backup_problem(folder: Path, now: float) -> str:
    """Takes the backup folder and the time. Gives what is wrong, or ""."""
    times = [path.stat().st_mtime for path in folder.glob("orders-*.db")]
    if not times:
        return "There is no backup of the orders."
    hours = int((now - max(times)) // 3600)
    if hours >= OLDEST_BACKUP_HOURS:
        return f"The newest backup is {hours} hours old."
    return ""


def room_problem(folder: Path) -> str:
    """Takes a folder. Gives a sentence if its disk is nearly full."""
    disk = shutil.disk_usage(folder)
    if disk.free < disk.total * LEAST_ROOM:
        return f"The disk is nearly full: {disk.free >> 20} MB are free."
    return ""


def trial_problem() -> str:
    """Gives a sentence if the trial price is still in the settings after
    its last day. The site itself then takes the real prices."""
    if read_setting("VAMA_TRIAL_RUPEES") and trial_is_over():
        return ("The trial price is over but still in the settings. Run "
                "setup_server.py --payments and press Enter for the prices.")
    return ""


def find_problems(site: str, now: float) -> list[str]:
    """Takes the address of the site and the time. Gives all problems."""
    found = (
        page_problem(site), certificate_problem(site),
        backup_problem(BACKUPS, now), room_problem(PROJECT), trial_problem(),
    )
    problems = [problem for problem in found if problem]
    return problems + waiting_for_owner(
        ORDERS, datetime.fromtimestamp(now, timezone.utc)
    )


def kinds(problems: list[str]) -> list[str]:
    """Takes the problems. Gives them without the parts that change while a
    problem stays the same: days, hours, room, and the error in brackets."""
    changing = r"\d+ (?=days|hours|MB)|\(.*\)"
    return sorted(re.sub(changing, "", problem) for problem in problems)


def message_for(problems: list[str], old: dict, now: float) -> str:
    """Takes the problems, what was mailed last ({"kinds", "sent"}) and the
    time. Gives the subject of the mail to send now, or "" for none."""
    if not problems:
        return "Unnay: all is well again" if old.get("kinds") else ""
    if kinds(problems) != old.get("kinds") or \
            now - old.get("sent", 0) >= REMIND_AFTER:
        return "Unnay: please look at the server"
    return ""


def read_state(path: Path) -> dict:
    """Takes the state file. Gives what was mailed last, or {}."""
    try:
        state = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    return state if isinstance(state, dict) else {}


def send(subject: str, problems: list[str], site: str) -> bool:
    """Sends the mail to the owner. Tells whether it went out."""
    mailer = mailer_from_environment()
    address = read_address(read_setting("VAMA_ALERT_EMAIL"))
    if mailer is None or not address:
        print("No mail was sent: the MAIL_ settings or VAMA_ALERT_EMAIL are "
              "missing.")
        return True  # nothing to try again
    text = "\n".join(problems) or "Every check is good again."
    try:
        mailer.send(address, subject, f"{site}\n\n{text}\n",
                    datetime.now(timezone.utc))
    except MailError as error:
        print(f"The mail could not be sent: {error}")
        return False
    return True


def send_test(site: str) -> int:
    """Sends one mail to the owner to try the mail account. Gives 0 if the
    mail company took it, else 1."""
    if mailer_from_environment() is None:
        print("The mail account is not set up.")
        return 1
    if not send("Unnay: the warnings reach you", [
            "This is a test. If something is wrong with the site, or a "
            "buyer's order needs you, a mail like this one comes."], site):
        return 1
    print(f"A test mail is on its way to {read_setting('VAMA_ALERT_EMAIL')}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Looks at everything once. Gives 1 if something is wrong."""
    parser = argparse.ArgumentParser(description="Look after the server.")
    parser.add_argument("--test-mail", action="store_true",
                        help="only send a test mail to VAMA_ALERT_EMAIL")
    arguments = parser.parse_args(argv)
    site = read_setting("SITE_URL").rstrip("/")
    if not site:
        raise SystemExit("SITE_URL is not set.")
    if arguments.test_mail:
        return send_test(site)
    now = time.time()
    problems = find_problems(site, now)
    for problem in problems:
        print(problem)
    subject = message_for(problems, read_state(STATE_FILE), now)
    if subject and send(subject, problems, site):
        STATE_FILE.write_text(
            json.dumps({"kinds": kinds(problems), "sent": now}), "utf-8"
        )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
