"""The pages of gifts: choosing one, the giver's page, opening one.

How a gift works is explained in gifts.py. The giver's order is shown by
show_gift_order_page instead of the normal order page, because it has no birth
details and no reports. The receiver's order is a normal order page.
"""

from collections.abc import Callable
from datetime import datetime
from io import BytesIO
from urllib.parse import quote

from flask import (
    Flask, abort, redirect, render_template, request, send_file, url_for,
)

from vama.brand import SITE_NAME
from vama.reports import REPORTS
from vama.reports.base import MINIMUM_AGE

from .buyer_name import read_name
from .catalogue import report_groups
from .counts import ORDER, count, product_key
from .exports.gift_card_file import gift_card_pdf
from .free_tools import form_parts, months, read_adult
from .gift_card import (
    FIELDS, GREETINGS, OCCASIONS, empty_card, read_card,
)
from .gifts import (
    NOT_ADULT, gift_basket, gift_reports, gift_title, read_gift_code,
)
from .info_pages import site_address
from .offers import ANY_THREE, ANY_THREE_ID, before_offer, full_price_of
from .order_page import ways_to_keep
from .orders import Order, OrderStore
from .places import default_index
from .referrals import current_ref

# The date error for a receiver under the minimum age. The gift stays
# unopened, so the giver can ask for a refund.
TOO_YOUNG = (
    f"Reports are for ages {MINIMUM_AGE} and over, so this gift cannot be "
    "opened for this birth date. The person who gave it can ask for a refund."
)


def gift_link(app: Flask, gift: Order) -> str:
    """Takes a gift's order. Gives the complete address to pass on."""
    return site_address(app) + url_for("show_gift", code=gift.gift_code)


def gift_message(link: str) -> str:
    """Takes the gift link. Gives the WhatsApp address that opens a new
    message with it. Nothing but the link and one line goes into it."""
    text = f"A gift for you from {SITE_NAME}. Open it here: {link}"
    return f"https://wa.me/?text={quote(text, safe='')}"


def show_gift_order_page(
    app: Flask, orders: OrderStore, order: Order, status: int, **details
):
    """Takes a gift's order. Gives the giver's page and the status.

    Before the payment it shows what is given and the Pay button. After it,
    the gift link, the code and whether the gift was opened, but nothing
    about the receiver. details can hold payment_state, and mail_state with
    mail_address after the form that emails the link (see shop.py). card and
    card_errors come back after a mistake in the form of the gift card.
    pay_mail_error and pay_mail_address come back after a wrong address in
    the email form of a payment checked by hand (manual_pay_page.py).
    """
    state = None
    link = ""
    if order.paid:
        state = orders.gift_state(order)
        link = gift_link(app, order)
    reports = gift_reports(order.product, order.report_ids, order.amount)
    return render_template(
        "gift_order.html",
        order=order,
        title=gift_title(order.product, order.report_ids, order.amount),
        reports=reports,
        one_by_one=sum(kind.price for kind in reports),
        before=before_offer(order.product, order.amount),
        later=full_price_of(order.product),
        state=state,
        gift_link=link,
        whatsapp=gift_message(link) if link else "",
        keep=ways_to_keep(app, order),
        payment_state=details.get("payment_state", ""),
        payment_waiting=details.get("payment_waiting", False),
        mail_state=details.get("mail_state", ""),
        mail_address=details.get("mail_address", ""),
        card=details.get("card") or empty_card(),
        card_errors=details.get("card_errors", {}),
        card_fields=FIELDS,
        occasions=OCCASIONS,
        # A wrong address for a payment checked by hand (manual_pay_page.py).
        pay_mail_error=details.get("pay_mail_error", ""),
        pay_mail_address=details.get("pay_mail_address", ""),
    ), status


def add_gifts(
    app: Flask, orders: OrderStore, now: Callable[[], datetime]
) -> None:
    """Takes the app, the orders and the clock. Adds the pages of gifts, and
    lists /gift in the sitemap while reports are on sale.
    """
    places = default_index()

    def gift_paths() -> list[str]:
        """Gives the public page of gifts for the sitemap, if on sale."""
        if app.config["PAYMENTS"] is None:
            return []
        return [url_for("gift_page")]

    app.extensions.setdefault("sitemap", []).append(gift_paths)

    def stop_if_sales_are_off() -> None:
        """Gives the 404 page if there is no payment service."""
        if app.config["PAYMENTS"] is None:
            abort(404)

    def choose_page(errors: dict | None = None, typed_code: str = "",
                    status: int = 200):
        """Takes the errors of the forms on /gift, or None. Gives the page.

        Only the page without errors has its public address, so a page with
        errors stays "noindex". While nothing is on sale, the page has only
        the form for a gift code and stays "noindex" too.
        """
        public_url = ""
        if not errors and app.config["PAYMENTS"] is not None:
            public_url = site_address(app) + url_for("gift_page")
        return render_template(
            "gift.html", groups=report_groups(REPORTS), errors=errors or {},
            typed_code=typed_code, public_url=public_url,
        ), status

    def pick_page(picked: list[str], error: str, status: int):
        """Takes the ticked ids and an error or "". Gives the page where the
        giver ticks the three reports of Any 3."""
        return render_template(
            "gift_pick.html", groups=report_groups(REPORTS), picked=picked,
            error=error,
        ), status

    def gift_message_page(title: str, text: str, status: int):
        """Takes a title, a text and a status. Gives a page that only says
        something about a gift."""
        return render_template("message.html", title=title, text=text), status

    def find_open_gift(code: str):
        """Takes a gift code from an address. Gives (gift, None) if it can be
        opened, or (None, the page that says why not)."""
        gift = orders.find_gift(code, now())
        if gift is None:
            return None, gift_message_page(
                "This gift code is not known",
                "Check the link or the code for typing mistakes. A long link "
                "is easily cut off when it is copied.",
                404,
            )
        if not gift.paid:
            return None, gift_message_page(
                "This gift is not ready yet",
                "It has not been paid yet. Please ask the person who gave it "
                "to you.",
                404,
            )
        state = orders.gift_state(gift)
        if state.refunded:
            return None, gift_message_page(
                "This gift was refunded",
                "It can no longer be opened. Please ask the person who gave "
                "it to you.",
                410,
            )
        if state.opened:
            return None, gift_message_page(
                "This gift has already been opened",
                "A gift can be opened once. Whoever opened it got a private "
                "link of their own to the reports. If that was you, the "
                "order number and your birth date lead you back through "
                "Find my report.",
                410,
            )
        return gift, None

    def open_page(gift: Order, form=None, adult: str = "", name: str = "",
                  status: int = 200):
        """Takes a gift that can be opened and the receiver's form with its
        errors, or None. Gives the page where the receiver opens it."""
        parts = form_parts(form)
        parts["values"]["adult"] = adult
        parts["values"]["name"] = name
        return render_template(
            "gift_open.html", gift=gift,
            title=gift_title(gift.product, gift.report_ids, gift.amount),
            reports=gift_reports(gift.product, gift.report_ids, gift.amount),
            months=months(), **parts,
        ), status

    @app.get("/gift")
    def gift_page():
        """Gives the page to choose a gift, and to type a gift code.

        A gift that was paid can be opened at any time, so the form for the
        code is there also while nothing is on sale.
        """
        return choose_page()

    @app.get("/gift/any-3")
    def gift_pick_three():
        """Gives the page to tick the three reports of a gift of Any 3, or
        leads back to the gifts while it is not on offer."""
        stop_if_sales_are_off()
        if not ANY_THREE.is_offered:
            return redirect(url_for("gift_page"), 303)
        return pick_page([], "", 200)

    @app.post("/gift/order")
    def new_gift():
        """Takes the chosen product (and for Any 3 the ticked reports).
        Makes the gift's order and goes to it, to check and pay."""
        stop_if_sales_are_off()
        wanted = request.form.get("report", "")
        picked = request.form.getlist("pick")
        basket, error = gift_basket(wanted, picked)
        if (basket is None and wanted == ANY_THREE_ID
                and ANY_THREE.is_offered):
            return pick_page(picked, error, 400)
        if basket is None:
            return choose_page({"report": error}, status=400)
        token = orders.create_gift(basket, now(), ref_code=current_ref())
        count(ORDER, product_key(basket.product, True))
        return redirect(url_for("show_order", token=token), 303)

    @app.post("/gift/code")
    def enter_gift_code():
        """Takes a typed gift code. Goes to the gift's page."""
        typed = request.form.get("code", "")[:60]
        code = read_gift_code(typed)
        if not code:
            return choose_page(
                {"code": "Please enter the gift code, such as "
                         "GIFT-7K3M-9QX2-ABCD."},
                typed, 400,
            )
        return redirect(url_for("show_gift", code=code), 303)

    @app.get("/gift/<code>")
    def show_gift(code):
        """Takes a gift code. Gives the page where the receiver opens it.

        A paid gift opens also while nothing is on sale.
        """
        saved = read_gift_code(code)
        if not saved:
            abort(404)
        if saved != code:
            # A code typed in small letters or without hyphens.
            return redirect(url_for("show_gift", code=saved), 303)
        gift, refusal = find_open_gift(saved)
        if refusal:
            return refusal
        return open_page(gift)

    @app.post("/gift/<code>")
    def open_gift(code):
        """Takes the receiver's birth details, the 18+ tick and a name.
        Makes the receiver's order, paid by the gift, and goes to it."""
        saved = read_gift_code(code)
        if saved != code:
            abort(404)
        gift, refusal = find_open_gift(saved)
        if refusal:
            return refusal
        moment = now()
        form = read_adult(request.form, places, moment, TOO_YOUNG)
        adult = request.form.get("adult", "")
        if adult != "yes":
            form.errors["adult"] = NOT_ADULT
        typed_name = request.form.get("name", "")[:60]
        name, name_error = read_name(typed_name)
        if name_error:
            form.errors["name"] = name_error
        if form.errors:
            return open_page(gift, form, adult, typed_name, 400)
        token = orders.open_gift(gift, form.birth_details(), moment, name)
        if token is None:
            # Someone else opened it a moment ago.
            _, refusal = find_open_gift(saved)
            return refusal or abort(404)
        return redirect(url_for("show_order", token=token), 303)

    @app.post("/order/<token>/gift-card.pdf")
    def gift_card(token):
        """Takes the occasion, two names and a line for the card. Gives the
        card as a PDF. Nothing typed here is saved."""
        order = orders.get(token, now()) or abort(404)
        if not order.is_gift:
            abort(404)
        state = orders.gift_state(order) if order.paid else None
        if state is None or state.opened or state.refunded:
            # Nothing to pass on, or no longer. The page says why.
            return redirect(url_for("show_order", token=token), 303)
        card, errors = read_card(request.form)
        if errors:
            return show_gift_order_page(
                app, orders, order, 400, card=card, card_errors=errors,
            )
        data = gift_card_pdf(
            card, GREETINGS[card["occasion"]],
            gift_title(order.product, order.report_ids, order.amount),
            len(order.report_ids), gift_link(app, order), order.gift_code,
            site_address(app),
        )
        return send_file(
            BytesIO(data), mimetype="application/pdf", as_attachment=True,
            download_name="gift-card.pdf",
        )
