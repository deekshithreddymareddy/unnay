"""The pages around PayU's hosted checkout (PAYMENT_MODE=payu).

1. The buyer presses Pay on the order page. PayUCheckout.start (payments.py)
   makes a txnid, the shop stores it with the order, and the buyer comes to
   /payu/pay/<txnid> with a pass: a cookie for that txnid (give_payu_pass).
2. That page asks for an email address and a phone number, because PayU
   needs both for the payment and its receipt. The next page puts them, with
   the amount and the hash, into a form for PayU. The phone number is never
   stored. The email address is kept only on a site that sends email, until
   the link of the paid order was sent to it (paid_mail.py), and not at all
   if the buyer ticks the box for that.
   A button sends it, or payu.js at once. It all works without JavaScript.
3. PayU sends the buyer back to /payu/back with a form. Its hash must be
   PayU's. Then one more step, /payu/back/<txnid>, leads the browser with
   the pass on to the order page. That page asks PayU's Verify Payment API
   (PayUCheckout.fetch), and only that answer can mark the order paid.

The order page's address is its key: it shows the birth details and the
report. The txnid is a weaker secret, seen by PayU, in its receipts and in
the browser's history. So a txnid alone never leads to the order page or to
a form for PayU: both need the pass. Only the order page can give the pass,
and its value is a seal made with the order's key, so nobody can make it
from the txnid. Anyone can start a payment with PayU and get a sealed answer
back, so the seal of PayU's answer alone proves nothing about the browser.

The pass cookie is SameSite=Lax, so the browser does not send it with
PayU's cross-site form POST to /payu/back. It does send it with the GET to
/payu/back/<txnid> that follows, which is a normal top-level navigation.
"""

import hmac
import logging
import re
import secrets
from collections.abc import Callable
from datetime import timedelta

from flask import (
    Flask, Response, abort, current_app, redirect, render_template, request,
    url_for,
)

from .arrivals import app_around
from .info_pages import site_address
from .mailer import read_address
from .orders import Order, OrderStore
from .paid_mail import can_mail_links
from .payments import (
    LONGEST_PAYU_EMAIL, PAYU_PAGE_PATH, Checkout, PaymentError, PayUCheckout,
)
from .plain_digits import plain_digits
from .settings import DEVELOPMENT, payu_shown_name

log = logging.getLogger(__name__)

# The pass of one browser for the PayU pages of one txnid. The cookie's name
# ends with the txnid, so two orders in one browser do not get in each
# other's way.
PASS_COOKIE_PREFIX = "vama_payu_"
PASS_COOKIE_PATH = "/payu"
# Long enough to pay with PayU and come back, short enough to be gone soon.
PASS_HOURS = 3

# More than any email address or phone number. What is longer is not shown
# again.
LONGEST_TYPED = 100
# Spaces, brackets, dots and hyphens that people write in phone numbers.
PHONE_SIGNS = re.compile(r"[\s().+-]")
# An Indian mobile number of 10 digits, after +91, 91 or 0 are taken off.
INDIAN_MOBILE = re.compile(r"[6-9][0-9]{9}")
COUNTRY_CODE = "91"
EMAIL_ERROR = "Please enter one email address, such as name@example.com."
PHONE_ERROR = "Please enter a 10-digit mobile number, such as 98765 43210."


def read_phone(typed: str) -> str:
    """Takes a typed phone number. Gives its 10 digits, or "" if it is not
    an Indian mobile number. +91, 91, 0091 and 0 in front are fine."""
    digits = PHONE_SIGNS.sub("", plain_digits(typed[:LONGEST_TYPED]))
    digits = digits.removeprefix("00")
    if len(digits) == 13 and digits.startswith(COUNTRY_CODE + "0"):
        digits = digits[len(COUNTRY_CODE):]
    if len(digits) == 12 and digits.startswith(COUNTRY_CODE):
        digits = digits[len(COUNTRY_CODE):]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if INDIAN_MOBILE.fullmatch(digits):
        return digits
    return ""


def read_payu_email(typed: str) -> str:
    """Takes a typed email address. Gives it, or "" if it is bad or longer
    than PayU's 50 characters."""
    address = read_address(typed[:LONGEST_TYPED])
    if len(address) > LONGEST_PAYU_EMAIL:
        return ""
    return address


def pass_value(token: str, payment_id: str) -> str:
    """Takes the order's secret token and a txnid. Gives the value of the
    pass cookie: a seal of the txnid made with the token. Without the token
    nobody can make it."""
    message = f"payu pass {payment_id}"
    return hmac.new(token.encode(), message.encode(), "sha256").hexdigest()


def give_payu_pass(response: Response, token: str, payment_id: str) -> None:
    """Takes the answer that sends the buyer from the order page to
    /payu/pay/<txnid>, the order's token and the txnid. Adds the pass
    cookie, so that only this browser can use the PayU pages of the txnid."""
    is_public = current_app.config["ENV_NAME"] != DEVELOPMENT
    response.set_cookie(
        PASS_COOKIE_PREFIX + payment_id,
        pass_value(token, payment_id),
        max_age=int(timedelta(hours=PASS_HOURS).total_seconds()),
        path=PASS_COOKIE_PATH,
        httponly=True,
        # Lax, not Strict: it must come with the GET after PayU's POST.
        samesite="Lax",
        # On a public site always, also if a proxy hides the https.
        secure=is_public or request.is_secure,
    )


def has_payu_pass(token: str, payment_id: str) -> bool:
    """Takes the order's token and a txnid. Gives True if this browser
    holds the pass for that txnid."""
    given = request.cookies.get(PASS_COOKIE_PREFIX + payment_id, "")
    right = pass_value(token, payment_id)
    # As bytes, because compare_digest refuses text with unusual letters.
    return secrets.compare_digest(given.encode(), right.encode())


def add_payu_pages(
    app: Flask, orders: OrderStore, payments: PayUCheckout,
    describe: Callable[[Order], str], check_again: Callable[[str], str],
) -> None:
    """Takes the app, the orders, PayU, the function that gives an order's
    description and the one that checks its payments again (shop.py). Adds the pages around PayU's checkout."""

    @app.context_processor
    def payu_facts() -> dict:
        """Lets the privacy page say what PayU gets, and how long the pass
        cookie stays, and the pages before a payment name the app around
        them (_inside_app.html)."""
        return {"payu_on": True, "payu_pass_hours": PASS_HOURS,
                "link_comes_by_mail": can_mail_links(app),
                "inside_app": app_around(request.headers) if request else ""}

    def waiting_order(payment_id: str) -> Order:
        """Takes a txnid. Gives its order, or the 404 page."""
        token = orders.token_for_payment(payment_id)
        if token is None:
            abort(404)
        order = orders.get(token, app.config["NOW"]())
        return order or abort(404)

    def attempt(order: Order, payment_id: str) -> Checkout:
        """Takes an order and one of its txnids. Gives that attempt."""
        for checkout in orders.checkouts(order):
            if checkout.payment_id == payment_id:
                return checkout
        abort(404)

    def is_used_up(checkout: Checkout) -> bool:
        """Takes an attempt. Gives True if PayU would refuse it.

        PayU takes a txnid only once. A buyer who presses Back on PayU's
        page lands on our form again, and sending it once more would end in
        PayU's error page. PayU is asked only if the form was sent before,
        so a first payment never waits for it.
        """
        if not checkout.sent:
            return False
        try:
            payment = payments.fetch(checkout.payment_id)
        except PaymentError as error:
            log.warning("A txnid sent before could not be checked: %s", error)
            return True  # the order page says what to do
        return payment.status != "open" or not payment.reusable

    def no_pass_page():
        """Gives the page for a browser without the pass for this txnid."""
        return render_template(
            "message.html", title="Please press Pay again",
            text="This payment page only opens in the browser where Pay "
                 f"was pressed, for {PASS_HOURS} hours. Open your order "
                 "page with the link you kept and press Pay again. If it "
                 "keeps happening, allow cookies for this site. If you have "
                 "already paid, do not pay again: use Find my report with "
                 "the order number and the birth date.",
        ), 403

    @app.route(f"{PAYU_PAGE_PATH}/<payment_id>", methods=["GET", "POST"])
    def payu_pay(payment_id):
        """Asks for the email address and phone number PayU needs. When they
        are right, gives the form that goes to PayU. Only for the browser
        with the pass, because the form leads to a sealed answer of PayU."""
        order = waiting_order(payment_id)
        if not has_payu_pass(order.token, payment_id):
            return no_pass_page()
        # This browser came from the order page, so it may go back there.
        order_url = url_for("show_order", token=order.token)
        if order.paid:
            return redirect(order_url, 303)
        checkout = attempt(order, payment_id)
        taken = checkout.amount
        if taken is None:
            taken = payments.charged(order.amount)
        details = {
            # Our own way back, which asks for the pass. The order page's
            # address is its key, so it is not written into this page.
            "order_url": url_for("payu_return", payment_id=payment_id),
            # The owner's trial purchases (VAMA_TRIAL_RUPEES).
            "trial_rupees": taken // 100 if taken != order.amount else 0,
            "rupees": f"{order.amount // 100:,}",
            "description": describe(order),
            "email": "", "phone": "",
            "email_error": "", "phone_error": "",
            "no_mail": request.form.get("no_mail") == "yes",
            # Read now, so that a change needs no new start of the tests.
            "shown_name": payu_shown_name(),
        }
        if request.method == "GET":
            return render_template("payu_pay.html", **details)

        typed_email = request.form.get("email", "")
        typed_phone = request.form.get("phone", "")
        email = read_payu_email(typed_email)
        phone = read_phone(typed_phone)
        if not email or not phone:
            details.update(
                email=typed_email[:LONGEST_TYPED],
                phone=typed_phone[:LONGEST_TYPED],
                email_error="" if email else EMAIL_ERROR,
                phone_error="" if phone else PHONE_ERROR,
            )
            return render_template("payu_pay.html", **details), 400
        if is_used_up(checkout):
            return redirect(order_url, 303)
        # SITE_URL on a public site (settings.py), never the request's host.
        back = site_address(app) + url_for("payu_back")
        fields = payments.form_fields(
            payment_id, order.amount, describe(order), order.name,
            email, phone, back, taken,
        )
        moment = app.config["NOW"]()
        orders.mark_sent(payment_id, moment)
        if can_mail_links(app):
            if details["no_mail"]:
                # An address from an earlier try goes too.
                orders.forget_mail_to(order)
            else:
                orders.set_mail_to(order, email, moment)
        return render_template(
            "payu_go.html", action=payments.payment_url, fields=fields,
            rupees=details["rupees"], trial_rupees=details["trial_rupees"],
        )

    @app.post("/payu/back")
    def payu_back():
        """Takes PayU's answer after a payment. If PayU sealed it, sends the
        buyer on to /payu/back/<txnid>, where the browser shows its pass.

        The pass cannot be read here: the browser does not send a Lax cookie
        with a form that another site (PayU) posts.
        """
        payment_id = payments.read_answer(request.form)
        if payment_id is None:
            log.warning("An answer to /payu/back had no right hash")
            return render_template(
                "message.html", title="We could not check this answer",
                text="This answer from PayU could not be checked, so it "
                     "changes nothing. If you have paid, open your order "
                     "page with the link you kept, or use Find my report "
                     "with the order number. It shows the payment as PayU "
                     "reports it.",
            ), 400
        token = orders.token_for_payment(payment_id)
        if token is None:
            log.warning("PayU answered about an unknown txnid")
            abort(404)
        # Ask PayU now, so the order is marked paid even if this browser has
        # no pass (a UPI app may open another one) or the tab is closed.
        check_again(token)
        return redirect(url_for("payu_return", payment_id=payment_id), 303)

    @app.get("/payu/back/<payment_id>")
    def payu_return(payment_id):
        """Sends the browser with the pass for this txnid to the order page,
        which asks PayU for the result. Any other browser gets a page that
        says where to look, without the order's address."""
        token = orders.token_for_payment(payment_id)
        if token is None:
            abort(404)
        if has_payu_pass(token, payment_id):
            return redirect(url_for("show_order", token=token), 303)
        return render_template(
            "message.html", title="Back from PayU",
            text="PayU has sent you back to us. Whether the payment went "
                 "through is shown on your order page, which asks PayU "
                 "itself. This browser could not be matched to the order, "
                 "perhaps because cookies are blocked, another browser was "
                 f"used or more than {PASS_HOURS} hours have passed. Open "
                 "your order page with the link you kept, or use Find my "
                 "report with the order number.",
        )
