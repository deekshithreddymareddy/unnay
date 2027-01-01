"""Paid report: the Marriage Timing Report.

When are you most likely to meet your person? The timing rules are in
vama/spouse_timing.py and are not changed here. This file adds what the chart
says about the meeting, the partner and the first years, the Moon stars that
fit best by Ashtakoota, and turns everything into a book.

Rules and their sources (BPHS is Brihat Parashara Hora Shastra, PD is
Phaladeepika, MC is Muhurta Chintamani):

1. The windows: spouse_timing.py, the usual Parashari rules for timing a
   marriage (BPHS 11, 24 and 47). Reading Jupiter and Saturn together is a
   modern rule of thumb. The points are our own weighting.
2. The 7th house, its lord, the planets in it and aspecting it (BPHS 11.8 and
   24, PD 1.13), Venus (PD 15.16) and Jupiter.
3. D9, the navamsa (BPHS 6 and 7): its lagna, its 7th house and the lord.
4. How the two may meet: the house of the 7th lord, a common modern reading.
   The setting from the element of the 7th sign is a modern method.
5. The first years: the antardashas of the 36 months that follow the first
   month of the strongest stretch, and Jupiter and Saturn over the same
   points as in rule 1.
6. Fits: Ashtakoota with this Moon (MC 6.21-37), as in vama/matching.py. The
   old tables have a side for the bride and one for the groom, so every star
   is counted from both sides and the average is shown with both numbers.
7. The names of the windows, the span in which support stays close to its
   highest, the next twelve months and the ages come from timing_words.py
   (our own way of wording our own scores, a modern method). So the key
   points, the cover strip, the drawings and every chapter name the same
   windows as the shared chapter on dates.
8. The partner sketch is ranked: the sign that the D9 chart repeats comes
   first (the same agreement test as in the D9 section). This order is our
   own modern method.
9. The book names its stretches by their average on the 0 to 10 scale that
   it prints (book_timing), so "strongest" and "quietest" always match the
   printed numbers. The signals of spouse_timing.py give those numbers; their
   own order (signals first) is not used for the names. A modern method.
10. The Darakaraka, the planet of the spouse in the Jaimini school
   (spouse_planet.py). It adds no points to the months.
11. The Upapada, the pada of the 12th house (spouse_upapada.py). It adds no
   points either.
12. Sade Sati (spouse_saturn.py): which months lie in it and how they score.
   It changes no score.
"""

import re
from datetime import datetime

from ..chart import Chart
from ..chart_rules import (
    LIFE_AREAS, MEDIUM_FROM, STRONG_FROM, aspects_house, condition,
    condition_text, link_text, lord_of_house, planets_in_house, points_word,
    reaches_sign, sign_of_house, sign_of_planet, sign_on_date,
)
from ..constants import PLANET_NAMES, RASHIS, SIGN_LORDS, SIGNS
from ..drawing import Scene, point_at
from ..matching import (
    BRIDE, GROOM, KOOTAS, USUAL_MARK, match_for, moon_place, star_fits,
)
from ..navamsa import calculate_navamsa
from ..planet_rules import DIGNITY_NAMES, join_words
from ..spouse_timing import (
    CLEAR_LINK, HORIZON_MONTHS, MOST_MONTHS, NODES, WINDOW_MONTHS, Link,
    Month, MonthScore, Window, make_window, marriage_links, ordinal,
    score_months,
)
from .base import (
    MAIN_PRICE, ReportType, card, chapter, dates_text, join_reasons,
    local_month, marriage_age_lines, pick_focus, section, start_with_the,
    with_the,
)
from .book import FITS, WHEN, shared_chapters, sign_name
from .book_facts import book_facts
from .checks import count_words
from .marriage_months import HOW_MARRIAGE, book_timing, marriage_link_texts
from .scenes import (
    LEFT, ROLE_FILLS, ROOM, SHORT_MONTHS, SHORT_PLANETS, signs_scene, step_for,
)
from ..topic_timing import make_stretch
from .remedies import remedies_chapter
from .spouse_pace import (
    look_back_facts, look_back_section, no_look_back, no_look_back_section,
    pace_facts, pace_section,
)
from .spouse_mars import mars_facts, mars_section
from .spouse_planet import spouse_planet_facts, spouse_planet_section
from .spouse_saturn import saturn_facts, saturn_section
from .spouse_upapada import upapada_facts, upapada_section
from .support import Again, support_point
from .timing_words import (
    CLOSE_MARGIN, SUPPORTIVE, TINY, age_text, as_high_line, average_of,
    band_of,
    best_months_of_year, close_span, coming_year, edge_line, from_to,
    full_name, bands, lead_is_clear, number_text, runs_of,
    low_support_line, maha_change_lines, maha_change_points, months_text,
    nearest_is_the_top, nearest_stretch, next_change, next_year_line,
    overlaps, rivals, span_is_wider, span_places, span_text,
    strongest_is_soon, total_of, window_roles,
)
from .topics.spouse import (
    D9_LORD_WORDS, GROWTH_BY_PLANET, HOUSE_TIPS, JUPITER_BY_HOUSE,
    PLANETS_TIP, PREPARE_BY_PLANET, SETTING_BY_ELEMENT, SIGN_KIND_WORDS,
    TOPIC, VENUS_D9_WORDS,
)

GROWTH_MONTHS = 36  # the first years after the start of the best window
TOP_FITS = 4  # Moon stars with a card of their own

# Where the 7th lord sits shows how the two people tend to meet.
MEETING_BY_HOUSE = {
    1: "through your own effort, or within your daily circle",
    2: "through family or close family friends",
    3: "through siblings, neighbours, messages or short trips",
    4: "close to home, through relatives or your home town",
    5: "through studies, hobbies or creative events",
    6: "through the workplace or your daily routine",
    7: "through a direct introduction, matchmaking or a business contact",
    8: "through an unexpected introduction or a private circle",
    9: "through higher studies, travel, teachers or a cultural gathering",
    10: "through your career or professional contacts",
    11: "through friends, groups or online networks",
    12: "away from home, in another city or abroad",
}

# One practical step that fits each way of meeting.
MEETING_STEPS = {
    1: "start the conversation yourself instead of waiting to be found",
    2: "tell one relative you trust what kind of person you hope for",
    3: "reply to messages, and say yes to a short trip",
    4: "spend time at family events and visit your home town",
    5: "join a class or a hobby group that meets every week",
    6: "be open with colleagues, while keeping work and private life fair",
    7: "take introductions seriously and meet more than once",
    8: "give quiet people a second look, and let trust grow slowly",
    9: "travel, study something new, or join a cultural event",
    10: "go to the professional events you usually skip",
    11: "let your friends know that you would like to meet someone",
    12: "stay open to people from other cities and other ways of life",
}

# The tip of the section on the 7th lord, by the house it sits in: where
# marriage matters may show up first. Our own modern wording of the houses.
LORD_HOUSE_TIPS = {
    1: "Marriage matters may move when you take the first step yourself.",
    2: "Marriage matters may come up in family talks, so keep your family "
       "in the loop.",
    3: "Marriage matters may come up through messages, short trips or "
       "siblings, so stay in touch.",
    4: "Marriage matters may come up at home or among relatives, so make "
       "time for family visits.",
    5: "Marriage matters may come up through hobbies, studies or creative "
       "events, so keep one of them going.",
    6: "Marriage matters may come up in your daily routine or at work, so "
       "stay friendly and open there.",
    7: "Marriage matters may come up through direct introductions, so meet "
       "a promising person more than once.",
    8: "Marriage matters may come up through a private circle or an "
       "unexpected contact, so let trust grow slowly.",
    9: "Marriage matters may come up through teachers, travel or a cultural "
       "gathering, so say yes to such plans.",
    10: "Marriage matters may come up through your work and its contacts, so "
        "go to the events you usually skip.",
    11: "Marriage matters may come up through friends and groups, so tell "
        "friends that you are open to meeting someone.",
    12: "Marriage matters may come up through travel or time away from home, "
        "so stay open to people from other places.",
}

# The sign on the 7th house describes the partner's nature.
PARTNER_BY_SIGN = (
    "direct, energetic and independent",
    "steady, warm and fond of comfort",
    "talkative, curious and youthful",
    "caring, home-loving and sensitive",
    "confident, generous and proud",
    "practical, careful and helpful",
    "charming, fair and sociable",
    "intense, deep-feeling and private",
    "optimistic, honest and fond of learning",
    "responsible, ambitious and patient",
    "original, friendly and independent-minded",
    "gentle, imaginative and kind",
)

# What tends to work well with such a partner.
GET_ALONG_BY_SIGN = (
    "giving each other room to act, and saying things plainly",
    "keeping promises, and not rushing decisions",
    "talking a lot, sharing news and staying curious together",
    "asking how the other one feels, and making home a safe place",
    "showing appreciation, and letting the other one shine",
    "sharing the daily tasks, and valuing small acts of help",
    "deciding together, and staying polite in an argument",
    "being honest, and keeping private things private",
    "leaving room for travel, learning and friendly debate",
    "respecting each other's goals, and planning the future in steps",
    "being friends first, and respecting different opinions",
    "being patient with moods, and making time for music, art or quiet",
)

# Planets in the 7th house, or aspecting it, add to that.
PARTNER_BY_PLANET = {
    "Sun": "has self-respect and likes to lead",
    "Moon": "is emotionally expressive",
    "Mars": "is active and speaks plainly",
    "Mercury": "is witty and good with words",
    "Jupiter": "is principled and encouraging",
    "Venus": "is affectionate and has good taste",
    "Saturn": "is mature, serious and dependable",
    "Rahu": "comes from a different background or thinks differently",
    "Ketu": "is reserved and inward-looking",
}

# The house of Venus: what may bring the reader close to someone, and something
# to do together that fits the subjects of that house.
CLOSENESS_BY_HOUSE = {
    1: ("being accepted as you are may matter a lot to you",
        "A relaxed meeting without a fixed plan could show you more than a "
        "formal one."),
    2: ("family ties and a sensible way with money may matter a lot to you",
        "A meal with both families, when the time is right, could show you how "
        "well you fit."),
    3: ("trying things out together may bring you close",
        "Learning something new side by side, such as a dish or a dance, could "
        "show you how well you fit."),
    4: ("a calm home may matter a lot to you",
        "Cooking a simple meal together could show you more than an evening in "
        "a restaurant."),
    5: ("shared ideas and a playful mood may bring you close",
        "A film, a concert or a game, and the talk about it afterwards, could "
        "show you how well you fit."),
    6: ("everyday habits may matter more to you than big gestures",
        "Getting an ordinary task done together could show you how well you "
        "work as a team."),
    7: ("doing things as a pair may come naturally to you",
        "Planning something small together could show you if both of you give "
        "and take."),
    8: ("trust may matter a lot to you, also in money that two people share",
        "An open talk about hopes and plans, once you know each other, could "
        "show you how well you fit."),
    9: ("shared values and a love of learning may bring you close",
        "A museum, a talk or a book that both of you read could show you how "
        "the other one thinks."),
    10: ("respect for each other's work may matter a lot to you",
         "Telling each other about your goals could show you if your plans go "
         "together."),
    11: ("friendship may be the base that suits you best",
         "An afternoon with each other's friends could show you more than a "
         "meeting for two."),
    12: ("quiet time away from daily duties may bring you close",
         "A day out in a place that is new to both of you could show you how "
         "well you fit."),
}

# How a period of each planet tends to feel for relationships.
PERIOD_TONE = {
    "Sun": "clearer about what you want",
    "Moon": "more open with your feelings",
    "Mars": "quicker to act on attraction",
    "Mercury": "more talkative and sociable",
    "Jupiter": "more ready for a lasting promise",
    "Venus": "warmer and more romantic",
    "Saturn": "more serious about commitment",
    "Rahu": "drawn to new circles and new kinds of people",
    "Ketu": "more inward, and choosy about company",
}

# A tip for such a period, for the planet pages of this book. Our own words.
PERIOD_TIPS = {
    "Sun": "Use that clarity to tell your family what matters most to you.",
    "Moon": "Let a first meeting be relaxed, and share how you feel when it "
            "feels right.",
    "Mars": "Take a step when you like someone, and give the other person "
            "time to answer.",
    "Mercury": "Answer messages and say yes to a call or a coffee.",
    "Jupiter": "Ask an elder you trust for advice on a proposal you like.",
    "Venus": "Say yes to invitations, and let warmth show early.",
    "Saturn": "Give a promising match time and a second meeting.",
    "Rahu": "Give people from other backgrounds a fair first meeting.",
    "Ketu": "Meet fewer people, and give the ones you like more time.",
}


# --- Calculation -----------------------------------------------------------

def dasha_rows(chart: Chart, months: list[MonthScore]) -> list[dict]:
    """Gives each antardasha of the searched years, with its marriage links.

    The dates are its full ones, so the first and the last antardasha can reach
    beyond the searched years.
    """
    points = link_points(marriage_links(chart))
    rows = []
    for item in months:
        if item.lords is None:
            continue
        if rows and rows[-1]["lords"] == item.lords:
            continue
        _, period = chart.dasha.at(item.month.middle)
        first = local_month(chart, period.start)
        last = local_month(chart, period.end)
        rows.append({
            "lords": item.lords,
            "first": first,
            "last": last,
            "dates": dates_text(first, last),
            "points": points[item.lords[1]],
        })
    return rows


def transit_month_spans(
    months: list[MonthScore], planet: str,
) -> list[tuple[Month, Month]]:
    """Takes Jupiter or Saturn. Gives the times it touches a marriage point,
    as (first month, last month).
    """
    spans = []
    previous = None
    for item in months:
        if planet not in item.transits:
            previous = None
            continue
        if previous is None:
            spans.append([item.month, item.month])
        spans[-1][1] = item.month
        previous = item.month
    return [(first, last) for first, last in spans]


def transit_spans(months: list[MonthScore], planet: str) -> list[str]:
    """Takes Jupiter or Saturn. Gives the times it touches a marriage point.

    Each one is a text such as "March 2027 to May 2030".
    """
    texts = []
    for first, last in transit_month_spans(months, planet):
        texts.append(dates_text(first, last))
    return texts


def transit_facts(months: list[MonthScore]) -> dict:
    """Takes all months. Gives when, and how often, the slow planets help.

    "times" has the spans as texts, "spans" as (first, last) months.
    """
    together = 0
    totals = {"Jupiter": 0, "Saturn": 0}
    for item in months:
        for planet in item.transits:
            totals[planet] += 1
        if len(item.transits) == 2:
            together += 1
    return {
        "times": {
            "Jupiter": transit_spans(months, "Jupiter"),
            "Saturn": transit_spans(months, "Saturn"),
        },
        "spans": {
            "Jupiter": transit_month_spans(months, "Jupiter"),
            "Saturn": transit_month_spans(months, "Saturn"),
        },
        "totals": totals,
        "together": together,
    }


def navamsa_facts(chart: Chart) -> dict:
    """Takes a chart. Gives the lagna and the 7th house of the D9 chart.

    "lagna_lord_house" and "lord_house" are houses of D9, counted from its
    lagna.
    """
    navamsa = calculate_navamsa(chart)
    lagna = navamsa.lagna_sign_index
    sign = (lagna + 6) % 12
    houses = {}
    signs = {}
    inside = []
    for planet in navamsa.planets:
        houses[planet.name] = planet.house
        signs[planet.name] = planet.sign_index
        if planet.house == 7:
            inside.append(planet.name)
    lord = SIGN_LORDS[sign]
    return {
        "lagna": lagna,
        "lagna_lord": SIGN_LORDS[lagna],
        "lagna_lord_house": houses[SIGN_LORDS[lagna]],
        "sign": sign,
        "lord": lord,
        "lord_house": houses[lord],
        "lord_sign": signs[lord],
        "inside": inside,
        "venus_house": houses["Venus"],
    }


def link_phrase(link: Link, planet: str) -> str:
    """Takes a link, such as "Mars aspects your 7th house".

    Gives it without the planet, ready to stand after "because Mars".
    """
    phrase = link.text.removeprefix(f"{planet} ")
    if phrase.startswith("sits with your 7th lord"):
        return "sits with your 7th lord"
    if phrase == "is the planet of love and marriage":
        return "is the planet of love"
    for lord in ("Sun", "Moon"):
        phrase = phrase.replace(f"acts for {lord}", f"acts for the {lord}")
    return phrase


def best_reasons(links: dict[str, list[Link]], planet: str, most: int) -> str:
    """Takes a planet. Gives its closest links to marriage as text.

    At most two of them are named, or one if most is 1. Gives "" if the planet
    has no link to marriage.
    """
    ordered = sorted(links[planet], key=lambda link: -link.points)
    phrases = []
    for link in ordered[:most]:
        phrases.append(link_phrase(link, planet))
    if not phrases:
        return ""
    # "Rules your 7th house and is the planet of love" reads better than the
    # other way round. The same is true for "acts for Mars, the lord of its
    # sign".
    phrases.sort(key=lambda phrase: phrase.startswith(("is ", "acts ")))
    if phrases == ["sits in your 7th house", "sits with your 7th lord"]:
        return "sits in your 7th house, together with its lord"
    if phrases[0] == "rules your 7th house (marriage)" and len(phrases) == 2:
        # "Aspects your 7th house" becomes "aspects it".
        phrases[1] = phrases[1].replace("your 7th house", "it")
    return join_reasons(phrases)


def node_reasons(
    links: dict[str, list[Link]], node: str, sign_lord: str, named: list[str]
) -> str:
    """Takes Rahu or Ketu and the lord of its sign. Gives its links as text.

    The node acts for that lord, so the closest link of the lord is told too.
    This is left out if the lord is in named: then the same section explains it.
    """
    reason = best_reasons(links, node, 2)
    if "acts for" in reason and sign_lord not in named:
        lord_reason = best_reasons(links, sign_lord, 1)
        return f"{reason}, and {with_the(sign_lord)} {lord_reason}"
    return reason


def link_points(links: dict[str, list[Link]]) -> dict[str, float]:
    """Takes the links of all planets. Gives the points of each planet."""
    points = {}
    for planet, planet_links in links.items():
        total = 0
        for link in planet_links:
            total += link.points
        points[planet] = total
    return points


def window_dashas(chart: Chart, inside: list[MonthScore]) -> list[dict]:
    """Takes the six months of a window. Gives the dashas that run in them.

    One that runs in a single month is left out.
    """
    links = marriage_links(chart)
    points = link_points(links)
    found = []
    for level, position in (("mahadasha", 0), ("antardasha", 1)):
        lords = []
        for item in inside:
            if item.lords:
                lords.append(item.lords[position])
        for lord in dict.fromkeys(lords):
            if lords.count(lord) > 1:
                found.append({
                    "level": level, "lord": lord, "months": lords.count(lord),
                    "points": points[lord],
                })

    named = []
    for item in found:
        named.append(item["lord"])
    for item in found:
        lord = item["lord"]
        if lord in NODES:
            sign_lord = SIGN_LORDS[sign_of_planet(chart, lord)]
            item["why"] = node_reasons(links, lord, sign_lord, named)
        else:
            item["why"] = best_reasons(links, lord, 2)
    return found


def window_transits(inside: list[MonthScore]) -> list[dict]:
    """Takes the six months of a window. Gives what Jupiter and Saturn do."""
    found = []
    for planet in ("Jupiter", "Saturn"):
        texts = []
        for item in inside:
            if planet in item.transits:
                texts.append(item.transits[planet])
        parts = []
        for text in dict.fromkeys(texts):
            if texts.count(text) > 1:
                parts.append({"text": text, "months": texts.count(text)})
        parts.sort(key=lambda part: -part["months"])
        found.append({
            "planet": planet, "months": len(texts), "parts": parts,
        })
    return found


def signal_rows(
    months: list[MonthScore], points: dict[str, float]
) -> list[dict]:
    """Takes all months. Gives each of them with its four signals one by one.

    "maha" and "antar" are the planets of the two dashas, or "" after the end
    of the 120-year cycle. The two "_on" values say if they give a signal. For
    Jupiter and Saturn the text says which marriage point they touch, or "".
    """
    rows = []
    for item in months:
        maha = ""
        antar = ""
        maha_on = False
        antar_on = False
        if item.lords:
            maha, antar = item.lords
            maha_on = points[maha] >= CLEAR_LINK
            antar_on = points[antar] >= CLEAR_LINK
        rows.append({
            "month": item.month, "maha": maha, "antar": antar,
            "maha_on": maha_on, "antar_on": antar_on,
            "jupiter": item.transits.get("Jupiter", ""),
            "saturn": item.transits.get("Saturn", ""),
            "signals": item.signals,
        })
    return rows


def window_facts(
    chart: Chart, months: list[MonthScore], window: Window, rows: list[dict],
) -> dict:
    """Takes a window. rows are the signals of all months.

    Gives its dates, its strength and what happens in it.
    """
    offset = window.start - months[0].month
    inside = months[offset:offset + WINDOW_MONTHS]
    monthly_signals = []
    for item in inside:
        monthly_signals.append(item.signals)
    return {
        "dates": window.label,
        "start": window.start,
        "end": window.end,
        "strength": window.strength,
        "signals": window.signals,
        "monthly_signals": monthly_signals,
        "offset": offset,
        "dashas": window_dashas(chart, inside),
        "transits": window_transits(inside),
        "rows": rows[offset:offset + WINDOW_MONTHS],
    }


# The facts key of each window role of timing_words.window_roles.
ROLE_KEYS = {
    "strongest": "main", "another": "second", "quiet": "quietest",
    "least": "quietest",
}


def role_windows(
    chart: Chart, months: list[MonthScore], rows: list[dict], timing,
) -> list[dict]:
    """Gives the named windows of the book in date order, with their facts.

    timing is the marriage timing of the shared chapters. The choice and the
    names of the windows are those of timing_words.window_roles, so that
    every chapter names the same ones as the chapter on dates. Each window
    has the facts of window_facts and its "role", "key", "name", "label",
    "note", "band", "stretch" and "average" (0 to 10, not rounded).
    """
    found = []
    for role in window_roles(timing, TOPIC.names):
        stretch = role["stretch"]
        inside = months[stretch.first:stretch.first + WINDOW_MONTHS]
        facts = window_facts(chart, months, make_window(inside), rows)
        facts.update({
            "role": role["role"], "key": ROLE_KEYS[role["role"]],
            "name": role["name"], "label": role["label"],
            "note": role["note"], "band": role["band"], "stretch": stretch,
            "average": average_of(timing, stretch),
        })
        found.append(facts)
    return found


def lord_of_window(window: dict) -> dict | None:
    """Takes the facts of a window. Gives the antardasha of most of its months.

    Gives None if the dasha table has ended by then.
    """
    longest = None
    for item in window["dashas"]:
        if item["level"] != "antardasha":
            continue
        if longest is None or item["months"] > longest["months"]:
            longest = item
    return longest


def marriage_signs(chart: Chart) -> list[int]:
    """Gives the signs of the three marriage points, each sign only once."""
    moon_sign = sign_of_planet(chart, "Moon")
    signs = [
        sign_of_house(chart, 7),
        (moon_sign + 6) % 12,
        sign_of_planet(chart, lord_of_house(chart, 7)),
    ]
    return list(dict.fromkeys(signs))


def marriage_points(chart: Chart) -> list[tuple[int, str]]:
    """Gives the three marriage points as (sign, name), the 7th house first.

    The names and their order are those of spouse_timing.py, which names a
    sign that is two points at once after the last of them.
    """
    seventh = sign_of_house(chart, 7)
    lord = lord_of_house(chart, 7)
    others = {}
    others[(sign_of_planet(chart, "Moon") + 6) % 12] = (
        "the 7th house counted from your Moon"
    )
    others[sign_of_planet(chart, lord)] = (
        f"the sign of your 7th lord, {with_the(lord)}"
    )
    points = [(seventh, "your 7th house")]
    for sign, name in others.items():
        if sign != seventh:
            points.append((sign, name))
    return points


def touch_text(chart: Chart, planet: str, month: Month) -> str:
    """Takes Jupiter or Saturn and a month. Says which marriage point it
    touches.

    The rule is that of spouse_timing.py: the planet passes through the sign
    or aspects it, in the middle of the month. Gives "" if it touches none.
    """
    sky_sign = sign_on_date(planet, month.middle)
    for sign, name in marriage_points(chart):
        if sky_sign == sign:
            return f"{planet} passes through {name}"
        if reaches_sign(planet, sky_sign, sign):
            return f"{planet} aspects {name}"
    return ""


def month_spans(months: list[Month], matches: list[bool]) -> list[tuple]:
    """Takes months, and True or False for each of them.

    Gives the first and last month of every unbroken run of True.
    """
    spans = []
    inside = False
    for month, match in zip(months, matches):
        if not match:
            inside = False
            continue
        if inside:
            spans[-1] = (spans[-1][0], month)
        else:
            spans.append((month, month))
        inside = True
    return spans


def growth_facts(chart: Chart, start: Month) -> dict:
    """Takes the first month of the best window. Gives the 36 months after it.

    "periods" are the antardashas in them, cut to those months. "touches" says
    when Jupiter and Saturn touch a marriage point, as month spans.
    """
    months = []
    for offset in range(GROWTH_MONTHS):
        months.append(start + offset)
    last = months[-1]
    points = link_points(marriage_links(chart))
    periods = []
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            first_month = local_month(chart, antar.start)
            last_month = local_month(chart, antar.end)
            if last_month - start < 0 or first_month - last > 0:
                continue
            # A period that ends in the first month of the next one is shown
            # until then, as on the free kundli.
            if last_month - start == 0 and first_month - start < 0:
                continue
            shown_first = first_month
            if shown_first - start < 0:
                shown_first = start
            shown_last = last_month
            if shown_last - last > 0:
                shown_last = last
            periods.append({
                "maha": maha.lord, "lord": antar.lord,
                "first": shown_first, "last": shown_last,
                "offset": shown_first - start,
                "length": shown_last - shown_first + 1,
                "points": points[antar.lord],
            })
    touches = {}
    for planet in ("Jupiter", "Saturn"):
        matches = []
        for month in months:
            matches.append(touch_text(chart, planet, month) != "")
        touches[planet] = {
            "spans": month_spans(months, matches),
            "matches": matches,
            "count": matches.count(True),
        }
    return {
        "first": start, "last": last, "periods": periods,
        "touches": touches,
    }


def fit_facts(chart: Chart) -> dict:
    """Takes a chart. Gives every Moon star by its Ashtakoota with this Moon.

    Each nakshatra is counted with this Moon on the bride's side and on the
    groom's side of the old tables. "average" is the mean of the two. A
    nakshatra that lies in two signs comes twice. The signs get the average of
    their nine padas.
    """
    own = moon_place(chart)
    rows = []
    for fit in star_fits(own, BRIDE):
        rows.append({
            "place": fit.place, "padas": fit.padas,
            "bride": fit.match, "groom": match_for(own, fit.place, GROOM),
            "bride_total": fit.total, "groom_total": fit.other_total,
            "average": (fit.total + fit.other_total) / 2,
            "reason": fit.reason,
        })
    # The best average first. Of equal ones, the earlier star comes first.
    rows.sort(key=lambda row: (
        -row["average"], row["place"].star, row["place"].sign,
    ))

    signs = []
    for sign in range(12):
        parts = []
        for row in rows:
            if row["place"].sign == sign:
                parts.append(row)
        total = 0
        for row in parts:
            total += row["average"] * len(row["padas"])
        # parts are sorted already, so the first one is the best.
        one = parts[0]["bride"]
        signs.append({
            "sign": sign, "average": round(total / 9, 1), "best": parts[0],
            "maitri": one.find("maitri").points,
            "bhakoot": one.find("bhakoot").points,
            "vashya": one.find("vashya").points,
        })
    signs.sort(key=lambda row: (-row["average"], row["sign"]))

    stars = []
    for star in range(27):
        total = 0
        for row in rows:
            if row["place"].star == star:
                total += row["average"] * len(row["padas"])
        stars.append(round(total / 4, 2))

    both_reach = 0
    for row in rows:
        if min(row["bride_total"], row["groom_total"]) >= USUAL_MARK:
            both_reach += 1
    return {
        "own": own, "rows": rows, "signs": signs, "stars": stars,
        "both_reach": both_reach,
    }


def seventh_facts(chart: Chart) -> dict:
    """Takes a chart. Gives the 7th house, the 7th from the Moon and links."""
    sign = sign_of_house(chart, 7)
    moon_seventh = (sign_of_planet(chart, "Moon") + 6) % 12
    kinds = ("movable", "fixed", "dual")
    return {
        "kind": kinds[sign % 3],
        "element": sign % 4,
        "moon_seventh": moon_seventh,
        "moon_seventh_lord": SIGN_LORDS[moon_seventh],
        "lagna_lord": lord_of_house(chart, 1),
        "lagna_lord_house": chart.planets[lord_of_house(chart, 1)].house,
        "lagna_link": the_lights(link_text(chart, 1, 7)),
    }


def the_lights(text: str) -> str:
    """Takes a sentence. Gives it with "the" before the Sun and the Moon."""
    # A "The" or "the" that is there already stays as it is.
    text = re.sub(r"(?<![Tt]he )\b(Sun|Moon)(, lord| rules)", r"the \1\2", text)
    if text:
        text = text[0].upper() + text[1:]
    return text


def point_signs(chart: Chart) -> list[tuple[int, list[str]]]:
    """Gives each sign of the three marriage points once, with the names of
    the points that fall in it: (sign, ["your 7th house"]), the 7th house
    first.
    """
    lord = lord_of_house(chart, 7)
    points = (
        (sign_of_house(chart, 7), "your 7th house"),
        ((sign_of_planet(chart, "Moon") + 6) % 12, "the 7th from your Moon"),
        (sign_of_planet(chart, lord), "the sign of your 7th lord"),
    )
    found = {}
    for sign, name in points:
        found.setdefault(sign, []).append(name)
    return list(found.items())


def calculate(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives all facts of the report."""
    months = score_months(chart, now)
    first_month = months[0].month
    points = link_points(marriage_links(chart))
    rows = signal_rows(months, points)
    lord = lord_of_house(chart, 7)
    aspecting = []
    for name in PLANET_NAMES:
        if aspects_house(chart, name, 7):
            aspecting.append(name)
    # The months of spouse_timing.py as 0 to 10 points, ranked by average.
    timing = book_timing(chart, now)
    book = book_facts(
        chart, now, TOPIC, timing, marriage_link_texts(chart),
        again=Again(lambda other: book_timing(other, now)),
    )
    windows = role_windows(chart, months, rows, timing)
    by_key = {}
    for window in windows:
        by_key[window["key"]] = window
    main = by_key["main"]
    return {
        "first_month": str(first_month),
        "last_month": str(first_month + (HORIZON_MONTHS - 1)),
        "months": rows,
        "windows": windows,
        "main": main,
        # None when no stretch is named for that role (timing_words.py).
        "second": by_key.get("second"),
        "quietest": by_key.get("quietest"),
        "dashas": dasha_rows(chart, months),
        "points": points,
        "slow_planets": transit_facts(months),
        "marriage_signs": marriage_signs(chart),
        "point_signs": point_signs(chart),
        "navamsa": navamsa_facts(chart),
        "seventh_sign": sign_of_house(chart, 7),
        "seventh": seventh_facts(chart),
        "lord": lord,
        "lord_house": chart.planets[lord].house,
        "lord_sign": sign_of_planet(chart, lord),
        "lord_level": condition(chart, lord),
        "lord_text": condition_text(chart, lord),
        "inside": planets_in_house(chart, 7),
        "aspecting": aspecting,
        "venus_house": chart.planets["Venus"].house,
        "venus_sign": sign_of_planet(chart, "Venus"),
        "venus_level": condition(chart, "Venus"),
        "venus_text": condition_text(chart, "Venus"),
        "jupiter_house": chart.planets["Jupiter"].house,
        "jupiter_sign": sign_of_planet(chart, "Jupiter"),
        "jupiter_level": condition(chart, "Jupiter"),
        "jupiter_text": condition_text(chart, "Jupiter"),
        "jupiter_aspects": {
            "house": aspects_house(chart, "Jupiter", 7),
            "lord": reaches_sign(
                "Jupiter", sign_of_planet(chart, "Jupiter"),
                sign_of_planet(chart, lord),
            ),
        },
        "spouse_planet": spouse_planet_facts(chart),
        "upapada": upapada_facts(chart),
        "sade_sati": saturn_facts(chart, timing, now),
        "pace": pace_facts(chart),
        "mars": mars_facts(chart),
        "look_back": look_back_facts(chart, now),
        "no_look_back": no_look_back(chart, now),
        "growth": growth_facts(chart, main["start"]),
        "fits": fit_facts(chart),
        "book": book,
    }


# --- Text ------------------------------------------------------------------

# How a window compares with the reader's own months, in the words of the
# key points. These are the band words of the chapter on dates (stronger,
# ordinary, quieter), so that one stretch is never "mild" in one place and
# "stronger" in another. The words strong, good and mild for the number of
# signals stay in the chapter on the method.
BAND_IN_A_LINE = {
    "stronger": "in the stronger part of your range",
    "ordinary": "in the ordinary part of your range",
    "quieter": "in the quieter part of your range",
}

# Four or more months of a window reach this number. Single months can have
# more.
SIGNALS_TEXT = {
    0: "few signals or none",
    1: "at least one signal",
    2: "at least two signals",
    3: "at least three signals",
    4: "all four signals",
}

NUMBER_WORDS = ("none", "one", "two", "three", "four", "five", "six")

LORD_TEXT = {
    "strong": "is strong there, which may point to a partner with a firm "
              "character.",
    "medium": "is medium there, which may point to a partner with an even "
              "temper and ordinary ups and downs.",
    "weak": "is weak there. That does not describe a weak person. It suggests "
            "that the match may need more patience before it settles.",
}

VENUS_TEXT = {
    "strong": "warmth and attraction may come easily to you.",
    "medium": "closeness may grow best when you give it time.",
    "weak": "you may be slow to show affection, or unsure if it is returned. "
            "Saying it simply can help.",
}

# What the dignity of the 7th lord in its birth sign tends to add.
LORD_DIGNITY_WORDS = {
    "exalted": "its sign of exaltation, its best sign, which the tradition "
               "reads as a well-supported house of marriage",
    "moolatrikona": "its moolatrikona sign, where a planet works in its "
                    "clearest form, so marriage matters tend to be handled "
                    "with purpose",
    "own": "a sign of its own, so marriage matters are at home and tend to be "
           "handled with confidence",
    "friend": "the sign of a friend, so marriage matters tend to find help "
              "and goodwill",
    "neutral": "a neutral sign, so marriage matters depend mostly on the "
               "dashas and on effort",
    "enemy": "the sign of a planet it does not get on with, so marriage "
             "matters may need some give and take before they settle",
    "debilitated": "its sign of fall, where its results tend to come through "
                   "practice and patience rather than by themselves",
}

# What the same planet's sign in D9 adds, in words of this report.
LORD_D9_WORDS = {
    "exalted": "which tends to make the bond grow stronger with the years",
    "own": "a sign of its own, so what begins tends to stay steady",
    "friend": "a friendly sign, which usually helps a bond to settle",
    "neutral": "a neutral sign, so the birth chart says most here",
    "enemy": "a sign where it has to adapt, so the bond may ask for patience "
             "in its first years",
    "debilitated": "its sign of fall, so care and practice count for more "
                   "than first sparks",
}

# A paragraph that is put together from single sentences has at most about this
# many words.
LONGEST_PARAGRAPH = 60


def rashi_name(sign: int) -> str:
    """Takes a sign, 0 to 11. Gives "Karka (Cancer)"."""
    return f"{RASHIS[sign]} ({SIGNS[sign]})"


def capital(text: str) -> str:
    """Takes a sentence. Gives it with a capital letter at its start."""
    return text[0].upper() + text[1:]


def paragraphs_from(sentences: list[str]) -> list[str]:
    """Takes sentences. Gives them as paragraphs that are not too long."""
    paragraphs = []
    for sentence in sentences:
        if paragraphs:
            longer = f"{paragraphs[-1]} {sentence}"
            if count_words(longer) <= LONGEST_PARAGRAPH:
                paragraphs[-1] = longer
                continue
        paragraphs.append(sentence)
    return paragraphs


def names_with_the(planets: list[str]) -> str:
    """Takes planets. Gives "the Sun, Mars and Venus"."""
    names = []
    for planet in planets:
        names.append(with_the(planet))
    return join_words(names)


def spans_text(spans: list[tuple]) -> str:
    """Takes month spans. Gives "from June 2028 to May 2029 and in July
    2029"."""
    texts = []
    for first, last in spans:
        if first == last:
            texts.append(f"in {first}")
        else:
            texts.append(f"from {first} to {last}")
    return join_words(texts)


def dates_phrase(dates: str) -> str:
    """Takes "March 2027 to May 2030" or "March 2027". Gives it after a verb.

    That is "from March 2027 to May 2030" or "in March 2027".
    """
    if " to " in dates:
        return f"from {dates}"
    return f"in {dates}"


def number_word(number: int) -> str:
    """Takes 0 to 6. Gives "none" to "six"; larger numbers stay digits."""
    if number < len(NUMBER_WORDS):
        return NUMBER_WORDS[number]
    return str(number)


def noun_for(number: int, one: str, more: str) -> str:
    """Takes a count and a noun in two forms. Gives the one that fits.

    noun_for(1, "month", "months") gives "month"; any other count gives
    "months".
    """
    if number == 1:
        return one
    return more


def link_level(points: float) -> str:
    """Takes the marriage points of a planet. Says how close its link is."""
    if points >= CLEAR_LINK:
        return "a clear link to marriage"
    if points > 0:
        return "only a slight link to marriage"
    # "No link" for ten years reads like "no marriage", so it is "neutral".
    return "a neutral role for marriage"


# --- The reasons for a window ----------------------------------------------

def how_long(months: int) -> str:
    """Takes a number of months in a window. Gives the start of a sentence."""
    if months == WINDOW_MONTHS:
        return ""
    if months >= MOST_MONTHS:
        return "For most of this period, "
    return "For part of this period, "


def dasha_sentence(item: dict, is_known: bool) -> str:
    """Takes a dasha of a window. Gives its link to marriage in a sentence.

    is_known is True if the section on the strongest stretch explained the
    planet. A planet without a link is called neutral, never "no signal":
    a long mahadasha without a link must not read as "no marriage". Within
    it, the shorter periods and Jupiter and Saturn set the timing.
    """
    planet = with_the(item["lord"])
    start = capital(
        f"{how_long(item['months'])}the {item['lord']} {item['level']}"
    )
    if is_known and item["points"] >= CLEAR_LINK:
        return f"{start} helps, as in your strongest stretch."
    if is_known:
        return f"{start} is neutral here, as in your strongest stretch."
    if item["points"] == 0 and item["level"] == "mahadasha":
        return (
            f"{start} is neutral for this question, so within it the shorter "
            "periods and Jupiter and Saturn set the timing."
        )
    if item["points"] == 0:
        return f"{start} is neutral for marriage in your chart."
    if item["points"] < CLEAR_LINK:
        return (
            f"{start} has only a slight link to marriage, too slight for a "
            f"signal: {planet} {item['why']}."
        )
    return f"{start} helps because {planet} {item['why']}."


def dasha_sentences(window: dict, known: list[str]) -> list[str]:
    """Takes a window, and the planets that an earlier section explained.

    Gives the sentences on its dashas.
    """
    if not window["dashas"]:
        return ["The dasha table covers about 120 years from birth and has "
                "ended by then, so only Jupiter and Saturn can give a signal."]
    sentences = []
    done = []
    for item in window["dashas"]:
        lord = item["lord"]
        if lord in done:
            # The same planet runs the mahadasha and the antardasha.
            effect = "so its links count twice"
            if item["points"] == 0:
                effect = "so the antardasha is neutral as well"
            elif item["points"] < CLEAR_LINK:
                effect = "and its link stays too slight for a signal"
            sentences.append(capital(
                f"{how_long(item['months'])}{with_the(lord)} runs the "
                f"antardasha as well, {effect}."
            ))
            continue
        done.append(lord)
        sentences.append(dasha_sentence(item, lord in known))
    return joined_known(sentences)


def joined_known(sentences: list[str]) -> list[str]:
    """Takes the dasha sentences of a window. When both say the same thing
    about the strongest stretch, gives them as one: "The Rahu mahadasha and
    the Jupiter antardasha help, as in your strongest stretch."
    """
    if len(sentences) != 2:
        return sentences
    for ending, plural in (
        (" helps, as in your strongest stretch.",
         " help, as in your strongest stretch."),
        (" is neutral here, as in your strongest stretch.",
         " are neutral here, as in your strongest stretch."),
    ):
        first, second = sentences
        if (first.startswith("The ") and second.startswith("The ")
                and first.endswith(ending) and second.endswith(ending)):
            return [
                f"{first.removesuffix(ending)} and the "
                f"{second.removesuffix(ending).removeprefix('The ')}{plural}"
            ]
    return sentences


def transit_sentences(window: dict, lord: str) -> list[str]:
    """Takes a window and the 7th lord. Gives what Jupiter and Saturn do."""
    sentences = []
    for item in window["transits"]:
        if not item["parts"]:
            number = NUMBER_WORDS[item["months"]]
            sentences.append(
                f"{item['planet']} touches a marriage point in {number} of "
                "these months."
            )
        for number, part in enumerate(item["parts"]):
            start = how_long(part["months"])
            if number > 0:
                start = "For another part, "
            # The name of the 7th lord was told before.
            text = part["text"].removesuffix(f", {lord}")
            sentences.append(f"{start}{text}.")
    return sentences


def signals_fact(window: dict) -> str:
    """Takes a window. Gives the line on its signals for the facts list."""
    numbers = []
    for number in window["monthly_signals"]:
        numbers.append(str(number))
    return f"Signals month by month, out of 4: {', '.join(numbers)}"


def signal_when(window: dict) -> list[str]:
    """Takes a window. Gives each signal with the months in which it acts."""
    rows = window["rows"]
    months = []
    for row in rows:
        months.append(row["month"])
    lines = []
    for key, level in (("maha", "mahadasha"), ("antar", "antardasha")):
        lords = []
        for row in rows:
            if row[key] and row[key] not in lords:
                lords.append(row[key])
        for lord in lords:
            matches = []
            for row in rows:
                matches.append(row[key] == lord and row[f"{key}_on"])
            spans = month_spans(months, matches)
            if spans:
                lines.append(
                    f"The {lord} {level} gives a signal "
                    f"{spans_text(spans)}."
                )
    for key, planet in (("jupiter", "Jupiter"), ("saturn", "Saturn")):
        matches = []
        for row in rows:
            matches.append(row[key] != "")
        spans = month_spans(months, matches)
        if spans:
            lines.append(f"{planet} gives a signal {spans_text(spans)}.")
    return lines


# --- Your answer -----------------------------------------------------------

# --- The windows in the words of timing_words.py ---------------------------

def timing_of(facts: dict):
    """Gives the marriage timing of the book: months of 0 to 10 points."""
    return facts["book"]["timing"]


def lower_name(window: dict) -> str:
    """Takes a window. Gives its name for the middle of a sentence, such as
    "next strongest stretch".
    """
    return window["name"][0].lower() + window["name"][1:]


def your_name(window: dict) -> str:
    """Takes a window. Gives its name with "your" in front, for the middle
    of a sentence: "your next strongest stretch". A name that already
    begins with "Another" keeps it: "another strong stretch".
    """
    name = lower_name(window)
    if name.startswith("another "):
        return name
    return f"your {name}"


def age_part(facts: dict, month: Month) -> str:
    """Gives ", from age 32" for something that begins in that month, or "".

    Only for key points, boxes and sections that no AI rewrites.
    """
    age = age_text(facts["book"], month)
    if not age:
        return ""
    return f", from {age}"


def age_in_brackets(facts: dict, month: Month) -> str:
    """Gives " (age 32)" for that month, or "", where "from May 2030, from
    age 32" would say "from" twice. Only for sections no AI rewrites and
    for boxes.
    """
    age = age_text(facts["book"], month)
    if not age:
        return ""
    return f" ({age})"


def other_windows(facts: dict) -> list[dict]:
    """Gives the named windows other than the strongest one, in date order."""
    others = []
    for window in facts["windows"]:
        if window["key"] != "main":
            others.append(window)
    return others


def separate_rivals(timing) -> list:
    """Gives the close stretches that lie outside the close span: six months
    with a little less support than the strongest stretch. None has more,
    because the book ranks by the average (book_timing).
    """
    low, high = span_places(timing)
    almost = []
    for rival in rivals(timing):
        if not overlaps(rival.first, rival.length, low, high):
            almost.append(rival)
    return almost


# A close span that begins this many months before the strongest stretch
# is named as an earlier chance (sooner_month).
SOONER_MONTHS = 3


def sooner_rivals(timing) -> list:
    """Gives the separate close stretches that begin before the strongest
    one, in date order. Each averages within CLOSE_MARGIN of it, so a
    reader need not wait for the later dates.
    """
    sooner = []
    for rival in separate_rivals(timing):
        if rival.first < timing.best.first:
            sooner.append(rival)
    return sooner


def sooner_span(timing) -> bool:
    """True if support stays close to its highest from SOONER_MONTHS or
    more before the strongest stretch begins (span_places).
    """
    low, _ = span_places(timing)
    return timing.best.first - low >= SOONER_MONTHS


def sooner_month(timing) -> Month | None:
    """Gives the first month in which six months begin that come close to
    the strongest stretch and lie before it: the start of the first sooner
    rival or of the close span. None if the strongest stretch is the first
    such time.
    """
    places = [rival.first for rival in sooner_rivals(timing)]
    if sooner_span(timing):
        places.append(span_places(timing)[0])
    if not places:
        return None
    return timing.months[min(places)].month


def close_times(timing) -> list:
    """Gives the strongest stretch and the separate close stretches in date
    order: the times that score almost the same.
    """
    times = [*separate_rivals(timing), timing.best]
    times.sort(key=lambda stretch: stretch.first)
    return times


ORDER_WORDS = ("first", "second", "third", "fourth", "fifth", "sixth")


def place_word(place: int) -> str:
    """Takes a place counted from 0. Gives "first" to "sixth", then "last"
    (only the strongest stretch is asked for, and after six it is the last
    one named or close to it)."""
    if place < len(ORDER_WORDS):
        return ORDER_WORDS[place]
    return "last"


def sooner_opening(facts: dict) -> list[str]:
    """Gives the first sentences of the answer when a separate stretch
    scores almost the same as the strongest one and comes before it: all
    close times in date order, which of them scores highest, and that the
    reader need not wait for it. [] if there is no such stretch.

    The strongest stretch is never the first of them here, and of equal
    stretches the earliest is the strongest (book_timing), so "by a small
    margin" is true.
    """
    timing = timing_of(facts)
    if not sooner_rivals(timing):
        return []
    times = close_times(timing)
    best = [stretch.first for stretch in times].index(timing.best.first)
    count = number_word(len(times))
    if len(times) == 2:
        which = "The later one"
        rest = "The earlier one is"
    else:
        which = f"The {place_word(best)} of them"
        rest = "Each earlier one is"
        if best == 1:
            rest = "The first is"
    return [
        f"Your chart favours meeting your spouse in {count} stretches that "
        f"score almost the same: {stretch_dates(times)}.",
        f"{which} scores highest, by a small margin, so this report calls "
        f"it your strongest stretch. {rest} almost as good a time to look, "
        "so you need not wait for the later dates.",
    ]


def equal_stretches(timing) -> list:
    """Gives the other six months inside the close span that have the same
    points as the strongest stretch (it is the earliest of them), in date
    order.
    """
    best = timing.best
    best_total = total_of(timing, best.first, best.length)
    low, high = span_places(timing)
    found = []
    for first in range(low, high - best.length + 2):
        if first == best.first:
            continue
        if total_of(timing, first, best.length) >= best_total - TINY:
            found.append(make_stretch(list(timing.months), first, best.length))
    return found


def stretch_dates(stretches: list) -> str:
    """Takes stretches. Gives "May 2028 to October 2028 and June 2030 to
    November 2030", with full dates for a section that an AI may rewrite.
    """
    dates = []
    for stretch in stretches:
        dates.append(stretch.dates)
    return join_words(dates)


def lead_sentences(facts: dict, named: bool = False) -> list[str]:
    """Gives what is said about the lead of the strongest stretch, with full
    dates: the span in which support stays close to its highest, the
    separate stretches that come close, or that none comes close.

    "No other six months come close" is only said when it is true
    (timing_words.lead_is_clear). named is True when the opening has named
    every close stretch and which one scores highest (sooner_opening), so
    that neither is said twice.
    """
    timing = timing_of(facts)
    main = facts["main"]
    sentences = []
    wider = span_is_wider(timing)
    if wider:
        first, last = close_span(timing)
        sentences.append(
            f"Support stays close to its highest from {first} to {last}."
        )
        # True in every chart: the book ranks by the average (book_timing).
        ties = equal_stretches(timing)
        if len(ties) == 1 and named:
            sentences.append(
                f"Within that span, {ties[0].dates} scores the same as "
                f"{main['dates']}."
            )
        elif len(ties) == 1:
            sentences.append(
                f"Within that span, {main['dates']} scores highest, and "
                f"{ties[0].dates} scores the same."
            )
        elif ties:
            sentences.append(
                f"Within that span, {number_word(len(ties) + 1)} "
                f"stretches of six months share the highest average. {main['dates']} is the "
                "first of them."
            )
        elif not named:
            sentences.append(
                f"Within that span, {main['dates']} scores highest, by a "
                "small margin."
            )
        if sooner_span(timing) and not named:
            first, _ = close_span(timing)
            sentences.append(
                f"So you need not wait for {timing.best.start}: the months "
                f"from {first} on are almost as good a time to look."
            )
    almost = [] if named else separate_rivals(timing)
    if almost:
        sentences.append(as_high_line(timing, almost))
    if lead_is_clear(timing):
        if wider:
            sentences.append(
                "Outside that span, no six months in the next seven years "
                "come close to it."
            )
        else:
            sentences.append(
                "No other six months in the next seven years come close to it."
            )
    return sentences


def span_note(facts: dict, short: bool = False) -> str:
    """Gives the close span for a key point: " (support stays close to it
    until December 2031)", " (support is close to it from April to December
    2031)", or "" when the span is the strongest stretch itself. short
    gives " (almost as strong until December 2031)" for a line that is long.
    """
    timing = timing_of(facts)
    if not span_is_wider(timing):
        return ""
    first, last = close_span(timing)
    if short and first == timing.best.start:
        return f" (almost as strong until {last})"
    if short:
        return f" (almost as strong from {from_to(first, last)})"
    if first == timing.best.start:
        return f" (support stays close to it until {last})"
    return f" (support is close to it from {from_to(first, last)})"


def low_span(timing, stretch) -> tuple[int, int] | None:
    """Takes a quiet stretch. Gives the first and last place of the longest
    run of months, touching it, in which every month scores no more than
    CLOSE_MARGIN above its average. None if that run is not longer than
    the stretch itself, so that "stays at this low level" is only said when
    it is true month by month.
    """
    limit = average_of(timing, stretch) + CLOSE_MARGIN + TINY
    scores = []
    for month in timing.months:
        scores.append(month.score)
    best = None
    for place in range(stretch.first, stretch.first + stretch.length):
        if scores[place] > limit:
            continue
        first = place
        while first > 0 and scores[first - 1] <= limit:
            first -= 1
        last = place
        while last + 1 < len(scores) and scores[last + 1] <= limit:
            last += 1
        if best is None or last - first > best[1] - best[0]:
            best = (first, last)
    if best is None or best[1] - best[0] + 1 <= stretch.length:
        return None
    return best


def other_window_sentence(window: dict) -> str:
    """Takes a window that is not the strongest. Gives one sentence on it,
    with full dates, in the words of its role.
    """
    dates = window["dates"]
    if window["role"] == "quiet":
        return (
            f"Your quietest stretch, {dates}, suits preparing and finishing."
        )
    if window["role"] == "least" and is_supportive(window):
        return (
            f"Even your least supported stretch, {dates}, averages above the "
            "mark that our scale calls supportive."
        )
    if window["role"] == "least":
        return (
            f"Even your least supported stretch, {dates}, stays ordinary for "
            "you."
        )
    return f"{capital(your_name(window))} runs from {dates}."


def is_supportive(window: dict) -> bool:
    """Takes a named window. True if it averages SUPPORTIVE (5.5) or more
    on the 0 to 10 scale. A quietest stretch like that is called "least
    supported, still supportive on our scale" (TOPIC.names).
    """
    return window["average"] >= SUPPORTIVE - TINY


def window_when_line(facts: dict, window: dict) -> str:
    """Takes a window. Gives its line for a "When it matters" box, with the
    age at its start: "Strongest stretch: May 2031 to October 2031, from age
    32, in the stronger part of your range."
    """
    line = f"{full_name(window)}: {window['dates']}"
    line += age_part(facts, window["start"])
    if window["key"] == "quietest":
        return f"{line}."
    return f"{line}, {band_in_a_line(facts, window)}."


ALMOST_AS_STRONG = "almost as strong as your strongest stretch"


def band_in_a_line(facts: dict, window: dict) -> str:
    """Takes a window that is not the quietest. Gives how it compares, for
    the end of a line: its band among the reader's own months, or, for a
    next strongest stretch within CLOSE_MARGIN of the strongest one,
    "almost as strong as your strongest stretch".
    """
    if window["key"] == "second":
        for rival in rivals(timing_of(facts)):
            if rival.dates == window["dates"]:
                return ALMOST_AS_STRONG
    return BAND_IN_A_LINE[window["band"]]


def sooner_gap(timing) -> int:
    """Gives how many months lie between the first month that comes close
    to the strongest stretch (sooner_month) and its own first month."""
    places = [rival.first for rival in sooner_rivals(timing)]
    if sooner_span(timing):
        places.append(span_places(timing)[0])
    return timing.best.first - min(places)


def sooner_found(facts: dict) -> list[str]:
    """Gives the key line on an earlier time that scores almost the same as
    the strongest stretch, or [] (sooner_month)."""
    timing = timing_of(facts)
    early = sooner_rivals(timing)
    if early:
        gap = timing.best.first - early[0].first
        return [
            f"{early[0].dates} averages almost as much and begins {gap} "
            "months sooner."
        ]
    if sooner_span(timing):
        first, _ = close_span(timing)
        return [
            f"Support is close to its highest from {first} on, "
            f"{sooner_gap(timing)} months before the strongest stretch "
            "begins."
        ]
    return []


def is_named(facts: dict, stretch) -> bool:
    """True if a stretch is one of the named windows of this report."""
    for window in facts["windows"]:
        if window["dates"] == stretch.dates:
            return True
    return False


def sooner_when(facts: dict) -> list[str]:
    """Gives the line for a "When it matters" box on an earlier time that
    scores almost the same as the strongest stretch, with the age. [] if
    there is none, or if it is a named window with a line of its own.
    """
    timing = timing_of(facts)
    early = sooner_rivals(timing)
    if early:
        if is_named(facts, early[0]):
            return []
        age = age_part(facts, early[0].start)
        return [f"Almost as strong, and sooner: {early[0].dates}{age}."]
    if sooner_span(timing):
        first, _ = close_span(timing)
        return [
            "Support is close to its highest from "
            f"{first}{age_in_brackets(facts, first)} on."
        ]
    return []


def sooner_for_family(facts: dict) -> list[str]:
    """Gives the sentence for the family page on an earlier time that
    scores almost the same as the strongest stretch, or []."""
    timing = timing_of(facts)
    early = sooner_rivals(timing)
    if early:
        return [
            f"{early[0].dates} scores almost as high as the strongest "
            "stretch and comes sooner, so the search need not wait for the "
            "later dates."
        ]
    if sooner_span(timing):
        first, _ = close_span(timing)
        age = age_in_brackets(facts, first)
        return [
            f"Support is already close to its highest from {first}{age}, so "
            "the search need not wait for the strongest stretch itself."
        ]
    return []


def answer_section(facts: dict) -> dict:
    """Gives the first section: the window, how strong it is, how close the
    others come, and what it means if you have someone or do not wish to
    marry. An AI may rewrite it, so it has no age.
    """
    main = facts["main"]
    timing = timing_of(facts)
    sooner = sooner_opening(facts)
    named = []
    if sooner:
        named = [stretch.dates for stretch in close_times(timing)]
    which = "your strongest stretch" if sooner else "this window"
    strength = (
        f"In most months of {which} we count "
        f"{SIGNALS_TEXT[main['signals']]}."
    )
    if main["strength"] == "moderate":
        strength += " Treat the timing as a loose guide."
    found = (
        f"No six months in a row between {facts['first_month']} and "
        f"{facts['last_month']} average more on our 0 to 10 scale than "
        f"{main['dates']}."
    )
    others = []
    keep = [main["dates"]]
    when = []
    for window in facts["windows"]:
        when.append(window_when_line(facts, window))
        if window["key"] != "main":
            if window["dates"] not in named:
                others.append(other_window_sentence(window))
            keep.append(window["dates"])
    when.extend(sooner_when(facts))
    for dates in named:
        if dates not in keep:
            keep.append(dates)
    meaning = (
        "This time may bring a meeting that grows into something serious, "
        "or move an existing friendship forward. It is a favourable time, "
        "not a fixed date."
    )
    if sooner:
        meaning = (
            "Each of these times may bring a meeting that grows into "
            "something serious, or move an existing friendship forward. "
            "They are favourable times, not fixed dates."
        )
    opening = [
        f"Your chart favours meeting your spouse from {main['dates']}.",
        *lead_sentences(facts),
    ]
    if sooner:
        opening = [*sooner, *lead_sentences(facts, named=True)]
    return section(
        "answer", "The short answer",
        [
            *paragraphs_from(opening),
            "We compare four signals. Two are the long and the short planetary "
            "period of that time, called mahadasha and antardasha. The other "
            "two are Jupiter and Saturn. The more of them act together, the "
            f"higher a month scores. {strength}",
            meaning,
            *paragraphs_from(others),
            "If you already have someone, the same stretches suit serious "
            "talks and meeting each other's families. If you do not wish to "
            "marry, nothing in this report is a reason to marry, or to wait, "
            "against your own wish.",
        ],
        keep=keep,
        found=[found, *sooner_found(facts)],
        when=when,
        helps=[
            "Share the strongest months with your family, so introductions "
            "in those months get a second meeting rather than a quick no.",
        ],
    )


# --- The next twelve months ------------------------------------------------

def nearest_run(facts: dict):
    """Gives the nearest run of stronger months as a stretch, when it ends
    before the strongest stretch begins, or None.

    None as well when the strongest stretch is open or near, or when no
    such run begins within timing_words.NEAR_MONTHS: then there is nothing
    sooner to name.
    """
    timing = timing_of(facts)
    near = nearest_stretch(timing, facts["book"]["today"])
    if near is None or near.end - timing.best.start >= 0:
        return None
    return near


def year_months_in(timing, year: list, band: str) -> list:
    """Takes the timing, the scored months of the coming year and a band
    ("stronger" or "quieter"). Gives the months of that year in that band,
    measured against all the months of the report, as in the chapter on
    dates.
    """
    found = []
    for month in year:
        if band_of(timing, month.score) == band:
            found.append(month.month)
    return found


def coming_lines(facts: dict) -> list[str]:
    """Gives the sentences about the next twelve months, in our own words
    (the key point says the same in the words of timing_words.py).

    In this order: the strongest stretch if it is open or near; the nearest
    run of stronger months within a year and a half; the months of the
    coming year that have more support than the rest; when the year is
    even, the next change of dasha.
    """
    book = facts["book"]
    timing = timing_of(facts)
    today = book["today"]
    best = timing.best
    year = coming_year(timing, today)
    lines = []
    named = []
    if strongest_is_soon(timing, today):
        lines.append(
            f"Your strongest stretch runs from {from_to(best.start, best.end)}"
            f"{age_part(facts, best.start)}, so the coming months count most."
        )
    else:
        near = nearest_stretch(timing, today)
        if near is not None:
            named = [near.start, near.end]
            lines.append(
                "The first run of your stronger months is "
                f"{span_text(near.start, near.end)}"
                f"{age_part(facts, near.start)}. You need not wait for "
                f"{best.start} to meet people."
            )
    top = year_months_in(timing, year, "stronger")
    lows = year_months_in(timing, year, "quieter")
    run = best_months_of_year(year)
    # True when the nearest stretch above already names these months.
    covered = bool(
        named and top and named[0] - top[0] <= 0 and top[-1] - named[1] <= 0
    )
    if top and not covered:
        if len(top) == 1:
            told = f"{months_text(top)} is one of your stronger months"
        else:
            told = f"{months_text(top)} are among your stronger months"
        lines.append(f"Of the months up to {year[-1].month}, {told}.")
    elif run and not top:
        lines.append(
            "No month of the coming year is among your stronger ones. "
            f"Compared with each other, {months_text([m.month for m in run])} "
            f"{'has' if len(run) == 1 else 'have'} a little more support."
        )
    elif year and not top:
        row = next_change(book)
        lines.append(
            f"The months from {year[0].month} to {year[-1].month} are even "
            "for you, so effort and offers count more than timing."
        )
        if row is not None:
            lines.append(
                f"Your next change of period comes on {row['start']}."
            )
    if top and lows:
        lines.append(
            f"Support is lower in {months_text(lows)}. Meetings can still "
            "happen then, and such months suit getting to know someone you "
            "have already met."
        )
    lines.append(
        "Introductions and meetings can go on in every month. The months "
        "named here simply have more support."
    )
    return lines


def next_year_section(facts: dict) -> dict:
    """Gives "The next 12 months": what the coming year holds, the nearest
    good stretch, a new mahadasha and the edge of the report. No AI rewrites
    it, so it may give ages.
    """
    book = facts["book"]
    timing = timing_of(facts)
    today = book["today"]
    year = coming_year(timing, today)
    paragraphs = paragraphs_from(coming_lines(facts))
    paragraphs.extend(maha_change_lines(book))
    for line in (low_support_line(timing, TOPIC.names), edge_line(timing)):
        if line:
            # This book writes two short sentences where the shared line
            # has a semicolon.
            parts = []
            for part in line.split("; "):
                parts.append(capital(part))
            paragraphs.append(". ".join(parts))
    found = []
    when = []
    proof = []
    if year:
        scores = []
        for month in year:
            scores.append(month.score)
        found.append(
            f"From {year[0].month} to {year[-1].month} your months score "
            f"{number_text(min(scores))} to {number_text(max(scores))} of 10, "
            "on the same scale as the chapter on dates."
        )
        # The words of the year chapter: "under 1" for a very quiet month,
        # one decimal for the rest (timing_words.number_text).
        numbers = []
        for score in scores:
            numbers.append(number_text(score))
        proof.append(
            f"Scores out of 10, {from_to(year[0].month, year[-1].month)}: "
            f"{', '.join(numbers)}"
        )
    else:
        found.append(
            "The months of this report begin more than a year from now."
        )
    top = year_months_in(timing, year, "stronger")
    if top:
        when.append(
            f"Your stronger months in the coming year: {months_text(top)}."
        )
    near = nearest_stretch(timing, today)
    if near is not None:
        when.append(
            "Nearest run of stronger months: "
            f"{span_text(near.start, near.end)}"
            f"{age_part(facts, near.start)}."
        )
    return section(
        "next_year", "The next 12 months", paragraphs, proof,
        rewrite=False, found=found, when=when,
        helps=[
            "If your family is meeting proposals now, keep going with the "
            "ones that interest you. A stronger month adds support. It is "
            "not the only door.",
        ],
    )


# --- For the family's search -----------------------------------------------

def matching_title() -> str:
    """Gives the title of the report that compares two full charts.

    It is read from the list of reports, because titles may change. The
    import stays inside, since that list imports this file.
    """
    from . import find_report
    return find_report("milan").title


def family_section(facts: dict) -> dict:
    """Gives "For your family's search": the windows with ages, how to use
    the Moon star of a biodata, what this report does not check, and the
    consent sentence. No AI rewrites it.
    """
    own = facts["fits"]["own"]
    best_stars = []
    for row in facts["fits"]["rows"]:
        name = row["place"].star_name
        if name not in best_stars and len(best_stars) < 3:
            best_stars.append(name)
    dates = []
    when = []
    for window in facts["windows"]:
        age = age_part(facts, window["start"])
        span = from_to(window["start"], window["end"])
        dates.append(f"{capital(lower_name(window))}: {span}{age}.")
        when.append(f"{window['name']} begins in {window['start']}{age}.")
    paragraphs = [
        "Many families start looking before a strong stretch begins, and "
        "that is fine. This page puts the dates in one place for the people "
        "who help you search.",
        " ".join(dates),
        *sooner_for_family(facts),
        "Proposals and meetings can go on in every month. These stretches "
        "simply have more support.",
        "If a biodata gives the Moon star, the chapter "
        f"\"{FITS}\" shows how it matches with yours. It is one point among "
        "many. The stars with the highest average with yours are "
        f"{join_words(best_stars)}.",
        "If they ask whether you are Manglik, the section \"Mangal dosha: are "
        "you Manglik?\" has the answer. This report does not compare two full "
        f"charts. The {matching_title()} does.",
        EXACT_CONSENT,
        *marriage_age_lines(facts["book"]["born"], facts["book"]["day"]),
    ]
    return section(
        "family", "For your family's search", paragraphs,
        [f"Your Moon: {own.star_name}, pada {own.pada}, in "
         f"{sign_name(own.sign_name)}"],
        rewrite=False,
        found=[
            f"Your own Moon star, to compare with a biodata: "
            f"{own.star_name}, pada {own.pada}.",
        ],
        when=when,
        helps=[
            "Tell the people who search for you what matters most to you in "
            "a partner, so the search follows your wishes too.",
        ],
        own_words=("Manglik", "dosha"),
    )


def full_text(full: int) -> str:
    """Takes how many months of a window have three or four signals.

    Gives the sentence that says so.
    """
    if full == WINDOW_MONTHS:
        return "In all six months, three or four signals act together."
    if full == 0:
        return (
            "In none of the six months do three or four signals act together."
        )
    return (
        f"In {number_word(full)} of the six months, three or four signals act "
        "together."
    )


def sources_fact(window: dict) -> str:
    """Takes a window. Gives in how many of its months each signal acts, for
    the "From your chart" box: the drawing above it shows the same months.
    """
    counts = {"maha": 0, "antar": 0, "jupiter": 0, "saturn": 0}
    for row in window["rows"]:
        counts["maha"] += row["maha_on"]
        counts["antar"] += row["antar_on"]
        counts["jupiter"] += row["jupiter"] != ""
        counts["saturn"] += row["saturn"] != ""
    return (
        f"Months with a signal, of {WINDOW_MONTHS}: mahadasha "
        f"{counts['maha']}, antardasha {counts['antar']}, Jupiter "
        f"{counts['jupiter']}, Saturn {counts['saturn']}"
    )


def why_section(facts: dict) -> dict:
    """Gives the section on the reasons for the strongest stretch.

    The drawing of the four signals shows every month, so the section has
    no table: its counts stand in the "From your chart" box.
    """
    main = facts["main"]
    full = 0
    for number in main["monthly_signals"]:
        if number >= 3:
            full += 1
    return section(
        "why", "Why this period",
        [
            "In Vedic astrology the 7th house stands for marriage. Yours is in "
            f"{rashi_name(facts['seventh_sign'])}, and its lord is "
            f"{with_the(facts['lord'])}. The planets connected with this house "
            "tend to bring marriage matters forward when their turn comes.",
            "A dasha is a planet's turn to shape events. A mahadasha is the "
            "long turn, and an antardasha is the shorter one inside it. On top "
            "of that we look at the slow planets Jupiter and Saturn. A modern "
            "rule of thumb says that marriage is likelier when both of them "
            "touch the marriage points of the chart.",
            f"This is what we find from {main['dates']}, first in the "
            "dashas and then in the sky.",
            *paragraphs_from(dasha_sentences(main, [])),
            *paragraphs_from(transit_sentences(main, facts["lord"])),
        ],
        [signals_fact(main), sources_fact(main)],
        keep=[main["dates"]],
        found=[full_text(full)],
        when=signal_when(main),
    )


# --- Your windows, step by step --------------------------------------------

def second_rank_text(facts: dict, order: str) -> str:
    """Says where the second named stretch comes from, truthfully.

    It is the best stretch outside the close span, or the best one at least
    six months away from the strongest (book_timing). The first also when
    six months nearer than that score almost as high as the strongest ones
    (timing_words.close_second).
    """
    timing = timing_of(facts)
    second = facts["second"]
    opening = (
        f"The period from {second['dates']} comes {order} your strongest "
        "stretch."
    )
    if second["stretch"].first != timing.second.first:
        if not span_is_wider(timing):
            # The span is the strongest stretch itself.
            return (
                f"{opening} It has the most support of all six months "
                "outside your strongest stretch."
            )
        first, last = close_span(timing)
        return (
            f"{opening} It has the most support of all six months outside the "
            f"span from {first} to {last}, where support stays close to its "
            "highest."
        )
    return (
        f"{opening} Of the stretches that lie at least six months away from "
        "it, this one has the highest average on our 0 to 10 scale."
    )


def second_section(facts: dict) -> dict:
    """Gives the section on the next strongest stretch (or another strong
    one), or None when no separate stretch is named.
    """
    main = facts["main"]
    second = facts["second"]
    if second is None:
        return None
    order = "after"
    use = (
        "If your strongest stretch stays quiet, or comes at a busy time, keep "
        "this one in mind. It can also be the time when something that began "
        "earlier becomes serious."
    )
    if second["offset"] < main["offset"]:
        order = "before"
        use = (
            "Because it comes first, it may bring early introductions. If "
            "nothing grows out of them, your strongest stretch is still ahead. "
            "What begins here can also become serious there."
        )
    known = []
    for item in main["dashas"]:
        known.append(item["lord"])
    return section(
        "second_window", capital(your_name(second)),
        [
            second_rank_text(facts, order),
            "In most months of this stretch we count "
            f"{SIGNALS_TEXT[second['signals']]}.",
            *paragraphs_from(dasha_sentences(second, known)),
            *paragraphs_from(transit_sentences(second, facts["lord"])),
            use,
        ],
        [signals_fact(second)],
        keep=[second["dates"]],
        found=[
            f"{capital(your_name(second))} comes {order} the strongest one "
            f"and lies {BAND_IN_A_LINE[second['band']]}.",
        ],
        when=signal_when(second),
        helps=[
            "Treat this stretch as a real chance, not a waiting room. "
            "Introductions made then deserve the same care.",
        ],
    )


def quiet_lead(facts: dict) -> str:
    """Says what the quietest named stretch is, truthfully: the lowest
    average of all six months, the lowest outside the windows named before,
    a stretch that still lies in the ordinary part of the reader's own
    range, or one that still averages above the supportive mark.
    """
    timing = timing_of(facts)
    quietest = facts["quietest"]
    stretch = quietest["stretch"]
    dates = quietest["dates"]
    average = number_text(quietest["average"])
    if quietest["role"] == "least" and is_supportive(quietest):
        text = (
            f"Even the stretch with the least support here, {dates}, "
            f"averages {average} of 10, above the 5.5 that our scale calls "
            "supportive."
        )
    elif quietest["role"] == "least":
        text = (
            f"Even the stretch with the least support here, {dates}, stays in "
            "the ordinary part of your own range."
        )
    elif is_lowest(timing, stretch):
        text = (
            f"On our 0 to 10 scale, the quietest six months of these seven "
            f"years are {dates}, with an average of {average}."
        )
    else:
        text = (
            f"Away from your stronger stretches, {dates} has the least "
            f"support, with an average of {average} of 10."
        )
    span = low_span(timing, stretch)
    # Six months that our scale calls supportive are not a "low level".
    if span is not None and not is_supportive(quietest):
        first, last = span
        text += (
            " Support stays at about this low level from "
            f"{timing.months[first].month} to {timing.months[last].month}."
        )
    return text


def is_lowest(timing, stretch) -> bool:
    """True if no six months in a row have fewer points than the stretch."""
    total = total_of(timing, stretch.first, stretch.length)
    for first in range(len(timing.months) - stretch.length + 1):
        if total_of(timing, first, stretch.length) < total - TINY:
            return False
    return True


def quiet_section(facts: dict) -> dict:
    """Gives the section on the quietest (or least supported) stretch, or
    None when the months are even and no such stretch is named.
    """
    quietest = facts["quietest"]
    if quietest is None:
        return None
    return section(
        "quiet", capital(your_name(quietest)),
        [
            quiet_lead(facts),
            "We judge six months as a whole. The signals of each month are "
            "listed below.",
            "Quiet months do not stop anyone from meeting a partner. If "
            "nothing moves in this time, there is no reason to worry or to "
            "lower your standards. You could use it for friends, work, travel "
            "and your own plans.",
            "If you are with someone already, a quiet period suits getting to "
            "know each other better more than fixing a date.",
        ],
        [signals_fact(quietest)],
        keep=[quietest["dates"]],
        when=[
            f"This stretch runs {quietest['dates']}"
            f"{age_part(facts, quietest['start'])}.",
        ],
        helps=[
            "Plan something for yourself in the quieter months, such as a "
            "course or a trip, so that they feel full and not empty.",
        ],
    )


def slow_planets_section(facts: dict) -> dict:
    """Gives the section on when Jupiter and Saturn touch marriage points."""
    signs = []
    for sign in facts["marriage_signs"]:
        signs.append(rashi_name(sign))
    place = f"In your chart they fall in {join_words(signs)}."
    if len(signs) == 1:
        place = f"In your chart all three fall in {signs[0]}."

    totals = facts["slow_planets"]["totals"]
    rows = []
    for planet, times in facts["slow_planets"]["times"].items():
        for dates in times:
            rows.append([planet, dates])
    when = []
    for planet, times in facts["slow_planets"]["times"].items():
        if len(times) == 1:
            when.append(
                f"{planet} touches a marriage point {dates_phrase(times[0])}."
            )
        elif times:
            when.append(
                f"{planet} touches a marriage point first "
                f"{dates_phrase(times[0])}, and {number_word(len(times) - 1)} "
                f"more {noun_for(len(times) - 1, 'time', 'times')} after that."
            )
    if not when:
        when.append(
            "Neither Jupiter nor Saturn touches a marriage point between "
            f"{facts['first_month']} and {facts['last_month']}."
        )
    return section(
        "slow_planets", "When Jupiter and Saturn help",
        [
            "Jupiter stays in one sign for about a year, and Saturn for about "
            "two and a half. Jupiter is read as the one who opens the door, "
            "Saturn as the one who makes a promise last.",
            "We look at three marriage points: your 7th house, the 7th house "
            f"from your Moon, and the sign of your 7th lord. {place} A planet "
            "touches a point when it passes through that sign or aspects it.",
            "Jupiter touches at least one of these points in "
            f"{totals['Jupiter']} of the next {HORIZON_MONTHS} months, and "
            f"Saturn in {totals['Saturn']}. The number of months in which both "
            f"do so is {facts['slow_planets']['together']}. The smaller this "
            "number is, the more these two planets help to narrow the search.",
            "The table shows these times. Not all of them are part of a "
            "window, because the dashas count there as well.",
        ],
        table={"head": ["Planet", "Dates"], "rows": rows},
        rewrite=False,
        found=[points_found(facts)],
        when=when,
    )


def points_found(facts: dict) -> str:
    """Says in which signs the three marriage points lie. When two share a
    sign, it says so, so that "three points" in "two signs" adds up:
    "Your three marriage points fall in two signs: Vrischika (Scorpio), your
    7th house; and Tula (Libra), both the 7th from your Moon and the sign of
    your 7th lord."
    """
    groups = facts["point_signs"]
    if len(groups) == 1:
        return (
            f"All three of your marriage points lie in "
            f"{rashi_name(groups[0][0])}."
        )
    if len(groups) == 3:
        return (
            "Your three marriage points lie in "
            f"{join_words([rashi_name(sign) for sign, _ in groups])}."
        )
    parts = []
    for sign, names in groups:
        what = names[0]
        if len(names) > 1:
            what = f"both {join_words(names)}"
        parts.append(f"{rashi_name(sign)}, {what}")
    return (
        "Your three marriage points fall in two signs: "
        f"{parts[0]}; and {parts[1]}."
    )


def closest_dashas(facts: dict) -> list[dict]:
    """Gives the antardashas with the most points. There can be several."""
    most = 0
    for row in facts["dashas"]:
        most = max(most, row["points"])
    closest = []
    for row in facts["dashas"]:
        if row["points"] == most:
            closest.append(row)
    return closest


def lords_of(rows: list[dict]) -> list[str]:
    """Takes antardashas. Gives their planets, each one only once."""
    lords = []
    for row in rows:
        if row["lords"][1] not in lords:
            lords.append(row["lords"][1])
    return lords


def points_cell(points: float) -> str:
    """Takes the points of a planet. Gives "7 (clear)" for the table."""
    if points >= CLEAR_LINK:
        return f"{points:g} (clear)"
    if points > 0:
        return f"{points:g} (slight)"
    return "0 (none)"


def own_range_text(points: dict[str, float]) -> str:
    """Takes the points of all nine planets. Says what is high and low here."""
    most = max(points.values())
    least = min(points.values())
    highest = []
    for planet in PLANET_NAMES:
        if points[planet] == most:
            highest.append(planet)
    text = (
        f"In your chart the nine planets have between {least:g} and {most:g} "
        "points."
    )
    if len(highest) == 1:
        return f"{text} {start_with_the(highest[0])} has the most."
    return f"{text} {capital(names_with_the(highest))} share the first place."


def closest_sentences(facts: dict) -> list[str]:
    """Says which antardasha of the table is closest to marriage."""
    closest = closest_dashas(facts)
    lords = lords_of(closest)
    points = closest[0]["points"]
    if points == 0:
        return ["Every antardasha in this table is neutral for marriage in "
                "your chart, so the mahadasha, Jupiter and Saturn set more of "
                "the timing."]
    if len(lords) == 1:
        sentences = [
            f"Among the antardasha planets in this table, {with_the(lords[0])} "
            f"has the closest link, with {points_word(points)}.",
            f"In its time you may feel {PERIOD_TONE[lords[0]]}.",
        ]
    else:
        sentences = [
            "Among the antardasha planets in this table, "
            f"{names_with_the(lords)} share the closest link, with "
            f"{points_word(points)} each.",
        ]
    if points < CLEAR_LINK:
        sentences.append(
            "Even this is only a slight link, so the other signals matter more "
            "for the timing."
        )
    sentences.append(
        "The strongest stretch does not always lie in the closest "
        "antardasha, because the mahadasha, Jupiter and Saturn count too."
    )
    return sentences


def years_section(facts: dict) -> dict:
    """Gives the section with every antardasha of the searched years."""
    if not facts["dashas"]:
        return section(
            "years", "Seven years, period by period",
            ["The dasha table covers about 120 years from birth, so no dasha "
             "runs in these years. The windows above rest on Jupiter and "
             "Saturn alone."],
            rewrite=False,
            found=["Your 120-year dasha cycle is complete."],
        )
    rows = []
    for row in facts["dashas"]:
        maha, antar = row["lords"]
        rows.append([
            f"{maha} / {antar}", row["dates"],
            f"You may feel {PERIOD_TONE[antar]}", points_cell(row["points"]),
        ])
    clear = []
    for row in facts["dashas"]:
        if row["points"] >= CLEAR_LINK:
            clear.append(row)
    verb = "have"
    if len(clear) == 1:
        verb = "has"
    found = (
        f"{capital(number_word(len(clear)))} of the "
        f"{number_word(len(rows))} antardashas in these years {verb} a clear "
        "link to marriage."
    )
    if not clear:
        found = (
            f"Of the {number_word(len(rows))} antardashas in these years, not "
            "one has a clear link to marriage, so Jupiter and Saturn set more "
            "of the timing."
        )
    if len(rows) == 1:
        found = "One antardasha runs through all of these years."
    return section(
        "years", "Seven years, period by period",
        [
            "The table shows each antardasha that runs between "
            f"{facts['first_month']} and {facts['last_month']}, with its full "
            "dates. When one ends and the next begins in the same month, both "
            "name that month.",
            "The points say how closely the planet of the antardasha is linked "
            f"with marriage in your chart. {CLEAR_LINK} points or more are a "
            "clear link, which counts as a signal. Fewer are a slight link. "
            f"{own_range_text(facts['points'])}",
            *paragraphs_from(closest_sentences(facts)),
            "The drawing below puts all four signals of every month side by "
            "side, so you can see where they gather.",
        ],
        table={"head": ["Mahadasha / antardasha", "Dates", "Tone", "Points"],
               "rows": rows},
        rewrite=False,
        found=[found],
    )


def first_time(facts: dict) -> dict:
    """Gives the time before which a reader gets ready: "start" is the month
    in which support first comes close to its highest (sooner_month), or the
    first month of the strongest stretch. "offset" counts the months before
    it, and "sooner" says that it is an earlier time than that stretch.

    The answer says that such an earlier time need not be waited through.
    So the section on the time before must not count it as waiting: it told
    a reader to get ready all through a stretch that the first page had
    named as one of the times to look.
    """
    main = facts["main"]
    month = sooner_month(timing_of(facts))
    if month is None:
        return {
            "start": main["start"], "offset": main["offset"], "sooner": False,
        }
    first = facts["months"][0]["month"]
    return {"start": month, "offset": month - first, "sooner": True}


# From this many antardashas on, a section names them in a table. The same
# sentence five times in a row reads like a form letter.
TABLE_FROM = 3


def prepare_periods(facts: dict) -> list[dict]:
    """Gives the antardashas that run before the first time to look
    (first_time), in date order. Each has "lord", "first" and "last".
    "began" is True for one that begins within the months of this report,
    and "goes_on" for one that does not end with the time before.
    """
    first = facts["months"][0]["month"]
    before = first_time(facts)["start"] + (-1)
    periods = []
    for row in facts["dashas"]:
        if row["first"] - before > 0 or row["last"] - first < 0:
            continue
        goes_on = row["last"] - before > 0
        # One that begins in the last month before the window belongs to the
        # window itself, if another one was named before it.
        if periods and row["first"] - before == 0 and goes_on:
            continue
        periods.append({
            "lord": row["lords"][1], "first": row["first"],
            "last": row["last"], "began": row["first"] - first > 0,
            "goes_on": goes_on,
        })
    return periods


def prepare_sentence(period: dict, again: str) -> str:
    """Takes one antardasha of the time before and the words for the time
    after it. Gives the sentences on when it runs and what it suits."""
    lord = period["lord"]
    when = f"Until {period['last']}, the {lord} antardasha runs"
    if period["goes_on"]:
        # It does not end with the time before the stretch.
        when = f"The {lord} antardasha runs all this time"
        if period["began"]:
            when = f"From {period['first']}, the {lord} antardasha runs"
        when += f" and goes on into {again}"
    return f"{when}. It suits {PREPARE_BY_PLANET[lord]}."


def prepare_row(period: dict) -> list[str]:
    """Takes one antardasha of the time before. Gives its row of the table:
    planet, dates and what it suits."""
    runs = f"Until {period['last']}"
    if period["began"]:
        runs = dates_text(period["first"], period["last"])
    if period["goes_on"]:
        # It does not end with the time before the stretch.
        runs = "All these months and beyond"
        if period["began"]:
            runs = f"From {period['first']}, and beyond these months"
    return [
        period["lord"], runs, capital(PREPARE_BY_PLANET[period["lord"]]),
    ]


def prepare_table(facts: dict) -> dict | None:
    """Gives the table of the antardashas before the first time to look, or
    None if they are so few that sentences read better (TABLE_FROM)."""
    periods = prepare_periods(facts)
    if len(periods) < TABLE_FROM:
        return None
    rows = [prepare_row(period) for period in periods]
    return {"head": ["Antardasha", "Runs", "It suits"], "rows": rows}


def prepare_paragraphs(facts: dict) -> list[str]:
    """Says which antardashas run before the first time to look (first_time),
    and what they suit. Three or more are named in the table instead
    (prepare_table).
    """
    opens = first_time(facts)
    start = opens["start"]
    first = facts["months"][0]["month"]
    lead = f"Your strongest stretch opens in {start}"
    again = "your strongest stretch"
    if opens["sooner"]:
        lead = f"Support first comes close to its highest in {start}"
        again = "that time"
    if opens["offset"] == 0:
        if opens["sooner"]:
            return [
                f"Support comes close to its highest at once, in {start}, so "
                "there is little time to wait. The ideas below fit that time "
                "itself."
            ]
        return [
            f"Your strongest stretch begins at once, in {start}, so "
            "there is little time to wait. The ideas below fit the stretch "
            "itself."
        ]
    sentences = [
        f"{lead}. The months from {first} to {start + (-1)} are a time to "
        "get ready, and to meet people too.",
    ]
    periods = prepare_periods(facts)
    if len(periods) >= TABLE_FROM:
        sentences.append(
            f"{capital(number_word(len(periods)))} antardashas run in these "
            "months. The table below names each of them and what it suits."
        )
        return [" ".join(sentences)]
    for period in periods:
        sentences.append(prepare_sentence(period, again))
    return paragraphs_from(sentences)


def prepare_section(facts: dict) -> dict:
    """Gives the section on how to use the time before the first time to
    look: the strongest stretch, or an earlier time that comes close to it
    (first_time).
    """
    opens = first_time(facts)
    start = opens["start"]
    first = facts["months"][0]["month"]
    goal = "the first month of your strongest stretch"
    if opens["sooner"]:
        goal = f"{start}, when support first comes close to its highest"
    when = [f"Getting ready: {first} to {start + (-1)}."]
    found = f"{opens['offset']} months lie between {first} and {goal}."
    if opens["offset"] == 0:
        when = [f"The strongest stretch opens in {start}."]
        found = (
            "Your strongest stretch opens in the first month of this report."
        )
        if opens["sooner"]:
            when = [f"Support comes close to its highest from {start}."]
            found = (
                "Support comes close to its highest in the first month of "
                "this report."
            )
    elif opens["offset"] == 1:
        found = f"One month, {first}, lies before {goal}."
    return section("until_then", "How to use the time before", [
        *prepare_paragraphs(facts),
        "You could say yes to a few more invitations, and tell people you "
        "trust that you would like to meet someone. It also helps to know what "
        "matters most to you in a partner, and what you could live without.",
        "You could keep a little room in your week, because it is hard to "
        "meet anyone without a free evening. Places where you can talk suit "
        "a first meeting well.",
        "Take your time getting to know a person before deciding. A good "
        "period opens a door. Walking through it is still your own choice.",
    ], found=[found], when=when, helps=[
        "Write down three things a partner has to share with you and three "
        "you can do without.",
    ], keep=[str(start)], table=prepare_table(facts))


# --- The 7th house, its lord, Venus and Jupiter ----------------------------

def trait_sentences(planets: list[str]) -> list[str]:
    """Takes planets. Gives sentences on the partner, with up to three each."""
    sentences = []
    for start in range(0, len(planets), 3):
        parts = []
        for name in planets[start:start + 3]:
            verb = "to"
            if not parts:
                verb = "points to"
            parts.append(
                f"{with_the(name)} {verb} someone who {PARTNER_BY_PLANET[name]}"
            )
        sentence = parts[0]
        if len(parts) == 2:
            sentence = f"{parts[0]}, and {parts[1]}"
        elif len(parts) == 3:
            sentence = f"{parts[0]}, {parts[1]}, and {parts[2]}"
        sentences.append(capital(f"{sentence}."))
    return sentences


def planet_points_text(facts: dict, planets: list[str]) -> str:
    """Takes planets. Gives "Mars (1 point) and Venus (5 points)"."""
    texts = []
    for planet in planets:
        texts.append(f"{planet} ({points_word(facts['points'][planet])})")
    return join_words(texts)


def seventh_section(facts: dict) -> dict:
    """Gives the section on the 7th house itself."""
    sign = facts["seventh_sign"]
    seventh = facts["seventh"]
    lord = facts["lord"]
    inside = facts["inside"]
    aspecting = facts["aspecting"]
    paragraphs = [
        f"Your 7th house is {rashi_name(sign)}, a {seventh['kind']} sign. In a "
        f"modern reading of the three kinds of sign, "
        f"{SIGN_KIND_WORDS[seventh['kind']]}.",
    ]
    if inside:
        verb = "sits" if len(inside) == 1 else "sit"
        paragraphs.append(
            f"{capital(names_with_the(inside))} {verb} in this house. A planet "
            "in the 7th house is the first voice of the house, so it colours "
            "both the meeting and the person. The next chapter tells what "
            "each one suggests about a partner."
        )
    else:
        paragraphs.append(
            "No planet sits in this house, which is common. Its sign and its "
            f"lord, {with_the(lord)}, then speak for it."
        )
    if aspecting:
        verb = "aspects" if len(aspecting) == 1 else "aspect"
        paragraphs.append(
            f"{capital(names_with_the(aspecting))} {verb} your 7th house from "
            "elsewhere. An aspect is a planet's gaze on a house: it adds a "
            "lighter touch of its own nature."
        )
    moon_sign = seventh["moon_seventh"]
    moon_text = (
        f"Counted from your Moon, the 7th house is {rashi_name(moon_sign)}, "
        f"ruled by {with_the(seventh['moon_seventh_lord'])}. The tradition "
        "reads marriage from the Moon as well, because the Moon shows the "
        "heart."
    )
    if moon_sign == sign:
        moon_text = (
            "Your Moon sits in your lagna, so counted from the Moon the 7th "
            "house is the same sign. The tradition reads this as one clear "
            "voice for marriage."
        )
    paragraphs.append(moon_text)
    if seventh["lagna_link"]:
        paragraphs.append(
            f"{seventh['lagna_link']}. The lords of the 1st and the 7th house "
            "stand for you and for a partner, so a link between them is read "
            "as a natural bridge between the two."
        )
    else:
        paragraphs.append(
            f"Your lagna lord, {with_the(seventh['lagna_lord'])}, and your 7th "
            f"lord, {with_the(lord)}, have no direct link. That is common. It "
            "suggests that the bridge between you and a partner is built "
            "through time spent together more than by nature."
        )
    proof = [f"7th house: {SIGNS[sign]}, ruled by {with_the(lord)}"]
    if inside:
        proof.append(
            f"In the 7th house, with marriage points: "
            f"{planet_points_text(facts, inside)}"
        )
    if aspecting:
        proof.append(f"Aspecting the 7th house: {join_words(aspecting)}")
    proof.append(
        f"7th from the Moon: {SIGNS[moon_sign]}, ruled by "
        f"{with_the(seventh['moon_seventh_lord'])}"
    )
    element = SETTING_BY_ELEMENT[seventh["element"]][0]
    found = (
        f"Your 7th house is a {seventh['kind']} {element} sign, ruled by "
        f"{with_the(lord)}."
    )
    when = []
    for row in facts["dashas"]:
        if row["lords"][1] in inside and len(when) < 2:
            when.append(
                f"The antardasha of {with_the(row['lords'][1])}, a planet in "
                f"your 7th house, runs from {row['dates']}."
            )
    return section(
        "seventh", "Your 7th house", paragraphs, proof, rewrite=False,
        found=[found], when=when,
        helps=[
            "Read the 7th house as a description of a meeting of equals, "
            "not as a list of demands.",
        ],
    )


def lord_section(facts: dict) -> dict:
    """Gives the section on the lord of the 7th house."""
    lord = facts["lord"]
    house = facts["lord_house"]
    sign = facts["lord_sign"]
    planet = facts["book"]["all_planets"][lord]
    paragraphs = [
        "The lord of the 7th house carries the matters of marriage to the "
        f"house where it sits. Yours, {with_the(lord)}, sits in your "
        f"{ordinal(house)} house, the house of {LIFE_AREAS[house]}, so "
        "marriage matters tend to be tied up with that side of life.",
        f"{start_with_the(lord)} stands in {rashi_name(sign)}, "
        f"{LORD_DIGNITY_WORDS[planet['dignity']]}.",
        "The strength table of the free kundli shows how firmly a planet "
        f"stands. {STRONG_FROM} points or more count as strong, and less than "
        f"{points_word(MEDIUM_FROM)} counts as weak. Anything between is "
        f"medium. {start_with_the(lord)} {LORD_TEXT[facts['lord_level']]}",
    ]
    d9_sign = sign_name(planet["d9_sign"])
    if planet["same_sign_in_d9"]:
        paragraphs.append(
            f"In D9, {with_the(lord)} keeps the same sign. Such a planet is "
            "called vargottama, and its promise for marriage is read as "
            "steady."
        )
    else:
        paragraphs.append(
            f"In D9, the chart of marriage, {with_the(lord)} stands in "
            f"{d9_sign}, {LORD_D9_WORDS[planet['d9_dignity']]}."
        )
    if planet["retrograde"]:
        paragraphs.append(
            f"{start_with_the(lord)} was retrograde at your birth. Such a "
            "planet is read as working inward first, so a decision about "
            "marriage may get a second look before it is made."
        )
    if planet["combust"]:
        paragraphs.append(
            f"{start_with_the(lord)} stood close to the Sun at your birth. "
            "Its matters may then need plain words before others notice "
            "them."
        )
    links = best_reasons(marriage_links_from(facts), lord, 2)
    proof = [
        facts["lord_text"],
        f"{lord} in {SIGNS[sign]}: {DIGNITY_NAMES[planet['dignity']]}",
        f"{lord} in D9: {planet['d9_sign']}",
        f"{lord} has {points_word(facts['points'][lord])} for marriage: it "
        f"{links}",
    ]
    when = []
    for row in facts["dashas"]:
        if row["lords"][1] == lord:
            when.append(
                f"Antardasha of your 7th lord, {with_the(lord)}: "
                f"{row['dates']}."
            )
    if not when:
        when.append(
            f"No antardasha of {with_the(lord)} begins between "
            f"{facts['first_month']} and {facts['last_month']}."
        )
    return section(
        "lord", f"The lord of your 7th house: {lord}", paragraphs, proof,
        rewrite=False,
        found=[
            f"Your 7th lord, {with_the(lord)}, sits in "
            f"{sign_name(SIGNS[sign])} in your {ordinal(house)} house.",
        ],
        when=when,
        helps=[LORD_HOUSE_TIPS[house]],
    )


def marriage_links_from(facts: dict) -> dict[str, list[Link]]:
    """Takes the facts. Gives the marriage links in the form of spouse_timing.

    book_facts keeps them without the planet's name at the start, so it is
    put back here.
    """
    links = {}
    for planet, planet_links in facts["book"]["links"].items():
        links[planet] = []
        for link in planet_links:
            links[planet].append(Link(link.points, f"{planet} {link.text}"))
    return links


def your_side_section(facts: dict) -> dict:
    """Gives the section on Venus: what the reader brings."""
    house = facts["venus_house"]
    level = facts["venus_level"]
    closeness, idea = CLOSENESS_BY_HOUSE[house]
    heading = "What you bring to a relationship"
    venus = facts["book"]["all_planets"]["Venus"]
    d9_line = (
        f"In D9, Venus moves to {sign_name(venus['d9_sign'])}, so "
        f"{VENUS_D9_WORDS[venus['d9_dignity']]}."
    )
    if venus["same_sign_in_d9"]:
        d9_line = (
            "In D9, Venus keeps the same sign, a quiet strength that tends to "
            "keep your way of loving steady over the years."
        )
    when = []
    for row in facts["dashas"]:
        if row["lords"][1] == "Venus":
            when.append(f"Antardasha of Venus: {row['dates']}.")
    if not when:
        when.append(
            "No antardasha of Venus runs between "
            f"{facts['first_month']} and {facts['last_month']}."
        )
    found = [
        f"Venus sits in your {ordinal(house)} house, in "
        f"{sign_name(SIGNS[facts['venus_sign']])}.",
    ]
    if facts["lord"] == "Venus":
        # Its place and its strength were told in the sections before this one.
        return section(
            "your_side", heading,
            [
                "Venus is the planet of love and marriage in every chart. In "
                "yours it is the lord of the 7th house as well, so one planet "
                "speaks for your partner and for you. For your own side, its "
                f"{level} place in the strength table suggests that "
                f"{VENUS_TEXT[level]}",
                f"The {ordinal(house)} house, where it sits, gave a hint on "
                "how you may meet. It also says something about you: "
                f"{closeness}. {idea}",
                d9_line,
            ],
            found=found, when=when,
        )
    return section(
        "your_side", heading,
        [
            "Venus is the planet of love and marriage in every chart. Yours is "
            f"in {rashi_name(facts['venus_sign'])}, in your {ordinal(house)} "
            f"house. It is {level} in the strength table, so "
            f"{VENUS_TEXT[level]}",
            f"The {ordinal(house)} house stands for {LIFE_AREAS[house]}. With "
            f"Venus there, {closeness}. {idea}",
            d9_line,
        ],
        [facts["venus_text"]],
        found=found, when=when,
    )


def jupiter_spans(facts: dict) -> list[tuple]:
    """Gives Jupiter's times on a marriage point as (first, last, window).

    window is the named stretch that the time overlaps, or None. Those that
    overlap the strongest stretch come first, then those of the next
    strongest one, then the others in date order, so that the chapter names
    the passage behind the dates of the answer.
    """
    order = {"main": 0, "second": 1}
    found = []
    for first, last in facts["slow_planets"]["spans"]["Jupiter"]:
        touched = None
        for window in facts["windows"]:
            if window["key"] not in order:
                continue
            if first - window["end"] > 0 or window["start"] - last > 0:
                continue
            if touched is None or order[window["key"]] < order[touched["key"]]:
                touched = window
        found.append((first, last, touched))
    found.sort(key=jupiter_span_rank)
    return found


def jupiter_span_rank(item: tuple) -> tuple[int, int]:
    """Takes (first, last, window). Gives its place in the Jupiter list: the
    strongest stretch first, then the next one, then by date.
    """
    first, _, window = item
    rank = 2
    if window is not None:
        rank = {"main": 0, "second": 1}[window["key"]]
    return rank, first.year * 12 + first.month


def jupiter_section(facts: dict) -> dict:
    """Gives the section on Jupiter, the planet that blesses marriage."""
    house = facts["jupiter_house"]
    sign = facts["jupiter_sign"]
    level = facts["jupiter_level"]
    aspects = facts["jupiter_aspects"]
    paragraphs = [
        "In the tradition, Jupiter is the planet whose blessing a marriage "
        f"asks for. Yours sits in your {ordinal(house)} house, in "
        f"{rashi_name(sign)}. In a modern reading of that house, "
        f"{JUPITER_BY_HOUSE[house]}.",
    ]
    targets = []
    if aspects["house"]:
        targets.append("your 7th house")
    if aspects["lord"] and facts["lord"] != "Jupiter":
        targets.append(f"the sign of your 7th lord, {with_the(facts['lord'])}")
    if house == 7:
        paragraphs.append(
            "From the 7th house itself it looks across at your lagna, so its "
            "goodwill reaches you and a partner alike."
        )
    elif targets:
        paragraphs.append(
            f"At birth, Jupiter aspects {join_words(targets)}. The tradition "
            "counts the gaze of Jupiter as a protecting one for the matters "
            "it falls on."
        )
    elif facts["lord"] == "Jupiter":
        paragraphs.append(
            "At birth, Jupiter does not aspect your 7th house. As its lord, "
            "it still speaks for that house from wherever it sits, and its "
            "dashas and its passage through the sky add the rest."
        )
    else:
        paragraphs.append(
            "At birth, Jupiter does not aspect your 7th house or the sign of "
            "its lord. Its help then comes mainly through its dashas and its "
            "passage through the sky."
        )
    level_words = {
        "strong": "It is strong in the strength table, so its blessing tends "
                  "to be felt clearly.",
        "medium": "It is medium in the strength table, so its help tends to "
                  "match the effort you make.",
        "weak": "It is weak in the strength table. Its blessing then tends to "
                "come through other people, such as elders or friends.",
    }
    paragraphs.append(level_words[level])
    when = []
    for first, last, window in jupiter_spans(facts)[:3]:
        line = (
            "Jupiter is on one of your marriage points "
            f"{dates_phrase(dates_text(first, last))}"
        )
        if window is not None:
            line += f", in {your_name(window)}"
        when.append(f"{line}.")
    if not when:
        when.append(
            "Jupiter touches none of your marriage points between "
            f"{facts['first_month']} and {facts['last_month']}."
        )
    links = best_reasons(marriage_links_from(facts), "Jupiter", 2)
    return section(
        "jupiter", "Jupiter, the planet that blesses marriage", paragraphs,
        [
            facts["jupiter_text"],
            f"Jupiter has {points_word(facts['points']['Jupiter'])} for "
            f"marriage: it {links}",
        ],
        rewrite=False,
        found=[
            f"Jupiter sits in your {ordinal(house)} house, in "
            f"{sign_name(SIGNS[sign])}.",
        ],
        when=when,
        helps=[
            "Talk with an elder or a teacher you trust before a big step. "
            "That is the kind of help Jupiter stands for.",
        ],
    )


def navamsa_section(facts: dict) -> dict:
    """Gives the second look at marriage, from the D9 chart."""
    navamsa = facts["navamsa"]
    sign = navamsa["sign"]
    if sign in (facts["seventh_sign"], facts["lord_sign"]):
        compare = (
            "This sign already described your partner in the birth chart. The "
            "two charts agree here, so you can give that part of the "
            "description more weight."
        )
    else:
        compare = (
            f"This adds a side that is {PARTNER_BY_SIGN[sign]}. The birth "
            "chart shows what you may notice first. The D9 chart is read for "
            "what grows with time, so this side may become clearer when the "
            "two of you know each other well."
        )

    # A planet that the sections before this one described is only named.
    known = []
    new = []
    for name in navamsa["inside"]:
        if name in facts["inside"] or name in facts["aspecting"]:
            known.append(name)
        else:
            new.append(name)
    sentences = ["No planet sits in that house, so its sign speaks alone."]
    if navamsa["inside"]:
        sentences = [f"That house holds {names_with_the(navamsa['inside'])}."]
        sentences.extend(trait_sentences(new))
    if known:
        sentences.append(
            f"What you read about {names_with_the(known)} in the birth chart "
            "counts here as well."
        )
    lord = navamsa["lord"]
    lord_house = navamsa["lord_house"]
    lord_text = (
        f"The lord of the D9 7th house is {with_the(lord)}. It sits in the "
        f"{ordinal(lord_house)} house of D9, so the bond may grow through "
        f"{D9_LORD_WORDS[lord_house]}."
    )
    lagna = navamsa["lagna"]
    lagna_text = (
        f"The lagna of your D9 chart is {rashi_name(lagna)}. Its lord, "
        f"{with_the(navamsa['lagna_lord'])}, sits in the "
        f"{ordinal(navamsa['lagna_lord_house'])} house of D9, so in a close "
        f"bond your own energy tends to go to "
        f"{D9_LORD_WORDS[navamsa['lagna_lord_house']]}."
    )
    return section(
        "navamsa", "A second look: the D9 chart",
        [
            "The Parashari tradition also looks at the D9 or Navamsa chart for "
            "marriage. It divides each sign into nine parts. The 7th house of "
            f"your D9 chart is in {rashi_name(sign)}.",
            compare,
            *paragraphs_from(sentences),
            lord_text,
            lagna_text,
            "The D9 chart changes about every 13 minutes, so this part needs "
            "an exact birth time.",
        ],
        [
            f"7th house in D9: {SIGNS[sign]}, ruled by {with_the(lord)}",
            f"{start_with_the(lord)} in the {ordinal(lord_house)} house of D9",
            f"Lagna of D9: {SIGNS[lagna]}, ruled by "
            f"{with_the(navamsa['lagna_lord'])}",
        ],
        rewrite=False,
        found=[
            f"Your D9 chart has {sign_name(SIGNS[sign])} on its 7th house and "
            f"{sign_name(SIGNS[lagna])} rising.",
        ],
        helps=[
            "Give a new bond time. D9 describes what tends to show after the "
            "first months, not on the first day.",
        ],
    )


# --- The person, the meeting and the years after ---------------------------

def partner_ranking(facts: dict) -> list[dict]:
    """Ranks the sides of the partner sketch: "most", "also" and "lighter".

    The sign on the 7th house and the sign of the 7th lord are the first two.
    The one that the D9 chart repeats on its 7th house comes first (the same
    agreement test as in the D9 section); without agreement the 7th sign
    leads. The planets in the 7th house, then those aspecting it, give the
    lighter touch. Each is {"rank", "words", "source"}.
    """
    sign = facts["seventh_sign"]
    lord_sign = facts["lord_sign"]
    d9_sign = facts["navamsa"]["sign"]
    first = ("your 7th sign", sign)
    second = ("the sign of your 7th lord", lord_sign)
    if d9_sign == lord_sign and d9_sign != sign:
        first, second = second, first
    ranked = [{
        "rank": "most", "words": PARTNER_BY_SIGN[first[1]],
        "source": first[0], "d9": d9_sign == first[1],
    }]
    if lord_sign != sign:
        ranked.append({
            "rank": "also", "words": PARTNER_BY_SIGN[second[1]],
            "source": second[0], "d9": False,
        })
    planets = list(facts["inside"])
    for name in facts["aspecting"]:
        if name not in planets:
            planets.append(name)
    for name in planets[:2]:
        ranked.append({
            "rank": "lighter", "words": f"someone who {PARTNER_BY_PLANET[name]}",
            "source": with_the(name), "d9": False,
        })
    return ranked


def partner_summary(facts: dict) -> list[str]:
    """Gives the ranked sketch in a few sentences: "Most of all: ... Also
    likely: ... A lighter touch: ...".
    """
    ranked = partner_ranking(facts)
    most = ranked[0]
    sentences = [f"Most of all: {most['words']} ({most['source']})."]
    for item in ranked[1:]:
        if item["rank"] == "also":
            sentences.append(
                f"Also likely: {item['words']} ({item['source']})."
            )
    lighter = []
    for item in ranked:
        if item["rank"] == "lighter":
            lighter.append(f"{item['words']} ({item['source']})")
    if lighter:
        sentences.append(f"A lighter touch: {' or '.join(lighter)}.")
    if most["d9"]:
        sentences.append(
            "The D9 chart repeats this sign on its 7th house, which is why it "
            "comes first."
        )
    return sentences


def partner_section(facts: dict) -> dict:
    """Gives the section on the type of partner, ranked first and then
    explained planet by planet.
    """
    sign = facts["seventh_sign"]
    lord = facts["lord"]
    lord_sign = facts["lord_sign"]
    inside = facts["inside"]
    aspecting = facts["aspecting"]
    paragraphs = [
        *paragraphs_from(partner_summary(facts)),
        f"The sign on your 7th house is {rashi_name(sign)}. It is the first "
        "place the tradition looks for the nature of a partner.",
    ]
    if inside:
        opening = "Each planet in your 7th house adds its own colour."
        paragraphs.extend(paragraphs_from([opening, *trait_sentences(inside)]))
    else:
        paragraphs.append(
            "No planet sits in your 7th house, so the sign and its lord give "
            "most of the picture."
        )
    if aspecting:
        opening = (
            "Each planet that aspects the 7th house from elsewhere adds a "
            "lighter touch."
        )
        paragraphs.extend(
            paragraphs_from([opening, *trait_sentences(aspecting)])
        )
    if len(inside) + len(aspecting) > 2:
        paragraphs.append(
            "These planets can pull in different directions. That is why the "
            "sketch above is ranked: the signs speak first, the planets add "
            "lighter touches."
        )

    if lord_sign == sign:
        lord_line = (
            f"The 7th lord, {with_the(lord)}, is in this same sign, which "
            "makes the picture clearer."
        )
    else:
        lord_line = (
            f"The 7th lord, {with_the(lord)}, is in {rashi_name(lord_sign)}. "
            "That sign is the other voice for the nature of a partner."
        )
    paragraphs.append(lord_line)
    paragraphs.append(
        "What tends to work well with such a person: "
        f"{GET_ALONG_BY_SIGN[sign]}. Read all this as a sketch, not a "
        "checklist. A kind person who does not fit the sketch can still be a "
        "good match."
    )
    paragraphs.append(
        "The chart describes a nature, never looks, background or income, "
        "and it does not say anything about gender."
    )
    facts_list = [f"7th house: {SIGNS[sign]}, ruled by {with_the(lord)}"]
    if inside:
        facts_list.append(f"In the 7th house: {join_words(inside)}")
    if aspecting:
        facts_list.append(f"Aspecting the 7th house: {join_words(aspecting)}")
    return section(
        "partner", "What your partner may be like", paragraphs, facts_list,
        found=[
            f"In your 7th house: {join_words(inside) or 'no planet'}. "
            f"Aspecting it: {join_words(aspecting) or 'no planet'}.",
        ],
        helps=[
            "Ask a friend who knows you well what kind of person brings out "
            "your best side.",
        ],
    )


def meeting_section(facts: dict) -> dict:
    """Gives the section on how and where the two may meet."""
    house = facts["lord_house"]
    lord = facts["lord"]
    element, setting = SETTING_BY_ELEMENT[facts["seventh"]["element"]]
    article = "a"
    if element in ("earth", "air"):
        article = "an"
    main = facts["main"]
    return section(
        "meeting", "How and where you may meet",
        [
            f"The lord of your 7th house, {with_the(lord)}, sits in your "
            f"{ordinal(house)} house. That house stands for "
            f"{LIFE_AREAS[house]}. In questions of marriage it suggests that "
            f"you may meet {MEETING_BY_HOUSE[house]}.",
            f"One step that fits this: {MEETING_STEPS[house]}. The chart only "
            "shows a tendency here. Many couples meet in a way nobody "
            "expected, so every other way stays open too.",
            f"The sign on your 7th house is {article} {element} sign. In a "
            "modern "
            "reading of the four elements, a first meeting may feel easiest "
            f"in {setting}.",
        ],
        [f"{lord} is in {SIGNS[facts['lord_sign']]}, in the "
         f"{ordinal(house)} house"],
        found=[
            f"Your 7th lord sits in your {ordinal(house)} house, and your 7th "
            f"house is {article} {element} sign.",
        ],
        when=[
            f"Such places count most in your strongest stretch, "
            f"{main['dates']}.",
        ],
        helps=[capital(f"{MEETING_STEPS[house]}.")],
    )


# The short word of a table for each link of a planet with marriage.
LINK_WORDS = {
    "a clear link to marriage": "Clear",
    "only a slight link to marriage": "Slight",
    "a neutral role for marriage": "Neutral",
}


def growth_dates(period: dict) -> str:
    """Takes an antardasha of the first years. Gives its dates in words."""
    if period["first"] == period["last"]:
        return f"in {period['first']}"
    return f"from {dates_text(period['first'], period['last'])}"


def growth_paragraphs(periods: list[dict]) -> list[str]:
    """Gives one paragraph for each antardasha of the first years: when it
    runs, what it tends to bring and how its planet is linked with marriage.
    """
    paragraphs = []
    told = []
    for period in periods:
        lord = period["lord"]
        dates = growth_dates(period)
        if lord in told:
            paragraphs.append(
                f"The {lord} antardasha comes back {dates}, with the same "
                "theme as before."
            )
            continue
        told.append(lord)
        paragraphs.append(
            f"{capital(dates)}, the {lord} antardasha runs within the "
            f"{period['maha']} mahadasha. In the first years together it "
            f"tends to bring {GROWTH_BY_PLANET[lord]}. "
            f"{start_with_the(lord)} has {link_level(period['points'])} in "
            "your chart."
        )
    return paragraphs


def growth_table(periods: list[dict]) -> dict | None:
    """Gives the antardashas of the first years as a table, or None if they
    are so few that sentences read better (TABLE_FROM)."""
    if len(periods) < TABLE_FROM:
        return None
    rows = []
    told = []
    for period in periods:
        lord = period["lord"]
        brings = "The same theme as before"
        if lord not in told:
            told.append(lord)
            brings = capital(GROWTH_BY_PLANET[lord])
        dates = str(period["first"])
        if period["first"] != period["last"]:
            dates = dates_text(period["first"], period["last"])
        rows.append([
            f"{period['maha']} / {lord}", dates, brings,
            LINK_WORDS[link_level(period["points"])],
        ])
    return {
        "head": [
            "Mahadasha / antardasha", "Dates", "It tends to bring",
            "Link with marriage",
        ],
        "rows": rows,
    }


def growth_section(facts: dict) -> dict:
    """Gives the section on how a partnership may grow in its first years."""
    growth = facts["growth"]
    paragraphs = [
        "What if a bond begins in the first month of your strongest stretch? "
        f"This section follows the 36 months from {growth['first']} to "
        f"{growth['last']} and reads them as the seasons a young "
        "partnership may pass through. It is a sketch, not a forecast of a "
        "marriage.",
    ]
    table = growth_table(growth["periods"])
    if table is None:
        paragraphs.extend(growth_paragraphs(growth["periods"]))
    else:
        paragraphs.append(
            "The table below names each antardasha of these months and what "
            "it tends to bring in the first years together. \"Link with "
            "marriage\" says how closely its planet is linked with marriage in "
            "your chart: a clear link counts as a signal."
        )
    if not growth["periods"]:
        paragraphs.append(
            "Your 120-year dasha cycle is complete by then, so only Jupiter "
            "and Saturn are read here."
        )
    when = []
    touches = growth["touches"]
    for planet in ("Jupiter", "Saturn"):
        spans = touches[planet]["spans"]
        if spans:
            when.append(
                f"{planet} touches a marriage point "
                f"{spans_text(spans[:3])}."
            )
    sky = (
        f"Jupiter touches one of your marriage points in "
        f"{touches['Jupiter']['count']} of these 36 months, and Saturn in "
        f"{touches['Saturn']['count']}. Jupiter's months tend to bring "
        "goodwill and good news, Saturn's months duties and decisions that "
        "last."
    )
    paragraphs.append(sky)
    proof = []
    for period in growth["periods"]:
        # The table already gives these dates.
        if table is not None:
            break
        proof.append(
            f"{period['maha']} mahadasha, {period['lord']} antardasha: "
            f"{dates_text(period['first'], period['last'])}"
        )
    count = len(growth["periods"])
    many = f"{number_word(count)} antardashas follow each other"
    if count == 0:
        many = "no antardasha runs, because the 120-year cycle is complete"
    if count == 1:
        many = "one antardasha runs"
    found = (
        f"From {growth['first']} to {growth['last']}, {many}."
    )
    if count == 1:
        found = (
            f"From {growth['first']} to {growth['last']}, one antardasha runs "
            "all the time."
        )
    elif count == 0:
        found = (
            f"From {growth['first']} to {growth['last']}, no antardasha runs: "
            "your 120-year dasha cycle is complete."
        )
    return section(
        "growth", "How a partnership may grow in its first years", paragraphs,
        proof, table=table, rewrite=False,
        found=[found],
        when=when,
        helps=[
            "Plan the big shared decisions, such as a move, for the months "
            "when Jupiter touches a marriage point.",
        ],
    )


# --- Fits best with --------------------------------------------------------

EXACT_CONSENT = (
    "Never pressure or reject a person only because of a score or a dosha. "
    "Marriage needs the free consent of both adults."
)


def padas_text(padas: tuple[int, ...]) -> str:
    """Takes (1, 2, 3, 4) or (3,). Gives "1-4" or "3"."""
    if len(padas) == 1:
        return str(padas[0])
    return f"{padas[0]}-{padas[-1]}"


def part_name(row: dict) -> str:
    """Takes a row of the fits. Gives "Rohini, Taurus" for a whole star.

    A star that lies in two signs names its padas: "Krittika, padas 2-4,
    Taurus".
    """
    place = row["place"]
    sign = sign_name(place.sign_name)
    padas = row["padas"]
    if len(padas) == 4:
        return f"{place.star_name}, {sign}"
    if len(padas) == 1:
        return f"{place.star_name}, pada {padas[0]}, {sign}"
    return f"{place.star_name}, padas {padas_text(padas)}, {sign}"


def star_in_sign(row: dict) -> str:
    """Takes a row of the fits. Gives "Rohini", or "Krittika in Taurus".

    A star that lies in two signs is named with the sign of this part.
    """
    name = row["place"].star_name
    if len(row["padas"]) < 4:
        name = f"{name} in {sign_name(row['place'].sign_name)}"
    return name


def top_rows(rows: list[dict]) -> list[dict]:
    """Takes rows sorted by average. Gives all that share the highest one."""
    top = []
    for row in rows:
        if row["average"] == rows[0]["average"]:
            top.append(row)
    return top


def koota_lists(row: dict) -> list[tuple[str, list[str]]]:
    """Takes a row of the fits. Gives the kootas with full and low points.

    Varna and Gana can differ by side, so both numbers are given for them.
    """
    full = []
    low = []
    for bride, groom in zip(row["bride"].kootas, row["groom"].kootas):
        if bride.points == groom.points:
            text = f"{bride.name} {bride.points:g} of {bride.most}"
        else:
            text = (
                f"{bride.name} {bride.points:g} or {groom.points:g} of "
                f"{bride.most}"
            )
        if min(bride.points, groom.points) == bride.most:
            full.append(text)
        else:
            low.append(text)
    aside = []
    for rule in row["bride"].set_aside:
        aside.append(f"{rule.condition} ({rule.source})")
    return [
        ("Full points", full), ("Fewer points", low),
        ("A 0 that tradition sets aside", aside),
    ]


def fits_section(facts: dict) -> dict:
    """Gives the first section of FITS: the Moon stars by Ashtakoota."""
    fits = facts["fits"]
    own = fits["own"]
    rows = fits["rows"]
    top = top_rows(rows)
    names = []
    for row in top:
        names.append(part_name(row))
    best = rows[0]["average"]
    lowest = rows[-1]["average"]
    if len(top) == 1:
        found = (
            f"Counted from both sides, {names[0]} gives the highest average "
            f"with your Moon: {best:g} of 36."
        )
    else:
        found = (
            f"Counted from both sides, {join_words(names)} share the highest "
            f"average with your Moon: {best:g} of 36."
        )
    cards = []
    for row in rows[:TOP_FITS]:
        sides = (
            f"{row['bride_total']:g} points with your Moon on the bride's "
            f"side, {row['groom_total']:g} on the groom's side."
        )
        if row["bride_total"] == row["groom_total"]:
            sides = f"{row['bride_total']:g} points, counted from either side."
        cards.append(card(
            part_name(row),
            [sides],
            tag=f"{row['average']:g} of 36", look="good",
            lists=koota_lists(row),
        ))
    main = facts["main"]
    when = [
        f"Meeting new people has the most support in your strongest stretch, "
        f"{main['dates']}.",
    ]
    # A next strongest stretch in the quieter part of the range is no
    # "good time"; the first page calls it by that name.
    second = facts["second"]
    if second is not None and second["band"] != "quieter":
        when.append(
            f"Introductions have another good time from {second['dates']}."
        )
    return section(
        "fits", "Moon stars that fit yours by Ashtakoota",
        [
            "Ashtakoota is the old way of comparing two birth Moons. Eight "
            "kootas give up to 36 points between them. Here your Moon is "
            "compared with every nakshatra in which a partner's Moon could "
            "stand. Nine nakshatras lie across two signs, and they come twice, "
            "because the sign changes some kootas.",
            "The old tables are written with one side for the bride and one "
            "for the groom. This report does not ask which side you are on. "
            "So every star is counted both ways: the first number puts your "
            "Moon on the bride's side, the second on the groom's side, and "
            "the average of the two decides the order. Only Varna and Gana "
            "change with the side.",
            f"Your averages range from {lowest:g} to {best:g}. Custom calls 18 "
            f"of 36 the usual mark, and {fits['both_reach']} of the 36 parts "
            "reach it from both sides. The cards show the four best parts "
            "koota by koota. The table of all 36 parts is at the end of this "
            "chapter.",
            "These points are a traditional summary of two Moons and no reason "
            "to choose or reject anybody. They know nothing of character, "
            "kindness or shared plans, and two people with modest points can "
            f"build a very good marriage. {EXACT_CONSENT}",
        ],
        [
            f"Your Moon: {own.star_name}, pada {own.pada}, in "
            f"{sign_name(own.sign_name)}",
            f"Highest average {best:g}, lowest {lowest:g}, of 36",
        ],
        rewrite=False, cards=cards,
        found=[found],
        when=when,
        helps=[
            "If you ever compare two charts, read the koota table as the "
            "start of a conversation, never as a final word.",
        ],
    )


# Each koota in plain words, for the table of all parts.
# Plain names of the eight kootas, short enough that a cell of the fits
# table with two of them stays under 30 letters.
PLAIN_KOOTAS = {
    "varna": "outlook", "vashya": "pull", "tara": "birth stars",
    "yoni": "closeness", "maitri": "friendship",
    "gana": "temperament", "bhakoot": "family life", "nadi": "inner rhythm",
}


def lost_points_text(row: dict) -> str:
    """Takes a row of the fits. Says in plain words where most points are
    lost: the one or two kootas with the most points missing, counted from
    the weaker side, such as "Temperament and closeness". "Full points
    nearly everywhere" when at most one point is missing in all.
    """
    missing = []
    total_missing = 0
    for bride, groom in zip(row["bride"].kootas, row["groom"].kootas):
        lost = bride.most - min(bride.points, groom.points)
        total_missing += lost
        if lost > 0:
            missing.append((-lost, bride.id))
    if total_missing <= 1:
        return "Full points nearly everywhere"
    missing.sort()
    names = []
    for _, key in missing[:2]:
        names.append(PLAIN_KOOTAS[key])
    return capital(join_words(names))


def fits_table_section(facts: dict) -> dict:
    """Gives the table of all 36 parts, at the end of FITS, with plain words
    for where the points are lost.
    """
    rows = facts["fits"]["rows"]
    table_rows = []
    for row in rows:
        table_rows.append([
            part_name(row),
            f"{row['bride_total']:g} / {row['groom_total']:g}",
            f"{row['average']:g}",
            lost_points_text(row),
        ])
    reaching = facts["fits"]["both_reach"]
    return section(
        "fits_table", "All 36 parts, in one table",
        [
            "This table lists every part of a nakshatra, from the highest "
            "average down. \"Where points are lost\" names the one or two kootas "
            "that lose the most, in plain words: outlook (Varna), pull "
            "(Vashya), birth stars (Tara), closeness (Yoni), friendship of "
            "the two minds (Graha Maitri), temperament (Gana), family life "
            "(Bhakoot) and inner rhythm (Nadi).",
        ],
        [f"Parts that reach 18 of 36 from both sides: {reaching} of 36"],
        table={
            "head": ["Partner's Moon star", "Bride / groom side", "Average",
                     "Where points are lost"],
            "rows": table_rows,
        },
        rewrite=False,
    )


def fit_signs_section(facts: dict) -> dict:
    """Gives the second section of FITS: the Moon signs, pada by pada."""
    fits = facts["fits"]
    signs = fits["signs"]
    own = fits["own"]
    top = []
    for row in signs:
        if row["average"] == signs[0]["average"]:
            top.append(sign_name(SIGNS[row["sign"]]))
    if len(top) == 1:
        found = (
            f"Of the twelve Moon signs, {top[0]} has the highest average with "
            f"your Moon: {signs[0]['average']:g} of 36."
        )
    else:
        found = (
            f"Of the twelve Moon signs, {join_words(top)} share the highest "
            f"average with your Moon: {signs[0]['average']:g} of 36."
        )
    zero = []
    for row in sorted(signs, key=lambda row: row["sign"]):
        if row["bhakoot"] == 0:
            zero.append(sign_name(SIGNS[row["sign"]]))
    rows = []
    for row in signs:
        rows.append([
            sign_name(SIGNS[row["sign"]]), f"{row['average']:g}",
            f"{row['maitri']:g} of 5", f"{row['bhakoot']:g} of 7",
            row["best"]["place"].star_name,
        ])
    return section(
        "fit_signs", "Moon signs that fit yours",
        [
            "Three kootas depend only on the two Moon signs: Graha Maitri, the "
            "friendship of the two sign lords, with up to 5 points, Bhakoot, "
            "the distance between the signs, with 7 or 0, and Vashya, with up "
            "to 2. That is why whole signs can be compared.",
            "The average of a sign takes all nine of its padas into account, "
            "each counted from both sides. \"Best star\" names the star in "
            "that sign with the best average.",
            f"Your Moon is in {sign_name(own.sign_name)}, ruled by "
            f"{with_the(own.lord)}. Bhakoot gives 0 for {join_words(zero)}, "
            "the signs that stand 2 and 12, 5 and 9, or 6 and 8 from yours. "
            "Tradition sets some of these zeros aside when the sign lords are "
            "friends. The points here are not changed by that rule, and the "
            "cards name it where it applies.",
        ],
        [f"Bhakoot 0 with your Moon sign: {join_words(zero)}"],
        table={
            "head": ["Partner's Moon sign", "Average", "Graha Maitri",
                     "Bhakoot", "Best star"],
            "rows": rows,
        },
        rewrite=False,
        found=[found],
        helps=[
            "Use the sign table to understand an old custom, not to sort the "
            "people you meet.",
        ],
    )


# --- How we worked this out ------------------------------------------------

METHOD_TEXT = [
    "Each planet gets points for its links to marriage: 4 if it rules "
    "the 7th house, 3 if it sits there, and 1 if it aspects it. It "
    "gets 2 for each of these: ruling the 2nd, 5th or 11th house, "
    "ruling the 7th house from the Moon, and sitting with the 7th "
    "lord.",
    "Venus gets 3 more points and Jupiter 2 more in every chart. Rahu "
    "and Ketu have no aspects here and rule no sign, so each acts for "
    "the lord of the sign it sits in. They get half the points of that "
    "lord, and points for sitting in the 7th house or with its lord.",
    f"For each of the next {HORIZON_MONTHS} months we count four "
    "signals. The mahadasha lord and the antardasha lord are signals "
    f"if they have {CLEAR_LINK} points or more. Jupiter and Saturn are "
    "signals when they pass through or aspect the 7th house, the 7th "
    "house from the Moon or the sign of the 7th lord.",
    "The method calls a six-month window strong if at least four of its "
    "months have four signals, good if at least four have three or more, "
    "and mild otherwise. The rest of the book does not use these three "
    "words for support. It compares your months with each other instead.",
    "The strength behind the signals: the antardasha lord counts 60% and "
    "the mahadasha lord 40%, on a scale where the planet with the most "
    "points gets 10. Jupiter adds 2 points for the 7th house and 1 for each "
    "of the other two signs, Saturn 1.5 and 0.5.",
    "Each month gets a score of 0 to 10: 2 points for each signal and up "
    "to 2 more for the strength behind them. These are the scores that the "
    "chapter on dates prints.",
    "Every six months in a row are ranked by their average on this scale. "
    "The highest is your strongest stretch. Of equal ones the earlier comes "
    "first. The next strongest stretch is the best one with at least six "
    "months between it and the first. The quietest stretch is the lowest "
    "one that overlaps neither.",
    "Support stays close to its highest in the strongest stretch and in the "
    "stronger months next to it, as far as six months in a row average "
    "within half a point of it. When the "
    "next strongest stretch would fall inside that span, or six months "
    "outside it average within half a point of the strongest stretch "
    "themselves, the book names the best six months outside it instead.",
    "The quietest stretch is never named inside that span. It is called "
    "quiet only when it lies in the bottom third of your own range and "
    "averages under 5.5, the mark that our scale calls supportive.",
    "These are the usual Parashari rules for timing a marriage. "
    "Looking at Jupiter and Saturn together is modern practice. The "
    "number of points for each rule is our own choice. The result "
    "depends on the birth time, and other traditions may give other "
    "months.",
]

MORE_METHOD_TEXT = [
    f"The chapter \"{WHEN}\" uses these scores and names the same stretches "
    "as this report. Every month is compared with your own months: the top "
    "third of your range counts as stronger, the middle third as ordinary "
    "and the bottom third as quieter. This way of wording our own scores is "
    "a modern method.",
    "The first years: we take the 36 months from the first month of the "
    "strongest stretch. The antardashas are cut to those months, and Jupiter "
    "and Saturn are checked with the same three marriage points as above.",
    "The partner sketch is ranked. The sign on the 7th house and the sign "
    "of the 7th lord come first, and the one that the D9 chart repeats on "
    "its own 7th house leads. Planets in the 7th house and planets that "
    "aspect it add lighter touches. This order is a modern method.",
    "The Darakaraka is the planet of the spouse in the Jaimini school: of the "
    "seven planets from the Sun to Saturn, the one that has gone the least "
    "way through its sign (Jaimini Sutras 1.1, Brihat Parashara Hora Shastra, "
    "chapter 32). What each planet says about a partner is a modern reading "
    "in our own words. The Darakaraka adds no points to any month.",
    "The kind and the element of the 7th sign are classical groups of the "
    "signs (Brihat Parashara Hora Shastra, chapter 4). Reading them for "
    "the pace of a bond and the setting of a meeting is a modern method. "
    "So is reading the house of the 7th lord as the way of meeting, and "
    "the tables on the partner, Jupiter and the first years are our own "
    "words.",
    "Sources for the houses and lords: Brihat Parashara Hora Shastra, "
    "chapters 11, 24 and 47, and Phaladeepika, chapters 1 and 15. D9 is "
    "calculated as in Brihat Parashara Hora Shastra, chapter 6.",
]

FIT_METHOD_TEXT = [
    "Fits: we take the sign, nakshatra and pada of your Moon and count the "
    "eight kootas with every nakshatra, in each sign it touches. Each pair is "
    "counted twice, once with your Moon on the bride's side of the old "
    "tables and once on the groom's side. Both totals and their average are "
    "shown. A sign gets the average of its nine padas.",
    "The eight kootas and their most points are from Muhurta Chintamani "
    "6.21, the points inside them from Daivajna Manohara as quoted in the "
    "Piyushadhara commentary, and the rules that set a 0 in Nadi or Bhakoot "
    "aside from Muhurta Chintamani 6.32-37. The half point in Vashya, the "
    "steps of Yoni and the mark of 18 are custom. A 0 that tradition sets "
    "aside keeps its 0 here.",
    "The Varna koota uses four old groups of the signs. They are only sign "
    "groups here and have nothing to do with anybody's family or caste, so "
    "this report shows numbers only.",
]


def method_section() -> dict:
    """Gives the section that explains the calculation. No AI touches it."""
    return section(
        "method", "How we worked this out",
        [*METHOD_TEXT, *MORE_METHOD_TEXT],
        rewrite=False,
    )


def fit_method_section() -> dict:
    """Gives the section on how the fits were counted, with the kootas."""
    rows = []
    for _, name, most, measures in KOOTAS:
        rows.append([name, str(most), measures])
    return section(
        "fit_method", "How the fits were counted", list(FIT_METHOD_TEXT),
        table={"head": ["Koota", "Most points", "Read for"], "rows": rows},
        rewrite=False,
    )


# --- Drawings --------------------------------------------------------------

def signals_scene(facts: dict) -> dict:
    """Draws the four signals of the six months of the strongest stretch.

    The rows of the two dashas name their planets under the row name, so
    every planet picture has a name. The key is a legend under the note.
    """
    rows = facts["main"]["rows"]
    scene = Scene(262)
    left = 112
    wide = (310 - left) / WINDOW_MONTHS
    names = ("Mahadasha", "Antardasha", "Jupiter", "Saturn")
    keys = ("maha", "antar", "", "")
    tops = (54, 92, 130, 168)
    for number, name in enumerate(names):
        y = tops[number]
        scene.line(left, y, 310, y, "line-soft", 1)
        lords = []
        if keys[number]:
            for row in rows:
                lord = row[keys[number]]
                if lord and SHORT_PLANETS[lord] not in lords:
                    lords.append(SHORT_PLANETS[lord])
        if lords:
            scene.words(LEFT, y - 1, name, 14, bold=True, side="start")
            scene.words(LEFT, y + 15, ", ".join(lords), look="muted",
                        side="start")
        else:
            scene.words(LEFT, y + 5, name, 14, bold=True, side="start")
    texts = []
    for place, row in enumerate(rows):
        x = left + place * wide + wide / 2
        month = row["month"]
        scene.words(x, 20, SHORT_MONTHS[month.month - 1], bold=True)
        if place == 0 or month.month == 1:
            scene.words(x, 36, str(month.year), look="muted")
        cells = (
            (row["maha"], row["maha_on"]), (row["antar"], row["antar_on"]),
            ("Jupiter", row["jupiter"] != ""), ("Saturn", row["saturn"] != ""),
        )
        for number, (planet, is_on) in enumerate(cells):
            y = tops[number]
            look = "open"
            if is_on:
                look = "marigold"
            scene.circle(x, y, 14, look, 1.5, "pop", place * 2)
            if planet:
                scene.planet(planet, x, y, 20, "pop", place * 2 + 1)
        scene.box(x - 12, 226 - row["signals"] * 9, 24,
                  max(row["signals"] * 9, 0.5), "ink", 3, "rise", place * 2)
        scene.words(x, 244, str(row["signals"]), bold=True)
        texts.append(f"{month}: {row['signals']} of 4 signals")
    scene.line(left, 226, 310, 226, "line-ink", 1.5)
    scene.words(LEFT, 210, "Together", 14, bold=True, side="start")
    scene.words(LEFT, 244, "Signals, of 4", look="muted", side="start")
    return scene.finish(
        "why", "Four signals in your strongest stretch",
        "Each ring is one planet in one month. The bars count the signals "
        "of each month.",
        f"{'. '.join(texts)}.",
        legend=[
            ("marigold", "Gives a signal that month"),
            ("open", "No signal"),
            ("ink", "Signals of the month, 0 to 4"),
        ],
    )


def strip_scene(facts: dict) -> dict:
    """Draws all 84 months with their four signals and the named windows.

    The windows have the names and fills of the timeline in the chapter on
    dates (timing_words.py and scenes.ROLE_FILLS); the key is a legend.
    """
    rows = facts["months"]
    count = len(rows)
    wide = ROOM / count
    scene = Scene(240)
    placed = []
    legend = []
    alt = []
    for window in facts["windows"]:
        look = ROLE_FILLS[window["role"]]
        x = LEFT + window["offset"] * wide
        scene.box(x, 38, WINDOW_MONTHS * wide, 172, look, 3, "fade", 3)
        middle = min(max(x + WINDOW_MONTHS * wide / 2, 36), 284)
        # A name close to one already written goes on the second line.
        top = 16
        for other_middle, other_top in placed:
            if other_top == top and abs(other_middle - middle) < 54:
                top = 32
        placed.append((middle, top))
        scene.words(middle, top, window["label"], bold=True, move="fade",
                    step=3)
        legend.append((look, full_name(window)))
        alt.append(f"{full_name(window)} {window['dates']}")
    # The bars on top count the signals of each month.
    floor = 86
    for place, row in enumerate(rows):
        tall = max(row["signals"] * 10, 1)
        scene.box(LEFT + place * wide + 0.4, floor - tall, wide - 0.8, tall,
                  "ink", 0, "rise", step_for(place, count))
    scene.line(LEFT, floor, LEFT + ROOM, floor, "line-ink", 1)
    labels = (
        ("maha_on", "Mahadasha planet"), ("antar_on", "Antardasha planet"),
        ("jupiter", "Jupiter"), ("saturn", "Saturn"),
    )
    for number, (key, words) in enumerate(labels):
        top = 106 + number * 28
        scene.words(LEFT, top, words, look="muted", side="start")
        scene.box(LEFT, top + 4, ROOM, 10, "open", 2)
        for place, row in enumerate(rows):
            if row[key]:
                scene.box(LEFT + place * wide, top + 4, wide, 10, "field", 0,
                          "stretch", step_for(place, count))
    for place, row in enumerate(rows):
        if row["month"].month != 1:
            continue
        x = LEFT + place * wide
        scene.line(x, 210, x, 220, "line-ink", 1)
        if count - place >= 8:
            scene.words(x + 2, 234, str(row["month"].year), look="muted",
                        side="start")
    legend.extend([
        ("ink", "Signals in a month, 0 to 4"),
        ("field", "This signal acts"),
    ])
    return scene.finish(
        "years", "Seven years of signals",
        f"Every month from {facts['first_month']} to {facts['last_month']}. "
        "The bars on top count the signals of each month, the four rows "
        "below show which ones act.",
        f"{', '.join(alt)}. The four rows show when the mahadasha planet, "
        "the antardasha planet, Jupiter and Saturn give a signal.",
        legend=legend,
    )


def seventh_scene(facts: dict) -> dict:
    """Draws you and the 7th house, with its planets, aspects and lord.

    Every planet picture has its short name next to it.
    """
    scene = Scene(300)
    lagna = (facts["seventh_sign"] + 6) % 12
    seventh = facts["seventh"]
    you = (78, 150)
    other = (242, 150)
    scene.line(you[0] + 50, you[1], other[0] - 50, other[1], "line-marigold",
               4, "trace", 1)
    scene.circle(*you, 50, "pale", 1.5, "pop", 0)
    scene.circle(*other, 50, "marigold", 1.5, "pop", 0)
    scene.sign(lagna, you[0], you[1] - 22, 22, "line-ink", "fade", 1)
    scene.sign(facts["seventh_sign"], other[0], other[1] - 22, 22,
               "line-red", "fade", 1)
    scene.words(you[0], you[1] + 4, "1st: you", bold=True)
    scene.words(other[0], other[1] + 4, "7th: partner", bold=True)
    scene.planet(seventh["lagna_lord"], you[0], 236, 30, "pop", 2)
    scene.line(you[0], 200, you[0], 220, "line-ink", 1.5, "trace", 2)
    # Up to three planets stand in the circle of the 7th house; more go below.
    inside = facts["inside"]
    for number, planet in enumerate(inside[:3]):
        x = other[0] + (number - (min(len(inside), 3) - 1) / 2) * 26
        scene.planet(planet, x, other[1] + 22, 20, "pop", 3 + number)
        scene.words(x, other[1] + 46, SHORT_PLANETS[planet], look="muted",
                    move="fade", step=3 + number)
    texts = []
    aspecting = facts["aspecting"]
    for number, planet in enumerate(aspecting):
        x = 160 + (number - (len(aspecting) - 1) / 2) * 36
        x = min(max(x, 24), 296)
        scene.line(x, 46, other[0], other[1] - 50, "line-dots", 1.5, "trace",
                   4 + number)
        scene.planet(planet, x, 30, 26, "pop", 4 + number)
        scene.words(x, 13, SHORT_PLANETS[planet], look="muted", move="fade",
                    step=4 + number)
    if aspecting:
        texts.append(f"Aspecting the 7th house: {', '.join(aspecting)}")
    lord = facts["lord"]
    scene.planet(lord, other[0], 236, 30, "pop", 6)
    scene.line(other[0], 200, other[0], 220, "line-ink", 1.5, "trace", 6)
    scene.words(other[0], 270, f"7th lord {lord}", bold=True)
    scene.words(other[0], 288, f"in house {facts['lord_house']}",
                look="muted")
    scene.words(you[0], 270, f"Lagna lord {seventh['lagna_lord']}", bold=True)
    scene.words(you[0], 288, f"in house {seventh['lagna_lord_house']}",
                look="muted")
    extra = inside[3:]
    if extra:
        # Short names, so that they fit between the two lines of the lords.
        shorts = []
        for planet in extra:
            shorts.append(SHORT_PLANETS[planet])
        scene.words(160, 212, f"also {', '.join(shorts)}", look="muted")
    if inside:
        texts.append(f"In the 7th house: {', '.join(inside)}")
    texts.append(f"7th lord {lord} in house {facts['lord_house']}")
    texts.append(
        f"Lagna lord {seventh['lagna_lord']} in house "
        f"{seventh['lagna_lord_house']}"
    )
    return scene.finish(
        "seventh", "You and your 7th house",
        f"Left your lagna, {SIGNS[lagna]}. Right your 7th house, "
        f"{SIGNS[facts['seventh_sign']]}. Above are the planets that aspect "
        "it, joined to it by dotted lines.",
        f"{'. '.join(texts)}.",
    )


def navamsa_scene(facts: dict) -> dict:
    """Draws the 7th house of the birth chart next to that of D9.

    The lord and the planets in the house carry their names.
    """
    navamsa = facts["navamsa"]
    scene = Scene(226)
    boxes = (
        (LEFT, "Birth chart", facts["seventh_sign"], facts["lord"],
         facts["inside"], "pale"),
        (166, "D9 chart", navamsa["sign"], navamsa["lord"],
         navamsa["inside"], "marigold"),
    )
    texts = []
    for number, (x, name, sign, lord, inside, look) in enumerate(boxes):
        scene.box(x, 12, 144, 210, look, 10, "fade", number * 3)
        scene.words(x + 72, 34, name, 15, bold=True)
        scene.words(x + 72, 52, "7th house", look="muted")
        scene.sign(sign, x + 72, 86, 30, "line-red", "fade", number * 3 + 1)
        scene.words(x + 72, 124, SIGNS[sign], 14, bold=True)
        scene.planet(lord, x + 40, 156, 26, "pop", number * 3 + 2)
        scene.words(x + 60, 153, "lord", side="start")
        scene.words(x + 60, 169, lord, look="muted", side="start")
        for place, planet in enumerate(inside[:4]):
            spot = x + 27 + place * 30
            scene.planet(planet, spot, 188, 20, "pop", number * 3 + 2)
            scene.words(spot, 213, SHORT_PLANETS[planet], look="muted")
        if not inside:
            scene.words(x + 72, 194, "no planets", look="muted")
        planets = "no planets"
        if inside:
            planets = ", ".join(inside)
        texts.append(
            f"{name}: 7th house {SIGNS[sign]}, lord {lord}, {planets}"
        )
    return scene.finish(
        "navamsa", "The 7th house in D1 and D9",
        "The birth chart shows the first meeting. D9 is read for what grows "
        "with time. The lower row holds the planets in the house.",
        f"{'. '.join(texts)}.",
    )


def growth_scene(facts: dict) -> dict:
    """Draws the first 36 months: antardashas and Jupiter and Saturn.

    Every planet picture has its short name; the key is a legend.
    """
    growth = facts["growth"]
    scene = Scene(180)
    # All three rows share one scale, so the year lines fit each of them.
    start = LEFT + 30
    room = ROOM - 30
    wide = room / GROWTH_MONTHS
    texts = []
    periods = growth["periods"]
    for number, period in enumerate(periods):
        x = start + period["offset"] * wide
        # The month of a change belongs to both periods; draw it once.
        months = period["length"]
        if number + 1 < len(periods):
            months = periods[number + 1]["offset"] - period["offset"]
        length = max(months, 1) * wide
        step = step_for(period["offset"], GROWTH_MONTHS)
        scene.box(x + 1, 18, length - 2, 42, "pale", 4, "stretch", step)
        if length >= 26:
            scene.planet(period["lord"], x + length / 2, 33, 22, "pop",
                         step + 1)
            scene.words(x + length / 2, 57, SHORT_PLANETS[period["lord"]],
                        look="muted", move="fade", step=step + 1)
        texts.append(
            f"{period['lord']} antardasha "
            f"{dates_text(period['first'], period['last'])}"
        )
    for number, planet in enumerate(("Jupiter", "Saturn")):
        top = 78 + number * 36
        scene.planet(planet, LEFT + 12, top + 10, 20, "pop", number)
        scene.words(LEFT + 12, top + 33, SHORT_PLANETS[planet], look="muted")
        scene.box(start, top + 4, room, 16, "open", 3)
        for place, match in enumerate(growth["touches"][planet]["matches"]):
            if match:
                scene.box(start + place * wide, top + 4, wide, 16,
                          "marigold", 0, "stretch",
                          step_for(place, GROWTH_MONTHS))
        texts.append(
            f"{planet} touches a marriage point in "
            f"{growth['touches'][planet]['count']} of 36 months"
        )
    for place in range(GROWTH_MONTHS):
        month = growth["first"] + place
        if month.month != 1:
            continue
        x = start + place * wide
        scene.line(x, 12, x, 156, "line-dots", 1)
        if GROWTH_MONTHS - place >= 6:
            scene.words(x + 3, 172, str(month.year), look="muted",
                        side="start")
    return scene.finish(
        "growth", "The first three years",
        f"From {growth['first']} to {growth['last']}: the antardashas on top, "
        "Jupiter and Saturn below.",
        f"{'. '.join(texts)}.",
        legend=[
            ("pale", "An antardasha"),
            ("marigold", "Jupiter or Saturn on a marriage point"),
            ("line-dots", "The start of a year"),
        ],
    )


def best_parts_by_star(rows: list[dict]) -> tuple[list[float], list[dict]]:
    """Takes the rows of the fits, best first. Gives the best part of each star.

    A star that lies in two signs has two parts. The first list has the
    highest average of each of the 27 stars. The second has the rows of those
    best parts, in the order of the rows, so the first one is the same part
    that the key point and the table put first.
    """
    stars = [0.0] * 27
    best_rows = []
    seen = []
    for row in rows:
        star = row["place"].star
        if star in seen:
            continue
        seen.append(star)
        stars[star] = row["average"]
        best_rows.append(row)
    return stars, best_rows


def stars_fit_scene(facts: dict) -> dict:
    """Draws the 27 nakshatras as a ring. The longer, the better the fit.

    Each star shows its best part, the measure of the table and the key point,
    so the three numbered stars are the stars of the three best parts.
    """
    fits = facts["fits"]
    own = fits["own"]
    stars, best_rows = best_parts_by_star(fits["rows"])
    scene = Scene(366)
    x, y = 160, 150
    part = 360 / 27
    best = []
    for row in best_rows[:3]:
        best.append(row["place"].star)
    highest = max(stars)
    lowest = min(stars)
    for radius in (50, 80, 110):
        scene.circle(x, y, radius, "line-soft", 1)
    for star in range(27):
        share = 0.5
        if highest > lowest:
            share = (stars[star] - lowest) / (highest - lowest)
        outer = 52 + 66 * max(share, 0.06)
        look = "field"
        if star in best:
            look = "marigold"
        if star == own.star:
            look = "red"
        scene.ring(x, y, 46, outer, star * part + 0.8, (star + 1) * part - 0.8,
                   look, "fade", step_for(star, 27))
    for number, star in enumerate(best):
        point = point_at(x, y, 132, (star + 0.5) * part)
        scene.words(point[0], point[1] + 5, str(number + 1), 14, bold=True)
    scene.circle(x, y, 44, "white", 1.5)
    name = own.star_name
    size = 15
    if len(name) > 10:
        size = 13
    if len(name) > 14 and " " in name:
        # A long name takes two lines, so it stays inside the circle.
        first, rest = name.split(" ", 1)
        scene.words(x, y - 12, "Your Moon", look="muted")
        scene.words(x, y + 6, first, size, bold=True)
        scene.words(x, y + 22, rest, size, bold=True)
    else:
        scene.words(x, y - 4, "Your Moon", look="muted")
        scene.words(x, y + 14, name, size, bold=True)
    texts = []
    for number, row in enumerate(best_rows[:3]):
        line = f"{number + 1}. {star_in_sign(row)}: {row['average']:g} of 36"
        scene.words(LEFT, 306 + number * 22, line, 14, side="start")
        texts.append(line)
    return scene.finish(
        "fits", "The 27 Moon stars with your Moon",
        "Average points, counted from both sides. A star in two signs shows "
        "its better part. The longer the piece, the more points. The ring "
        "starts at the top with Ashwini.",
        f"Highest: {'; '.join(texts)}. Your Moon is in {name}.",
        legend=[
            ("red", "Your own Moon star"),
            ("marigold", "The three highest, numbered"),
            ("field", "The other stars"),
        ],
    )


def signs_fit_scene(facts: dict) -> dict:
    """Draws the twelve Moon signs with their average points."""
    signs = facts["fits"]["signs"]
    averages = {}
    for row in signs:
        averages[row["sign"]] = row["average"]
    top = []
    for row in signs[:3]:
        top.append(row["sign"])
    rows = []
    for sign in range(12):
        rows.append({
            "value": (averages[sign] - 10) / 20,
            "text": f"{round(averages[sign])}",
            "marked": sign in top,
        })
    return signs_scene(
        "fit_signs", "The twelve Moon signs with yours",
        "Average points out of 36, rounded. Yellow marks the three highest. "
        f"Your own Moon sign is {SIGNS[facts['fits']['own'].sign]}.",
        rows,
    )


# --- The short lines and the marked planets --------------------------------

def fits_line(facts: dict) -> str:
    """Gives the key point on the Moon stars that fit best."""
    rows = facts["fits"]["rows"]
    top = top_rows(rows)
    names = []
    for row in top[:2]:
        name = star_in_sign(row)
        if name not in names:
            names.append(name)
    return (
        f"By Ashtakoota, {join_words(names)} fits your Moon best, with "
        f"{rows[0]['average']:g} of 36 on average."
        if len(names) == 1 else
        f"By Ashtakoota, {join_words(names)} fit your Moon best, with "
        f"{rows[0]['average']:g} of 36 on average."
    )


# The longest key point, in letters (tests/test_key_points.py).
LONGEST_POINT = 120
# The most key points a report has.
MOST_POINTS = 6


def main_point(facts: dict) -> str:
    """Gives the first key point: the strongest stretch, its age and the
    span in which support stays close to it, as far as it fits one line.
    """
    main = facts["main"]
    age = age_part(facts, main["start"])
    support = f", {BAND_IN_A_LINE[main['band']]}"
    span = span_note(facts)
    short_span = span_note(facts, short=True)
    tries = (
        f"{main['dates']} is your best time to meet a spouse{age}{span}.",
        f"{main['dates']} is your best time to meet a spouse{age}"
        f"{short_span}.",
        f"{main['dates']} is your best time to meet a spouse{span}.",
        f"{main['dates']} is your best time to meet a spouse{short_span}.",
        f"{main['dates']} is your best time to meet a spouse{support}{age}.",
        f"{main['dates']} is your best time to meet a spouse{support}.",
    )
    for line in tries:
        if len(line) <= LONGEST_POINT:
            return line
    return tries[-1]


def window_point(facts: dict, window: dict) -> str:
    """Gives the key point of a window that is not the strongest one."""
    age = age_part(facts, window["start"])
    if window["key"] == "quietest":
        if window["role"] == "least":
            return (
                f"{window['dates']} is your least supported stretch, "
                f"{window['note']}."
            )
        return (
            f"{window['dates']} is your quietest stretch, good for preparing "
            "and finishing."
        )
    line = (
        f"{window['name']}: {window['dates']}{age}, "
        f"{band_in_a_line(facts, window)}."
    )
    if len(line) > LONGEST_POINT:
        line = (
            f"{window['name']}: {window['dates']}{age}, "
            f"{BAND_IN_A_LINE[window['band']]}."
        )
    if len(line) > LONGEST_POINT:
        line = f"{window['name']}: {window['dates']}{age}."
    return line


def in_book_words(sections: list[dict], book: dict) -> list[dict]:
    """Takes the shared sections on dates. Gives them with the stronger
    months inside each period of "The changes ahead" (mark_stronger_runs).

    The nearest run of stronger months already has this book's name in the
    shared lines and card tags (TOPIC.names.nearest).
    """
    for item in sections:
        if item.get("id") == "when-next" and item.get("table"):
            mark_stronger_runs(item["table"]["rows"], book)
    return sections


def marriage_helps(sections: list[dict]) -> list[dict]:
    """Takes the shared sections on planets or houses. Gives them with a
    tip about marriage in place of the general tips of the meaning tables,
    which speak about work, money or daily habits.

    A planet page gets the tone of that planet's dasha periods for
    relationships (PERIOD_TONE), a house page its tip from HOUSE_TIPS, and
    "How strong these planets are" PLANETS_TIP.
    """
    for item in sections:
        section_id = item.get("id", "")
        if section_id == "planets":
            item["helps"] = [PLANETS_TIP]
            continue
        if section_id.startswith("house-"):
            house = int(section_id.removeprefix("house-"))
            if house in HOUSE_TIPS:
                item["helps"] = [HOUSE_TIPS[house]]
            continue
        if not section_id.startswith("planet-"):
            continue
        planet = section_id.removeprefix("planet-").capitalize()
        if planet not in PERIOD_TONE:
            continue
        item["helps"] = [
            f"When a dasha period of {with_the(planet)} runs, you may feel "
            f"{PERIOD_TONE[planet]}. {PERIOD_TIPS[planet]}",
        ]
    return sections


def mark_stronger_runs(rows: list[list[str]], book: dict) -> None:
    """Takes the rows of "The changes ahead", one per antardasha in the
    order of book["antardashas"]. A period that is ordinary or quieter on
    average, but holds a run of two or more stronger months, gets those
    months in its support cell: "ordinary (stronger February to October
    2027)". Then the table and the year chapter agree.
    """
    timing = book["timing"]
    month_bands = bands(timing)
    words = TOPIC.names.bands
    for row, period in zip(rows, book["antardashas"]):
        if row[2] == words["stronger"]:
            continue
        inside = month_bands[period["first"]:period["last"] + 1]
        runs = runs_of(inside, "stronger")
        if not runs:
            continue
        first, last = runs[0]
        start = timing.months[period["first"] + first].month
        end = timing.months[period["first"] + last].month
        row[2] = f"{row[2]} ({words['stronger']} {span_text(start, end)})"


def partner_point(facts: dict) -> str:
    """Gives the key point on the partner: the first side of the ranked
    sketch.
    """
    most = partner_ranking(facts)[0]
    return f"Most of all, your spouse may be {most['words']}."


def nearest_is_named(timing, today: Month, windows) -> bool:
    """True when the nearest run of stronger months begins inside one of
    the named windows (None counts as no window) or is the time near the top
    (nearest_is_the_top). Its key point already gives those months, so the
    line about the next 12 months would name one stretch twice with two sets
    of dates.
    """
    near = nearest_stretch(timing, today)
    if near is None:
        return False
    if nearest_is_the_top(timing, today):
        return True
    for window in windows:
        if window is None:
            continue
        begins = near.start
        if begins - window["start"] >= 0 and window["end"] - begins >= 0:
            return True
    return False


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in at most six short lines, and one
    on how firm the dates are.

    The strongest stretch comes first. Then, as far as there is room: the
    next twelve months, the next strongest stretch, a new mahadasha, the
    best Moon star, the partner, the quietest stretch and the way of
    meeting. They are shown in a fixed order: the answer, then what the
    coming months hold (a reader whose family is searching now asks that
    next), then the other stretches.
    """
    book = facts["book"]
    timing = timing_of(facts)
    house = facts["lord_house"]
    lines = {"main": main_point(facts)}
    early = sooner_rivals(timing)
    if early and not is_named(facts, early[0]):
        age = age_part(facts, early[0].start)
        lines["sooner"] = (
            f"Almost as strong, and sooner: {early[0].dates}{age}."
        )
    if not strongest_is_soon(timing, book["today"]) and not nearest_is_named(
        timing, book["today"], (facts["main"], facts["second"]),
    ):
        lines["coming"] = next_year_line(
            timing, book["today"], book, TOPIC.names, short=True,
        )
    if facts["second"] is not None:
        lines["second"] = window_point(facts, facts["second"])
    changes = maha_change_points(book)
    if changes:
        lines["maha"] = changes[0]
    lines["fits"] = fits_line(facts)
    lines["partner"] = partner_point(facts)
    if facts["quietest"] is not None:
        lines["quiet"] = window_point(facts, facts["quietest"])
    lines["meeting"] = (
        f"Your 7th lord, {with_the(facts['lord'])}, points to a meeting "
        f"{MEETING_BY_HOUSE[house]}."
    )
    # lines keeps the order of importance; the first six are shown.
    chosen = list(lines)[:MOST_POINTS]
    shown = []
    for key in ("main", "sooner", "coming", "second", "quiet", "maha",
                "meeting", "partner", "fits"):
        if key in chosen and len(lines[key]) <= LONGEST_POINT:
            shown.append(lines[key])
    return [*shown, support_point(book)]


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the planets to mark in the birth chart."""
    candidates = [
        (facts["lord"], "rules your 7th house"),
        # Short, so that a second reason still fits in one line.
        ("Venus", "is the planet of love"),
    ]
    main_lord = lord_of_window(facts["main"])
    if main_lord:
        place = "in your strongest stretch"
        if main_lord["months"] < MOST_MONTHS:
            place = "in part of your strongest stretch"
        elif main_lord["months"] < WINDOW_MONTHS:
            place = "in most of your strongest stretch"
        candidates.append((main_lord["lord"], f"runs the antardasha {place}"))
    for name in facts["inside"]:
        if name == facts["lord"]:
            # It stands right after "rules your 7th house".
            candidates.append((name, "sits in it"))
        else:
            candidates.append((name, "sits in your 7th house"))
    # Jupiter counts in every chart, so there are always two planets or more.
    candidates.append(("Jupiter", "is the planet that blesses marriage"))
    return pick_focus(candidates)


# The look of each window on the timeline of the cover.
SPAN_LOOKS = {"main": "main", "second": "second", "quietest": "quietest"}


def cover_spans(facts: dict) -> list[dict]:
    """Gives the windows of the timeline on the cover: the strongest first,
    then the others in date order, with the names of the chapter on dates.
    """
    windows = [facts["main"], *other_windows(facts)]
    spans = []
    for window in windows:
        spans.append({
            "look": SPAN_LOOKS[window["key"]], "name": window["name"],
            "dates": window["dates"], "start": window["offset"],
            "length": WINDOW_MONTHS,
        })
    return spans


def highlight_note(facts: dict) -> str:
    """Gives the line under the dates of the top box: the average of the
    strongest stretch on the scale of the chapter on dates, and the age at
    its start. "Average 7.2 of 10, from age 32".
    """
    main = facts["main"]
    average = number_text(main["average"])
    return f"Average {average} of 10{age_part(facts, main['start'])}"


def chapter_one(facts: dict) -> list[dict]:
    """Gives the sections of "Your answer": the answer, the next twelve
    months, the reasons and the page for the family's search.
    """
    return chapter("Your answer", [
        answer_section(facts), next_year_section(facts), why_section(facts),
        family_section(facts),
    ])


def windows_chapter(facts: dict) -> list[dict]:
    """Gives "Your windows, step by step". A stretch that is not named
    (timing_words.py) has no section.
    """
    parts = []
    for item in (second_section(facts), quiet_section(facts)):
        if item is not None:
            parts.append(item)
    parts.extend([
        slow_planets_section(facts), saturn_section(facts["sade_sati"]),
        years_section(facts), prepare_section(facts),
    ])
    past = look_back_section(facts["look_back"], facts["main"])
    if past is None:
        # An order from before this fact gets no section, as before.
        past = no_look_back_section(facts.get("no_look_back", ""))
    if past is not None:
        parts.append(past)
    return chapter("Your windows, step by step", parts)


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, key points, drawing and sections."""
    main = facts["main"]
    shared, drawings = shared_chapters(facts["book"], HOW_MARRIAGE)
    drawings = [
        signals_scene(facts), strip_scene(facts), seventh_scene(facts),
        navamsa_scene(facts), growth_scene(facts), *drawings,
        stars_fit_scene(facts), signs_fit_scene(facts),
    ]
    sections = [
        *chapter_one(facts),
        *shared["foundations"],
        *windows_chapter(facts),
        *chapter("Your 7th house, its lord, Venus and Jupiter", [
            seventh_section(facts), lord_section(facts),
            your_side_section(facts), jupiter_section(facts),
            navamsa_section(facts), pace_section(facts["pace"]),
            mars_section(
                facts["mars"], facts["book"]["all_planets"]["Mars"]["times"]
            ),
        ]),
        *chapter("The person, the meeting and the years after", [
            partner_section(facts),
            spouse_planet_section(facts["spouse_planet"], facts["dashas"]),
            upapada_section(facts["upapada"], facts["dashas"]),
            meeting_section(facts), growth_section(facts),
        ]),
        *in_book_words(shared["when"], facts["book"]),
        *chapter(FITS, [
            fits_section(facts), fit_signs_section(facts),
            fits_table_section(facts),
        ]),
        *marriage_helps(shared["planets"]),
        *marriage_helps(shared["houses"]),
        *shared["year"], *shared["questions"],
        *remedies_chapter("spouse", facts["book"]),
        *chapter("How we worked this out", [
            method_section(), fit_method_section(),
        ]),
    ]
    return {
        "highlight": {
            "small": "Most favourable time",
            "big": main["dates"],
            "note": highlight_note(facts),
        },
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": {
            "kind": "timeline",
            "months": HORIZON_MONTHS,
            "first": facts["first_month"],
            "last": facts["last_month"],
            "spans": cover_spans(facts),
        },
        "more_graphics": drawings,
        "sections": sections,
    }


REPORT = ReportType(
    id="spouse",
    icon="rings",
    title="Marriage Timing Report",
    subtitle="When marriage is most likely in the next seven years, and the "
             "six months that stand out",
    group="Love & Marriage",
    promise="The best six months ahead, and why they stand out.",
    details="The most favourable six months in the next seven years with every "
            "signal behind them, a second window, the quiet months, your 7th "
            "house, Venus, Jupiter and D9, what your partner may be like, your "
            "Darakaraka and Upapada, how you may meet, what slows and what "
            "helps, whether you are Manglik, what Sade Sati means for your "
            "months, how many methods agree on your dates, a look back at the "
            "last seven years to test the method, and the Moon stars that fit "
            "yours by Ashtakoota.",
    calculated="the time windows, their signals month by month, the planets, "
               "houses and dasha periods behind them, the D9 chart, and the "
               "Ashtakoota points of all 27 Moon stars with yours",
    calculate=calculate,
    build_text=build_text,
    full_price=MAIN_PRICE,
    charts=("d1", "d9"),
    # The chapter on the sky is left out (TOPIC.sky), so 18 graphics.
    pages=57,  # the median of 9 random charts; the sample has 58
    graphics=18,
    inside=(
        "Your best six months, with dates",
        "The next 12 months, one by one",
        "What your partner may be like",
        "What slows and what helps your marriage",
        "A test on your own past years",
    ),
)
