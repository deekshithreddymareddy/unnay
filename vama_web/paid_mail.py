"""Email the link of an order after a payment through PayU.

Somebody who pays in a UPI app often never comes back to the order page, and
then has paid without knowing where the report is. The page before PayU
(payu_page.py) asks for an email address anyway. With a mail account set up,
the order keeps that address until its link was sent, and then forgets it.
The buyer can refuse this with one tick.

The payment watch calls send_waiting once a minute. So an email also goes out
after a restart, and a slow mail account never holds up a page.
"""

import logging
from collections.abc import Callable
from datetime import datetime, timedelta

from flask import Flask

from .mailer import MailError
from .orders import Order

log = logging.getLogger(__name__)

# After that long without success the address is most likely wrong.
GIVE_UP_AFTER = timedelta(days=2)


def can_mail_links(app: Flask) -> bool:
    """Says whether the site can send links by itself: it needs a mail
    account and its public address (SITE_URL). Without a visitor nothing else
    says where the site is."""
    return bool(app.config["MAILER"] and app.config.get("SITE_URL"))


class PaidMail:
    """Sends the emails that wait, each of them once.

    A server runs several copies of the site, and each has its own watch. So
    the time of the last try is kept in the database, and a copy sends an
    email only after it has written its own time there.
    """

    def __init__(self, app: Flask, text_of: Callable[[Order], str],
                 wait_for: Callable[[timedelta], timedelta]):
        """Takes the app, the function that writes the text of an order's
        email, and the one that says how long to wait after a failure."""
        self._app = app
        self._text_of = text_of
        self._wait_for = wait_for

    def send_waiting(self) -> int:
        """Sends the link of every paid order whose address waits. Gives how
        many were sent."""
        if not can_mail_links(self._app):
            return 0
        mailer = self._app.config["MAILER"]
        orders = self._app.extensions["orders"]
        subject_of = self._app.extensions["order_mail_subject"]
        sent = 0
        for token, paid_at, last in orders.paid_with_address():
            # Asked again for each one: a slow mail account takes a while.
            now = self._app.config["NOW"]()
            wait = self._wait_for(now - paid_at)
            if last and now - datetime.fromisoformat(last) < wait:
                continue
            if not orders.claim_mail(token, last, now):
                continue  # another copy of the site is sending it
            order = orders.get(token, now)
            address = order and orders.mail_to(order)
            if not address:
                continue
            try:
                # The links need a request, and here is none.
                with self._app.test_request_context(
                    base_url=self._app.config["SITE_URL"]
                ):
                    text = self._text_of(order)
                mailer.send(address, subject_of(order),
                            f"Thank you, your payment has arrived.\n\n{text}",
                            now)
            except MailError as error:
                log.error("Order %s: email not sent: %s", order.code, error)
                if now - paid_at < GIVE_UP_AFTER:
                    continue
            else:
                sent += 1
            orders.forget_mail_to(order)
        return sent
