"""Price offers with a last day: what every report costs today.

The normal prices stand in vama/reports/base.py (REPORT_PRICE) and in
vama_web/bundle.py (BUNDLE_PRICE). An offer in OFFERS lowers them from its
first to its last day, by the calendar in India. Everybody gets it, without a
code. When it is over, the normal prices come back by themselves: on the
pages, in new orders and in what the payment company is asked for. An order
keeps the price it was made with.

To plan an offer, add one to OFFERS and run tests/test_price_offers.py. Two
rules stand behind it:

- The E-Commerce Rules, 2020, as changed from 1 January 2027 (rule 4(13)):
  whoever announces a lower price also shows the "prior price", the lowest one
  of the 30 days before. price_before works it out. So the same offer again a
  week later is no offer any more, because the prior price is then the offer
  price itself. The tests refuse such an offer.
- After the last day the price really goes up (Consumer Protection Act, 2019:
  no misleading advertisement). Offers that follow each other without a break
  would make the normal price one that nobody ever pays.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")
# The product id of all reports together, as in vama_web/bundle.py.
ALL_REPORTS = "bundle"
# How many days back the prior price of an offer looks.
LOOK_BACK_DAYS = 30
# A browser may keep a public page for five minutes (cache_headers.py). So the
# prices change ten minutes after midnight, and nobody reads the lower price
# on such a page and then finds the higher one on the order.
AFTER_MIDNIGHT = timedelta(minutes=10)

# What the site asked until the end of 2026, in paise. Only the prior price of
# an offer uses them.
NORMAL_PRICES_SINCE = date(2027, 1, 1)
PRICES_OF_2026 = {
    "career": 69900, "wealth": 69900, "milan": 59900,
    "spouse": 49900, "year": 49900, "places": 49900, "harmony": 49900,
    "yogas": 39900, "numerology": 39900, "business": 39900,
    "love": 29900, "muhurta": 29900, "karmic": 29900,
    ALL_REPORTS: 199900,
}


def day_text(day: date) -> str:
    """Takes a day. Gives it as people read it: "15 January"."""
    return f"{day.day} {day:%B}"


@dataclass(frozen=True)
class PriceOffer:
    """Lower prices for everybody, for some days."""
    name: str  # such as "New Year offer"
    first_day: date
    last_day: date  # the last day with the lower prices
    report_price: int  # paise, for each report
    bundle_price: int  # paise, for all reports together

    def price_of(self, product_id: str) -> int:
        """Takes the id of a report or ALL_REPORTS. Gives its offer price."""
        if product_id == ALL_REPORTS:
            return self.bundle_price
        return self.report_price

    @property
    def until(self) -> str:
        """The last day, as people read it: "15 January"."""
        return day_text(self.last_day)

    @property
    def over_on(self) -> str:
        """The first day with the normal prices again: "16 January"."""
        return day_text(self.last_day + timedelta(days=1))


# Set by the owner on 1 January 2027: half price for the New Year.
OFFERS = (
    PriceOffer(
        name="New Year offer",
        first_day=date(2027, 1, 1),
        last_day=date(2027, 1, 15),
        report_price=9900,
        bundle_price=99900,
    ),
)


def today() -> date:
    """Gives the day whose prices count now, by the calendar in India."""
    return (datetime.now(INDIA) - AFTER_MIDNIGHT).date()


def offer_on(day: date) -> PriceOffer | None:
    """Takes a day. Gives the offer of that day, or None."""
    for offer in OFFERS:
        if offer.first_day <= day <= offer.last_day:
            return offer
    return None


def offer_today() -> PriceOffer | None:
    """Gives the offer that runs today, or None."""
    return offer_on(today())


def price_on(product_id: str, normal: int, day: date) -> int:
    """Takes a report id or ALL_REPORTS, its normal price in paise and a day.
    Gives its price on that day, in paise."""
    if day < NORMAL_PRICES_SINCE:
        return PRICES_OF_2026.get(product_id, normal)
    offer = offer_on(day)
    if offer is None:
        return normal
    return min(normal, offer.price_of(product_id))


def price_today(product_id: str, normal: int) -> int:
    """As price_on, for today."""
    return price_on(product_id, normal, today())


def price_before(
    product_id: str, normal: int, offer: PriceOffer | None
) -> int:
    """Takes a product, its normal price and an offer. Gives the lowest price
    of the 30 days before the offer in paise, or 0 without an offer."""
    if offer is None:
        return 0
    prices = []
    for days in range(1, LOOK_BACK_DAYS + 1):
        day = offer.first_day - timedelta(days=days)
        prices.append(price_on(product_id, normal, day))
    return min(prices)


def price_before_today(product_id: str, normal: int) -> int:
    """As price_before, for the offer that runs today. 0 if there is none."""
    return price_before(product_id, normal, offer_today())


def percent_off(product_id: str, normal: int, offer: PriceOffer) -> int:
    """Takes a product, its normal price and an offer. Gives how many percent
    it saves, rounded down: against the price before it and against the one
    after it, whichever is less."""
    compared = min(price_before(product_id, normal, offer), normal)
    return (compared - offer.price_of(product_id)) * 100 // compared
