"""The receipt of a paid order: what was bought, from whom and for how much.

Not giving a bill or receipt is an unfair trade practice under the Consumer
Protection Act, 2019 (section 2(47)). An order that was paid by a gift or a
pack credit has none, because its buyer paid nothing: the giver and the buyer
of the pack get theirs on their own page.

It is no tax invoice. A business that is registered for GST needs one with a
running number, the rate and the service code: see LAUNCH_LEGAL.md.
"""

from datetime import datetime
from pathlib import Path

from flask import Flask, abort, render_template

from .business import long_day
from .database import open_database
from .file_cache import day_in_india
from .gifts import gift_title
from .offers import find_pack, product_as_sold
from .orders import Order, OrderStore


def has_receipt(order: Order) -> bool:
    """Takes an order. Tells whether its buyer paid money for it."""
    return order.paid and not order.from_gift and not order.from_pack


def paid_on(path: Path | str, order: Order) -> str:
    """Takes the database file and a paid order. Gives the day of the payment
    in India, such as "2 January 2027"."""
    with open_database(Path(path)) as db:
        row = db.execute(
            "SELECT paid_at FROM orders WHERE number = ?", (order.number,)
        ).fetchone()
    return long_day(day_in_india(datetime.fromisoformat(row["paid_at"])))


def receipt_title(order: Order) -> str:
    """Takes an order. Gives the name of what was bought."""
    if order.is_pack:
        pack = find_pack(order.product)
        return pack.title if pack else "Report pack"
    if order.is_gift:
        title = gift_title(order.product, order.report_ids, order.amount)
        return f"Gift: {title}"
    return product_as_sold(
        order.product, order.report_ids, order.amount
    ).title


def receipt_lines(order: Order) -> list[str]:
    """Takes an order. Gives the names of the reports in it, for an order of
    a gift or a pack nothing, because its title says it."""
    if order.is_gift or order.is_pack or len(order.kinds) < 2:
        return []
    return [kind.title for kind in order.kinds]


def add_receipts(app: Flask, orders: OrderStore) -> None:
    """Takes the app and the orders. Adds the page of the receipt."""

    @app.context_processor
    def receipt_test() -> dict:
        """Gives templates the test for the link to the receipt."""
        return {"has_receipt": has_receipt}

    @app.get("/order/<token>/receipt")
    def show_receipt(token):
        """Takes the secret token. Gives the receipt, to print or save."""
        order = orders.get(token, app.config["NOW"]())
        if order is None or not has_receipt(order):
            abort(404)
        return render_template(
            "receipt.html", order=order, lines=receipt_lines(order),
            title=receipt_title(order),
            paid_on=paid_on(app.config["ORDERS_DB"], order),
        )
