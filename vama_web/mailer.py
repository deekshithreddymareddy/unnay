"""Sends the link of an order to an email address, if a mail account is set up.

It is switched on by five settings: MAIL_HOST, MAIL_PORT, MAIL_USER,
MAIL_PASSWORD and MAIL_FROM. Without them the order page offers to open the
visitor's own email app instead.

The address is used for one message. It is never saved and never logged.
"""

import re
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage
from email.utils import format_datetime, formataddr, make_msgid

from vama.brand import SITE_NAME

from .settings import read_setting

SETTINGS = (
    "MAIL_HOST", "MAIL_PORT", "MAIL_USER", "MAIL_PASSWORD", "MAIL_FROM",
)
TIMEOUT_SECONDS = 10
# On this port the connection is encrypted from the start. On all others the
# encryption is switched on after the first hello.
ENCRYPTED_PORT = 465

LONGEST_ADDRESS = 254
# One plain address. No spaces, commas, brackets or line breaks, so nobody can
# add more receivers or write lines into the head of the message.
ADDRESS_SHAPE = re.compile(
    r"[A-Za-z0-9._%+'-]{1,64}@(?:[A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,63}"
)


class MailError(Exception):
    """The message could not be sent. The text never holds the address."""


def read_address(typed: str) -> str:
    """Takes typed text. Gives the email address in it, or "" if it is bad."""
    address = typed.strip()
    if len(address) > LONGEST_ADDRESS:
        return ""
    if not ADDRESS_SHAPE.fullmatch(address):
        return ""
    # Mail servers and PayU refuse a dot at an end of the name, or two.
    name = address.split("@")[0]
    if name[0] == "." or name[-1] == "." or ".." in name:
        return ""
    return address


class Mailer:
    def __init__(
        self, host: str, port: int, user: str, password: str, sender: str
    ):
        """Takes the mail account. sender is the address in "From"."""
        self._host = host
        self._port = port
        self._user = user
        self._password = password
        self._sender = sender
        self._domain = sender.split("@")[1]

    def _connect(self) -> smtplib.SMTP:
        """Gives an encrypted connection. Never sends the password openly."""
        safe = ssl.create_default_context()
        # The domain is given, or the library would send this computer's name.
        if self._port == ENCRYPTED_PORT:
            return smtplib.SMTP_SSL(
                self._host, self._port, local_hostname=self._domain,
                timeout=TIMEOUT_SECONDS, context=safe,
            )
        server = smtplib.SMTP(
            self._host, self._port, local_hostname=self._domain,
            timeout=TIMEOUT_SECONDS,
        )
        try:
            server.starttls(context=safe)
        except Exception:
            server.close()
            raise
        return server

    def send(
        self, address: str, subject: str, text: str, now: datetime
    ) -> None:
        """Takes a checked address, a subject and a text. Sends one message.

        Raises MailError if that does not work.
        """
        if not read_address(address):
            raise MailError("The address is not valid")
        message = EmailMessage()
        # With the name of the site, or the inbox shows a bare address.
        message["From"] = formataddr((SITE_NAME, self._sender))
        message["To"] = address
        message["Subject"] = subject
        message["Date"] = format_datetime(now)
        message["Message-ID"] = make_msgid(domain=self._domain)
        # Asks other programs not to answer, such as holiday notices.
        message["Auto-Submitted"] = "auto-generated"
        message.set_content(text)
        try:
            with self._connect() as server:
                server.login(self._user, self._password)
                server.send_message(
                    message, from_addr=self._sender, to_addrs=[address]
                )
        except (OSError, ValueError) as error:
            # Only the kind of error, because its text can hold the address or
            # the password. All errors of smtplib are OSErrors.
            raise MailError(type(error).__name__) from None


def mailer_from_environment() -> Mailer | None:
    """Gives the Mailer, or None if no mail account is set up.

    Half a mail account is a mistake, so that stops the site from starting.
    """
    values = {}
    missing = []
    for name in SETTINGS:
        values[name] = read_setting(name)
        if not values[name]:
            missing.append(name)
    if len(missing) == len(SETTINGS):
        return None
    if missing:
        raise RuntimeError(
            f"To send email, these settings are missing: {', '.join(missing)}"
        )
    if not values["MAIL_PORT"].isdigit():
        raise RuntimeError("MAIL_PORT must be a whole number, such as 587.")
    if not read_address(values["MAIL_FROM"]):
        raise RuntimeError("MAIL_FROM must be one plain email address.")
    return Mailer(
        values["MAIL_HOST"], int(values["MAIL_PORT"]), values["MAIL_USER"],
        values["MAIL_PASSWORD"], values["MAIL_FROM"],
    )
