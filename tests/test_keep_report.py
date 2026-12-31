"""Keep your report: copy, WhatsApp, the visitor's own email app, our email."""

import logging
import re
import smtplib
import ssl
from html import unescape
from urllib.parse import parse_qs, unquote, urlsplit

import pytest
from test_web_shop import Shop

from vama.brand import SITE_NAME
from vama_web import create_app
from vama_web.mailer import (
    SETTINGS, TIMEOUT_SECONDS, MailError, Mailer, mailer_from_environment,
    read_address,
)
from vama_web.payments import TestPayments
from vama_web.rate_limit import WINDOW

BUYER = "buyer@example.org"


class FakeServer:
    """A mail server that only remembers what it is told."""

    log = []  # one entry for each thing that happened, in order
    error = None
    fail_at = ""

    def __init__(self, host, port, local_hostname, timeout, context=None):
        kind = "encrypted" if context else "open"
        FakeServer.log.append((kind, host, port, local_hostname, timeout))
        self.stop("connect")

    def stop(self, step):
        """Raises the wanted error at the wanted step."""
        if FakeServer.error and FakeServer.fail_at == step:
            raise FakeServer.error

    def starttls(self, context):
        assert context.verify_mode == ssl.CERT_REQUIRED
        assert context.check_hostname
        self.stop("starttls")
        FakeServer.log.append(("starttls",))

    def login(self, user, password):
        self.stop("login")
        FakeServer.log.append(("login", user, password))

    def send_message(self, message, from_addr, to_addrs):
        self.stop("send")
        FakeServer.log.append(("send", from_addr, to_addrs, message))

    def close(self):
        FakeServer.log.append(("close",))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None


@pytest.fixture
def server(monkeypatch):
    """Puts the fake mail server in place of the real connection."""
    FakeServer.log = []
    FakeServer.error = None
    FakeServer.fail_at = ""
    monkeypatch.setattr(smtplib, "SMTP", FakeServer)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeServer)
    return FakeServer


@pytest.fixture
def shop(database):
    """Gives the website without a mail account."""
    return Shop(database, TestPayments())


@pytest.fixture
def mail_shop(shop, server):
    """Gives the website with a mail account."""
    shop.app.config["MAILER"] = Mailer(
        "mail.example.com", 587, "user", "secret-password",
        "orders@vama.example",
    )
    return shop


def messages(server) -> list:
    """Gives what was sent: (from, to, message)."""
    return [entry[1:] for entry in server.log if entry[0] == "send"]


# --- Links that work without any set-up ------------------------------------

def test_whatsapp_gets_the_link_and_nothing_else(shop):
    order = shop.paid_order()
    for step in ("paid", "done"):
        page = shop.page(order)
        tag = re.search(r'<a [^>]*href="https://wa\.me/[^>]*>', page)[0]
        address = unescape(re.search('href="([^"]*)"', tag)[1])
        assert parse_qs(urlsplit(address).query) == {
            "text": [f"http://localhost{order}"]
        }
        assert 'rel="noopener noreferrer"' in tag and 'target="_blank"' in tag
        assert f'value="http://localhost{order}"' in page
        shop.client.post(f"{order}/report")


def test_links_use_the_public_address(shop):
    shop.app.config["SITE_URL"] = "https://vama.example/"
    order = shop.paid_order()
    page = unescape(shop.page(order))
    assert f'value="https://vama.example{order}"' in page
    assert "https://wa.me/?text=https%3A%2F%2Fvama.example%2Forder%2F" in page


def test_without_a_mail_account_the_page_opens_the_email_app(shop):
    order = shop.paid_order()
    page = shop.page(order)
    address = unescape(re.search(r'href="(mailto:[^"]*)"', page)[1])
    parts = parse_qs(urlsplit(address).query)
    code = shop.saved(order).code
    assert urlsplit(address).path == ""
    assert parts["subject"] == [f"{SITE_NAME} order {code}"]
    assert parts["body"] == [
        f"Order number: {code}\r\nhttp://localhost{order}"
    ]
    assert "Open my email app" in page
    # It must not pretend that the site can send anything.
    assert "Send me the link" not in page and f"{order}/email" not in page
    response = shop.client.post(f"{order}/email", data={"email": BUYER})
    assert response.status_code == 404


def test_an_unpaid_order_has_nothing_to_keep_yet(mail_shop, server):
    order = mail_shop.order()
    page = mail_shop.page(order)
    assert "wa.me" not in page and "Send me the link" not in page
    response = mail_shop.client.post(f"{order}/email", data={"email": BUYER})
    assert response.status_code == 404
    assert server.log == []


# --- Our own email ---------------------------------------------------------

def test_one_plain_message_with_number_and_link(mail_shop, server):
    order = mail_shop.paid_order()
    code = mail_shop.saved(order).code
    response = mail_shop.client.post(
        f"{order}/email", data={"email": f" {BUYER} "}
    )
    assert response.status_code == 303
    assert BUYER not in response.location
    page = mail_shop.page(response.location.split("#")[0])
    assert "<strong>Sent.</strong>" in page
    assert BUYER not in page
    assert "<strong>Sent.</strong>" not in mail_shop.page(order)

    sender, receivers, message = messages(server)[0]
    assert (sender, receivers) == ("orders@vama.example", [BUYER])
    assert message["To"] == BUYER and message["Subject"].endswith(code)
    assert message["Cc"] is None and message["Bcc"] is None
    assert message.get_content_type() == "text/plain"
    assert not message.is_multipart()
    # The inbox shows the name of the site, not a bare address.
    assert message["From"] == f"{SITE_NAME} <orders@vama.example>"
    assert message.get_content().startswith(
        f"Marriage Timing Report\nOrder number: {code}\n\n"
        f"Open it here:\nhttp://localhost{order}\n\nKeep this email."
    )
    # Encrypted before the password, and without this computer's name.
    steps = [entry[0] for entry in server.log]
    assert steps == ["open", "starttls", "login", "send"]
    assert server.log[0][3:] == ("vama.example", TIMEOUT_SECONDS)
    assert TIMEOUT_SECONDS == 10
    assert message["Message-ID"].endswith("@vama.example>")


def test_port_465_is_encrypted_from_the_start(server):
    from datetime import datetime, timezone

    mailer = Mailer("mail.example.com", 465, "u", "p", "orders@vama.example")
    mailer.send(BUYER, "Subject", "Text", datetime.now(timezone.utc))
    assert [entry[0] for entry in server.log] == ["encrypted", "login", "send"]


@pytest.mark.parametrize("typed", [
    "", "buyer", "buyer@", "@example.org", "buyer@example", "a b@example.org",
    "buyer@example.org\r\nBcc: other@example.org",
    "buyer@example.org\nSubject: Win money",
    "buyer@example.org%0ABcc:other@example.org",
    "buyer@example.org, other@example.org", "buyer@example.org;x@example.org",
    "Buyer <buyer@example.org>", '"a\r\nb"@example.org', "buyer@exa\rmple.org",
    "buyer@example.org\x00", "buyer@[127.0.0.1]", "a" * 300 + "@example.org",
    '"><script>alert(1)</script>@example.org', "büyer@example.org",
])
def test_nothing_can_be_added_to_the_message(mail_shop, server, typed):
    order = mail_shop.paid_order()
    response = mail_shop.client.post(f"{order}/email", data={"email": typed})
    assert response.status_code == 400
    assert "Please enter one email address" in response.text
    assert "<script>alert" not in response.text
    assert server.log == []


def test_mailer_checks_the_address_itself(server):
    from datetime import datetime, timezone

    mailer = Mailer("mail.example.com", 587, "u", "p", "orders@vama.example")
    now = datetime.now(timezone.utc)
    with pytest.raises(MailError):
        mailer.send("a@example.org\nBcc: b@example.org", "S", "T", now)
    # The library refuses line breaks in all other lines of the head.
    with pytest.raises(ValueError):
        mailer.send(BUYER, "S\nBcc: b@example.org", "T", now)
    assert messages(server) == []


def test_usual_addresses_are_accepted():
    for address in (
        "a@example.org", "first.last+vama@mail.example.co.in",
        "o'neil_99@ex-ample.org",
    ):
        assert read_address(f" {address}\n") == address


@pytest.mark.parametrize("step, error", [
    ("connect", TimeoutError("timed out")),
    ("connect", ConnectionRefusedError("refused")),
    ("starttls", smtplib.SMTPNotSupportedError("no STARTTLS")),
    ("login", smtplib.SMTPAuthenticationError(535, b"secret-password")),
    ("login", UnicodeEncodeError("ascii", "secret-password", 0, 1, "no")),
    ("send", smtplib.SMTPRecipientsRefused({BUYER: (550, b"unknown")})),
])
def test_a_failure_is_friendly_and_keeps_the_address_private(
    mail_shop, server, caplog, step, error
):
    caplog.set_level(logging.DEBUG)
    order = mail_shop.paid_order()
    server.fail_at, server.error = step, error
    response = mail_shop.client.post(f"{order}/email", data={"email": BUYER})
    assert response.status_code == 503
    assert "We could not send the email" in response.text
    assert type(error).__name__ in caplog.text
    assert mail_shop.saved(order).code in caplog.text
    assert BUYER not in caplog.text and "secret-password" not in caplog.text
    if step == "starttls":
        # Never goes on without encryption.
        assert [entry[0] for entry in server.log] == ["open", "close"]
    # The address is filled in again, so it can be corrected.
    assert f'value="{BUYER}"' in response.text


def test_the_address_is_never_stored(mail_shop, server):
    order = mail_shop.paid_order()
    mail_shop.client.post(f"{order}/email", data={"email": BUYER})
    assert len(messages(server)) == 1
    assert b"example.org" not in mail_shop.database.read_bytes()


def test_five_emails_for_one_order(mail_shop, server):
    first, second = mail_shop.paid_order(), mail_shop.paid_order()

    def send(order, number):
        return mail_shop.client.post(
            f"{order}/email", data={"email": BUYER},
            environ_base={"REMOTE_ADDR": f"10.0.0.{number}"},
        ).status_code

    for number in range(5):
        assert send(first, number) == 303
    assert send(first, 6) == 429
    assert "Please wait 10 minutes" in mail_shop.client.post(
        f"{first}/email", data={"email": BUYER},
        environ_base={"REMOTE_ADDR": "10.0.0.8"},
    ).text
    assert send(second, 7) == 303
    assert len(messages(server)) == 6
    mail_shop.now += WINDOW
    assert send(first, 6) == 303


def test_ten_emails_from_one_internet_address(mail_shop, server):
    orders = [mail_shop.paid_order() for _ in range(3)]
    answers = []
    for number in range(11):
        answers.append(mail_shop.client.post(
            f"{orders[number % 3]}/email", data={"email": BUYER}
        ).status_code)
    assert answers == [303] * 10 + [429]


# --- Switching it on -------------------------------------------------------

ACCOUNT = {
    "MAIL_HOST": "mail.example.com", "MAIL_PORT": "587", "MAIL_USER": "user",
    "MAIL_PASSWORD": "secret", "MAIL_FROM": "orders@vama.example",
}


def test_email_is_off_without_the_settings(database):
    assert mailer_from_environment() is None
    assert create_app({"ORDERS_DB": database}).config["MAILER"] is None


def test_email_is_on_with_all_settings(monkeypatch, database):
    for name, value in ACCOUNT.items():
        monkeypatch.setenv(name, value)
    app = create_app({"ORDERS_DB": database})
    assert isinstance(app.config["MAILER"], Mailer)


@pytest.mark.parametrize("missing", SETTINGS)
def test_half_an_account_is_a_mistake(monkeypatch, missing):
    for name, value in ACCOUNT.items():
        if name != missing:
            monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeError, match=missing):
        mailer_from_environment()


@pytest.mark.parametrize("name, value", [
    ("MAIL_PORT", "smtp"), ("MAIL_FROM", "Unnay Astro"),
    ("MAIL_FROM", "a@example.org, b@example.org"),
])
def test_wrong_values_stop_the_site(monkeypatch, name, value):
    for setting, right in ACCOUNT.items():
        monkeypatch.setenv(setting, right)
    monkeypatch.setenv(name, value)
    with pytest.raises(RuntimeError, match=name):
        mailer_from_environment()


def test_email_text_survives_a_mail_program(mail_shop, server):
    """Long links must not be cut by the encoding of the message."""
    import email
    from email import policy

    order = mail_shop.paid_order()
    mail_shop.client.post(f"{order}/email", data={"email": BUYER})
    raw = messages(server)[0][2].as_bytes()
    received = email.message_from_bytes(raw, policy=policy.default)
    assert order in received.get_content()
    assert unquote(order) == order
