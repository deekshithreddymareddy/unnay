"""Look again at payments whose buyer did not come back.

The order page asks the payment company when it is opened. Someone who pays
and closes the tab, or whose UPI payment is confirmed later, never opens it.
The payment company's notice (/payment-notice) then marks the order paid, but
it cannot reach the owner's own computer, and it can get lost. So a thread
asks about the unpaid orders by itself: often at first, then more and more
rarely, and for WATCH_DAYS at most. It never starts or changes a payment.
"""

import logging
import threading
import time
from datetime import datetime, timedelta

from flask import Flask

from .paid_mail import PaidMail
from .payments import PayUCheckout, RazorpayLinks

log = logging.getLogger(__name__)

WATCH_DAYS = 5
LOOK_EVERY_SECONDS = 60
# The next look comes after a quarter of the payment's age, within these two.
SHORTEST_WAIT = timedelta(minutes=2)
LONGEST_WAIT = timedelta(hours=6)


def wait_for(age: timedelta) -> timedelta:
    """Takes how long ago a payment was started. Gives the time until the
    next look at it."""
    return min(max(age / 4, SHORTEST_WAIT), LONGEST_WAIT)


class PaymentWatch:
    """Remembers when each unpaid order was last looked at."""

    def __init__(self, app: Flask):
        """Takes the app, after add_shop."""
        self._app = app
        self._looked: dict[str, datetime] = {}

    def look(self) -> int:
        """Asks about the unpaid orders whose turn it is. Gives how many of
        them turned out to be paid."""
        now = self._app.config["NOW"]()
        orders = self._app.extensions["orders"]
        waiting = orders.unpaid_since(now - timedelta(days=WATCH_DAYS))
        kept = {}
        found = 0
        for token, started in waiting:
            last = self._looked.get(token, started)
            if now - last < wait_for(now - started):
                kept[token] = last
                continue
            with self._app.app_context():
                if self._app.extensions["check_again"](token) == "paid":
                    found += 1
                    continue
            kept[token] = now
        self._look_for_second(now, kept)
        self._looked = kept
        return found

    def _look_for_second(self, now: datetime, kept: dict) -> None:
        """Takes the time and the times that are kept. Asks about paid orders
        whose buyer went to pay more than once, so that a second payment is
        noted for a refund (care.py). They are looked at as rarely as the
        others."""
        orders = self._app.extensions["orders"]
        oldest = now - timedelta(days=WATCH_DAYS)
        for token, started in orders.paid_with_more_tries(oldest):
            last = self._looked.get(token, started)
            if now - last < wait_for(now - started):
                kept[token] = last
                continue
            with self._app.app_context():
                self._app.extensions["check_for_second"](token)
            kept[token] = now


def start_payment_watch(app: Flask) -> threading.Thread | None:
    """Takes the app. Starts the thread, for PayU and Razorpay only: test
    payments and payments checked by hand have nobody to ask."""
    if not isinstance(app.config["PAYMENTS"], (PayUCheckout, RazorpayLinks)):
        return None
    watch = PaymentWatch(app)
    mail = PaidMail(app, app.extensions["order_mail_text"], wait_for)

    def keep_looking() -> None:
        """Looks once a minute, as long as the site runs. Then sends the
        links that wait for a payment (paid_mail.py)."""
        while True:
            try:
                found = watch.look()
                if found:
                    log.info("Found %s payments of buyers who had not come "
                             "back", found)
            except Exception:
                # The order page and the notices still work.
                log.exception("Looking at open payments failed")
            try:
                mail.send_waiting()
            except Exception:
                # The order page still has the link.
                log.exception("Sending the links of paid orders failed")
            time.sleep(LOOK_EVERY_SECONDS)

    thread = threading.Thread(
        target=keep_looking, name="payment-watch", daemon=True
    )
    thread.start()
    return thread
