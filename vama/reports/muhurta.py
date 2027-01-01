"""Paid report: good dates and hours for a beginning (muhurta).

The search itself, all its tables and their sources are in vama/muhurta.py.
This file turns the result into a report: the best date at once, ten dates with
every reason, how each part of the almanac was read, the nine taras from the
birth star, and the days to leave out.

The chapter "WHEN" looks at whole months with the dashas and slow planets
(topic_timing), for the houses of the chosen activity. That is a second clock.
Where the two clocks differ, the section "when-days" says so openly. The ten
dates also stand in the month cards of the year chapter (extra_dates), so the
two clocks are read side by side.

Durmuhurtam and Varjyam never close a window. The hours shown for a date are
the part of its best window that keeps 10 minutes from both, when that part
is 45 minutes or longer; otherwise the same for its second or its morning
window (shown_for). Dates without such hours come after the clear ones.

Dates in Kharmas come after all others that keep every rule, for the
occasions with which many families wait then (vama/kharmas.py). They keep
their points, and the report names the best of them.

The shared chapters on planets, houses and D9 are left out. In their place
stand a short chapter on the lords of the activity's houses and the day
sheets of the next four dates.

The city is only named in sections that no AI service ever sees.
"""

from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from .. import ephemeris, muhurta, sky
from ..chart import Chart
from ..constants import NAKSHATRAS, PLANET_NAMES, SIGNS
from ..drawing import Scene, point_at
from ..kharmas import PISCES, is_kharmas, kharmas_between
from ..muhurta import (
    Choice, Day, DayResult, Place, Search, Window, level_in,
)
from ..panchang import WEEKDAYS, YOGAS, karana_name, tithi_name
from ..planet_rules import count_houses, join_words
from ..sade_sati import three_signs
from ..shadbala import WEEKDAY_LORDS
from ..spouse_timing import Month, ordinal
from ..topic_timing import topic_timing
from ..waiting_times import (
    EARLY, LATER, early_leo_times, leo_part, leo_times,
)
from ..wedding_year import person_of_moon, wedding_days
from .answers import quarter_band, quarters
from .base import (
    SHORT_PRICE, ReportType, card, chapter, marriage_age_lines, pick_focus,
    section, start_with_the, with_the,
)
from .book import FITS, capital, shared_chapters, sign_name
from .book_facts import book_facts
from .remedies import ganesha_card, reason, remedies_chapter
from .scenes import SHORT_MONTHS, bars_scene, lords_scene, signs_scene
from .timing_words import (
    HOW_NAMED, band_of, maha_change_points, months_text, window_roles,
)
from .topics.muhurta import (
    LAGNA_NOTES, MOON_PLACES, NAMES, OCCASIONS, ROUND_WORDS,
    STAR_NOTES, TARA_NOTES, TITHI_NOTES, TOPICS, WEEKDAY_NOTES,
)

ANSWER = "Your answer"
DATES = "Your ten dates"
LIMBS = "How the five limbs were read"
TARAS = "Your birth star and the dates"
LEAVE = "Days to leave out"
SHEETS = "Your next four dates, hour by hour"
METHOD = "How we worked this out"
# How many of the ten dates get a day sheet of their own, the first included.
SHEET_DATES = 5
# The hour from which a window counts as an afternoon one.
AFTERNOON = 13
# The morning stretch of a date ends by this time (hour, minute).
MORNING_LAST = (12, 30)
# The two times that many Telugu and Tamil almanacs print.
QUIET_NAMES = ("Durmuhurtam", "Varjyam")
# A wedding is planned further ahead than the 90 days of the ten dates.
WEDDING_AHEAD = 365  # days

PART_NAMES = {
    "rahu": "Rahu Kaal", "yamaganda": "Yamaganda", "gulika": "Gulika",
}
LEVEL_WORDS = {"good": "first choice", "fair": "allowed", "none": "not used"}
# How the general rules are called in a short table.
CLOSED_WORDS = {
    "empty_tithi": "An empty tithi",
    "new_moon": "The new Moon",
    "vishti": "Vishti karana",
    "yoga": "A yoga that is left out",
    "tara": "The tara of your star",
    "moon": "Moon 8th from your Moon",
    "partner_tara": "The tara of the other star",
    "partner_moon": "Moon 8th from the other Moon",
    "sankranti": "The Sun changes its sign",
    "eclipse": "An eclipse",
}


# --- Dates and times as words ------------------------------------------------

def clock(moment: datetime) -> str:
    """Takes a local time. Gives "9:10 AM"."""
    half = "AM"
    if moment.hour >= 12:
        half = "PM"
    hour = moment.hour % 12
    if hour == 0:
        hour = 12
    return f"{hour}:{moment.minute:02} {half}"


def hours_text(window: Window) -> str:
    """Takes a window. Gives "9:10 AM to 10:40 AM"."""
    return f"{clock(window.start)} to {clock(window.end)}"


def date_text(day: date) -> str:
    """Takes a date. Gives "Monday, 4 January 2027"."""
    return f"{day:%A}, {day.day} {day:%B %Y}"


def plain_date(day: date) -> str:
    """Takes a date. Gives "4 January 2027"."""
    return f"{day.day} {day:%B %Y}"


def moment_text(facts: dict, julian_day: float) -> str:
    """Takes a Julian day. Gives "8 January, 9:33 PM" in the city's time."""
    local = muhurta.local_time(julian_day, facts["zone"])
    return f"{local.day} {local:%B}, {clock(local)}"


def local_clock(facts: dict, julian_day: float) -> str:
    """Takes a Julian day. Gives the time of the city: "9:33 PM"."""
    return clock(muhurta.local_time(julian_day, facts["zone"]))


def tithi_text(tithi: int) -> str:
    """Takes 1 to 30. Gives "Shukla Tritiya", "Purnima" or "Amavasya"."""
    if tithi in (15, 30):
        return tithi_name(tithi)
    half = "Shukla"
    if tithi > 15:
        half = "Krishna"
    return f"{half} {tithi_name(tithi)}"


def number_text(number: int, word: str) -> str:
    """Takes 1 and "date". Gives "1 date", or "2 dates" for 2."""
    if number == 1:
        return f"1 {word}"
    return f"{number} {word}s"


def is_are(number: int) -> str:
    """Takes a number. Gives "is" or "are"."""
    if number == 1:
        return "is"
    return "are"


# --- Calculation -------------------------------------------------------------

def time_budget(search: Search) -> dict[str, float]:
    """Takes the search. Says where the hours of daylight went, in hours.

    Each hour counts once: first the general rules, then the three parts of the
    day, then the lists of the activity. The rest is open.
    """
    budget = {"closed": 0.0, "hours": 0.0, "lists": 0.0, "open": 0.0}
    for result in search.days:
        for piece in result.day.pieces:
            judgement = muhurta.judge(
                search.activity, search.person, result.day, piece
            )
            hours = (piece.end - piece.start) * 24
            if judgement.closed:
                budget["closed"] += hours
            elif judgement.hours:
                budget["hours"] += hours
            elif judgement.breaks:
                budget["lists"] += hours
            else:
                budget["open"] += hours
    return budget


def closed_dates(search: Search, name: str) -> list[DayResult]:
    """Takes a general rule. Gives the dates on which it closes some hours."""
    found = []
    for result in search.days:
        for rule, share in result.closed:
            if rule == name and share > 0.01:
                found.append(result)
    return found


def rule_spans(facts: dict, test) -> list[tuple[float, float]]:
    """Takes a test for a piece of a day. Gives when it is true, in daylight."""
    spans = []
    for result in facts["search"].days:
        open_span = False
        for piece in result.day.pieces:
            if not test(piece):
                open_span = False
                continue
            if open_span:
                spans[-1] = (spans[-1][0], piece.end)
            else:
                spans.append((piece.start, piece.end))
            open_span = True
    return spans


def clock_change(facts: dict) -> date | None:
    """Gives the date on which the clocks of the city change, or None."""
    zone = ZoneInfo(facts["zone"])
    last = None
    for result in facts["search"].days:
        day = result.day.day
        offset = datetime(day.year, day.month, day.day, 12, tzinfo=zone)
        if last is not None and offset.utcoffset() != last:
            return day
        last = offset.utcoffset()
    return None


def quiet_spans(facts: dict, day: Day, night: bool = False) -> list:
    """Takes a day of the search. Gives its Durmuhurtams and Varjyams as
    (name, start, end) in Julian days, in time order.

    Only those that touch the daylight, unless night is True: then the
    night Durmuhurtam of a Tuesday is given too.
    """
    found = []
    for start, end in muhurta.durmuhurtam_spans(facts["search"].place, day):
        if night or (end > day.sunrise and start < day.sunset):
            found.append(("Durmuhurtam", start, end))
    for _, start, end in facts["varjyam"]:
        if end > day.sunrise and start < day.sunset:
            found.append(("Varjyam", start, end))
    found.sort(key=lambda span: span[1])
    return found


@dataclass(frozen=True)
class Shown:
    """The hours this report shows for a date, everywhere the same."""

    start: datetime
    end: datetime
    window: Window  # whose points and rising sign these hours carry
    is_clear: bool  # False if no 45 minutes keep clear of the printed times


def quiet_cuts(facts: dict, day: Day) -> list[tuple[float, float]]:
    """Gives the Durmuhurtams and Varjyams of a day as Julian days, each
    widened by EDGE_MARGIN minutes on both sides, as for Rahu Kaal."""
    margin = muhurta.EDGE_MARGIN * muhurta.MINUTE
    cuts = []
    for _, start, end in quiet_spans(facts, day):
        cuts.append((start - margin, end + margin))
    return cuts


def clear_hours(
    facts: dict, window: Window, day: Day
) -> tuple[datetime, datetime] | None:
    """Takes a window and its day. Gives its longest part that keeps 10
    minutes from Durmuhurtam and Varjyam, or None if that part is shorter
    than 45 minutes on the clock.
    """
    first, last = muhurta.clear_part(
        window, quiet_cuts(facts, day), facts["zone"]
    )
    if last - first < timedelta(minutes=muhurta.LEAST_MINUTES):
        return None
    return first, last


def shown_for(facts: dict, result: DayResult) -> Shown | None:
    """Takes a date. Gives the hours shown for it, or None without a window.

    The windows are tried in order: the best, the second, the best morning
    one. The first that keeps 45 minutes clear of Durmuhurtam and Varjyam
    (with the 10 minute margin) gives the hours, and its own points. If none
    does, the whole best window is shown and the date counts as not clear.
    """
    tried = list(result.windows)
    if result.morning is not None and result.morning not in tried:
        tried.append(result.morning)
    if not tried and result.compromise is not None:
        tried.append(result.compromise)
    if not tried:
        return None
    for window in tried:
        hours = clear_hours(facts, window, result.day)
        if hours is not None:
            return Shown(hours[0], hours[1], window, True)
    return Shown(tried[0].start, tried[0].end, tried[0], False)


def all_shown(facts: dict) -> dict:
    """Gives {date: Shown} for every date with a window: those that pass
    and those with a compromise."""
    shown = {}
    for result in facts["search"].days:
        found = shown_for(facts, result)
        if found is not None:
            shown[result.day.day] = found
    return shown


def in_kharmas(facts: dict, result: DayResult) -> bool:
    """Takes a date with a window. True if it falls in Kharmas and many
    families wait with this occasion then."""
    shown = facts["shown"][result.day.day]
    return is_kharmas(facts["activity"], shown.window.piece.sun_sign)


def ranked_choices(facts: dict) -> tuple[Choice, ...]:
    """Gives the ten dates in the order of this report.

    As in muhurta.choose_dates, with two steps more: among dates that keep
    every rule, those outside Kharmas come first, and then those whose shown
    hours keep clear of Durmuhurtam and Varjyam. Each date's first window is
    the one its hours come from, so its card, points and rising sign belong
    to those hours.
    """
    good = []
    others = []
    for result in facts["search"].days:
        shown = facts["shown"].get(result.day.day)
        if shown is None:
            continue
        windows = [shown.window]
        for window in result.windows:
            if window is not shown.window:
                windows.append(window)
        choice = Choice(result, tuple(windows[:muhurta.MOST_WINDOWS]))
        order = muhurta.window_order(shown.window)
        key = (
            order[0], in_kharmas(facts, result), not shown.is_clear,
            *order[1:],
        )
        if result.windows:
            good.append((key, choice))
        else:
            others.append((key, choice))
    good.sort(key=lambda item: item[0])
    others.sort(key=lambda item: item[0])
    ranked = []
    for _, choice in good + others:
        ranked.append(choice)
    return tuple(ranked[:muhurta.MOST_DATES])


def closed_by_star(facts: dict) -> list[tuple[DayResult, Window]]:
    """Gives the dates without a passing window for this person that would
    pass if the rules of the birth star and the birth Moon were left out,
    each with the best window it would then have.
    """
    search = facts["search"]
    found = []
    for result in search.days:
        if result.windows:
            continue
        window = muhurta.window_without_person(
            search.activity, search.person, search.place, result.day.day
        )
        if window is not None:
            found.append((result, window))
    return found


def saturn_over_moon(chart: Chart, search: Search) -> bool:
    """True if Saturn stands in the sign before, of or after the birth Moon
    on the first or the last day of the search (read with sade_sati.py).
    """
    signs = three_signs(chart)
    for julian_day in (search.days[0].day.sunrise, search.days[-1].day.sunset):
        saturn = ephemeris.sidereal_longitude(julian_day, "Saturn")
        if int(saturn // 30) % 12 in signs:
            return True
    return False


def calculate(chart: Chart, now: datetime, details: dict) -> dict:
    """Takes a chart, the time and the occasion. Gives all facts.

    details has "activity", "latitude", "longitude", "zone" and "place", as
    explained in base.py. For a wedding it can also have "partner", the
    MoonPlace of the other person: then every date suits both birth stars. Raises ValueError for an activity that is not
    offered, such as anything medical.
    """
    activity = details["activity"]
    muhurta.check_activity(activity)
    place = Place(
        details["latitude"], details["longitude"], details["zone"],
        details["place"],
    )
    partner = None
    if activity == "wedding":
        partner = details.get("partner")
    search = muhurta.find_for_chart(
        activity, chart, place, now, partner and person_of_moon(partner)
    )
    first = search.days[0].day
    last = search.days[-1].day
    new_home = None
    if activity == "home":
        new_home = muhurta.find_dates(
            "new home", search.person, place, first.day
        )
    topic = TOPICS[activity]
    timing = topic_timing(chart, now, topic.rules)
    facts = {
        "activity": activity, "occasion": OCCASIONS[activity],
        "name": NAMES[activity], "search": search, "lists":
        muhurta.LISTS[activity], "new_home": new_home,
        "place": details["place"], "zone": details["zone"],
        "birth_star": chart.planets["Moon"].point.nakshatra,
        "moon_sign": chart.planets["Moon"].point.sign,
        "lagna": chart.lagna.point.sign,
        "budget": time_budget(search),
        "visits": muhurta.star_visits(first.sunrise, last.sunset + 10),
        "varjyam": muhurta.varjyam_spans(first.sunrise - 1, last.sunset + 1),
        "saturn": saturn_over_moon(chart, search),
        "partner": partner, "wedding_days": (),
        "kharmas": kharmas_between(
            ephemeris.moment_from_julian_day(first.sunrise),
            ephemeris.moment_from_julian_day(last.sunset),
        ) if is_kharmas(activity, PISCES) else [],
        "book": book_facts(chart, now, topic, timing),
        "leo": (), "early_leo": (),
    }
    if activity == "wedding":
        begins = ephemeris.moment_from_julian_day(first.sunrise)
        ahead = begins + timedelta(days=WEDDING_AHEAD)
        facts["leo"] = leo_times(begins, ahead)
        facts["early_leo"] = early_leo_times(begins, ahead)
        facts["wedding_days"] = wedding_days(
            place, first.day, WEDDING_AHEAD, (search.person,)
        )
    facts["shown"] = all_shown(facts)
    facts["search"] = replace(search, choices=ranked_choices(facts))
    facts["closed_by_star"] = closed_by_star(facts)
    facts["book"]["extra_dates"] = extra_dates(facts)
    facts["book"]["plan_steps"] = plan_steps(facts)
    return facts


def extra_dates(facts: dict) -> dict:
    """Gives {Month: [lines]} with the ten dates, for the month cards of
    the year chapter. A quieter month that holds some of them says that
    the day itself chose them.
    """
    timing = facts["book"]["timing"]
    found = {}
    best = best_choice(facts)
    for choice in sorted(facts["search"].choices, key=choice_date):
        day = choice_date(choice)
        month = Month(day.year, day.month)
        role = "one of your ten dates"
        if choice is best:
            role = "your best date"
        if choice.is_compromise:
            role = "a compromise among your ten dates"
        found.setdefault(month, []).append(
            f"{day.day} {day:%B}: {role}, {best_hours(facts, choice)}."
        )
    for month, lines in found.items():
        scored = timing.find(month)
        if scored is None or band_of(timing, scored.score) != "quieter":
            continue
        lines.insert(0, (
            f"Your dates in {month} were picked by the day itself, and a "
            "quieter month suits a modest start that can grow."
        ))
    return found


# --- The plan in four steps --------------------------------------------------
# The steps of the other reports go by the support of the months alone. Here
# they told a buyer "Collect offers and names, and decide later" in the very
# months of the best date (55 of 120 reports), and "Place the main day in
# these months" for months in which this report has no date (31 of 120). So
# this report gives its own steps: they go by where its dates are.

def in_months(day: date, months: list[Month]) -> bool:
    """Takes a date and months. True if the date is in one of them."""
    return Month(day.year, day.month) in months


def best_name(facts: dict) -> str:
    """Gives the name of the first of the ten dates, as its chapter has it."""
    if facts["activity"] == "wedding":
        return "The first date on your shortlist"
    if best_choice(facts).is_compromise:
        return "The nearest date"
    return "Your best date"


def some_dates(facts: dict, number: int, more: bool = False) -> str:
    """Takes a number of the dates of the 90 days. Gives "3 of your ten
    dates", or "3 more of your ten dates" with more."""
    extra = " more" if more else ""
    if facts["activity"] == "wedding":
        dates = "date" if number == 1 else "dates"
        return f"{number}{extra} {dates} of your shortlist"
    if len(facts["search"].choices) == 10:
        return f"{number}{extra} of your ten dates"
    return f"{number}{extra} of your dates"


def band_words(band: str) -> str:
    """Takes the support of three months that hold some of the dates. Gives
    a sentence that sets the months beside the days, or ""."""
    if band == "quieter":
        return (
            " Here the day decides, not the month: a quieter time suits a "
            "modest start that can grow."
        )
    if band == "stronger":
        return " By your own periods these are stronger months as well."
    return ""


def best_step(facts: dict, one: bool) -> str:
    """Gives the step for the months of the first date. one says that it is
    the only date in them."""
    if facts["activity"] == "wedding":
        return (
            f"Take {'this date' if one else 'these dates'} to your family "
            "priest and to both families."
        )
    if best_choice(facts).is_compromise:
        return (
            "Read on the cards what each date leaves aside before you fix "
            "the day."
        )
    if one:
        return "Fix the hours of this date with everybody who has to be there."
    return (
        "Choose your day among these dates and fix its hours with everybody "
        "who has to be there."
    )


def other_step(facts: dict, one: bool) -> str:
    """Gives the step for months that hold dates, but not the first one."""
    these = "this date" if one else "these dates"
    if facts["activity"] == "wedding":
        return f"Show {these} to your family priest as well."
    # The first of the ten can be later in the year than these dates, so it
    # is called by its name and not "the first one".
    name = best_name(facts)
    name = name[0].lower() + name[1:]
    if one:
        return (
            f"Keep this date as another choice, in case {name} is not "
            "possible."
        )
    return (
        f"Keep these dates as your other choices, in case {name} is not "
        "possible."
    )


def dates_step(facts: dict, inside: list[Choice], band: str) -> dict:
    """Takes the dates of the ten that fall in three months, in date order,
    and the support of these months. Gives their lines and their step."""
    best = best_choice(facts)
    one = len(inside) == 1
    if any(choice is best for choice in inside):
        lead = f"{best_name(facts)}, {plain_date(choice_date(best))},"
        text = f"{lead} falls in these months."
        if not one:
            more = some_dates(facts, len(inside) - 1, more=True)
            text = f"{lead} and {more} fall in these months."
        step = best_step(facts, one)
    else:
        first = plain_date(choice_date(inside[0]))
        some = some_dates(facts, len(inside))
        text = f"{some} fall in these months, the first on {first}."
        if one:
            text = f"{some} falls in these months: {first}."
        step = other_step(facts, one)
    return {"texts": [text + band_words(band)], "step": step}


def later_step(
    facts: dict, months: list[Month], band: str, again: bool,
) -> dict:
    """Takes three months without any of the ten dates, and their support.
    Gives the step for a start that had to wait until then. again says that
    the three months before had the same support and the same kind of step,
    so that the step is not spelled out a second time.
    """
    name = facts["name"]
    span = months_text(months)
    with_all = "your stars, weekdays and rising signs"
    if band == "stronger":
        step = (
            f"If the day for your {name} has to wait until {span}, these "
            "stronger months stand behind it. Look for the day with "
            f"{with_all} under \"{FITS}\"."
        )
        short = f"stronger months, and the day is found with {with_all}."
    elif band == "quieter":
        step = (
            f"If the day for your {name} is still open in {span}, look for "
            f"it with your stars under \"{FITS}\", and keep the start "
            "modest so that it can grow."
        )
        short = "look for the day with your stars, and keep the start modest."
    else:
        step = (
            f"If the day for your {name} is still open in {span}, look for "
            f"it with {with_all} under \"{FITS}\"."
        )
        short = f"look for the day with {with_all}."
    if again:
        step = f"The same holds for {span}: {short}"
    return {"texts": [], "step": step}


def wedding_step(facts: dict, months: list[Month]) -> dict:
    """Takes three months without any of the ten dates. Gives their lines
    and their step from the list of twelve months."""
    span = months_text(months)
    days = [
        item for item in facts["wedding_days"] if in_months(item.day, months)
    ]
    if not days:
        return {"texts": [], "step": (
            f"The list of twelve months has no date in {span}. If the "
            "wedding is planned for then, ask your family priest, who also "
            "looks at the evening."
        )}
    first = plain_date(days[0].day)
    if len(days) == 1:
        return {
            "texts": [
                "1 date of the list of twelve months falls in these months: "
                f"{first}.",
            ],
            "step": (
                f"If the wedding is planned for {span}, take this date to "
                "your family priest."
            ),
        }
    return {
        "texts": [
            f"{len(days)} dates of the list of twelve months fall in these "
            f"months, the first on {first}.",
        ],
        "step": (
            f"If the wedding is planned for {span}, take these dates to your "
            "family priest."
        ),
    }


def plan_steps(facts: dict) -> dict:
    """Gives {Month: {"texts": [lines], "step": step}} for "Your plan in four
    steps" (answers.plan_card): for each three months of the year a step
    that goes by the dates of this report.
    """
    book = facts["book"]
    choices = sorted(facts["search"].choices, key=choice_date)
    found = {}
    before = ""  # the support of the last three months with a later step
    for rows in quarters(book):
        months = [row["month"] for row in rows]
        band = quarter_band(book, rows)
        inside = [
            choice for choice in choices
            if in_months(choice_date(choice), months)
        ]
        if inside:
            own = dates_step(facts, inside, band)
        elif facts["activity"] == "wedding":
            own = wedding_step(facts, months)
        else:
            own = later_step(facts, months, band, band == before)
            before = band
        found[months[0]] = own
    return found


# --- Short facts about the dates ---------------------------------------------

def best_choice(facts: dict) -> Choice:
    """Gives the first of the ten dates."""
    return facts["search"].choices[0]


def choice_date(choice: Choice) -> date:
    """Takes one of the ten. Gives its date."""
    return choice.result.day.day


def shown_of(facts: dict, choice: Choice) -> tuple[datetime, datetime]:
    """Takes one of the ten. Gives the start and end of the hours shown for
    it (see shown_for)."""
    shown = facts["shown"][choice_date(choice)]
    return shown.start, shown.end


def best_hours(facts: dict, choice: Choice) -> str:
    """Takes one of the ten. Gives its shown hours: "2:11 PM to 3:38 PM"."""
    start, end = shown_of(facts, choice)
    return f"{clock(start)} to {clock(end)}"


def is_trimmed(facts: dict, choice: Choice) -> bool:
    """True if the hours shown are only a part of the best window."""
    return shown_of(facts, choice) != (choice.best.start, choice.best.end)


def score_words(choice: Choice) -> str:
    """Takes one of the ten. Gives "94 points, strong"."""
    level = muhurta.level_of(choice.best.score)
    if choice.is_compromise:
        level = "compromise"
    return f"{choice.best.score} points, {level}"


def star_level(facts: dict, star: int) -> str:
    """Takes a star. Gives "good", "fair" or "none" for this activity."""
    lists = facts["lists"]
    return level_in(star, lists.good_stars, lists.fair_stars)


def lagna_level(facts: dict, sign: int) -> str:
    """Takes a rising sign. Gives "good", "fair" or "none"."""
    lists = facts["lists"]
    return level_in(sign, lists.good_lagnas, lists.fair_lagnas)


def star_reason(facts: dict, window: Window) -> str:
    """Says what the Moon's star means for the window."""
    star = NAKSHATRAS[window.piece.star]
    words = {
        "good": "one of the first choices in the old lists for "
                f"{facts['occasion'].list_name}",
        "fair": "which is allowed for this, though not a first choice",
        "none": "which is in none of the lists we use for this",
    }[star_level(facts, window.piece.star)]
    return f"The Moon is in {star}, {words}."


def lagna_reason(facts: dict, window: Window) -> str:
    """Says what the rising sign means for the window."""
    sign = sign_name(SIGNS[window.lagna])
    words = {
        "good": "a first choice for this purpose",
        "fair": "which the books allow without praising it",
        "none": "which is not used for this",
    }[lagna_level(facts, window.lagna)]
    return f"The rising sign is {sign}, {words}."


def tara_reason(window: Window, activity: str = "") -> str:
    """Says how the star of the day stands to the birth star."""
    tara = window.judgement.tara
    cycle = window.judgement.cycle
    name = muhurta.TARAS[tara - 1]
    if tara in muhurta.GOOD_TARAS:
        return (
            f"Counted from your birth star, it is the tara {name}, "
            f"\"{TARA_NOTES[tara][0]}\", one of the five that support you."
        )
    if tara == 1 and cycle == 1:
        if activity == "wedding":
            return (
                "The Moon is in your own birth star that day, which the "
                "strict rule for a wedding leaves out."
            )
        return (
            "The Moon is in your own birth star that day. The books allow it "
            "for this start, and it gives only a part of the points."
        )
    if tara in muhurta.CLOSED_TARAS:
        return (
            f"Counted from your birth star, it is the tara {name} in its "
            f"{ROUND_WORDS[cycle]} round, which the books allow with only a "
            "part of the points."
        )
    return (
        f"Counted from your birth star, it is the tara {name}, which gives "
        "only a part of the points."
    )


def tara_line(window: Window, points: str) -> str:
    """Takes a window and its tara points. Gives the line of a card:
    "Pratyari, round 2: 4 of 10" for a tara that only some rounds allow,
    "Tara 4, Kshema: 10 of 10" for the others.

    The lines stay at 30 letters or less, because the same tara comes back
    on many dates and longer lines may stand only twice in a book.
    """
    tara = window.judgement.tara
    cycle = window.judgement.cycle
    name = muhurta.TARAS[tara - 1]
    if tara == 1 and cycle == 1:
        return f"{name}, birth star: {points}"
    if tara in muhurta.CLOSED_TARAS or tara == 1:
        return f"{name}, round {cycle}: {points}"
    return f"Tara {tara}, {name}: {points}"


def birth_star_sentence(facts: dict) -> str:
    """Names the second and third date if the Moon is in the birth star
    itself on them, or gives "". For the first date tara_reason says it."""
    person = facts["search"].person
    days = []
    for choice in facts["search"].choices[1:3]:
        if choice.best.piece.star == person.star:
            days.append(date_text(choice_date(choice)))
    if not days:
        return ""
    allowed = (
        "The books still allow such a day for this start, with 4 of 10 "
        "points for the tara."
    )
    if facts["activity"] == "wedding":
        allowed = (
            "The strict rule for a wedding leaves such a day out, so it can "
            "only stand on your list as a compromise."
        )
    return (
        f"On {join_words(days)} the Moon stands in your own birth star, "
        f"{facts['birth_star']}. {allowed}"
    )


# --- Chapter 1: the answer ---------------------------------------------------

def answer_opening(facts: dict) -> str:
    """Gives the answer itself: the date, the hours and the points."""
    best = best_choice(facts)
    day = date_text(choice_date(best))
    hours = best_hours(facts, best)
    doing = facts["occasion"].doing
    if best.is_compromise:
        return (
            f"In these 90 days no date keeps every traditional rule for "
            f"{doing}. The nearest one is {day}, from {hours}. It has "
            f"{best.best.score} of 100 points and is a compromise. This report "
            "names openly what it leaves aside."
        )
    level = muhurta.level_of(best.best.score)
    if facts["activity"] == "wedding":
        return (
            "The first date to discuss with your family priest is "
            f"{day}, from {hours}. It has {best.best.score} of 100 points, "
            f"which counts as {level}."
        )
    return (
        f"Your best date for {doing} is {day}, from {hours}. It has "
        f"{best.best.score} of 100 points, which counts as {level}."
    )


def later_wedding_text(facts: dict) -> list[str]:
    """Names the first wedding date that keeps every rule, if the 90 days of
    the ten dates have only compromises and the twelve months have one."""
    if not best_choice(facts).is_compromise or not facts["wedding_days"]:
        return []
    first = facts["wedding_days"][0]
    return [
        "If you can wait, the first date that keeps every rule is "
        f"{date_text(first.day)}, open from {hours_text(first.window)}. The "
        "list of twelve months in this report has all of them."
    ]


def partner_found(facts: dict, choice: Choice) -> list[str]:
    """Says how a date stands for the other birth star of a wedding."""
    partner = facts["partner"]
    if partner is None:
        return []
    star = choice.best.piece.star
    return [
        f"For the other birth star, {NAKSHATRAS[partner.star]}, the tara of "
        f"this date is {tara_name(partner.star, star)}."
    ]


def next_dates_text(facts: dict) -> str:
    """Names the second and the third date."""
    choices = facts["search"].choices
    if len(choices) < 3:
        return "No other date comes close to it in these 90 days."
    second = choices[1]
    third = choices[2]
    # Equal points are called equal.
    points = f"with {second.best.score} points"
    if second.best.score == choices[0].best.score:
        points = f"with the same {second.best.score} points"
    return (
        "If that day does not suit you, the next one is "
        f"{date_text(choice_date(second))}, from "
        f"{best_hours(facts, second)}, {points}. After it comes "
        f"{date_text(choice_date(third))}, from {best_hours(facts, third)}, "
        f"with {third.best.score}."
    )


def count_text(facts: dict) -> str:
    """Says how many of the 90 dates keep every rule."""
    search = facts["search"]
    first = plain_date(search.days[0].day.day)
    last = plain_date(search.days[-1].day.day)
    if search.standard >= len(search.choices):
        return (
            f"We looked at all 90 dates from {first} to {last}. On "
            f"{search.standard} of them at least one stretch of 45 minutes "
            "keeps every rule. The ten best are in this report."
        )
    added = len(search.choices) - search.standard
    kept = f"only {search.standard} of them keep every rule"
    if search.standard == 1:
        kept = "only one of them keeps every rule"
    if search.standard == 0:
        kept = "none of them keeps every rule"
    return (
        f"We looked at all 90 dates from {first} to {last}, and {kept}. So "
        f"{number_text(added, 'compromise')} {is_are(added)} on your list too. "
        "Each one says which rule it does not keep."
    )


def quiet_inside(
    facts: dict, day: Day, start: datetime, end: datetime
) -> list[tuple]:
    """Gives the Durmuhurtams and Varjyams of a day that overlap the hours
    from start to end, as (name, start, end) in Julian days."""
    found = []
    for name, first, last in quiet_spans(facts, day):
        first_time = muhurta.local_time(first, facts["zone"])
        last_time = muhurta.local_time(last, facts["zone"])
        if first_time < end and last_time > start:
            found.append((name, first, last))
    return found


def quiet_text(facts: dict, spans: list[tuple]) -> str:
    """Takes spans as (name, start, end). Gives "Durmuhurtam from 12:44 PM
    to 1:31 PM and Varjyam from ..."."""
    parts = []
    for name, start, end in spans:
        parts.append(
            f"{name} from {local_clock(facts, start)} to "
            f"{local_clock(facts, end)}"
        )
    return join_words(parts)


def partly_note(facts: dict, result: DayResult) -> str:
    """Gives " (partly in Durmuhurtam)" for a date whose shown hours do not
    keep clear of the printed times, otherwise ""."""
    shown = facts["shown"][result.day.day]
    if shown.is_clear:
        return ""
    names = []
    for name, _, _ in quiet_inside(facts, result.day, shown.start, shown.end):
        if name not in names:
            names.append(name)
    if not names:
        return ""
    return f" (partly in {join_words(names)})"


def date_cell(facts: dict, result: DayResult) -> str:
    """Takes a date. Gives it for a table: "Friday, 8 January 2027 (in
    Kharmas)", or without the note."""
    if in_kharmas(facts, result):
        return f"{date_text(result.day.day)} (in Kharmas)"
    return date_text(result.day.day)


def kharmas_dates(facts: dict) -> list[DayResult]:
    """Gives the dates in Kharmas that keep every rule, the best one first."""
    found = []
    for result in facts["search"].days:
        if result.windows and in_kharmas(facts, result):
            found.append(result)
    found.sort(key=lambda result: (
        not facts["shown"][result.day.day].is_clear,
        muhurta.window_order(facts["shown"][result.day.day].window),
    ))
    return found


def kharmas_days(facts: dict, kharmas) -> str:
    """Takes a Kharmas. Gives "16 December 2026 to 14 January 2027"."""
    zone = ZoneInfo(facts["zone"])
    first = kharmas.start.astimezone(zone).date()
    last = kharmas.end.astimezone(zone).date()
    return f"{plain_date(first)} to {plain_date(last)}"


def shown_words(facts: dict, result: DayResult) -> str:
    """Takes a date with a window. Gives "Wednesday, 30 December 2026, from
    4:16 PM to 5:22 PM, with 94 points"."""
    shown = facts["shown"][result.day.day]
    return (
        f"{date_text(result.day.day)}, from {clock(shown.start)} to "
        f"{clock(shown.end)}, with {shown.window.score} points"
    )


def kharmas_answer(facts: dict) -> list[str]:
    """Says in the answer how the dates in Kharmas are treated, if some of
    them keep every rule."""
    dates = kharmas_dates(facts)
    if not dates:
        return []
    if in_kharmas(facts, best_choice(facts).result):
        return [
            "This date falls in Kharmas, weeks in which many families "
            "begin nothing new. In these 90 days no date outside Kharmas "
            "keeps every rule, so ask at home whether your family waits."
        ]
    return [
        "Many families begin nothing new in Kharmas, so the dates in it stand "
        "behind all others here. If your family does not keep Kharmas, the "
        f"best of them is {shown_words(facts, dates[0])}."
    ]


def kharmas_point(facts: dict) -> str:
    """Gives the key point on Kharmas, or "" without a date in it."""
    if not kharmas_dates(facts):
        return ""
    if in_kharmas(facts, best_choice(facts).result):
        return "This date falls in Kharmas, when many families wait."
    return "Dates in Kharmas come last, because many families wait then."


def leo_words(facts: dict, day: date) -> str:
    """Takes a date. Gives "Jupiter in early Leo", "Jupiter in Leo" or "",
    for a wedding only."""
    if facts["activity"] != "wedding":
        return ""
    part = leo_part(facts["search"].place, day)
    return {EARLY: "Jupiter in early Leo", LATER: "Jupiter in Leo"}.get(
        part, ""
    )


def leo_answer(facts: dict) -> list[str]:
    """Says in the answer that Jupiter is in Leo on the best date."""
    best = best_choice(facts).result.day.day
    if not leo_words(facts, best):
        return []
    text = (
        "Jupiter stands in Leo on this date. Many families, above all near "
        "the Godavari, hold no wedding then, so ask at home before you book."
    )
    for item in facts["wedding_days"]:
        if item.day > best and not leo_words(facts, item.day):
            return [
                f"{text} The first date without this question is "
                f"{date_text(item.day)}."
            ]
    return [text]


def leo_point(facts: dict) -> str:
    """Gives the key point on Jupiter in Leo, or ""."""
    if not leo_words(facts, best_choice(facts).result.day.day):
        return ""
    return "Jupiter is in Leo on this date, when many families wait."


def morning_hours(
    facts: dict, result: DayResult
) -> tuple[datetime, datetime, int] | None:
    """Gives the best morning stretch of a date as (start, end, points):
    its best window that begins before noon, cut to end by 12:30 PM and to
    keep 10 minutes from Durmuhurtam and Varjyam. None if less than 45
    minutes stay, or without such a window."""
    morning = result.morning
    if morning is None:
        return None
    latest = morning.start.replace(
        hour=MORNING_LAST[0], minute=MORNING_LAST[1]
    )
    if morning.end > latest:
        morning = replace(morning, end=latest)
    if morning.end <= morning.start:
        return None
    hours = clear_hours(facts, morning, result.day)
    if hours is None:
        return None
    return hours[0], hours[1], morning.score


def morning_line(facts: dict, choice: Choice) -> tuple | None:
    """Gives the morning stretch of one of the ten when it is not the same
    as the hours shown, otherwise None."""
    if choice.result.morning in choice.windows:
        return None
    found = morning_hours(facts, choice.result)
    if found is None:
        return None
    start, end = shown_of(facts, choice)
    if found[0] < end and found[1] > start:
        return None
    return found


def quiet_found(facts: dict, choice: Choice) -> str:
    """Says for the "What we found" box whether the hours shown are clear of
    Durmuhurtam and Varjyam."""
    shown = facts["shown"][choice_date(choice)]
    if shown.is_clear:
        return (
            f"The hours {clock(shown.start)} to {clock(shown.end)} also keep "
            "10 minutes from Durmuhurtam and Varjyam, which many Telugu and "
            "Tamil calendars print."
        )
    return (
        "On this date no stretch of 45 minutes keeps clear of Durmuhurtam "
        "and Varjyam, which many Telugu and Tamil calendars print; a family "
        "that follows them may prefer another date from the list."
    )


def answer_section(facts: dict) -> dict:
    """Gives the first section: the best date and why."""
    best = best_choice(facts)
    window = best.best
    day = date_text(choice_date(best))
    when = []
    for place, choice in enumerate(facts["search"].choices[:3]):
        name = ("First", "Second", "Third")[place]
        when.append(
            f"{name}: {date_text(choice_date(choice))}, "
            f"{best_hours(facts, choice)}."
        )
    # A new long period of the dashas stands in the chapter WHEN; it does
    # not help to choose a date, so the answer leaves it out.
    heading = "Your best date"
    if best.is_compromise:
        heading = "The nearest date"
    if facts["activity"] == "wedding":
        heading = "The first date on your shortlist"
    paragraphs = [
        answer_opening(facts), *later_wedding_text(facts),
        f"{star_reason(facts, window)} {lagna_reason(facts, window)} "
        f"{tara_reason(window, facts['activity'])}",
        next_dates_text(facts), *kharmas_answer(facts), *leo_answer(facts),
    ]
    star_line = birth_star_sentence(facts)
    if star_line:
        paragraphs.append(star_line)
    paragraphs.extend([
        count_text(facts),
        "Read a good hour as a friendly wind, not as an engine. It may "
        "make a prepared start feel lighter. It cannot finish an "
        "unfinished plan, and nothing urgent needs to wait for it.",
    ])
    shown = shown_of(facts, best)
    minutes = round((shown[1] - shown[0]) / timedelta(minutes=1))
    return section(
        "answer", heading, paragraphs,
        [
            f"Moon in {NAKSHATRAS[window.piece.star]}, pada "
            f"{window.piece.pada}, {tithi_text(window.piece.tithi)}",
            f"Yoga {YOGAS[window.piece.yoga - 1]}, karana "
            f"{karana_name(window.piece.half)}",
            f"Your birth star: {facts['birth_star']}",
        ],
        keep=[day, best_hours(facts, best)],
        found=[
            f"The hours shown are {minutes} minutes long, and they keep at "
            "least 10 minutes from Rahu Kaal, Yamaganda and Gulika.",
            quiet_found(facts, best),
            *partner_found(facts, best),
        ],
        when=when,
        helps=[
            f"What counts as the beginning is {facts['occasion'].moment}. "
            "Place that moment inside the window.",
            "If the day begins with a prayer or ceremony, start it early "
            "enough that the main act falls inside the window.",
            "Be ready a quarter of an hour early. Then the good time goes into "
            "the start and not into a last search for something.",
        ],
    )


def abhijit_rows(facts: dict, day: Day) -> list[tuple]:
    """Gives the parts of Abhijit outside Rahu Kaal, Yamaganda and Gulika,
    as rows for a day table. None on a Wednesday."""
    if day.weekday == muhurta.WEDNESDAY:
        return []
    parts = [muhurta.abhijit_times(day)]
    for left_start, left_end in muhurta.part_spans(day):
        cut = []
        for start, end in parts:
            if left_end <= start or left_start >= end:
                cut.append((start, end))
                continue
            if left_start > start:
                cut.append((start, left_start))
            if left_end < end:
                cut.append((left_end, end))
        parts = cut
    rows = []
    for start, end in parts:
        if (end - start) * 1440 < 5:
            continue
        name = "Abhijit"
        if len(parts) > 1 or parts[0] != muhurta.abhijit_times(day):
            name = "Abhijit, outside Rahu Kaal"
        rows.append((
            start, name,
            f"{local_clock(facts, start)} to {local_clock(facts, end)}",
            "a small plus around midday",
        ))
    return rows


def other_hours(facts: dict, day: Day, window: Window) -> tuple:
    """Takes a window that is not the one shown. Gives (start, end, note):
    its part that keeps 10 minutes from Durmuhurtam and Varjyam when 45
    minutes stay, otherwise the whole window and a note on what falls
    inside it."""
    hours = clear_hours(facts, window, day)
    if hours is not None:
        return hours[0], hours[1], ""
    return window.start, window.end, inside_note(facts, day, window)


def inside_note(facts: dict, day: Day, window: Window) -> str:
    """Gives " Durmuhurtam from 12:44 PM to 1:31 PM falls inside it." for a
    window that the printed times touch, otherwise ""."""
    spans = quiet_inside(facts, day, window.start, window.end)
    if not spans:
        return ""
    verb = "falls"
    if len(spans) > 1:
        verb = "fall"
    return f" {quiet_text(facts, spans)} {verb} inside it."


def good_rows(facts: dict, choice: Choice) -> list[tuple]:
    """Gives the good hours of a date as (start, end, name, meaning), with
    local times, for the day table and the day band.

    Two windows that follow each other stand in one row, each with its own
    points, when both keep 45 minutes clear of Durmuhurtam and Varjyam and
    the clear part runs across the meeting point. Otherwise the hours shown
    come first, and the other window follows with a note if the printed
    times fall in it.
    """
    day = choice.result.day
    windows = list(choice.windows)
    first = windows[0]
    if len(windows) > 1 and muhurta.follows(first, windows[1]):
        early, late = sorted(windows[:2], key=lambda one: one.start)
        hours = clear_hours(facts, replace(early, end=late.end), day)
        # Joined only if the other window keeps 45 clear minutes of its own.
        other_clear = clear_hours(facts, windows[1], day) is not None
        if (
            hours is not None and other_clear and hours[0] < early.end
            and hours[1] > late.start
        ):
            return [(
                hours[0], hours[1], "Best hours, in one span",
                points_in_turn(early, late),
            )]
    start, end = shown_of(facts, choice)
    name = "Best hours"
    if choice.is_compromise:
        name = "Nearest hours"
    rows = [(
        start, end, name,
        f"{first.score} points, {SIGNS[first.lagna]} rising"
        f"{partly_note(facts, choice.result)}",
    )]
    if len(windows) > 1:
        second = windows[1]
        meaning = f"{second.score} points, {SIGNS[second.lagna]} rising"
        start, end = second.start, second.end
        if not muhurta.follows(first, second):
            start, end, _ = other_hours(facts, day, second)
        names = []
        for quiet, _, _ in quiet_inside(facts, day, start, end):
            if quiet not in names:
                names.append(quiet)
        if names:
            meaning += f", partly in {join_words(names)}"
        rows.append((start, end, "Second choice", meaning))
    return rows


def window_rows(facts: dict, choice: Choice) -> list[tuple]:
    """Gives the good hours of a date as rows for a day table, each with
    the Julian day of its start for the time order."""
    rows = []
    for start, end, name, meaning in good_rows(facts, choice):
        rows.append((
            ephemeris.julian_day(sky.to_utc(start)), name,
            f"{clock(start)} to {clock(end)}", meaning,
        ))
    return rows


def day_rows(facts: dict, choice: Choice) -> list[list[str]]:
    """Gives one of the ten dates as a table: what, when and what it means,
    in time order."""
    day = choice.result.day
    rows = [
        (day.sunrise, "Sunrise", local_clock(facts, day.sunrise),
         "the weekday begins"),
        (day.sunset, "Sunset", local_clock(facts, day.sunset),
         "our search ends"),
    ]
    if not day.has_sun:
        rows = []
    rows.extend(window_rows(facts, choice))
    morning = morning_line(facts, choice)
    if morning is not None:
        rows.append((
            ephemeris.julian_day(sky.to_utc(morning[0])), "Best morning",
            f"{clock(morning[0])} to {clock(morning[1])}",
            f"{morning[2]} points",
        ))
    for key, name in PART_NAMES.items():
        start, end = muhurta.part_times(day, key)
        rows.append((
            start, name,
            f"{local_clock(facts, start)} to {local_clock(facts, end)}",
            "left out",
        ))
    for name, start, end in quiet_spans(facts, day, night=True):
        label = name
        if start > day.sunset:
            label = f"{name}, at night"
        rows.append((
            start, label,
            f"{local_clock(facts, start)} to {local_clock(facts, end)}",
            "many calendars print it",
        ))
    rows.extend(abhijit_rows(facts, day))
    rows.sort(key=lambda row: row[0])
    table = []
    for _, name, hours, meaning in rows:
        table.append([name, hours, meaning])
    return table


def quiet_lines(facts: dict, choice: Choice) -> list[str]:
    """Says what Durmuhurtam and Varjyam mean for the date: the hours shown
    keep 10 minutes from them, or no 45 minutes do."""
    spans = quiet_spans(facts, choice.result.day)
    if not spans:
        return []
    when = f"{choice_date(choice).day} {choice_date(choice):%B}"
    named = []
    for kind in QUIET_NAMES:
        times = []
        for name, start, end in spans:
            if name == kind:
                times.append(
                    f"from {local_clock(facts, start)} to "
                    f"{local_clock(facts, end)}"
                )
        if times:
            named.append(f"{kind} {' and '.join(times)}")
    printed = (
        f"Many Telugu and Tamil calendars print {', and '.join(named)} on "
        f"{when}."
    )
    shown = facts["shown"][choice_date(choice)]
    window = choice.best
    hours = f"{clock(shown.start)} to {clock(shown.end)}"
    if not shown.is_clear:
        return [
            printed,
            f"On {when} no stretch of 45 minutes keeps 10 minutes from them, "
            "so a family that follows them may prefer another date from the "
            "list.",
        ]
    if (shown.start, shown.end) != (window.start, window.end):
        return [
            printed,
            f"The hours shown on {when}, {hours}, keep 10 minutes from them; "
            f"the whole window runs from {hours_text(window)}.",
        ]
    return [
        printed,
        f"The window of {when}, {hours}, keeps 10 minutes from them.",
    ]


def best_day_section(facts: dict) -> dict:
    """Shows the golden day in the city, hour by hour."""
    best = best_choice(facts)
    day = best.result.day
    sunrise = local_clock(facts, day.sunrise)
    sunset = local_clock(facts, day.sunset)
    found = (
        f"On that day the Sun rises at {sunrise} and sets at {sunset} in "
        f"{facts['place']}."
    )
    light = (
        "The length of the daylight matters, because Rahu Kaal and the other "
        "two parts are each one eighth of it. That is why a fixed list from "
        "another city can be wrong for you."
    )
    if not day.has_sun:
        found = (
            f"On that date the Sun does not both rise and set in "
            f"{facts['place']}."
        )
        light = (
            "So far from the equator the old rules have no sunrise to count "
            f"from. The hours from {sunrise} to {sunset} stand in for the day. "
            "This is our own stopgap, and for that reason such a date is "
            "always called a compromise."
        )
    paragraphs = [
        f"All times of the ten dates are clock times in {facts['place']}. If "
        "you begin somewhere else, the hours change, and with them perhaps the "
        "date.",
        light,
        *quiet_lines(facts, best),
    ]
    if len(best.windows) > 1 and not muhurta.follows(*best.windows[:2]):
        second = best.windows[1]
        start, end, note = other_hours(facts, best.result.day, second)
        paragraphs.append(
            f"There is a second stretch on the same day, from {clock(start)} "
            f"to {clock(end)}. It has {second.score} points.{note}"
        )
    morning = morning_line(facts, best)
    if morning is not None:
        paragraphs.append(
            f"If you prefer the morning, the best morning hours that day run "
            f"from {clock(morning[0])} to {clock(morning[1])}, with "
            f"{morning[2]} points."
        )
    changed = clock_change(facts)
    if changed:
        paragraphs.append(
            f"The clocks there change on {plain_date(changed)}. This is "
            "already in all the times you read here."
        )
    start, end = shown_of(facts, best)
    return section(
        "best-day", f"{capital(date_text(day.day))}, hour by hour", paragraphs,
        [
            f"Time zone: {facts['zone']}",
            "Sunrise and sunset from Swiss Ephemeris, upper edge of the Sun",
        ],
        table={"head": ["What", "Time", "Meaning"],
               "rows": day_rows(facts, best)},
        rewrite=False, found=[found],
        when=[
            f"{date_text(day.day)}: from {clock(start)}, at the latest "
            f"by {clock(end)}.",
        ],
        helps=[
            "Set two alarms, one for the start of the window and one ten "
            "minutes before its end.",
        ],
    )


# --- Chapter: the ten dates --------------------------------------------------

def levels_text(facts: dict) -> str:
    """Counts the strong, good and usable dates and the compromises."""
    counts = {"strong": 0, "good": 0, "usable": 0, "compromise": 0}
    for choice in facts["search"].choices:
        if choice.is_compromise:
            counts["compromise"] += 1
        else:
            counts[muhurta.level_of(choice.best.score)] += 1
    parts = []
    for level in ("strong", "good", "usable"):
        if counts[level]:
            parts.append(
                f"{counts[level]} {is_are(counts[level])} {level}"
            )
    if counts["compromise"] == 1:
        parts.append("1 is a compromise")
    elif counts["compromise"]:
        parts.append(f"{counts['compromise']} are compromises")
    return join_words(parts)


def soonest(facts: dict) -> Choice:
    """Gives the earliest of the ten dates."""
    return min(facts["search"].choices, key=choice_date)


def sooner_dates(facts: dict) -> list[DayResult]:
    """Gives the dates that pass before the earliest of the ten."""
    first = choice_date(soonest(facts))
    found = []
    for result in facts["search"].days:
        if result.windows and result.day.day < first:
            found.append(result)
    return found


def hurry_text(facts: dict) -> str:
    """Says which date comes first, for a reader who cannot wait."""
    early = date_cell(facts, soonest(facts).result)
    text = f"If you are in a hurry, {early} is the earliest."
    sooner = sooner_dates(facts)
    if not sooner:
        return text
    first = date_cell(facts, sooner[0])
    if len(sooner) == 1:
        return f"{text} Outside the ten, {first} passes sooner."
    return (
        f"{text} Outside the ten, {len(sooner)} dates pass sooner, the first "
        f"on {first}."
    )


def points_in_turn(early: Window, late: Window) -> str:
    """Takes two windows that follow each other. Gives their points as
    "93 points to 1:00 PM, then 90", or once if they are equal."""
    if early.score == late.score:
        return f"{early.score} points all the way"
    return f"{early.score} points to {clock(early.end)}, then {late.score}"


def months_of_choices(facts: dict) -> str:
    """Says how the ten dates are spread over the months."""
    counts = {}
    for choice in sorted(facts["search"].choices, key=choice_date):
        name = f"{choice_date(choice):%B %Y}"
        counts[name] = counts.get(name, 0) + 1
    parts = []
    for name, number in counts.items():
        parts.append(f"{number} in {name}")
    return join_words(parts)


def passing_by_month(facts: dict) -> dict[str, list[DayResult]]:
    """Gives {"January 2027": [days]} of every date that passes."""
    months = {}
    for result in facts["search"].days:
        if result.windows:
            day = result.day.day
            months.setdefault(f"{day:%B %Y}", []).append(result)
    return months


def month_lines(facts: dict) -> list[str]:
    """Gives one line for each month: "January 2027: 8, 20, 22 and 27."."""
    lines = []
    for month, results in passing_by_month(facts).items():
        days = []
        for result in results:
            days.append(str(result.day.day.day))
        lines.append(f"{month}: {join_words(days)}.")
    return lines


def morning_signs(facts: dict) -> list[int]:
    """Gives the rising signs that rise before noon on the ten dates."""
    signs = []
    for choice in facts["search"].choices:
        day = choice.result.day
        for piece in day.pieces:
            hour = muhurta.local_time(piece.start, facts["zone"]).hour
            if hour < muhurta.MORNING_ENDS and piece.lagna not in signs:
                signs.append(piece.lagna)
    return signs


def afternoon_text(facts: dict) -> str:
    """Says why most windows fall after 1 PM, if they do, or gives ""."""
    choices = facts["search"].choices
    late = 0
    for choice in choices:
        if shown_of(facts, choice)[0].hour >= AFTERNOON:
            late += 1
    if late * 2 <= len(choices):
        return ""
    signs = morning_signs(facts)
    good = []
    names = []
    for sign in signs:
        names.append(sign_name(SIGNS[sign]))
        if lagna_level(facts, sign) == "good":
            good.append(sign)
    if not good:
        reason = (
            f"On these dates the mornings bring {join_words(names)} as rising "
            f"signs, and the lists for {facts['occasion'].list_name} count "
            "none of them among their first choices. Those rise after midday "
            "in these months."
        )
    else:
        reason = (
            "On these dates Rahu Kaal, Yamaganda, Gulika or the star of the "
            "day close most morning hours in which a first-choice sign rises."
        )
    return f"{late} of your ten windows begin after 1 PM. {reason}"


def dates_section(facts: dict) -> dict:
    """Gives the ten dates as one table, and every passing date by month."""
    choices = facts["search"].choices
    rows = []
    for number, choice in enumerate(choices, 1):
        rows.append([
            str(number), date_cell(facts, choice.result),
            f"{best_hours(facts, choice)}"
            f"{partly_note(facts, choice.result)}",
            score_words(choice),
        ])
    early = soonest(facts)
    late = max(choices, key=choice_date)
    heading = "All ten at a glance"
    # "Of these dates" read as the 25 that pass, which the box above the text
    # counts, while the levels are those of the ten.
    count = "ten" if len(choices) == 10 else str(len(choices))
    opening = (
        f"Of your {count} dates, {levels_text(facts)}. From 85 points we call "
        "a date strong, from 70 good and from 50 usable. A date with fewer "
        "points is never counted as passing."
    )
    if facts["activity"] == "wedding":
        heading = "A shortlist to discuss with your family priest"
        opening = (
            f"{opening} Please see this as a shortlist for the talk with your "
            "family priest, not as a fixed date."
        )
    paragraphs = [opening]
    lines = month_lines(facts)
    if lines:
        paragraphs.append(
            "Every date that passes in these 90 days, month by month. The "
            "table at the end of this chapter gives the hours of each."
        )
        paragraphs.extend(lines)
    paragraphs.extend([
        f"Your ten are spread like this: {months_of_choices(facts)}. "
        f"{hurry_text(facts)} If you need more time to prepare, "
        f"{date_text(choice_date(late))} is the last one.",
        "Dates with the same points are ordered by the longer window, and "
        "then by the earlier date.",
    ])
    afternoon = afternoon_text(facts)
    if afternoon:
        paragraphs.append(afternoon)
    return section(
        "dates", heading, paragraphs,
        [
            f"Searched: {len(facts['search'].days)} dates from sunrise to "
            "sunset",
            "Shortest window offered: 45 minutes on the clock",
        ],
        # "whole" keeps the ten rows on one page, for a single screenshot.
        table={"head": ["No.", "Date", "Best hours", "Points"], "rows": rows,
               "whole": True},
        rewrite=False,
        found=[
            f"{number_text(facts['search'].standard, 'date')} out of 90 "
            "reached the standard of this report.",
        ],
        when=[
            f"Earliest: {date_cell(facts, early.result)}, "
            f"{best_hours(facts, early)}.",
            f"Latest: {date_text(choice_date(late))}, "
            f"{best_hours(facts, late)}.",
        ],
        helps=[
            "Choose two dates, not one. Ask the people you need about both at "
            "once.",
            "Public holidays and office closures are not checked here, so look "
            "at your own calendar too.",
        ],
    )


def kharmas_section(facts: dict) -> dict:
    """Explains Kharmas and how its dates are treated in this report."""
    doing = facts["occasion"].doing
    dates = kharmas_dates(facts)
    rule = (
        f"For {doing} we found no such rule in our two old books, only the "
        "custom."
    )
    if facts["activity"] == "home":
        rule = (
            "For a rented or older home we found no such rule in our two old "
            "books, only the custom. The season for a newly built home leaves "
            "out the December part."
        )
    if dates:
        names = []
        for result in sorted(dates, key=lambda item: item.day.day):
            names.append(f"{result.day.day.day} {result.day.day:%B}")
        count = (
            f"{number_text(len(dates), 'date')} in Kharmas "
            f"{'keeps' if len(dates) == 1 else 'keep'} every other rule: "
            f"{join_words(names)}."
        )
    else:
        count = "No date in Kharmas keeps every other rule for you."
    when = []
    for kharmas in facts["kharmas"]:
        when.append(f"Kharmas: {kharmas_days(facts, kharmas)}.")
    return section(
        "kharmas", "Kharmas, the weeks in which many families wait",
        [
            "Kharmas is the time in which the Sun stands in Sagittarius, from "
            "about mid December to mid January, or in Pisces, from about mid "
            "March to mid April. Many families, above all in North India, "
            "begin nothing new then. In the South the December weeks are "
            "Dhanurmasam or Margazhi, a month of prayer, and many plans wait "
            "there too.",
            "For weddings, Muhurta Chintamani leaves out the same two signs. "
            f"{rule} So a date in Kharmas loses no points in this report, and "
            "it is marked in the tables. But it stands behind every date "
            "outside Kharmas that keeps all rules.",
            "Families differ here, and both ways are common. What yours has "
            "always done counts for more than our order.",
        ],
        ["Kharmas: the Sun in Sagittarius or Pisces, by the Lahiri ayanamsa"],
        rewrite=False,
        found=[count],
        when=when,
        helps=[
            "Ask the eldest in the family whether you keep Kharmas, before "
            "you tell anybody a date.",
        ],
    )


def span_days(facts: dict, spans) -> str:
    """Takes times with a start and an end. Gives their days, such as "from
    31 October 2026 to 25 January 2027"."""
    return join_words([
        f"from {kharmas_days(facts, span)}" for span in spans
    ])


def leo_section(facts: dict) -> dict:
    """Explains Jupiter in Leo, and which wedding dates fall in it."""
    days = facts["wedding_days"]
    inside = [item for item in days if leo_words(facts, item.day)]
    free = [item for item in days if item not in inside]
    count = "No date in twelve months keeps every rule."
    if days:
        count = (
            f"{len(inside)} of your {number_text(len(days), 'wedding date')} "
            f"in twelve months {'falls' if len(inside) == 1 else 'fall'} "
            "in this time."
        )
    paragraphs = [
        "Jupiter comes to Leo about every twelve years. Almanacs call this "
        "time Simhastha Guru. Many families, above all near the Godavari, "
        "hold no wedding in it.",
        f"Jupiter is in Leo {span_days(facts, facts['leo'])}.",
    ]
    if facts["early_leo"]:
        paragraphs.append(
            "The first part of Leo counts most. It runs "
            f"{span_days(facts, facts['early_leo'])}, and Muhurta Chintamani "
            "holds no wedding then in any region. We take 10 points from such "
            "a date and mark it."
        )
    paragraphs.extend([
        "In the rest of Leo the rule closes the time only between the Ganga "
        "and the Godavari, and in a few old lands such as Kalinga and "
        "Gurjara. While the Sun is in Aries, about mid April to mid May, "
        "nobody has to wait.",
        "Many almanacs of today print dates in these months all the same. So "
        "we show them and leave the choice to your family.",
    ])
    when = [f"Jupiter in Leo: {kharmas_days(facts, span)}."
            for span in facts["leo"]]
    if free:
        when.append(
            f"The first date outside it: {date_text(free[0].day)}, "
            f"{hours_text(free[0].window)}."
        )
    return section(
        "jupiter-in-leo", "Jupiter in Leo, a question for both families",
        paragraphs, ["Muhurta Chintamani 1.49 to 1.51"], rewrite=False,
        found=[count], when=when,
        helps=[
            "Ask both families and the priest about Jupiter in Leo first, "
            "because this one answer can move the date by months.",
        ],
    )


def all_dates_section(facts: dict) -> dict:
    """Gives every date that passes, month by month, with its hours, its
    points and its best morning hours."""
    rows = []
    for results in passing_by_month(facts).values():
        for result in results:
            day = result.day.day
            shown = facts["shown"][day]
            morning = "none"
            found = morning_hours(facts, result)
            if found is not None:
                morning = f"{clock(found[0])} to {clock(found[1])}"
            rows.append([
                date_cell(facts, result),
                f"{clock(shown.start)} to {clock(shown.end)}"
                f"{partly_note(facts, result)}",
                str(shown.window.score), morning,
            ])
    count = len(rows)
    return section(
        "all-dates", "Every date that passes",
        [
            f"All {number_text(count, 'date')} that keep every rule, in the "
            "order of the calendar. The ten above come first in our order; "
            "the others are good to know when a date of the ten does not suit "
            "the people you need.",
            "Best hours are the stretch with the most points that day that "
            "keeps 10 minutes from Durmuhurtam and Varjyam for at least 45 "
            "minutes; the table says so where no stretch does. \"Morning "
            "hours\" are the best stretch before 12:30 PM, cut in the same "
            "way, or none.",
        ],
        table={
            "head": ["Date", "Best hours", "Points", "Morning hours"],
            "rows": rows,
        },
        rewrite=False,
    )


def part_line(facts: dict, window: Window, part) -> str:
    """Takes one part of the score. Gives it as a line of a card."""
    piece = window.piece
    points = f"{part.points} of {part.most}"
    if part.key == "star":
        until = moment_text(facts, muhurta.end_of_star(piece))
        return f"Moon in {NAKSHATRAS[piece.star]} until {until}: {points}"
    if part.key == "tithi":
        until = moment_text(facts, muhurta.end_of_tithi(piece))
        return f"{tithi_text(piece.tithi)} until {until}: {points}"
    if part.key == "lagna":
        return f"Lagna {SIGNS[window.lagna]}: {points}"
    if part.key == "weekday":
        return f"{window.start:%A}: {points}"
    if part.key == "tara":
        return tara_line(window, points)
    if part.key == "moon":
        place = window.judgement.moon_place
        if place == 1:
            return f"Moon in your sign: {points}"
        return f"Moon {ordinal(place)} from yours: {points}"
    if part.key == "helper":
        for name in ("Jupiter", "Venus", "Mercury"):
            house = piece.houses[PLANET_NAMES.index(name)]
            if house in (1, 4, 7, 10):
                return f"{name} in house {house}: {points}"
        return f"No helper in an angle: {points}"
    if part.key == "eighth":
        if part.points:
            return f"8th house empty: {points}"
        return f"8th house not empty: {points}"
    if part.points:
        return f"Lagna fits your birth: {points}"
    return f"Lagna from your birth: {points}"


EXTRA_LINES = {
    "abhijit": "Abhijit, midday: 3 extra",
    "venus_rising": "Venus is rising: 3 extra",
    "moon_rising": "The Moon is rising: 3 extra",
    "venus_opposite": "Venus in the 7th: 3 extra",
    "taitila": "Karana Taitila: 3 extra",
    "forenoon": "Early in the day: 3 extra",
    "fourth": "A planet in the 4th: 5 less",
    "seventh": "A planet opposite: 5 less",
    "only_one_month": "Month in one calendar: 5 less",
    "jupiter_in_leo": "Jupiter in early Leo: 10 less",
    "extra_month": "Extra lunar month: 10 less",
    "near_eclipse": "An eclipse is near: 10 less",
}


# What the short words mean. Only those on the cards are explained.
EXTRA_NOTES = {
    "siddhi": "A Siddhi yoga is a pair of weekday and star with a good name "
              "of its own.",
    "abhijit": "Abhijit is the stretch around midday that the books like for "
               "nearly everything, except on a Wednesday.",
    "venus_rising": "Venus in the rising sign is praised for this purpose.",
    "moon_rising": "The Moon in the rising sign is praised for opening a "
                   "shop.",
    "venus_opposite": "Venus opposite the rising sign is praised for treaties.",
    "taitila": "Taitila is the half tithi that the books name for agreements.",
    "forenoon": "Early in the day means the first half of the daylight and "
                "the short stretch after it.",
    "fixed_karana": "The four karanas around the new Moon are used less, so "
                    "they cost 5 points.",
    "fourth": "The 4th house of the hour stands for the home, and the books "
              "like it empty.",
    "seventh": "The 7th house of the hour stands for the partner, and the "
               "books like it empty, also counted from the Moon.",
    "only_one_month": "North and South India name the lunar months "
                      "differently. Where only one of the two calendars has "
                      "the month in the list, 5 points go.",
    "jupiter_in_leo": "Jupiter in the first part of Leo is a time that many "
                      "regions keep free of weddings.",
    "extra_month": "An extra lunar month comes about every third year and is "
                   "used less for starts.",
    "near_eclipse": "The days around an eclipse count a little less.",
    "combust": "A planet near the Sun cannot be seen and counts as resting.",
    "sun_sign": "For a journey the books like the Sun better in other signs.",
}


def extra_notes(facts: dict) -> str:
    """Explains the extras and minuses that stand on the ten cards."""
    used = []
    for choice in facts["search"].choices:
        for name, _ in choice.best.judgement.extras:
            if name not in used:
                used.append(name)
    sentences = []
    for name in EXTRA_NOTES:
        if name in used:
            sentences.append(EXTRA_NOTES[name])
    return " ".join(sentences)


MOON_HALF_NOTE = (
    "The Moon in the 2nd, 5th or 9th sign from yours gives its 10 points "
    "only in the bright half of the month, while it grows. In the dark half "
    "it gives 3."
)


def moon_half_note(facts: dict) -> str:
    """Gives the sentence on the two halves of the month, if a card shows a
    Moon in the 2nd, 5th or 9th sign from the birth Moon.

    Two cards of one report said "Moon 2nd from yours" with 10 points and
    with 3, and the reason stood only in a table four chapters on (30
    December 2026). The reason stands once above the cards: on every such
    card it would be the same line many times.
    """
    for choice in facts["search"].choices:
        if choice.best.judgement.moon_place in muhurta.GOOD_MOON_IF_BRIGHT:
            return MOON_HALF_NOTE
    return ""


def extra_line(choice: Choice, window: Window, name: str) -> str:
    """Takes a plus or a minus. Gives it as a line of a card."""
    day = choice.result.day
    piece = window.piece
    if name == "siddhi":
        kind = muhurta.siddhi_of(day.weekday, piece.star, piece.tithi)
        return f"{kind} yoga: 3 extra"
    if name == "fixed_karana":
        return f"Karana {karana_name(piece.half)}: 5 less"
    if name == "combust":
        return f"{day.combust[0]} near the Sun: 10 less"
    if name == "sun_sign":
        return f"Sun in {SIGNS[piece.sun_sign]}: 10 less"
    return EXTRA_LINES[name]


BREAK_LINES = {
    "sunless": "No sunrise on this date",
    "chaturmas": "It lies in Chaturmas",
    "sun_sign": "The Sun is out of season",
    "lunar_month": "Lunar month not in the list",
    "extra_month": "An extra lunar month",
    "near_eclipse": "An eclipse is near",
    "journey_tara": "Tara not used for journeys",
    "birth_star": "The Moon in your birth star",
    "partner_star": "Moon in the other birth star",
    "partner_place": "Moon 4th or 12th from theirs",
    "siddhi": "Saturday with Rohini",
    "birth_lagna": "Lagna is 8th from birth",
    "points": "Fewer than 50 points",
}


def break_line(choice: Choice, name: str) -> str:
    """Takes a rule that a compromise does not keep. Names it in a few words."""
    window = choice.best
    if name == "star":
        return f"{NAKSHATRAS[window.piece.star]}: not in the list"
    if name == "weekday":
        return f"{window.start:%A}: not in the list"
    if name == "tithi":
        return f"{tithi_name(window.piece.tithi)}: not in the list"
    if name == "lagna":
        return f"Lagna {SIGNS[window.lagna]}: not used"
    if name == "combust":
        return f"{choice.result.day.combust[0]} is near the Sun"
    if name == "moon_place":
        place = ordinal(window.judgement.moon_place)
        return f"Moon {place} from yours"
    return BREAK_LINES[name]


def change_sentences(facts: dict, window: Window) -> list[str]:
    """Says if the star or the tithi changes inside the window."""
    sentences = []
    for before, after in zip(window.pieces, window.pieces[1:]):
        at = local_clock(facts, after.start)
        if before.star != after.star:
            sentences.append(
                f"At {at} the Moon moves from {NAKSHATRAS[before.star]} to "
                f"{NAKSHATRAS[after.star]}. The window stays open."
            )
        if before.tithi != after.tithi:
            sentences.append(
                f"At {at} {tithi_text(before.tithi)} ends and "
                f"{tithi_text(after.tithi)} begins."
            )
    return sentences


def left_out_text(facts: dict, day: Day) -> str:
    """Gives Rahu Kaal, Yamaganda and Gulika of a day in time order."""
    parts = []
    for key, name in PART_NAMES.items():
        start, end = muhurta.part_times(day, key)
        parts.append((
            start,
            f"{name} {local_clock(facts, start)} to {local_clock(facts, end)}",
        ))
    parts.sort()
    return "; ".join(text for _, text in parts)


def second_window_text(facts: dict, choice: Choice) -> str:
    """Says what the second window of a date is: a span that goes on
    without a break, or another time of the day, with the printed times
    that fall inside it. "" without one."""
    if len(choice.windows) < 2:
        return ""
    first, second = choice.windows[:2]
    note = inside_note(facts, choice.result.day, second)
    if muhurta.follows(first, second):
        if second.start > first.start:
            return (
                f"The time runs on without a break until {clock(second.end)}, "
                f"with {SIGNS[second.lagna]} rising and {second.score} points."
                f"{note}"
            )
        return (
            f"Just before it, from {clock(second.start)}, the time is open "
            f"too, with {SIGNS[second.lagna]} rising and {second.score} "
            f"points.{note}"
        )
    start, end, note = other_hours(facts, choice.result.day, second)
    return (
        f"Also possible: {clock(start)} to {clock(end)}, {second.score} "
        f"points, {SIGNS[second.lagna]} rising.{note}"
    )


def date_card(facts: dict, number: int, choice: Choice) -> dict:
    """Takes one of the ten dates. Gives its card with every reason."""
    window = choice.best
    day = choice.result.day
    good = []
    less = []
    for part in window.judgement.parts:
        line = part_line(facts, window, part)
        if part.points == part.most:
            good.append(line)
        else:
            less.append(line)
    for name, points in window.judgement.extras:
        line = extra_line(choice, window, name)
        if points > 0:
            good.append(line)
        else:
            less.append(line)
    not_kept = []
    for name in window.breaks:
        not_kept.append(break_line(choice, name))

    paragraphs = [
        f"Best from {best_hours(facts, choice)}, with {SIGNS[window.lagna]} "
        "rising.",
        *change_sentences(facts, window),
    ]
    second = second_window_text(facts, choice)
    if second:
        paragraphs.append(second)
    morning = morning_line(facts, choice)
    if morning is not None:
        paragraphs.append(
            f"Best morning window: {clock(morning[0])} to "
            f"{clock(morning[1])}, {morning[2]} points."
        )
    paragraphs.append(f"Hours left out that day: {left_out_text(facts, day)}.")
    paragraphs.extend(quiet_lines(facts, choice))
    look = "good"
    if muhurta.level_of(window.score) == "usable":
        look = "steady"
    if choice.is_compromise:
        look = "careful"
    return card(
        f"{number}. {date_text(day.day)}", paragraphs,
        tag=score_words(choice), look=look,
        lists=[
            ("Not kept", not_kept), ("What speaks for it", good),
            ("What gives fewer points", less),
        ],
    )


def date_cards_section(facts: dict) -> dict:
    """Gives one card for each of the ten dates."""
    cards = []
    for number, choice in enumerate(facts["search"].choices, 1):
        cards.append(date_card(facts, number, choice))
    best = best_choice(facts)
    paragraphs = [
        "Each card adds up to the points of that date. The Moon's star can "
        "give 30, the rising sign 20, and the weekday, the tithi, your birth "
        "star and your Moon sign 10 each. The last 10 come from the planets "
        "at that hour.",
        "Small extras can lift a date, and it never goes above 100. If "
        "something changes inside a window, the lower count is used.",
        "Each card also names Durmuhurtam and Varjyam, two times that many "
        "Telugu and Tamil calendars print. Our sources do not close a start "
        "for them, so they take no points. The hours shown keep 10 minutes "
        "from them, as from Rahu Kaal; where the best window leaves less "
        "than 45 minutes, the next window of the day is shown, and a date "
        "without such hours comes after the dates that have them.",
    ]
    if moon_half_note(facts):
        paragraphs.append(moon_half_note(facts))
    if extra_notes(facts):
        paragraphs.append(extra_notes(facts))
    return section(
        "date-cards", "Date by date, with every reason", paragraphs,
        rewrite=False, cards=cards,
        found=[
            f"The first date gets {best.best.judgement.parts[0].points} of 30 "
            f"points for its star and {best.best.judgement.parts[1].points} of "
            "20 for its rising sign.",
        ],
    )


def stars_section(facts: dict) -> dict:
    """Explains the stars that carry the ten dates, each one once."""
    dates = {}
    for choice in sorted(facts["search"].choices, key=choice_date):
        star = choice.best.piece.star
        dates.setdefault(star, []).append(choice_date(choice))
    cards = []
    for star, days in sorted(dates.items(), key=lambda item: -len(item[1])):
        names = []
        for day in days:
            names.append(f"{day.day} {day:%B}")
        level = star_level(facts, star)
        cards.append(card(
            NAKSHATRAS[star],
            [
                STAR_NOTES[NAKSHATRAS[star]],
                f"On your list: {join_words(names)}.",
            ],
            tag=LEVEL_WORDS[level],
            look={"good": "good", "fair": "steady", "none": "careful"}[level],
        ))
    most = max(len(days) for days in dates.values())
    leaders = []
    for item, (star, days) in zip(cards, sorted(
        dates.items(), key=lambda item: -len(item[1])
    )):
        if len(days) == most:
            leaders.append(item["title"])
    if most == 1:
        often = "Each of your dates has a star of its own."
    elif len(leaders) == 1:
        often = f"{leaders[0]} comes most often here, with {most} dates."
    else:
        often = (
            f"{join_words(leaders)} come most often here, with {most} dates "
            "each."
        )
    return section(
        "date-stars", "The stars on your list",
        [
            "The Moon needs about a day to cross one of the 27 stars. In the "
            "old view it lends that star's manner to whatever begins under it. "
            f"{often}",
        ],
        [f"Star list: {facts['lists'].star_source}",
         "The seven kinds of stars: Muhurta Chintamani 2.2 to 2.8"],
        rewrite=False, cards=cards,
        found=[
            f"{number_text(len(cards), 'different star')} "
            f"{'carries' if len(cards) == 1 else 'carry'} the dates on your "
            "list.",
        ],
        helps=[
            "If two dates seem equal to you, let the character of the star "
            "decide.",
        ],
    )


def occasion_section(facts: dict) -> dict:
    """Says what the old books look at for this activity."""
    occasion = facts["occasion"]
    return section(
        "occasion", f"What the old books say about {occasion.list_name}",
        list(occasion.old),
        [
            occasion.basis,
            f"Weekdays: {facts['lists'].weekday_source}",
            f"Rising signs: {facts['lists'].lagna_source}",
        ],
        helps=list(occasion.helps),
    )


# --- Sections for one activity only ------------------------------------------

def new_home_choices(search: Search) -> list[tuple[bool, Choice]]:
    """Takes the search for a newly built home. Gives up to ten dates that
    keep every rule as (is in Kharmas, date), those outside it first."""
    found = []
    for result in search.days:
        if result.windows:
            choice = Choice(result, result.windows)
            found.append((
                is_kharmas(search.activity, choice.best.piece.sun_sign),
                choice,
            ))
    found.sort(key=lambda item: (
        item[0], muhurta.window_order(item[1].best)
    ))
    return found[:muhurta.MOST_DATES]


def new_home_section(facts: dict) -> dict:
    """Gives the dates under the stricter rule for a newly built home."""
    search = facts["new_home"]
    place = search.place
    rows = []
    for waits, choice in new_home_choices(search):
        rows.append([
            date_text(choice_date(choice)) + (" (in Kharmas)" if waits else ""),
            hours_text(choice.best), score_words(choice),
        ])
    first = search.days[0].day.day
    spans = muhurta.season_spans("new home", place, first, 400)
    season = []
    for start, end in spans[:2]:
        season.append(f"Open: {plain_date(start)} to {plain_date(end)}.")
    opening = (
        "The books are stricter about a house that nobody has lived in. The "
        "Sun has to be on its northern course, fewer lunar months are allowed, "
        "and Jupiter and Venus have to stand clear of the Sun."
    )
    if rows:
        result = (
            f"Under this rule {number_text(search.standard, 'date')} "
            f"{'passes' if search.standard == 1 else 'pass'} in these 90 days. "
            "If your home is new, choose from this table instead of the ten "
            "dates above."
        )
    else:
        result = (
            "Under this rule no date passes in these 90 days. The season for "
            "new buildings is closed or too short. If your home is new, the "
            "list above is only a second best."
        )
    table = None
    if rows:
        table = {"head": ["Date", "Hours", "Points"], "rows": rows}
    return section(
        "new-home", "If your home is newly built", [opening, result],
        ["New and older homes: Muhurta Chintamani 13.1 and 13.2"],
        table=table, rewrite=False,
        found=["The ten dates above are for a rented, older or repaired "
               "home."],
        when=season or ["The season for new homes does not open within 400 "
                        "days."],
    )


def direction_section(facts: dict) -> dict:
    """Gives the old rule about directions for the ten dates of a journey."""
    rows = []
    for choice in sorted(facts["search"].choices, key=choice_date):
        day = choice_date(choice)
        rows.append([
            date_text(day), muhurta.DIRECTIONS[day.weekday()],
        ])
    first = best_choice(facts)
    side = muhurta.DIRECTIONS[choice_date(first).weekday()]
    return section(
        "direction", "Which way are you going?",
        [
            "An old rule called disha shula matches each weekday with one "
            "direction that is not its favourite. We did not ask where you are "
            "going, so this rule took no points away. You can check it here "
            "yourself.",
            "The books do not apply it to a trip that ends on the same day, "
            "and for directions in between, such as south-east, we would leave "
            "it aside.",
        ],
        ["Direction rule: Muhurta Chintamani 11.10, day trips 11.80 to 11.81"],
        table={"head": ["Date", "Less suited direction"], "rows": rows},
        rewrite=False,
        found=[
            f"Your first date is a {choice_date(first):%A}. Its less suited "
            f"direction is {side.lower()}.",
        ],
        helps=[
            f"If your road leads {side.lower()}, take the next date of the "
            "list with another weekday.",
        ],
    )


def tara_name(birth_star: int, star: int) -> str:
    """Takes a birth star and the star of a day. Gives its tara: "Kshema"."""
    tara, _ = muhurta.tara_of(birth_star, star)
    return muhurta.TARAS[tara - 1]


def both_stars_text(facts: dict) -> str:
    """Says for whose birth star the wedding dates were checked."""
    partner = facts["partner"]
    if partner is None:
        return (
            f"They were checked for your birth star, {facts['birth_star']}, "
            "and your Moon sign only, because the other birth star was not "
            "given. For the other person some of them may fall away."
        )
    return (
        f"They were checked for both of you: for your birth star, "
        f"{facts['birth_star']}, and for the other one, "
        f"{NAKSHATRAS[partner.star]} with the Moon in {SIGNS[partner.sign]}. "
        "On none of them does the tara or the Moon sign close the day for "
        "either of you, and the Moon stands in neither birth star."
    )


def wedding_year_section(facts: dict) -> dict:
    """Gives every wedding date of the next twelve months, for both people
    if the other birth star is known."""
    days = facts["wedding_days"]
    partner = facts["partner"]
    head = ["Date", "Open hours", "Star of the day"]
    if partner is not None:
        head.append("Your tara and the other")
    rows = []
    for item in days:
        star = item.window.piece.star
        row = [
            date_text(item.day), hours_text(item.window), NAKSHATRAS[star],
        ]
        mark = leo_words(facts, item.day)
        if mark:
            row[0] += f" ({mark})"
        if partner is not None:
            own = tara_name(facts["search"].person.star, star)
            row.append(f"{own}, {tara_name(partner.star, star)}")
        rows.append(row)
    heading = "Twelve months of wedding dates"
    if partner is not None:
        heading = "Twelve months of dates for both of you"
    paragraphs = [
        "A wedding is often planned further ahead than 90 days. This list "
        "has every date of the next twelve months that keeps all rules.",
        both_stars_text(facts),
        "The hours are the whole open stretch between sunrise and sunset. "
        "For the ten dates above, the hours shown there also stay clear of "
        "Durmuhurtam and Varjyam where that is possible.",
    ]
    if partner is not None:
        paragraphs.append(
            "The points of the ten dates count your own birth star. The "
            "other birth star has no points here: it opens a date or closes "
            "it."
        )
    if not days:
        paragraphs[0] = (
            "A wedding is often planned further ahead than 90 days, so we "
            "looked at the next twelve months too. No date in them keeps "
            "every rule between sunrise and sunset. That says nothing about "
            "the two of you: a priest also looks at the evening and may weigh "
            "one rule less."
        )
        del paragraphs[2]
    paragraphs.extend(marriage_age_lines(
        facts["book"]["born"], facts["book"]["day"],
        "Choose the date with that in mind.",
    ))
    when = []
    for item in days[:3]:
        when.append(
            f"Keeps every rule: {date_text(item.day)}, "
            f"{hours_text(item.window)}."
        )
    table = None
    if rows:
        table = {"head": head, "rows": rows}
    return section(
        "wedding-year", heading, paragraphs,
        ["Both people are read together: Muhurta Chintamani 6.12",
         "Tara: Muhurta Chintamani 4.11 to 4.13"],
        table=table, rewrite=False,
        found=[
            f"{number_text(len(days), 'date')} in twelve months "
            f"{'keeps' if len(days) == 1 else 'keep'} every rule.",
        ],
        when=when or ["No date within twelve months."],
        helps=[
            "Ask for the hall and the priest for two of these dates, so that "
            "one of them can fall through.",
        ],
    )


def priest_section(facts: dict) -> dict:
    """Lists what a priest looks at and this search does not."""
    first = facts["search"].days[0].day.day
    spans = muhurta.season_spans(
        "wedding", facts["search"].place, first, 400
    )
    season = []
    for start, end in spans[:3]:
        season.append(f"{plain_date(start)} to {plain_date(end)}.")
    opening = (
        "This list knows one of two people. A priest compares the date "
        "with both birth stars and both Moon signs, so some of these dates "
        "may fall away, and that is as it should be."
    )
    if facts["partner"] is not None:
        opening = (
            "This list knows both birth stars and both Moon signs. A priest "
            "reads the two full charts, so some of these dates may still "
            "fall away, and that is as it should be."
        )
    return section(
        "priest", "For the talk with your family priest",
        [
            opening,
            "Not checked here: the place of Jupiter and the Sun from both "
            "Moons, the finer faults that the old chapter on weddings lists, "
            "and the customs of your family and region. Evening and night "
            "hours were not searched either, although many weddings take place "
            "then.",
            "Some books leave out the birth star only for a first-born son or "
            "daughter. We did not ask, so it is left out for everybody. If you "
            "are a later-born child, your priest may add such a day.",
            "A wedding date is a joyful detail. The free choice of both people "
            "comes first.",
        ],
        ["Wedding rules used: Muhurta Chintamani 6.12 to 6.14, 6.55 and 6.67",
         "Season: the Sun's sign, and Jupiter and Venus clear of the Sun",
         "Chaturmas is left out by custom, as in most almanacs"],
        rewrite=False,
        found=["The stretches below are the open wedding seasons, by the Sun's "
               "sign, Chaturmas, Jupiter and Venus."],
        when=season or ["No open season within 400 days."],
        helps=[
            "Bring the birth details of both people to the talk, with the "
            "exact times.",
        ],
    )


BREAK_SENTENCES = {
    "sunless": "On some dates the Sun does not both rise and set in the city. "
               "The hours from 6 AM to 6 PM then stand in for the day.",
    "sun_sign": "The Sun is in a sign that this tradition keeps free of such "
                "starts. This is the largest step away from the rules, because "
                "it concerns the whole season.",
    "chaturmas": "Chaturmas runs, the four months from Devshayani to "
                 "Devutthana Ekadashi. By custom weddings wait until it is "
                 "over, though some regions marry in Shravana.",
    "lunar_month": "The lunar month is not one of those named for this. "
                   "Regions differ about months, so an elder may know whether "
                   "your family minds.",
    "extra_month": "An extra lunar month is running, which comes about every "
                   "third year. Many families wait until it is over.",
    "combust": "Jupiter or Venus stands close to the Sun and cannot be seen. "
               "The books wait until the planet appears again.",
    "near_eclipse": "An eclipse that can be seen from the city is only a few "
                    "days away.",
    "star": "The Moon's star is in none of our lists for this. The star is not "
            "bad. It is simply used for other work.",
    "journey_tara": "The star of the day is one of the four that the books do "
                    "not use when a person sets out.",
    "birth_star": "The Moon is in your own birth star, which the strict rule "
                  "leaves out.",
    "moon_place": "The Moon is in the 4th or 12th sign from your own, and the "
                  "commentaries prefer another place.",
    "partner_star": "The Moon is in the birth star of the other person, "
                    "which the strict rule leaves out.",
    "partner_place": "The Moon is in the 4th or 12th sign from the other "
                     "person's Moon, and the commentaries prefer another "
                     "place.",
    "siddhi": "Saturday together with Rohini is an exception in the books: "
              "good for many things, but not for setting out.",
    "weekday": "The weekday is not one of the traditional days for this. For "
               "people with a full calendar this is often the easiest rule to "
               "bend.",
    "tithi": "The tithi is not on the list for this activity, though it is not "
             "one of the empty ones.",
    "lagna": "The rising sign is not used for this. If a better sign rises an "
             "hour later, another rule closes that time.",
    "birth_lagna": "The rising sign is the 8th from your Moon sign or from "
                   "your lagna. The books choose another hour if there is one.",
    "points": "Every rule is kept, but too many of them only just. The date "
              "stays below 50 points.",
}


def compromise_section(facts: dict) -> dict:
    """Says openly which rules the compromises do not keep."""
    help_line = (
        "Ask yourself whether the plan could wait for a date that keeps every "
        "rule. If it cannot, take a compromise with a light heart."
    )
    if facts["activity"] == "wedding":
        help_line = (
            "Show the compromises to your priest as what they are. Many "
            "families prefer to wait for a date that keeps every rule."
        )
    reasons = []
    names = []
    when = []
    for choice in facts["search"].choices:
        if not choice.is_compromise:
            continue
        names.append(choice)
        for name in choice.best.breaks:
            if name not in reasons:
                reasons.append(name)
        if len(when) < 4:
            when.append(
                f"Compromise: {date_text(choice_date(choice))}, "
                f"{best_hours(facts, choice)}."
            )
    sentences = []
    for name in reasons:
        sentences.append(BREAK_SENTENCES[name])
    found_line = f"{len(names)} dates on your list are marked as compromises."
    if len(names) == 1:
        found_line = "1 date on your list is marked as a compromise."
    return section(
        "compromises", "What the compromises leave aside",
        [
            "A compromise keeps all general rules: the tithi is not empty, "
            "Vishti is not running, and neither your birth star nor your Moon "
            "sign closes the day. What it "
            "does not keep is at least one of the lists made for this "
            "activity.",
            *sentences,
            "Compromises are sorted by how much they leave aside, and then by "
            "points. The weight of each rule is our own choice.",
        ],
        rewrite=False,
        found=[found_line],
        when=when,
        helps=[help_line],
    )


def dates_chapter(facts: dict) -> list[dict]:
    """Gives all sections about the ten dates."""
    sections = [
        dates_section(facts), date_cards_section(facts), stars_section(facts),
        occasion_section(facts),
    ]
    if facts["activity"] == "home":
        sections.append(new_home_section(facts))
    if facts["activity"] == "journey":
        sections.append(direction_section(facts))
    if facts["activity"] == "wedding":
        sections.append(wedding_year_section(facts))
        if facts["leo"]:
            sections.append(leo_section(facts))
        sections.append(priest_section(facts))
    if facts["search"].choices[-1].is_compromise:
        sections.append(compromise_section(facts))
    if facts["kharmas"]:
        sections.append(kharmas_section(facts))
    if passing_by_month(facts):
        sections.append(all_dates_section(facts))
    return chapter(DATES, sections)


# --- Chapter: the five limbs -------------------------------------------------

def names_of(numbers: tuple[int, ...], names: tuple) -> str:
    """Takes numbers and a list of names. Gives the names as one text."""
    words = []
    for number in numbers:
        words.append(names[number])
    return join_words(words)


def tithi_section(facts: dict) -> dict:
    """Explains the lunar day, the first limb."""
    search = facts["search"]
    lists = facts["lists"]
    rows = []
    for group, numbers in muhurta.TITHI_GROUPS.items():
        good = []
        fair = []
        for number in numbers:
            for tithi, half in ((number, "bright"), (number + 15, "dark")):
                level = level_in(tithi, lists.good_tithis, lists.fair_tithis)
                name = f"{half} {number}"
                if tithi == 15:
                    name = "full Moon"
                if level == "good":
                    good.append(name)
                elif level == "fair":
                    fair.append(name)
        rows.append([
            group, TITHI_NOTES[group], ", ".join(good) or "none",
            ", ".join(fair) or "none",
        ])
    empty = len(closed_dates(search, "empty_tithi"))
    moons = []
    for moon in sky.moon_days(
        ephemeris.moment_from_julian_day(search.days[0].day.sunrise),
        ephemeris.moment_from_julian_day(search.days[-1].day.sunset),
    ):
        moment = moon.moment.astimezone(ZoneInfo(facts["zone"]))
        moons.append(
            f"{capital(moon.kind).replace('moon', 'Moon')}: "
            f"{plain_date(moment.date())}, "
            f"{clock(moment)}."
        )
    tithi = best_choice(facts).best.piece.tithi
    return section(
        "limb-tithi", "Tithi, the lunar day",
        [
            "A tithi is the time in which the Moon gains 12 degrees on the "
            "Sun. There are 30 of them in a lunar month: 15 in the bright "
            "half, while the Moon grows, and 15 in the dark half.",
            "The books sort them into five groups. The 4th, 9th and 14th are "
            "called Rikta, empty, and no list uses them for a beginning. The "
            "day of the new Moon is kept free as well.",
            f"Your best date has {tithi_text(tithi)}. A printed almanac gives "
            "the tithi of sunrise to the whole day. We look at the hour "
            "itself, so the two can differ.",
        ],
        [f"For this activity: {lists.tithi_source}"],
        table={
            "head": ["Group", "Stands for", "First choice", "Allowed"],
            "rows": rows,
        },
        rewrite=False,
        found=[
            f"An empty tithi closes some or all daylight on "
            f"{number_text(empty, 'date')} out of 90.",
        ],
        when=moons[:4],
        helps=[
            "For a small daily start that needs no search, the bright half of "
            "the month is the simple rule of thumb.",
        ],
    )


def vara_section(facts: dict) -> dict:
    """Explains the weekday, the second limb."""
    lists = facts["lists"]
    counts = [0] * 7
    for choice in facts["search"].choices:
        counts[choice_date(choice).weekday()] += 1
    rows = []
    for weekday in range(7):
        level = level_in(weekday, lists.good_weekdays, lists.fair_weekdays)
        planet, note = WEEKDAY_NOTES[weekday]
        if level != "none" and weekday == 1:
            note = "plenty of push for setting out"
        rows.append([
            WEEKDAYS[weekday][0], capital(planet), note, LEVEL_WORDS[level],
            str(counts[weekday]),
        ])
    good = names_of(lists.good_weekdays, tuple(row[0] for row in rows))
    leaders = []
    for weekday in range(7):
        if counts[weekday] == max(counts):
            leaders.append(WEEKDAYS[weekday][0])
    if len(leaders) == 1:
        often = (
            f"Among your ten dates {leaders[0]} comes most often, "
            f"{number_text(max(counts), 'time')}."
        )
    else:
        often = (
            f"Among your ten dates {join_words(leaders)} come most often, "
            f"{number_text(max(counts), 'time')} each."
        )
    return section(
        "limb-vara", "Vara, the weekday",
        [
            "Each weekday belongs to a planet and runs from sunrise to "
            f"sunrise. For this purpose the first choices are {good}.",
            f"{often} The weekday gives 10 points at most, so a fine star on "
            "an ordinary weekday can still win.",
        ],
        [f"List of weekdays: {lists.weekday_source}"],
        table={
            "head": ["Weekday", "Planet", "Manner", "For this", "Your dates"],
            "rows": rows,
        },
        rewrite=False,
    )


def nakshatra_section(facts: dict) -> dict:
    """Explains the star of the Moon, the third limb."""
    lists = facts["lists"]
    rest = []
    for star in range(27):
        if star_level(facts, star) == "none":
            rest.append(star)
    good = names_of(lists.good_stars, NAKSHATRAS)
    fair = "There is no second list for this activity."
    if lists.fair_stars:
        fair = f"Allowed: {names_of(lists.fair_stars, NAKSHATRAS)}."
    hours = 0
    total = 0
    for result in facts["search"].days:
        for piece in result.day.pieces:
            length = piece.end - piece.start
            total += length
            if star_level(facts, piece.star) == "good":
                hours += length
    share = round(hours / total * 100)
    kinds = []
    for kind, stars in muhurta.STAR_KINDS.items():
        inside = 0
        for star in stars:
            if star in lists.good_stars:
                inside += 1
        if inside:
            kinds.append(f"{inside} of the {len(stars)} {kind} ones")
    return section(
        "limb-star", "Nakshatra, the star of the Moon",
        [
            "This limb weighs most in our count, 30 of 100 points, because the "
            "old lists for single activities are first of all lists of stars.",
            f"First choices: {good}. {fair}",
            f"The remaining {len(rest)} stars are not used here: "
            f"{names_of(tuple(rest), NAKSHATRAS)}. Most of them have other "
            "work in the tradition.",
            f"By their kind, the first choices are {join_words(kinds)}. The "
            "kinds are explained with the stars of your dates.",
        ],
        [f"List of stars: {lists.star_source}"],
        rewrite=False,
        found=[
            f"In these 90 days the Moon stands in a first-choice star during "
            f"{share}% of the daylight.",
        ],
    )


def span_rows(facts: dict, spans: list[tuple], most: int) -> list[list[str]]:
    """Takes spans in daylight. Gives rows with the date and the hours."""
    rows = []
    for start, end in spans:
        if (end - start) * 24 < 0.5 or len(rows) == most:
            continue
        day = muhurta.local_time(start, facts["zone"]).date()
        rows.append([
            date_text(day),
            f"{local_clock(facts, start)} to {local_clock(facts, end)}",
        ])
    return rows


def yoga_section(facts: dict) -> dict:
    """Explains the yoga of Sun and Moon, the fourth limb."""
    rows = []
    for number, name in ((17, "Vyatipata"), (27, "Vaidhriti")):
        spans = rule_spans(facts, lambda piece: piece.yoga == number)
        for row in span_rows(facts, spans, 6):
            rows.append([*row, name])
    rows.sort(key=lambda row: datetime.strptime(row[0], "%A, %d %B %Y"))
    dates = len(closed_dates(facts["search"], "yoga"))
    best = best_choice(facts).best.piece
    partly = []
    for number, sixtieths in muhurta.YOGA_LEFT_OUT.items():
        if sixtieths < 60:
            partly.append(YOGAS[number - 1])
    table = None
    when = []
    if rows:
        table = {"head": ["Date", "Hours in daylight", "Yoga"], "rows": rows}
        when = [f"Next to leave out: {rows[0][0]}, {rows[0][1]}."]
    return section(
        "limb-yoga", "Yoga, the sum of Sun and Moon",
        [
            "Add the places of the Sun and the Moon, divide the circle by 27, "
            "and you have the yoga of the hour. It has nothing to do with "
            "exercises, and little with the yogas of a birth chart.",
            "Two of the 27, Vyatipata and Vaidhriti, are left out from start "
            f"to end. Of {join_words(partly)} only the first part is left out, "
            "from a twentieth up to one half. All others are free.",
            f"Your best date has the yoga {YOGAS[best.yoga - 1]}, in a part "
            "that is free.",
        ],
        ["Yogas: Muhurta Chintamani 1.34 to 1.35"],
        table=table, keep=[YOGAS[best.yoga - 1]],
        found=[
            "A yoga closes some or all daylight on "
            f"{number_text(dates, 'date')} out of 90.",
        ],
        when=when,
    )


def karana_section(facts: dict) -> dict:
    """Explains the half tithi, the fifth limb, with Vishti."""
    spans = rule_spans(
        facts, lambda piece: piece.half in muhurta.VISHTI_HALVES
    )
    rows = span_rows(facts, spans, 10)
    best = best_choice(facts).best.piece
    table = None
    when = []
    if rows:
        table = {"head": ["Date", "Vishti in daylight"], "rows": rows}
        when = [f"Next Vishti in daylight: {rows[0][0]}, {rows[0][1]}."]
    return section(
        "limb-karana", "Karana, half a lunar day",
        [
            "Each tithi has two halves, and each half is a karana. Seven names "
            "take turns through the month, and four more come only once, "
            "around the new Moon.",
            "One of the seven is Vishti, also called Bhadra. It comes eight "
            "times in a lunar month and lasts about half a day. The books keep "
            "it free of all good beginnings, so we do too. Some almanacs allow "
            "parts of it. We chose the simple, strict rule.",
            f"In your best window the karana is {karana_name(best.half)}.",
        ],
        ["Vishti: Muhurta Chintamani 1.34 and 1.43",
         "The four single karanas: Kalaprakasika, chapter 33"],
        table=table, keep=["Vishti", karana_name(best.half)],
        found=[
            f"Vishti touches the daylight of {number_text(len(spans), 'date')} "
            "in these 90 days.",
        ],
        when=when,
        helps=[
            "Use a Vishti morning for sorting, cleaning or a difficult phone "
            "call. Nothing speaks against ordinary work.",
        ],
    )


def lagna_stays(facts: dict) -> list[tuple[int, float, float]]:
    """Gives the rising signs of the golden day, with start and end."""
    stays = []
    for piece in best_choice(facts).result.day.pieces:
        if stays and stays[-1][0] == piece.lagna:
            stays[-1] = (piece.lagna, stays[-1][1], piece.end)
        else:
            stays.append((piece.lagna, piece.start, piece.end))
    return stays


def lagna_section(facts: dict) -> dict:
    """Explains the rising sign, which decides the hour."""
    rows = []
    for sign, start, end in lagna_stays(facts):
        rows.append([
            SIGNS[sign],
            f"{local_clock(facts, start)} to {local_clock(facts, end)}",
            LAGNA_NOTES[SIGNS[sign]], LEVEL_WORDS[lagna_level(facts, sign)],
        ])
    good = names_of(facts["lists"].good_lagnas, SIGNS)
    window = best_choice(facts).best
    return section(
        "limb-lagna", "The rising sign decides the hour",
        [
            "The five limbs choose the day. The lagna, the sign that rises in "
            "the east, chooses the hour, because it changes about every two "
            "hours. In our count it is worth 20 points.",
            f"First choices for this purpose: {good}. The table shows which "
            "signs rise during the daylight of your best date.",
            "At the same moment we look at the planets. A helpful planet in "
            "the 1st, 4th, 7th or 10th house of the hour gives 4 points, an "
            "empty 8th house 3. Three more come if the rising sign is the 3rd, "
            "6th, 10th or 11th from your own Moon sign or lagna.",
        ],
        [f"Rising signs: {facts['lists'].lagna_source}",
         "Planets of the hour: Kalaprakasika p.198, Muhurta Chintamani 2.44"],
        table={"head": ["Sign", "Rises", "Manner", "For this"], "rows": rows},
        rewrite=False,
        found=[
            f"{sign_name(SIGNS[window.lagna])} rises during your best window.",
        ],
        when=[
            "A rising sign comes about four minutes earlier every day. So do "
            "not carry the hours of one date over to another.",
        ],
    )


def parts_section(facts: dict) -> dict:
    """Gives Rahu Kaal, Yamaganda and Gulika for one week in the city."""
    best = choice_date(best_choice(facts))
    days = facts["search"].days
    place = (best - days[0].day.day).days
    first = min(max(place - 3, 0), len(days) - 7)
    rows = []
    for result in days[first:first + 7]:
        row = [f"{result.day.day:%a}, {result.day.day.day} "
               f"{result.day.day:%B}"]
        for key in PART_NAMES:
            start, end = muhurta.part_times(result.day, key)
            row.append(
                f"{local_clock(facts, start)} to {local_clock(facts, end)}"
            )
        rows.append(row)
    return section(
        "limb-hours", "Rahu Kaal, Yamaganda and Gulika",
        [
            "Daylight is cut into eight equal parts. On each weekday one part "
            "belongs to Rahu, one to Yama and one to Gulika, and beginnings "
            "are kept out of them. They close hours, never a whole day.",
            "Yamaganda and Gulika are in the old texts. Rahu Kaal, the most "
            "famous of the three, is South Indian and modern practice. We "
            "found it only in a footnote and in a book from 1948. We leave it "
            "out all the same, because most people expect it.",
            "One old book finds Gulika harmless for trade and for opening a "
            "house. Leaving it out costs little, so we stay on the careful "
            "side.",
        ],
        ["Yamaganda and Gulika: Kalaprakasika pp.175-176",
         "Rahu Kaal: footnote there, and Raman p.199 (modern)"],
        table={
            "head": ["Day", *PART_NAMES.values()], "rows": rows,
        },
        rewrite=False,
        found=["The table covers the week around your best date, in the "
               "city's own time."],
        helps=[
            "What has already begun may simply go on through these hours. The "
            "rule is only about the first step.",
        ],
    )


def eclipse_lines(facts: dict) -> list[str]:
    """Gives the eclipses that can be seen from the city in these 90 days."""
    search = facts["search"]
    first = search.days[0].day
    last = search.days[-1].day
    place = search.place
    found = {}
    for day in (first.sunrise, last.sunrise):
        for kind, middle in muhurta.eclipses_seen(
            day // 64 * 64 - 10, place.latitude, place.longitude
        ):
            if first.sunrise - 7 <= middle <= last.sunset + 3:
                found[round(middle, 2)] = (kind, middle)
    lines = []
    for kind, middle in sorted(found.values(), key=lambda item: item[1]):
        local = muhurta.local_time(middle, facts["zone"])
        lines.append(
            f"{capital(kind)} eclipse seen from your city: "
            f"{plain_date(local.date())}, {clock(local)}."
        )
    return lines


def slow_section(facts: dict) -> dict:
    """Says what the slow conditions were: season, Jupiter, Venus, eclipses."""
    activity = facts["activity"]
    search = facts["search"]
    when = []
    for change in sky.sign_changes(
        "Sun", ephemeris.moment_from_julian_day(search.days[0].day.sunrise),
        ephemeris.moment_from_julian_day(search.days[-1].day.sunset),
    ):
        local = change.moment.astimezone(ZoneInfo(facts["zone"]))
        when.append(
            f"The Sun enters {sign_name(SIGNS[change.sign_index])}: "
            f"{plain_date(local.date())}, {clock(local)}."
        )
    when.extend(eclipse_lines(facts))

    combust = {"Jupiter": 0, "Venus": 0}
    extra_days = 0
    for result in search.days:
        for name in result.day.combust:
            combust[name] += 1
        if result.day.pieces and result.day.pieces[0].extra_month:
            extra_days += 1
    found = []
    for name, number in combust.items():
        if number:
            found.append(
                f"{name} is close to the Sun, or within three days of it, on "
                f"{number_text(number, 'date')} out of 90."
            )
    if not found:
        found.append("Jupiter and Venus both stay clear of the Sun on all 90 "
                     "dates.")
    if extra_days:
        found.append(
            f"An extra lunar month covers {number_text(extra_days, 'date')}."
        )
    effect = {
        "wedding": "For a wedding such days do not pass at all.",
        "journey": "For a journey such a day loses 10 points.",
        "study": "For the start of learning such a day loses 10 points.",
        "home": "For a rented or older home the books drop this rule. For a "
                "new building it counts in full.",
    }.get(activity, "The verse does not name your activity, so no points were "
                    "taken away for it here.")
    paragraphs = [
        "Some conditions last for weeks. Jupiter and Venus are the two "
        "planets of good beginnings. When one of them stands too close to the "
        f"Sun to be seen, the books hold back certain starts. {effect}",
        "On the day on which the Sun enters a new sign, 6 hours and 24 minutes "
        "before and after that moment are kept free. The day of an eclipse is "
        "left out if the eclipse can be seen from your city.",
    ]
    if facts["lists"].season_source:
        paragraphs.append(
            f"Your activity also has a season of its own, after "
            f"{facts['lists'].season_source}. Dates outside it do not pass."
        )
    own_words = ()
    if facts["saturn"]:
        # The name is explained here only, in this one sentence.
        own_words = ("Sade Sati",)
        paragraphs.append(
            "Saturn is passing through the signs around your Moon sign in "
            "these months, the stretch many families call Sade Sati. The "
            "muhurta books do not close any start for it, and this report "
            "does not either."
        )
    return section(
        "limb-slow", "Season, Jupiter, Venus and eclipses", paragraphs,
        ["Jupiter and Venus near the Sun: Muhurta Chintamani 1.46 to 1.47",
         "Eclipses: Muhurta Chintamani 1.32",
         "The Sun's change of sign: Raman p.30 (modern)"],
        rewrite=False, found=found, when=when, own_words=own_words,
    )


def limbs_chapter(facts: dict) -> list[dict]:
    """Gives all sections about the almanac."""
    return chapter(LIMBS, [
        tithi_section(facts), vara_section(facts), nakshatra_section(facts),
        yoga_section(facts), karana_section(facts), lagna_section(facts),
        parts_section(facts), slow_section(facts),
    ])


# --- Chapter: the birth star -------------------------------------------------

def tara_stars(facts: dict, tara: int) -> list[int]:
    """Takes a tara. Gives its three stars, the first round first."""
    birth = facts["search"].person.star
    return [(birth + tara - 1 + 9 * turn) % 27 for turn in range(3)]


def tara_section(facts: dict) -> dict:
    """Gives the table of the nine taras from the birth star."""
    counts = {}
    for choice in facts["search"].choices:
        tara = choice.best.judgement.tara
        counts[tara] = counts.get(tara, 0) + 1
    rows = []
    for number, name in enumerate(muhurta.TARAS, 1):
        stars = names_of(tuple(tara_stars(facts, number)), NAKSHATRAS)
        points = f"{muhurta.tara_points(number)} points"
        if number in muhurta.CLOSED_TARAS:
            points = "closed, or 4 points"
        if facts["activity"] == "journey":
            if number in muhurta.JOURNEY_TARAS:
                points = "not for journeys"
        rows.append([
            f"{number} {name}", stars, TARA_NOTES[number][0], points,
            str(counts.get(number, 0)),
        ])
    supporting = 0
    for tara in muhurta.GOOD_TARAS:
        supporting += counts.get(tara, 0)
    total = len(facts["search"].choices)
    activity_text = (
        "The books are softer in the second and third round. In the second, "
        "only one quarter of such a star is closed, and in the third none. It "
        "then gives 4 points instead of 10."
    )
    if facts["activity"] == "journey":
        activity_text = (
            "For a journey the books are strict in all three rounds. Your own "
            "star and these three are not used for setting out at all."
        )
    return section(
        "tara", f"Nine steps from {facts['birth_star']}",
        [
            f"This is the part that makes the dates yours. Count from "
            f"{facts['birth_star']}, your birth star, to the star of the day. "
            "Every step has a name, and after nine steps the names begin "
            "again. Three rounds make up the 27 stars.",
            "Five of the nine taras support you: Sampat, Kshema, Sadhaka, "
            "Maitra and Atimaitra. The first, Janma, is your own star again. "
            "The other three, Vipat, Pratyari and Vadha, are not used for a "
            f"start in the first round. {activity_text}",
            f"Of the {total} dates on your list, "
            f"{'all ' if supporting == total else ''}{supporting} "
            f"{'falls' if supporting == 1 else 'fall'} on a supporting tara."
            f"{later_round_text(facts)} The section after the cards shows "
            "which dates your birth star changed.",
        ],
        ["Tarabala: Muhurta Chintamani 4.11 to 4.13",
         "Its quarters: the commentary Piyushadhara on 4.13"],
        table={
            "head": ["Tara", "Stars", "In plain words", "Points", "Your dates"],
            "rows": rows,
        },
        found=[
            f"Your Moon was in {facts['birth_star']} at birth, star number "
            f"{facts['search'].person.star + 1} of 27.",
        ],
        when=good_tara_lines(facts),
        helps=[
            "Learn the names of your five supporting taras. With any almanac "
            "you can then check a day yourself in a minute.",
        ],
    )


def later_round_text(facts: dict) -> str:
    """Counts the ten dates on a 3rd, 5th or 7th tara in its second or third
    round, which the books allow with fewer points. Gives " ..." or ""."""
    later = 0
    for choice in facts["search"].choices:
        judgement = choice.best.judgement
        if judgement.tara in muhurta.CLOSED_TARAS and judgement.cycle > 1:
            later += 1
    if not later:
        return ""
    verb = "stands" if later == 1 else "stand"
    return (
        f" {number_text(later, 'date')} {verb} on Vipat, Pratyari or Vadha "
        "in a later round, which the books allow with 4 points."
    )


def closed_reason(facts: dict, day: Day, window: Window) -> str:
    """Says in at most 30 letters which rule of the birth star or the birth
    Moon closes a window that the sky leaves open: "Moon 8th from yours".

    Short, because the same rule comes back on several dates and longer
    lines may stand only twice in a book.
    """
    search = facts["search"]
    person = search.person
    for piece in window.pieces:
        tara, cycle = muhurta.tara_of(person.star, piece.star)
        rules = muhurta.closed_by(person, day, piece)
        if "moon" in rules:
            return "Moon 8th from yours"
        if "tara" in rules:
            return f"tara {muhurta.TARAS[tara - 1]}, round {cycle}"
        breaks = muhurta.judge(search.activity, person, day, piece).breaks
        if "birth_star" in breaks:
            return "Moon in your birth star"
        if "journey_tara" in breaks:
            return f"{muhurta.TARAS[tara - 1]}, not for journeys"
        if "moon_place" in breaks:
            place = count_houses(person.moon_sign, piece.moon_sign)
            return f"Moon {ordinal(place)} from yours"
        if "birth_lagna" in breaks:
            return "lagna 8th from your birth"
    return "a rule of your birth star"


def birth_star_section(facts: dict) -> dict:
    """Says which dates the birth star and the birth Moon closed although
    the sky over the city left them open (opens_without_person)."""
    closed = facts["closed_by_star"]
    choices = facts["search"].choices
    full_tara = 0
    full_moon = 0
    for choice in choices:
        parts = {part.key: part for part in choice.best.judgement.parts}
        full_tara += parts["tara"].points == parts["tara"].most
        full_moon += parts["moon"].points == parts["moon"].most
    paragraphs = [
        f"The sky over {facts['place']} sets the good days; your birth star "
        "decides which of them are yours.",
    ]
    if closed:
        paragraphs.append(
            f"On {number_text(len(closed), 'date')} in these 90 days the sky "
            f"leaves a good stretch for {facts['occasion'].doing}, but your "
            "birth star or your Moon sign closes it for you. Somebody with "
            "another birth star may find these dates open."
        )
    else:
        paragraphs.append(
            "In these 90 days your birth star and your Moon sign closed none "
            "of the dates that the sky leaves open. Your star still decides "
            "the order, through the points below."
        )
    paragraphs.append(
        f"Of your ten dates, {full_tara} get the full 10 points for your "
        f"tara and {full_moon} the full 10 for the Moon's place from your "
        "Moon sign."
    )
    rows = []
    for result, window in closed:
        rows.append([
            date_text(result.day.day), hours_text(window),
            str(window.score), closed_reason(facts, result.day, window),
        ])
    table = None
    if rows:
        paragraphs.append(
            "The table names each of them, with the hours and points it "
            "would have for a birth star that suits the day, and the rule "
            "that closes it for you."
        )
        table = {
            "head": ["Date", "Hours in the sky", "Points", "Closed for you"],
            "rows": rows,
        }
    advice = (
        "If someone else in the family makes the first step, their own birth "
        "star is the one that counts."
    )
    if facts["activity"] == "wedding":
        advice = (
            "A wedding counts the birth stars of bride and groom, not those "
            "of parents and guests."
        )
    return section(
        "birth-star", "What your birth star changed", paragraphs,
        ["Compared: the same search with your tara and Moon rules left out"],
        rewrite=False, table=table,
        found=[
            f"Closed for you, open in the sky: "
            f"{number_text(len(closed), 'date')} out of 90.",
        ],
        helps=[advice],
    )


def good_tara_lines(facts: dict) -> list[str]:
    """Says when the Moon next passes three stars that suit person and work."""
    person = facts["search"].person
    lines = []
    for star, start, _ in facts["visits"][1:]:
        tara, _ = muhurta.tara_of(person.star, star)
        if tara not in muhurta.GOOD_TARAS or star_level(facts, star) != "good":
            continue
        local = muhurta.local_time(start, facts["zone"])
        lines.append(
            f"The Moon enters {NAKSHATRAS[star]}, your "
            f"{muhurta.TARAS[tara - 1]} tara, on {plain_date(local.date())}."
        )
        if len(lines) == 3:
            break
    return lines


def tara_cards_section(facts: dict) -> dict:
    """Says in plain words what each tara lends to a day."""
    cards = []
    for number, name in enumerate(muhurta.TARAS, 1):
        look = "steady"
        if number in muhurta.GOOD_TARAS:
            look = "good"
        elif number in muhurta.CLOSED_TARAS:
            look = "careful"
        cards.append(card(
            f"{number}. {name}", [TARA_NOTES[number][1]],
            tag=NAKSHATRAS[tara_stars(facts, number)[0]], look=look,
        ))
    return section(
        "tara-cards", "What each step lends to a day",
        [
            "The star beside each name is the one in your first round, counted "
            "from your birth star.",
        ],
        rewrite=False, cards=cards,
    )


def chandra_section(facts: dict) -> dict:
    """Gives the Moon's place from the birth Moon for the ten dates."""
    person = facts["search"].person
    rows = []
    for place in range(1, 13):
        points = f"{muhurta.moon_points(place, 1)} points"
        if place in muhurta.GOOD_MOON_IF_BRIGHT:
            points = "10 bright half, 3 dark"
        if place == muhurta.CLOSED_MOON:
            points = "closed"
        if facts["activity"] == "wedding" and place in muhurta.LOW_MOON:
            points = "not for a wedding"
        sign = SIGNS[(person.moon_sign + place - 1) % 12]
        rows.append([ordinal(place), sign, MOON_PLACES[place], points])
    eighth = sign_name(SIGNS[(person.moon_sign + 7) % 12])
    best = best_choice(facts).best
    place = best.judgement.moon_place
    moon_sign = sign_name(facts["moon_sign"])
    moon_words = f"{ordinal(place)} from your own"
    if place == 1:
        moon_words = "in your own Moon sign"
    return section(
        "chandra", "The Moon of the day and your own Moon",
        [
            "The second personal test is called Chandrabala, the strength of "
            "the Moon. It counts signs instead of stars, from the sign of your "
            "birth Moon to the sign in which the Moon stands on the day.",
            "Only one place is closed for every start: the 8th. The Moon stays "
            "there for a little over two days each month. Many people find "
            "those days good for thinking and poor for launching.",
            f"On your best date the Moon is {moon_words}: "
            f"{MOON_PLACES[place]}. That gives "
            f"{best.judgement.parts[5].points} of 10 points.",
        ],
        ["Chandrabala: Muhurta Chintamani 4.1 to 4.4",
         "The 8th place: Kalaprakasika, chapter 33"],
        table={
            "head": ["Place", "Moon in", "Manner of the day", "Points"],
            "rows": rows,
        },
        found=[
            f"Your birth Moon is in {moon_sign}. Counted from there, {eighth} "
            "is the 8th sign.",
        ],
        when=eighth_moon_lines(facts),
    )


def eighth_moon_lines(facts: dict) -> list[str]:
    """Gives the next three times with the Moon in the 8th sign."""
    person = facts["search"].person
    sign = (person.moon_sign + 7) % 12
    start = ephemeris.moment_from_julian_day(
        facts["search"].days[0].day.sunrise
    )
    lines = []
    for stay in sky.stays("Moon", start, start + timedelta(days=100)):
        if stay.sign_index != sign or len(lines) == 3:
            continue
        zone = ZoneInfo(facts["zone"])
        first = stay.start.astimezone(zone).date()
        last = stay.end.astimezone(zone).date()
        lines.append(
            f"Moon in your 8th sign: {plain_date(first)} to "
            f"{plain_date(last)}."
        )
    return lines


def taras_chapter(facts: dict) -> list[dict]:
    """Gives the sections about the birth star and the birth Moon."""
    return chapter(TARAS, [
        tara_section(facts), tara_cards_section(facts),
        birth_star_section(facts), chandra_section(facts),
    ])


# --- Chapter: days to leave out ----------------------------------------------

def main_reasons(results: list[DayResult]) -> dict[str, int]:
    """Takes closed dates. Counts their main reasons, the most common first."""
    counts = {}
    for result in results:
        name = result.closed[0][0]
        counts[name] = counts.get(name, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: -item[1]))


REASON_SENTENCES = {
    "empty_tithi": "An empty tithi is kept for clearing and closing. Such a "
                   "day is useful for paying what is open and throwing away "
                   "what is broken.",
    "new_moon": "Around the new Moon the old calendar rests. It is a natural "
                "pause between two months.",
    "vishti": "Where Vishti fills most of the day, ordinary work simply goes "
              "on.",
    "yoga": "Vyatipata and Vaidhriti fill a whole day now and then. The "
            "tradition uses them for quiet things.",
    "tara": "On some days the star of the Moon does not support your own birth "
            "star. For a friend with another star the same day can be fine.",
    "moon": "When the Moon is in the 8th sign from yours, the mind often wants "
            "to look back rather than forward.",
    "partner_tara": "On some days the star of the Moon supports you but not "
                    "the other birth star. A wedding counts both.",
    "partner_moon": "The 8th sign is counted from the other birth Moon too, "
                    "so the two of you share these pauses.",
    "sankranti": "When the Sun changes its sign, the hours around that moment "
                 "are kept free.",
    "eclipse": "The day of an eclipse is left out wherever it can be seen.",
}


def leave_section(facts: dict) -> dict:
    """Gives the calm list of dates on which the general rules leave no time."""
    results = facts["search"].to_leave_out
    count = len(results)
    rows = []
    for result in results:
        others = []
        for name, share in result.closed[1:]:
            if share > 0.1:
                others.append(CLOSED_WORDS[name])
        rows.append([
            date_text(result.day.day), CLOSED_WORDS[result.closed[0][0]],
            ", ".join(others[:1]) or "no other",
        ])
    reasons = main_reasons(results)
    sentences = []
    for name in reasons:
        sentences.append(REASON_SENTENCES[name])
    parts = []
    for name, number in reasons.items():
        words = CLOSED_WORDS[name]
        if name == "moon":
            words = "the Moon 8th from yours"
        elif name == "partner_moon":
            words = "the Moon 8th from the other Moon"
        elif name != "vishti":
            words = words[0].lower() + words[1:]
        parts.append(f"{words} ({number})")
    opening = (
        "This is a quiet list, not a list of worries. On these dates the "
        "general rules leave no free stretch between sunrise and sunset, so "
        "they are not the traditional choice for a first step. Work, visits "
        "and travel that are already planned can go on."
    )
    paragraphs = [opening, *sentences]
    when = []
    for result in results[:4]:
        when.append(f"To leave out: {date_text(result.day.day)}.")
    found = [
        f"{number_text(count, 'date')} out of 90 {is_are(count)} closed from "
        "sunrise to sunset.",
    ]
    if parts:
        found.append(f"Main reasons, with the number of dates: "
                     f"{join_words(parts)}.")
    table = None
    if rows:
        table = {"head": ["Date", "Main reason", "Also"], "rows": rows}
    return section(
        "leave", "A quiet list", paragraphs,
        ["Empty tithis and Vishti: Muhurta Chintamani 1.34"],
        table=table, rewrite=False, found=found, when=when,
        helps=[
            "Put preparation on these days: lists, calls, cleaning, a last "
            "look at the papers.",
            "If something on such a day cannot be moved, do it calmly. Nobody "
            "is asked to delay what is urgent.",
        ],
    )


def budget_section(facts: dict) -> dict:
    """Says where the hours of daylight went."""
    budget = facts["budget"]
    total = sum(budget.values())
    open_hours = round(budget["open"])
    no_time = 0
    passing = 0
    for result in facts["search"].days:
        if result.windows:
            passing += 1
        elif not result.is_closed:
            no_time += 1
    share = budget["open"] / total * 100
    reason = (
        "The star, weekday, tithi and rising sign for this activity just "
        "never meet for 45 minutes."
    )
    if facts["lists"].season_source:
        reason = (
            "Either the season for this activity is closed, or its star, "
            "weekday, tithi and rising sign never meet for 45 minutes."
        )
    return section(
        "leave-hours", "Where the hours went",
        [
            f"These 90 days have about {round(total)} hours of daylight. After "
            f"all rules, about {open_hours} of them are open for "
            f"{facts['occasion'].doing}. That is {share:.0f}%, and it explains "
            "why a date picked by chance rarely fits.",
            f"Besides the closed dates there "
            f"{'is' if no_time == 1 else 'are'} {number_text(no_time, 'date')} "
            "without a suitable time. Nothing general speaks against them. "
            f"{reason}",
        ],
        ["Each hour is counted once, at the first rule that closes it"],
        rewrite=False,
        found=[
            f"{number_text(passing, 'date')} "
            f"{'has' if passing == 1 else 'have'} at least one open window.",
        ],
    )


def leave_chapter(facts: dict) -> list[dict]:
    """Gives the sections about the days to leave out."""
    return chapter(LEAVE, [leave_section(facts), budget_section(facts)])


# --- WHEN: the second clock --------------------------------------------------

HOW_MONTHS = (
    "The ten dates answer which day and hour. This chapter answers a wider "
    "question: which months and years carry this kind of beginning in your "
    "own chart. The muhurta books choose the day, not the month, so the two "
    "clocks are never added into one number.",
    "Each month gets 0 to 10 points. Up to five come from how closely the "
    "two running dasha planets are linked with the houses of your activity, "
    "up to two from their strength, and Jupiter and Saturn in the sky add or "
    "take away the rest.",
    HOW_NAMED,
)


def months_searched(facts: dict) -> list[Month]:
    """Gives the calendar months that the 90 days touch."""
    first = facts["search"].days[0].day.day
    last = facts["search"].days[-1].day.day
    month = Month(first.year, first.month)
    months = []
    while month - Month(last.year, last.month) <= 0:
        months.append(month)
        month = month + 1
    return months


def in_stretch(facts: dict, month: Month, stretch) -> bool:
    """True if the month lies in a window of the WHEN chapter."""
    place = month - facts["book"]["timing"].months[0].month
    return stretch.first <= place < stretch.first + stretch.length


def role_of_month(facts: dict, month: Month) -> dict | None:
    """Gives the named window (timing_words.window_roles) that holds a
    month, or None."""
    timing = facts["book"]["timing"]
    for role in window_roles(timing, facts["book"]["topic"].names):
        if in_stretch(facts, month, role["stretch"]):
            return role
    return None


def month_band(facts: dict, month: Month) -> str:
    """Gives "stronger", "ordinary" or "quieter" for a month, or "" if the
    five-year clock has no score for it."""
    timing = facts["book"]["timing"]
    scored = timing.find(month)
    if scored is None:
        return ""
    return band_of(timing, scored.score)


def two_clocks_text(facts: dict) -> str:
    """Says how the best date sits in the months of the five-year clock, in
    the band words of the book."""
    timing = facts["book"]["timing"]
    day = choice_date(best_choice(facts))
    month = Month(day.year, day.month)
    name = facts["name"]
    role = role_of_month(facts, month)
    if role is not None and role["role"] == "strongest":
        return (
            f"Here both clocks agree. {month} lies in your strongest stretch "
            f"for your {name}, and {date_text(day)} is the first choice of "
            "the 90 days we searched."
        )
    if role is not None and role["role"] == "another":
        return (
            f"The two clocks agree well. {month} lies in your "
            f"{role['name'].lower()}, and {date_text(day)} is the first "
            "choice in reach."
        )
    band = month_band(facts, month)
    words = {
        "stronger": "one of your stronger months",
        "ordinary": "an ordinary month for you",
        "quieter": "one of your quieter months",
    }.get(band, "outside the months of this chapter")
    text = (
        f"By the five-year clock {month} is {words}. The muhurta books choose "
        f"the day, not the month, and {date_text(day)} is the first choice of "
        "these 90 days, whatever the years do."
    )
    if band == "quieter":
        text += " A quieter month suits a modest start that can grow."
    return (
        f"{text} For a plan that has no date yet, your strongest stretch is "
        f"{timing.best.dates}."
    )


def when_days_section(facts: dict) -> dict:
    """Puts the ten dates next to the band of their months."""
    words = facts["book"]["topic"].names.bands
    rows = []
    for month in months_searched(facts):
        band = month_band(facts, month)
        if not band:
            continue
        days = []
        for choice in sorted(facts["search"].choices, key=choice_date):
            day = choice_date(choice)
            if (day.year, day.month) == (month.year, month.month):
                days.append(str(day.day))
        rows.append([str(month), words[band], join_words(days) or "none"])
    best = best_choice(facts)
    timing = facts["book"]["timing"]
    return section(
        "when-days", "How your ten dates sit in these months",
        [
            two_clocks_text(facts),
            "A dasha works in the background for months. A muhurta is the "
            "doorstep over which you enter. The old books do not add the two "
            "into one number, so we do not either.",
        ],
        ["Months: dashas, Jupiter and Saturn. Days: the almanac of the city"],
        table={
            "head": ["Month", "Support", "Your dates in it"],
            "rows": rows,
        },
        rewrite=False,
        found=[
            f"Your first date, {date_text(choice_date(best))}, was chosen by "
            "the day, not by the month.",
        ],
        when=[
            f"Within the next 90 days: {date_text(choice_date(best))}, "
            f"{best_hours(facts, best)}.",
            f"Strongest stretch of the next years: {timing.best.dates}.",
        ],
        helps=[
            "When the family asks why not wait for a stronger month, show "
            "them the ten dates first: each was chosen by its own day.",
        ],
    )


def when_chapter(facts: dict, sections: list[dict]) -> list[dict]:
    """Takes the shared chapter. Adds the ten dates to it."""
    best = best_choice(facts)
    sections[0]["found"].append(
        f"Best single date in the next 90 days: "
        f"{date_text(choice_date(best))}."
    )
    # The dates of the days come first, so that the two clocks are read
    # together and never seem to point to different starts.
    sections[0]["when"].insert(
        0, f"Your best date: {date_text(choice_date(best))}, "
        f"{best_hours(facts, best)}.",
    )
    title = sections[0]["chapter"]
    added = chapter(title, [when_days_section(facts)])
    return [sections[0], *added, *sections[1:]]


# --- FITS BEST WITH ----------------------------------------------------------

def star_fits(facts: dict) -> list[dict]:
    """Gives the stars that suit both the activity and the birth star.

    Each gets its points for the activity and for the tara, 40 at most. Stars
    that are closed in the first round, or not in the lists, are left out.
    """
    person = facts["search"].person
    journey = facts["activity"] == "journey"
    rows = []
    for star in range(27):
        level = star_level(facts, star)
        tara, cycle = muhurta.tara_of(person.star, star)
        if level == "none":
            continue
        if tara in muhurta.CLOSED_TARAS and cycle == 1:
            continue
        if journey and tara in muhurta.JOURNEY_TARAS:
            continue
        visits = []
        for visited, start, end in facts["visits"]:
            if visited == star:
                visits.append((start, end))
        rows.append({
            "star": star, "level": level, "tara": tara, "cycle": cycle,
            "points": muhurta.STAR_POINTS[level] + muhurta.tara_points(tara),
            "visits": visits,
        })
    rows.sort(key=lambda row: (-row["points"], row["visits"][0][0]))
    return rows


def lagna_fits(facts: dict) -> list[dict]:
    """Gives the twelve rising signs with their points and a reason."""
    person = facts["search"].person
    rows = []
    for sign in range(12):
        level = lagna_level(facts, sign)
        from_birth = []
        for name, birth in (
            ("Moon sign", person.moon_sign), ("lagna", person.lagna),
        ):
            place = count_houses(birth, sign)
            if place in (3, 6, 10, 11):
                from_birth.append(f"{ordinal(place)} from your {name}")
        is_eighth = False
        if facts["activity"] in ("home", "journey"):
            for birth in (person.moon_sign, person.lagna):
                if count_houses(birth, sign) == 8:
                    is_eighth = True
        points = muhurta.LAGNA_POINTS[level]
        if from_birth:
            points += muhurta.BIRTH_LAGNA_POINTS
        if level == "none" or is_eighth:
            points = 0
        rows.append({
            "sign": sign, "level": level, "points": points,
            "from_birth": from_birth, "is_eighth": is_eighth,
        })
    return rows


def good_group(facts: dict) -> str:
    """Gives the tithi group with the most first choices for the activity."""
    lists = facts["lists"]

    def count(group: str) -> int:
        """Counts the first choices of a group in both halves."""
        number = 0
        for tithi in muhurta.TITHI_GROUPS[group]:
            number += tithi in lists.good_tithis
            number += tithi + 15 in lists.good_tithis
        return number

    return max(muhurta.TITHI_GROUPS, key=count)


def fits_section(facts: dict) -> dict:
    """Says which weekdays, tithis, stars and signs fit best."""
    lists = facts["lists"]
    stars = star_fits(facts)
    signs = sorted(lagna_fits(facts), key=lambda row: -row["points"])
    weekdays = tuple(name for name, _ in WEEKDAYS)
    top_stars = []
    for row in stars[:4]:
        top_stars.append(NAKSHATRAS[row["star"]])
    top_signs = []
    for row in signs:
        # A sign with the same points as the third belongs to the list too.
        if len(top_signs) < 3 or row["points"] == signs[2]["points"]:
            top_signs.append(SIGNS[row["sign"]])
    group = good_group(facts)
    rows = [
        ["Weekdays", names_of(lists.good_weekdays, weekdays),
         f"first choices in {lists.weekday_source}"],
        ["Tithis", f"the {group} group",
         f"{TITHI_NOTES[group].split(':')[0]}, with the most first choices "
         "for this"],
        ["Stars", join_words(top_stars),
         f"in the lists, and counted from {facts['birth_star']} they suit "
         "you"],
        ["Rising signs", f"lagna {join_words(top_signs)}",
         "by the lists, and by their place from your own signs"],
    ]
    when = []
    for row in stars[:3]:
        start, end = row["visits"][0]
        first = muhurta.local_time(start, facts["zone"])
        last = muhurta.local_time(end, facts["zone"])
        when.append(
            f"Moon in {NAKSHATRAS[row['star']]}: {plain_date(first.date())}, "
            f"{clock(first)}, to {plain_date(last.date())}, {clock(last)}."
        )
    first_star = stars[0]
    tara = muhurta.TARAS[first_star["tara"] - 1]
    return section(
        "fits", f"What fits your {facts['name']} and your star",
        [
            "The ten dates are over in 90 days. The pattern behind them stays "
            "true for you, and you can use it with any almanac.",
            f"{NAKSHATRAS[first_star['star']]} leads your list of stars. It is "
            f"{'a ' if first_star['level'] == 'good' else ''}"
            f"{LEVEL_WORDS[first_star['level']]} for this purpose, and from "
            f"{facts['birth_star']} it is your {tara} tara. If several stars "
            "have equal points, the one the Moon reaches first is named first.",
            "A day on which a good weekday, a good tithi and one of your stars "
            "meet is worth a closer look. When one of them is missing, the "
            "star is the last thing to give up.",
        ],
        table={"head": ["What", "Fits best", "Why"], "rows": rows},
        rewrite=False,
        found=[
            f"{number_text(len(stars), 'star')} out of 27 "
            f"{'suits' if len(stars) == 1 else 'suit'} both this activity and "
            "your birth star, at least in part.",
        ],
        when=when,
        helps=[
            "Copy this table into your notebook. It holds for every start of "
            "the same kind.",
        ],
    )


def fits_stars_section(facts: dict) -> dict:
    """Lists the best stars with their tara and the Moon's next visit."""
    rows = []
    stars = star_fits(facts)
    for row in stars[:9]:
        start = muhurta.local_time(row["visits"][0][0], facts["zone"])
        rows.append([
            NAKSHATRAS[row["star"]], LEVEL_WORDS[row["level"]],
            f"{row['tara']} {muhurta.TARAS[row['tara'] - 1]}",
            f"{row['points']} of 40", plain_date(start.date()),
        ])
    full = 0
    for row in stars:
        if row["points"] == 40:
            full += 1
    if full:
        text = (
            f"{number_text(full, 'star')} {'reaches' if full == 1 else 'reach'}"
            " the full 40 points: first choice for the activity, and a "
            "supporting tara for you."
        )
    else:
        text = (
            "No star reaches the full 40 points for you. The first choices for "
            "this activity and your supporting taras do not meet, so the best "
            "ones are strong on one side only."
        )
    return section(
        "fits-stars", "Your stars for this kind of start",
        [
            text,
            "\"Moon there\" is the day on which the Moon enters the star, or "
            "is in it already when the search begins. It comes back after a "
            "little over 27 days. The rest of the day still has to agree, so "
            "this is a hint and not a date by itself.",
        ],
        ["30 points at most for the activity, 10 for your tara"],
        table={
            "head": ["Star", "Activity", "Your tara", "Points", "Moon there"],
            "rows": rows,
        },
        rewrite=False,
    )


def fits_days_section(facts: dict) -> dict:
    """Shows which stars join well with which weekday, for this person."""
    person = facts["search"].person
    lists = facts["lists"]
    rows = []
    for weekday in (*lists.good_weekdays, *lists.fair_weekdays):
        names = []
        for star in muhurta.SARVARTHA_SIDDHI[weekday]:
            tara, _ = muhurta.tara_of(person.star, star)
            if star_level(facts, star) == "none":
                continue
            if tara in muhurta.GOOD_TARAS:
                names.append(NAKSHATRAS[star])
        level = level_in(weekday, lists.good_weekdays, lists.fair_weekdays)
        rows.append([
            WEEKDAYS[weekday][0], LEVEL_WORDS[level],
            join_words(names) or "none of your stars",
        ])
    return section(
        "fits-days", "Weekdays that meet your stars",
        [
            "Some pairs of weekday and star have a good name of their own, "
            "Sarvartha Siddhi or Amrita Siddhi. They add only 3 points in our "
            "count, because the old text itself limits such pairs. But they "
            "are easy to remember.",
            "The table keeps only the pairs whose star is in the lists for "
            "your activity and is also a supporting tara for you.",
        ],
        ["Pairs: Muhurta Chintamani 1.28 to 1.29, Kalaprakasika p.206"],
        table={"head": ["Weekday", "For this", "Joins well with"],
               "rows": rows},
        rewrite=False,
        helps=["When such a pair comes up in your almanac, look at the rest of "
               "that day as well."],
    )


def fits_lagna_section(facts: dict) -> dict:
    """Explains which rising signs fit the activity and the person."""
    rows = []
    fits = sorted(lagna_fits(facts), key=lambda row: -row["points"])
    for row in fits[:6]:
        if not row["points"]:
            continue
        why = LAGNA_NOTES[SIGNS[row["sign"]]]
        if row["from_birth"]:
            why = f"{why}; {row['from_birth'][0]}"
        rows.append([
            SIGNS[row["sign"]], LEVEL_WORDS[row["level"]], f"{row['points']}",
            why,
        ])
    eighth = []
    for row in fits:
        if row["is_eighth"]:
            eighth.append(sign_name(SIGNS[row["sign"]]))
    paragraphs = [
        "The same sign rises once every day, so a good sign is never far away. "
        "The activity decides 20 of the points here. Your own chart adds 3 if "
        "the sign is the 3rd, 6th, 10th or 11th from your Moon sign or lagna, "
        "places that stand for effort and gain.",
    ]
    if eighth:
        paragraphs.append(
            f"For this activity the books do not use the 8th sign from your "
            f"Moon or lagna as rising sign. For you that is "
            f"{' and '.join(sorted(set(eighth)))}."
        )
    return section(
        "fits-lagna", "Rising signs that suit you",
        paragraphs,
        [f"Your lagna: {facts['lagna']}. Your Moon sign: {facts['moon_sign']}"],
        table={"head": ["Sign", "For this", "Points", "Why"], "rows": rows},
        rewrite=False,
    )


def fits_chapter(facts: dict) -> list[dict]:
    """Gives all sections about what fits."""
    return chapter(FITS, [
        fits_section(facts), fits_stars_section(facts),
        fits_days_section(facts), fits_lagna_section(facts),
    ])


# --- Your chart and this start ----------------------------------------------

# Where the lord of a house sits, in plain words. Kendras and trikonas from
# Brihat Parashara Hora Shastra; the grouping into four kinds is a modern
# summary.
LORD_PLACES = {
    1: "an angle, where it acts openly",
    4: "an angle, where it acts openly",
    7: "an angle, where it acts openly",
    10: "an angle, where it acts openly",
    5: "a house of fortune, which backs it",
    9: "a house of fortune, which backs it",
    2: "the house of means, which keeps it close to money and family",
    3: "a house of effort, where results grow with work",
    6: "a house of effort, where results grow with work",
    11: "a house of gains, where results grow with work",
    8: "a hidden house, where its work goes on quietly and asks for more "
       "preparation",
    12: "a hidden house, where its work goes on quietly and asks for more "
        "preparation",
}
EASY_PLACES = (1, 4, 5, 7, 9, 10)
CONDITION_WORDS = {
    "strong": "strong in the strength table",
    "medium": "of middle strength",
    "weak": "on the quieter side of the strength table",
}


DIGNITY_WORDS = {
    "exalted": "where it is exalted",
    "moolatrikona": "its moolatrikona sign",
    "own": "its own sign",
    "friend": "a friend's sign",
    "neutral": "a neutral sign",
    "enemy": "the sign of an enemy",
    "debilitated": "where it is debilitated",
}


def lord_sentence(facts: dict, house: dict) -> str:
    """Takes one house of the activity. Says where its lord sits."""
    topic = facts["book"]["topic"]
    number = house["house"]
    lord = with_the(house["lord"])
    planet = facts["book"]["all_planets"][house["lord"]]
    where = f"your {ordinal(house['lord_house'])} house"
    if house["lord_house"] == number:
        where = "this house itself"
    condition = CONDITION_WORDS.get(planet["condition"], "")
    tail = ""
    if condition:
        tail = f" As lord of the {ordinal(number)}, {lord} is {condition}."
    return (
        f"Your {ordinal(number)} house stands for "
        f"{topic.areas.get(number, 'this side of life')}. Its lord, {lord}, "
        f"sits in {where}, {LORD_PLACES[house['lord_house']]}.{tail}"
    )


def natural_sentence(facts: dict, planet: str, why: str) -> str:
    """Takes a natural planet of the activity. Says where it stands."""
    facts_of = facts["book"]["all_planets"][planet]
    dignity = ""
    if facts_of["dignity_text"]:
        dignity = f", {DIGNITY_WORDS[facts_of['dignity']]}"
    return (
        f"{start_with_the(planet)} {why}. In your chart it stands in your "
        f"{ordinal(facts_of['house'])} house, in "
        f"{sign_name(facts_of['sign'])}{dignity}."
    )


def chart_section(facts: dict) -> dict:
    """Gives the short chapter on the houses of the activity in the birth
    chart: their lords, and the natural planets of the activity."""
    book = facts["book"]
    topic = book["topic"]
    houses = book["houses"]
    numbers = []
    rows = []
    proof = []
    for house in houses:
        numbers.append(ordinal(house["house"]))
        rows.append([
            f"{ordinal(house['house'])}",
            topic.areas.get(house["house"], ""), house["lord"],
            f"{ordinal(house['lord_house'])} house, "
            f"{sign_name(house['lord_sign'])}",
        ])
        proof.append(
            f"{ordinal(house['house'])} lord {house['lord']} in "
            f"{house['lord_sign']}, {ordinal(house['lord_house'])} house"
        )
    paragraphs = [
        "A good hour works on top of your own chart, not instead of it. In "
        f"your chart the {join_words(numbers)} houses speak about "
        f"{facts['occasion'].doing}. Their lords show how much ease such a "
        "start finds in you, whatever the day.",
    ]
    for house in houses:
        paragraphs.append(lord_sentence(facts, house))
    for planet, (_, why) in topic.rules.planets.items():
        paragraphs.append(natural_sentence(facts, planet, why))
    paragraphs.append(
        "A muhurta adds to this from outside: it places helpful planets in "
        "the angles of the hour and chooses a rising sign that the lists "
        "like. It cannot change the chart itself, and it does not need to."
    )
    easy = None
    for house in houses:
        if house["lord_house"] in EASY_PLACES:
            easy = house
            break
    helps = [
        "Let the first weeks lean on what your chart already does well, and "
        "give the slower sides more time to prepare.",
    ]
    if easy is not None:
        area = topic.areas.get(easy["house"], "this side of life")
        helps = [
            f"Your {ordinal(easy['house'])} house of {area} has its lord in "
            "an easy place, so let the first weeks lean on it.",
        ]
    main = houses[0]
    return section(
        "chart-start", f"The houses of your {facts['name']}", paragraphs,
        proof, table={
            "head": ["House", "Stands for", "Lord", "Lord sits in"],
            "rows": rows,
        },
        rewrite=False,
        found=[
            f"{main['lord']} rules your {ordinal(main['house'])} house, the "
            f"main house of your {facts['name']}, and sits in your "
            f"{ordinal(main['lord_house'])} house.",
        ],
        when=[
            f"Your {ordinal(main['house'])} house: {visit}"
            for visit in main["visits"][:2]
        ],
        helps=helps,
    )


def chart_chapter(facts: dict) -> tuple[list[dict], list[dict]]:
    """Gives the chapter on the birth chart and its drawing."""
    rows = []
    for house in facts["book"]["houses"]:
        rows.append({
            "from": house["house"], "to": house["lord_house"],
            "lord": house["lord"],
        })
    sections = chapter(
        f"Your chart and your {facts['name']}", [chart_section(facts)]
    )
    graphic = lords_scene("chart-start", rows)
    graphic["legend"] = [
        {"look": "marigold", "label": f"A house of your {facts['name']}"},
        {"look": "field", "label": "Other houses"},
    ]
    return sections, [graphic]


# --- Day sheets of the next dates ---------------------------------------------

SHEET_HELPS = (
    "Ask the people you need about this date and your best date at the same "
    "time.",
    "Check the weekday against your own calendar: holidays and office "
    "closures are not in this report.",
    "If the hours clash with work, the morning hours or the second stretch "
    "of the day may fit.",
    "Write the hours in the invitation or the message, so that everybody "
    "comes in time.",
)


def sheet_section(facts: dict, number: int, choice: Choice) -> dict:
    """Gives the day sheet of one of the ten dates: its hours from sunrise
    to sunset and what each part means."""
    window = choice.best
    day = choice.result.day
    when_day = f"{day.day.day} {day.day:%B}"
    judgement = window.judgement
    tara = muhurta.TARAS[judgement.tara - 1]
    start, end = shown_of(facts, choice)
    moon = f"{ordinal(judgement.moon_place)} from your Moon sign"
    if judgement.moon_place == 1:
        moon = "in your Moon sign"
    paragraphs = [
        f"Date {number} of your ten has {window.score} points. In its best "
        f"hours the Moon is in {NAKSHATRAS[window.piece.star]}, pada "
        f"{window.piece.pada}, with {tithi_text(window.piece.tithi)}, and "
        f"{sign_name(SIGNS[window.lagna])} rises.",
        f"On {when_day} the star of the day is your tara {tara}, in its "
        f"{ROUND_WORDS[judgement.cycle]} round, and the Moon stands {moon}.",
        *quiet_lines(facts, choice),
    ]
    second = second_window_text(facts, choice)
    if second:
        paragraphs.append(second)
    morning = morning_line(facts, choice)
    if morning is not None:
        paragraphs.append(
            f"On {when_day} the best morning hours run from "
            f"{clock(morning[0])} to {clock(morning[1])}, with {morning[2]} "
            "points."
        )
    helps = []
    if number - 2 < len(SHEET_HELPS):
        helps = [SHEET_HELPS[number - 2]]
    return section(
        f"day-{number}", f"{capital(date_text(day.day))}, hour by hour",
        paragraphs,
        [
            f"{when_day}: yoga {YOGAS[window.piece.yoga - 1]}, karana "
            f"{karana_name(window.piece.half)}",
        ],
        table={"head": ["What", "Time", "Meaning"],
               "rows": day_rows(facts, choice)},
        rewrite=False,
        found=[f"{when_day}: {score_words(choice)}."],
        when=[
            f"{date_text(day.day)}: from {clock(start)}, at the latest by "
            f"{clock(end)}.",
        ],
        helps=helps,
    )


def sheets_chapter(facts: dict) -> tuple[list[dict], list[dict]]:
    """Gives the day sheets of the dates after the first, and a band of the
    day for each."""
    sections = []
    drawings = []
    choices = facts["search"].choices[1:SHEET_DATES]
    for number, choice in enumerate(choices, 2):
        sections.append(sheet_section(facts, number, choice))
        drawings.append(band_scene(facts, choice, f"day-{number}"))
    return chapter(SHEETS, sections), drawings


# --- How we worked this out --------------------------------------------------

# The same in every report, because the public method page can show it too.
METHOD_TEXT = [
    "We search 90 days, from the day after the report is made, between sunrise "
    "and sunset in the chosen city. Each day is cut wherever the tithi, "
    "karana, yoga, star, rising sign or part of the day changes. Between two "
    "cuts nothing changes, so each piece can be judged once and exactly.",
    "Closed for every activity are the empty tithis 4, 9 and 14, the new Moon, "
    "the karana Vishti, two yogas and parts of seven more, certain taras from "
    "the birth star, the Moon in the 8th sign from the birth Moon, the hours "
    "around the Sun's change of sign, and the day of an eclipse that can be "
    "seen from the city.",
    "Rahu Kaal, Yamaganda and Gulika are cut out of each day, and a window "
    "keeps 10 minutes from each of them, because almanacs count sunrise in "
    "slightly different ways. What is left is compared with the lists of "
    "stars, weekdays, tithis and rising signs for the activity. A window "
    "needs at least 45 minutes on the clock. Two windows less than 3 minutes "
    "apart are shown as one span, each part with its own points.",
    "Durmuhurtam and Varjyam, which many Telugu and Tamil calendars print, "
    "are worked out for every date: Durmuhurtam from the weekday table of "
    "the 15 muhurtas of the day that printed panchangs use, Varjyam from the "
    "place in each star where it begins, scaled to the real length of that "
    "star. Some calendars use another weekday table. Our two old books do "
    "not close a start for them, so they take no points. The hours shown "
    "keep 10 minutes from them, as from Rahu Kaal. Where the best window "
    "leaves less than 45 such minutes, the next window of the day is shown, "
    "and a date without them comes after the dates that have them.",
    "The rules come from two old books on good times. Muhurta Chintamani by "
    "Rama Daivajna gives most of the closed times and most lists for the "
    "activities. Kalaprakasika, in the English translation by N. P. "
    "Subramania Iyer (1917), adds some lists of stars, weekdays, tithis and "
    "rising signs, the rule on the Moon in the 8th sign, and Yamaganda and "
    "Gulika.",
    "The points are our own, because the old books have none. The star gives "
    "up to 30, the rising sign 20, and the weekday, tithi, tara and Moon sign "
    "10 each. Up to 10 come from the planets at that hour. Small extras add 3, "
    "and weaker conditions take away 5 or 10.",
    "If fewer than ten dates reach 50 points, the next best ones are shown as "
    "compromises, with the rule they do not keep. They never break the closed "
    "rules above.",
    "For a vehicle, a registration and a written contract there is no old "
    "verse. We use the nearest one, about a horse or chariot, the possession "
    "of land, and a treaty. These are modern applications.",
    "For vehicles, property and contracts only hours from 9 AM to 6 PM are "
    "offered, and for all else 5 AM to 9 PM. This is a practical limit of our "
    "own. Night hours are not searched.",
]


def source_rows(facts: dict) -> list[list[str]]:
    """Gives each rule with its source and what kind of rule it is."""
    lists = facts["lists"]
    rows = [
        ["Stars for this activity", lists.star_source],
        ["Weekdays for this activity", lists.weekday_source],
        ["Tithis for this activity", lists.tithi_source],
        ["Rising signs for this activity", lists.lagna_source],
    ]
    if lists.season_source:
        rows.append(["Season for this activity", lists.season_source])
    rows.extend([
        ["Empty tithis and new Moon", "Muhurta Chintamani 1.4, 1.34"],
        ["Vishti karana", "Muhurta Chintamani 1.43"],
        ["Yogas that are left out", "Muhurta Chintamani 1.34-35"],
        ["Tarabala", "Muhurta Chintamani 4.11-13"],
        ["Chandrabala", "Muhurta Chintamani 4.1-4"],
        ["Moon in the 8th sign", "Kalaprakasika ch.33"],
        ["Yamaganda and Gulika", "Kalaprakasika pp.175-176"],
        ["Rahu Kaal", "Raman p.199 (modern)"],
        ["Abhijit", "Muhurta Chintamani 6.52-54"],
        ["Siddhi yogas", "Muhurta Chintamani 1.28-29"],
        ["Jupiter or Venus near the Sun", "Muhurta Chintamani 1.46-47"],
        ["Extra lunar month", "Muhurta Chintamani 1.47"],
        ["Eclipse days", "Muhurta Chintamani 1.32"],
        ["The Sun's change of sign", "Raman p.30 (modern)"],
        ["Planets at the hour", "Muhurta Chintamani 2.44"],
        ["Durmuhurtam", "weekday table of printed panchangs (checked "
                        "against Drik Panchang)"],
        ["Varjyam", "printed panchang convention (checked against Drik "
                    "Panchang)"],
        ["10 minutes from Rahu Kaal and the others", "our own margin (modern)"],
        ["Clear dates first, 10 minutes from Durmuhurtam",
         "our own order (modern)"],
        ["All points and levels", "our own choice (modern)"],
        ["Office and waking hours", "our own limit (modern)"],
    ])
    if facts["kharmas"]:
        rows.append(["Dates outside Kharmas first",
                     "custom of today, our own order (modern)"])
    if facts["activity"] in ("home", "journey"):
        rows.append(["Lagna not 8th from birth",
                     "Muhurta Chintamani 11.45, 13.3-4"])
    return rows


def method_sections(facts: dict) -> list[dict]:
    """Gives the method, the sources and the limits."""
    place_words = (
        "Places, sunrise, stars and all changes are calculated with Swiss "
        "Ephemeris and the Lahiri ayanamsa, to the second. The times you read "
        "are rounded into the window, never out of it."
    )
    sunless = 0
    for result in facts["search"].days:
        if not result.day.has_sun:
            sunless += 1
    if sunless:
        place_words += (
            f" In {facts['place']} the Sun does not both rise and set on "
            f"{number_text(sunless, 'day')} of the 90. The hours from 6 AM to "
            "6 PM stand in for the day there, and such a date can only be a "
            "compromise."
        )
    limits = [
        "Where the books differ, we chose one rule and kept to it. Another "
        "almanac can give another list and be just as faithful to its own "
        "source. The order of the dates comes from our points.",
        "We left out some rules on purpose. Bad pairs of weekday and star are "
        "limited to certain regions by the text itself. On other small parts "
        "of the day our sources do not agree with each other. Exceptions that "
        "would allow Vishti or an empty tithi are not used either.",
        "In some places the books close a time for all good works, and we only "
        "take points away. That is the case for the days around an eclipse and "
        "for the extra month in most activities. This softening is our own.",
        "Durmuhurtam and Varjyam are shown, not used to close a window, "
        "because our two old books do not name them for these starts. A "
        "family that follows its own calendar may count them, and other "
        "times such as Gauri or Choghadiya, which this report does not "
        "check.",
        "A date says nothing about a price, a paper, a partner or a plan. This "
        "report gives no legal and no financial advice, and its dates are not "
        "meant for anything medical. Please follow your doctor's timing there.",
    ]
    return chapter(METHOD, [
        section("method", "From 90 days to ten dates",
                [*METHOD_TEXT, place_words], rewrite=False),
        section(
            "sources", "Every rule and its source",
            [
                "Muhurta Chintamani was written by Rama Daivajna in Varanasi "
                "around the year 1600. Kalaprakasika is a Sanskrit handbook "
                "on good times, read here in its English translation of 1917. "
                "Raman is B. V. Raman, a modern author, whose book Muhurtha "
                "appeared in 1948.",
                "Verse numbers can differ by one between editions.",
            ],
            table={"head": ["Rule", "Source"], "rows": source_rows(facts)},
            rewrite=False,
        ),
        section("limits", "What this report cannot know", limits,
                rewrite=False),
    ])


# --- Drawings ----------------------------------------------------------------

def short_clock(moment: datetime) -> str:
    """Takes a local time. Gives "2:11p" for the small squares of the
    calendar."""
    hour = moment.hour % 12
    if hour == 0:
        hour = 12
    half = "a"
    if moment.hour >= 12:
        half = "p"
    return f"{hour}:{moment.minute:02}{half}"


def calendar_scene(facts: dict) -> dict:
    """Draws the 90 days as weeks. The ten dates light up one by one, each
    with the time its hours begin."""
    search = facts["search"]
    ranks = {}
    starts = {}
    for number, choice in enumerate(search.choices):
        ranks[choice_date(choice)] = number
        starts[choice_date(choice)] = shown_of(facts, choice)[0]
    compromises = []
    for choice in search.choices:
        if choice.is_compromise:
            compromises.append(choice_date(choice))
    closed = []
    for result in search.to_leave_out:
        closed.append(result.day.day)

    first = search.days[0].day.day
    last = search.days[-1].day.day
    monday = first - timedelta(days=first.weekday())
    weeks = ((last - monday).days) // 7 + 1
    left = 40
    wide = 40
    # 14 weeks of 32 stay small enough for a phone page, with the legend.
    tall = 32
    top = 24
    scene = Scene(top + weeks * tall + 6)
    for number, name in enumerate(("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")):
        scene.words(left + (number + 0.5) * wide, 15, name, look="muted")

    order = sorted(ranks)
    for result in search.days:
        day = result.day.day
        row = (day - monday).days // 7
        x = left + day.weekday() * wide
        y = top + row * tall
        look = "paper"
        words = "muted"
        move = ""
        step = 0
        if day in closed:
            look = "open"
        elif result.windows:
            look = "field"
            words = "text"
        if day in ranks:
            look = "marigold"
            words = "text"
            move = "pop"
            step = order.index(day) + 1
            if day in compromises:
                look = "pale"
            if ranks[day] == 0:
                look = "ink"
                words = "light"
        scene.box(x + 1.5, y + 1.5, wide - 3, tall - 3, look, 5, move, step)
        number_y = y + 21
        if day in ranks:
            number_y = y + 15
        scene.words(
            x + wide / 2, number_y, str(day.day), 14, words,
            bold=day in ranks, move="fade" if move else "", step=step,
        )
        if day in ranks:
            scene.words(
                x + wide / 2, y + 28, short_clock(starts[day]), 13, words,
                move="fade", step=step,
            )
        if day == first or day.day == 1:
            # The name stands in the week in which the month begins. In the
            # first week the month that begins there comes first.
            has_next = first <= day + timedelta(days=6 - day.weekday()) \
                and (day + timedelta(days=6 - day.weekday())).month != day.month
            if day.day == 1 or not has_next:
                scene.words(4, y + 21, SHORT_MONTHS[day.month - 1], 14,
                            bold=True, side="start")
        if day.day == 1 and day != first:
            right = left + 7 * wide
            scene.path(
                [(left, y + tall), (x, y + tall), (x, y), (right, y)]
                if x > left else [(left, y), (right, y)],
                "line-ink", 1.5,
            )
    names = []
    for choice in search.choices:
        names.append(
            f"{date_text(choice_date(choice))} from "
            f"{clock(starts[choice_date(choice)])}"
        )
    best = choice_date(best_choice(facts))
    note = (
        "Each square is a day, in weeks from Monday. Your ten dates show the "
        f"time their hours begin: {short_clock(starts[best])} under "
        f"{best.day} {best:%B} means {clock(starts[best])}."
    )
    legend = [
        ("ink", "Your best date"), ("marigold", "The rest of your ten"),
    ]
    if compromises:
        legend.append(("pale", "A compromise"))
    legend += [
        ("field", "Also passes"), ("paper", "No good hour"),
        ("open", "A day to leave out"),
    ]
    return scene.finish(
        "dates", f"90 days for your {facts['name']}", note,
        f"Calendar from {plain_date(first)} to {plain_date(last)}. The ten "
        f"dates, the best one first: {'; '.join(names)}.", legend,
    )


def day_share(moment: datetime) -> float:
    """Takes a local time. Gives its place in the day, 0 to 1."""
    return (moment.hour + moment.minute / 60) / 24


def band_rows(facts: dict, choice: Choice) -> list[tuple]:
    """Takes a date. Gives the rows of its band: (name, start, end, look),
    with local times."""
    day = choice.result.day
    zone = facts["zone"]
    rows = []
    # The same rows as the day table, so the two always agree.
    for start, end, name, _ in good_rows(facts, choice):
        rows.append((name, start, end, "marigold"))
    for key, name in PART_NAMES.items():
        start, end = muhurta.part_times(day, key)
        rows.append((
            name, muhurta.local_time(start, zone),
            muhurta.local_time(end, zone), "field",
        ))
    for name, start, end in quiet_spans(facts, day):
        rows.append((
            name, muhurta.local_time(max(start, day.sunrise), zone),
            muhurta.local_time(min(end, day.sunset), zone), "soft",
        ))
    return rows


def band_scene(facts: dict, choice: Choice, after: str) -> dict:
    """Draws one date as a band of 24 hours, with its good hours, the
    three parts left out and the hours the calendars print."""
    day = choice.result.day
    zone = facts["zone"]
    rows = band_rows(facts, choice)
    left = 10
    room = 300
    scene = Scene(92 + len(rows) * 37)
    sunrise = muhurta.local_time(day.sunrise, zone)
    sunset = muhurta.local_time(day.sunset, zone)
    rise_x = left + day_share(sunrise) * room
    set_x = left + day_share(sunset) * room
    if sunset.date() != sunrise.date():  # far north, after midnight
        set_x = left + room
    scene.box(left, 34, room, 26, "night", 6)
    scene.box(rise_x, 34, set_x - rise_x, 26, "pale", 0, "stretch", 0)
    for name, start, end, look in rows:
        x = left + day_share(start) * room
        wide = (end - start) / timedelta(days=1) * room
        scene.box(x, 34, wide, 26, look, 0, "fade", 3)
    middle = (rise_x + set_x) / 2
    scene.planet("Sun", middle, 17, 26, "pop", 1)
    scene.words(middle + 16, 22, "Sun", look="muted", side="start")
    for hour, name in ((0, "12 AM"), (6, "6 AM"), (12, "12 PM"), (18, "6 PM")):
        x = left + hour / 24 * room
        scene.line(x, 60, x, 66, "line-ink", 1)
        side = "middle"
        if hour == 0:
            side = "start"
        scene.words(x, 79, name, look="muted", side=side)
    texts = []
    for number, (name, start, end, look) in enumerate(rows):
        y = 92 + number * 37
        hours = f"{clock(start)} to {clock(end)}"
        scene.words(left, y + 14, name, 14, bold=True, side="start")
        scene.words(left + room, y + 14, hours, look="text", side="end")
        scene.box(left, y + 20, room, 8, "paper", 4)
        x = left + day_share(start) * room
        wide = (end - start) / timedelta(days=1) * room
        scene.box(x, y + 20, wide, 8, look, 2, "stretch", number + 2)
        texts.append(f"{name} {hours}")
    legend = [("marigold", "Good hours"), ("field", "Left out")]
    for _, _, _, look in rows:
        if look == "soft":
            legend.append(("soft", "Durmuhurtam or Varjyam"))
            break
    legend += [("night", "Night"), ("pale", "Daylight")]
    return scene.finish(
        after, f"{day.day.day} {day.day:%B}, from midnight to midnight",
        f"On {day.day.day} {day.day:%B} the Sun rises at {clock(sunrise)} and "
        f"sets at {clock(sunset)}, and each row below the band shows one "
        "part of these 24 hours.",
        f"{'. '.join(texts)}.", legend,
    )


def made_of_scene(facts: dict) -> dict:
    """Draws how the points of the best date are made up."""
    window = best_choice(facts).best
    parts = {}
    for part in window.judgement.parts:
        parts[part.key] = part
    names = (
        ("star", "The Moon's star"), ("lagna", "Rising sign"),
        ("weekday", "Weekday"), ("tithi", "Tithi"),
        ("tara", "Your birth star"), ("moon", "Your Moon sign"),
    )
    rows = []
    for key, name in names:
        part = parts[key]
        look = "marigold" if part.points == part.most else "field"
        rows.append({
            "name": name, "value": part.points / part.most, "look": look,
            "text": f"{part.points} of {part.most}",
        })
    hour = 0
    for key in ("helper", "eighth", "from_birth"):
        hour += parts[key].points
    rows.append({
        "name": "Planets at that hour", "value": hour / 10,
        "look": "marigold" if hour == 10 else "field", "text": f"{hour} of 10",
    })
    extra = 0
    for _, points in window.judgement.extras:
        extra += points
    note = "A full bar means that this part could not be better."
    if extra > 0:
        note = f"{note} Small extras add {extra}, up to 100 in all."
    elif extra < 0:
        note = f"{note} Weaker conditions take {-extra} away."
    graphic = bars_scene(
        "best-day", f"What its {window.score} points are made of", note, rows,
        1,
    )
    graphic["legend"] = [
        {"look": "marigold", "label": "Full points"},
        {"look": "field", "label": "Part of the points"},
    ]
    return graphic


def scores_scene(facts: dict) -> dict:
    """Draws the points of the ten dates as bars."""
    rows = []
    compromise = False
    for number, choice in enumerate(facts["search"].choices):
        day = choice_date(choice)
        look = "marigold"
        if number == 0:
            look = "ink"
        elif choice.is_compromise:
            look = "field"
            compromise = True
        rows.append({
            "name": f"{day:%a}, {day.day} {day:%B}", "value": choice.best.score,
            "look": look, "text": score_words(choice),
        })
    graphic = bars_scene(
        "dates", "Ten dates by their points",
        "The full width stands for 100 points.", rows, 100,
    )
    legend = [
        {"look": "ink", "label": "Your best date"},
        {"look": "marigold", "label": "Keeps every rule"},
    ]
    if compromise:
        legend.append({"look": "field", "label": "A compromise"})
    graphic["legend"] = legend
    return graphic


def tara_scene(facts: dict) -> dict:
    """Draws the 27 stars, counted from the birth star, with the dates."""
    person = facts["search"].person
    dates = {}
    for choice in facts["search"].choices:
        star = choice.best.piece.star
        dates[star] = dates.get(star, 0) + 1
    scene = Scene(310)
    x, y = 160, 155
    part = 360 / 27
    texts = []
    looks = set()
    for step in range(27):
        star = (person.star + step) % 27
        tara, cycle = muhurta.tara_of(person.star, star)
        look = "field"
        if tara in muhurta.GOOD_TARAS:
            look = "marigold"
        elif tara in muhurta.CLOSED_TARAS and cycle == 1:
            look = "white"
        if facts["activity"] == "journey" and tara in muhurta.JOURNEY_TARAS:
            look = "white"
        looks.add(look)
        start = step * part
        scene.ring(x, y, 78, 106, start + 0.5, start + part - 0.5, look,
                   "fade", step // 3)
        point = point_at(x, y, 92, start + part / 2)
        scene.words(point[0], point[1] + 5, str(tara),
                    bold=tara in muhurta.GOOD_TARAS)
        for place in range(min(dates.get(star, 0), 4)):
            dot = point_at(x, y, 115 + place * 10, start + part / 2)
            scene.circle(dot[0], dot[1], 4, "ink", 1, "pop", step // 3 + 2)
        if star in dates:
            texts.append(f"{NAKSHATRAS[star]}, tara {tara}: {dates[star]}")
    scene.circle(x, y, 106, "line-ink", 1.5, "trace")
    scene.circle(x, y, 78, "line-ink", 1, "trace", 2)
    for turn in range(3):
        inner = point_at(x, y, 70, turn * 120)
        outer = point_at(x, y, 112, turn * 120)
        scene.line(*inner, *outer, "line-ink", 2)
        label = point_at(x, y, 50, turn * 120 + 60)
        scene.words(label[0], label[1] + 5, f"round {turn + 1}", look="muted")
    name = facts["birth_star"]
    size = 17 if len(name) < 12 else 14
    scene.words(x, y + 5, name, size, bold=True)
    legend = [("marigold", "Supports you"), ("field", "Counts in part")]
    if "white" in looks:
        legend.append(("white", "Not used"))
    legend.append(("ink", "One of your dates"))
    return scene.finish(
        "tara", "Your wheel of nine taras",
        f"The circle begins at the top with {name} and runs clockwise. The "
        "number in each part is its tara, and each point outside the circle "
        "is one of your dates.",
        f"Counted from {name}. Dates by star: {'. '.join(texts)}.", legend,
    )


def tithi_scene(facts: dict) -> dict:
    """Draws the 30 tithis of a lunar month with the ten dates."""
    lists = facts["lists"]
    dates = {}
    for choice in facts["search"].choices:
        tithi = choice.best.piece.tithi
        dates[tithi] = dates.get(tithi, 0) + 1
    scene = Scene(306)
    x, y = 160, 153
    texts = []
    for tithi in range(1, 31):
        level = level_in(tithi, lists.good_tithis, lists.fair_tithis)
        look = {"good": "marigold", "fair": "field", "none": "white"}[level]
        start = (tithi - 1) * 12
        scene.ring(x, y, 88, 112, start + 0.5, start + 11.5, look, "fade",
                   tithi // 3)
        point = point_at(x, y, 127, start + 6)
        number = (tithi - 1) % 15 + 1
        scene.words(point[0], point[1] + 5, str(number),
                    look="muted" if level == "none" else "text",
                    bold=level == "good")
        for place in range(min(dates.get(tithi, 0), 3)):
            dot = point_at(x, y, 80 - place * 10, start + 6)
            scene.circle(dot[0], dot[1], 4, "ink", 1, "pop", tithi // 3 + 2)
        if tithi in dates:
            texts.append(f"{tithi_text(tithi)}: {dates[tithi]}")
    scene.circle(x, y, 112, "line-ink", 1.5, "trace")
    scene.circle(x, y, 88, "line-ink", 1, "trace", 2)
    scene.words(x, y - 40, "new Moon", look="muted")
    scene.words(x, y + 50, "full Moon", look="muted")
    return scene.finish(
        "limb-tithi", "A lunar month for your purpose",
        "It begins at the top after the new Moon, and the full Moon is at "
        "the bottom. The right side is the bright half and the left side the "
        "dark half. Each point inside the circle is one of your dates.",
        f"Dates by tithi: {', '.join(texts)}.",
        [("marigold", "First choice"), ("field", "Allowed"),
         ("white", "Not used"), ("ink", "One of your dates")],
    )


def budget_scene(facts: dict) -> dict:
    """Draws where the hours of daylight went."""
    budget = facts["budget"]
    total = sum(budget.values())
    rows = []
    for key, name, look in (
        ("closed", "Closed by general rules", "field"),
        ("hours", "Rahu Kaal and the two others", "field"),
        ("lists", "Not in the lists", "field"),
        ("open", "Open for you", "marigold"),
    ):
        rows.append({
            "name": name, "value": budget[key], "look": look,
            "text": f"{round(budget[key])} hours",
        })
    graphic = bars_scene(
        "leave-hours", "Daylight of 90 days",
        f"The full width stands for all {round(total)} hours.", rows, total,
    )
    graphic["legend"] = [
        {"look": "field", "label": "Left out"},
        {"look": "marigold", "label": "Open for you"},
    ]
    return graphic


def lagna_scene(facts: dict) -> dict:
    """Draws the twelve rising signs with their points for the person."""
    rows = []
    most = 23
    for row in lagna_fits(facts):
        rows.append({
            "value": row["points"] / most, "text": str(row["points"]),
            "marked": row["points"] >= 20,
        })
    graphic = signs_scene(
        "fits-lagna", "Rising signs for you",
        "The numbers are points: 20 at most for the activity and 3 from your "
        "own chart.", rows,
    )
    graphic["legend"] = [
        {"look": "marigold", "label": "First choice, 20 points or more"},
        {"look": "field", "label": "Fewer points"},
    ]
    return graphic


# --- The top of the report ---------------------------------------------------

def short_date(day: date) -> str:
    """Takes a date. Gives "Thu 11 Feb"."""
    return f"{day:%a} {day.day} {day:%b}"


def next_two_point(facts: dict) -> str:
    """Gives the key point with the second and third date and their hours,
    or "" with fewer than three dates."""
    choices = facts["search"].choices
    if len(choices) < 3:
        return ""
    parts = []
    for choice in choices[1:3]:
        parts.append(
            f"{short_date(choice_date(choice))}, {best_hours(facts, choice)}"
        )
    return f"Next best: {parts[0]}, and {parts[1]}."


def next_month_point(facts: dict) -> str:
    """Gives the key point with every passing date of the next calendar
    month: "Every date that passes in January 2027: 4, 8 and 9.", or ""."""
    first = facts["search"].days[0].day.day
    month = first.month % 12 + 1
    year = first.year + (first.month == 12)
    name = f"{date(year, month, 1):%B %Y}"
    results = passing_by_month(facts).get(name, [])
    if not results:
        return ""
    days = []
    for result in results:
        days.append(str(result.day.day.day))
    line = f"Every date that passes in {name}: {join_words(days)}."
    if len(line) > 120:
        line = (
            f"In {name}, {len(days)} dates pass, from the {ordinal(int(days[0]))} "
            f"to the {ordinal(int(days[-1]))}."
        )
    return line


def key_points(facts: dict) -> list[str]:
    """Gives the report in four to six short lines. The first four make a
    card of dates that can be shared on its own: the best date, its points,
    the next two dates and the dates of the next month."""
    search = facts["search"]
    best = best_choice(facts)
    name = "Your best date"
    if best.is_compromise:
        name = "The nearest date, a compromise"
    elif facts["activity"] == "wedding":
        name = "First on the shortlist for your priest"
    points = [
        f"{name}: {date_text(choice_date(best))}, "
        f"{best_hours(facts, best)}.",
        f"It has {best.best.score} of 100 points, with the Moon in "
        f"{NAKSHATRAS[best.best.piece.star]} and "
        f"{sign_name(SIGNS[best.best.lagna])} rising.",
    ]
    for line in (next_two_point(facts), next_month_point(facts)):
        if line:
            points.append(line)
    points.append(
        f"{number_text(search.standard, 'date')} out of 90 "
        f"{'keeps' if search.standard == 1 else 'keep'} every rule, and "
        f"{len(search.to_leave_out)} are days to leave out."
    )
    points.append(kharmas_point(facts) or leo_point(facts) or (
        "Your dates were chosen by the day itself, as the muhurta books do."
    ))
    early = soonest(facts)
    if early is not best and len(points) < 6:
        points.append(
            f"The earliest of the ten is {date_text(choice_date(early))}, "
            f"with {best_or_compromise(early)}."
        )
    for line in maha_change_points(facts["book"]):
        if len(points) < 6:
            points.append(line)
    return points[:6]


def best_or_compromise(choice: Choice) -> str:
    """Takes a date. Gives "82 points" or "82 points, as a compromise"."""
    words = f"{choice.best.score} points"
    if choice.is_compromise:
        words += ", as a compromise"
    return words


def focus_planets(facts: dict) -> list[dict]:
    """Gives the planets to mark in the birth chart."""
    book = facts["book"]
    main = book["houses"][0]
    candidates = [
        ("Moon", "gives your birth star and Moon sign"),
        (main["lord"], f"rules your {ordinal(main['house'])} house"),
        (book["moon"]["lord"], "is the lord of your birth star"),
        (book["lagna_lord"], "rules your lagna"),
    ]
    return pick_focus(candidates)


def highlight(facts: dict) -> dict:
    """Gives the box at the top: the date and the hours."""
    best = best_choice(facts)
    small = "Your best date"
    if best.is_compromise:
        small = "The nearest date, a compromise"
    elif facts["activity"] == "wedding":
        small = "First date to discuss with your family priest"
    return {
        "small": small,
        "big": date_text(choice_date(best)),
        "note": f"{best_hours(facts, best)}, local time, {best.best.score} of "
                "100 points",
    }


def best_day_reasons(facts: dict) -> list[dict]:
    """Says why the planet of the best day opens the chapter on remedies."""
    day = choice_date(best_choice(facts))
    lord = WEEKDAY_LORDS[day.weekday()]
    return [reason(
        lord, "Your best day",
        f"Your best date, {day.day} {day:%B %Y}, is a {day:%A}, the day of "
        f"{with_the(lord)}.",
    )]


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, key points, drawings and sections.

    The shared chapters on planets and houses are left out: the short
    chapter on the houses of the activity and the day sheets take their
    pages.
    """
    shared, drawings = shared_chapters(facts["book"], HOW_MONTHS)
    chart_sections, chart_drawings = chart_chapter(facts)
    sheet_sections, sheet_drawings = sheets_chapter(facts)
    own = [
        band_scene(facts, best_choice(facts), "best-day"),
        made_of_scene(facts), scores_scene(facts), tithi_scene(facts),
        tara_scene(facts), budget_scene(facts), lagna_scene(facts),
        *chart_drawings, *sheet_drawings,
    ]
    sections = [
        *chapter(ANSWER, [answer_section(facts), best_day_section(facts)]),
        *shared["foundations"], *dates_chapter(facts), *limbs_chapter(facts),
        *taras_chapter(facts), *leave_chapter(facts),
        *when_chapter(facts, shared["when"]), *fits_chapter(facts),
        *chart_sections, *sheet_sections, *shared["year"],
        *shared["questions"],
        *remedies_chapter(
            "muhurta", facts["book"], best_day_reasons(facts),
            [ganesha_card()], listed=False,
        ),
        *method_sections(facts),
    ]
    ids = set()
    for item in sections:
        ids.add(item["id"])
    kept = []
    for graphic in drawings:
        if graphic["after"] in ids:
            kept.append(graphic)
    return {
        "highlight": highlight(facts),
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": calendar_scene(facts),
        "more_graphics": own + kept,
        "sections": sections,
    }


REPORT = ReportType(
    id="muhurta",
    icon="calendar",
    title="Muhurat Report (Good Dates)",
    subtitle="Good dates and hours for your occasion, checked against your "
             "own birth star, and for a wedding against both",
    group="Timing",
    promise="Ten good dates in the next 90 days, with hours and reasons.",
    details="You say what you want to begin and in which city. We search the "
            "next 90 days and give you ten dates with their best hours, a "
            "score and every reason, and the days to leave out. For a "
            "wedding, both birth stars count, and you also get every date of "
            "the next twelve months.",
    calculated="sunrise, tithi, nakshatra, yoga, karana and rising sign for "
               "every hour of 90 days in your city, the points of each date, "
               "and the taras from your birth star",
    calculate=calculate,
    build_text=build_text,
    full_price=SHORT_PRICE,
    method_label="Classical rules, modern points",
    method_note="The rules come from Muhurta Chintamani and Kalaprakasika. The "
                "points that rank the dates are our own. Vehicles, "
                "registrations and contracts use the nearest old rule.",
    charts=("d1",),
    pages=62,  # the median of 9 random charts; the sample has 62
    graphics=19,
    inside=(
        "Your single best date, with the hours",
        "Ten dates with a score and every reason",
        "For a wedding: both birth stars, and the dates of twelve months",
        "Rahu Kaal, Yamaganda, Gulika, Durmuhurtam and Varjyam for your city",
        "Your nine taras, and the days to leave out, explained calmly",
    ),
    needs="occasion",
)
