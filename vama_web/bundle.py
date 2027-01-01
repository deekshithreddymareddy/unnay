"""The bundle: all reports in one order, for one payment.

Each report has its own price in its ReportType. How much the bundle saves is
calculated from those prices and the bundle price, so a page can never name a
wrong number.
"""

from dataclasses import dataclass

from vama.price_offers import (
    ALL_REPORTS, PriceOffer, percent_off, price_before_today, price_today,
)
from vama.reports import REPORTS, find_report
from vama.reports.base import ReportType

BUNDLE_ID = ALL_REPORTS
# The normal price of "All 13 Reports", in paise. An offer can lower it for
# some days (vama/price_offers.py). See "One price for every report" in
# DECISIONS.md.
BUNDLE_PRICE = 199900

# Until 9 December 2026 every report cost ₹99 and the bundle ₹299, first with
# five reports and later with twelve. No other bundle price was ever used. An
# order keeps the amount it was made with, so a bundle order of ₹299 shows the
# name and the single prices of that time, and never today's.
EARLIER_SINGLE_PRICE = 9900
EARLIER_BUNDLE_PRICE = 29900


@dataclass(frozen=True)
class Bundle:
    """Several reports sold together.

    The first fields have the same names as in ReportType, so a page can show
    a bundle and a single report in the same way.
    """
    id: str
    icon: str  # the name of an icon in _zodiac.svg
    title: str
    promise: str  # one line for the card
    details: str  # one or two sentences for the order page
    full_price: int  # paise
    reports: tuple[ReportType, ...]
    needs: str = ""  # its reports say themselves what they need
    subtitle: str = ""
    # What each report cost alone when this bundle was sold, in the order of
    # reports and in paise. Empty for today's bundle: it uses today's prices.
    single_prices: tuple[int, ...] = ()
    # True for what an order already holds. Its price no longer changes.
    sold: bool = False

    @property
    def price(self) -> int:
        """What it costs today, or what the order was made with, in paise."""
        if self.sold:
            return self.full_price
        return price_today(self.id, self.full_price)

    @property
    def price_before(self) -> int:
        """Its lowest price in the 30 days before today's offer, in paise, or
        0 if there is no offer today."""
        if self.sold:
            return 0
        return price_before_today(self.id, self.full_price)

    @property
    def count(self) -> int:
        """How many reports are in it."""
        return len(self.reports)

    @property
    def one_by_one(self) -> int:
        """What the same reports cost if they are bought alone, in paise."""
        if self.single_prices:
            return sum(self.single_prices)
        total = 0
        for report in self.reports:
            total += report.price
        return total

    @property
    def saving(self) -> int:
        """How much less the bundle costs than that, in paise."""
        return max(0, self.one_by_one - self.price)

    @property
    def for_each(self) -> int:
        """What one report comes to, in paise and to the nearest rupee."""
        return round(self.price / self.count / 100) * 100


def make_bundle(
    reports: tuple[ReportType, ...], price: int, earlier: bool = False,
    sold: bool = True,
) -> Bundle:
    """Takes the reports of a bundle and its price in paise. Gives the bundle.

    The title and the texts name the number of reports in it. earlier is True
    for a bundle sold before 9 December 2026: it keeps the name and the single
    prices of that time. sold is False only for the bundle that is on sale.
    """
    count = len(reports)
    title = f"All {count} Reports"
    single_prices = ()
    if earlier:
        title = f"All {count} reports"
        single_prices = (EARLIER_SINGLE_PRICE,) * count
    return Bundle(
        id=BUNDLE_ID,
        icon="bundle",
        title=title,
        promise=f"{count} reports for this chart, with one payment and one "
                "link.",
        details=f"All {count} reports for the same birth details, behind "
                "one private link. Each one is the complete report that is "
                "also sold alone.",
        full_price=price,
        reports=reports,
        single_prices=single_prices,
        sold=sold,
    )


BUNDLE = make_bundle(REPORTS, BUNDLE_PRICE, sold=False)


def find_product(product_id: str) -> ReportType | Bundle | None:
    """Takes the id of a report or of the bundle. Gives it, or None."""
    if product_id == BUNDLE_ID:
        return BUNDLE
    return find_report(product_id)


def product_as_sold(
    product_id: str, report_ids: list[str], price: int
) -> ReportType | Bundle | None:
    """Takes what an order saved: the product id, its reports and its price.

    Gives the product as it was sold, or None. A bundle bought before a
    report was added, or at an earlier price, keeps its own name, number of
    reports and prices, so its page never names reports or a saving that it
    does not have.
    """
    if product_id != BUNDLE_ID:
        return find_report(product_id)
    reports = []
    for report_id in report_ids:
        kind = find_report(report_id)
        if kind is not None:
            reports.append(kind)
    # The order of the cards may have changed since the order was made.
    same_reports = set(reports) == set(BUNDLE.reports)
    if same_reports and price == BUNDLE.price:
        return BUNDLE
    earlier = price == EARLIER_BUNDLE_PRICE
    return make_bundle(tuple(reports), price, earlier)


def reports_in(product: ReportType | Bundle) -> tuple[ReportType, ...]:
    """Takes something on sale. Gives the reports the buyer gets."""
    if isinstance(product, Bundle):
        return product.reports
    return (product,)


def rupees_text(paise: int) -> str:
    """Takes an amount in paise. Gives it as people read it: "₹2,588"."""
    return f"₹{paise // 100:,}"


def single_prices_text(reports: tuple[ReportType, ...]) -> str:
    """Takes the reports. Gives their different prices: "₹299, ₹399 or ₹499".

    If all reports cost the same, it is one price, such as "₹499".
    """
    prices = sorted({report.price for report in reports})
    texts = [rupees_text(price) for price in prices]
    if len(texts) == 1:
        return texts[0]
    return f"{', '.join(texts[:-1])} or {texts[-1]}"


def least_percent_off(offer: PriceOffer) -> int:
    """Takes an offer. Gives the percent that every product of the shop is at
    least cheaper in it, for "at least 50% off"."""
    found = [percent_off(BUNDLE_ID, BUNDLE.full_price, offer)]
    for kind in BUNDLE.reports:
        found.append(percent_off(kind.id, kind.full_price, offer))
    return min(found)
