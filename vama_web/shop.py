"""Buying a report: order, payment, writing and the private link.

1. A card on the kundli page sends the kundli's secret token and the id of a
   report or of the bundle. This creates an unpaid order for the saved birth
   details.
2. /order/<token> is the order's private page from start to finish. It shows
   the details to check, then the payment state, then the report.
3. Some reports need more, such as the birth details of a partner. The form
   for it is in extras_page.py. A single report cannot be paid without it. In a
   bundle it can come later, and only the reports that need it wait. Optional
   questions (the "asks" of a report) are on a page of their own, and an
   unanswered one never holds back the payment or the report.
4. Each report is written once, only after the payment company confirms the
   payment. A bundle is one order with one payment and several reports. The
   writing runs in a few background threads (writing_pool.py), so no page
   waits for the text model.

The payment company also sends notices to /payment-notice, so a payment counts
even if the buyer closed the browser.

When nothing is on sale (no payment service), these pages stay. Reports that
were bought before can still be read and found, but nothing can be ordered or
paid.
"""

import logging
import time
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.brand import SITE_NAME
from vama.reports.base import create_report, is_old_enough

from .bundle import Bundle
from .buyer_name import read_name
from .care import PAID_TWICE, WRONG_AMOUNT, CareStore
from .counts import ORDER, PAYMENT_DONE, PAYMENT_STARTED, count, product_key
from .extras import report_details
from .find_report import add_find_report
from .gifts import gift_mail_text
from .gifts_page import add_gifts, gift_link, show_gift_order_page
from .info_pages import site_address
from .mailer import MailError, read_address
from .manual_pay_page import add_manual_payments
from .offers import (
    ANY_THREE, ANY_THREE_ID, any_three_basket, card_basket, product_as_sold,
    read_picks,
)
from .offers_page import (
    add_offers, show_pick_page, too_young_page, upgrade_for,
    upgrade_mail_text,
)
from .extras_page import add_extras_page
from .order_page import order_link, show_order_page, show_reading_page
from .orders import (
    BUILT_IN_LIMIT, WRITING_LIMIT, Order, OrderStore,
)
from .owner_links import add_owner_links
from .owner_orders import add_owner_orders
from .owner_page import add_stats
from .packs import pack_mail_text
from .packs_page import add_packs, pack_form_for, show_pack_order_page
from .payments import (
    Checkout, PaymentError, PaymentProvider, PayUCheckout, TestPayments,
)
from .payu_page import add_payu_pages, give_payu_pass
from .rate_limit import RateLimiter
from .referrals import current_ref
from .reviews_page import add_reviews
from .saved_charts import ChartStore, chart_from_birth
from .tool_orders import add_tool_orders
from .writing_pool import (
    DEFAULT_KEEP_ALIVE_SECONDS,
    DEFAULT_WAIT_SECONDS,
    DEFAULT_WRITERS,
    WritingPool,
)

log = logging.getLogger(__name__)

# How long a second click on Pay waits for the first one to finish.
PAY_WAIT_SECONDS = 20
# How many emails with the link one order can send in 10 minutes.
EMAILS_PER_ORDER = 5
# More than any name or email address. What is longer is not shown again.
LONGEST_TYPED = 300


def add_shop(app: Flask, charts: ChartStore) -> None:
    """Takes the app and the saved charts, and adds the buying pages."""
    payments: PaymentProvider | None = app.config["PAYMENTS"]
    writer = app.config["WRITER"]
    if payments and not payments.is_test and not app.config["CONTACT"]:
        raise RuntimeError(
            "Real payments are on but VAMA_CONTACT is missing, so buyers with "
            "a problem could not reach anyone. Set it to an email address or "
            "phone number."
        )
    orders = OrderStore(
        app.config["ORDERS_DB"],
        BUILT_IN_LIMIT if writer.is_sample else WRITING_LIMIT,
    )
    # The threads that write paid reports. serve.py sets "WRITERS".
    pool = WritingPool(
        app.config.get("WRITERS") or DEFAULT_WRITERS,
        app.config.get("WRITING_KEEP_ALIVE_SECONDS",
                       DEFAULT_KEEP_ALIVE_SECONDS),
    )
    app.extensions["writing_pool"] = pool
    # Referral codes, the daily counts and the owner's page (owner_page.py).
    add_stats(app, orders)
    # The owner makes links for posts and ads on the page of the counts.
    add_owner_links(app, app.extensions["referrals"])
    # Money that has to go back, refunds and deleted details (care.py).
    care = CareStore(app.config["ORDERS_DB"], orders)

    def now() -> datetime:
        """Gives the current time. Tests can replace it."""
        return app.config["NOW"]()

    def find_order(token: str) -> Order:
        """Takes the secret token. Gives the order, or the 404 page."""
        return orders.get(token, now()) or abort(404)

    def stop_if_sales_are_off() -> None:
        """Gives the 404 page if there is no payment service."""
        if payments is None:
            abort(404)

    def order_page(order: Order, status: int = 200, **details):
        """Takes an order. Gives its page. The details are in order_page.py.

        A finished order also shows the upgrade to all reports, and an
        unpaid order of one report the form for a pack code. The own orders
        of a gift and of a pack have pages of their own (gifts_page.py,
        packs_page.py).
        """
        if order.is_gift:
            return show_gift_order_page(app, orders, order, status, **details)
        if order.is_pack:
            return show_pack_order_page(app, orders, order, status, **details)
        details["pack_form"] = pack_form_for(order)
        if order.is_done:
            details["upgrade"] = upgrade_for(orders, order)
        return show_order_page(app, charts, order, status, **details)

    def amount_to_take(order: Order) -> int:
        """Takes an order. Gives what a payment started now takes, in paise.

        PayU may take a trial amount instead of the price (settings.py,
        VAMA_TRIAL_RUPEES); the other payment services take the price.
        """
        charged = getattr(payments, "charged", None)
        return charged(order.amount) if charged else order.amount

    def check_payments(
        order: Order, notice_id: str | None = None
    ) -> tuple[str, Checkout | None]:
        """Ask the payment company about every payment for this order.

        Returns "paid", "open", "failed" or "none", and for "open" where to
        continue, or None if no open payment may be used again (then the
        next Pay starts a new one). Raises PaymentError if the answer is not
        certain, or if the payment that a notice is about could not be read.
        """
        paid, still_open, trouble, unread = [], [], None, set()
        charge = amount_to_take(order)
        waiting = False  # an open payment that cannot be used again
        outdated = False  # never paid, and it would take another amount now
        checkouts = orders.checkouts(order)
        for checkout in checkouts:
            try:
                payment = payments.fetch(checkout.payment_id)
            except PaymentError as error:
                # Another payment may still be good, so keep looking.
                trouble = error
                unread.add(checkout.payment_id)
                continue
            # Each attempt must bring the amount it was started with. An
            # attempt from before that was kept may bring the price or the
            # trial amount.
            expected = {checkout.amount}
            if checkout.amount is None:
                expected = {charge, order.amount}
            if payment.status == "open" and payment.reusable:
                if checkout.amount in (None, charge):
                    still_open.append(checkout)
                else:
                    outdated = True
            elif payment.status == "open":
                waiting = True
            elif payment.status == "paid" and payment.amount in expected:
                paid.append(payment.id)
            elif payment.status == "paid":
                log.error(
                    "Order %s: payment %s has the wrong amount, %s paise "
                    "instead of %s. It does not count. Check it in the "
                    "payment company's dashboard and refund it.",
                    order.code, payment.id, payment.amount,
                    " or ".join(str(amount) for amount in sorted(expected)),
                )
                care.note_money_back(order, payment.id, payment.amount,
                                     WRONG_AMOUNT, now())
                trouble = PaymentError("The paid amount does not match")
            else:
                orders.note_failure(payment.id, payment.reason)
        if paid:
            if orders.mark_paid(order, now()):
                count(PAYMENT_DONE, product_key(order.product, order.is_gift),
                      order.ref_code)
            if len(paid) > 1:
                log.error(
                    "Order %s was paid %s times. Refund all but one of: %s",
                    order.code, len(paid), ", ".join(paid),
                )
                # The oldest payment stays, the later ones go back.
                takes = {checkout.payment_id: checkout.amount
                         for checkout in checkouts}
                for payment_id in paid[:-1]:
                    care.note_money_back(
                        order, payment_id, takes[payment_id] or charge,
                        PAID_TWICE, now(),
                    )
            if notice_id in unread:
                # It may be a second payment, so the notice must come again.
                raise trouble
            return "paid", None
        if trouble:
            raise trouble
        if still_open:
            return "open", still_open[0]
        if waiting:
            return "open", None
        if outdated:
            return "none", None
        return ("failed" if checkouts else "none"), None

    def check_again(token: str) -> str:
        """Takes the token of an order. Asks the payment company about its
        payments without a page (payu_page.py, find_report.py and
        payment_watch.py). Gives what check_payments found, or "unknown" if
        the company gave no certain answer."""
        order = orders.get(token, now())
        if order is None:
            return "none"
        if order.paid:
            return "paid"
        if payments is None:
            return "unknown"
        try:
            return check_payments(order)[0]
        except PaymentError as error:
            log.warning("Order %s: payment check failed: %s",
                        order.code, error)
            return "unknown"

    def check_for_second(token: str) -> None:
        """Takes the token of a paid order whose buyer was sent to pay more
        than once (payment_watch.py). Asks about all its payments, so that a
        second one is noted (care.py), even if no notice of it came."""
        order = orders.get(token, now())
        if order is None or payments is None:
            return
        try:
            check_payments(order)
        except PaymentError as error:
            log.warning("Order %s: check for a second payment failed: %s",
                        order.code, error)

    app.extensions["check_again"] = check_again
    app.extensions["check_for_second"] = check_for_second
    app.extensions["orders"] = orders
    app.extensions["order_mail_text"] = (
        lambda order: order_mail_text(app, orders, order)
    )
    app.extensions["order_mail_subject"] = order_mail_subject

    @app.post("/order")
    def new_order():
        """Takes a kundli token and what to buy. Creates and shows an order.

        "report" is the id of a report, "bundle" or "any3". Any 3 also sends
        the three ticked ids as "pick". The amount comes from offers.py.
        """
        stop_if_sales_are_off()
        kundli = request.form.get("kundli", "")
        birth = charts.get(kundli)
        wanted = request.form.get("report", "")
        basket = card_basket(wanted)
        picks_three = wanted == ANY_THREE_ID and ANY_THREE.is_offered
        if birth is None or (basket is None and not picks_three):
            abort(404)
        if not is_old_enough(chart_from_birth(birth), now()):
            return too_young_page()
        if picks_three:
            picked = request.form.getlist("pick")
            kinds, error = read_picks(picked)
            if error:
                return show_pick_page(kundli, birth, picked, error, 400)
            basket = any_three_basket(kinds)
        token = orders.create_from(
            basket, birth, now(), ref_code=current_ref()
        )
        count(ORDER, basket.product)
        return redirect(url_for("show_order", token=token), 303)

    @app.get("/order/<token>")
    def show_order(token):
        """Takes the secret token. Gives the order page."""
        order = find_order(token)
        if order.paid:
            # Set after an email was sent, so a reload sends no second one.
            mail_state = ""
            if request.args.get("mail") == "sent":
                mail_state = "sent"
            return order_page(order, mail_state=mail_state)
        if payments is None:
            text = (
                "Reports are not on sale at the moment, so this order cannot "
                "be paid."
            )
            if app.config["CONTACT"]:
                text += (
                    " If you have already paid, write to "
                    f"{app.config['CONTACT']} with order number {order.code}."
                )
            return render_template(
                "message.html", title="This order is not paid", text=text
            ), 503
        try:
            state, checkout = check_payments(order)
        except PaymentError:
            log.exception("Order %s: payment check failed", order.code)
            return order_page(order, 503, payment_state="unknown")
        if state == "paid":
            order = find_order(token)
        # An open payment that reached the payment company may be paid
        # already, so the page then warns before a second one.
        waiting = state == "open" and checkout is None
        reason = orders.last_failure(order) if state == "failed" else ""
        return order_page(
            order, payment_state=state, payment_waiting=waiting,
            payment_reason=reason,
        )

    @app.route("/order/<token>/return", methods=["GET", "POST"])
    def return_from_payment(token):
        """Sends a buyer who comes back from paying to the order page."""
        # Some payment companies send the buyer back with a form POST.
        return redirect(url_for("show_order", token=token), 303)

    @app.post("/payment-notice")
    def payment_notice():
        """Takes a message from the payment company about one payment."""
        stop_if_sales_are_off()
        payment_id = payments.read_notice(request)
        token = payment_id and orders.token_for_payment(payment_id)
        if token:
            try:
                check_payments(find_order(token), payment_id)
            except PaymentError:
                log.exception("Payment notice for %s failed", payment_id)
                return "", 503  # the company then sends the notice again
        # PayU sends a notice again unless it gets 200.
        return "", getattr(payments, "notice_status", 204)

    def claim_starting(order: Order) -> datetime | None:
        """Wait for our turn. On a double click the browser follows only the
        second request, so that one must reach the payment page too."""
        give_up = time.monotonic() + PAY_WAIT_SECONDS
        while True:
            moment = now()
            if orders.claim_starting(order, moment):
                return moment
            if time.monotonic() >= give_up:
                return None
            time.sleep(0.2)

    @app.post("/order/<token>/pay")
    def pay(token):
        """Opens a payment, or an unfinished one again, and goes to it."""
        stop_if_sales_are_off()
        order = find_order(token)
        back = url_for("show_order", token=token)
        if order.paid:
            return redirect(back, 303)
        # A page that was opened before the field existed sends no name.
        typed = request.form.get("name")
        name = order.name
        if typed is not None:
            name, name_error = read_name(typed)
            if name_error:
                return order_page(
                    order, 400, typed_name=typed[:LONGEST_TYPED],
                    name_error=name_error,
                )
        # An old bundle is paid with its own name, such as "All 5 reports".
        product = product_as_sold(
            order.product, order.report_ids, order.amount
        )
        if order.open_needs and not isinstance(product, Bundle):
            orders.set_name(order, name)
            return order_page(find_order(token), 400, answers_missing=True)
        claimed = claim_starting(order)
        if claimed is None:
            # Perhaps the site was restarted while a payment was being opened.
            orders.set_name(order, name)
            order = find_order(token)
            if order.paid:
                return redirect(back, 303)
            return order_page(order, 503, payment_state="unknown")
        try:
            state, checkout = check_payments(order)
            if state == "paid":
                return redirect(back, 303)
            orders.set_name(order, name)
            # An open payment is used again, so nobody pays twice.
            if checkout is None:
                return_url = url_for(
                    "return_from_payment", token=token, _external=True
                )
                if not payments.is_test:
                    # The address above comes from the request, and anyone can
                    # write something false there. SITE_URL is certain.
                    return_url = site_address(app) + url_for(
                        "return_from_payment", token=token
                    )
                checkout = payments.start(
                    order.code, order.amount, payment_description(order),
                    return_url,
                )
                checkout = replace(checkout, amount=amount_to_take(order))
                orders.add_payment(order, checkout, now())
                count(PAYMENT_STARTED,
                      product_key(order.product, order.is_gift),
                      order.ref_code)
        except PaymentError:
            log.exception("Order %s: payment could not start", order.code)
            return order_page(order, 503, payment_state="unknown")
        finally:
            orders.finish_starting(order, claimed)
        response = redirect(checkout.url, 303)
        if isinstance(payments, PayUCheckout):
            # Only this browser may use the PayU pages of this txnid.
            give_payu_pass(response, token, checkout.payment_id)
        return response

    def write_missing(order: Order, claimed: datetime) -> None:
        """Takes a paid order and the time of its claim. Writes what is
        missing. Runs in the writing pool, never in a request.

        Each report is saved as soon as it is finished. If one fails, the
        others are still written, and the next try only writes what is missing.
        A report that still lacks an answer is left for later.
        """
        try:
            # The job may have waited for a free thread. Start the claim's
            # time again, or stop if it ran out and someone else took over.
            moment = now()
            if not orders.renew_writing(order, claimed, moment):
                log.error("Order %s: the claim ran out before writing",
                          order.code)
                return
            claimed = moment
            # Read again, because someone else may have written a part before
            # this job got its turn.
            order = orders.get(order.token, now()) or order
            chart = chart_from_birth(order.birth)
            for kind in order.ready_to_write:
                try:
                    # With the optional answers inside. create_report gives
                    # each report only the ones it asks for.
                    details = report_details(kind, order.extras)
                    report = create_report(
                        kind, chart, now(), writer, details
                    )
                    orders.save_report(order, report)
                except Exception:
                    # The others may still work, and the buyer has paid.
                    log.exception(
                        "Order %s: report %s failed", order.code, kind.id
                    )
                moment = now()
                if not orders.renew_writing(order, claimed, moment):
                    log.error("Order %s: writing took too long", order.code)
                    break
                claimed = moment
        except Exception:
            # The order is paid, so it must stay open for another try.
            log.exception("Order %s: writing failed", order.code)
        finally:
            orders.finish_writing(order, claimed)

    @app.post("/order/<token>/report")
    def write_report(token):
        """Starts writing what is missing in a paid order, and shows the order.

        Only one caller gets the claim (claim_writing). The writing itself
        runs in the writing pool. This request waits up to a few seconds,
        which is enough for the built-in text, so that report shows at once.
        A slower one shows as "being written", and the order page looks again
        by itself, also without JavaScript.
        """
        start_writing(find_order(token))
        return redirect(url_for("show_order", token=token), 303)

    def start_writing(order: Order) -> bool:
        """Takes an order. Writes what is missing in the writing pool, and
        waits a few seconds for it. Gives False if there is nothing to write
        or someone else is writing. The owner's page uses it too."""
        if not order.ready_to_write:
            return False
        claim = {"time": now()}
        if not orders.claim_writing(order, claim["time"]):
            return False

        def keep_claim() -> None:
            """Renews the claim while the job waits for a free thread, so
            the order page keeps saying that the report is being written."""
            moment = now()
            if orders.renew_writing(order, claim["time"], moment):
                claim["time"] = moment

        def job() -> None:
            """Writes the order with the newest time of its claim."""
            write_missing(order, claim["time"])

        try:
            started = pool.start(job, keep_claim)
        except RuntimeError:
            # The site is stopping. Let the next try start at once.
            orders.finish_writing(order, claim["time"])
            raise
        seconds = app.config.get("WRITING_WAIT_SECONDS", DEFAULT_WAIT_SECONDS)
        pool.wait(started, seconds)
        return True

    @app.get("/order/<token>/read/<report_id>")
    def read_report(token, report_id):
        """Takes the secret token and a report id. Gives that report alone.

        A bundle has one page for each report. The order page leads to them.
        """
        order = find_order(token)
        report = order.find_finished(report_id)
        if report is None:
            abort(404)
        if len(order.report_ids) == 1:
            return redirect(url_for("show_order", token=token), 303)
        return show_reading_page(order, report)

    add_extras_page(app, orders)
    add_tool_orders(app, orders)
    add_offers(app, charts, orders, order_page, now)
    add_gifts(app, orders, now)
    add_packs(app, orders, order_page, now)
    add_order_email(app, orders, order_page)
    # Payments checked by hand (PAYMENT_MODE=manual_link). After add_stats,
    # which reads the owner's key.
    add_manual_payments(
        app, orders, order_page,
        lambda order: order_mail_text(app, orders, order),
    )
    add_find_report(app, orders, check_again)
    add_reviews(app, orders, order_page)
    # The owner's page for helping one buyer.
    add_owner_orders(app, orders, care, check_again, start_writing)
    # PAYMENT_MODE=payu: the step before PayU's page, and the way back.
    if isinstance(payments, PayUCheckout):
        add_payu_pages(
            app, orders, payments, payment_description, check_again
        )

    # create_app only allows TestPayments on the owner's own computer, and only
    # when PAYMENT_MODE is "test".
    if isinstance(payments, TestPayments):
        add_test_checkout(app, payments)


def payment_description(order: Order) -> str:
    """Takes an order. Gives what the payment company shows for it, such as
    "All 13 Reports" or "Gift: Spouse Timing Report"."""
    # An old bundle is paid with its own name, such as "All 5 reports".
    product = product_as_sold(order.product, order.report_ids, order.amount)
    if order.is_gift:
        return f"Gift: {product.title}"
    return product.title


def order_mail_subject(order: Order) -> str:
    """Takes an order. Gives the subject of the email with its link. It names
    no report, because a phone shows it on the locked screen."""
    if order.is_gift or order.is_pack:
        return f"{SITE_NAME} order {order.code}"
    reports = "reports" if len(order.report_ids) > 1 else "report"
    return f"Your {SITE_NAME} {reports}, order {order.code}"


def order_mail_text(app: Flask, orders: OrderStore, order: Order) -> str:
    """Takes an order. Gives the text of the email with its link.

    A gift adds its link and code, a pack its code and credits, and a
    finished order the upgrade to all reports.
    """
    text = (
        f"{payment_description(order)}\n"
        f"Order number: {order.code}\n\n"
        f"Open it here:\n{order_link(app, order)}\n\n"
        "Keep this email. The link works again at any time, on every phone "
        "and computer. "
    )
    if order.is_gift or order.is_pack:
        text += "It opens your order, so keep it to yourself.\n"
    else:
        text += (
            "You can read on the page or save the PDF there. Whoever has the "
            "link can read it too, so share it only with people you trust.\n"
        )
    if order.is_gift:
        text += gift_mail_text(gift_link(app, order), order.gift_code)
    if order.is_pack:
        text += pack_mail_text(order.pack_code, orders.pack_state(order).left)
    if order.is_done:
        text += upgrade_mail_text(upgrade_for(orders, order))
    if app.config["CONTACT"]:
        text += (
            f"\nQuestions? Write to {app.config['CONTACT']} and name the "
            "order number.\n"
        )
    return text


def add_order_email(
    app: Flask, orders: OrderStore, order_page: Callable
) -> None:
    """Takes the app, the orders and the function that shows an order.

    Adds the form that emails the link of an order.
    """
    emails_sent = RateLimiter(EMAILS_PER_ORDER)

    @app.post("/order/<token>/email")
    def email_order_link(token):
        """Takes an email address. Sends it the link, and forgets it again."""
        now = app.config["NOW"]()
        mailer = app.config["MAILER"]
        order = orders.get(token, now)
        # Only for paid orders, or anyone could send our emails for free.
        if order is None or not order.paid or mailer is None:
            abort(404)

        typed = request.form.get("email", "")[:LONGEST_TYPED]
        address = read_address(typed)
        if not address:
            return order_page(
                order, 400, mail_state="wrong", mail_address=typed
            )
        if not emails_sent.allow(order.code, now):
            return order_page(
                order, 429, mail_state="too many", mail_address=typed
            )
        text = order_mail_text(app, orders, order)
        try:
            mailer.send(address, order_mail_subject(order), text, now)
        except MailError as error:
            log.error("Order %s: email not sent: %s", order.code, error)
            return order_page(
                order, 503, mail_state="failed", mail_address=typed
            )
        return redirect(
            url_for("show_order", token=token, mail="sent", _anchor="keep"),
            303,
        )


def add_test_checkout(app: Flask, payments: TestPayments) -> None:
    """The page that stands in for the payment company."""

    @app.route("/test-payment/<payment_id>", methods=["GET", "POST"])
    def test_payment(payment_id):
        """Shows the pretend payment page and takes the button pressed."""
        if payment_id not in payments.return_urls:
            abort(404)
        if request.method == "POST":
            payments.finish(payment_id, request.form.get("result") == "paid")
            return redirect(payments.return_urls[payment_id], 303)
        return render_template(
            "test_payment.html",
            rupees=f"{payments.fetch(payment_id).amount // 100:,}",
            back=payments.return_urls[payment_id],
        )
