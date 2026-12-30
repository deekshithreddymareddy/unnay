# SPDX-License-Identifier: AGPL-3.0-or-later
"""Why somebody says "the kundli does not match": /kundli-not-matching.

Four reasons usually stand behind these words: a total below 18, a 0 for Nadi,
a 0 for Bhakoot, and Mangal dosha in one chart only. For two people the page
says which of them is there and which one a rule sets aside. The rule itself,
with its source, is in the Kundli Matching Report. Then it counts
the same pair the way that other apps do, with the two sides swapped, and with
a birth time that was a little earlier or later.

It adds no astrology: the points and the exceptions are those of
vama/matching.py and vama/question_manglik.py, as in the Kundli Matching
Report. The two steps of the form are in two_people.py. Nothing typed here is
saved.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache

from flask import Flask, render_template, url_for

from vama import ephemeris
from vama.chart import Chart
from vama.matching import (
    GROOM, MOST_POINTS, USUAL_MARK, Match, MoonPlace, match_moons,
    moon_place, place_of_pada, website_total,
)
from vama.planet_rules import join_words
from vama.question_manglik import MILD, answer_manglik
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE
from vama.reports.milan import CONSENT, MARS_COUNTS, mark_place, number_text
from vama.time_check import MINUTE, first_change

from .birth_form import BirthForm
from .extras import PERMISSION
from .guna_meaning import all_pairs, in_hundred
from .guna_score import MILAN_ID, score_link
from .in_report import lines_of
from .kundli_view import clock_text
from .places import PlaceIndex
from .star_doshas import CHECKS, DoshaCheck, dosha_facts
from .star_ids import whatsapp_link
from .two_people import TwoPeople, add_two_people

NOT_MATCHING = TwoPeople(
    name="Why a kundli does not match",
    path="/kundli-not-matching",
    answer_path="/kundli-not-matching/answer",
    endpoint="not_matching",
    answer_endpoint="not_matching_answer",
    template="not_matching.html",
    second_title="The second person",
    first_label="First person",
    change_label="Change the first person",
    permission=PERMISSION,
    purpose="look at the four reasons on the next page",
    button="Show the reasons",
    too_young=f"Both people have to be {MINIMUM_AGE} or older for this check.",
)

# What became of a reason: it is not there, a rule sets it aside, or it stands.
NOT_HERE, SET_ASIDE, STANDS = "Not here", "Set aside", "Stands"
PADAS = 27 * 4
PADA_DEGREES = 360 / PADAS
# The Moon needs five to seven hours for a pada: in days, a step that cannot
# jump over one, and a limit that always reaches the next.
STEP, LIMIT = 0.1, 0.5
# A change of pada this near to the birth time is named with its hour.
CLOSE_MINUTES = 60
# Counted in 120,000 random pairs of births in India from 1970 to 2008: in how
# many of 100 pairs Mangal dosha stands in one chart only, and how many have
# at least one of the four reasons, also one that a rule sets aside.
MANGAL_SHARE, ANY_SHARE = 49, 87


@dataclass(frozen=True)
class Reason:
    """One of the four reasons, for one pair."""

    name: str
    state: str  # NOT_HERE, SET_ASIDE or STANDS
    text: str


# --- The four reasons --------------------------------------------------------

def total_reason(match: Match) -> Reason:
    """Takes the match. Says if the total of the 36 points is below the
    mark."""
    points = f"{number_text(match.total)} of {MOST_POINTS} points"
    if match.total >= USUAL_MARK:
        return Reason(
            "A total below 18", NOT_HERE,
            f"The pair has {points}, {mark_place(match.total)} the usual "
            f"mark of {USUAL_MARK}.",
        )
    text = (
        f"The pair has {points}. The mark of {USUAL_MARK} is a custom, and "
        "the old verses we follow name no limit. A total this low always has "
        "a 0 for Nadi or Bhakoot in it."
    )
    zeros = [check.koota for check in CHECKS
             if not match.find(check.koota).points]
    if len(zeros) == len(match.set_aside):
        text += (
            " Here a rule sets that aside, but the points stay at 0, so the "
            "total stays low."
        )
    return Reason("A total below 18", STANDS, text)


def koota_reason(check: DoshaCheck, groom: MoonPlace, bride: MoonPlace
                 ) -> Reason:
    """Takes the Nadi or the Bhakoot check and both Moons. Gives the same
    result as the page of that check."""
    facts = dosha_facts(check, groom, bride)
    if not facts["meaning"]:
        return Reason(check.name, NOT_HERE, facts["text"])
    rule = facts["rule"]
    if rule is None:
        return Reason(
            check.name, STANDS, f"{facts['text']} {facts['meaning']}"
        )
    text = (
        f"{facts['text']} An old rule sets it aside, but the points stay at 0."
    )
    if rule.weaker:
        text += f" {facts['meaning']}"
    return Reason(check.name, SET_ASIDE, text)


def mangal_reason(groom: Chart, bride: Chart) -> Reason:
    """Takes both charts. Says if Mangal dosha is in one of them only."""
    name = "Mangal dosha in one chart only"
    found = {"groom": answer_manglik(groom), "bride": answer_manglik(bride)}
    at_first = [who for who, mars in found.items() if mars["yes_count"]]
    left = [who for who, mars in found.items() if MARS_COUNTS[mars["level"]]]
    if not at_first:
        return Reason(name, NOT_HERE, (
            "Mars is in none of the counted houses, in neither of the two "
            "charts."
        ))
    if len(left) == 2:
        return Reason(name, NOT_HERE, (
            "Mars counts in both charts, and by a widespread custom two such "
            "charts go together."
        ))
    if left:
        who = left[0]
        other = "bride" if who == "groom" else "groom"
        text = (
            f"Mars counts in the {who}'s chart and not in the {other}'s."
        )
        if found[who]["level"] == MILD:
            text += (
                " It shows from one of the three points only, and many "
                "astrologers give that little weight."
            )
        if len(at_first) == 2:
            text += (
                f" In the {other}'s chart a common exception takes it out. A "
                "family that counts no exceptions sees it in both charts, "
                "and then the custom calls them a match."
            )
        return Reason(name, STANDS, text)
    if len(at_first) == 2:
        return Reason(name, NOT_HERE, (
            "Mars counts in both charts at first, and a common exception "
            "takes it out of both. So the two charts are alike here."
        ))
    who = at_first[0]
    return Reason(name, SET_ASIDE, (
        f"Mars counts in the {who}'s chart at first, and a common exception "
        "takes it out."
    ))


def four_reasons(groom: Chart, bride: Chart) -> list[Reason]:
    """Takes both charts. Gives the four reasons in the order of the page."""
    his, hers = moon_place(groom), moon_place(bride)
    return [
        total_reason(match_moons(hers, his)),
        *(koota_reason(check, his, hers) for check in CHECKS),
        mangal_reason(groom, bride),
    ]


def open_lines(reasons: list[Reason]) -> list[str]:
    """Takes the four reasons. Says what the report adds to those that a rule
    sets aside and to those that stand."""
    aside = [in_sentence(reason.name) for reason in reasons
             if reason.state == SET_ASIDE]
    stand = [in_sentence(reason.name) for reason in reasons
             if reason.state == STANDS]
    lines = []
    if aside:
        lines.append(
            f"The rule that sets {join_words(aside)} aside, with its source, "
            "so that your priest can look it up."
        )
    if stand:
        lines.append(
            f"What {join_words(stand)} may and may not say about the two of "
            "you."
        )
    return lines


def in_sentence(name: str) -> str:
    """Takes the name of a reason. Gives it for the middle of a sentence."""
    if name.startswith("A "):
        return "a " + name[2:]
    return name


def headline(reasons: list[Reason]) -> tuple[str, str]:
    """Takes the four reasons. Gives the answer in a few words, and one or two
    sentences on it."""
    stand = [in_sentence(reason.name) for reason in reasons
             if reason.state == STANDS]
    aside = [in_sentence(reason.name) for reason in reasons
             if reason.state == SET_ASIDE]
    if stand:
        verb = "stands" if len(stand) == 1 else "stand"
        text = f"What stands: {join_words(stand)}."
        if aside:
            text += f" What a rule sets aside: {join_words(aside)}."
        return f"{len(stand)} of 4 reasons {verb}", text
    if aside:
        words = "The only reason is" if len(aside) == 1 else "All reasons are"
        return f"{words} set aside", (
            f"There is {join_words(aside)}, and a rule sets that aside. Ask "
            "whether the family's own check has counted the rule."
        )
    return "None of the four reasons", (
        "By the usual checks these two charts match. If somebody says that "
        "they do not, other birth details or other tables were used."
    )


# --- The same pair, counted another way --------------------------------------

@dataclass(frozen=True)
class Edge:
    """The moment nearest to a birth at which the Moon enters another pada."""

    minutes: int  # from the birth, always positive
    moment: datetime  # local time, to the full minute
    before: bool  # the other pada is the one before the birth
    moon: MoonPlace  # the Moon on the other side


def pada_number(julian_day: float) -> int:
    """Takes a Julian day. Gives the pada of the Moon, 0 to 107."""
    longitude = ephemeris.sidereal_longitude(julian_day, "Moon")
    return int(longitude / PADA_DEGREES) % PADAS


def pada_edges(chart: Chart) -> list[Edge]:
    """Takes a chart. Gives the last change of pada before the birth and the
    first one after it."""
    born = ephemeris.julian_day(chart.utc_time)
    here = pada_number(born)
    zone = chart.local_time.tzinfo
    edges = []
    for direction in (-1, 1):
        edge = first_change(pada_number, born, direction * STEP, LIMIT)
        minutes = int(abs(edge - born) / MINUTE)
        moment = chart.utc_time + timedelta(minutes=direction * minutes)
        star, pada = divmod((here + direction) % PADAS, 4)
        edges.append(Edge(
            minutes, moment.astimezone(zone), direction < 0,
            place_of_pada(star, pada + 1),
        ))
    return edges


def span_text(minutes: int) -> str:
    """Takes minutes. Gives "47 minutes" or "2 hours and 10 minutes"."""
    hours, rest = divmod(minutes, 60)
    words = []
    if hours:
        words.append(f"{hours} hour{'s' if hours > 1 else ''}")
    if rest or not hours:
        words.append(f"{rest} minute{'s' if rest != 1 else ''}")
    return " and ".join(words)


def time_rows(first: Chart, second: Chart, side: str
              ) -> tuple[list[tuple[str, float]], str]:
    """Takes both charts and the side of the first. Gives the totals for a
    birth time across a near change of pada, and a line on how far both times
    may be wrong before a point can change."""
    moons = [moon_place(first), moon_place(second)]
    rows, nearest = [], LIMIT * 24 * 60
    for number, (chart, name) in enumerate(
        ((first, "first"), (second, "second"))
    ):
        for edge in pada_edges(chart):
            nearest = min(nearest, edge.minutes)
            if edge.minutes >= CLOSE_MINUTES:
                continue
            pair = list(moons)
            pair[number] = edge.moon
            groom, bride = pair if side == GROOM else reversed(pair)
            word = "before" if edge.before else "after"
            rows.append((
                f"The {name} person born {word} {clock_text(edge.moment)}",
                match_moons(bride, groom).total,
            ))
    line = (
        f"Each birth time could be wrong by {span_text(int(nearest))}, and "
        "the points would stay the same."
    )
    if nearest < 5:
        line = (
            "One of the two births lies within minutes of a change in the "
            "Moon's place, so the exact time matters for the points."
        )
    return rows, line


def other_counts(first: Chart, second: Chart, side: str) -> dict:
    """Takes both charts and the side of the first. Gives the total of this
    page and those that somebody else may have found."""
    groom, bride = moon_place(first), moon_place(second)
    if side != GROOM:
        groom, bride = bride, groom
    match = match_moons(bride, groom)
    close, line = time_rows(first, second, side)
    rows = [
        ("Counted as on this page", match.total),
        ("With the Gana table that some apps use", website_total(match)),
        ("With groom and bride swapped", match_moons(groom, bride).total),
        *close,
    ]
    return {
        "rows": [
            (name, f"{number_text(total)} of {MOST_POINTS}")
            for name, total in rows
        ],
        "same": len({total for _name, total in rows}) == 1,
        "time_line": line,
    }


# --- How common the reasons are ----------------------------------------------

@lru_cache(maxsize=1)
def shares() -> dict[str, str]:
    """Gives how many of all pairs of birth stars have each reason, such as
    "30 in 100". Mars needs the full charts, so MANGAL_SHARE has it."""
    pairs = all_pairs()

    def share(test) -> str:
        """Takes a test for one pair. Gives how many pass it."""
        return in_hundred(sum(map(test, pairs)), len(pairs))

    return {
        "low": share(lambda pair: pair.total < USUAL_MARK),
        "nadi": share(lambda pair: pair.nadi_zero),
        "bhakoot": share(lambda pair: pair.bhakoot_zero),
    }


# --- The page ----------------------------------------------------------------

def add_not_matching(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the check, and lists its form
    in the sitemap."""
    report = find_report(MILAN_ID)
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("not_matching")]
    )

    def show_reasons(first: BirthForm, second: BirthForm, side: str) -> str:
        """Takes the two checked forms and the side of the first person.
        Gives the page with the four reasons."""
        charts = first.chart, second.chart
        groom, bride = charts if side == GROOM else reversed(charts)
        reasons = four_reasons(groom, bride)
        result, summary = headline(reasons)
        facts = report.calculate(
            first.chart, app.config["NOW"](),
            {"chart": second.chart, "buyer_is": side},
        )
        counts = other_counts(*charts, side)
        link = score_link(*charts, side)["link"]
        return render_template(
            "not_matching_answer.html", result=result, summary=summary,
            reasons=reasons, counts=counts, consent=CONSENT, side=side,
            lines=lines_of(MILAN_ID, facts, *open_lines(reasons)),
            first=first.values, second=second.values, report=report,
            link=link, stands=STANDS, whatsapp=whatsapp_link(
                f"We looked at the four usual reasons for \"kundli not "
                f"matching\". {result}. The total is {counts['rows'][0][1]}. "
                f"All eight kootas: {link}"
            ),
        )

    add_two_people(
        app, places, NOT_MATCHING,
        # A function: the count takes half a second, so not at the start.
        {"report": report, "shares": shares, "usual_mark": USUAL_MARK,
         "mangal_share": MANGAL_SHARE, "any_share": ANY_SHARE},
        show_reasons,
    )
