"""Payments through the owner's fixed link (PAYMENT_MODE=manual_link).

1. The buyer presses Pay on the order page. ManualLink.start (payments.py)
   notes a payment and sends the buyer back to the order page. It now shows
   the payment link, the amount and the order number to write in the payment
   note (_pay_by_link.html). The order waits for payment.
2. If the site can send email (mailer.py), the buyer can leave an address
   there. It is kept only until the link is sent, and at most KEEP_DAYS
   (cleanup.py). The buyer can delete it again.
3. The owner checks the bank or UPI account by hand, finds the order number
   in the payment note, and marks the order paid on /owner/payments?key=...
   That page uses VAMA_OWNER_KEY, the same key as /owner/stats, and does not
   exist without it. Marking an order paid sends the waiting email.

Nothing here works in another payment mode: the pages give 404 there.
"""

import logging
from collections.abc import Callable
from datetime import datetime, timedelta

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.brand import SITE_NAME

from .counts import INDIA, PAYMENT_DONE, count, product_key
from .mailer import MailError, read_address
from .offers import product_as_sold
from .order_code import read_code
from .orders import HandPayment, Order, OrderStore
from .owner_page import check_owner_key
from .payments import MANUAL_PREFIX, ManualLink

log = logging.getLogger(__name__)

# Orders marked paid in this many days are listed again, so the owner can
# check what was done.
PAID_DAYS_SHOWN = 7
# More than any email address. What is longer is not shown again.
LONGEST_TYPED = 300
# What the owner's page says after a button, from the address it comes back
# to. Only these words are shown, never text from the address itself.
MAIL_STATES = {
    "sent": "The link was emailed to the buyer, and the address deleted.",
    "failed": "The email could not be sent. The address is kept, so you can "
              "try again below.",
    "none": "No email was sent. The order page shows what was bought as "
            "soon as the buyer opens it again.",
    "already": "This order was already marked paid. Nothing was changed.",
}


def is_paid_by_hand(orders: OrderStore, order: Order) -> bool:
    """Takes an order. Gives True if its buyer pressed Pay for the owner's
    link, so it may be marked paid by hand."""
    for checkout in orders.checkouts(order):
        if checkout.payment_id.startswith(MANUAL_PREFIX):
            return True
    return False


def owner_line(payment: HandPayment) -> dict:
    """Takes an order paid through the owner's link. Gives its line on the
    owner's page: the order number, what was bought, the amount and when."""
    product = product_as_sold(
        payment.product, payment.report_ids, payment.amount
    )
    title = product.title if product is not None else payment.product
    if payment.is_gift:
        title = f"Gift: {title}"
    return {
        "code": payment.code,
        "title": title,
        "amount": payment.amount,
        "started": time_label(payment.started_at),
        "paid": time_label(payment.paid_at),
        "mail_waiting": payment.mail_waiting,
    }


def time_label(moment: str) -> str:
    """Takes an ISO time, or "". Gives it in India time, such as
    "10 Dec 2026, 19:35 IST"."""
    if not moment:
        return ""
    when = datetime.fromisoformat(moment).astimezone(INDIA)
    return f"{when.day} {when:%b %Y, %H:%M} IST"


def add_manual_payments(
    app: Flask, orders: OrderStore, order_page: Callable,
    mail_text: Callable[[Order], str],
) -> None:
    """Takes the app, the orders, the function that shows an order and the
    one that writes the text of an order's email. Adds the buyer's email
    form and the owner's page /owner/payments.

    Stops the site in manual_link mode without VAMA_OWNER_KEY, because then
    nobody could mark an order paid. add_stats (owner_page.py) must come
    first: it reads the key.
    """
    payments = app.config["PAYMENTS"]
    by_hand = isinstance(payments, ManualLink)
    if by_hand and not app.config.get("OWNER_KEY"):
        raise RuntimeError(
            "PAYMENT_MODE=manual_link needs VAMA_OWNER_KEY, because orders "
            "are marked paid on the owner's page /owner/payments. See "
            "README.md, \"Taking real payments\"."
        )

    def now() -> datetime:
        """Gives the current time. Tests can replace it."""
        return app.config["NOW"]()

    def stop_unless_by_hand() -> None:
        """Gives the 404 page in every other payment mode."""
        if not by_hand:
            abort(404)

    @app.context_processor
    def pay_by_link_facts() -> dict:
        """Gives every template the owner's payment link, or "", its UPI ID
        and payee name for a UPI link (or ""), and whether the link of a
        paid order can be sent by email."""
        return {
            "pay_by_link": payments.link if by_hand else "",
            "pay_upi_id": payments.upi_id if by_hand else "",
            "pay_upi_name": payments.upi_name if by_hand else "",
            "pay_mail_on": by_hand and app.config["MAILER"] is not None,
        }

    def send_link(order: Order) -> str:
        """Takes a paid order. Sends its link to the waiting address.

        Gives "sent", "failed" or "none" (no address waits, or the site
        sends no email). The address is deleted only once it was sent.
        """
        mailer = app.config["MAILER"]
        address = orders.mail_to(order)
        if not address or mailer is None:
            return "none"
        try:
            mailer.send(address, f"{SITE_NAME} order {order.code}",
                        mail_text(order), now())
        except MailError as error:
            log.error("Order %s: email not sent: %s", order.code, error)
            return "failed"
        orders.forget_mail_to(order)
        return "sent"

    @app.post("/order/<token>/pay-mail")
    def save_pay_mail(token):
        """Takes the email address for the link of an order that waits to
        be checked by hand, or "forget" to delete it again."""
        stop_unless_by_hand()
        order = orders.get(token, now()) or abort(404)
        if app.config["MAILER"] is None or not is_paid_by_hand(orders, order):
            abort(404)
        back = url_for("show_order", token=token, _anchor="pay-by-link")
        if order.paid:
            return redirect(back, 303)
        if request.form.get("forget") == "yes":
            orders.forget_mail_to(order)
            return redirect(back, 303)
        typed = request.form.get("email", "")[:LONGEST_TYPED]
        address = read_address(typed)
        if not address:
            return order_page(
                order, 400, payment_state="open", pay_mail_address=typed,
                pay_mail_error="Please enter an email address, such as "
                               "name@example.com.",
            )
        orders.set_mail_to(order, address, now())
        return redirect(back, 303)

    def owner_page(owner_key: str, status: int = 200, **details):
        """Takes the key. Gives the owner's page with the orders that wait
        and those marked paid in the last PAID_DAYS_SHOWN days."""
        since = (now() - timedelta(days=PAID_DAYS_SHOWN)).isoformat()
        waiting = [owner_line(payment)
                   for payment in orders.by_hand(MANUAL_PREFIX, paid=False)]
        paid = [owner_line(payment)
                for payment in orders.by_hand(MANUAL_PREFIX, paid=True)
                if payment.paid_at >= since]
        return render_template(
            "owner_payments.html", owner_key=owner_key, waiting=waiting,
            paid=paid, paid_days=PAID_DAYS_SHOWN, link=payments.link,
            mail_on=app.config["MAILER"] is not None, **details,
        ), status

    @app.get("/owner/payments")
    def owner_payments():
        """Gives the owner the orders that wait for a payment by hand."""
        stop_unless_by_hand()
        owner_key = check_owner_key(app)
        # Only an order number and a known state are shown from the address.
        done = read_code(request.args.get("done", ""))
        mail = MAIL_STATES.get(request.args.get("mail", ""), "")
        if not done or not mail:
            done = mail = ""
        return owner_page(owner_key, done=done, mail=mail)

    def chosen_order(owner_key: str):
        """Inside an owner's form: gives the order of the typed order
        number, or the owner's page with an error."""
        code = read_code(request.form.get("code", ""))
        order = orders.get_by_code(code, now()) if code else None
        if order is None or not is_paid_by_hand(orders, order):
            return None, owner_page(
                owner_key, 400,
                error="No order with that number waits for a payment by "
                      "hand.",
            )
        return order, None

    @app.post("/owner/payments/paid")
    def mark_paid_by_hand():
        """Marks an order paid after the owner found its payment, counts the
        payment and emails the link if an address waits."""
        stop_unless_by_hand()
        owner_key = check_owner_key(app)
        order, problem = chosen_order(owner_key)
        if problem:
            return problem
        if order.paid:
            return redirect(url_for(
                "owner_payments", key=owner_key, done=order.code,
                mail="already",
            ), 303)
        if request.form.get("received") != "yes":
            return owner_page(
                owner_key, 400, error_code=order.code,
                error=f"Tick the box for {order.code} once you have found "
                      "its payment.",
            )
        if orders.mark_paid(order, now()):
            count(PAYMENT_DONE, product_key(order.product, order.is_gift),
                  order.ref_code)
        mail = send_link(orders.get_by_code(order.code, now()))
        return redirect(url_for(
            "owner_payments", key=owner_key, done=order.code, mail=mail,
        ), 303)

    @app.post("/owner/payments/mail")
    def send_waiting_mail():
        """Tries again to email the link of an order marked paid."""
        stop_unless_by_hand()
        owner_key = check_owner_key(app)
        order, problem = chosen_order(owner_key)
        if problem:
            return problem
        if not order.paid or not order.mail_waiting:
            return owner_page(
                owner_key, 400,
                error=f"No email waits for {order.code}.",
            )
        mail = send_link(order)
        return redirect(url_for(
            "owner_payments", key=owner_key, done=order.code, mail=mail,
        ), 303)
