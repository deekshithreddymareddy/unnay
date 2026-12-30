"""Free pages that need only a birth star, never a birth date or a name:

- /star-match: the 36 gunas and the ten poruthams of two birth stars;
- /compare-matches: one person with up to five proposals, side by side;
- /wedding-dates: the wedding dates of a year in one city, and the dates that
  suit the birth stars of both people.

A birth star with its pada decides the Moon sign too, and the 36 points use
nothing else. So the score of two stars is the same as the score of two full
birth details (vama/matching.py). Millions of people share a star and pada,
so an address such as /star-match?groom=rohini-2&bride=hasta-1 tells nobody
who the two are. That is why these forms use GET: the result can be sent to
the family, and nothing is saved.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.matching import (
    BRIDE, GROOM, MOST_POINTS, USUAL_MARK, Match, MoonPlace, match_moons,
    poruthams_for,
)
from vama.muhurta import Place as WeddingPlace
from vama.reports import find_report
from vama.reports.milan import (
    CONSENT, SUMMARY_SENTENCE, mark_sentence, match_moon_text, number_text,
    total_line, total_meaning, zero_sentence,
)
from vama.wedding_year import WEDDING, person_of_moon, wedding_days_among

from .free_tools import listing
from .guna_score import MILAN_ID, first_sentence, koota_rows
from .info_pages import site_address
from .leo_words import leo_year
from .places import PlaceIndex
from .star_ids import moons_by_id, star_choices, star_id, whatsapp_link
from .year_dates import months_of, open_wedding_dates, wedding_row

MUHURTA_ID = "muhurta"
MOST_PROPOSALS = 5
# How far ahead the dates for two people are searched.
DAYS_AHEAD = 365
# The page for two birth stars shows so many dates. All of them are in the
# Muhurat Report.
DATES_FOR_TWO = 2
# From this many days before a new year, its dates are shown first.
NEXT_YEAR_DAYS = 60
# The first year that had pages. A link to a year that is over leads on.
FIRST_PAGE_YEAR = 2026
NO_STAR = "Choose a birth star and pada."

# The cities with a page of wedding dates, as they stand in the address. The
# names are looked up in the bundled list of places (GeoNames).
CITIES = {
    "delhi": "Delhi", "mumbai": "Mumbai", "hyderabad": "Hyderabad",
    "bengaluru": "Bengaluru", "chennai": "Chennai", "kolkata": "Kolkata",
    "pune": "Pune", "ahmedabad": "Ahmedabad", "jaipur": "Jaipur",
    "lucknow": "Lucknow", "visakhapatnam": "Visakhapatnam",
    "vijayawada": "Vijayawada", "nagpur": "Nagpur", "indore": "Indore",
    "bhopal": "Bhopal", "patna": "Patna", "surat": "Surat",
    "chandigarh": "Chandigarh", "kochi": "Kochi", "coimbatore": "Coimbatore",
}
FIRST_CITY = "delhi"


# --- Reading the address ------------------------------------------------------

def read_star(name: str) -> tuple[MoonPlace | None, str]:
    """Takes the name of a field in the address. Gives the Moon and an error.

    An empty or unknown value gives None and the error to show.
    """
    moon = moons_by_id().get(request.args.get(name, ""))
    if moon is None:
        return None, NO_STAR
    return moon, ""


# --- Two stars ---------------------------------------------------------------

def match_facts(groom: MoonPlace, bride: MoonPlace) -> dict:
    """Takes the two Moons. Gives what the result page shows.

    The points and sentences are those of the free Guna Milan score and of
    the Kundli Matching report.
    """
    match = match_moons(bride, groom)
    facts = {"match": match}
    rules = []
    for rule in match.set_aside:
        rules.append(f"{rule.condition} ({rule.source})")
    checks = poruthams_for(bride, groom, BRIDE)
    return {
        "total": number_text(match.total),
        "most": MOST_POINTS,
        "reading": first_sentence(total_meaning(match.total)),
        "line": total_line(facts),
        "summary": SUMMARY_SENTENCE,
        "consent": CONSENT,
        "rows": koota_rows(match, False),
        "zeros": zero_sentence(facts),
        "rules": rules,
        "mark": mark_sentence(match.total),
        "groom": match_moon_text(groom),
        "bride": match_moon_text(bride),
        "poruthams": checks,
        "porutham_count": sum(1 for check in checks if check.matches),
        "pair": f"{groom.star_name} and {bride.star_name}",
    }


def match_path(groom: MoonPlace, bride: MoonPlace) -> str:
    """Takes the two Moons. Gives the address of their result."""
    return url_for("star_match", groom=star_id(groom), bride=star_id(bride))


def match_message(total: str, link: str) -> str:
    """Takes the total and the full link. Gives the text for WhatsApp."""
    return (
        f"Guna Milan: {total} of {MOST_POINTS}. All eight kootas and the ten "
        f"poruthams are here: {link}"
    )


# --- Several proposals -------------------------------------------------------

@dataclass(frozen=True)
class Proposal:
    """One proposal in the comparison."""

    number: int  # as it stands in the form, from 1
    moon: MoonPlace
    match: Match
    groom: MoonPlace
    bride: MoonPlace

    @property
    def zeros(self) -> str:
        """What the two heaviest kootas say, in a few words."""
        words = []
        for koota_id in ("nadi", "bhakoot"):
            koota = self.match.find(koota_id)
            if koota.points > 0:
                continue
            if self.match.rule_for(koota_id):
                words.append(f"{koota.name} 0, set aside by an old rule")
            else:
                words.append(f"{koota.name} 0")
        if not words:
            return "Nadi and Bhakoot have full points"
        return "; ".join(words)


def compare(own: MoonPlace, side: str, others: list[tuple[int, MoonPlace]]
            ) -> list[Proposal]:
    """Takes one Moon, its side and the numbered proposals. Gives them with
    their scores, the most points first and otherwise in the given order.
    """
    found = []
    for number, moon in others:
        groom, bride = (own, moon) if side == GROOM else (moon, own)
        found.append(Proposal(
            number, moon, match_moons(bride, groom), groom, bride
        ))
    found.sort(key=lambda item: (-item.match.total, item.number))
    return found


# --- Wedding dates -----------------------------------------------------------

def first_year(today: date) -> int:
    """Takes today. Gives the year whose dates most visitors look for."""
    return (today + timedelta(days=NEXT_YEAR_DAYS)).year


def is_over(year: int, today: date) -> bool:
    """Takes a year and today. True if the site had pages for that year and
    it is over, so that a link sent last year still leads somewhere."""
    return FIRST_PAGE_YEAR <= year < today.year


def city_places(places: PlaceIndex) -> dict[str, WeddingPlace]:
    """Takes the list of places. Gives the place of each city in CITIES."""
    found = {}
    for city, name in CITIES.items():
        for place in places.exact_matches(name):
            if place.region.endswith("India"):
                found[city] = WeddingPlace(
                    place.latitude, place.longitude, place.tz, name
                )
                break
        else:
            raise LookupError(f"{name} is not in the list of places")
    return found


# --- Pages -------------------------------------------------------------------

def add_star_tools(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the pages of this file."""
    milan = find_report(MILAN_ID)
    muhurta = find_report(MUHURTA_ID)
    cities = city_places(places)
    app.extensions["city_places"] = cities

    def today() -> date:
        """Gives the date in India."""
        zone = ZoneInfo("Asia/Kolkata")
        return app.config["NOW"]().astimezone(zone).date()

    def star_paths() -> list[str]:
        """Gives the public addresses for the sitemap."""
        paths = [url_for("star_match"), url_for("compare_matches"),
                 url_for("wedding_dates_two")]
        for year in shown_years():
            for city in CITIES:
                paths.append(url_for("wedding_dates", year=year, city=city))
        return paths

    def shown_years() -> tuple[int, int]:
        """Gives this year and the next one."""
        year = today().year
        return year, year + 1

    app.extensions.setdefault("sitemap", []).append(star_paths)

    @app.context_processor
    def star_lists() -> dict:
        """Gives the forms their list of stars."""
        return {"star_choices": star_choices}

    @app.get("/star-match")
    def star_match():
        """Gives the form for two birth stars, or their result."""
        asked = "groom" in request.args or "bride" in request.args
        groom, groom_error = read_star("groom")
        bride, bride_error = read_star("bride")
        if groom is None or bride is None:
            errors = {}
            if asked:
                errors = {"groom": groom_error, "bride": bride_error}
            page = render_template(
                "star_match.html", errors=errors, asked=asked, report=milan,
                chosen={"groom": request.args.get("groom", ""),
                        "bride": request.args.get("bride", "")},
                usual_mark=USUAL_MARK,
                **({} if asked else listing(
                    app, "Guna Milan by birth star", "star_match"
                )),
            )
            return page, 400 if asked else 200
        score = match_facts(groom, bride)
        link = site_address(app) + match_path(groom, bride)
        address = site_address(app)
        return render_template(
            "star_match_score.html", score=score, report=milan, link=link,
            whatsapp=whatsapp_link(match_message(score["total"], link)),
            stars={"one": star_id(groom), "two": star_id(bride)},
            share_image_url=address + url_for(
                "static", filename="share-milan.png"
            ),
        )

    @app.get("/compare-matches")
    def compare_matches():
        """Gives the form for several proposals, or the comparison."""
        # "star" only fills in the own star, from a link on the kundli page.
        asked = bool(set(request.args) - {"star"})
        names = [f"p{number}" for number in range(1, MOST_PROPOSALS + 1)]
        star = request.args.get("star", "")
        chosen = {"own": request.args.get("own", star)}
        side = request.args.get("side", "")
        errors = {}
        others = []
        for number, name in enumerate(names, 1):
            chosen[name] = request.args.get(name, "")
            if chosen[name]:
                moon, error = read_star(name)
                if moon is None:
                    errors[name] = error
                else:
                    others.append((number, moon))
        own, error = read_star("own")
        rows = []
        if asked:
            if own is None:
                errors["own"] = error
            if side not in (BRIDE, GROOM):
                errors["side"] = "Choose one of the two."
            if len(others) < 2 and not errors:
                errors["p1"] = "Choose at least two proposals to compare."
            if not errors:
                rows = compare(own, side, others)
        page = render_template(
            "compare_matches.html", errors=errors, chosen=chosen, side=side,
            names=names, rows=rows, own=own, most=MOST_POINTS, report=milan,
            usual_mark=USUAL_MARK, number_text=number_text,
            moon_text=match_moon_text, match_path=match_path,
            **({} if asked else listing(
                app, "Compare marriage proposals", "compare_matches"
            )),
        )
        return page, 400 if errors else 200

    def year_page(year: int, city: str):
        """Takes a shown year and a city. Gives the page of its dates."""
        months = months_of(WEDDING, cities[city], year)
        count = sum(len(month["rows"]) for month in months)
        return render_template(
            "wedding_dates.html", year=year, city=city, cities=CITIES,
            city_name=CITIES[city], months=months, count=count,
            years=shown_years(), milan=milan, muhurta=muhurta,
            leo=leo_year(year),
            public_url=site_address(app) + url_for(
                "wedding_dates", year=year, city=city
            ),
        )

    @app.get("/wedding-dates")
    def wedding_dates_start():
        """Gives the year that most visitors look for, in the first city.

        The form on the page sends its choice here, and is led on to the
        address of that year and city.
        """
        if not request.args:
            return year_page(first_year(today()), FIRST_CITY)
        city = request.args.get("city", "")
        year = request.args.get("year", type=int)
        if city not in CITIES:
            city = FIRST_CITY
        if year not in shown_years():
            year = first_year(today())
        return redirect(url_for("wedding_dates", year=year, city=city))

    @app.get("/wedding-dates/<int:year>/<city>")
    def wedding_dates(year, city):
        """Gives the wedding dates of a year in one city."""
        if city not in CITIES:
            abort(404)
        if is_over(year, today()):
            return redirect(url_for(
                "wedding_dates", year=today().year, city=city
            ))
        if year not in shown_years():
            abort(404)
        return year_page(year, city)

    @app.get("/wedding-dates/for-two")
    def wedding_dates_two():
        """Gives the dates that suit two birth stars, or the form."""
        asked = "one" in request.args or "two" in request.args
        # Only fills in the first star, from a link on the kundli page.
        star = request.args.get("star", "")
        one, one_error = read_star("one")
        two, two_error = read_star("two")
        city = request.args.get("city", FIRST_CITY)
        if city not in CITIES:
            city = FIRST_CITY
        errors = {}
        rows = None
        extra = {}
        if asked:
            if one is None:
                errors["one"] = one_error
            if two is None:
                errors["two"] = two_error
        else:
            extra = listing(
                app, "Wedding dates for two birth stars", "wedding_dates_two"
            )
        if one is not None and two is not None:
            # Two people can only lose dates, so the others are not searched.
            last = today() + timedelta(days=DAYS_AHEAD)
            dates = []
            for year in range(today().year, last.year + 1):
                for day in open_wedding_dates(cities[city], year):
                    if today() < day <= last:
                        dates.append(day)
            found = wedding_days_among(
                cities[city], dates, (person_of_moon(one), person_of_moon(two))
            )
            rows = [wedding_row(cities[city], item) for item in found]
            query = urlencode(
                {"one": star_id(one), "two": star_id(two), "city": city}
            )
            link = f"{site_address(app)}{request.path}?{query}"
            extra = {
                "one": match_moon_text(one), "two": match_moon_text(two),
                "link": link,
                "whatsapp": whatsapp_link(
                    f"Wedding dates that suit both birth stars: {link}"
                ),
            }
        page = render_template(
            "wedding_dates_two.html", errors=errors, rows=rows, city=city,
            cities=CITIES, city_name=CITIES[city], milan=milan,
            muhurta=muhurta, shown=DATES_FOR_TWO,
            chosen={"one": request.args.get("one") or star,
                    "two": request.args.get("two", "")},
            **extra,
        )
        return page, 400 if errors else 200
