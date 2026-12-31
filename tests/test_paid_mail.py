"""The email with the link of an order after a payment through PayU."""

import sqlite3
import threading
import time
from contextlib import closing
from datetime import timedelta

import pytest
from test_payment_links import RecordingMailer
from test_payu import (  # noqa: F401
    EMAIL, PHONE, PHONE_DIGITS, fake, payu_shop, start_payment,
)

from vama_web.paid_mail import GIVE_UP_AFTER, PaidMail
from vama_web.payment_watch import (
    PaymentWatch, start_payment_watch, wait_for,
)


@pytest.fixture
def shop(payu_shop):  # noqa: F811
    """Gives the website with PayU and a mail account."""
    payu_shop.app.config["MAILER"] = RecordingMailer()
    payu_shop.app.config["SITE_URL"] = SITE
    return payu_shop


SITE = "https://unnay.example"


def pay(shop, fake, **typed) -> str:  # noqa: F811
    """Orders, goes to PayU and pays there, but never comes back. Gives the
    order page's address."""
    order, step = start_payment(shop)
    details = {"email": EMAIL, "phone": PHONE} | typed
    assert shop.client.post(step, data=details).status_code == 200
    fake.settle(step.rsplit("/", 1)[1], "499.00")
    return order


def watch(shop) -> PaidMail:
    """Gives what the payment watch uses."""
    return PaidMail(shop.app, shop.app.extensions["order_mail_text"],
                    wait_for)


def stored(shop) -> str:
    """Gives everything in the database."""
    with closing(sqlite3.connect(shop.database)) as db:
        return "\n".join(db.iterdump())


def test_the_email_says_what_was_bought_and_whom_to_ask(shop, fake):  # noqa: F811
    order = pay(shop, fake)
    shop.app.config["CONTACT"] = "help@example.com"
    shop.now += timedelta(minutes=3)
    assert PaymentWatch(shop.app).look() == 1
    assert watch(shop).send_waiting() == 1
    [message] = shop.app.config["MAILER"].sent
    code = shop.saved(order).code
    # The subject names no report: a phone shows it on the locked screen.
    assert message["subject"] == f"Your Unnay Astro report, order {code}"
    assert message["text"] == (
        "Thank you, your payment has arrived.\n\n"
        f"Marriage Timing Report\nOrder number: {code}\n\n"
        f"Open it here:\n{SITE}{order}\n\n"
        "Keep this email. The link works again at any time, on every phone "
        "and computer. You can read on the page or save the PDF there. "
        "Whoever has the link can read it too, so share it only with people "
        "you trust.\n\n"
        "Questions? Write to help@example.com and name the order number.\n"
    )


def test_who_never_comes_back_gets_the_link(shop, fake):  # noqa: F811
    order = pay(shop, fake)
    mail, mailer = watch(shop), shop.app.config["MAILER"]
    assert EMAIL in stored(shop) and PHONE_DIGITS not in stored(shop)
    # Nothing goes out before PayU says that it is paid.
    assert mail.send_waiting() == 0 and mailer.sent == []

    shop.now += timedelta(minutes=3)
    assert PaymentWatch(shop.app).look() == 1
    assert mail.send_waiting() == 1
    [message] = mailer.sent
    assert message["to"] == EMAIL
    assert SITE + order in message["text"]
    assert shop.saved(order).code in message["subject"]
    # Once only, and the address is gone.
    assert mail.send_waiting() == 0 and len(mailer.sent) == 1
    assert EMAIL not in stored(shop)


def test_the_page_says_so_and_takes_a_no(shop, fake):  # noqa: F811
    order, step = start_payment(shop)
    assert "We also email you the link" in shop.page(order)
    assert "we also email you the link" in shop.page(step)
    shop.now += timedelta(minutes=3)
    refused = pay(shop, fake, no_mail="yes")
    shop.page(refused)
    assert shop.saved(refused).paid
    assert not shop.saved(refused).mail_waiting


def test_a_no_on_the_second_try_deletes_the_first_address(shop):
    order, step = start_payment(shop)
    details = {"email": EMAIL, "phone": PHONE}
    shop.client.post(step, data=details)
    assert shop.saved(order).mail_waiting
    shop.client.post(step, data=details | {"no_mail": "yes"})
    assert not shop.saved(order).mail_waiting
    assert EMAIL not in stored(shop)


def test_the_tick_stays_after_a_mistake(shop):
    _, step = start_payment(shop)
    page = shop.client.post(step, data={
        "email": "wrong", "phone": PHONE, "no_mail": "yes"}).text
    assert 'name="no_mail" value="yes" checked' in page


def test_the_order_page_says_that_the_email_is_coming(
    shop, fake,  # noqa: F811
):
    order = pay(shop, fake)
    text = "We are also sending this link"
    assert text in shop.page(order)
    watch(shop).send_waiting()
    assert text not in shop.page(order)


def test_a_failed_email_is_tried_again_and_given_up(shop, fake):  # noqa: F811
    order = pay(shop, fake)
    shop.page(order)
    mail, mailer = watch(shop), shop.app.config["MAILER"]
    mailer.failing = True
    assert mail.send_waiting() == 0 and shop.saved(order).mail_waiting
    mailer.failing = False
    assert mail.send_waiting() == 0  # not every minute
    shop.now += timedelta(minutes=3)
    assert mail.send_waiting() == 1

    order = pay(shop, fake)
    shop.page(order)
    mailer.failing = True
    shop.now += GIVE_UP_AFTER
    assert mail.send_waiting() == 0
    assert not shop.saved(order).mail_waiting


def test_without_a_mail_account_nothing_is_kept(payu_shop, fake):  # noqa: F811
    order, step = start_payment(payu_shop)
    page = payu_shop.page(order)
    assert "We also email you" not in page and "Find my report</a> with" in page
    page = payu_shop.page(step)
    assert "do not store them" in page and "no_mail" not in page
    order = pay(payu_shop, fake)
    assert EMAIL not in stored(payu_shop)
    assert watch(payu_shop).send_waiting() == 0
    assert "We are also sending" not in payu_shop.page(order)


def test_the_privacy_page_says_both(shop):
    page = shop.page("/privacy")
    assert "We keep the email address only to send you the link" in page
    shop.app.config["MAILER"] = None
    page = shop.page("/privacy")
    assert "We keep the email address" not in page
    assert "We do not store them." in page


@pytest.mark.filterwarnings(
    "ignore::pytest.PytestUnhandledThreadExceptionWarning")
def test_the_running_watch_sends_it(shop, fake, monkeypatch):  # noqa: F811
    pay(shop, fake)
    shop.now += timedelta(minutes=3)

    def stop(seconds):
        """Ends the thread after its first round."""
        raise SystemExit

    monkeypatch.setattr("vama_web.payment_watch.time.sleep", stop)
    thread = start_payment_watch(shop.app)
    thread.join(20)
    assert not thread.is_alive()
    assert len(shop.app.config["MAILER"].sent) == 1


class SlowMailer(RecordingMailer):
    """A mail account that needs a moment, as real ones do."""

    def send(self, *args):
        """Waits, then keeps the message."""
        time.sleep(0.3)
        super().send(*args)


def test_several_copies_of_the_site_send_one_email(shop, fake):  # noqa: F811
    """A server runs one copy for each CPU, and each has its own watch."""
    mailer = shop.app.config["MAILER"] = SlowMailer()
    pay(shop, fake)
    shop.now += timedelta(minutes=3)
    assert PaymentWatch(shop.app).look() == 1
    copies = [threading.Thread(target=watch(shop).send_waiting)
              for _ in range(3)]
    for copy in copies:
        copy.start()
    for copy in copies:
        copy.join()
    assert len(mailer.sent) == 1
    assert EMAIL not in stored(shop)
