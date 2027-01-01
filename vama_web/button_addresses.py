"""Addresses that only work from a button, opened as a normal page.

The answer to a form stands at the address the form was sent to, such as
/guna-milan/score. When someone opens that address again (a shared link, a
bookmark, the address bar, or a phone that reopens its tabs), the browser
asks for it without the form. These addresses then lead to the page where
the form is, instead of to an error page.
"""

from flask import Flask, redirect, request, url_for

# The address of each form, and the endpoint of the page to go to.
START_PAGES = {
    "/order": "home",
    "/order/from-tool": "free_tool_list",
    "/guna-milan/score": "guna_milan",
    "/guna-milan/second-person": "guna_milan",
    "/love-compatibility/answer": "love_match",
    "/love-compatibility/second-person": "love_match",
    "/kundli-not-matching/answer": "not_matching",
    "/kundli-not-matching/second-person": "not_matching",
    "/gift/order": "gift_page",
    "/gift/code": "gift_page",
    "/packs/order": "packs_page",
}
# The buttons of an order. They lead to the order's own page.
ORDER_BUTTONS = (
    "pay", "report", "email", "second", "second/remove", "price-today",
    "upgrade", "pack", "pay-mail", "family-page.pdf", "gift-card.pdf",
    "review/<report_id>",
)


def add_button_addresses(app: Flask) -> None:
    """Takes the app. Adds the ways from these addresses to a page."""

    def to_the_form():
        """Goes to the page with the form of this address."""
        return redirect(url_for(START_PAGES[request.path]), 303)

    for path in START_PAGES:
        app.add_url_rule(
            path, "reopened_form_address", to_the_form, methods=["GET"]
        )

    def reopened_button_address(token: str, report_id: str = ""):
        """Takes the order's token. Goes to the order page."""
        return redirect(url_for("show_order", token=token), 303)

    for button in ORDER_BUTTONS:
        app.add_url_rule(
            f"/order/<token>/{button}", "reopened_button_address",
            reopened_button_address, methods=["GET"],
        )
