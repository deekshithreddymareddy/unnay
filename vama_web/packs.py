"""Packs of report credits for astrologers and marriage bureaus.

1. On /packs the buyer chooses a pack (offers.PACKS), confirms that they are
   18 or over and accept the pack rules, and pays for it like any order. The
   pack's order has no birth details: it holds the pack's id, its price, the
   number of credits (column "pack_size") and a pack code (column
   "pack_code").
2. After the payment, the pack's private order page shows the pack code, the
   credits left and the orders the credits paid.
3. For each client, the buyer makes a kundli and opens the order page of one
   report as usual. There they enter the pack code and tick an unticked box:
   PERMISSION. That makes a new order with the same birth details, already
   paid by one credit (column "paid_by_pack", amount 0). A Bureau Pack only
   pays for the Kundli Matching Report.
4. Reports paid with a credit are the same reports as any other: they keep
   the honest label and the site name. The terms forbid selling them with
   paid remedies or gemstones.
5. Credits have no end date. A pack whose credits are all unused can be
   refunded under the refund policy; the owner then closes it with
   "python -m vama_web.packs close PACK-XXXX-XXXX-XXXX" (column
   "pack_closed_at"). The same command closes a pack whose rules were broken.
   Either way the credits not yet used are refunded, each at the price paid
   for the pack divided by its credits (unused_refund). The command prints
   that amount; the owner refunds it with the payment company.
"""

import re
import secrets
import sys
from datetime import datetime
from pathlib import Path

from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE

from .bundle import BUNDLE
from .offers import Pack
from .order_code import ALPHABET, SEPARATORS

# The code the buyer types, such as PACK-7K3M-9QX2-ABCD. Twelve random letters
# of the order code alphabet: about 5 x 10^17 codes, so nobody finds one by
# trying (the form that takes a code is also rate limited).
PACK_PREFIX = "PACK"
PACK_LENGTH = 12
PACK_SHAPE = re.compile(f"[{ALPHABET}]{{{PACK_LENGTH}}}")

# The unticked box on an order page that is paid with a credit. Word for word
# as the owner asked for it.
PERMISSION = (
    "I have the written permission of each person whose birth details I "
    f"enter, and each is {MINIMUM_AGE} or over."
)
# The unticked box when a pack is bought.
ACCEPT = (
    f"I am {MINIMUM_AGE} or over, and I accept the pack rules above for "
    "every report I make with it."
)

# The errors of the forms.
NO_PACK = "Please choose a pack."
NOT_ACCEPTED = "Please confirm that you accept the pack rules."
NO_CODE = "Please enter the pack code, such as PACK-7K3M-9QX2-ABCD."
NO_PERMISSION = "Please confirm the permission of each person, and their age."
UNKNOWN_CODE = (
    "This pack code is not known, or its pack is not paid yet. Check it for "
    "typing mistakes."
)
CLOSED = "This pack is closed, so its code can no longer be used."
USED_UP = "Every credit of this pack has been used."
# A pack is for reports about many different people. One pack pays for at
# most this many reports about the same birth details, so that it is never a
# cheaper way to buy all reports for oneself (owner decision, 10 December
# 2026).
PER_PERSON = 2
PERSON_LIMIT = (
    f"One pack pays for at most {PER_PERSON} reports about the same person. "
    f"{BUNDLE.title} are there for more reports about one person."
)
ONE_REPORT = "A pack credit pays for an order of one report."
STARTED = (
    "A payment for this order has already been started. Please finish it, or "
    "make a new order from the kundli to use the pack."
)


def with_pack_hyphens(letters: str) -> str:
    """Takes "7K3M9QX2ABCD". Gives "PACK-7K3M-9QX2-ABCD"."""
    parts = [letters[start:start + 4] for start in range(0, len(letters), 4)]
    return "-".join([PACK_PREFIX, *parts])


def new_pack_code() -> str:
    """Gives a new random pack code."""
    letters = ""
    for _ in range(PACK_LENGTH):
        letters += secrets.choice(ALPHABET)
    return with_pack_hyphens(letters)


def read_pack_code(typed: str) -> str:
    """Takes a typed pack code. Gives it as it is saved, or "" if it is bad.

    Small letters, spaces and missing hyphens are fine, and "PACK" can be left
    out.
    """
    letters = SEPARATORS.sub("", typed[:60]).upper()
    if (len(letters) == len(PACK_PREFIX) + PACK_LENGTH
            and letters.startswith(PACK_PREFIX)):
        letters = letters[len(PACK_PREFIX):]
    if not PACK_SHAPE.fullmatch(letters):
        return ""
    return with_pack_hyphens(letters)


def credit_error(pack: Pack | None, report_ids: list[str]) -> str:
    """Takes a pack (None if it is no longer sold) and the reports of an
    order. Gives why one credit of the pack cannot pay for that order, or ""
    if it can."""
    if len(report_ids) != 1 or find_report(report_ids[0]) is None:
        return ONE_REPORT
    if pack and pack.only and report_ids[0] != pack.only:
        only = find_report(pack.only)
        return f"A {pack.name} only pays for the {only.title}."
    return ""


def unused_refund(amount: int, size: int, left: int) -> int:
    """Takes what was paid for a pack (paise), its number of credits and how
    many are not used. Gives the refund for the unused credits, in paise.

    Each credit is worth the same share of the price, so a pack with no
    credit used gets everything back. It is rounded down to the paisa; the
    prices of today's packs divide evenly.
    """
    if size <= 0 or left <= 0:
        return 0
    return amount * min(left, size) // size


def paise_text(paise: int) -> str:
    """Takes an amount in paise. Gives "₹399.60", or "₹999" when it is a
    whole number of rupees."""
    rupees, rest = divmod(paise, 100)
    if rest:
        return f"₹{rupees:,}.{rest:02d}"
    return f"₹{rupees:,}"


def pack_mail_text(code: str, left: int) -> str:
    """Takes the pack code and the credits left. Gives the lines for the
    email of the pack's order, which already has its number and link."""
    return (
        f"\nPack code: {code}\n"
        f"Credits left: {left}\n"
        "Enter the code on the order page of a report to pay for it with one "
        "credit. Keep the code private: anyone who has it can use the "
        "credits.\n"
    )


def main(
    arguments: list[str], database: Path | str | None = None,
    now: datetime | None = None,
) -> int:
    """Closes a pack after a refund, or because its rules were broken.
    Gives the exit status.

    Used as: python -m vama_web.packs close PACK-XXXX-XXXX-XXXX
    It prints the refund due for the credits not yet used. Without a
    database file it uses the site's own (instance/orders.db).
    """
    from .orders import OrderStore

    if len(arguments) != 2 or arguments[0] != "close":
        print("Use: python -m vama_web.packs close PACK-XXXX-XXXX-XXXX")
        return 2
    code = read_pack_code(arguments[1])
    if not code:
        print("That is not a pack code.")
        return 2
    if database is None:
        from . import create_app
        from .settings import DEVELOPMENT, load_env_file

        load_env_file()
        # Nobody visits this copy of the site, so it needs no SECRET_KEY.
        app = create_app({"ENV_NAME": DEVELOPMENT})
        database = app.config["ORDERS_DB"]
        now = app.config["NOW"]()
    if now is None:
        now = datetime.now().astimezone()
    orders = OrderStore(database)
    pack = orders.find_pack(code, now)
    if pack is None or not orders.close_pack(code, now):
        print(f"{code} was not closed: it is unknown, not paid or already "
              "closed.")
        return 1
    state = orders.pack_state(pack)
    refund = unused_refund(pack.amount, state.size, state.left)
    print(f"{code} is closed and its credits can no longer be used. "
          "Reports it already paid for stay.")
    print(f"{state.left} of {state.size} credits were not used. Refund "
          f"{paise_text(refund)} of the {paise_text(pack.amount)} paid, with "
          "the payment company, unless it was refunded already.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
