"""The pages of the offers: ticking Any 3, a second report, the upgrade.

The prices and what each order holds come from offers.py. Every offer makes a
new order and leaves the order it started from as it was, so a payment that is
already open for that order can never be paid at a changed amount.
"""

from collections.abc import Callable
from datetime import datetime

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.price_offers import offer_today, price_today
from vama.reports.base import MINIMUM_AGE, REPORT_PRICE, is_old_enough

from .bundle import BUNDLE, BUNDLE_PRICE, least_percent_off, rupees_text
from .catalogue import report_groups
from .counts import ORDER, count
from .offers import (
    ANY_THREE, SECOND_ID, UPGRADE_ID, Upgrade, cheaper_basket,
    second_choices, upgrade_offer, with_second_basket, without_second_basket,
)
from .orders import Order, OrderStore
from .referrals import current_ref
from .saved_charts import ChartStore, chart_from_birth


def too_young_page():
    """Gives the page for a chart of someone under 18, and its status."""
    return render_template(
        "message.html",
        title=f"Reports are for ages {MINIMUM_AGE} and over",
        text="The free kundli is open to everyone.",
    ), 403


def show_pick_page(
    token: str, birth: dict, picked: list[str], error: str, status: int
):
    """Takes a kundli's token and birth details, the ticked report ids and an
    error or "". Gives the page where three reports are ticked, and the status.
    """
    return render_template(
        "pick_three.html", token=token, birth=birth, picked=picked,
        error=error, groups=report_groups(ANY_THREE.reports),
    ), status


def upgrade_for(orders: OrderStore, order: Order) -> Upgrade | None:
    """Takes an order. Gives the upgrade to all reports, or None.

    Only a paid order offers it, for the reports this order does not have,
    at the bundle price minus what was paid for this order (and for an
    upgrade made from it). Other orders for the same birth details never
    count: anyone who knows the birth details can order for them, so they
    may be someone else's (OrderStore.paid_for_order).

    The own order of a gift or of a pack has no birth details, so it never
    offers it. Nor does an order for which nothing was paid, such as a gift
    receiver's or one paid with a pack credit: for it the upgrade would only
    be the bundle at the full price, which the kundli page already sells. An
    upgrade's own order completes the bundle with the order it was made from,
    so it offers nothing more.
    """
    if not order.paid or not order.has_birth or order.product == UPGRADE_ID:
        return None
    paid, owned = orders.paid_for_order(order)
    if paid <= 0:
        return None
    return upgrade_offer(paid, owned)


def range_text(prices: list[int]) -> str:
    """Takes prices in paise. Gives them as "₹299 to ₹699", or as one price
    if all are the same."""
    lowest, highest = min(prices), max(prices)
    if lowest == highest:
        return rupees_text(lowest)
    return f"{rupees_text(lowest)} to {rupees_text(highest)}"


def upgrade_mail_text(upgrade: Upgrade | None) -> str:
    """Takes the upgrade of an order, or None. Gives email lines, or ""."""
    if upgrade is None:
        return ""
    offer = offer_today()
    how_long = "There is no deadline."
    if offer is not None:
        how_long = (
            f"This is the {offer.name}: from {offer.over_on} "
            f"{BUNDLE.title} cost {rupees_text(BUNDLE.full_price)}."
        )
    price = rupees_text(upgrade.basket.amount)
    full = rupees_text(upgrade.full_price)
    paid = rupees_text(upgrade.already_paid)
    return (
        f"\n{BUNDLE.title} for the same birth details: the other "
        f"{upgrade.count} reports for {price} ({full} less the {paid} "
        "paid for this order). Only this order counts, so if you bought "
        "other reports for these birth details on another order, they are "
        f"among these too. {how_long} Open the link above to see it.\n"
    )


def add_offers(
    app: Flask, charts: ChartStore, orders: OrderStore,
    order_page: Callable, now: Callable[[], datetime],
) -> None:
    """Takes the app, the saved charts, the orders, the function that shows an
    order and the clock. Adds the pages of the offers.
    """

    @app.context_processor
    def offer_facts() -> dict:
        """Gives the pages Any 3 Reports, the price of a second report, and
        today's price offer with what it saves at least, or None."""
        offer = offer_today()
        return {
            "any_three": ANY_THREE,
            "second_price": price_today(SECOND_ID, REPORT_PRICE),
            "price_offer": offer,
            "offer_percent": least_percent_off(offer) if offer else 0,
            "normal_report_price": REPORT_PRICE,
            "normal_bundle_price": BUNDLE_PRICE,
            "prices_before": range_text(
                [kind.price_before for kind in BUNDLE.reports]
            ),
        }

    def stop_if_sales_are_off() -> None:
        """Gives the 404 page if there is no payment service."""
        if app.config["PAYMENTS"] is None:
            abort(404)

    def find_order(token: str) -> Order:
        """Takes the secret token. Gives the order, or the 404 page."""
        return orders.get(token, now()) or abort(404)

    def new_order_from(order: Order, basket, extras: dict | None,
                       is_new: bool = False, upgrade_of: int | None = None):
        """Takes the order it starts from, the new basket, the answers to
        take over, whether it is a new sale rather than the same checkout
        changed, and for an upgrade the number of the paid order it counts.
        Makes the new order and goes to its payment.

        The new order keeps the referral code of the order it starts from,
        or takes the visitor's own one (referrals.py).
        """
        ref_code = order.ref_code or current_ref()
        token = orders.create_from(
            basket, order.birth, now(), name=order.name, extras=extras,
            ref_code=ref_code, upgrade_of=upgrade_of,
        )
        if is_new:
            count(ORDER, basket.product, ref_code)
        return redirect(url_for("show_order", token=token, _anchor="pay"), 303)

    @app.get("/kundli/<token>/any-3")
    def pick_three(token):
        """Takes a kundli's token. Gives the page to tick three reports, or
        leads to the cards while Any 3 is not on offer."""
        stop_if_sales_are_off()
        birth = charts.get(token)
        if birth is None:
            abort(404)
        if not is_old_enough(chart_from_birth(birth), now()):
            return too_young_page()
        if not ANY_THREE.is_offered:
            return redirect(
                url_for("show_kundli", token=token, _anchor="reports"), 303
            )
        return show_pick_page(token, birth, [], "", 200)

    @app.post("/order/<token>/second")
    def add_second(token):
        """Makes a new order with one more report."""
        stop_if_sales_are_off()
        order = find_order(token)
        # A gift or a pack has no birth details for a second report.
        if order.paid or not order.has_birth or not second_choices(
            order.product, order.report_ids
        ):
            return redirect(url_for("show_order", token=token), 303)
        basket = with_second_basket(
            order.product, order.report_ids, request.form.get("second", ""),
        )
        if basket is None:
            return order_page(order, 400, second_error=True)
        # The same checkout: the answers given a moment ago stay.
        return new_order_from(order, basket, order.extras)

    @app.post("/order/<token>/second/remove")
    def remove_second(token):
        """Makes a new order without the second report."""
        stop_if_sales_are_off()
        order = find_order(token)
        basket = without_second_basket(order.product, order.report_ids)
        if order.paid or basket is None:
            return redirect(url_for("show_order", token=token), 303)
        return new_order_from(order, basket, order.extras)

    @app.post("/order/<token>/price-today")
    def order_at_price_today(token):
        """Makes the same order again at today's price, if that is lower."""
        stop_if_sales_are_off()
        order = find_order(token)
        basket = cheaper_basket(order.product, order.amount)
        if order.paid or not order.has_birth or basket is None:
            return redirect(url_for("show_order", token=token), 303)
        return new_order_from(order, basket, order.extras)

    @app.post("/order/<token>/upgrade")
    def upgrade(token):
        """Makes an order for the rest of the bundle, after a paid order."""
        stop_if_sales_are_off()
        order = find_order(token)
        offer = upgrade_for(orders, order)
        if offer is None:
            return redirect(url_for("show_order", token=token), 303)
        if not is_old_enough(chart_from_birth(order.birth), now()):
            return too_young_page()
        again = orders.open_upgrade(offer.basket, order.number)
        if again:
            # A second press opens the order that the first one made. Two
            # payable orders for the same reports could both be paid.
            return redirect(
                url_for("show_order", token=again, _anchor="pay"), 303
            )
        # A partner's details were given for the earlier order only, so the
        # new one asks again.
        return new_order_from(
            order, offer.basket, None, is_new=True, upgrade_of=order.number
        )
