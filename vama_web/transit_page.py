# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free page of the slow planets' transits: /gochar and /gochar/2027.

It lists when Saturn, Jupiter, Rahu and Ketu change their sign in a year, and
when Saturn and Jupiter turn back and forward again, with the hour in India.
Below stand the twelve rashis with Sade Sati, Dhaiya and the helpful places,
by the same rules as the rashifal pages (vama/rashi_year.py). From here the
way leads to the Year Ahead Report, which reads one person's own chart.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache

from flask import Flask, abort, redirect, render_template, url_for

from vama import sky
from vama.constants import RASHIS, SIGNS
from vama.rashi_year import RashiYear, planet_spans, rashi_year
from vama.reports import find_report

from .free_tools import listing
from .kharmas_words import INDIA
from .rashifal import YEAR_ID, day_text, rashi_id
from .star_ids import whatsapp_link
from .star_tools import first_year, is_over
from .year_dates import clock

KIND = "transits"
# The planets of the page, each with its Indian name.
PLANETS = (("Saturn", "Shani"), ("Jupiter", "Guru"), ("Rahu", "Rahu"),
           ("Ketu", "Ketu"))
# Rahu and Ketu always move backwards, so only these two turn.
TURNING = ("Saturn", "Jupiter")
# Saturn stays longest in a sign, with its turns less than four years.
YEARS_AHEAD = 4


@dataclass(frozen=True)
class Event:
    """A planet enters a sign, turns back or moves forward again."""

    moment: datetime  # in India
    text: str


def sign_name(sign_index: int) -> str:
    """Takes a sign, 0 = Aries. Gives "Mesha (Aries)"."""
    return f"{RASHIS[sign_index]} ({SIGNS[sign_index]})"


def change_text(planet: str, moment: datetime, sign_index: int) -> str:
    """Takes a planet, the moment it changes its sign and the new sign. Gives
    "enters Mesha (Aries)", or "goes back into Meena (Pisces)" for Saturn and
    Jupiter while they move backwards."""
    return f"{sky.entry_words(planet, moment)} {sign_name(sign_index)}"


def year_edges(year: int) -> tuple[datetime, datetime]:
    """Takes a year. Gives its first moment in India and that of the next."""
    return (datetime(year, 1, 1, tzinfo=INDIA),
            datetime(year + 1, 1, 1, tzinfo=INDIA))


def planet_events(planet: str, year: int) -> list[Event]:
    """Takes a slow planet and a year. Gives its sign changes and turns, in
    order."""
    start, end = year_edges(year)
    events = [
        Event(change.moment.astimezone(INDIA),
              change_text(planet, change.moment, change.sign_index))
        for change in sky.sign_changes(planet, start, end)
    ]
    if planet in TURNING:
        for turn in sky.turns(planet, start, end):
            text = "turns back" if turn.backwards else "moves forward again"
            events.append(Event(
                turn.moment.astimezone(INDIA),
                f"{text} in {sign_name(turn.sign_index)}",
            ))
    return sorted(events, key=lambda event: event.moment)


def next_change(planet: str, year: int) -> Event:
    """Takes a slow planet and a year. Gives its first sign change after that
    year."""
    _start, end = year_edges(year)
    last = datetime(year + 1 + YEARS_AHEAD, 1, 1, tzinfo=INDIA)
    change = sky.sign_changes(planet, end, last)[0]
    return Event(change.moment.astimezone(INDIA),
                 change_text(planet, change.moment, change.sign_index))


def joined(spans: list[tuple[date, date]]) -> tuple[tuple[date, date], ...]:
    """Takes spans of days in any order. Gives them in order, with those that
    touch each other as one."""
    result = []
    for first, last in sorted(spans):
        if result and first <= result[-1][1] + timedelta(days=1):
            result[-1] = (result[-1][0], max(last, result[-1][1]))
        else:
            result.append((first, last))
    return tuple(result)


def days_text(spans: list[tuple[date, date]]) -> str:
    """Takes spans of days in one year. Gives "all year", or for example
    "until 2 June, and from 20 October"."""
    parts = []
    for first, last in joined(spans):
        begins = (first.month, first.day) == (1, 1)
        ends = (last.month, last.day) == (12, 31)
        if begins and ends:
            return "all year"
        if begins:
            parts.append(f"until {day_text(last)}")
        elif ends:
            parts.append(f"from {day_text(first)}")
        else:
            parts.append(f"{day_text(first)} to {day_text(last)}")
    return ", and ".join(parts)


def helpful_days(view: RashiYear, planet: str) -> str:
    """Takes the year of a rashi. Gives when the planet stands in a helpful
    place, or ""."""
    spans = []
    for visit in view.visits:
        if visit.planet == planet and visit.helpful:
            spans.extend(visit.spans)
    return days_text(spans) if spans else ""


def rashi_lines(view: RashiYear) -> list[str]:
    """Takes the year of a rashi. Gives what Saturn and Jupiter do for it."""
    lines = []
    for name in ("Sade Sati", "Dhaiya"):
        spans = []
        for found, _phase, days in view.saturn_names:
            if found == name:
                spans.extend(days)
        if spans:
            lines.append(f"{name}: {days_text(spans)}.")
    if not lines:
        lines.append("No Sade Sati, no Dhaiya.")
    for planet in TURNING:
        days = helpful_days(view, planet)
        if days:
            lines.append(f"{planet} helps: {days}.")
    return lines


@lru_cache(maxsize=4)
def planet_rows(year: int) -> tuple[dict, ...]:
    """Takes a year. Gives the texts of the four planets."""
    rows = []
    for planet, indian in PLANETS:
        after = next_change(planet, year)
        rows.append({
            "planet": planet, "indian": indian,
            "start": sign_name(planet_spans(planet, year)[0][0]),
            "events": [
                {"iso": event.moment.date().isoformat(),
                 "day": day_text(event.moment.date()),
                 "time": clock(event.moment), "text": event.text}
                for event in planet_events(planet, year)
            ],
            "next": f"{day_text(after.moment.date())} {after.moment.year}",
            "next_text": after.text,
        })
    return tuple(rows)


def answer_text(year: int) -> str:
    """Takes a year. Gives the first sign change of Saturn or, in a year
    without one, of Jupiter, as the answer at the top."""
    for planet in TURNING:
        for change in sky.sign_changes(planet, *year_edges(year)):
            day = day_text(change.moment.astimezone(INDIA).date())
            text = change_text(planet, change.moment, change.sign_index)
            return f"{planet} {text} on {day} {year}."
    return f"No sign change of Saturn or Jupiter in {year}."


def add_transit_page(app: Flask) -> None:
    """Takes the app. Adds the page for this year and the next one."""

    def today() -> date:
        """Gives the date in India."""
        return app.config["NOW"]().astimezone(INDIA).date()

    def shown_years() -> tuple[int, int]:
        """Gives this year and the next one."""
        return today().year, today().year + 1

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("transits", year=year) for year in shown_years()]
    )

    def year_page(year: int):
        """Takes a year. Gives its page."""
        listed = listing(app, f"Planet transits {year}", "transits",
                         year=year)
        answer = answer_text(year)
        rashis = [
            {"id": rashi_id(number), "name": sign_name(number),
             "lines": rashi_lines(rashi_year(number, year))}
            for number in range(12)
        ]
        return render_template(
            "transits.html", year=year, answer=answer,
            planets=planet_rows(year), rashis=rashis,
            other_year=[item for item in shown_years() if item != year][0],
            report=find_report(YEAR_ID),
            whatsapp=whatsapp_link(f"{answer} All transits of {year}: "
                                   f"{listed['public_url']}"),
            **listed,
        )

    @app.get("/gochar")
    def transits_start():
        """Gives the year that most visitors look for."""
        return year_page(first_year(today()))

    @app.get("/gochar/<int:year>", endpoint="transits")
    def show(year):
        """Gives the transits of this year or the next one."""
        if is_over(year, today()):
            return redirect(url_for("transits", year=today().year))
        if year not in shown_years():
            abort(404)
        return year_page(year)
