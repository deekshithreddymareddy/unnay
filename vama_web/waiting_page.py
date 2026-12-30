"""The free page /chaturmas: when weddings and new beginnings wait.

It lists all waiting times from today until the end of the year that most
visitors look for: Chaturmas, Pitru Paksha, Holashtak, Kharmas, an extra
month, Jupiter or Venus hidden by the Sun, and Jupiter in Leo. The times come
from vama/waiting_times.py. Next to them stands how many good wedding dates
each month has (year_dates.py), so the page answers the real question, which
is when one can marry. All times can be taken along as a calendar file.
"""

from dataclasses import dataclass
from datetime import date, datetime
from functools import lru_cache

from flask import Flask, render_template, request, url_for

from vama.constants import RASHIS
from vama.kharmas import kharmas_between
from vama.muhurta import Place
from vama.reports import find_report
from vama.waiting_times import (
    chaturmas, extra_months, hidden_times, holashtak, leo_times,
    next_extra_month, pitru_paksha,
)
from vama.wedding_year import WEDDING

from .fast_pages import calendar_answer, last_year
from .free_tools import listing
from .kharmas_words import INDIA
from .muhurat_pages import MUHURTA_ID
from .places import PlaceIndex
from .star_ids import whatsapp_link
from .star_tools import CITIES, FIRST_CITY, city_places, first_year
from .year_dates import months_of

TITLE = "When weddings wait"


@dataclass(frozen=True)
class Kind:
    """One kind of waiting time: its place on the page, its name, what waits
    in a few words, what it is, and where the rule comes from."""

    anchor: str
    name: str
    short: str
    about: str
    rule: str


KINDS = {
    kind.anchor: kind for kind in (
        Kind(
            "chaturmas", "Chaturmas",
            "No weddings in the North and West",
            "The four months from Devshayani Ekadashi to Devutthana "
            "Ekadashi. Vishnu is said to sleep then, and weddings begin "
            "again when he wakes.",
            "Our wedding dates leave these months out. That is a custom, and "
            "for most of the time the Sun is also in signs that Muhurta "
            "Chintamani 6.13 does not list. In Andhra Pradesh, Telangana and "
            "Karnataka the month of Shravana is a popular time for weddings "
            "all the same.",
        ),
        Kind(
            "pitru-paksha", "Pitru Paksha",
            "No weddings, no large purchases",
            "The dark half of the month before Navratri belongs to the "
            "ancestors. Families offer food and water for them and begin "
            "nothing new.",
            "It always lies inside Chaturmas. That new purchases wait too is "
            "a custom.",
        ),
        Kind(
            "holashtak", "Holashtak",
            "No new beginnings in parts of the North",
            "The days from the eighth tithi before Holi to Holika Dahan.",
            "This is a custom of Punjab and the North. We found no verse for "
            "it in our two old books, and the South does not keep it.",
        ),
        Kind(
            "kharmas", "Kharmas",
            "No weddings, and many wait with a home or a shop",
            "The Sun is in Dhanu or Meena, twice a year for about a month.",
            "For weddings the old book leaves out the same two signs. For "
            "the rest it is a custom.",
        ),
        Kind(
            "adhik-maas", "Adhik maas",
            "No weddings, but a good time for prayer",
            "An extra lunar month, in which the Sun enters no new sign. It "
            "comes about every 33 months and keeps the lunar year in step "
            "with the seasons.",
            "Muhurta Chintamani 1.34 closes it for weddings and other large "
            "beginnings.",
        ),
        Kind(
            "venus-hidden", "Venus hidden (Shukra asta)",
            "No weddings",
            "Venus is so close to the Sun that nobody can see it. It stands "
            "for marriage, so weddings wait until it is back.",
            "Muhurta Chintamani 1.46-47 and 5.26. We keep three days before "
            "and after free as well.",
        ),
        Kind(
            "jupiter-hidden", "Jupiter hidden (Guru asta)",
            "No weddings",
            "Jupiter is too close to the Sun to be seen, once a year for "
            "about a month.",
            "The same verses name Jupiter and Venus together.",
        ),
        Kind(
            "jupiter-in-leo", "Jupiter in Leo (Simhastha Guru)",
            "Many families wait, above all near the Godavari",
            "Jupiter comes to Leo about every twelve years. The first part "
            "of Leo counts most.",
            "Muhurta Chintamani 1.49-51. Almanacs differ on it, so our "
            "wedding dates stay in the list and carry a mark.",
        ),
    )
}


# --- The rows ----------------------------------------------------------------

def day_text(day: date) -> str:
    """Takes a date. Gives "14 July 2027"."""
    return f"{day.day} {day:%B %Y}"


def row_of(anchor: str, first: date, last: date, name: str = "") -> dict:
    """Takes a kind and its first and last day. Gives the texts of its row."""
    kind = KINDS[anchor]
    return {
        "anchor": anchor, "name": name or kind.name, "day": first,
        "last": last, "iso": first.isoformat(),
        "dates": f"{day_text(first)} to {day_text(last)}",
        "lines": [f"Until {day_text(last)}.", f"{kind.short}."],
        "short": kind.short,
    }


@lru_cache(maxsize=60)
def waiting_rows(place: Place, today: date, end: date) -> tuple[dict, ...]:
    """Takes a city, today and the last day. Gives every waiting time that
    runs today or begins until then, in order."""
    rows = []
    for year in range(today.year, end.year + 1):
        for anchor, find in (("chaturmas", chaturmas),
                             ("pitru-paksha", pitru_paksha),
                             ("holashtak", holashtak)):
            days = find(place, year)
            rows.append(row_of(anchor, days.first, days.last))
    begins = datetime(today.year, today.month, today.day, tzinfo=INDIA)
    ends = datetime(end.year, end.month, end.day, 23, 59, tzinfo=INDIA)
    spans = [("adhik-maas", span, "")
             for span in extra_months(place, today, end)]
    for span in kharmas_between(begins, ends):
        name = f"{RASHIS[span.sign_index]} Kharmas"
        spans.append(("kharmas", span, name))
    for planet, anchor in (("Venus", "venus-hidden"),
                           ("Jupiter", "jupiter-hidden")):
        for span in hidden_times(planet, begins, ends):
            spans.append((anchor, span, ""))
    for span in leo_times(begins, ends):
        spans.append(("jupiter-in-leo", span, ""))
    for anchor, span, name in spans:
        rows.append(row_of(
            anchor, span.start.astimezone(INDIA).date(),
            span.end.astimezone(INDIA).date(), name,
        ))
    kept = [row for row in rows if row["last"] >= today and row["day"] <= end]
    return tuple(sorted(kept, key=lambda row: (row["day"], row["last"])))


@lru_cache(maxsize=60)
def four_and_extra(place: Place, year: int, today: date) -> tuple:
    """Takes a city, a year and today. Gives the Chaturmas of the year and
    the extra month that runs today or comes next. Both take a search over
    months, so they are kept for the day."""
    return chaturmas(place, year), next_extra_month(place, today)


def month_rows(place: Place, year: int, today: date) -> list[dict]:
    """Takes a city, a year and today. Gives for each month that is not over
    how many wedding dates it has, or why it has none."""
    rows = []
    for number, month in enumerate(months_of(WEDDING, place, year), 1):
        if (year, number) < (today.year, today.month):
            continue
        rows.append({
            "name": month["name"], "count": len(month["rows"]),
            "marked": sum(bool(row["note"]) for row in month["rows"]),
            "why": ", and ".join(month["why"]),
        })
    return rows


# --- The page ----------------------------------------------------------------

def add_waiting_page(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the list of places. Adds the page and its calendar
    file."""
    cities = city_places(places)
    report = find_report(MUHURTA_ID)
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("chaturmas")]
    )

    def wanted() -> tuple[str, date, tuple[dict, ...]]:
        """Gives the city of the address, today and the rows for them."""
        city = request.args.get("city", "")
        if city not in CITIES:
            city = FIRST_CITY
        today = app.config["NOW"]().astimezone(INDIA).date()
        end = date(max(last_year(today), first_year(today)), 12, 31)
        return city, today, waiting_rows(cities[city], today, end)

    @app.get("/chaturmas", endpoint="chaturmas")
    def waiting():
        """Gives the page for the wanted city."""
        city, today, rows = wanted()
        year = first_year(today)
        listed = listing(
            app, f"Chaturmas, Pitru Paksha and Holashtak {year}", "chaturmas"
        )
        four, extra = four_and_extra(cities[city], year, today)
        message = (
            f"Chaturmas {year}: {day_text(four.first)} to "
            f"{day_text(four.last)}. All times in which weddings wait: "
            f"{listed['public_url']}"
        )
        return render_template(
            "waiting_times.html", rows=rows, year=year, city=city,
            city_name=CITIES[city], cities=CITIES, kinds=KINDS.values(),
            now=[row for row in rows if row["day"] <= today],
            four=f"{day_text(four.first)} to {day_text(four.last)}",
            months=month_rows(cities[city], year, today), report=report,
            extra=day_text(extra.start.astimezone(INDIA).date()),
            whatsapp=whatsapp_link(message), **listed,
        )

    @app.get("/chaturmas.ics")
    def chaturmas_file():
        """Gives the waiting times as a calendar."""
        city, _, rows = wanted()
        return calendar_answer(
            TITLE, "waiting", city, rows, app.config["NOW"]()
        )
