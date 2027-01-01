"""Gifts: one person pays, another enters their own birth details.

1. The giver chooses one report, Any 3 Reports or all reports on /gift and
   pays for it like any order. The gift's order has no birth details: it only
   holds what was bought, its price and a gift code (column "gift_code").
2. After the payment, the giver's private order page shows a gift link and
   the gift code to pass on.
3. The receiver opens the link (or types the code), confirms they are 18 or
   over and enters their own birth details. That makes a new order for them,
   paid by the gift (column "gift_of"), with its own private link. The giver
   never sees it.
4. A gift can be opened once. It has no end date. An unopened gift can be
   refunded under the refund policy; the owner then closes it with
   "python -m vama_web.gifts refund GIFT-XXXX-XXXX-XXXX", so it can no longer
   be opened (column "gift_refunded_at").

The prices are those of offers.py: a gift costs what the same reports cost
for oneself.
"""

import re
import secrets
import sys

from vama.reports.base import MINIMUM_AGE, ReportType

from .bundle import Bundle
from .offers import (
    ANY_THREE, ANY_THREE_ID, Basket, any_three_basket, card_basket,
    product_as_sold, read_picks,
)
from .order_code import ALPHABET, SEPARATORS

# The code the receiver types, such as GIFT-7K3M-9QX2-ABCD. Twelve random
# letters of the order code alphabet: about 5 x 10^17 codes, so nobody finds
# one by trying (the pages that take a code are also rate limited).
GIFT_PREFIX = "GIFT"
GIFT_LENGTH = 12
GIFT_SHAPE = re.compile(f"[{ALPHABET}]{{{GIFT_LENGTH}}}")

# Shown on the giver's page and the receiver's page.
NO_CHOICE = "Please choose the report to give."
NOT_ADULT = f"Please confirm that you are {MINIMUM_AGE} or over."


def with_gift_hyphens(letters: str) -> str:
    """Takes "7K3M9QX2ABCD". Gives "GIFT-7K3M-9QX2-ABCD"."""
    parts = [letters[start:start + 4] for start in range(0, len(letters), 4)]
    return "-".join([GIFT_PREFIX, *parts])


def new_gift_code() -> str:
    """Gives a new random gift code."""
    letters = ""
    for _ in range(GIFT_LENGTH):
        letters += secrets.choice(ALPHABET)
    return with_gift_hyphens(letters)


def read_gift_code(typed: str) -> str:
    """Takes a typed gift code. Gives it as it is saved, or "" if it is bad.

    Small letters, spaces and missing hyphens are fine, and "GIFT" can be left
    out.
    """
    letters = SEPARATORS.sub("", typed[:60]).upper()
    if (len(letters) == len(GIFT_PREFIX) + GIFT_LENGTH
            and letters.startswith(GIFT_PREFIX)):
        letters = letters[len(GIFT_PREFIX):]
    if not GIFT_SHAPE.fullmatch(letters):
        return ""
    return with_gift_hyphens(letters)


def gift_basket(product_id: str, picked: list[str]) -> tuple[Basket | None, str]:
    """Takes the product chosen on /gift and, for Any 3, the ticked ids.

    Gives the basket of the gift at today's price, or None and an error to
    show. One report, Any 3 (while it is on offer) and the bundle can be
    given.
    """
    if product_id == ANY_THREE_ID and ANY_THREE.is_offered:
        kinds, error = read_picks(picked)
        if error:
            return None, error
        return any_three_basket(kinds), ""
    basket = card_basket(product_id)
    if basket is None:
        return None, NO_CHOICE
    return basket, ""


def gift_title(product_id: str, report_ids: list[str], amount: int) -> str:
    """Takes what a gift's order saved. Gives its name, such as "All 13
    Reports" or "Spouse Report"."""
    product = product_as_sold(product_id, report_ids, amount)
    if product is None:
        return "Reports"
    return product.title


def gift_reports(
    product_id: str, report_ids: list[str], amount: int
) -> tuple[ReportType, ...]:
    """Takes what a gift's order saved. Gives the reports in it."""
    product = product_as_sold(product_id, report_ids, amount)
    if isinstance(product, Bundle):
        return product.reports
    if product is None:
        return ()
    return (product,)


def gift_mail_text(gift_link: str, code: str) -> str:
    """Takes the gift link and the code. Gives the lines for the giver's
    email, which already has the order number and the giver's own link."""
    return (
        f"\nGift link to pass on: {gift_link}\n"
        f"Gift code: {code}\n"
        "Whoever opens it enters their own birth details. You will not see "
        "them, nor the reports.\n"
    )


def main(arguments: list[str]) -> int:
    """Closes an unopened gift after its refund. Gives the exit status.

    Used as: python -m vama_web.gifts refund GIFT-XXXX-XXXX-XXXX
    """
    from . import create_app
    from .orders import OrderStore
    from .settings import DEVELOPMENT, load_env_file

    if len(arguments) != 2 or arguments[0] != "refund":
        print("Use: python -m vama_web.gifts refund GIFT-XXXX-XXXX-XXXX")
        return 2
    code = read_gift_code(arguments[1])
    if not code:
        print("That is not a gift code.")
        return 2
    load_env_file()
    # Nobody visits this copy of the site, so it needs no SECRET_KEY.
    app = create_app({"ENV_NAME": DEVELOPMENT})
    orders = OrderStore(app.config["ORDERS_DB"])
    if orders.refund_gift(code, app.config["NOW"]()):
        print(f"{code} is closed and can no longer be opened. Refund the "
              "payment with the payment company.")
        return 0
    print(f"{code} was not closed: it is unknown, not paid, already opened "
          "or already closed.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
