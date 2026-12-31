"""Honest words for our own month scores. Every book uses this module.

The scores of the months come from the timing of a report (topic_timing.py or
marriage_months.py). Nothing here changes a score, a window or a rule. This
module only decides how the months are described:

1. Bands. Each month is "stronger", "ordinary" or "quieter" for this person:
   the top, middle and bottom third of the range between their own lowest and
   highest month. When that range is under EVEN_SPREAD, all months are
   "ordinary" and the months are called even.
2. Near ties. A six-month stretch is "close" when its average is within
   CLOSE_MARGIN of the strongest one. Close stretches that touch the strongest
   one form one span. "No other stretch has more support" is only said when
   every separate stretch is more than CLOSE_MARGIN lower.
3. Low support. When no six months reach SUPPORTIVE, the book says so once.
4. The next twelve months. Every book has one line about them: the nearest
   run of stronger months, or the best months of the coming year compared
   with each other, or the next dasha change when the year is even.
5. Far windows and the edge of the report get their own lines.
6. The names of the windows come from WindowNames, so a report can use its
   own words.
7. Ages. Only the age at the start of a period is shown, never one above
   OLDEST_AGE, and never in a section that an AI may rewrite.
8. A new mahadasha inside the months of the report is a headline fact.

All of this is our own way of wording our own scores (a modern method). The
cut-offs are in DECISIONS.md.
"""

from dataclasses import dataclass, field
from datetime import date

from ..planet_rules import join_words
from ..spouse_timing import Month
from ..topic_timing import GOOD_FROM, Stretch, make_stretch, one_decimal
from .base import age_on, with_the

EVEN_SPREAD = 1.0  # points between the lowest and the highest month
CLOSE_MARGIN = 0.5  # points of average between two close stretches
NEAR_MONTHS = 18  # how far away the nearest good stretch may begin
NEXT_MONTHS = 12  # the months of "the coming year"
SOON_MONTHS = 2  # a strongest stretch this close is also the nearest one
EDGE_MONTHS = 6  # the last months of a report, where support may go on
SUPPORTIVE = GOOD_FROM  # 5.5, the mark that our scale calls supportive
# How the months are named after they are scored: a paragraph of its own at
# the start of the chapter on dates. A book whose bands have other names
# (NAMES of its topic) writes its own.
HOW_NAMED = (
    "The book then compares your months with each other: the top third of "
    "your own range counts as stronger, the middle third as ordinary and the "
    "bottom third as quieter. When all your months lie within one point of "
    "each other, they count as even. On the scale itself, six months that "
    "average 5.5 or more count as supportive."
)
VERY_QUIET = 1.0  # a score below this is never printed in running text
OLDEST_AGE = 75  # no higher age is ever printed
FEW_MONTHS = 2  # so few lower months are named instead of the others
SHORTEST_RUN = 2  # months in a row that make a "stretch" of stronger months
# "Nothing here asks you to wait" is only said when the nearest good stretch
# opens within this many months.
WAIT_FREE_MONTHS = 3
WAIT_WORDS = "Nothing here asks you to wait. "
KEY_POINT_MAX = 120  # the longest key point, in characters
# A short line (next_year_line(short=True)) leaves this many characters of
# the key point for a book's own words, such as "The nearest good common
# stretch" in place of "Your nearest good stretch".
SHORT_ROOM = 15
# Three months in a row or more are written as a range in a list of months.
RANGE_FROM = 3
# A tiny amount, so that 6.1 - 5.6 counts as 0.5 although floats differ.
TINY = 1e-6

BANDS = ("stronger", "ordinary", "quieter")


@dataclass(frozen=True)
class WindowNames:
    """The words a book uses for its windows and its months.

    A report may pass its own, such as harmony: "Calmest", "Also calm" and
    "Most strained". Empty texts switch a line off.
    """

    # The heading of the chapter on dates, before " until November 2031".
    # {topic} is the name of the topic. "Your plans windows" would not be
    # English, so the Year Ahead Report sets its own.
    heading: str = "Your {topic} windows"
    strongest: str = "Strongest stretch"
    another: str = "Next strongest stretch"
    quiet: str = "Quietest stretch"
    quiet_note: str = "good for preparing and finishing"
    least: str = "Least supported stretch"
    least_note: str = "still ordinary for you"
    # A quietest stretch in the quieter band that still averages SUPPORTIVE
    # or more is called least supported, with this note and the sentence
    # below in the chapter on dates, when a report sets them. "" keeps the
    # rule by band only.
    supportive_note: str = ""
    supportive_line: str = ""
    # The second window when it averages more than the strongest one. This
    # happens when a report ranks its windows by its own rule (the marriage
    # timing counts signals first), so "next strongest" would be untrue.
    also: str = "Another strong stretch"
    # Said of such a window. {dates} is "April 2033 to September 2033".
    higher_rival: str = (
        "On average, {dates} scores a little higher on our scale; this "
        "report ranks its stretches by its own rule, explained above."
    )
    # Said of two or more such windows in one sentence. {dates} is "April
    # 2027 to September 2027 and May 2028 to October 2028".
    higher_rivals: str = (
        "On average, {dates} score a little higher on our scale; this "
        "report ranks its stretches by its own rule, explained above."
    )
    # The short words over the boxes of the timeline drawing.
    labels: dict = field(default_factory=lambda: {
        "strongest": "Strongest", "another": "Next", "quiet": "Quietest",
        "least": "Least", "also": "Also strong",
    })
    # What a month of each band is called.
    bands: dict = field(default_factory=lambda: {
        "stronger": "stronger", "ordinary": "ordinary", "quieter": "quieter",
    })
    # The first sentence of a month card. {month} is "March 2027", {dasha} is
    # ", in the antardasha of Venus" or "".
    month_leads: dict = field(default_factory=lambda: {
        "stronger": "{month} is one of your stronger months for this "
                    "theme{dasha}.",
        "ordinary": "{month} gives ordinary support{dasha}: steady work on "
                    "this theme pays.",
        "quieter": "{month} is one of your quieter months{dasha}: prepare "
                   "this theme rather than launch it.",
    })
    # The first sentence of a card whose month goes on like the one before,
    # in the same band and the same antardasha. month_lead adds how its
    # support compares.
    month_again: dict = field(default_factory=lambda: {
        "stronger": "{month} is still one of your stronger months",
        "ordinary": "{month} is an ordinary month again",
        "quieter": "{month} is still one of your quieter months",
    })
    # Tips for the strongest stretch. {start} is its first month.
    open_tip: str = (
        "Your strongest stretch is open already. Choose the one step that "
        "matters most and begin with it."
    )
    near_tip: str = (
        "Your strongest stretch opens in {start}. Choose the one step that "
        "matters most and get it ready now."
    )
    middle_tip: str = (
        "Note {start}, the first month of your strongest stretch, and use the "
        "months before it to get ready."
    )
    # {line} is the line about the next twelve months. "Nothing here asks
    # you to wait" (WAIT_WORDS) is only kept when wait_is_free is true; see
    # far_tip_text.
    far_tip: str = "Nothing here asks you to wait. {line}"
    # The nearest run of stronger months, in the card tags, the tips and the
    # line about the next twelve months, so that a book calls it by one name
    # everywhere. A book may set its own, such as "nearest run of stronger
    # months"; {dates} is "July to October 2027".
    nearest: str = "nearest good stretch"
    nearest_line: str = "Your nearest good stretch runs from {dates}."
    # Used when no six months reach SUPPORTIVE. "" switches the line off.
    low_even: str = (
        "No six months here reach 5.5 of 10, the mark our scale calls "
        "supportive. Your support is fairly even, so effort and offers matter "
        "more than timing. Your strongest stretch is still the best place for "
        "a first step."
    )
    low_spread: str = (
        "No six months here reach 5.5 of 10, the mark our scale calls "
        "supportive; compare your months with each other."
    )
    # Said of a named stretch when the table of all months calls some of
    # its months by another name: quieter months in the strongest or the
    # next strongest stretch, stronger ones in the quietest (inside_line).
    # {months} is "March 2030" or "September and October 2027", {band} the
    # word of the book for such a month.
    inside_one: str = (
        "Of its months, {months} is one of your {band} months by itself"
    )
    inside_many: str = (
        "Of its months, {months} are among your {band} months by themselves"
    )
    # Added when the other months stand in one row.
    inside_rest: str = "the support lies in {months}"
    # Said when the whole next strongest stretch lies in the quieter third
    # of the range, and what its line in the box of findings ends with.
    another_quiet: str = (
        "It has the most support apart from the strongest stretch, but its "
        "months lie in the {band} third of your own range: the better part "
        "of a quiet time."
    )
    quiet_part: str = "in the {band} part of your range"
    # The same of the strongest stretch, when single months stand far above
    # every six months in a row.
    best_quiet: str = (
        "Single months score higher, so these months lie in the {band} third "
        "of your own range; no six months in a row have more support."
    )


NAMES = WindowNames()
# From this many points on, a month has "more" support than the one before,
# and below it "a little more".
CLEAR_STEP = 1


def month_lead(
    names: WindowNames, row: dict, band: str, dasha: str,
    before: dict | None = None,
) -> str:
    """Gives the first sentence of a month card.

    row holds "month" and "score", and before says the same of the month
    before with its "band" and "dasha". Until 30 December 2026 every card
    opened with the full sentence, and in a mean year seven of the twelve
    cards said the same. A month that goes on like the one before is now
    compared with it.
    """
    month = row["month"]
    if not before or (before["band"], before["dasha"]) != (band, dasha):
        return names.month_leads[band].format(month=month, dasha=dasha)
    step = round(row["score"] - before["score"], 1)
    than = f"the same support as {before['month']}"
    if step:
        size = "" if abs(step) >= CLEAR_STEP else "a little "
        side = "more" if step > 0 else "less"
        than = f"{size}{side} support than {before['month']}"
    return f"{names.month_again[band].format(month=month)}, with {than}."


# --- Months as words --------------------------------------------------------

def month_name(month: Month) -> str:
    """Takes a month. Gives its name without the year: "March"."""
    return f"{month.middle:%B}"


def span_text(first: Month, last: Month) -> str:
    """Takes two months. Gives "July to October 2027", "March and April
    2027", "December 2026 to February 2027" or one month.
    """
    if first == last:
        return str(first)
    if first.year == last.year:
        joint = " to "
        if last - first == 1:
            joint = " and "
        return f"{month_name(first)}{joint}{last}"
    if last - first == 1:
        return f"{first} and {last}"
    return f"{first} to {last}"


def from_to(first: Month, last: Month) -> str:
    """Takes two months. Gives them for "from ... ": "July to October 2027"
    or "December 2026 to January 2027". Never "and".
    """
    if first == last:
        return str(first)
    if first.year == last.year:
        return f"{month_name(first)} to {last}"
    return f"{first} to {last}"


def runs_in(months: list[Month]) -> list[list[Month]]:
    """Takes months in date order. Gives them in groups of months in a row:
    [Jan, Feb, Mar, Jun] gives [[Jan, Feb, Mar], [Jun]].
    """
    groups = []
    for month in months:
        if groups and month - groups[-1][-1] == 1:
            groups[-1].append(month)
        else:
            groups.append([month])
    return groups


def months_text(months: list[Month]) -> str:
    """Takes months in date order. Gives them as words.

    Months in a row are a span ("June to October 2027"). Others are a list
    in which RANGE_FROM or more months in a row are a range: "December 2026
    to May 2027 and November 2027", "January to March, June and August
    2027". In one year, only the last part carries the year.
    """
    if not months:
        return ""
    groups = runs_in(months)
    if len(groups) == 1:
        return span_text(months[0], months[-1])
    one_year = all(month.year == months[0].year for month in months)
    parts = []
    for group in groups:
        if len(group) >= RANGE_FROM:
            if one_year:
                parts.append(f"{month_name(group[0])} to "
                             f"{month_name(group[-1])}")
            else:
                parts.append(from_to(group[0], group[-1]))
            continue
        for month in group:
            parts.append(month_name(month) if one_year else str(month))
    if one_year:
        parts[-1] = f"{parts[-1]} {months[-1].year}"
    return f"{', '.join(parts[:-1])} and {parts[-1]}"


def breaks_text(spans: list[str]) -> str:
    """Takes the pauses in a planet's visit, like "from October 2029 to April
    2030". Gives the end of a sentence that names them, or "" without one.
    """
    if not spans:
        return ""
    if len(spans) == 1:
        return f", with a break {spans[0]}"
    return f", with breaks {join_words(spans)}"


def number_text(score: float) -> str:
    """Takes a score. Gives it for running text: never a number below 1.

    A score just under SUPPORTIVE, such as 5.47, is shown as 5.4 and not
    rounded up to 5.5 (one_decimal), so that a printed 5.5 always counts as
    supportive and never stands next to "No six months here reach 5.5".
    """
    if score < VERY_QUIET:
        return "under 1"
    return f"{one_decimal(score)}"


# --- Bands -----------------------------------------------------------------

def scores_of(timing) -> list[float]:
    """Takes a timing. Gives the score of each of its months."""
    return [month.score for month in timing.months]


def score_range(timing) -> tuple[float, float]:
    """Takes a timing. Gives the lowest and the highest month score."""
    scores = scores_of(timing)
    return min(scores), max(scores)


def is_even(timing) -> bool:
    """True when all months lie within EVEN_SPREAD of each other."""
    low, high = score_range(timing)
    return high - low < EVEN_SPREAD - TINY


def band_in(low: float, high: float, score: float) -> str:
    """Takes a range and a score. Gives the third of the range it is in.

    A range under EVEN_SPREAD has only "ordinary" months.
    """
    if high - low < EVEN_SPREAD - TINY:
        return "ordinary"
    third = (high - low) / 3
    if score >= high - third - TINY:
        return "stronger"
    if score <= low + third + TINY:
        return "quieter"
    return "ordinary"


def band_of(timing, score: float) -> str:
    """Takes a timing and a score. Gives "stronger", "ordinary" or "quieter"
    for this person: the third of their own range that the score is in.
    """
    low, high = score_range(timing)
    return band_in(low, high, score)


def bands(timing) -> list[str]:
    """Takes a timing. Gives the band of each of its months."""
    low, high = score_range(timing)
    return [band_in(low, high, score) for score in scores_of(timing)]


# --- Stretches ---------------------------------------------------------------

def total_of(timing, first: int, length: int) -> float:
    """Takes a place and a length. Gives the sum of those months' scores."""
    total = 0.0
    for month in timing.months[first:first + length]:
        total += month.score
    return total


def average_of(timing, stretch) -> float:
    """Takes a stretch. Gives its average, not rounded."""
    return total_of(timing, stretch.first, stretch.length) / stretch.length


def stretch_band(timing, stretch) -> str:
    """Takes a stretch. Gives the band of its average."""
    return band_of(timing, average_of(timing, stretch))


def overlaps(first: int, length: int, other_first: int, other_last: int) -> bool:
    """True if the months first ... first + length - 1 touch the places
    other_first ... other_last.
    """
    return first <= other_last and other_first <= first + length - 1


def is_close(total: float, best_total: float, length: int) -> bool:
    """True if a stretch's average is within CLOSE_MARGIN of the best one."""
    return best_total - total <= CLOSE_MARGIN * length + TINY


def full_span_places(timing) -> tuple[int, int]:
    """Gives the first and last place of the strongest stretch joined with
    every close stretch that overlaps it or follows right after it, again
    and again.

    Six such months can hold a lower month, so the span that is printed,
    and outside which the other stretches are chosen, is span_places.
    """
    best = timing.best
    length = best.length
    best_total = total_of(timing, best.first, length)
    close = []
    for first in range(len(timing.months) - length + 1):
        if is_close(total_of(timing, first, length), best_total, length):
            close.append(first)
    low = best.first
    high = best.first + length - 1
    grown = True
    while grown:
        grown = False
        for first in close:
            last = first + length - 1
            if first <= high + 1 and last >= low - 1:
                if first < low or last > high:
                    low = min(low, first)
                    high = max(high, last)
                    grown = True
    return low, high


def span_places(timing) -> tuple[int, int]:
    """Gives the first and last place of the span around the strongest
    stretch in which support stays close to its highest.

    It is the strongest stretch with the stronger months on both sides of
    it, as far as full_span_places reaches. Six months can average close to
    the strongest stretch although one of them is low, and then a report
    said "support stays close to its highest from November 2028" while that
    November had 3 points and the top 6 (30 December 2026: 111 of 160
    results had such a month). When all months are even, none is lower.

    The strongest stretch is never cut, and neither are six months with
    the same points that begin inside the span or right after it: a
    sentence may name them as "within that span".
    """
    low, high = full_span_places(timing)
    if is_even(timing):
        return low, high
    best = timing.best
    length = best.length
    best_total = total_of(timing, best.first, length)
    first = best.first
    last = best.first + length - 1
    # The strongest stretch is the earliest of equal ones, so these follow.
    for place in range(best.first + 1, high - length + 2):
        if place > last + 1:
            break
        if total_of(timing, place, length) >= best_total - TINY:
            last = place + length - 1
    month_bands = bands(timing)
    while first > low and month_bands[first - 1] == "stronger":
        first -= 1
    while last < high and month_bands[last + 1] == "stronger":
        last += 1
    return first, last


def close_span(timing) -> tuple[Month, Month]:
    """Gives the first and last month of the span in which support stays
    close to its highest (see span_places).
    """
    low, high = span_places(timing)
    return timing.months[low].month, timing.months[high].month


def span_is_wider(timing) -> bool:
    """True if the close span is longer than the strongest stretch."""
    low, high = span_places(timing)
    return high - low + 1 > timing.best.length


def rivals(timing) -> list[Stretch]:
    """Gives the stretches that do not overlap the strongest one and whose
    average is within CLOSE_MARGIN of it, in date order.

    Of overlapping candidates, one that lies clear of the close span is
    kept before one that reaches into it, and then the one with the most
    support. A report names only those clear of the span, and six months
    beyond a quieter month are not lost to six that straddle it.
    """
    best = timing.best
    length = best.length
    best_total = total_of(timing, best.first, length)
    low, high = span_places(timing)
    candidates = []
    for first in range(len(timing.months) - length + 1):
        if overlaps(first, length, best.first, best.first + length - 1):
            continue
        total = total_of(timing, first, length)
        if is_close(total, best_total, length):
            in_span = overlaps(first, length, low, high)
            candidates.append((in_span, -total, first))
    candidates.sort()
    chosen = []
    for _, _, first in candidates:
        if any(overlaps(first, length, other, other + length - 1)
               for other in chosen):
            continue
        chosen.append(first)
    chosen.sort()
    return [make_stretch(list(timing.months), first, length)
            for first in chosen]


def sooner_rival(timing):
    """Gives the first stretch that averages within CLOSE_MARGIN of the
    strongest one, lies apart from the close span and begins before it.
    None if there is none: then the strongest stretch is the first time
    with that much support.
    """
    low, high = span_places(timing)
    for rival in rivals(timing):
        if overlaps(rival.first, rival.length, low, high):
            continue
        if rival.first < timing.best.first:
            return rival
    return None


def sooner_first(timing) -> str:
    """Gives "January to June 2030 scores almost as high and comes first",
    without a full stop, when six months before the strongest stretch
    average within CLOSE_MARGIN of it (sooner_rival). "" if none does.

    For a box or a line that names only the strongest stretch: a reader
    should not take the later dates for the first good time.
    """
    rival = sooner_rival(timing)
    if rival is None:
        return ""
    dates = from_to(rival.start, rival.end)
    return f"{dates} scores almost as high and comes first"


WAIT = "the later dates"


def sooner_note(timing, named: list, short: bool = False) -> str:
    """Gives the sentence that follows "Support is almost as high from
    ..." when one of the close stretches comes before the strongest one:
    there is no need to wait for the later dates. "" if none does.

    named are the stretches which that sentence names. If it names only
    the sooner one, "It" stands for it. short gives "January to June 2030"
    for a text that no AI rewrites.
    """
    return note_on(sooner_rival(timing), named, short)


def note_on(rival, named: list, short: bool = False) -> str:
    """Takes the close stretch that comes first, or None, and the stretches
    the sentence before names. Gives the sentence of sooner_note."""
    if rival is None:
        return ""
    subject = f"{rival.start} to {rival.end}"
    if short:
        subject = from_to(rival.start, rival.end)
    if len(named) == 1 and named[0].first == rival.first:
        subject = "It"
    # No "you": the family version of Kundli Matching prints this too.
    return f"{subject} comes first, so there is no need to wait for {WAIT}."


def ties_in_span(timing, low: int, high: int) -> bool:
    """True if other six months between the places low and high have the
    same points as the strongest stretch, so that "by a small margin"
    would not be true.
    """
    best = timing.best
    best_total = total_of(timing, best.first, best.length)
    for first in range(low, high - best.length + 2):
        if first == best.first:
            continue
        if total_of(timing, first, best.length) >= best_total - TINY:
            return True
    return False


def as_high_line(timing, stretches: list, dates_of=None) -> str:
    """Takes the close stretches outside the span (rivals) and the function
    that writes the dates of one. Gives "Support is almost as high from
    ...", with "just as high" for those that have the same points as the
    strongest stretch. "" if there is none.
    """
    best = timing.best
    best_total = total_of(timing, best.first, best.length)
    equal = []
    almost = []
    for stretch in stretches:
        dates = dates_of(stretch) if dates_of else stretch.dates
        if total_of(timing, stretch.first, stretch.length) >= best_total - TINY:
            equal.append(dates)
        else:
            almost.append(dates)
    parts = []
    if equal:
        parts.append(f"just as high from {join_words(equal)}")
    if almost:
        parts.append(f"almost as high from {join_words(almost)}")
    if not parts:
        return ""
    return f"Support is {', and '.join(parts)}."


def beats_best(timing, stretch) -> bool:
    """True if a stretch has more points in total than the strongest one.

    Only a report that ranks its windows by a rule of its own can have one
    (the marriage timing counts signals first, then points).
    """
    best = timing.best
    total = total_of(timing, stretch.first, stretch.length)
    return total > total_of(timing, best.first, best.length) + TINY


def lead_is_clear(timing) -> bool:
    """True if every separate stretch is more than CLOSE_MARGIN lower than
    the strongest one, so that "no other stretch has more support" is true.
    """
    return not rivals(timing)


def best_outside(timing, low: int, high: int, avoid: list | None = None,
                 lowest: bool = False):
    """Gives the stretch with the most support (or the least, if lowest)
    that overlaps neither the places low ... high nor a stretch in avoid.

    None if there is none. Of equal ones the earliest is taken.
    """
    length = timing.best.length
    found = None
    found_total = None
    for first in range(len(timing.months) - length + 1):
        if overlaps(first, length, low, high):
            continue
        if any(overlaps(first, length, other.first,
                        other.first + other.length - 1)
               for other in avoid or []):
            continue
        total = total_of(timing, first, length)
        better = found_total is None or (
            total < found_total - TINY if lowest else total > found_total + TINY
        )
        if better:
            found = first
            found_total = total
    if found is None:
        return None
    return make_stretch(list(timing.months), found, length)


def is_supportive_quiet(timing, stretch, names: WindowNames) -> bool:
    """True if the report sets names.supportive_note and the quietest
    stretch still averages SUPPORTIVE (5.5) or more: then "quietest, good
    for preparing" would not fit six months that our scale calls supportive.
    """
    if not names.supportive_note:
        return False
    return average_of(timing, stretch) >= SUPPORTIVE - TINY


def close_second(timing, second, close: list):
    """Takes the second stretch of a book, or None, and the stretches clear
    of the close span that average within CLOSE_MARGIN of the strongest
    one. Gives the stretch to name as the next strongest.

    It is the one of the close stretches with the most support, when that
    has more than the second. The second stretch of a timing begins a year
    or more from the strongest one, so six months nearer than that were
    called "almost as high" and still had more support than the "next
    strongest stretch": 8 to 25 of 200 reports (30 December 2026).

    A second stretch with more support than the strongest one comes from a
    timing that ranks by a rule of its own, and stays.
    """
    if second is not None and beats_best(timing, second):
        return second
    most = None
    if second is not None:
        most = total_of(timing, second.first, second.length)
    for rival in close:
        if beats_best(timing, rival):
            continue
        total = total_of(timing, rival.first, rival.length)
        if most is None or total > most + TINY:
            second = rival
            most = total
    return second


def window_roles(timing, names: WindowNames = NAMES) -> list[dict]:
    """Gives the named windows of a book, in date order.

    Each is {"role", "name", "note", "label", "stretch", "band"}. The role
    is "strongest", "another", "quiet" or "least". The next strongest
    stretch never lies inside the close span: then the best stretch outside
    it is named, or none. Six months outside the span that score almost as
    high as the strongest ones come before it (close_second). The quietest
    stretch is only named when the months
    are not even, and never inside the span or over six months that score
    almost as high as the strongest ones. It is called "quiet" only when
    its average is in the quieter band (and, for a report that sets
    names.supportive_note, under SUPPORTIVE). A "least" role may have a
    "line": the sentence for the chapter on dates.
    """
    low, high = span_places(timing)
    best = timing.best
    roles = [{
        "role": "strongest", "name": names.strongest, "note": "",
        "label": names.labels["strongest"], "stretch": best,
        "band": stretch_band(timing, best),
    }]
    second = timing.second
    if overlaps(second.first, second.length, low, high):
        second = best_outside(timing, low, high)
    close = [
        rival for rival in rivals(timing)
        if not overlaps(rival.first, rival.length, low, high)
    ]
    second = close_second(timing, second, close)
    if second is not None:
        name = names.another
        label = names.labels["another"]
        if beats_best(timing, second):
            name = names.also
            label = names.labels.get("also", names.labels["another"])
        roles.append({
            "role": "another", "name": name, "note": "",
            "label": label, "stretch": second,
            "band": stretch_band(timing, second),
        })
    if not is_even(timing):
        quiet = timing.careful
        # Six months that a report calls "almost as high" are not its
        # quietest ones as well (up to 5 of 300 reports, 30 December 2026).
        taken = [*close]
        if second is not None:
            taken.append(second)
        crowded = overlaps(quiet.first, quiet.length, low, high) or any(
            overlaps(quiet.first, quiet.length, other.first,
                     other.first + other.length - 1)
            for other in taken
        )
        if crowded:
            quiet = best_outside(timing, low, high, taken, lowest=True)
        if quiet is not None:
            band = stretch_band(timing, quiet)
            line = ""
            if band == "quieter" and is_supportive_quiet(timing, quiet, names):
                role, name, note = "least", names.least, names.supportive_note
                line = names.supportive_line
            elif band == "quieter":
                role, name, note = "quiet", names.quiet, names.quiet_note
            else:
                role, name, note = "least", names.least, names.least_note
            roles.append({
                "role": role, "name": name, "note": note,
                "label": names.labels[role], "stretch": quiet, "band": band,
                "line": line,
            })
    roles.sort(key=lambda role: role["stretch"].first)
    return roles


def band_inside(timing, stretch, band: str) -> list[Month]:
    """Takes a stretch and "stronger", "ordinary" or "quieter". Gives the
    months of the stretch that are of this band by themselves, in date
    order.
    """
    kinds = bands(timing)
    found = []
    for place in range(stretch.first, stretch.first + stretch.length):
        if kinds[place] == band:
            found.append(timing.months[place].month)
    return found


def quiet_inside(timing, stretch) -> list[Month]:
    """Takes a stretch. Gives its months that are quieter by themselves:
    those in the bottom third of the person's own range.
    """
    return band_inside(timing, stretch, "quieter")


def is_quiet_second(role: dict) -> bool:
    """True if a role is a next strongest stretch whose average lies in the
    quieter third of the range: the best of what is left, and no more.
    """
    return role["role"] == "another" and role["band"] == "quieter"


def inside_line(timing, role: dict, names: WindowNames = NAMES) -> str:
    """Takes the role of a named stretch. Says what the table of all months
    says of its months, where that differs from its name, or "".

    A stretch is named by the total of its six months, so it can hold months
    that are quieter by themselves: 2 to 5 of 100 strongest stretches and 20
    of 100 next strongest ones (30 December 2026). The line names them, and
    the months in which the support lies if they stand in one row. Where all
    support stands in one place, the whole next strongest stretch lies in
    the quieter third (3 of 100 reports), and the line says that instead.
    The quietest stretch can hold a stronger month in the same way (1 or 2
    of 100), and the line names it.
    """
    stretch = role["stretch"]
    if role["role"] in ("quiet", "least"):
        strong = band_inside(timing, stretch, "stronger")
        if not strong:
            return ""
        words = names.inside_many if len(strong) > 1 else names.inside_one
        text = words.format(
            months=months_text(strong), band=names.bands["stronger"]
        )
        return f"{text}."
    if role["role"] not in ("strongest", "another"):
        return ""
    quiet = quiet_inside(timing, stretch)
    if not quiet:
        return ""
    band = names.bands["quieter"]
    if role["band"] == "quieter":
        if role["role"] == "strongest":
            return names.best_quiet.format(band=band)
        return names.another_quiet.format(band=band)
    words = names.inside_many
    if len(quiet) == 1:
        words = names.inside_one
    text = words.format(months=months_text(quiet), band=band)
    rest = []
    for scored in timing.months[stretch.first:stretch.first + stretch.length]:
        if scored.month not in quiet:
            rest.append(scored.month)
    if len(runs_in(rest)) == 1:
        text = f"{text}; {names.inside_rest.format(months=months_text(rest))}"
    return f"{text}."


def full_name(role: dict) -> str:
    """Takes a window role. Gives its name with its note, if it has one:
    "Quietest stretch (good for preparing and finishing)".
    """
    if role["note"]:
        return f"{role['name']} ({role['note']})"
    return role["name"]


# --- Lines ------------------------------------------------------------------

def score_words(score: float, timing) -> str:
    """Takes a score. Gives it next to the person's own range: "6.1, where
    your months run from 1.5 to 6.3", or "very quiet" below 1.
    """
    if score < VERY_QUIET:
        return "very quiet"
    low, high = score_range(timing)
    return (
        f"{number_text(score)}, where your months run from {number_text(low)} "
        f"to {number_text(high)}"
    )


def highest_average(timing) -> float:
    """Gives the highest average of any six months (any window length)."""
    length = timing.best.length
    best = 0.0
    for first in range(len(timing.months) - length + 1):
        best = max(best, total_of(timing, first, length) / length)
    return best


def low_support_line(timing, names: WindowNames = NAMES) -> str:
    """Gives the line for books in which no six months reach SUPPORTIVE, or
    "" when some do. It says "fairly even" only when the months are even.
    """
    if highest_average(timing) >= SUPPORTIVE - TINY:
        return ""
    if is_even(timing):
        return names.low_even
    return names.low_spread


def edge_line(timing) -> str:
    """Gives a line when the strongest stretch, or the span around it, ends
    in the last EDGE_MONTHS of the report. Otherwise "".
    """
    _, high = span_places(timing)
    end = max(high, timing.best.first + timing.best.length - 1)
    count = len(timing.months)
    if end < count - EDGE_MONTHS:
        return ""
    years = count / 12
    ahead = f"{round(years)} years"
    if abs(years - round(years)) > TINY:
        ahead = f"about {round(years)} years"
    return (
        f"Support may continue after {timing.months[-1].month}; this report "
        f"looks {ahead} ahead."
    )


def place_of(timing, month: Month) -> int:
    """Takes a month. Gives its place in the list of months (may be < 0)."""
    return month - timing.months[0].month


def runs_of(band_list: list[str], wanted: str) -> list[tuple[int, int]]:
    """Takes bands. Gives (first, last) of each run of the wanted band that
    is at least SHORTEST_RUN months long.
    """
    runs = []
    start = None
    for place, band in enumerate(band_list + ["end"]):
        if band == wanted and start is None:
            start = place
        elif band != wanted and start is not None:
            if place - start >= SHORTEST_RUN:
                runs.append((start, place - 1))
            start = None
    return runs


def strongest_is_soon(timing, today: Month) -> bool:
    """True if the strongest stretch is open or begins within SOON_MONTHS."""
    return timing.best.start - today <= SOON_MONTHS


def nearest_stretch(timing, today: Month):
    """Gives the first run of 2 or more stronger months that begins within
    NEAR_MONTHS of today, as a Stretch, or None.

    None as well when the strongest stretch is open or begins within
    SOON_MONTHS: then that is the nearest good stretch, and it is not named
    twice.
    """
    if strongest_is_soon(timing, today):
        return None
    for first, last in runs_of(bands(timing), "stronger"):
        begins = max(first, place_of(timing, today))
        if begins > last:
            continue
        if timing.months[begins].month - today > NEAR_MONTHS:
            break
        return make_stretch(list(timing.months), begins, last - begins + 1)
    return None


def nearest_is_the_top(timing, today: Month) -> bool:
    """True when the nearest good stretch (nearest_stretch) is the time near
    the top itself: it shares months with the close span (span_places) and
    does not begin more than a month before it.

    The two are counted in different ways, so their dates differ by a month
    or more. "Support stays close to its highest from September 2027 to
    April 2028" and "Your nearest good stretch runs from December 2027 to
    February 2028" then read like a contradiction. A list that names the
    first leaves out the second.
    """
    near = nearest_stretch(timing, today)
    if near is None:
        return False
    low, high = span_places(timing)
    last = near.first + near.length - 1
    return near.first >= low - 1 and near.first <= high and last >= low


def nearest_is_listed(timing, today: Month, roles: list[dict]) -> bool:
    """True when a list that names the windows of roles (window_roles) has
    given the time of the nearest good stretch: it is the time near the top,
    or it lies wholly within the next strongest stretch. "Next strongest
    stretch from June to November 2027" says enough; "nearest good stretch
    from July to October 2027" below it would only raise a question.
    """
    if nearest_is_the_top(timing, today):
        return True
    near = nearest_stretch(timing, today)
    if near is None:
        return False
    for role in roles:
        stretch = role["stretch"]
        if (role["role"] == "another" and stretch.first <= near.first
                and near.first + near.length
                <= stretch.first + stretch.length):
            return True
    return False


def coming_year(timing, today: Month) -> list:
    """Gives the scored months of the next NEXT_MONTHS, from today on.

    A report whose months begin next month counts its twelve months from
    its first month, so that "the next 12 months" are twelve, as in the
    chapter on the year.
    """
    start = today
    if timing.months[0].month - today > 0:
        start = timing.months[0].month
    months = []
    for month in timing.months:
        if 0 <= month.month - start < NEXT_MONTHS:
            months.append(month)
    return months


def best_months_of_year(months: list) -> list:
    """Takes up to twelve scored months. Gives every month in the top third
    of their own range, in date order. Empty if the months are even.

    They need not lie in a row: when January and November stand out, both
    are given, so that "more support than the rest" is always true.
    """
    if len(months) < 2:
        return []
    scores = [month.score for month in months]
    low, high = min(scores), max(scores)
    if high - low < EVEN_SPREAD - TINY:
        return []
    best = []
    for month in months:
        if band_in(low, high, month.score) == "stronger":
            best.append(month)
    return best


def highest_months(months: list) -> list:
    """Takes scored months. Gives those with the highest score."""
    high = max((month.score for month in months), default=0.0)
    return [month for month in months if month.score > high - TINY]


def main_run(months: list) -> list:
    """Takes scored months in date order. Gives those in a row with the
    highest average; of equal ones, the first. Empty for no months.
    """
    groups = []
    for month in months:
        if groups and month.month - groups[-1][-1].month == 1:
            groups[-1].append(month)
        else:
            groups.append([month])
    best = []
    best_average = 0.0
    for group in groups:
        average = sum(month.score for month in group) / len(group)
        if not best or average > best_average + TINY:
            best, best_average = group, average
    return best


def run_is_quieter(timing, months: list) -> bool:
    """Takes scored months. True if their average is in the quieter band of
    this person, judged against all the months of the report (see band_of).

    Then "the most support" would mislead: the cards of most of these months
    say "one of your quieter months".
    """
    if not months:
        return False
    average = sum(month.score for month in months) / len(months)
    return band_of(timing, average) == "quieter"


def next_good_run(timing, today: Month):
    """Gives the first run of 2 or more stronger months that has not ended
    by today, at any distance, as a Stretch, or None if there is none.
    """
    for first, last in runs_of(bands(timing), "stronger"):
        begins = max(first, place_of(timing, today))
        if begins > last:
            continue
        return make_stretch(list(timing.months), begins, last - begins + 1)
    return None


def next_change(facts: dict) -> dict | None:
    """Gives the next antardasha that has not begun yet, or None."""
    for row in facts.get("antardashas", []):
        if not row["runs_now"]:
            return row
    return None


def change_words(row: dict) -> str:
    """Takes an antardasha row. Gives "the antardasha of Venus begins" or
    "your Rahu mahadasha begins" for the first part of a mahadasha.
    """
    if row["lord"] == row["maha"]:
        return f"your {row['lord']} mahadasha begins"
    return f"the antardasha of {with_the(row['lord'])} begins"


def best_months_line(timing, year: list, best: list, short: bool) -> str:
    """Takes the months of the coming year and the best of them. Gives the
    sentence of next_year_line about them.

    When all but FEW_MONTHS of the year are among the best, the others are
    named instead. Best months in two or three groups can make a line too
    long for a key point. The short form then names the highest of them, or
    if even these are too many, their main run, as "among" the best.
    """
    limit = KEY_POINT_MAX - SHORT_ROOM
    others = [month.month for month in year if month not in best]
    if len(others) <= FEW_MONTHS:
        # Almost the whole year is level, so the few lower months say more.
        if run_is_quieter(timing, best):
            verb = "is" if len(others) == 1 else "are"
            return (
                "Your coming year is quieter, good for preparing; "
                f"{months_text(others)} {verb} the quietest."
            )
        verb = "has" if len(others) == 1 else "have"
        return (
            f"In the next 12 months, {months_text(others)} {verb} a little "
            "less support than the rest."
        )
    dates = months_text([month.month for month in best])
    top = highest_months(best)
    top_dates = months_text([month.month for month in top])
    run = main_run(top)
    run_dates = months_text([month.month for month in run])
    if run_is_quieter(timing, best):
        verb = "is" if len(best) == 1 else "are"
        line = (
            f"Your next 12 months are quieter; {dates} {verb} the least "
            "quiet, good for preparing."
        )
        if short and len(line) > limit:
            verb = "is" if len(top) == 1 else "are"
            line = (
                f"Your next 12 months are quieter; {top_dates} {verb} the "
                "least quiet."
            )
        if short and len(line) > limit:
            verb = "is" if len(run) == 1 else "are"
            line = (
                f"Your next 12 months are quieter; {run_dates} {verb} among "
                "the least quiet."
            )
        return line
    verb = "has" if len(best) == 1 else "have"
    if not short:
        return (
            f"Of your next 12 months, {dates} {verb} a little more support "
            "than the rest."
        )
    line = (
        f"In the next 12 months, {dates} {verb} a little more support than "
        "the rest."
    )
    if len(line) > limit:
        verb = "has" if len(top) == 1 else "have"
        line = f"In the next 12 months, {top_dates} {verb} the most support."
    if len(line) > limit:
        verb = "is" if len(run) == 1 else "are"
        line = (
            f"In the next 12 months, {run_dates} {verb} among the months "
            "with more support."
        )
    return line


def next_year_line(timing, today: Month, facts: dict,
                   names: WindowNames = NAMES, short: bool = False) -> str:
    """Gives one useful sentence about the next twelve months, always.

    In this order: the strongest stretch if it is open or near; the nearest
    run of stronger months within NEAR_MONTHS; the best months of the coming
    year compared with each other; and when that year is even, the next
    dasha change. short gives one sentence for the key points: every short
    form is at most KEY_POINT_MAX - SHORT_ROOM characters long for any month
    and any window names of up to 30 characters, so that a book may still
    put its own words in it (test_timing_words checks every month). When the
    best months of the coming year are all quieter for this person, they are
    called "the least quiet, good for preparing", not "more support".
    """
    best = timing.best
    if strongest_is_soon(timing, today):
        if best.start - today <= 0:
            return (
                f"Your {names.strongest.lower()} is open now, until "
                f"{best.end}."
            )
        return f"Your {names.strongest.lower()} is near: it opens in {best.start}."
    near = nearest_stretch(timing, today)
    if near is not None:
        return names.nearest_line.format(dates=from_to(near.start, near.end))
    year = coming_year(timing, today)
    best = best_months_of_year(year)
    if best:
        return best_months_line(timing, year, best, short)
    row = next_change(facts)
    if short:
        if row is None:
            return "Your coming months are even, so steady effort counts most."
        return (
            f"Your months stay even until {row['start']}, when "
            f"{change_words(row)}."
        )
    first = year[0].month if year else timing.months[0].month
    last = year[-1].month if year else timing.months[-1].month
    if row is None:
        return (
            f"The months from {first} to {last} are even, so steady effort "
            "counts more than timing."
        )
    return (
        f"The months from {first} to {last} are even. Your next change "
        f"comes on {row['start']}, when {change_words(row)}."
    )


def wait_is_free(timing, today: Month) -> bool:
    """True when "Nothing here asks you to wait" is true: the strongest
    stretch is open or begins within SOON_MONTHS, or the nearest good
    stretch opens within WAIT_FREE_MONTHS of today.
    """
    if strongest_is_soon(timing, today):
        return True
    near = nearest_stretch(timing, today)
    return near is not None and near.start - today <= WAIT_FREE_MONTHS


def far_tip_text(timing, today: Month, names: WindowNames,
                 line: str) -> str:
    """Gives the tip for a strongest stretch more than NEAR_MONTHS away.

    names.far_tip is used with the line about the next twelve months, but
    its WAIT_WORDS ("Nothing here asks you to wait.") only when they are true
    (wait_is_free). Otherwise a nearest good stretch some months away is
    named with the months to get ready, and without one the line about the
    next twelve months stands alone.
    """
    tip = names.far_tip.format(line=line)
    if WAIT_WORDS not in tip or wait_is_free(timing, today):
        return tip
    near = nearest_stretch(timing, today)
    if near is not None:
        return (
            f"Your {names.nearest} opens in {near.start}; use the months "
            "before it to get ready."
        )
    return tip.replace(WAIT_WORDS, "")


# --- Ages and mahadashas ------------------------------------------------------

def age_at(facts: dict, month: Month) -> int:
    """Gives the age on the 15th of a month, from facts["born"]."""
    return age_on(facts["born"], date(month.year, month.month, 15))


def age_text(facts: dict, month: Month) -> str:
    """Gives "age 31" for the start of a period, or "" when the age is not
    known or above OLDEST_AGE. Only for sections that no AI rewrites.
    """
    if not facts.get("born"):
        return ""
    age = age_at(facts, month)
    if age > OLDEST_AGE:
        return ""
    return f"age {age}"


def maha_age(change: dict) -> str:
    """Takes a mahadasha change. Gives ", at age 30," or ""."""
    if change.get("age") is None or change["age"] > OLDEST_AGE:
        return ""
    return f", at age {change['age']},"


def maha_change_lines(facts: dict) -> list[str]:
    """Gives the long form of each new mahadasha inside the months: "On 14
    November 2027, at age 30, a new long period begins: the Rahu mahadasha,
    until 2045. For your career it tends to bring new fields, ...".

    Only the start age is shown, never an end age.
    """
    topic = facts["topic"]
    lines = []
    for change in facts.get("maha_changes", []):
        role = topic.roles[change["lord"]].short
        lines.append(
            f"On {change['start']}{maha_age(change)} a new long period "
            f"begins: the {change['lord']} mahadasha, until "
            f"{change['end_year']}. For your {topic.name} it tends to bring "
            f"{role}."
        )
    return lines


def maha_change_points(facts: dict) -> list[str]:
    """Gives the key-point form of each new mahadasha: one sentence of at
    most 120 characters, "Your Rahu mahadasha begins on 14 November 2027, at
    age 30."
    """
    lines = []
    for change in facts.get("maha_changes", []):
        line = f"Your {change['lord']} mahadasha begins on {change['start']}"
        if change.get("age") is not None and change["age"] <= OLDEST_AGE:
            line += f", at age {change['age']}"
        lines.append(f"{line}.")
    return lines
