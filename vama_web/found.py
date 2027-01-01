"""One true line for each paid report about the chart on the kundli page, and
the answers of "Ask your chart" (ask_chart.py).

A visitor sees what a report has already found in their own chart, without its
dates or its answer, which are in the report. Every number comes from the
report's own calculate function, so the line and the report always agree.
"""

from dataclasses import dataclass
from datetime import date, datetime
from functools import lru_cache

from vama import Chart
from vama.matching import match_moons, moon_place, place_of_pada
from vama.reports import find_report
from vama.reports.base import age_on, is_old_enough
from vama.reports.places import OF_FIVE_SIGNS, abroad_facts
from vama.reports.spouse import sooner_month, sooner_rivals

from .ask_chart import answers
from .in_report import many
from .meeting import is_asked_first, meeting_answer
from .saved_charts import chart_from_birth

# The reports whose facts need only the birth details. The report about places
# is not among them: its line needs one small part of it, and the rest
# measures the way from hundreds of cities to every planet line.
FROM_REPORTS = (
    "spouse", "love", "career", "business", "wealth", "yogas", "karmic",
    "year",
)
PASS_POINTS = 18  # of 36, the usual pass mark for a match
# Above this age the lines are left out. They name ages some years ahead, and
# such a chart is mostly made for an ancestor or a famous person.
OLDEST_AGE = 90


def age_in(chart: Chart, month) -> int:
    """Takes a chart and a Month. Gives the person's age as it begins."""
    return age_on(chart.local_time.date(), date(month.year, month.month, 1))


def has_lines(chart: Chart, now: datetime) -> bool:
    """Takes a chart and the time. True if the person is an adult and not
    older than OLDEST_AGE."""
    today = now.astimezone(chart.local_time.tzinfo).date()
    age = age_on(chart.local_time.date(), today)
    return is_old_enough(chart, now) and age <= OLDEST_AGE


def sooner_age(chart: Chart, facts: dict) -> int | None:
    """Takes the facts of Marriage Timing. Gives the age at which months
    begin that score almost the same as the most favourable half-year and
    lie before it (spouse.sooner_month), or None if that age is not lower.
    """
    month = sooner_month(facts["book"]["timing"])
    if month is None:
        return None
    age = age_in(chart, month)
    if age >= age_in(chart, facts["main"]["start"]):
        return None
    return age


def spouse_ages(chart: Chart, facts: dict) -> str:
    """Gives "Age 32", or with an earlier time that scores almost the same
    "Age 30 or 32" (a separate half-year) or "Age 30 to 32" (support stays
    close to its highest all the way)."""
    age = age_in(chart, facts["main"]["start"])
    sooner = sooner_age(chart, facts)
    if sooner is None:
        return f"Age {age}"
    if sooner_rivals(facts["book"]["timing"]):
        return f"Age {sooner} or {age}"
    return f"Age {sooner} to {age}"


def spouse_line(chart: Chart, facts: dict) -> str:
    """Gives the age at the most favourable time for marriage, and the
    earlier age at which the months already come close to it, if any."""
    age = age_in(chart, facts["main"]["start"])
    sooner = sooner_age(chart, facts)
    if sooner is not None:
        return (
            "Your months for marriage come close to their best when you are "
            f"{sooner}, and score highest when you are {age}."
        )
    return f"Your most favourable half-year begins when you are {age}."


def milan_line(chart: Chart) -> str:
    """Gives how many of the 108 star padas reach 18 points with this Moon."""
    own = moon_place(chart)
    as_groom = as_bride = 0
    for star in range(27):
        for pada in range(1, 5):
            other = place_of_pada(star, pada)
            as_groom += match_moons(other, own).total >= PASS_POINTS
            as_bride += match_moons(own, other).total >= PASS_POINTS
    return (
        f"Of the 108 star padas, {as_groom} reach {PASS_POINTS} points with "
        f"yours if you are the groom, {as_bride} if you are the bride."
    )


def rules(count: int, first: bool = False) -> str:
    """Takes a count. Gives "2 rules" or "1 rule", and "no rule" for 0."""
    if count:
        return many(count, "rule")
    return "No rule" if first else "no rule"


def love_line(facts: dict) -> str:
    """Gives how many rules speak for each side, not which side leads."""
    love = sum(row["points"] > 0 for row in facts["love_rows"])
    family = sum(row["points"] > 0 for row in facts["family_rows"])
    return (
        f"{rules(love, first=True)} for your own choice and "
        f"{rules(family)} for family involvement."
    )


def career_line(chart: Chart, facts: dict) -> str:
    """Gives the age at the strongest stretch for work."""
    age = age_in(chart, facts["book"]["timing"].best.start)
    return f"Your strongest half-year for work begins at age {age}."


def business_line(facts: dict) -> str:
    """Gives how many rules speak for each side, not which side leads."""
    business = sum(row["points"] > 0 for row in facts["business_rows"])
    job = sum(row["points"] > 0 for row in facts["job_rows"])
    return (
        f"{rules(business, first=True)} for your own business and "
        f"{rules(job)} for a job."
    )


def wealth_line(chart: Chart, facts: dict) -> str:
    """Gives the age at the strongest stretch for income."""
    age = age_in(chart, facts["timing"].best.start)
    return f"For income, your strongest half-year begins at age {age}."


def yogas_line(facts: dict) -> str:
    """Gives how rare the rarest yoga of the chart is, or "" without yogas."""
    shares = [item["share"] for item in facts["yogas"] if item.get("share")]
    if not shares:
        return ""
    return f"Your rarest yoga is found in about {min(shares)}% of charts."


def places_line(abroad: dict) -> str:
    """Takes abroad_facts. Gives how many of the five signs for a life abroad
    the chart has."""
    count = abroad["count"]
    return (
        f"{OF_FIVE_SIGNS[count]} for a life abroad "
        f"{'is' if count < 2 else 'are'} present in your chart."
    )


def year_line(facts: dict) -> str:
    """Gives how many of the next twelve months are stronger, for the side of
    life that has the most of them."""
    best, most = "", 0
    for name in ("love", "work", "money"):
        count = sum(row["band"] == "stronger"
                    for row in facts["sides"][name]["months"])
        if count > most:
            best, most = name, count
    if not most:
        return "Your next 12 months suit preparing more than pushing."
    return (
        f"{most} of your next 12 months {'is' if most == 1 else 'are'} "
        f"stronger for {best}."
    )


def karmic_line(facts: dict) -> str:
    """Gives the age at the next full return of the nodes, or ""."""
    for item in facts["returns"]:
        if item["full"] and not item["past"]:
            age = int(item["years_old"])
            return f"Rahu and Ketu return to their birth places at age {age}."
    return ""


@dataclass(frozen=True)
class Found:
    """What the kundli page shows from the reports."""

    lines: dict[str, str]  # report id: its line, left out if there is none
    answers: list[dict]  # see answers() in ask_chart.py
    meeting: dict | None  # see meeting_answer() in meeting.py


@lru_cache(maxsize=256)
def read_reports(local_time: str, latitude: float, longitude: float, tz: str,
                 hour: datetime) -> Found:
    """Takes saved birth details and the current hour. Gives the lines
    and the answers.

    It takes about 0.2 seconds, so the result is kept in memory until the
    hour is over or 256 other charts were shown.
    """
    chart = chart_from_birth({
        "local_time": local_time, "latitude": latitude,
        "longitude": longitude, "tz": tz,
    })
    facts = {}
    for report_id in FROM_REPORTS:
        facts[report_id] = find_report(report_id).calculate(chart, hour)
    lines = {
        "spouse": spouse_line(chart, facts["spouse"]),
        "milan": milan_line(chart),
        "love": love_line(facts["love"]),
        "career": career_line(chart, facts["career"]),
        "business": business_line(facts["business"]),
        "wealth": wealth_line(chart, facts["wealth"]),
        "yogas": yogas_line(facts["yogas"]),
        "places": places_line(abroad_facts(chart, hour)),
        "karmic": karmic_line(facts["karmic"]),
        "year": year_line(facts["year"]),
    }
    lines = {name: line for name, line in lines.items() if line}
    meeting = None
    if is_asked_first(chart, hour):
        meeting = meeting_answer(
            facts["love"], spouse_ages(chart, facts["spouse"])
        )
    return Found(lines, answers(chart, facts, lines), meeting)


def found_for(birth: dict, now: datetime) -> Found:
    """Takes saved birth details and the time. Gives read_reports for them."""
    return read_reports(
        birth["local_time"], birth["latitude"], birth["longitude"],
        birth["tz"], now.replace(minute=0, second=0, microsecond=0),
    )
