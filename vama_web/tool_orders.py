"""From the result of a free tool straight to the payment page.

The button under "Want the whole picture?" (templates/_free_tools.html) sends
the birth details of the result here. The order page then opens at once,
without a stop at the long kundli page. The free Guna Milan score and the love
compatibility check send the second person too, if the visitor ticked that
these details may be saved. Otherwise the order page asks for them, as for
every order (extras_page.py).
"""

from flask import Flask, abort, redirect, request, url_for

from vama.reports import find_report
from vama.reports.base import is_old_enough

from .birth_form import read_form
from .counts import ORDER, PAGE_OF_ANSWER, PAGE_ORDER, count
from .extras import read_partner
from .free_tools import birth_values
from .offers import card_basket
from .offers_page import too_young_page
from .orders import OrderStore
from .places import default_index
from .referrals import current_ref

# In front of the names of the second person's fields.
SECOND = "second_"
PARTNER = "partner"


def add_tool_orders(app: Flask, orders: OrderStore) -> None:
    """Takes the app and the orders. Adds the address of the button."""
    places = default_index()

    @app.post("/order/from-tool")
    def order_from_tool():
        """Takes a report id, birth details that a free tool has checked and
        the answer page they come from. Creates the order and shows it."""
        kind = find_report(request.form.get("report", ""))
        if app.config["PAYMENTS"] is None or kind is None:
            abort(404)
        now = app.config["NOW"]()
        form = read_form(request.form, places, now)
        if form.errors:
            # Only changed hidden fields can lead here.
            return redirect(url_for("home", report=kind.id), 303)
        if not is_old_enough(form.chart, now):
            return too_young_page()
        extras = None
        if kind.needs == PARTNER:
            second = birth_values(request.form, SECOND)
            second["buyer_is"] = request.form.get("buyer_is", "")
            second["permission"] = request.form.get("permission", "")
            answers = read_partner(second, places, now).answers
            if answers is not None:
                extras = {PARTNER: answers}
        basket = card_basket(kind.id)
        token = orders.create_from(
            basket, form.birth_details(), now, extras=extras,
            ref_code=current_ref(),
        )
        count(ORDER, basket.product)
        page = PAGE_OF_ANSWER.get(request.form.get("answer", ""))
        if page:
            count(PAGE_ORDER, page)
        return redirect(url_for("show_order", token=token), 303)
