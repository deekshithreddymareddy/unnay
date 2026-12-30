"""The sample reports: every report for one made-up person.

They always use the built-in text, so showing a sample never costs anything.
The birth was picked from random ones so that the samples show different kinds
of results: strong and quiet months, a clear answer and some yogas. The person
is as old as most buyers of the marriage reports. With the partner, Bhakoot
has 0 points that an old rule sets aside, and Mars counts in one of the two
charts, so the matching sample explains both. Everything in the samples is
calculated in the same way as for a buyer.
"""

import threading
from datetime import datetime

from vama import Chart, calculate_chart
from vama.reports.base import Report, ReportType, create_report
from vama.writer import SampleWriter

from .file_cache import day_in_india

SAMPLE_PLACE = "Lucknow, Uttar Pradesh, India"
PARTNER_PLACE = "Pune, Maharashtra, India"
SAMPLE_PERSON = "a made-up person born in Lucknow in April 2000"
# What the sample pages say about the made-up answers of some reports.
SAMPLE_DETAILS = {
    "partner": "The partner is made up too, born in Pune in June 1998.",
    "occasion": "The dates are for the launch of a business in Lucknow.",
    "numbers": "The name Asha Verma and both numbers are made up.",
}
# What the sample page says of the length of a buyer's own report, after the
# pages of the sample. Most reports differ from their sample by a few pages.
# The Kundli Yogas Report grows by about two pages with each yoga, and the
# made-up person has more of them than most people: 80 random charts gave 49
# to 68 pages, 69 of them 55 to 63, and the sample has 65 (30 December 2026).
LENGTH_NOTE = "yours may differ by a few."
LENGTH_NOTES = {
    "yogas": "yours follows the number of yogas in your chart, and most "
             "charts give 55 to 63 pages.",
}

# The samples of one day, so that a page does not write them again each time.
_lock = threading.Lock()
_samples: dict = {"day": None, "reports": {}}


def sample_chart() -> Chart:
    """Gives the birth chart of the made-up person."""
    return calculate_chart(
        datetime(2000, 4, 20, 15, 35), 26.8467, 80.9462, tz="Asia/Kolkata"
    )


def sample_partner() -> Chart:
    """Gives the birth chart of the made-up partner."""
    return calculate_chart(
        datetime(1998, 6, 15, 10, 55), 18.5196, 73.8554, tz="Asia/Kolkata"
    )


def sample_details(need: str) -> dict | None:
    """Takes what a report needs. Gives made-up answers, or None."""
    if need == "partner":
        return {"chart": sample_partner(), "buyer_is": "bride"}
    if need == "occasion":
        return {
            "activity": "business", "latitude": 26.8467,
            "longitude": 80.9462, "zone": "Asia/Kolkata",
            "place": SAMPLE_PLACE,
        }
    if need == "numbers":
        return {
            "name": "Asha Verma", "phone": {"total": 43, "last": "16"},
            "house": "12-4",
        }
    return None


def sample_report_for(kind: ReportType, now: datetime) -> Report:
    """Takes a report type and the time. Gives that report as a sample.

    The answer is kept for the day in India, like the PDFs of the samples, so
    it must not be changed.
    """
    day = day_in_india(now)
    with _lock:
        if _samples["day"] != day:
            _samples["day"] = day
            _samples["reports"] = {}
        if kind.id not in _samples["reports"]:
            _samples["reports"][kind.id] = create_report(
                kind, sample_chart(), now, SampleWriter(),
                sample_details(kind.needs),
            )
        return _samples["reports"][kind.id]
