"""The list of paid reports.

To add a report:
1. Write one new file in this folder. It needs a function that calculates the
   facts, a function that builds the text, and a REPORT at the end.
2. Add that REPORT to the list below.

The cards, the order page, the payment, the sample page and the printed layout
then work by themselves. Do not remove a report that has been sold, because
its buyers still open their links.

REPORTS are the thirteen of the bundle, and SEPARATE_REPORTS the others. There
are none of those today.

The order below is the order of the shop: what people buy most stands first
(see "The reports in the order people buy them" in DECISIONS.md).
"""

from . import (
    business, career, harmony, karmic, love, milan, muhurta, numerology,
    places, spouse, wealth, year, yogas,
)
from .base import ReportType

REPORTS: tuple[ReportType, ...] = (
    career.REPORT,
    spouse.REPORT,
    milan.REPORT,
    wealth.REPORT,
    year.REPORT,
    harmony.REPORT,
    love.REPORT,
    business.REPORT,
    karmic.REPORT,
    numerology.REPORT,
    yogas.REPORT,
    places.REPORT,
    muhurta.REPORT,
)
# Reports with a card of their own that are sold one by one only: not in the
# bundle, in Any 3 Reports or as the second report at checkout. The Year Ahead
# Report was one until 1 January 2027.
SEPARATE_REPORTS: tuple[ReportType, ...] = ()
EVERY_REPORT: tuple[ReportType, ...] = REPORTS + SEPARATE_REPORTS


def find_report(report_id: str) -> ReportType | None:
    """Takes an id such as "career". Gives that report, or None."""
    for report in EVERY_REPORT:
        if report.id == report_id:
            return report
    return None
