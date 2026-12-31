# SPDX-License-Identifier: AGPL-3.0-or-later
"""Set up a new Linux server for the public site, or bring it up to date.

For a fresh server with Ubuntu 24.04 or Debian 13 that does nothing else:

    sudo apt update && sudo apt install -y git
    sudo git clone https://github.com/YOUR-NAME/unnay /srv/unnay
    sudo python3 /srv/unnay/scripts/setup_server.py

It asks for the domain, for the support address that visitors see, and for
your legal name and postal address, which the law asks a shop to show. Then it
installs the programs, makes the secret keys, starts the site, gets an https
certificate (Caddy does that by itself), closes the firewall except for SSH
and the website, makes a backup every hour, installs security updates by
itself, and looks every 10 minutes if all is well.

Nothing is on sale until you add the live PayU key and salt:

    sudo python3 /srv/unnay/scripts/setup_server.py --payments

To let the site send emails (order links, and warnings to you):

    sudo python3 /srv/unnay/scripts/setup_server.py --mail

To change your name, address, phone, grievance officer or GST number, or to
write down the day of your yearly dark-pattern check:

    sudo python3 /srv/unnay/scripts/setup_server.py --details

After new code was published, bring the server up to date:

    cd /srv/unnay && sudo git pull && sudo python3 scripts/setup_server.py

It can be run again at any time. The settings are in /etc/unnay/env, and
answers that are there already are not asked again. This is the small setup
without Cloudflare; DEPLOY.md has the rest.
"""

import argparse
import getpass
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SETTINGS = Path("/etc/unnay/env")
UNITS = Path("/etc/systemd/system")
CADDYFILE = Path("/etc/caddy/Caddyfile")
JOURNAL = Path("/etc/systemd/journald.conf.d/unnay.conf")
CLOCK = Path("/etc/systemd/timesyncd.conf.d/unnay.conf")
SSH_FOLDER = Path("/run/sshd")
UPDATES = Path("/etc/apt/apt.conf.d/52unnay")
INDIA = timezone(timedelta(hours=5, minutes=30))
USER = "unnay"
FIRST_PORT = 8001
# The versions of Python that the tests ran with and that every package in
# requirements.txt has a ready file for.
GOOD_PYTHONS = ((3, 12), (3, 13))
PROGRAMS = ("python3-venv", "caddy", "ufw", "unattended-upgrades")
# One process needs about 200 MB, and more while it draws PDF files.
MEMORY_OF_ONE = 700
OURS = "# Made by scripts/setup_server.py. Changes here are written over."

SITE_UNIT = """{ours}
[Unit]
Description=Unnay Astro on port %i
After=network-online.target
Wants=network-online.target

[Service]
User={user}
WorkingDirectory={project}
EnvironmentFile={settings}
Environment=VAMA_PORT=%i
ExecStart={project}/.venv/bin/python serve.py
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
ProtectSystem=strict
ReadWritePaths={project}/instance

[Install]
WantedBy=multi-user.target
"""

BACKUP_UNIT = """{ours}
[Unit]
Description=Backup of the Unnay Astro orders

[Service]
Type=oneshot
User={user}
WorkingDirectory={project}
ExecStart={project}/.venv/bin/python scripts/backup_database.py \
instance/orders.db {project}/backups --keep-days 14
"""

BACKUP_TIMER = """{ours}
[Unit]
Description=Backup of the Unnay Astro orders every hour

[Timer]
# An order that is not in a copy is lost with the server.
OnCalendar=*:25
Persistent=true

[Install]
WantedBy=timers.target
"""

WATCH_UNIT = """{ours}
[Unit]
Description=Look if the Unnay Astro site is well

[Service]
Type=oneshot
User={user}
WorkingDirectory={project}
EnvironmentFile={settings}
ExecStart={project}/.venv/bin/python scripts/watch_site.py
"""

WATCH_TIMER = """{ours}
[Unit]
Description=Look every 10 minutes if the Unnay Astro site is well

[Timer]
OnCalendar=*:0/10

[Install]
WantedBy=timers.target
"""

MAIL_TEST_UNIT = """{ours}
[Unit]
Description=Try the mail account of the Unnay Astro site

[Service]
Type=oneshot
User={user}
WorkingDirectory={project}
EnvironmentFile={settings}
ExecStart={project}/.venv/bin/python scripts/watch_site.py --test-mail
"""

# The directions of CERT-In of 28 April 2022 ask for the logs of 180 days and
# for a clock that follows the servers of NIC. LOG_DAYS in vama_web/cleanup.py
# is the same number, for the privacy page.
JOURNAL_TEXT = """{ours}
[Journal]
Storage=persistent
MaxRetentionSec=180day
MaxFileSec=1week
SystemMaxUse=4G
"""

CLOCK_TEXT = """{ours}
[Time]
NTP=samay1.nic.in samay2.nic.in 0.in.pool.ntp.org
"""

# Security updates come by themselves. If one needs a new start of the
# server, that happens at 22:00 UTC, 3:30 at night in India.
UPDATES_TEXT = """// Made by scripts/setup_server.py.
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "22:00";
"""

# The address of a private page is its key, and what stands behind a question
# mark can be one too. So the log gets neither.
PRIVATE_PART = (
    r"(/(?:kundli|order|gift|test-payment)/|/payu/(?:pay|back)/)[^/?]+|\?.*"
)

CADDY_SITE = """{ours}
{{
    # Every log, also one about a fault, leaves the secret part of a private
    # link out.
    log default {{
        output stderr
        format filter {{
            wrap json
            fields {{
                request>uri regexp `{private}` `${{1}}*`
                request>headers delete
                resp_headers delete
            }}
        }}
    }}
}}

{domain} {{
    # Browsers use only https here for the next 30 days.
    header Strict-Transport-Security max-age=2592000
    # Who opened what and when, written as the first block says.
    log
    reverse_proxy {places} {{
        lb_policy least_conn
        # While one process starts again, the others answer.
        lb_try_duration 20s
    }}
}}
"""

CADDY_WWW = """
www.{domain} {{
    redir https://{domain}{{uri}} permanent
}}
"""


# --- Answers and settings ----------------------------------------------------

def clean_domain(text: str) -> str:
    """Takes what the owner typed. Gives the bare domain, or "" if it is not
    one: "https://www.Example.in/" gives "example.in"."""
    name = text.strip().lower()
    name = re.sub(r"^https?://", "", name).rstrip("/")
    name = name.removeprefix("www.")
    part = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    if re.fullmatch(rf"(?:{part}\.)+[a-z][a-z0-9-]*[a-z0-9]", name):
        return name
    return ""


def clean_contact(text: str) -> str:
    """Takes what the owner typed. Gives the email address or phone number,
    or "" if it is neither."""
    contact = text.strip()
    if re.fullmatch(r"[^@\s\"\\]+@[^@\s\"\\]+\.[^@\s\"\\]+", contact):
        return contact
    digits = re.sub(r"\D", "", contact)
    if re.fullmatch(r"\+?[\d -]+", contact) and 10 <= len(digits) <= 13:
        return contact
    return ""


def clean_source(text: str) -> str:
    """Takes the address of the code, as git or the owner writes it. Gives
    the https address of its page, or ""."""
    address = text.strip().removesuffix("/").removesuffix(".git")
    address = re.sub(r"^git@([\w.-]+):", r"https://\1/", address)
    # A name or key in front of the host is private.
    address = re.sub(r"^https://[^/@]*@", "https://", address)
    if "your-name" in address.lower():
        return ""
    if re.fullmatch(r"https://[\w.-]+/[\w./~-]+", address):
        return address
    return ""


def clean_line(text: str) -> str:
    """Takes a name or an address that the owner typed. Gives it on one line,
    or "" if it is too short or has a character that cannot be used."""
    line = " ".join(text.split())
    if len(line) < 3 or len(line) > 300 or re.search(r"[\"\\<>]", line):
        return ""
    return line


def clean_phone(text: str) -> str:
    """Takes what the owner typed. Gives the phone number, or ""."""
    number = clean_contact(text)
    return "" if "@" in number else number


def clean_email(text: str) -> str:
    """Takes what the owner typed. Gives the email address, or ""."""
    address = clean_contact(text)
    return address if "@" in address else ""


def clean_gstin(text: str) -> str:
    """Takes what the owner typed. Gives the GST number, or ""."""
    number = text.strip().upper()
    shape = r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]"
    return number if re.fullmatch(shape, number) else ""


def clean_past_day(text: str) -> str:
    """Takes what the owner typed. Gives a day such as 2027-01-01 that is not
    in the future, or ""."""
    try:
        day = date.fromisoformat(text.strip())
    except ValueError:
        return ""
    return day.isoformat() if day <= datetime.now(INDIA).date() else ""


def clean_host(text: str) -> str:
    """Takes what the owner typed. Gives the name of a mail server, or ""."""
    return clean_domain(text) if "://" not in text else ""


def clean_port(text: str) -> str:
    """Takes what the owner typed. Gives the port of a mail server, or ""."""
    return text.strip() if text.strip() in ("587", "465", "2525") else ""


def clean_secret(text: str) -> str:
    """Takes a user name or password for the mail server. Gives it, or ""."""
    secret = text.strip()
    return secret if re.fullmatch(r"[^\s\"\\]{1,300}", secret) else ""


def clean_app_password(text: str) -> str:
    """Takes the app password of a Gmail account: 16 letters, which Google
    shows in four groups. Gives them without the spaces, or ""."""
    letters = "".join(text.split()).lower()
    return letters if re.fullmatch(r"[a-z]{16}", letters) else ""


def clean_payu_key(text: str) -> str:
    """Takes what the owner typed. Gives the PayU key, or ""."""
    key = text.strip()
    return key if re.fullmatch(r"[A-Za-z0-9]{4,64}", key) else ""


def clean_payu_salt(text: str) -> str:
    """Takes what the owner typed. Gives the PayU salt, or ""."""
    salt = text.strip()
    return salt if re.fullmatch(r"[^|\s\"'\\]{8,512}", salt) else ""


def clean_rupees(text: str) -> str:
    """Takes what the owner typed. Gives a whole number from 1 to 99 as text,
    or ""."""
    number = text.strip()
    return number if re.fullmatch(r"[1-9]\d?", number) else ""


def ask(question: str, clean, hidden: bool = False, empty: bool = False):
    """Takes a question and the function that checks the answer. Asks until
    the answer is right. Gives the clean answer.

    A hidden answer does not show on the screen. With empty, only Enter is
    an answer too and gives "".
    """
    while True:
        typed = getpass.getpass(question) if hidden else input(question)
        if empty and not typed.strip():
            return ""
        answer = clean(typed)
        if answer:
            return answer
        print("That does not look right. Please type it again.")


def read_settings(text: str) -> dict[str, str]:
    """Takes the text of the settings file. Gives the names and values."""
    settings = {}
    for line in text.splitlines():
        name, equals, value = line.partition("=")
        if equals and not name.startswith("#"):
            settings[name.strip()] = value.strip().strip('"')
    return settings


def settings_text(settings: dict[str, str]) -> str:
    """Takes the names and values. Gives the text of the settings file.

    systemd reads it. A value with a quotation mark, a backslash or a new
    line could change other settings, so it stops the setup.
    """
    lines = ["# The settings of the public site. Private: they hold keys."]
    for name, value in settings.items():
        if re.search(r"[\"\\\r\n]", value):
            raise SystemExit(f"{name} has a character that cannot be used.")
        lines.append(f'{name}="{value}"')
    return "\n".join(lines) + "\n"


def complete_settings(old: dict[str, str], source: str) -> dict[str, str]:
    """Takes the settings so far and the address of the code. Asks for what
    is missing and makes the keys. Gives all settings.

    Everything that is set already stays as it is.
    """
    new = dict(old)
    if not new.get("SITE_URL"):
        domain = ask("Your domain, such as example.in: ", clean_domain)
        new["SITE_URL"] = f"https://{domain}"
    if not new.get("VAMA_CONTACT"):
        new["VAMA_CONTACT"] = ask(
            "Email address or phone number for visitors who need help: ",
            clean_contact,
        )
    if not new.get("SOURCE_URL"):
        new["SOURCE_URL"] = source or ask(
            "Address of your published code (https://github.com/...): ",
            clean_source,
        )
    if not (new.get("VAMA_LEGAL_NAME") and new.get("VAMA_ADDRESS")):
        new = with_details(new)
    new["VAMA_ENV"] = "production"
    new.setdefault("SECRET_KEY", secrets.token_hex(32))
    new.setdefault("VAMA_OWNER_KEY", secrets.token_hex(32))
    # Only Caddy stands in front of the site.
    new.setdefault("PROXY_COUNT", "1")
    return new


# What the law asks a shop to show: the setting, the question, the check and
# whether only Enter is an answer too.
DETAILS = (
    ("VAMA_LEGAL_NAME", "Your full name as on your PAN card, or the name of "
     "your company", clean_line, False),
    ("VAMA_ADDRESS", "Postal address in one line, with the PIN code. "
     "Everybody can read it", clean_line, False),
    ("VAMA_PHONE", "Phone number for customers", clean_phone, True),
    ("VAMA_GRIEVANCE_OFFICER", "Name of the person for complaints, or Enter "
     "if it is you", clean_line, True),
    ("VAMA_GRIEVANCE_CONTACT", "Their email or phone, or Enter for the "
     "support address", clean_contact, True),
    ("VAMA_GSTIN", "GST number, or Enter if you have none", clean_gstin,
     True),
    ("VAMA_AUDIT_DATE", "Day you finished the dark-pattern check in "
     "LAUNCH_LEGAL.md, such as 2027-01-01, or Enter if not yet",
     clean_past_day, True),
)


def with_details(old: dict[str, str]) -> dict[str, str]:
    """Takes the settings. Asks who sells here. Gives the settings with the
    answers. Enter keeps an answer that is there, and "-" takes one that is
    not needed away."""
    new = dict(old)
    print("The law asks a shop to show who sells. Visitors see these answers.")
    for name, question, clean, optional in DETAILS:
        kept = new.get(name, "")
        note = f" [{kept}]" if kept else ""

        def check(text: str) -> str:
            """Takes the typed text. Gives the answer, "-" to take it away."""
            return "-" if optional and text.strip() == "-" else clean(text)

        typed = ask(f"{question}{note}: ", check,
                    empty=optional or bool(kept))
        if typed == "-":
            new.pop(name, None)
        elif typed:
            new[name] = typed
    return new


def with_mail(old: dict[str, str]) -> dict[str, str]:
    """Takes the settings. Asks for the mail account and for the address that
    gets the warnings. Gives the settings with them."""
    new = dict(old)
    sender = ask("Address that sends, such as orders@your-site: ",
                 clean_email)
    new["MAIL_FROM"] = sender
    if sender.lower().endswith("@gmail.com"):
        print("Google wants an app password here, never the normal one: 16")
        print("letters from https://myaccount.google.com/apppasswords. They do")
        print("not show on the screen. A new Google password ends them.")
        new |= {"MAIL_HOST": "smtp.gmail.com", "MAIL_PORT": "587",
                "MAIL_USER": sender}
        new["MAIL_PASSWORD"] = ask("App password: ", clean_app_password,
                                   hidden=True)
    else:
        print("Your mail company names the server, the port, the user and the")
        print("password for SMTP. The password does not show on the screen.")
        new["MAIL_HOST"] = ask("SMTP server: ", clean_host)
        new["MAIL_PORT"] = ask("Port (587 or 465): ", clean_port)
        new["MAIL_USER"] = ask("User: ", clean_secret)
        new["MAIL_PASSWORD"] = ask("Password: ", clean_secret, hidden=True)
    new["VAMA_ALERT_EMAIL"] = ask("Your own address, for warnings: ",
                                  clean_email)
    return new


def with_payments(old: dict[str, str]) -> dict[str, str]:
    """Takes the settings. Asks for the live PayU key and salt, and for a
    small trial amount. Gives the settings with them."""
    new = dict(old)
    print("The live key and salt are in the PayU Dashboard under Developer,")
    print("API Keys. What you type does not show on the screen.")
    if not (new.get("PAYU_KEY") and new.get("PAYU_SALT")):
        new["PAYU_KEY"] = ask("PayU key: ", clean_payu_key, hidden=True)
        new["PAYU_SALT"] = ask("PayU salt: ", clean_payu_salt, hidden=True)
    else:
        print("They are set already. Press Enter twice to keep them.")
        for name, clean in (("PAYU_KEY", clean_payu_key),
                            ("PAYU_SALT", clean_payu_salt)):
            typed = ask(f"New {name}: ", clean, hidden=True, empty=True)
            new[name] = typed or new[name]
    new["PAYMENT_MODE"] = "payu"
    new["PAYU_ENV"] = "live"
    print("For your own trial purchase, PayU can take a few rupees instead")
    print("of the real price. This then counts for every buyer.")
    trial = ask("Rupees for the trial, or Enter for the real prices: ",
                clean_rupees, empty=True)
    new.pop("VAMA_TRIAL_RUPEES", None)
    new.pop("VAMA_TRIAL_UNTIL", None)
    if trial:
        new["VAMA_TRIAL_RUPEES"] = trial
        # A forgotten trial ends by itself (see end_trial_later).
        new["VAMA_TRIAL_UNTIL"] = f"{datetime.now(INDIA):%Y-%m-%d}"
    return new


# --- Files for the server ----------------------------------------------------

def number_of_processes(cpus: int, memory: int) -> int:
    """Takes the number of CPUs and the memory in MB. Gives how many
    processes of the site to run: one for each CPU, but one CPU of three or
    more stays free for the rest."""
    wanted = max(min(cpus, 2), cpus - 1)
    return max(1, min(wanted, memory // MEMORY_OF_ONE))


def fill(text: str, **more) -> str:
    """Takes one of the texts above. Gives it with this server's places."""
    return text.format(ours=OURS, user=USER, project=PROJECT,
                       settings=SETTINGS, **more)


def caddy_text(domain: str, ports: list[int], www: bool) -> str:
    """Takes the domain, the ports and whether www. leads here too. Gives the
    Caddyfile."""
    places = " ".join(f"127.0.0.1:{port}" for port in ports)
    text = fill(CADDY_SITE, domain=domain, places=places,
                private=PRIVATE_PART)
    if www:
        text += CADDY_WWW.format(domain=domain)
    return text


def write_private(path: Path, text: str) -> None:
    """Takes a path and a text. Writes a file that only root can read."""
    path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    new = path.with_suffix(".new")
    new.unlink(missing_ok=True)
    handle = os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        file.write(text)
    new.replace(path)


def write_file(path: Path, text: str) -> None:
    """Takes a path and a text. Writes it, with its folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")


def write_caddyfile(text: str) -> None:
    """Takes the new Caddyfile. Keeps a copy of one that is not ours."""
    if CADDYFILE.exists():
        old = CADDYFILE.read_text("utf-8")
        kept = CADDYFILE.with_name("Caddyfile.before-unnay")
        if not old.startswith(OURS) and not kept.exists():
            kept.write_text(old, "utf-8")
    CADDYFILE.write_text(text, "utf-8")


# --- The steps on the server -------------------------------------------------

def run(*words: str, quiet: bool = False) -> str:
    """Runs a program. Gives what it printed. Stops the setup if it fails.

    With quiet, a program that fails or is not there gives "" instead.
    """
    environment = os.environ | {"DEBIAN_FRONTEND": "noninteractive"}
    if quiet and not shutil.which(words[0]):
        return ""
    answer = subprocess.run(
        words, env=environment, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if answer.returncode and not quiet:
        print(answer.stdout[-3000:])
        raise SystemExit(f"This step failed: {' '.join(words[:4])}")
    return "" if answer.returncode else answer.stdout


def check_server() -> None:
    """Stops the setup on a computer that it does not fit."""
    if sys.platform != "linux" or not Path("/run/systemd/system").exists():
        raise SystemExit("This is for a Linux server with systemd.")
    if os.geteuid() != 0:
        raise SystemExit("Start it with sudo.")
    if sys.version_info[:2] not in GOOD_PYTHONS:
        raise SystemExit("Use a server with Ubuntu 24.04 or Debian 13.")


def leads_somewhere(name: str) -> str:
    """Takes a domain. Gives the internet address it leads to, or ""."""
    try:
        return socket.getaddrinfo(name, 443, type=socket.SOCK_STREAM)[0][4][0]
    except OSError:
        return ""


def install(processes: int) -> None:
    """Installs the programs, the user, the folders and the services."""
    print("1 of 4: installing programs. This takes a few minutes.")
    run("apt-get", "update")
    run("apt-get", "install", "-y", *PROGRAMS)
    if not run("id", USER, quiet=True):
        run("adduser", "--system", "--group", "--no-create-home", USER)
    python = str(PROJECT / ".venv" / "bin" / "python")
    if not Path(python).exists():
        run(sys.executable, "-m", "venv", str(PROJECT / ".venv"))
    run(python, "-m", "pip", "install", "-q", "-r",
        str(PROJECT / "requirements.txt"))
    # The site itself may write only its own data, never its code.
    run(python, "-m", "compileall", "-q", str(PROJECT / "vama"),
        str(PROJECT / "vama_web"))
    for name in ("instance", "backups"):
        run("install", "-d", "-m", "700", "-o", USER, "-g", USER,
            str(PROJECT / name))
    (UNITS / "unnay@.service").write_text(fill(SITE_UNIT), "utf-8")
    (UNITS / "unnay-backup.service").write_text(fill(BACKUP_UNIT), "utf-8")
    (UNITS / "unnay-backup.timer").write_text(fill(BACKUP_TIMER), "utf-8")
    (UNITS / "unnay-watch.service").write_text(fill(WATCH_UNIT), "utf-8")
    (UNITS / "unnay-watch.timer").write_text(fill(WATCH_TIMER), "utf-8")
    (UNITS / "unnay-mail-test.service").write_text(
        fill(MAIL_TEST_UNIT), "utf-8")
    write_file(JOURNAL, fill(JOURNAL_TEXT))
    write_file(CLOCK, fill(CLOCK_TEXT))
    write_file(UPDATES, UPDATES_TEXT)
    run("systemctl", "daemon-reload")
    run("systemctl", "restart", "systemd-journald")
    # A server that keeps its time in another way has no timesyncd.
    run("systemctl", "restart", "systemd-timesyncd", quiet=True)
    run("systemctl", "enable", "--now", "unnay-backup.timer")


def answers(address: str, domain: str, seconds: int) -> bool:
    """Takes a web address and the site's domain. Tries for some seconds.
    Tells whether the site answers there."""
    request = urllib.request.Request(
        address, headers={"Host": domain, "X-Forwarded-Proto": "https",
                          "X-Forwarded-For": "127.0.0.1"},
    )
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            with urllib.request.urlopen(request, timeout=10) as answer:
                return answer.status == 200
        except (OSError, urllib.error.URLError):
            time.sleep(2)
    return False


def start_site(domain: str, ports: list[int]) -> None:
    """Starts the processes one after the other, so that a running site stays
    reachable."""
    print("2 of 4: starting the site.")
    for port in ports:
        name = f"unnay@{port}"
        run("systemctl", "enable", name)
        run("systemctl", "restart", name)
        if not answers(f"http://127.0.0.1:{port}/", domain, 60):
            print(run("journalctl", "-u", name, "-n", "15", "--no-pager",
                      "-o", "cat", quiet=True))
            raise SystemExit("The site did not start. The reason is above.")


def try_mail() -> None:
    """Sends a test mail and says how it went. A wrong password would show
    only when a warning does not arrive."""
    since = f"@{int(time.time())}"
    run("systemctl", "start", "unnay-mail-test.service", quiet=True)
    print(run("journalctl", "-u", "unnay-mail-test.service", "--since", since,
              "_TRANSPORT=stdout", "-o", "cat", "--no-pager",
              quiet=True).strip()
          or "The test mail could not be tried.")


def end_trial_later() -> None:
    """Starts the site again just after midnight in India, so that it stops
    taking the trial price. After a new start of the server it looks at the
    last day of the trial anyway."""
    now = datetime.now(INDIA)
    midnight = datetime(now.year, now.month, now.day, tzinfo=INDIA)
    seconds = int((midnight + timedelta(days=1) - now).total_seconds()) + 60
    run("systemctl", "stop", "unnay-trial-end.timer", quiet=True)
    run("systemd-run", "--unit=unnay-trial-end", f"--on-active={seconds}",
        "/bin/systemctl", "restart", "unnay@*")


def close_firewall() -> None:
    """Opens the ports of SSH and the website and closes all others."""
    print("4 of 4: closing the firewall.")
    # Ubuntu starts SSH only when somebody connects. Before that this folder
    # is missing, and without it sshd does not tell its port.
    SSH_FOLDER.mkdir(mode=0o755, exist_ok=True)
    ports = re.findall(r"^port (\d+)$", run("sshd", "-T", quiet=True), re.M)
    if not ports:
        print("THE FIREWALL IS NOT ON: the port of SSH was not found, and")
        print("closing it would lock you out. If your port is 22:")
        print("sudo ufw allow 22,80,443/tcp && sudo ufw enable")
        return
    for port in [*ports, "80", "443"]:
        run("ufw", "allow", f"{port}/tcp")
    run("ufw", "--force", "enable")


def say_result(domain: str, settings: dict[str, str]) -> None:
    """Tries the public address and says what works and what comes next."""
    print()
    if answers(f"https://{domain}/", domain, 60):
        print(f"The site is online: https://{domain}")
        print("Look at it from outside, on your own computer:")
        print(f"python scripts/check_site.py https://{domain} --order")
    else:
        place = leads_somewhere(domain) or "nowhere yet"
        own = run("hostname", "-I", quiet=True).strip()
        print(f"The site runs, but https://{domain} does not answer yet.")
        print(f"The domain leads to: {place}")
        print(f"This server has the addresses: {own}")
        print("At your domain company, set the A record to this server. The")
        print("certificate then comes by itself within some minutes.")
    print("Your own pages with the daily counts, a buyer's order and the new")
    print("reviews are /owner/stats?key=..., /owner/orders?key=... and")
    print("/owner/reviews?key=... with the VAMA_OWNER_KEY from")
    print(f"{SETTINGS}.")
    if settings.get("PAYMENT_MODE") != "payu":
        print("Nothing is on sale yet. When PayU has approved the account:")
        print(f"sudo python3 {PROJECT}/scripts/setup_server.py --payments")
    elif settings.get("VAMA_TRIAL_RUPEES"):
        print("TRIAL: every buyer pays only "
              f"Rs {settings['VAMA_TRIAL_RUPEES']} until midnight in India.")
        print("After your own test, run the same command again and press")
        print("Enter for the real prices at once.")
    if not settings.get("VAMA_ALERT_EMAIL"):
        print("To get a mail when the site is down, run this with --mail.")


def main(argv: list[str] | None = None) -> None:
    """Sets the server up."""
    parser = argparse.ArgumentParser(
        description="Set up a server for the public site (see DEPLOY.md)."
    )
    parser.add_argument("--payments", action="store_true",
                        help="add or change the PayU key and salt")
    parser.add_argument("--details", action="store_true",
                        help="change who sells: name, address, GST number")
    parser.add_argument("--mail", action="store_true",
                        help="add or change the mail account")
    arguments = parser.parse_args(argv)
    check_server()

    old = {}
    if SETTINGS.exists():
        old = read_settings(SETTINGS.read_text("utf-8"))
    origin = run("git", "-C", str(PROJECT), "remote", "get-url", "origin",
                 quiet=True)
    if arguments.details and old:
        old = with_details(old)
    settings = complete_settings(old, clean_source(origin))
    if arguments.mail:
        settings = with_mail(settings)
    if arguments.payments:
        settings = with_payments(settings)
    write_private(SETTINGS, settings_text(settings))

    memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") >> 20
    processes = number_of_processes(os.cpu_count() or 1, memory)
    ports = list(range(FIRST_PORT, FIRST_PORT + processes))
    domain = settings["SITE_URL"].removeprefix("https://")
    install(processes)
    start_site(domain, ports)
    if settings.get("VAMA_TRIAL_RUPEES"):
        end_trial_later()
    # The first backup at once. The watch looks for one.
    run("systemctl", "start", "unnay-backup.service")
    print("3 of 4: connecting the domain.")
    write_caddyfile(
        caddy_text(domain, ports, bool(leads_somewhere(f"www.{domain}")))
    )
    run("systemctl", "enable", "caddy")
    run("systemctl", "restart", "caddy")
    run("systemctl", "enable", "--now", "unnay-watch.timer")
    close_firewall()
    say_result(domain, settings)
    if arguments.mail:
        print()
        try_mail()


if __name__ == "__main__":
    main()
