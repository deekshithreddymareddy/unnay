"""Facts about the site in the form that search engines read (JSON-LD).

Only things that are also on the page are listed. A report has a rating here
only once its page shows one, from reviews by its buyers (reviews.py).
"""

from vama.brand import SITE_NAME
from vama.reports.base import ReportType

from .reviews import MOST_STARS, Rating

CONTEXT = "https://schema.org"
BRAND = SITE_NAME


def site_data(address: str) -> dict:
    """Takes the public address. Gives the facts about the whole site."""
    return {
        "@context": CONTEXT,
        "@type": "WebSite",
        "name": BRAND,
        "url": f"{address}/",
        "inLanguage": "en-IN",
        "description": "Free Vedic birth chart (kundli) and personal "
                       "astrology reports in plain English.",
        "publisher": {
            "@type": "Organization", "name": BRAND, "url": f"{address}/",
            "logo": f"{address}/static/icon.svg",
        },
    }


def free_tool_data(address: str) -> dict:
    """Takes the public address. Gives the facts about the free kundli."""
    return {
        "@context": CONTEXT,
        "@type": "WebApplication",
        "name": "Free kundli",
        "url": f"{address}/",
        "applicationCategory": "LifestyleApplication",
        "operatingSystem": "Any",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"},
    }


def faq_data(questions: list[dict]) -> dict:
    """Takes the list from faq.py. Gives it in the search engines' form."""
    entries = []
    for item in questions:
        entries.append({
            "@type": "Question",
            "name": item["question"],
            "acceptedAnswer": {"@type": "Answer", "text": item["answer"]},
        })
    return {"@context": CONTEXT, "@type": "FAQPage", "mainEntity": entries}


def product_data(
    kind: ReportType, page_url: str, picture_url: str, really_sold: bool,
    rating: Rating = Rating(),
) -> dict:
    """Takes a paid report, its page, picture and rating. Gives the product
    facts.

    really_sold is False while nothing is on sale or payments are only a
    test. Then the reviews are only tries, so there is no rating here.
    """
    availability = "OutOfStock"
    if really_sold:
        availability = "InStock"
    data = {
        "@context": CONTEXT,
        "@type": "Product",
        "name": kind.title,
        "description": kind.details,
        "image": picture_url,
        "url": page_url,
        "brand": {"@type": "Brand", "name": BRAND},
        "category": "Astrology report",
        "offers": {
            "@type": "Offer",
            "price": str(kind.price // 100),
            "priceCurrency": "INR",
            "availability": f"{CONTEXT}/{availability}",
            "url": page_url,
        },
    }
    if really_sold and rating.average:
        data["aggregateRating"] = {
            "@type": "AggregateRating", "ratingValue": rating.average,
            "reviewCount": rating.count, "bestRating": MOST_STARS,
            "worstRating": 1,
        }
    return data
