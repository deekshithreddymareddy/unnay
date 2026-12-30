"""Muhurta: searches the coming days for good dates and hours for a beginning.

find_dates takes an activity, a person and a place. It looks at every day from
sunrise to sunset and gives the best windows, with points and all reasons.

Sources (the short names are used next to the tables below):
MC     Muhurta Chintamani of Rama Daivajna, by chapter and verse. Two editions
       were read; other editions may shift a number by one.
KP     Kalaprakasika, translated by N. P. Subramania Iyer (1917), by page.
Raman  B. V. Raman, Muhurtha or Electional Astrology (1948), by page. Modern.

The conditions are from these books. The points are our own, because the old
books have no score. How it works:

1. Everything counts at the moment itself, not at sunrise as in a printed
   almanac. So each day is cut where the tithi, karana, yoga, star, lagna or
   part of the day changes. Between two cuts nothing changes (read_day).
2. Each piece is judged (judge). Three kinds of rules can speak against it:
   "closed"  the general rules of the day, the same for every activity, and the
             two rules about the person's own star and Moon
   "hours"   Rahu Kaal, Yamaganda and Gulika
   "breaks"  the lists of the activity: its stars, weekdays, tithis and lagnas
3. Pieces without any of these are joined to windows of 45 minutes or more.
   A window keeps 10 minutes from Rahu Kaal, Yamaganda and Gulika, and the 45
   minutes are counted on the rounded clock times.
   The date gets the points of its best window.
4. If fewer than ten dates are found, the next best ones are added as
   compromises. They keep "closed" and "hours", and their "breaks" are named.
5. Durmuhurtam and Varjyam, which Telugu and Tamil almanacs print, are worked
   out for every day (durmuhurtam_spans, varjyam_spans). They never close a
   window; the report shows them and the part of a window clear of both.

Nothing medical is offered, and no activity that is not in ACTIVITIES.
"""

from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from typing import Callable
from zoneinfo import ZoneInfo

import swisseph as swe

from . import ephemeris, sky
from .chart import Chart
from .constants import PLANET_NAMES
from .panchang import karana_name, karana_number, yoga_number
from .planet_rules import (
    COMBUST_WITHIN, COMBUST_WITHIN_RETROGRADE, count_houses, degrees_apart,
)

# For the form on the website: the id and its plain name.
ACTIVITIES = {
    "business": "Opening a business or shop",
    "home": "Moving into a home",
    "vehicle": "Buying a vehicle",
    "property": "Registering a property",
    "contract": "Signing a contract",
    "journey": "Starting a journey",
    "study": "Starting a course of study",
    "wedding": "Wedding (a shortlist for your family priest)",
}
# For the website, if somebody asks for a medical date.
MEDICAL_NOTE = (
    "We do not offer dates for anything medical. Please follow your doctor's "
    "timing."
)

DAYS = 90
MOST_DATES = 10
MOST_WINDOWS = 2  # shown for one date
LEAST_MINUTES = 45
# A window keeps this many minutes from Rahu Kaal, Yamaganda and Gulika.
# Almanacs count sunrise in other ways (upper edge or middle of the Sun, with
# or without refraction) and differ by a few minutes, so the start is clear
# by every calendar. Our own margin (modern method).
EDGE_MARGIN = 10
# Two windows less than this apart read as one span of time (in minutes).
JOIN_MINUTES = 3
# A window starting before this hour of the local clock is a morning window.
MORNING_ENDS = 12
STRONG_FROM = 85
GOOD_FROM = 70
USABLE_FROM = 50  # below this a date does not reach the standard

MINUTE = 1 / 1440  # in days
SECOND = 1 / 86400
# The stars rise again after this time, so each lagna does too.
SIDEREAL_DAY = 0.99726957

# Offices and showrooms are closed early and late. Our own practical limit, in
# hours of the local clock.
OFFICE_HOURS = (9, 18)
WAKING_HOURS = (5, 21)
OFFICE_ACTIVITIES = ("vehicle", "property", "contract", "job")
# Garga wants the naming ceremony in the first half of the day.
MORNING_HOURS = (5, 12)

# Where the Sun does not rise or set on a date, far in the north or south, this
# part of the local clock stands in for the day. A modern stopgap, so such a
# date can only be a compromise.
STAND_IN_DAY = (6, 18)


# --- The lists of each activity --------------------------------------------

ALL_SIGNS = tuple(range(12))
ALL_MONTHS = tuple(range(12))

LUNAR_MONTHS = (
    "Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada",
    "Ashwina", "Kartika", "Margashirsha", "Pausha", "Magha", "Phalguna",
)

# The kind of each star (MC 2.2-2.8).
STAR_KINDS = {
    "fixed": (3, 11, 20, 25),
    "movable": (6, 14, 21, 22, 23),
    "fierce": (1, 9, 10, 19, 24),
    "mixed": (2, 15),
    "swift": (0, 7, 12),
    "gentle": (4, 13, 16, 26),
    "sharp": (5, 8, 17, 18),
}
# The five groups of tithis, counted in each half of the month (MC 1.4).
TITHI_GROUPS = {
    "Nanda": (1, 6, 11),
    "Bhadra": (2, 7, 12),
    "Jaya": (3, 8, 13),
    "Rikta": (4, 9, 14),
    "Purna": (5, 10, 15),
}


@dataclass(frozen=True)
class Lists:
    """What the books name for one activity.

    Stars are 0 to 26 (0 Ashwini), tithis 1 to 30 (30 new Moon), weekdays 0 to
    6 (0 Monday) and signs 0 to 11 (0 Aries). What is in neither list of a pair
    is not used.
    """

    good_stars: tuple[int, ...]
    fair_stars: tuple[int, ...]
    good_tithis: tuple[int, ...]
    fair_tithis: tuple[int, ...]
    good_weekdays: tuple[int, ...]
    fair_weekdays: tuple[int, ...]
    good_lagnas: tuple[int, ...]
    fair_lagnas: tuple[int, ...]
    # Where each list comes from.
    star_source: str
    tithi_source: str
    weekday_source: str
    lagna_source: str
    sun_signs: tuple[int, ...] = ALL_SIGNS
    lunar_months: tuple[int, ...] = ALL_MONTHS
    season_source: str = ""


# Most activities share these. Not used: the empty tithis 4, 9, 14 of both
# halves and the new Moon (MC 1.4, 1.34, KP p.184). Fair: 6, 8 and 12 of both
# halves (MC 1.36), the full Moon (KP p.168), the first tithi and the dark
# 11th to 13th (low groups in MC 1.4).
GOOD_TITHIS = (2, 3, 5, 7, 10, 11, 13, 16, 17, 18, 20, 22, 25)
FAIR_TITHIS = (1, 6, 8, 12, 15, 21, 23, 26, 27, 28)
TITHI_SOURCE = "Muhurta Chintamani 1.4, 1.34, 1.36"
# The signs good for all transactions (KP p.113).
TRADE_LAGNAS = (1, 2, 4, 6, 7)
# The source of the rising signs where the lists name none: all twelve are
# in the first list then, and a page says this instead of naming them.
NO_LAGNA_RULE = "the lists we read name no rising sign"

LISTS = {
    # A shop (MC 2.17). The fair stars are from MC 2.27 and 2.3.
    "business": Lists(
        good_stars=(0, 3, 4, 7, 11, 12, 13, 16, 20, 25, 26),
        fair_stars=(6, 14, 21, 22, 23),
        good_tithis=GOOD_TITHIS, fair_tithis=FAIR_TITHIS,
        # MC 2.17 leaves out Tuesday. The four benefic days: KP ch. 33.
        good_weekdays=(0, 2, 3, 4), fair_weekdays=(5, 6),
        # MC 2.17 leaves out Aquarius.
        good_lagnas=TRADE_LAGNAS, fair_lagnas=(0, 3, 5, 8, 9, 11),
        star_source="Muhurta Chintamani 2.17, 2.27",
        tithi_source=TITHI_SOURCE,
        weekday_source="Muhurta Chintamani 2.17",
        lagna_source="Kalaprakasika p.113",
    ),
    # A rented, older or repaired home (MC 13.2, with the stars of 13.1). It
    # fits more people than the rule for a new building, which is below. The
    # fair stars are from KP p.131.
    "home": Lists(
        good_stars=(3, 4, 7, 11, 13, 14, 16, 20, 22, 23, 25, 26),
        fair_stars=(6, 12, 21),
        # KP pp.130-131: the bright half and the first ten of the dark half.
        good_tithis=GOOD_TITHIS, fair_tithis=(1, 6, 8, 12, 15, 21, 23),
        good_weekdays=(0, 2, 3, 4), fair_weekdays=(5,),
        good_lagnas=(1, 4, 7, 10), fair_lagnas=(2, 5, 8, 11),
        star_source="Muhurta Chintamani 13.1-2",
        tithi_source="Kalaprakasika pp.130-131",
        weekday_source="Muhurta Chintamani 13.3-4",
        lagna_source="Muhurta Chintamani 13.1",
        lunar_months=(1, 2, 4, 7, 8, 10, 11),
        season_source="Muhurta Chintamani 13.2",
    ),
    # A newly built home (MC 13.1). Not an activity of its own: the report on
    # a home shows these dates too. Uttarayana: MC 5.26 and 13.1.
    "new home": Lists(
        good_stars=(3, 4, 11, 13, 16, 20, 25, 26),
        fair_stars=(6, 7, 12, 21, 23),
        good_tithis=GOOD_TITHIS, fair_tithis=(1, 6, 8, 12, 15, 21, 23),
        good_weekdays=(0, 2, 3, 4), fair_weekdays=(5,),
        good_lagnas=(1, 4, 7, 10), fair_lagnas=(2, 5, 8, 11),
        star_source="Muhurta Chintamani 13.1",
        tithi_source="Kalaprakasika pp.130-131",
        weekday_source="Muhurta Chintamani 13.3-4",
        lagna_source="Muhurta Chintamani 13.1",
        sun_signs=(9, 10, 11, 0, 1, 2), lunar_months=(1, 2, 10, 11),
        season_source="Muhurta Chintamani 13.1",
    ),
    # Mounting a horse or chariot, carried over to a car or a scooter: MC 2.18
    # with the verse of Vyavaharocchaya in its commentary Piyushadhara. The
    # fair stars are from KP p.134, which also lowers 11 and 16.
    "vehicle": Lists(
        good_stars=(0, 4, 6, 7, 12, 13, 14, 21, 22, 23, 26),
        fair_stars=(3, 11, 16, 20, 25),
        good_tithis=(2, 3, 5, 7, 10, 13, 17, 18, 20, 22, 25),
        fair_tithis=(1, 6, 8, 11, 12, 15, 16, 21, 23, 26, 27, 28),
        good_weekdays=(0, 2, 3, 4), fair_weekdays=(5, 6),
        good_lagnas=TRADE_LAGNAS, fair_lagnas=(0, 3, 5, 8, 9, 10, 11),
        star_source="Muhurta Chintamani 2.18",
        tithi_source="Kalaprakasika p.134",
        weekday_source="Kalaprakasika p.134",
        lagna_source="Kalaprakasika p.113",
    ),
    # Taking possession of land (KP p.112), carried over to the registration.
    # The fair stars are from MC 2.16.
    "property": Lists(
        good_stars=(0, 3, 4, 6, 7, 11, 12, 14, 16, 20, 21, 22, 23, 25),
        fair_stars=(13, 26),
        good_tithis=GOOD_TITHIS, fair_tithis=FAIR_TITHIS,
        # Friday rests on modern almanacs only.
        good_weekdays=(0, 2, 3, 5), fair_weekdays=(4,),
        good_lagnas=(1, 4, 7, 10), fair_lagnas=(0, 2, 3, 5, 6, 8, 9, 11),
        star_source="Kalaprakasika p.112",
        tithi_source=TITHI_SOURCE,
        weekday_source="Raman p.137 (modern)",
        lagna_source="Raman p.137 (modern)",
    ),
    # A treaty or alliance (MC 2.42), carried over to a written contract. It
    # names the tithis 8 and 12 as good. The fair stars are those that are in
    # both MC 2.17 and KP p.113, and Chitra (MC 2.7).
    "contract": Lists(
        good_stars=(7, 10, 16),
        fair_stars=(0, 3, 4, 11, 12, 13, 20, 25, 26),
        good_tithis=(
            2, 3, 5, 7, 8, 10, 11, 12, 13, 16, 17, 18, 20, 22, 23, 25, 27,
        ),
        fair_tithis=(1, 6, 15, 21, 26, 28),
        good_weekdays=(0, 2, 3, 4), fair_weekdays=(5, 6),
        good_lagnas=TRADE_LAGNAS, fair_lagnas=(0, 3, 5, 8, 9, 10, 11),
        star_source="Muhurta Chintamani 2.42",
        tithi_source="Muhurta Chintamani 2.42",
        weekday_source="Muhurta Chintamani 2.42",
        lagna_source="Kalaprakasika p.113",
    ),
    # MC 11.9 and KP p.140. Uttara Bhadrapada is our own addition to the fair
    # stars, next to the two other Uttaras.
    "journey": Lists(
        good_stars=(0, 4, 6, 7, 12, 16, 21, 22, 26),
        fair_stars=(3, 11, 13, 18, 20, 23, 25),
        good_tithis=(2, 3, 5, 7, 10, 11, 13, 17, 18, 20, 22, 25, 26, 28),
        fair_tithis=(16,),
        good_weekdays=(2, 3, 4), fair_weekdays=(0, 1, 5, 6),
        # MC 11.43-44 advise against Aquarius and Pisces.
        good_lagnas=(1, 3, 4, 6, 8), fair_lagnas=(0, 2, 5, 7, 9),
        star_source="Muhurta Chintamani 11.9",
        tithi_source="Muhurta Chintamani 11.9",
        weekday_source="Kalaprakasika p.140",
        lagna_source="Kalaprakasika p.140",
    ),
    # MC 5.38 and KP pp.53-55. Only what both books allow is used.
    "study": Lists(
        good_stars=(0, 4, 5, 6, 7, 12, 13, 14, 21, 22, 23),
        fair_stars=(3, 11, 16, 20, 25, 26),
        good_tithis=(2, 3, 5, 6, 10, 11, 12, 16, 17, 18, 20, 21, 25),
        fair_tithis=(1, 7, 13, 22, 26, 27, 28),
        good_weekdays=(2, 3, 4), fair_weekdays=(0, 6),
        good_lagnas=(2, 5, 8, 11), fair_lagnas=(0, 3, 6, 9),
        star_source="Muhurta Chintamani 5.38",
        tithi_source="Muhurta Chintamani 5.38",
        weekday_source="Kalaprakasika p.54",
        lagna_source="Kalaprakasika p.55",
    ),
    # MC 6.55 and KP ch. 14, which is stricter about the tithis. The season is
    # from MC 6.13.
    "wedding": Lists(
        good_stars=(3, 4, 9, 11, 12, 14, 16, 18, 20, 25, 26), fair_stars=(),
        good_tithis=(2, 3, 5, 7, 10, 11, 13, 17, 18, 20, 22),
        fair_tithis=(6, 8, 12, 15, 16, 21, 23),
        good_weekdays=(0, 2, 3, 4), fair_weekdays=(5, 6),
        good_lagnas=(2, 5, 6), fair_lagnas=(1, 3, 4, 8, 10),
        star_source="Muhurta Chintamani 6.55",
        tithi_source="Kalaprakasika ch.14",
        weekday_source="Muhurta Chintamani 6.55",
        lagna_source="Kalaprakasika ch.14",
        sun_signs=(0, 1, 2, 7, 9, 10), season_source="Muhurta Chintamani 6.13",
    ),
    # A naming ceremony, from the section on it in Dharma Sindhu (Kashinatha
    # Upadhyaya, 1790, in the English retelling of V. D. N. Rao). It names no
    # season. Only for the free page of dates, because the star that counts is
    # the child's and reports are for adults. The fair lists are what modern
    # almanacs add: Chitra, and every rising sign but the four movable ones.
    "naming": Lists(
        good_stars=(0, 3, 4, 6, 7, 11, 12, 14, 16, 20, 21, 22, 23, 25, 26),
        fair_stars=(13,),
        good_tithis=(2, 3, 5, 7, 10, 11, 13, 17, 18, 20, 22, 25, 26, 28),
        fair_tithis=(1, 16),
        good_weekdays=(0, 2, 3, 4), fair_weekdays=(),
        good_lagnas=(1, 4, 7), fair_lagnas=(2, 5, 8, 10, 11),
        star_source="Dharma Sindhu; Chitra from modern almanacs",
        tithi_source="Dharma Sindhu",
        weekday_source="Dharma Sindhu",
        lagna_source="Dharma Sindhu; the others from modern almanacs",
    ),
    # Taking up a job (naukri). Only for the free page of dates: nobody can
    # order a report for it. Hindi almanacs print the short list: the swift
    # and the gentle stars (as MC 2.2-2.8 sorts the stars) on a Wednesday,
    # Thursday, Friday or Sunday. We did not find the verse itself in the
    # editions we read, so this is almanac custom, not a verse. Monday and
    # the four fixed stars are what modern guides add. The lists we read name
    # no rising sign, so every sign is a first choice and none is preferred.
    "job": Lists(
        good_stars=(0, 4, 7, 12, 13, 16, 26),
        fair_stars=STAR_KINDS["fixed"],
        good_tithis=GOOD_TITHIS, fair_tithis=FAIR_TITHIS,
        good_weekdays=(2, 3, 4, 6), fair_weekdays=(0,),
        good_lagnas=ALL_SIGNS, fair_lagnas=(),
        star_source="almanac custom; the fixed stars from modern guides",
        tithi_source=TITHI_SOURCE,
        weekday_source="almanac custom; Monday from modern guides",
        lagna_source=NO_LAGNA_RULE,
    ),
}
HOME_KINDS = ("home", "new home")
NAMING = "naming"
JOB = "job"
# These have lists, but nobody can choose them for a report.
NOT_FOR_ORDERS = ("new home", NAMING, JOB)


# --- The rules for every activity ------------------------------------------

EMPTY_TITHIS = (4, 9, 14, 19, 24, 29)  # Rikta (MC 1.4, 1.34, KP p.184)
NEW_MOON_TITHI = 30
# Chaturmas: from the bright 11th tithi of Ashadha (Devshayani Ekadashi) to
# the bright 11th of Kartika (Devutthana Ekadashi), months from 0 (Chaitra).
CHATURMAS_FIRST, CHATURMAS_LAST = (3, 11), (7, 11)
VISHTI_HALVES = (8, 15, 22, 29, 36, 43, 50, 57)  # Bhadra (MC 1.34, 1.43)
FIXED_HALVES = (1, 58, 59, 60)  # Kimstughna and the others (KP ch. 33)

# How much of a yoga is left out, in sixtieths from its start (MC 1.34-35).
YOGA_LEFT_OUT = {
    1: 3, 6: 6, 9: 5, 10: 6, 13: 9, 15: 3, 17: 60, 19: 30, 27: 60,
}

# The nine taras, counted from the birth star (MC 4.11-13).
TARAS = (
    "Janma", "Sampat", "Vipat", "Kshema", "Pratyari", "Sadhaka", "Vadha",
    "Maitra", "Atimaitra",
)
GOOD_TARAS = (2, 4, 6, 8, 9)
# In the first round of nine stars these are closed. In the second round only
# one quarter of the star is: {tara: pada}. In the third they are open.
CLOSED_TARAS = {3: 1, 5: 4, 7: 3}
JOURNEY_TARAS = (1, 3, 5, 7)  # left out in every round (MC 11.8)

# The place of the Moon, counted from the birth Moon sign (MC 4.1-4).
GOOD_MOON = (1, 3, 6, 7, 10, 11)
GOOD_MOON_IF_BRIGHT = (2, 5, 9)  # in the bright half of the month
LOW_MOON = (4, 12)
CLOSED_MOON = 8  # Chandrashtama (KP ch. 33)

# Daylight is cut into eight parts. This is the part for Monday to Sunday.
# Yamaganda and Gulika: KP pp.175-176. Rahu Kaal: a footnote there and Raman
# p.199, so it is South Indian and modern practice.
DAY_PARTS = {
    "rahu": (2, 7, 5, 6, 4, 3, 8),
    "yamaganda": (4, 3, 2, 1, 7, 6, 5),
    "gulika": (6, 5, 4, 3, 2, 1, 7),
}
# Abhijit is the 8th of 15 parts of daylight (MC 6.52), not on Wednesday (6.54).
WEDNESDAY = 2

# Weekday and star that make a Siddhi yoga, for Monday to Sunday.
SARVARTHA_SIDDHI = (  # MC 1.28-29
    (3, 4, 7, 16, 21), (0, 2, 8, 25), (2, 3, 4, 12, 16), (0, 6, 7, 16, 26),
    (0, 6, 16, 21, 26), (3, 14, 21), (0, 7, 11, 12, 18, 20, 25),
)
AMRITA_SIDDHI = (4, 0, 16, 7, 26, 3, 12)  # KP p.206
AMRITA_NOT_ON_TITHI = (6, 7, 8, 9, 10, 11, 5)  # of either half (MC 1.20-21)

# Within this time of the Sun entering a sign nothing is begun (Raman p.30).
SANKRANTI_DAYS = 6.4 / 24  # 16 ghatis on each side
COMBUST_MARGIN = 3  # days before and after (MC 5.28, the smallest number)
# Jupiter in the first five quarters from Magha (MC 1.50-51).
JUPITER_IN_LEO = (120.0, 120.0 + 5 * 360 / 108)
ECLIPSE_BEFORE = 3  # days (MC 1.32)
ECLIPSE_AFTER = 7
JOURNEY_LOW_SUN = (3, 7, 11)  # MC 11.8, KP p.139

# The direction that a weekday does not favour for a journey (MC 11.10), for
# Monday to Sunday.
DIRECTIONS = ("East", "North", "North", "South", "West", "East", "West")

# Durmuhurtam: the daylight is cut into 15 muhurtas, the night into 15 more.
# For Monday to Sunday: (first muhurta, counted from 1 at sunrise, and how
# many muhurtas it lasts). Tuesday has one more at night, counted from
# sunset. Source: the weekday table named after the deities of the muhurtas
# (Sunday Aryaman 14; Monday Brahma 9 and Nirriti 12; Tuesday Pitri 4 and
# Agni, the 7th of the night; Wednesday Abhijit 8; Thursday Jala 6 and
# Nirriti 12; Friday Pitri 4 and Brahma 9; Saturday Shiva 1 and Sarpa 2), as
# printed by Drik Panchang for Vijayawada on 8 to 14 February 2027 (golden
# test in tests/test_durmuhurtam.py). PyJHora 5.0.6 uses another table for
# Tuesday night, Thursday and Friday. It never closes a window here; the
# report shows it.
DURMUHURTA_DAY = (
    ((9, 1), (12, 1)), ((4, 1),), ((8, 1),), ((6, 1), (12, 1)),
    ((4, 1), (9, 1)), ((1, 2),), ((14, 1),),
)
DURMUHURTA_NIGHT = {1: (7, 1)}  # Tuesday, the 7th muhurta of the night
MUHURTAS = 15

# Varjyam (also called tyajya or vishaghati): where it begins inside each
# star, Ashwini to Revati, in ghatis. A star is counted as 60 ghatis of its
# real length, and Varjyam lasts 4 of them. Mula has two. Source: printed
# panchang convention; PyJHora has the same numbers.
VARJYAM_GHATIS = (
    (50,), (24,), (30,), (40,), (14,), (21,), (30,), (20,), (32,), (30,),
    (20,), (18,), (21,), (20,), (14,), (14,), (10,), (14,), (20, 56), (24,),
    (20,), (10,), (10,), (18,), (16,), (24,), (30,),
)
STAR_GHATIS = 60
VARJYAM_LENGTH = 4  # ghatis

# --- Points. All of them are our own choice ---------------------------------
STAR_POINTS = {"good": 30, "fair": 15, "none": 0}
LAGNA_POINTS = {"good": 20, "fair": 10, "none": 0}
WEEKDAY_POINTS = {"good": 10, "fair": 4, "none": 0}
TITHI_POINTS = {"good": 10, "fair": 4, "none": 0}
TARA_MOST = 10
TARA_LOW = 4
MOON_MOST = 10
MOON_LOW = 3
HELPER_POINTS = 4  # Jupiter, Venus or Mercury in 1, 4, 7 or 10 (KP p.198)
EMPTY_EIGHTH_POINTS = 3  # no planet in the 8th house (MC 2.44, KP p.132)
BIRTH_LAGNA_POINTS = 3  # lagna 3, 6, 10 or 11 from birth (MC 2.44)
EXTRA_POINTS = 3
SMALL_MINUS = 5
LARGE_MINUS = 10

# How far a compromise is from the books. Our own order: the season weighs more
# than the star, and the star more than the weekday, tithi or lagna.
BREAK_WEIGHTS = {
    "sun_sign": 4, "lunar_month": 4, "extra_month": 4, "combust": 4,
    "near_eclipse": 4, "sunless": 4, "chaturmas": 4,
    "star": 2, "journey_tara": 2,
    "birth_star": 2, "moon_place": 2, "partner_star": 2,
    "partner_place": 2, "siddhi": 2, "weekday": 1, "tithi": 1,
    "lagna": 1, "birth_lagna": 1, "points": 1,
}


# --- What goes in and what comes out ---------------------------------------

@dataclass(frozen=True)
class Person:
    """What the search needs to know about the person."""

    star: int  # the birth star, 0 to 26
    moon_sign: int  # 0 to 11
    lagna: int  # 0 to 11
    # Only for a wedding: the other one of the couple. The points stay those
    # of the person; the partner's star and Moon open or close a time.
    partner: "Person | None" = None


@dataclass(frozen=True)
class Place:
    """Where the activity begins."""

    latitude: float
    longitude: float
    zone: str  # such as "Asia/Kolkata"
    name: str = ""


@dataclass(frozen=True)
class Piece:
    """A part of one day in which nothing changes. Times are Julian days."""

    start: float
    end: float
    half: int  # 1 to 60: the half tithi, which is the karana
    tithi: int  # 1 to 30
    yoga: int  # 1 to 27
    yoga_left_out: bool
    star: int  # 0 to 26
    pada: int  # 1 to 4
    moon_sign: int
    sun_sign: int
    lagna: int
    houses: tuple[int, ...]  # of the nine planets, counted from the lagna
    eighth: int  # 1 to 8, which part of the daylight
    fifteenth: int  # 1 to 15
    near_sankranti: bool
    month: int  # the lunar month that ends with the new Moon
    full_moon_month: int  # the same, if months end with the full Moon
    extra_month: bool


@dataclass(frozen=True)
class Day:
    """One date in one place, from sunrise to sunset."""

    day: date
    weekday: int  # 0 is Monday
    sunrise: float
    sunset: float
    has_sun: bool  # False if sunrise and sunset only stand in
    pieces: tuple[Piece, ...]
    combust: tuple[str, ...]  # Jupiter, Venus or both
    jupiter_in_leo: bool
    eclipse: str  # "", "day" or "near"


@dataclass(frozen=True)
class Part:
    """One part of the score."""

    key: str
    points: int
    most: int


@dataclass(frozen=True)
class Judgement:
    """What the rules say about one piece of a day."""

    closed: tuple[str, ...]
    hours: tuple[str, ...]
    breaks: tuple[str, ...]
    parts: tuple[Part, ...]  # the seven parts of 100 points
    extras: tuple[tuple[str, int], ...]  # ("abhijit", 3) or ("karana", -5)
    score: int
    tara: int  # 1 to 9
    cycle: int  # 1 to 3
    moon_place: int  # 1 to 12, from the birth Moon sign


@dataclass(frozen=True)
class Window:
    """Some time on one day that can be offered."""

    start: datetime  # in the time zone of the place
    end: datetime
    score: int  # the lowest of its pieces
    lagna: int
    piece: Piece  # the one with the lowest score
    judgement: Judgement  # of that piece
    pieces: tuple[Piece, ...]
    breaks: tuple[str, ...]  # empty if every rule is kept

    @property
    def minutes(self) -> int:
        """Its length in minutes."""
        return round((self.end - self.start) / timedelta(minutes=1))


@dataclass(frozen=True)
class DayResult:
    """One date with what was found on it."""

    day: Day
    windows: tuple[Window, ...]  # that keep every rule, the best one first
    compromise: Window | None  # only if there are no such windows
    # The share of the daylight that each general rule closes, 0 to 1.
    closed: tuple[tuple[str, float], ...]
    is_closed: bool  # True if the general rules close the whole daylight
    # The best window that keeps every rule and begins before noon, if any.
    morning: Window | None = None

    @property
    def score(self) -> int:
        """The points of the best window, or 0 without one."""
        if self.windows:
            return self.windows[0].score
        return 0


@dataclass(frozen=True)
class Choice:
    """One of the ten dates."""

    result: DayResult
    windows: tuple[Window, ...]

    @property
    def best(self) -> Window:
        """Its best window."""
        return self.windows[0]

    @property
    def is_compromise(self) -> bool:
        """True if one of the activity's own lists is not kept."""
        return bool(self.best.breaks)


@dataclass(frozen=True)
class Search:
    """The result for one activity, one person and one place."""

    activity: str
    person: Person
    place: Place
    days: tuple[DayResult, ...]
    choices: tuple[Choice, ...]  # at most ten, the best one first
    standard: int  # how many dates keep every rule with 50 points or more

    @property
    def to_leave_out(self) -> list[DayResult]:
        """The dates on which the general rules leave no time at all."""
        found = []
        for result in self.days:
            if result.is_closed and not result.windows:
                found.append(result)
        return found


def person_of(chart: Chart) -> Person:
    """Takes a birth chart. Gives its birth star, Moon sign and lagna."""
    moon = chart.planets["Moon"].point
    return Person(
        moon.nakshatra_index, moon.sign_index, chart.lagna.point.sign_index
    )


def check_activity(activity: str) -> None:
    """Raises ValueError for anything that is not offered."""
    if activity not in ACTIVITIES:
        raise ValueError(
            f"No dates are offered for {activity!r}. {MEDICAL_NOTE}"
        )


def level_of(score: int) -> str:
    """Takes points. Gives "strong", "good", "usable" or "low"."""
    if score >= STRONG_FROM:
        return "strong"
    if score >= GOOD_FROM:
        return "good"
    if score >= USABLE_FROM:
        return "usable"
    return "low"


# --- Small rules, also used by the report ----------------------------------

def level_in(value: int, good: tuple, fair: tuple) -> str:
    """Takes a value and two lists. Gives "good", "fair" or "none"."""
    if value in good:
        return "good"
    if value in fair:
        return "fair"
    return "none"


def tara_of(birth_star: int, star: int) -> tuple[int, int]:
    """Takes two stars. Gives the tara, 1 to 9, and the round, 1 to 3."""
    number = (star - birth_star) % 27
    return number % 9 + 1, number // 9 + 1


def tara_is_closed(tara: int, cycle: int, pada: int) -> bool:
    """True if this tara is not used for any activity (MC 4.13)."""
    if tara not in CLOSED_TARAS or cycle == 3:
        return False
    if cycle == 1:
        return True
    return CLOSED_TARAS[tara] == pada


def tara_points(tara: int) -> int:
    """Takes a tara that is not closed. Gives its points."""
    if tara in GOOD_TARAS:
        return TARA_MOST
    return TARA_LOW


def moon_points(place: int, tithi: int) -> int:
    """Takes the Moon's place from the birth Moon, and the tithi.

    Gives the points. The 8th place is closed and has none.
    """
    if place in GOOD_MOON:
        return MOON_MOST
    if place in GOOD_MOON_IF_BRIGHT:
        if tithi <= 15:
            return MOON_MOST
        return MOON_LOW
    return 0


def siddhi_of(weekday: int, star: int, tithi: int) -> str:
    """Gives "Amrita Siddhi", "Sarvartha Siddhi" or "" for a day and star."""
    if AMRITA_SIDDHI[weekday] == star:
        if (tithi - 1) % 15 + 1 == AMRITA_NOT_ON_TITHI[weekday]:
            return ""
        return "Amrita Siddhi"
    if star in SARVARTHA_SIDDHI[weekday]:
        return "Sarvartha Siddhi"
    return ""


def part_times(day: Day, name: str) -> tuple[float, float]:
    """Takes a day and "rahu", "yamaganda" or "gulika". Gives start and end."""
    part = DAY_PARTS[name][day.weekday]
    length = (day.sunset - day.sunrise) / 8
    return day.sunrise + (part - 1) * length, day.sunrise + part * length


def abhijit_times(day: Day) -> tuple[float, float]:
    """Takes a day. Gives the start and end of its 8th of 15 parts."""
    length = (day.sunset - day.sunrise) / 15
    return day.sunrise + 7 * length, day.sunrise + 8 * length


def durmuhurta_times(
    weekday: int, sunrise: float, sunset: float, next_sunrise: float
) -> list[tuple[float, float]]:
    """Takes a weekday (0 is Monday), its sunrise and sunset, and the next
    sunrise. Gives the start and end of each Durmuhurtam, the day ones
    first. The times are in the unit of the input (Julian days or hours).
    """
    spans = []
    day_part = (sunset - sunrise) / MUHURTAS
    for first, count in DURMUHURTA_DAY[weekday]:
        start = sunrise + (first - 1) * day_part
        spans.append((start, start + count * day_part))
    if weekday in DURMUHURTA_NIGHT:
        first, count = DURMUHURTA_NIGHT[weekday]
        night_part = (next_sunrise - sunset) / MUHURTAS
        start = sunset + (first - 1) * night_part
        spans.append((start, start + count * night_part))
    return spans


def durmuhurtam_spans(place: Place, day: Day) -> list[tuple[float, float]]:
    """Takes a place and one of its days. Gives its Durmuhurtams as Julian
    days, the night one of a Tuesday last.
    """
    next_sunrise, _, _ = daylight(place, day.day + timedelta(days=1))
    return durmuhurta_times(
        day.weekday, day.sunrise, day.sunset, next_sunrise
    )


def varjyam_of(star: int, start: float, end: float) -> list[tuple]:
    """Takes a star and when the Moon enters and leaves it. Gives each of its
    Varjyams as (star, start, end), scaled to the real length of the star.
    """
    length = end - start
    spans = []
    for ghatis in VARJYAM_GHATIS[star]:
        begin = start + length * ghatis / STAR_GHATIS
        spans.append((
            star, begin, begin + length * VARJYAM_LENGTH / STAR_GHATIS,
        ))
    return spans


@lru_cache(maxsize=50)
def varjyam_spans(start: float, end: float) -> tuple[tuple, ...]:
    """Takes two Julian days. Gives every Varjyam that overlaps them, as
    (star, start, end), in order.

    A star that began on the day before can carry its Varjyam into the day,
    so the stars are read from two days earlier on.
    """
    visits = star_visits(start - 2, end + 2)
    found = []
    # The first and the last visit are cut off at the edges, so their
    # lengths are not real.
    for star, entered, left in visits[1:-1]:
        for span in varjyam_of(star, entered, left):
            if span[2] > start and span[1] < end:
                found.append(span)
    return tuple(sorted(found, key=lambda span: span[1]))


def clear_part(
    window: "Window", spans: list[tuple[float, float]], zone: str
) -> tuple[datetime, datetime]:
    """Takes a window and spans of Julian days, such as Durmuhurtam and
    Varjyam. Gives the longest part of the window outside all of them, in
    full minutes of the local clock. Start and end are equal if nothing is
    left.
    """
    start = ephemeris.julian_day(window.start.astimezone(timezone.utc))
    end = ephemeris.julian_day(window.end.astimezone(timezone.utc))
    parts = [(start, end)]
    for left_out_start, left_out_end in sorted(spans):
        cut = []
        for first, last in parts:
            if left_out_end <= first or left_out_start >= last:
                cut.append((first, last))
                continue
            if left_out_start > first:
                cut.append((first, left_out_start))
            if left_out_end < last:
                cut.append((left_out_end, last))
        parts = cut
    best = None
    for first, last in parts:
        rounded = full_minutes(first, last, zone)
        # An edge that was not cut keeps the window's own clock time.
        if first == start:
            rounded = (window.start, rounded[1])
        if last == end:
            rounded = (rounded[0], window.end)
        if rounded[1] <= rounded[0]:
            continue
        if best is None or rounded[1] - rounded[0] > best[1] - best[0]:
            best = rounded
    if best is None:
        return window.start, window.start
    return best


def local_time(julian_day: float, zone: str) -> datetime:
    """Takes a Julian day and a time zone. Gives the local time."""
    moment = ephemeris.moment_from_julian_day(julian_day)
    return moment.astimezone(ZoneInfo(zone))


# --- The sky, the same for everybody ---------------------------------------

def changes(
    state: Callable[[float], object], start: float, end: float, step: float
) -> list[float]:
    """Takes a function that gives the state at a Julian day, and a time span.

    Gives the moments at which the state changes, to the second. A state must
    not come back within one step.
    """
    found = []
    day = start
    current = state(day)
    while day < end:
        next_day = min(day + step, end)
        next_state = state(next_day)
        if next_state == current:
            day = next_day
            continue
        before = day
        after = next_day
        while after - before > SECOND:
            middle = (before + after) / 2
            if state(middle) == current:
                before = middle
            else:
                after = middle
        found.append(after)
        # There may be one more change before the end of this step.
        day = after
        current = state(after)
    return found


def yoga_is_left_out(sun: float, moon: float) -> bool:
    """Takes two longitudes. True in the part of a yoga that is not used."""
    size = 360 / 27
    total = (sun + moon) % 360
    sixtieths = (total % size) / size * 60
    return sixtieths < YOGA_LEFT_OUT.get(yoga_number(sun, moon), 0)


def panchang_state(julian_day: float) -> tuple:
    """Gives the half tithi, the yoga with its part, and the Moon's quarter."""
    sun = ephemeris.sidereal_longitude(julian_day, "Sun")
    moon = ephemeris.sidereal_longitude(julian_day, "Moon")
    return (
        karana_number(sun, moon), yoga_number(sun, moon),
        yoga_is_left_out(sun, moon), int(moon * 108 / 360),
    )


@lru_cache(maxsize=48)
def panchang_changes(year: int, month: int) -> tuple[float, ...]:
    """Takes a month in UTC. Gives all changes of panchang_state in it.

    It is the same for every place, so it is worked out once and kept.
    """
    start = ephemeris.julian_day(datetime(year, month, 1))
    if month == 12:
        end = ephemeris.julian_day(datetime(year + 1, 1, 1))
    else:
        end = ephemeris.julian_day(datetime(year, month + 1, 1))
    return tuple(changes(panchang_state, start, end, 0.25))


def panchang_changes_between(start: float, end: float) -> list[float]:
    """Takes two Julian days. Gives the changes of the panchang between them.

    A month in the middle counts too: from 29 December, 34 days end in
    February.
    """
    first = ephemeris.moment_from_julian_day(start)
    last = ephemeris.moment_from_julian_day(end)
    found = []
    for number in range(
        first.year * 12 + first.month - 1, last.year * 12 + last.month
    ):
        for moment in panchang_changes(number // 12, number % 12 + 1):
            if start < moment < end:
                found.append(moment)
    return found


def next_change(julian_day: float, part: int) -> float:
    """Takes a moment and a part of panchang_state. Gives when it next changes.

    Part 0 is the karana, 1 the yoga and 3 the quarter of the Moon's star.
    """
    current = panchang_state(julian_day)[part]
    for moment in panchang_changes_between(julian_day, julian_day + 5):
        if panchang_state(moment + SECOND)[part] != current:
            return moment
    raise ephemeris.EphemerisError("The Moon does not move")


def end_of_tithi(piece: Piece) -> float:
    """Takes a piece of a day. Gives the end of its tithi."""
    end = next_change(piece.start + SECOND, 0)
    if piece.half % 2 == 1:  # the first half, so one more karana follows
        end = next_change(end + SECOND, 0)
    return end


def end_of_star(piece: Piece) -> float:
    """Takes a piece of a day. Gives when the Moon leaves its star."""
    end = next_change(piece.start + SECOND, 3)
    for _ in range(4 - piece.pada):
        end = next_change(end + SECOND, 3)
    return end


def star_visits(start: float, end: float) -> list[tuple[int, float, float]]:
    """Takes two Julian days. Gives the Moon's stars between them.

    Each is (star, when the Moon enters it, when it leaves). The first one
    begins at "start" and the last one stops at "end".
    """
    def star_at(julian_day: float) -> int:
        """Gives the Moon's star at a moment."""
        moon = ephemeris.sidereal_longitude(julian_day, "Moon")
        return int(moon * 27 / 360) % 27

    visits = []
    since = start
    for moment in changes(star_at, start, end, 0.25):
        visits.append((star_at((since + moment) / 2), since, moment))
        since = moment
    if end > since:
        visits.append((star_at((since + end) / 2), since, end))
    return visits


def lunar_month(moment: datetime, tithi: int) -> tuple[int, int, bool]:
    """Takes a moment and its tithi. Gives two lunar months and True or False.

    The first month is counted from new Moon to new Moon, the second from full
    Moon to full Moon. They differ in the dark half. The last value is True in
    an extra month, when the Sun enters no sign between two new Moons.
    """
    near = []
    for moon in sky.moon_days(
        moment - timedelta(days=32), moment + timedelta(days=32)
    ):
        if moon.kind == sky.NEW_MOON:
            near.append(moon)
    before = None
    after = None
    for moon in near:
        if moon.moment <= moment:
            before = moon
        elif after is None:
            after = moon
    month = (before.sign_index + 1) % 12
    is_extra = before.sign_index == after.sign_index
    if tithi > 15:
        return month, (month + 1) % 12, is_extra
    return month, month, is_extra


@lru_cache(maxsize=500)
def combust_near(day: date) -> tuple[str, ...]:
    """Takes a date. Gives the planets, out of Jupiter and Venus, that are too
    close to the Sun on it or up to three days before or after.
    """
    noon = ephemeris.julian_day(datetime(day.year, day.month, day.day, 12))
    found = []
    for planet in ("Jupiter", "Venus"):
        for shift in (-COMBUST_MARGIN, 0, COMBUST_MARGIN):
            sun = ephemeris.sidereal_longitude(noon + shift, "Sun")
            place, speed = ephemeris.longitude_and_speed(noon + shift, planet)
            limit = COMBUST_WITHIN[planet]
            if speed < 0:
                limit = COMBUST_WITHIN_RETROGRADE.get(planet, limit)
            if degrees_apart(place, sun) <= limit and planet not in found:
                found.append(planet)
    return tuple(found)


@lru_cache(maxsize=200)
def eclipses_seen(
    start: float, latitude: float, longitude: float
) -> tuple[tuple[str, float], ...]:
    """Takes a Julian day and a place. Gives the eclipses of the next 110 days.

    Each is ("solar" or "lunar", the Julian day of its middle). Only those that
    can be seen from the place count, and none that is only a faint shade on
    the Moon (penumbral). This is modern practice.
    """
    found = []
    place = (longitude, latitude, 0.0)
    for kind, search in (
        ("solar", swe.sol_eclipse_when_loc),
        ("lunar", swe.lun_eclipse_when_loc),
    ):
        day = start
        while day < start + 110:
            # ephemeris.py keeps the settings of the library behind this lock.
            with ephemeris._lock:
                ephemeris._prepare()
                flags, times = search(day, place)[:2]
            middle = times[0]
            if not start <= middle < start + 110:
                break
            if not flags & swe.ECL_PENUMBRAL:
                found.append((kind, middle))
            day = middle + 10
    return tuple(found)


# --- One day in one place ---------------------------------------------------

@lru_cache(maxsize=200)
def lagna_changes(
    latitude: float, longitude: float, first: float
) -> tuple[float, ...]:
    """Takes a place and a Julian day. Gives when the lagna changes its sign.

    The answer covers one turn of the sky from that moment on. Each change
    comes again after one SIDEREAL_DAY, to the second for some months.
    """
    def lagna_sign(julian_day: float) -> int:
        """Gives the rising sign at a moment."""
        rising = ephemeris.sidereal_positions(
            julian_day, latitude, longitude, "mean"
        )[1]
        return int(rising // 30) % 12

    return tuple(changes(lagna_sign, first, first + SIDEREAL_DAY, 1 / 96))


def lagna_changes_between(place: Place, start: float, end: float) -> list:
    """Takes a place and some hours. Gives the lagna changes in them."""
    # One base day for 64 days, so that the search is short and still exact.
    first = start // 64 * 64
    found = []
    for moment in lagna_changes(place.latitude, place.longitude, first):
        turns = int((start - moment) // SIDEREAL_DAY)
        for turn in (turns, turns + 1, turns + 2):
            shifted = moment + turn * SIDEREAL_DAY
            if start < shifted < end:
                found.append(shifted)
    return found


def clock_moment(place: Place, day: date, hour: int) -> float:
    """Takes a place, a date and an hour of its clock. Gives the Julian day."""
    local = datetime.combine(day, time(hour), ZoneInfo(place.zone))
    return ephemeris.julian_day(local.astimezone(timezone.utc))


def daylight(place: Place, day: date) -> tuple[float, float, bool]:
    """Takes a place and a date. Gives sunrise, sunset and True.

    Without a sunrise or a sunset it gives the stand-in hours and False.
    """
    midnight = clock_moment(place, day, 0)
    next_midnight = clock_moment(place, day + timedelta(days=1), 0)
    sunrise, _ = ephemeris.sunrise_and_sunset(
        midnight, next_midnight, place.latitude, place.longitude
    )
    if sunrise is not None:
        # Far north the Sun can set after midnight, so the search starts at
        # the sunrise.
        _, sunset = ephemeris.sunrise_and_sunset(
            sunrise + SECOND, sunrise + 1, place.latitude, place.longitude
        )
        if sunset is not None:
            return sunrise, sunset, True
    return (
        clock_moment(place, day, STAND_IN_DAY[0]),
        clock_moment(place, day, STAND_IN_DAY[1]), False,
    )


def sankrantis_near(start: float, end: float) -> list[float]:
    """Takes some hours. Gives when the Sun enters a sign near them."""
    moments = []
    for change in sky.sign_changes(
        "Sun", ephemeris.moment_from_julian_day(start - 1),
        ephemeris.moment_from_julian_day(end + 1),
    ):
        moments.append(ephemeris.julian_day(change.moment))
    return moments


def cut_points(place: Place, sunrise: float, sunset: float) -> list[float]:
    """Takes a day. Gives all moments at which something changes, in order."""
    length = sunset - sunrise
    cuts = [sunrise, sunset]
    for part in range(1, 8):
        cuts.append(sunrise + length * part / 8)
    for part in (7, 8):  # Abhijit, and the end of the forenoon
        cuts.append(sunrise + length * part / 15)
    cuts.extend(panchang_changes_between(sunrise, sunset))
    cuts.extend(lagna_changes_between(place, sunrise, sunset))
    for moment in sankrantis_near(sunrise, sunset):
        cuts.extend((
            moment - SANKRANTI_DAYS, moment, moment + SANKRANTI_DAYS,
        ))
    for planet in PLANET_NAMES[2:]:  # the Sun and the Moon are in already
        for change in sky.sign_changes(
            planet, ephemeris.moment_from_julian_day(sunrise),
            ephemeris.moment_from_julian_day(sunset),
        ):
            cuts.append(ephemeris.julian_day(change.moment))
    inside = []
    for moment in sorted(cuts):
        if sunrise <= moment <= sunset:
            inside.append(moment)
    return inside


def read_piece(
    place: Place, start: float, end: float, sunrise: float, sunset: float,
    sankrantis: list[float],
) -> Piece:
    """Takes a part of a day in which nothing changes. Reads its middle."""
    middle = (start + end) / 2
    _, rising, planets = ephemeris.sidereal_positions(
        middle, place.latitude, place.longitude, "mean"
    )
    sun = planets["Sun"][0]
    moon = planets["Moon"][0]
    lagna = int(rising // 30) % 12
    houses = []
    for name in PLANET_NAMES:
        houses.append(count_houses(lagna, int(planets[name][0] // 30) % 12))
    half = karana_number(sun, moon)
    tithi = (half + 1) // 2
    quarter = int(moon * 108 / 360) % 108
    month, full_moon_month, is_extra = lunar_month(
        ephemeris.moment_from_julian_day(middle), tithi
    )
    near_sankranti = False
    for moment in sankrantis:
        if abs(middle - moment) < SANKRANTI_DAYS:
            near_sankranti = True
    share = (middle - sunrise) / (sunset - sunrise)
    return Piece(
        start=start, end=end, half=half, tithi=tithi,
        yoga=yoga_number(sun, moon),
        yoga_left_out=yoga_is_left_out(sun, moon),
        star=quarter // 4, pada=quarter % 4 + 1, moon_sign=quarter // 9,
        sun_sign=int(sun // 30) % 12, lagna=lagna, houses=tuple(houses),
        eighth=int(share * 8) + 1, fifteenth=int(share * 15) + 1,
        near_sankranti=near_sankranti, month=month,
        full_moon_month=full_moon_month, extra_month=is_extra,
    )


def eclipse_state(place: Place, day: date, sunrise: float) -> str:
    """Takes a day. Gives "day" on an eclipse, "near" around one, or ""."""
    state = ""
    first = sunrise // 64 * 64 - 10
    for _, middle in eclipses_seen(first, place.latitude, place.longitude):
        if sunrise <= middle < sunrise + 1:
            return "day"
        eclipse_day = local_time(middle, place.zone).date()
        distance = (day - eclipse_day).days
        if -ECLIPSE_BEFORE <= distance <= ECLIPSE_AFTER:
            state = "near"
    return state


@lru_cache(maxsize=1000)
def read_day(place: Place, day: date) -> Day:
    """Takes a place and a date. Gives the day, cut into its pieces.

    It depends on no person and no activity, so it is kept for the next
    buyer in the same city.
    """
    sunrise, sunset, has_sun = daylight(place, day)
    cuts = cut_points(place, sunrise, sunset)
    sankrantis = sankrantis_near(sunrise, sunset)
    pieces = []
    for start, end in zip(cuts, cuts[1:]):
        if end - start > 2 * SECOND:
            pieces.append(read_piece(
                place, start, end, sunrise, sunset, sankrantis
            ))
    noon = (sunrise + sunset) / 2
    jupiter = ephemeris.sidereal_longitude(noon, "Jupiter")
    return Day(
        day=day, weekday=day.weekday(), sunrise=sunrise, sunset=sunset,
        has_sun=has_sun, pieces=tuple(pieces), combust=combust_near(day),
        jupiter_in_leo=JUPITER_IN_LEO[0] <= jupiter < JUPITER_IN_LEO[1],
        eclipse=eclipse_state(place, day, sunrise),
    )


# --- Judging one piece ------------------------------------------------------

def closed_by(person: Person, day: Day, piece: Piece) -> list[str]:
    """Gives the general rules that close this time for every activity."""
    found = []
    if piece.tithi in EMPTY_TITHIS:
        found.append("empty_tithi")
    if piece.tithi == NEW_MOON_TITHI:
        found.append("new_moon")
    if piece.half in VISHTI_HALVES:
        found.append("vishti")
    if piece.yoga_left_out:
        found.append("yoga")
    tara, cycle = tara_of(person.star, piece.star)
    if tara_is_closed(tara, cycle, piece.pada):
        found.append("tara")
    if count_houses(person.moon_sign, piece.moon_sign) == CLOSED_MOON:
        found.append("moon")
    if person.partner is not None:  # both people (MC 6.12)
        other = person.partner
        tara, cycle = tara_of(other.star, piece.star)
        if tara_is_closed(tara, cycle, piece.pada):
            found.append("partner_tara")
        if count_houses(other.moon_sign, piece.moon_sign) == CLOSED_MOON:
            found.append("partner_moon")
    if piece.near_sankranti:
        found.append("sankranti")
    if day.eclipse == "day":
        found.append("eclipse")
    return found


def hours_left_out(day: Day, piece: Piece) -> list[str]:
    """Gives which of Rahu Kaal, Yamaganda and Gulika the piece lies in."""
    found = []
    for name, parts in DAY_PARTS.items():
        if piece.eighth == parts[day.weekday]:
            found.append(name)
    return found


def in_chaturmas(month: int, tithi: int) -> bool:
    """Takes a lunar month from new Moon to new Moon and a tithi. True in the
    four months in which almanacs list no wedding. This is a custom. The
    Sun's signs alone leave a few days of July and November open."""
    return CHATURMAS_FIRST <= (month, tithi) < CHATURMAS_LAST


def season_breaks(activity: str, day: Day, piece: Piece) -> list[str]:
    """Gives the rules about the season that the activity does not keep."""
    lists = LISTS[activity]
    found = []
    if piece.sun_sign not in lists.sun_signs:
        found.append("sun_sign")
    if activity == "wedding" and in_chaturmas(piece.month, piece.tithi):
        found.append("chaturmas")
    in_months = (
        piece.month in lists.lunar_months
        or piece.full_moon_month in lists.lunar_months
    )
    # Chaitra, counted to the full Moon, is never used for a home (MC 13.3-4).
    if activity in HOME_KINDS and piece.full_moon_month == 0:
        in_months = False
    if not in_months:
        found.append("lunar_month")
    # Jupiter or Venus combust: MC 1.46-47 and 5.26. The extra month: MC 1.34
    # and 1.47. Days around an eclipse: MC 1.32.
    if activity in ("new home", "wedding") and day.combust:
        found.append("combust")
    if activity in (*HOME_KINDS, "wedding"):
        if piece.extra_month:
            found.append("extra_month")
        if day.eclipse == "near":
            found.append("near_eclipse")
    return found


def list_breaks(
    activity: str, person: Person, day: Day, piece: Piece
) -> list[str]:
    """Gives the activity's own rules that are not kept in this piece."""
    lists = LISTS[activity]
    found = []
    if not day.has_sun:
        found.append("sunless")
    found.extend(season_breaks(activity, day, piece))
    levels = {
        "star": level_in(piece.star, lists.good_stars, lists.fair_stars),
        "weekday": level_in(
            day.weekday, lists.good_weekdays, lists.fair_weekdays
        ),
        "tithi": level_in(piece.tithi, lists.good_tithis, lists.fair_tithis),
        "lagna": level_in(piece.lagna, lists.good_lagnas, lists.fair_lagnas),
    }
    for name, level in levels.items():
        if level == "none":
            found.append(name)

    tara, cycle = tara_of(person.star, piece.star)
    if activity in (*HOME_KINDS, "journey"):
        # The 8th sign from birth does not rise then (MC 13.3-4, 11.45).
        for birth_sign in (person.moon_sign, person.lagna):
            if count_houses(birth_sign, piece.lagna) == 8:
                if "birth_lagna" not in found:
                    found.append("birth_lagna")
    if activity == "journey":
        if tara in JOURNEY_TARAS:
            found.append("journey_tara")
        if day.weekday == 5 and piece.star == 3:  # MC 1.22
            found.append("siddhi")
    if activity == "wedding":
        # For a first-born son or daughter (MC 6.14). We do not ask, so the
        # strict rule is used for everybody.
        if tara == 1 and cycle == 1:
            found.append("birth_star")
        if count_houses(person.moon_sign, piece.moon_sign) in LOW_MOON:
            found.append("moon_place")  # MC 6.12, commentaries
        if person.partner is not None:
            other = person.partner
            if tara_of(other.star, piece.star) == (1, 1):
                found.append("partner_star")
            if count_houses(other.moon_sign, piece.moon_sign) in LOW_MOON:
                found.append("partner_place")
    return found


def score_parts(
    activity: str, person: Person, day: Day, piece: Piece
) -> list[Part]:
    """Gives the parts of the 100 points for this piece."""
    lists = LISTS[activity]
    star = level_in(piece.star, lists.good_stars, lists.fair_stars)
    lagna = level_in(piece.lagna, lists.good_lagnas, lists.fair_lagnas)
    weekday = level_in(day.weekday, lists.good_weekdays, lists.fair_weekdays)
    tithi = level_in(piece.tithi, lists.good_tithis, lists.fair_tithis)
    tara, _ = tara_of(person.star, piece.star)
    moon_place = count_houses(person.moon_sign, piece.moon_sign)

    helper = 0
    for name in ("Jupiter", "Venus", "Mercury"):
        if piece.houses[PLANET_NAMES.index(name)] in (1, 4, 7, 10):
            helper = HELPER_POINTS
    eighth = EMPTY_EIGHTH_POINTS
    if 8 in piece.houses:
        eighth = 0
    from_birth = 0
    for birth_sign in (person.moon_sign, person.lagna):
        if count_houses(birth_sign, piece.lagna) in (3, 6, 10, 11):
            from_birth = BIRTH_LAGNA_POINTS
    return [
        Part("star", STAR_POINTS[star], STAR_POINTS["good"]),
        Part("lagna", LAGNA_POINTS[lagna], LAGNA_POINTS["good"]),
        Part("weekday", WEEKDAY_POINTS[weekday], WEEKDAY_POINTS["good"]),
        Part("tithi", TITHI_POINTS[tithi], TITHI_POINTS["good"]),
        Part("tara", tara_points(tara), TARA_MOST),
        Part("moon", moon_points(moon_place, piece.tithi), MOON_MOST),
        Part("helper", helper, HELPER_POINTS),
        Part("eighth", eighth, EMPTY_EIGHTH_POINTS),
        Part("from_birth", from_birth, BIRTH_LAGNA_POINTS),
    ]


def special_extra(activity: str, piece: Piece) -> str:
    """Gives the plus that only this activity has, or ""."""
    moon = piece.houses[PLANET_NAMES.index("Moon")]
    venus = piece.houses[PLANET_NAMES.index("Venus")]
    if activity == "business":  # MC 2.17
        if venus == 1:
            return "venus_rising"
        if moon == 1:
            return "moon_rising"
    if activity == "contract":  # MC 2.42
        if venus == 1:
            return "venus_rising"
        if venus == 7:
            return "venus_opposite"
        if karana_name(piece.half) == "Taitila":
            return "taitila"
    if activity in (*HOME_KINDS, "study"):  # KP pp.130 and 55
        if piece.fifteenth <= 8:
            return "forenoon"
    return ""


def small_changes(
    activity: str, day: Day, piece: Piece
) -> list[tuple[str, int]]:
    """Gives what is added to the points and what is taken away."""
    found = []
    if siddhi_of(day.weekday, piece.star, piece.tithi):
        found.append(("siddhi", EXTRA_POINTS))
    if piece.fifteenth == 8 and day.weekday != WEDNESDAY:
        found.append(("abhijit", EXTRA_POINTS))
    special = special_extra(activity, piece)
    if special:
        found.append((special, EXTRA_POINTS))

    if piece.half in FIXED_HALVES:
        found.append(("fixed_karana", -SMALL_MINUS))
    if activity in HOME_KINDS and 4 in piece.houses:  # MC 13.3-4
        found.append(("fourth", -SMALL_MINUS))
    if activity == "wedding":  # MC 6.67: the 7th from the lagna or the Moon
        moon = piece.houses[PLANET_NAMES.index("Moon")]
        opposite_moon = (moon + 5) % 12 + 1
        if 7 in piece.houses or opposite_moon in piece.houses:
            found.append(("seventh", -SMALL_MINUS))
    lists = LISTS[activity]
    if piece.full_moon_month not in lists.lunar_months:
        if piece.month in lists.lunar_months:
            found.append(("only_one_month", -SMALL_MINUS))

    # Where the books close a time for every good work and we only take points
    # away, that is our own softening.
    if activity in ("journey", "study") and day.combust:
        found.append(("combust", -LARGE_MINUS))
    if activity in ("new home", "wedding") and day.jupiter_in_leo:
        found.append(("jupiter_in_leo", -LARGE_MINUS))
    if activity not in (*HOME_KINDS, "wedding"):
        if piece.extra_month:
            found.append(("extra_month", -LARGE_MINUS))
        if day.eclipse == "near":
            found.append(("near_eclipse", -LARGE_MINUS))
    if activity == "journey" and piece.sun_sign in JOURNEY_LOW_SUN:
        found.append(("sun_sign", -LARGE_MINUS))
    return found


def judge(activity: str, person: Person, day: Day, piece: Piece) -> Judgement:
    """Takes a piece of a day. Gives every rule that speaks about it."""
    parts = score_parts(activity, person, day, piece)
    extras = small_changes(activity, day, piece)
    total = 0
    for part in parts:
        total += part.points
    for _, points in extras:
        total += points
    tara, cycle = tara_of(person.star, piece.star)
    return Judgement(
        closed=tuple(closed_by(person, day, piece)),
        hours=tuple(hours_left_out(day, piece)),
        breaks=tuple(list_breaks(activity, person, day, piece)),
        parts=tuple(parts), extras=tuple(extras),
        score=min(max(total, 0), 100), tara=tara, cycle=cycle,
        moon_place=count_houses(person.moon_sign, piece.moon_sign),
    )


# --- Windows ----------------------------------------------------------------

def full_minutes(start: float, end: float, zone: str) -> tuple:
    """Takes two Julian days. Gives local times, rounded into the window.

    The start goes up and the end goes down to a full minute, so that a window
    never touches a time that is left out.
    """
    first = local_time(start, zone)
    if first.second or first.microsecond:
        first = first.replace(second=0, microsecond=0) + timedelta(minutes=1)
    last = local_time(end, zone).replace(second=0, microsecond=0)
    return first, last


def keep_margin(
    start: float, end: float, parts: tuple[tuple[float, float], ...]
) -> tuple[float, float]:
    """Takes a stretch and the spans of Rahu Kaal, Yamaganda and Gulika.

    A start that lies less than EDGE_MARGIN minutes after the end of one of
    them moves to that distance, and so does an end that lies less than
    EDGE_MARGIN minutes before the start of one. Gives the new start and end.
    """
    margin = EDGE_MARGIN * MINUTE
    for part_start, part_end in parts:
        if part_end - 3 * SECOND <= start < part_end + margin:
            start = part_end + margin
        if part_start - margin < end <= part_start + 3 * SECOND:
            end = part_start - margin
    return start, end


def make_window(
    run: list[tuple[Piece, Judgement]], limits: tuple[float, float], zone: str,
    parts: tuple[tuple[float, float], ...] = (),
) -> Window | None:
    """Takes neighbouring pieces, the hours that are offered, and the spans
    of Rahu Kaal, Yamaganda and Gulika on that day.

    The window keeps EDGE_MARGIN minutes from these spans (keep_margin).
    Gives the window, or None if its rounded clock times are less than 45
    minutes apart.
    """
    start = max(run[0][0].start, limits[0])
    end = min(run[-1][0].end, limits[1])
    start, end = keep_margin(start, end, parts)
    if end - start < LEAST_MINUTES * MINUTE:
        return None
    first, last = full_minutes(start, end, zone)
    if last - first < timedelta(minutes=LEAST_MINUTES):
        return None
    inside = []
    for piece, judgement in run:
        if piece.end > start and piece.start < end:
            inside.append((piece, judgement))
    lowest_piece, lowest = inside[0]
    for piece, judgement in inside:
        if judgement.score < lowest.score:
            lowest_piece, lowest = piece, judgement
    breaks = lowest.breaks
    if not breaks and lowest.score < USABLE_FROM:
        breaks = ("points",)
    pieces = []
    for piece, _ in inside:
        pieces.append(piece)
    return Window(
        start=first, end=last, score=lowest.score, lagna=lowest_piece.lagna,
        piece=lowest_piece, judgement=lowest, pieces=tuple(pieces),
        breaks=breaks,
    )


def find_windows(
    activity: str, judged: list[tuple[Piece, Judgement]],
    limits: tuple[float, float], zone: str,
    parts: tuple[tuple[float, float], ...] = (),
) -> list[Window]:
    """Takes the judged pieces of a day. Gives all windows of 45 minutes.

    Neighbours are joined if the lagna stays the same and the same lists are
    broken, usually none. parts are the spans of Rahu Kaal, Yamaganda and
    Gulika (see make_window).
    """
    runs = []
    for piece, judgement in judged:
        if judgement.closed or judgement.hours:
            continue
        if runs:
            last_piece, last = runs[-1][-1]
            is_next = piece.start - last_piece.end < 3 * SECOND
            same_lagna = piece.lagna == last_piece.lagna
            if is_next and same_lagna and judgement.breaks == last.breaks:
                runs[-1].append((piece, judgement))
                continue
        runs.append([(piece, judgement)])
    windows = []
    for run in runs:
        window = make_window(run, limits, zone, parts)
        if window is not None:
            windows.append(window)
    return windows


def part_spans(day: Day) -> tuple[tuple[float, float], ...]:
    """Gives the spans of Rahu Kaal, Yamaganda and Gulika on a day."""
    spans = []
    for name in DAY_PARTS:
        spans.append(part_times(day, name))
    return tuple(spans)


def follows(first: Window, second: Window) -> bool:
    """True if one window begins less than JOIN_MINUTES after the other
    ends, so that the two read as one span of time.
    """
    if first.start > second.start:
        first, second = second, first
    gap = second.start - first.end
    return timedelta(0) <= gap < timedelta(minutes=JOIN_MINUTES)


def break_weight(window: Window) -> int:
    """Takes a window. Gives how far it is from the books, 0 for not at all."""
    weight = 0
    for name in window.breaks:
        weight += BREAK_WEIGHTS[name]
    return weight


def window_order(window: Window) -> tuple:
    """For sorting: fewer breaks, more points, longer, then earlier."""
    return (
        break_weight(window), -window.score, -window.minutes, window.start,
    )


def offered_hours(
    activity: str, place: Place, day: date, whole_day: bool
) -> tuple[float, float]:
    """Takes an activity and a date. Gives the hours in which it can happen."""
    hours = WAKING_HOURS
    if activity in OFFICE_ACTIVITIES:
        hours = OFFICE_HOURS
    if activity == NAMING:
        hours = MORNING_HOURS
    if whole_day:
        return 0.0, float("inf")
    return (
        clock_moment(place, day, hours[0]), clock_moment(place, day, hours[1])
    )


def judge_day(
    activity: str, person: Person, place: Place, day: date,
    whole_day: bool = False,
) -> DayResult:
    """Takes a date. Gives its windows and how much of it is closed."""
    read = read_day(place, day)
    judged = []
    closed = {}
    all_closed = 0
    for piece in read.pieces:
        judgement = judge(activity, person, read, piece)
        judged.append((piece, judgement))
        for name in judgement.closed:
            closed[name] = closed.get(name, 0) + piece.end - piece.start
        if judgement.closed:
            all_closed += piece.end - piece.start
    length = read.sunset - read.sunrise
    shares = []
    for name, time_closed in closed.items():
        shares.append((name, time_closed / length))
    shares.sort(key=lambda item: -item[1])

    good = []
    others = []
    limits = offered_hours(activity, place, day, whole_day)
    for window in find_windows(
        activity, judged, limits, place.zone, part_spans(read)
    ):
        if window.breaks:
            others.append(window)
        else:
            good.append(window)
    good.sort(key=window_order)
    others.sort(key=window_order)
    compromise = None
    if not good and others:
        compromise = others[0]
    morning = None
    for window in good:
        if window.start.hour < MORNING_ENDS:
            morning = window
            break
    return DayResult(
        day=read, windows=tuple(good[:MOST_WINDOWS]), compromise=compromise,
        closed=tuple(shares), is_closed=all_closed > 0.999 * length,
        morning=morning,
    )


# The rules that depend on the person: the tara of the birth star and the
# Moon's place from the birth Moon close a time; the others are lists.
PERSONAL_CLOSED = ("tara", "moon")
PERSONAL_BREAKS = ("birth_lagna", "journey_tara", "birth_star", "moon_place")
PERSONAL_PARTS = ("tara", "moon", "from_birth")


def without_person(judgement: Judgement) -> Judgement:
    """Takes a judgement. Gives it as it would be for a person whose birth
    star and Moon sign suit the day: the personal rules close nothing, and
    the personal parts of the score are full.
    """
    closed = []
    for name in judgement.closed:
        if name not in PERSONAL_CLOSED:
            closed.append(name)
    breaks = []
    for name in judgement.breaks:
        if name not in PERSONAL_BREAKS:
            breaks.append(name)
    score = judgement.score
    for part in judgement.parts:
        if part.key in PERSONAL_PARTS:
            score += part.most - part.points
    return replace(
        judgement, closed=tuple(closed), breaks=tuple(breaks),
        score=min(score, 100),
    )


def window_without_person(
    activity: str, person: Person, place: Place, day: date,
    whole_day: bool = False,
) -> Window | None:
    """Gives the best window of the day that keeps every rule once the
    rules of the person's own birth star and Moon are left out, or None.
    Its points are those of a person whose birth star suits the day.
    """
    read = read_day(place, day)
    judged = []
    for piece in read.pieces:
        judged.append(
            (piece, without_person(judge(activity, person, read, piece)))
        )
    limits = offered_hours(activity, place, day, whole_day)
    good = []
    for window in find_windows(
        activity, judged, limits, place.zone, part_spans(read)
    ):
        if not window.breaks:
            good.append(window)
    if not good:
        return None
    return min(good, key=window_order)


def opens_without_person(
    activity: str, person: Person, place: Place, day: date,
    whole_day: bool = False,
) -> bool:
    """True if the day has a window that keeps every rule once the rules of
    the person's own birth star and Moon are left out. Used to say which
    dates a person's birth star closed although the sky left them open.
    """
    window = window_without_person(activity, person, place, day, whole_day)
    return window is not None


def choose_dates(days: list[DayResult]) -> tuple[list[Choice], int]:
    """Takes all days. Gives the ten dates, and how many keep every rule.

    If fewer than ten keep every rule, compromises fill the list.
    """
    good = []
    others = []
    for result in days:
        if result.windows:
            good.append(Choice(result, result.windows))
        elif result.compromise:
            others.append(Choice(result, (result.compromise,)))
    good.sort(key=lambda choice: window_order(choice.best))
    others.sort(key=lambda choice: window_order(choice.best))
    return (good + others)[:MOST_DATES], len(good)


def find_dates(
    activity: str, person: Person, place: Place, first: date,
    days: int = DAYS, whole_day: bool = False,
) -> Search:
    """Searches some days from the date "first" on.

    activity is a key of ACTIVITIES or one of NOT_FOR_ORDERS. With
    whole_day every hour of daylight is offered, also very early ones. Raises
    ValueError for other activities and for a place that does not exist.
    """
    if activity not in NOT_FOR_ORDERS:
        check_activity(activity)
    if not -90 <= place.latitude <= 90 or not -180 <= place.longitude <= 180:
        raise ValueError("There is no such place")
    results = []
    for offset in range(days):
        results.append(judge_day(
            activity, person, place, first + timedelta(days=offset), whole_day
        ))
    choices, standard = choose_dates(results)
    return Search(
        activity=activity, person=person, place=place, days=tuple(results),
        choices=tuple(choices), standard=standard,
    )


def find_for_chart(
    activity: str, chart: Chart, place: Place, now: datetime,
    partner: Person | None = None,
) -> Search:
    """Takes a birth chart and the time. Searches 90 days from tomorrow on.

    With a partner, a date also has to suit that birth star and Moon sign.
    """
    today = now.astimezone(ZoneInfo(place.zone)).date()
    person = replace(person_of(chart), partner=partner)
    return find_dates(activity, person, place, today + timedelta(days=1))


# --- The season -------------------------------------------------------------

def is_in_season(activity: str, place: Place, day: date) -> bool:
    """Takes a date. True if the rules about the season allow the activity."""
    noon = ephemeris.moment_from_julian_day(clock_moment(place, day, 12))
    julian_day = ephemeris.julian_day(noon)
    half = panchang_state(julian_day)[0]
    tithi = (half + 1) // 2
    month, full_moon_month, is_extra = lunar_month(noon, tithi)
    lists = LISTS[activity]
    if sky.sign_at(julian_day, "Sun") not in lists.sun_signs:
        return False
    if is_extra and activity in (*HOME_KINDS, "wedding"):
        return False
    if activity == "wedding" and in_chaturmas(month, tithi):
        return False
    if combust_near(day) and activity in ("new home", "wedding"):
        return False
    if activity in HOME_KINDS and full_moon_month == 0:
        return False
    return month in lists.lunar_months or full_moon_month in lists.lunar_months


def season_spans(
    activity: str, place: Place, first: date, days: int
) -> list[tuple[date, date]]:
    """Takes a date and a number of days. Gives the open stretches in them."""
    spans = []
    for offset in range(days):
        day = first + timedelta(days=offset)
        if not is_in_season(activity, place, day):
            continue
        if spans and spans[-1][1] == day - timedelta(days=1):
            spans[-1] = (spans[-1][0], day)
        else:
            spans.append((day, day))
    return spans
