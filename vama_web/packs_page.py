"""The pages of packs: /packs, the pack's own order page, using a credit.

How a pack works is explained in packs.py. The pack's own order is shown by
show_pack_order_page instead of the normal order page, because it has no
birth details and no reports. An order paid with a credit is a normal order
page with one more note (_pack_note.html).
"""

from collections.abc import Callable
from datetime import datetime

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.reports import find_report

from .buyer_name import read_name
from .counts import INDIA, ORDER, count
from .info_pages import site_address
from .offers import MATCHING_ID, PACKS, credit_basket, find_pack, pack_basket
from .order_page import ways_to_keep
from .orders import Order, OrderStore, PackPersonLimit
from .packs import (
    ACCEPT, CLOSED, NO_CODE, NO_PACK, NO_PERMISSION, NOT_ACCEPTED, PER_PERSON,
    PERMISSION, PERSON_LIMIT, STARTED, UNKNOWN_CODE, USED_UP, credit_error,
    paise_text, read_pack_code, unused_refund,
)
from .payments import PaymentError
from .referrals import current_ref

# When the payment of an order could not be checked before a credit is used.
CHECK_FAILED = (
    "We could not check whether this order has a payment already. Please "
    "try again in a few minutes."
)


def pack_form_for(order: Order) -> bool:
    """Takes an order. Gives True if its page offers to pay with a pack code.

    That is an unpaid order of one report for someone's birth details.
    """
    if order.paid or not order.has_birth or len(order.report_ids) != 1:
        return False
    return find_report(order.report_ids[0]) is not None


def day_text(moment: str) -> str:
    """Takes an ISO time. Gives its day in India, such as "10 December
    2026"."""
    when = datetime.fromisoformat(moment).astimezone(INDIA)
    return f"{when.day} {when:%B %Y}"


def show_pack_order_page(
    app: Flask, orders: OrderStore, order: Order, status: int, **details
):
    """Takes a pack's order. Gives the buyer's page and the status.

    Before the payment it shows the pack, its price and the Pay button.
    After it, the pack code, the credits left and the orders they paid.
    details can hold payment_state, and mail_state with mail_address after
    the form that emails the link (see shop.py).
    pay_mail_error and pay_mail_address come back after a wrong address in
    the email form of a payment checked by hand (manual_pay_page.py).
    """
    state = orders.pack_state(order)
    uses = []
    if order.paid:
        for use in orders.pack_uses(order):
            kind = find_report(use.report_id)
            uses.append({
                "title": kind.title if kind else use.report_id,
                "name": use.name,
                "code": use.code,
                "day": day_text(use.paid_at),
                "link": url_for("show_order", token=use.token),
            })
    return render_template(
        "pack_order.html",
        order=order,
        pack=find_pack(order.product),
        state=state,
        uses=uses,
        keep=ways_to_keep(app, order),
        payment_state=details.get("payment_state", ""),
        payment_waiting=details.get("payment_waiting", False),
        mail_state=details.get("mail_state", ""),
        mail_address=details.get("mail_address", ""),
        # A wrong address for a payment checked by hand (manual_pay_page.py).
        pay_mail_error=details.get("pay_mail_error", ""),
        pay_mail_address=details.get("pay_mail_address", ""),
    ), status


def add_packs(
    app: Flask, orders: OrderStore, order_page: Callable,
    now: Callable[[], datetime],
) -> None:
    """Takes the app, the orders, the function that shows an order and the
    clock. Adds the pages of packs, and lists /packs in the sitemap while
    reports are on sale.
    """

    def pack_paths() -> list[str]:
        """Gives the public page of packs for the sitemap, if on sale."""
        if app.config["PAYMENTS"] is None:
            return []
        return [url_for("packs_page")]

    app.extensions.setdefault("sitemap", []).append(pack_paths)

    @app.context_processor
    def pack_facts() -> dict:
        """Gives the pages the packs, the wording of the box for a credit
        and the most reports one pack pays about the same person."""
        return {
            "pack_permission": PERMISSION, "pack_offers": PACKS,
            "pack_per_person": PER_PERSON,
        }

    def stop_if_sales_are_off() -> None:
        """Gives the 404 page if there is no payment service."""
        if app.config["PAYMENTS"] is None:
            abort(404)

    def find_order(token: str) -> Order:
        """Takes the secret token. Gives the order, or the 404 page."""
        return orders.get(token, now()) or abort(404)

    def choose_page(errors: dict | None = None, chosen: str = "",
                    accepted: str = "", status: int = 200):
        """Takes the errors of the form on /packs, or None, and what was
        chosen and ticked. Gives the page.

        Only the page without errors has its public address, so a page with
        errors stays "noindex".
        """
        public_url = ""
        if not errors:
            public_url = site_address(app) + url_for("packs_page")
        return render_template(
            "packs.html", packs=PACKS, errors=errors or {}, chosen=chosen,
            accepted=accepted, accept_text=ACCEPT, public_url=public_url,
            matching=find_report(MATCHING_ID),
            # What 10 unused credits of the first pack are refunded with,
            # if a pack is closed because its rules were broken.
            example_refund=paise_text(
                unused_refund(PACKS[0].price, PACKS[0].size, 10)
            ),
            per_person=PER_PERSON,
        ), status

    def payment_started(order: Order) -> bool:
        """Takes an order. Gives True if a payment for it is open or paid.

        Raises PaymentError if the payment company does not answer.
        """
        payments = app.config["PAYMENTS"]
        for checkout in orders.checkouts(order):
            payment = payments.fetch(checkout.payment_id)
            if payment.status in ("open", "paid"):
                return True
        return False

    def refuse(order: Order, errors: dict, typed: dict, status: int = 400):
        """Takes an order, the errors of its pack form and what was typed.
        Gives the order page with the form open."""
        return order_page(
            order, status, pack_errors=errors, pack_typed=typed,
        )

    @app.get("/packs")
    def packs_page():
        """Gives the page that explains the packs and sells them."""
        stop_if_sales_are_off()
        return choose_page()

    @app.post("/packs/order")
    def new_pack():
        """Takes the chosen pack and the ticked rules. Makes the pack's order
        and goes to it, to check and pay."""
        stop_if_sales_are_off()
        chosen = request.form.get("pack", "")
        accepted = request.form.get("accept", "")
        basket = pack_basket(chosen)
        errors = {}
        if basket is None:
            errors["pack"] = NO_PACK
            chosen = ""
        if accepted != "yes":
            errors["accept"] = NOT_ACCEPTED
        if errors:
            return choose_page(errors, chosen, accepted, 400)
        token = orders.create_pack(
            basket, find_pack(chosen).size, now(), ref_code=current_ref()
        )
        count(ORDER, basket.product)
        return redirect(url_for("show_order", token=token), 303)

    @app.post("/order/<token>/pack")
    def use_pack(token):
        """Takes a pack code, the ticked permission and a name. Makes a new
        order with the same details, paid by one credit, and goes to it."""
        stop_if_sales_are_off()
        order = find_order(token)
        if not pack_form_for(order):
            return redirect(url_for("show_order", token=token), 303)
        typed = {
            "code": request.form.get("code", "")[:60],
            "permission": request.form.get("permission", ""),
            "name": request.form.get("name", "")[:60],
        }
        errors = {}
        code = read_pack_code(typed["code"])
        if not code:
            errors["code"] = NO_CODE
        if typed["permission"] != "yes":
            errors["permission"] = NO_PERMISSION
        name, name_error = read_name(typed["name"])
        if name_error:
            errors["name"] = name_error
        if errors:
            return refuse(order, errors, typed)
        if order.open_needs:
            return order_page(order, 400, answers_missing=True)

        pack = orders.find_pack(code, now())
        if pack is None or not pack.paid:
            return refuse(order, {"code": UNKNOWN_CODE}, typed)
        state = orders.pack_state(pack)
        if state.closed:
            return refuse(order, {"code": CLOSED}, typed)
        if not state.left:
            return refuse(order, {"code": USED_UP}, typed)
        error = credit_error(find_pack(pack.product), order.report_ids)
        if error:
            return refuse(order, {"code": error}, typed)
        try:
            if payment_started(order):
                return refuse(order, {"code": STARTED}, typed)
        except PaymentError:
            return refuse(order, {"code": CHECK_FAILED}, typed, 503)

        basket = credit_basket(order.kinds[0])
        try:
            new_token = orders.use_pack(
                pack, order, basket, now(), name, per_person=PER_PERSON,
            )
        except PackPersonLimit:
            return refuse(order, {"code": PERSON_LIMIT}, typed)
        if new_token is None:
            # Someone used the last credit, or the pack was closed, a moment
            # ago.
            error = USED_UP
            if orders.pack_state(pack).closed:
                error = CLOSED
            return refuse(order, {"code": error}, typed)
        return redirect(url_for("show_order", token=new_token), 303)
