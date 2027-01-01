"""What an order is for and what it costs: one place for products and prices.

Every new order is made from a Basket: the product id that is saved with the
order, its reports and the amount in paise. Only the functions in this file
make baskets, so a price is never typed into a page or a route.

The product ids that an order can have:

- the id of a report, such as "spouse": one report at its own price
- "bundle": All 13 Reports (vama_web/bundle.py)
- "any3": Any 3 Reports, three reports that the buyer ticked. It is not on
  offer while three single reports cost no more (AnyThree.is_offered)
- "second": one report and one more added at checkout, each at its own price
- "upgrade": the reports of the bundle that a paid order does not have, for the
  bundle price minus what was paid for that order. Other orders for the same
  birth details never count: they may be someone else's
- "pack25", "pack100" and "bureau50": a pack of report credits for astrologers
  and marriage bureaus (see packs.py). Its order holds no reports; each credit
  later pays one order of one report.

An order keeps the product, reports and amount it was made with. Nothing here
changes a saved order: adding or removing the second report makes a new order.
product_as_sold reads a saved order back, also one made before an offer
existed or at an earlier price.

Later offers (gifts, pack credits, referral codes) should make their orders
from a Basket too, and keep what they add in columns of their own.
"""

from dataclasses import dataclass

from vama.reports import REPORTS, find_report
from vama.price_offers import PRICES_OF_2026
from vama.reports.base import ReportType

from . import bundle as bundle_module
from .bundle import BUNDLE_ID, Bundle, product_as_sold as bundle_as_sold

# "Any 3 Reports", in paise, set on 29 December 2026 (DECISIONS.md). If the three ticked
# reports cost less one by one, the buyer pays only their sum.
ANY_THREE_ID = "any3"
ANY_THREE_PRICE = 99900
ANY_THREE_COUNT = 3
# A second report added on the order page of a single report. It costs what it
# costs alone: the two need only one payment.
SECOND_ID = "second"
# What it cost on the public site until 1 January 2027, in paise.
EARLIER_SECOND_PRICE = 29900
# The rest of the bundle after a paid order for the same birth details.
UPGRADE_ID = "upgrade"
# The Kundli Matching Report, the only report a Bureau Pack pays for.
MATCHING_ID = "milan"


@dataclass(frozen=True)
class Basket:
    """What a new order is for, before it is saved."""
    product: str  # saved in the column "product" of the order
    reports: tuple[ReportType, ...]
    amount: int  # paise, what the buyer pays

    @property
    def report_ids(self) -> list[str]:
        """The ids of the reports, in the order in which they are written."""
        return [kind.id for kind in self.reports]

    @property
    def one_by_one(self) -> int:
        """What the same reports cost alone today, in paise."""
        return sum(kind.price for kind in self.reports)

    @property
    def saving(self) -> int:
        """How much less the basket costs than that, in paise, or 0."""
        return max(0, self.one_by_one - self.amount)


@dataclass(frozen=True)
class AnyThree:
    """The offer "Any 3 Reports" as a card shows it, before anything is ticked.

    The first fields have the same names as in ReportType and Bundle, so the
    birth form can say what was clicked.
    """
    id: str
    icon: str
    title: str
    promise: str
    price: int  # paise
    count: int  # how many reports are ticked
    reports: tuple[ReportType, ...]  # the reports to choose from

    @property
    def is_offered(self) -> bool:
        """True while it can save money. With one low price for every report
        three of them cost less one by one, so pages do not show it."""
        prices = sorted(kind.price for kind in self.reports)
        return self.price < sum(prices[-self.count:])


ANY_THREE = AnyThree(
    id=ANY_THREE_ID,
    icon="bundle",
    title="Any 3 Reports",
    promise="Tick the three reports you want. One payment, one link.",
    price=ANY_THREE_PRICE,
    count=ANY_THREE_COUNT,
    reports=REPORTS,
)


@dataclass(frozen=True)
class Upgrade:
    """The offer to get the rest of the bundle, after a paid order."""
    basket: Basket
    already_paid: int  # paise, for the same birth details
    full_price: int  # paise, the price of the bundle today

    @property
    def count(self) -> int:
        """How many reports the buyer gets with it."""
        return len(self.basket.reports)


@dataclass(frozen=True)
class Pack:
    """A pack of report credits for astrologers and marriage bureaus.

    One credit pays one order of one report (see packs.py). "only" is the id
    of the one report a credit may pay for, or "" for any report.
    """
    id: str
    title: str  # such as "Astrologer Pack, 25 reports"
    name: str  # such as "Astrologer Pack"
    size: int  # how many credits it holds
    price: int  # paise
    only: str
    for_whom: str  # one line for the page /packs

    @property
    def each(self) -> str:
        """What one credit costs, such as "₹39.96", rounded to the paisa."""
        rupees, paise = divmod(round(self.price / self.size), 100)
        return f"₹{rupees:,}.{paise:02d}"


# BUSINESS_PLAN.md 3.2 and 4.1, in paise. Old packs keep the number of
# credits they were bought with (column "pack_size" in orders.py).
PACKS = (
    Pack(
        id="pack25", title="Astrologer Pack, 25 reports",
        name="Astrologer Pack", size=25, price=99900, only="",
        for_whom="For astrologers: 25 credits, each for any one report.",
    ),
    Pack(
        id="pack100", title="Astrologer Pack, 100 reports",
        name="Astrologer Pack", size=100, price=299900, only="",
        for_whom="For astrologers: 100 credits, each for any one report.",
    ),
    Pack(
        id="bureau50", title="Bureau Pack, 50 Kundli Matching reports",
        name="Bureau Pack", size=50, price=249900, only=MATCHING_ID,
        for_whom=("For marriage bureaus: 50 credits, each for one Kundli "
                  "Matching Report."),
    ),
)


# --- Finding what was clicked ----------------------------------------------

def find_product(product_id: str) -> ReportType | Bundle | AnyThree | None:
    """Takes the id on a card. Gives the report, the bundle or Any 3, or
    None."""
    if product_id == ANY_THREE_ID:
        return ANY_THREE if ANY_THREE.is_offered else None
    return bundle_module.find_product(product_id)


def find_pack(pack_id: str) -> Pack | None:
    """Takes the id of a pack, such as "pack25". Gives the pack, or None."""
    for pack in PACKS:
        if pack.id == pack_id:
            return pack
    return None


# --- Making baskets ----------------------------------------------------------

def single_basket(kind: ReportType) -> Basket:
    """Takes a report. Gives it alone at its own price."""
    return Basket(kind.id, (kind,), kind.price)


def bundle_basket() -> Basket:
    """Gives all reports at the bundle price."""
    bundle = bundle_module.BUNDLE
    return Basket(BUNDLE_ID, bundle.reports, bundle.price)


def card_basket(product_id: str) -> Basket | None:
    """Takes the id on the button of a report or of the bundle. Gives its
    basket.

    Any 3 needs the ticked reports (see any_three_basket), so it gives None,
    like an unknown id.
    """
    product = bundle_module.find_product(product_id)
    if product is None:
        return None
    if isinstance(product, Bundle):
        return bundle_basket()
    return single_basket(product)


def cheaper_basket(product: str, amount: int) -> Basket | None:
    """Takes what an unpaid order is for and its amount, in paise. Gives the
    same one at today's price if that is lower, else None."""
    basket = card_basket(product)
    if basket is None or basket.amount >= amount:
        return None
    return basket


def read_picks(picked: list[str]) -> tuple[tuple[ReportType, ...], str]:
    """Takes the ids ticked for Any 3. Gives the reports, or an error.

    The reports come in the order of the shop. The error is "" if exactly
    three different reports were ticked.
    """
    wanted = set(picked)
    kinds = tuple(kind for kind in REPORTS if kind.id in wanted)
    if len(kinds) != len(wanted):
        return (), "A ticked report is not on sale. Please tick again."
    if len(kinds) != ANY_THREE_COUNT:
        ticked = f"You ticked {len(kinds)}." if kinds else "None is ticked."
        return (), f"Please tick exactly {ANY_THREE_COUNT} reports. {ticked}"
    return kinds, ""


def any_three_basket(kinds: tuple[ReportType, ...]) -> Basket:
    """Takes three different reports (see read_picks). Gives Any 3 Reports.

    The price is ANY_THREE_PRICE, or the sum of the three if that is less, so
    the offer never costs more than buying them one by one.
    """
    if len(set(kinds)) != ANY_THREE_COUNT or len(kinds) != ANY_THREE_COUNT:
        raise ValueError(f"Any 3 needs {ANY_THREE_COUNT} different reports")
    total = sum(kind.price for kind in kinds)
    return Basket(ANY_THREE_ID, kinds, min(ANY_THREE_PRICE, total))


def second_choices(product: str, report_ids: list[str]) -> list[ReportType]:
    """Takes what an order saved. Gives the reports it can add as a second.

    Only an order for one report alone can add one, and not the same report.
    """
    if len(report_ids) != 1 or product != report_ids[0]:
        return []
    if find_report(product) is None:
        return []
    return [kind for kind in REPORTS if kind.id != product]


def with_second_basket(
    product: str, report_ids: list[str], second_id: str
) -> Basket | None:
    """Takes a single-report order and the id of the report to add.

    Gives both at today's prices, or None if that report cannot be added.
    """
    choices = second_choices(product, report_ids)
    for second in choices:
        if second.id == second_id:
            first = find_report(product)
            return Basket(
                SECOND_ID, (first, second), first.price + second.price
            )
    return None


def second_amount(amount: int) -> int:
    """Takes the amount of an order with a second report. Gives what the
    second one cost in it, in paise.

    Since 1 January 2027 both cost the same. Before, the first one had its
    price of 2026 and the second one EARLIER_SECOND_PRICE.
    """
    if amount - EARLIER_SECOND_PRICE in PRICES_OF_2026.values():
        return EARLIER_SECOND_PRICE
    return amount // 2


def before_offer(product: str, amount: int) -> int:
    """Takes what an unpaid order is for and its amount, in paise. Gives what
    the same cost before today's offer, or 0.

    0 also if the order was made at another price, and for two reports or an
    upgrade, whose lines name their own prices.
    """
    basket = card_basket(product)
    if basket is None or basket.amount != amount:
        return 0
    before = bundle_module.find_product(product).price_before
    return before if before > amount else 0


def full_price_of(product: str) -> int:
    """Takes what an order is for. Gives its price without an offer, in paise,
    or 0 if it is not one report or the bundle."""
    found = bundle_module.find_product(product)
    return found.full_price if found is not None else 0


def without_second_basket(
    product: str, report_ids: list[str]
) -> Basket | None:
    """Takes an order with a second report. Gives the first report alone, at
    today's price, or None if the order has no second report.
    """
    if product != SECOND_ID or len(report_ids) != 2:
        return None
    first = find_report(report_ids[0])
    if first is None:
        return None
    return single_basket(first)


def upgrade_offer(already_paid: int, owned_ids: set[str]) -> Upgrade | None:
    """Takes what was paid for an order and the reports it bought (see
    OrderStore.paid_for_order).

    Gives the reports of the bundle that are still missing, for its price
    minus what was paid, or None. It is not offered if nothing is missing, if
    the price would be 0 or less, or if the missing reports cost no more one
    by one.
    """
    bundle = bundle_module.BUNDLE
    if owned_ids - {kind.id for kind in bundle.reports}:
        # Part of the money was for a report outside the bundle, so it cannot
        # be taken off its price.
        return None
    missing = tuple(
        kind for kind in bundle.reports if kind.id not in owned_ids
    )
    price = bundle.price - already_paid
    if not missing or price <= 0:
        return None
    basket = Basket(UPGRADE_ID, missing, price)
    if basket.saving <= 0:
        return None
    return Upgrade(basket, already_paid, bundle.price)


def pack_basket(pack_id: str) -> Basket | None:
    """Takes the id of a pack. Gives its basket, or None if it is unknown.

    The basket holds no reports: the credits pay for them later, one order
    of one report each (see packs.py).
    """
    pack = find_pack(pack_id)
    if pack is None:
        return None
    return Basket(pack.id, (), pack.price)


def credit_basket(kind: ReportType) -> Basket:
    """Takes the report of an order that a pack credit pays. Gives its basket.

    The amount is 0, because the money was paid once, for the pack.
    """
    return Basket(kind.id, (kind,), 0)


# --- Reading a saved order back ----------------------------------------------

def product_as_sold(
    product_id: str, report_ids: list[str], price: int
) -> ReportType | Bundle | Pack | None:
    """Takes what an order saved: the product id, its reports and its price.

    Gives what it was sold as: a report, a Bundle with the reports of the
    order and their sum today (one_by_one), a Pack, or None. A bundle bought
    earlier keeps its own name and prices (see bundle.py).
    """
    pack = find_pack(product_id)
    if pack is not None:
        return pack
    if product_id not in (ANY_THREE_ID, SECOND_ID, UPGRADE_ID):
        return bundle_as_sold(product_id, report_ids, price)
    kinds = []
    for report_id in report_ids:
        kind = find_report(report_id)
        if kind is not None:
            kinds.append(kind)
    kinds = tuple(kinds)
    if product_id == ANY_THREE_ID:
        title = "Any 3 Reports"
        details = ("The three reports you ticked, for the same birth details, "
                   "behind one private link. Each one is the complete report "
                   "that is also sold alone.")
    elif product_id == SECOND_ID:
        title = "2 Reports"
        details = ("Two reports for the same birth details, behind one "
                   "private link. Each one is the complete report that is "
                   "also sold alone.")
    else:
        # Without a number: an upgrade bought before a report was added to the
        # bundle has fewer.
        title = "Upgrade to all reports"
        details = (f"The other {len(kinds)} reports, which the order this "
                   "upgrade comes from does not have, behind one private "
                   "link. Together with that order, they make all reports.")
    return Bundle(
        id=product_id, icon="bundle", title=title, promise=details,
        details=details, full_price=price, reports=kinds, sold=True,
    )
