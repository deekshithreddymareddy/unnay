"""The owner's page /owner/orders: help one buyer.

A buyer writes "I paid, but I have no report" and gives an order number. The
owner types it here and sees what was bought, whether it is paid, what is
missing and every payment that was started, with buttons to
- ask the payment company again,
- write a missing report again,
- write down that the money was refunded (the refund itself is made in the
  payment company's dashboard),
- delete the person's details on request.
Above the search stands what waits for the owner: payments that have to go
back, and paid reports that could not be written (care.py).

It answers only to VAMA_OWNER_KEY, like /owner/stats (owner_page.py). It shows
no birth details, names or answers. The buyer's own page, which does, is one
click away, because the owner may have to look at it to help.
"""

import logging
from collections.abc import Callable
from datetime import datetime

from flask import Flask, redirect, render_template, request, url_for

from .care import PAID_TWICE, CareStore, OrderFacts
from .counts import INDIA, product_key
from .order_code import read_code
from .orders import Order, OrderStore
from .owner_page import check_owner_key, product_label
from .packs import paise_text, unused_refund

log = logging.getLogger(__name__)

# What the page says after a button. Only these keys count in the address.
DONE = {
    "paid": "The payment company confirms the payment. The order is paid.",
    "open": "The payment company has no finished payment for this order yet. "
            "If money left the buyer's account, it usually shows within an "
            "hour, or the bank returns it.",
    "failed": "The payment company says that no payment for this order went "
              "through.",
    "none": "The buyer never reached the payment page for this order.",
    "unknown": "The payment company did not give a certain answer. Try again "
               "in a few minutes.",
    "written": "The report is written. The buyer sees it on their page.",
    "writing": "The report is being written now. Open this page again in a "
               "few minutes.",
    "not_written": "The report could not be written. The buyer's page says so. "
                   "The reason is in the log of the site. If it cannot be put "
                   "right soon, refund the order.",
    "refunded": "The refund is written down. The order no longer counts as "
                "sold.",
    "returned": "Written down: that payment went back.",
    "erased": "The person's details are deleted, and their private link no "
              "longer works. The older backups go with the next hourly "
              "backup.",
}


def time_label(moment: str) -> str:
    """Takes a saved time or "". Gives it for India, such as
    "29 Dec 2026, 18:05", or ""."""
    if not moment:
        return ""
    when = datetime.fromisoformat(moment).astimezone(INDIA)
    return f"{when.day} {when:%b %Y, %H:%M}"


def state_of(facts: OrderFacts) -> str:
    """Takes an order. Gives its state in a few words."""
    order = facts.order
    if facts.erased_at:
        return "Details deleted"
    if facts.refunded_at:
        return "Refunded"
    if not facts.paid_at:
        return "Not paid"
    if order.is_gift:
        return "Paid, a gift"
    if order.is_pack:
        return "Paid, a report pack"
    if order.is_done:
        return "Paid, everything is delivered"
    if order.writing:
        return "Paid, being written"
    if order.ready_to_write:
        if order.tries:
            return "Paid, but writing the report failed"
        return "Paid. The report is written when the buyer opens their page"
    return "Paid, waits for an answer from the buyer"


def refund_facts(orders: OrderStore, facts: OrderFacts) -> dict:
    """Takes an order. Gives whether its refund can be written down, the
    amount, and otherwise why not."""
    order = facts.order
    if order is None or not facts.paid_at or facts.refunded_at:
        return {"possible": False, "why": ""}
    if order.from_gift:
        return {"possible": False, "why": (
            "This order was opened from a gift, so its reader paid nothing. "
            "An opened gift is not refunded."
        )}
    if order.from_pack:
        return {"possible": False, "why": (
            "This report was paid with a credit of a pack, so no money came "
            "in for it."
        )}
    if order.is_gift and orders.gift_state(order).opened:
        return {"possible": False, "why": (
            "This gift was opened. After that it is not refunded."
        )}
    if order.is_pack:
        pack = orders.pack_state(order)
        if pack.used:
            worth = paise_text(
                unused_refund(facts.amount, pack.size, pack.left)
            )
            return {"possible": False, "why": (
                f"{pack.used} of the {pack.size} credits are used, so the "
                "pack is not refunded. Only if you close it because its "
                f"rules were broken, the other credits are worth {worth}."
            )}
    return {"possible": True, "why": ""}


def add_owner_orders(
    app: Flask, orders: OrderStore, care: CareStore,
    check_again: Callable[[str], str],
    start_writing: Callable[[Order], bool],
) -> None:
    """Takes the app, the orders, the store of care.py, the function that
    asks the payment company about an order and the one that writes what is
    missing (both shop.py). Adds the page and its buttons."""

    def now() -> datetime:
        """Gives the current time."""
        return app.config["NOW"]()

    @app.context_processor
    def waiting_count() -> dict:
        """Gives the owner's pages how many things wait."""
        return {"orders_waiting": lambda: (
            len(care.money_back()) + len(care.stuck_orders(now()))
        )}

    def owner_page(owner_key: str, status: int = 200, code: str = "",
                   **details):
        """Takes the key and an order number, or "". Gives the page."""
        facts = care.facts(code, now()) if code else None
        shown = {}
        if facts is not None:
            order = facts.order
            is_gift = order is not None and order.is_gift
            shown = {
                "facts": facts, "order": order,
                "title": product_label(product_key(facts.product, is_gift)),
                "state": state_of(facts),
                "refund": refund_facts(orders, facts),
                "can_erase": order is not None and order.has_birth,
            }
        return render_template(
            "owner_orders.html", owner_key=owner_key, typed=code,
            money=care.money_back(), stuck=care.stuck_orders(now()),
            paid_twice=PAID_TWICE, time_label=time_label, **shown, **details,
        ), status

    @app.get("/owner/orders")
    def owner_orders():
        """Gives the owner what waits, and the order that was typed."""
        owner_key = check_owner_key(app)
        typed = request.args.get("order", "")
        done = DONE.get(request.args.get("done", ""), "")
        if not typed:
            return owner_page(owner_key, done=done)
        code = read_code(typed)
        if not code or care.facts(code, now()) is None:
            return owner_page(
                owner_key, 404, missing=True,
                error="There is no order with that number. It has 8 letters "
                      "and digits, such as VA-7K3M-9QX2. An order that was "
                      "never paid is deleted after 90 days.",
            )
        return owner_page(owner_key, code=code, done=done)

    @app.post("/owner/orders")
    def help_order():
        """Takes one button of the page: the order number and what to do."""
        owner_key = check_owner_key(app)
        action = request.form.get("action", "")
        code = read_code(request.form.get("order", ""))

        def back(done: str):
            """Goes back to the order and says what happened."""
            return redirect(url_for(
                "owner_orders", key=owner_key, order=code or None, done=done,
            ), 303)

        if action == "returned":
            code = ""
            if request.form.get("sure") != "yes":
                return owner_page(
                    owner_key, 400,
                    error="Tick the box once you have refunded that payment.",
                )
            care.was_returned(request.form.get("payment", "")[:200], now())
            return back("returned")

        facts = care.facts(code, now()) if code else None
        if facts is None or facts.order is None:
            return owner_page(owner_key, 404, error="That order is gone.")
        order = facts.order
        if action == "check":
            return back(check_again(order.token))
        if action == "write":
            care.allow_new_try(order)
            start_writing(orders.get(order.token, now()))
            order = orders.get(order.token, now())
            if order.writing:
                return back("writing")
            return back("not_written" if order.ready_to_write else "written")
        if request.form.get("sure") != "yes":
            return owner_page(
                owner_key, 400, code=code, error="Tick the box first.",
            )
        if action == "refund":
            if not refund_facts(orders, facts)["possible"] or \
                    not care.refund(order, now()):
                return owner_page(
                    owner_key, 400, code=code,
                    error="This order cannot be marked as refunded.",
                )
            log.info("Order %s: refund written down", code)
            return back("refunded")
        if action == "erase":
            codes = care.erase(order, now(), app.extensions.get("file_cache"))
            if not codes:
                return owner_page(
                    owner_key, 400, code=code,
                    error="Nothing was deleted. A payment that was started in "
                          "the last 5 days may still finish. Please wait "
                          "until then.",
                )
            app.extensions["reviews"].forget()
            log.info("Details deleted on request: %s", ", ".join(codes))
            return back("erased")
        return owner_page(owner_key, 400, code=code, error="Choose a button.")
