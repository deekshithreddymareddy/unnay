# SPDX-License-Identifier: AGPL-3.0-or-later
"""A month of posts for Instagram, WhatsApp or Facebook, made by one command.

    python -m vama_web.posts 2027-02 --city delhi --ref INSTA

It makes square pictures, one file with the captions and one with notes for
the owner, in tmp/posts/2027-02/.
Nothing is sent anywhere: the owner looks at them and posts them by hand. All
dates come from the same functions as the free pages, and each caption leads
to the page that has more of them. With --ref the links carry a referral code
(referrals.py), so that /owner/stats shows which orders came from the posts.
"""

import argparse
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Flask, url_for

from vama.constants import NAKSHATRAS, RASHIS
from vama.eclipses import eclipses_between, seen_from
from vama.muhurta import Place
from vama.rashi_year import rashi_year
from vama.reports import find_report
from vama.wedding_year import WEDDING

from .daily_rashifal import channel_text
from .eclipse_page import NAMES
from .exports.pages import short_address
from .exports.post_image import post_image
from .fast_pages import PAGES, day_words, rows_of
from .festival_page import festival_rows
from .kharmas_words import INDIA
from .muhurat_pages import OCCASIONS
from .places import default_index
from .rashi_pairs import average, both_sides, partners
from .referrals import read_ref_code
from .star_partners import STAR_IDS, star_facts
from .star_tools import CITIES, FIRST_CITY, city_places
from .tool_list import GROUPS, MARRIAGE, WORK, Tool
from .transit_page import PLANETS, planet_events
from .year_dates import clock, months_of

FOLDER = Path(__file__).resolve().parent.parent / "tmp" / "posts"
SITE_MISSING = "https://YOUR-SITE"
# A file of its own, so that nobody copies these lines into a post.
NOTES_FILE = "before-you-post.txt"
DAILY_FILE = "daily-rashifal.txt"
NOTES = """Before you post

1. Open one link from captions.txt on your phone. If it begins with
   https://YOUR-SITE, make the posts again with --site and your address.
2. Look at each picture and its day. A post about one day comes out two days
   before it.
3. The pictures are drawn by a program and show no person, so they need no
   AI label. If you add a picture, a voice or a video made with AI that looks
   real, write "Created using AI" on it. The advertising council ASCI asks
   for that from 29 December 2026.
4. Never post a made-up customer, review or astrologer, not even with a label.
5. Anybody you pay to share a post has to write "ad" at the start.
6. daily-rashifal.txt has one message for each day of the month, for a
   WhatsApp channel or group. Send it in the morning.
"""
MOST_ROWS = 8  # dates on one picture
DAYS_BEFORE = 2  # a post about one day comes out this long before it
# The posts about a free tool in a month, by the group of the tool. Marriage
# leads to the reports that sell first, and work is what most people ask about
# first (39 of 100 first questions at Ishvaram, June and July 2026), so it
# has two posts since 25 December 2026 (see DECISIONS.md). The other tools
# share one post: they are more than twelve, so a year cannot show them all,
# and each has its turn once in as many months as there are of them.
REST = "Other tools"
TOOL_POSTS = (MARRIAGE, WORK, MARRIAGE, REST, MARRIAGE, WORK)
# The turns of the tools are counted from April 2027, the first month of this
# split, and each group began it with this page. For work and for the other
# tools it is the one after their last in the posts of March 2027, so that no
# tool had a second post before the others had their first. The posts about
# marriage are the same as before the split.
FIRST_MONTH = 2027 * 12 + 4
FIRST_TOOLS = {MARRIAGE: "guna_milan", WORK: "exam_timing", REST: "varshphal"}
# The lists of good dates: the occasion (as in OCCASIONS of muhurat_pages.py,
# or WEDDING), the title and the day of the post.
DATE_LISTS = (
    (WEDDING, "Wedding dates", 3), ("griha-pravesh", "Griha pravesh dates", 5),
    ("vehicle-purchase", "Good dates for a new vehicle", 7),
)
# The posts about matching: their days, the partner signs named for a rashi
# and the partner stars named for a birth star.
RASHI_DAY, STAR_DAY = 11, 25
NEW_YEAR_DAYS = {12: 27, 1: 2}  # month: the day of the post on one's own year
VALENTINE = 2  # the month of the three posts about love
AUTOPAY_DAY = 17  # in March, June, September and December
# The paid report whose complete free sample gets a post, from January to
# December: the year around the two new years, marriage before the wedding
# seasons and work in between (our own choice). The post comes on SAMPLE_DAY
# or on the first free day after it, and names so many parts of the report.
SAMPLE_BY_MONTH = (
    "year", "milan", "career", "year", "spouse", "career",
    "milan", "spouse", "career", "milan", "spouse", "year",
)
SAMPLE_DAY = 20
SAMPLE_PARTS = 3
SIGNS_SHOWN, STARS_SHOWN = 2, 5
TOOL_PLANETS = ("Mercury", "Saturn", "Mars", "Jupiter", "Venus", "Ketu")
SUPPORT_NOTE = (
    "We count how many of Jupiter, Saturn, Rahu and Ketu stand in a helpful "
    "place from your Moon sign. One person in twelve shares a rashi, so your "
    "own chart says more."
)


@dataclass(frozen=True)
class Post:
    """One post: its day, a short name for the file, what the picture says
    and the caption with the page it leads to."""

    day: date
    name: str
    label: str
    title: str
    rows: list[tuple[str, str]]
    caption: str
    path: str
    tags: str
    planet: str  # the large one on the picture


def slug(words: str) -> str:
    """Takes "Holi, 22 March". Gives "holi-22-march", for the file's name."""
    return re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")


def month_edges(year: int, month: int) -> tuple[date, date]:
    """Takes a month. Gives its first day and that of the next one."""
    first = date(year, month, 1)
    return first, (first + timedelta(days=32)).replace(day=1)


def ahead(day: date) -> date:
    """Takes the day that a post is about. Gives the day to post it."""
    return day - timedelta(days=DAYS_BEFORE)


# --- The posts ---------------------------------------------------------------

def day_posts(place: Place, city: str, first: date, after: date
              ) -> list[Post]:
    """Takes a city and the days that posts are about. Gives one post for
    each festival, Ekadashi, Purnima and Amavasya. "Phalguna Purnima (Holi)"
    gets none, because Holi has its own on that day."""
    found = [("Festival", "festivals", "Sun", row)
             for row in festival_rows(place, first, after)]
    festivals = [(row["iso"], row["name"]) for *_, row in found]
    for page in PAGES:
        for row in rows_of(page.kind, place, first, after):
            if any(row["iso"] == day and name in row["name"]
                   for day, name in festivals):
                continue
            found.append((page.kind.capitalize(), page.kind, "Moon", row))
    posts = []
    for label, endpoint, planet, row in found:
        day = date.fromisoformat(row["iso"])
        lines = [("", line) for line in row["lines"]]
        posts.append(Post(
            ahead(day), slug(row["name"]), f"{label} in {CITIES[city]}",
            row["name"], [(row["date"], ""), *lines],
            " ".join([
                f"{row['name']} in {CITIES[city]}: {row['date']}.",
                *row["lines"], "Find the hours for your city:",
            ]),
            url_for(endpoint, city=city), f"#{label.lower()} #panchang",
            planet,
        ))
    return posts


def list_posts(place: Place, city: str, first: date) -> list[Post]:
    """Takes a city and a month. Gives the lists of its good dates, without
    those that have none."""
    posts = []
    for occasion, title, day in DATE_LISTS:
        path = url_for("wedding_dates", year=first.year, city=city)
        activity = WEDDING
        if occasion != WEDDING:
            path = url_for("muhurat", name=occasion, year=first.year,
                           city=city)
            activity = OCCASIONS[occasion].activity
        month = months_of(activity, place, first.year)[first.month - 1]
        rows = month["rows"] if activity == WEDDING else month["first"]
        if not rows:
            continue
        shown = [(f"{row['short']}, {row['weekday']}", row["hours"])
                 for row in rows[:MOST_ROWS]]
        name = f"{title} in {first:%B %Y}"
        more = ""
        if activity == WEDDING and any(row["note"] for row in rows):
            more = " Some families wait while Jupiter is in Leo."
        if len(rows) > MOST_ROWS:
            more += f" The picture has the first {MOST_ROWS} of {len(rows)}."
        posts.append(Post(
            first.replace(day=day), slug(title), f"Good dates, {CITIES[city]}",
            name, shown,
            f"{name} for {CITIES[city]}, with the best hours.{more} All "
            "dates of the year, with the rules behind them:",
            path, "#muhurat #panchang", "Venus",
        ))
    return posts


def support_post(first: date) -> Post:
    """Takes a month. Gives the post on how much support each rashi has."""
    by_count: dict[int, list[str]] = {}
    for number, rashi in enumerate(RASHIS):
        month = rashi_year(number, first.year).months[first.month - 1]
        by_count.setdefault(len(month.helpful), []).append(rashi)
    rows = [(", ".join(by_count[count]),
             f"{count} of 4 planets help" if count else "A month for patience")
            for count in sorted(by_count, reverse=True)]
    return Post(
        first, "rashi-support", "Rashifal", f"{first:%B %Y} by rashi", rows,
        f"Which rashis have most support in {first:%B %Y}? {SUPPORT_NOTE} "
        "Every month of your rashi:",
        url_for("rashifal_start", year=first.year), "#rashifal #jyotish",
        "Jupiter",
    )


def rashi_match_post(first: date) -> Post:
    """Takes a month. Gives the post on the rashis with the most gunas for
    six rashis: the first six in odd months and the others in even ones."""
    start = 0 if first.month % 2 else 6
    rows = []
    for sign in range(start, start + 6):
        others = [other for other in partners(sign) if other != sign]
        rows.append((RASHIS[sign], ", ".join(
            f"{RASHIS[other]} {round(average(both_sides(sign, other)))}"
            for other in others[:SIGNS_SHOWN]
        )))
    return Post(
        first.replace(day=RASHI_DAY), "rashi-match", "Rashi match, of 36",
        "Which rashi matches yours?", rows,
        "The other rashis with the most gunas on average, for "
        f"{RASHIS[start]} to {RASHIS[start + 5]}. Two people of one rashi "
        "get high totals too, and your birth stars decide the exact number. "
        "More points mean more agreement in the old questions, not a "
        "happier marriage. All 12 rashis:",
        url_for("rashi_match"), "#gunamilan #rashi", "Venus",
    )


def autopay_post(first: date) -> list[Post]:
    """Takes a month. Gives, four times a year, a post that helps people who
    paid for a trial of any app and now pay every month."""
    if first.month % 3:
        return []
    return [Post(
        first.replace(day=AUTOPAY_DAY), "autopay-check", "Good to know",
        "Paid ₹1 for a trial?",
        [("Open your UPI app", ""), ("Look for Autopay or Mandates", ""),
         ("Stop what you do not want", "")],
        "A small trial can start a UPI autopay that takes much more later. "
        "Your UPI app lists every autopay, and you can stop one there. Our "
        "reports have one price, paid once, and you can read a complete "
        "sample first:",
        url_for("sample_report"), "#upi #autopay", "Saturn",
    )]


def sample_post(first: date, after: date, taken: set[date]) -> Post:
    """Takes a month and the days that have a post. Gives the post on the
    complete sample of one paid report, so that people can read a whole
    report before they pay for their own."""
    kind = find_report(SAMPLE_BY_MONTH[first.month - 1])
    day = first.replace(day=SAMPLE_DAY)
    while day in taken and day + timedelta(days=1) < after:
        day += timedelta(days=1)
    people = "couple" if kind.needs == "partner" else "person"
    return Post(
        day, f"sample-{kind.id}", "Complete sample, free", kind.title,
        [(line, "") for line in kind.inside[:SAMPLE_PARTS]],
        f"What is in the {kind.title}? Read a complete one before you pay "
        f"for your own. This sample is written for a made-up {people}, and "
        "it is free, without an account:",
        url_for("sample_report", report_id=kind.id), "#kundli #jyotish",
        "Saturn",
    )


def new_year_posts(first: date) -> list[Post]:
    """Takes a month. Gives the post on the coming year of one person, in the
    last week of December and the first of January, and none in other
    months."""
    if first.month not in NEW_YEAR_DAYS:
        return []
    year = first.year + (first.month == 12)
    return [Post(
        first.replace(day=NEW_YEAR_DAYS[first.month]), "my-year",
        "Free check", f"Your {year} by date of birth",
        [("Love, work or money?", "Which one leads your year"),
         ("How many of 12", "Your stronger months for each"),
         ("Jupiter and Saturn", "The houses they cross in your chart")],
        "A rashifal is for one person in twelve. This free check reads your "
        "own kundli: which side of your life leads the next twelve months, "
        "and how many stronger months it has. A tendency, not a promise. You "
        "need: birth date, time and place. Free, without an account:",
        url_for("my_year"), f"#{year} #horoscope", "Sun",
    )]


def valentine_posts(first: date) -> list[Post]:
    """Takes a month. Gives three posts about love for the week before
    Valentine's Day, and none in other months."""
    if first.month != VALENTINE:
        return []
    texts = (
        (8, "When will I find love?", "find_love", "Venus",
         [("By yourself", "When your chart favours a meeting"),
          ("By introduction", "Its own time, side by side"),
          ("Where", "The place most of four planets point to")],
         "Single this week? See when your kundli favours meeting someone, and "
         "where. A tendency, not a promise."),
        (10, "Will my parents agree to my love marriage?", "parents_agree",
         "Jupiter",
         [("Four signs", "Of a match the family welcomes"),
          ("How common", "What other charts have"),
          ("Who decides", "Your parents, and never a chart")],
         "In love, and nobody at home knows yet? A chart cannot answer for "
         "your parents, but it can show how closely love and family are tied "
         "in it."),
        (13, "Love compatibility", "love_match", "Moon",
         [("Two kundlis", "Side by side"),
          ("Where you agree", "And where you may rub"),
          ("For couples", "No pass mark and no verdict")],
         "Tomorrow is Valentine's Day. See where your two charts agree and "
         "where they need patience."),
    )
    needs = {tool.endpoint: tool.needs for _group, tools in GROUPS
             for tool in tools}
    posts = []
    for day, title, endpoint, planet, rows, words in texts:
        need = needs[endpoint]
        posts.append(Post(
            first.replace(day=day), slug(title), "Valentine's week", title,
            rows,
            f"{words} You need: {need[0].lower()}{need[1:]}. Free, without "
            "an account:",
            url_for(endpoint), "#valentinesday #jyotish", planet,
        ))
    return posts


def star_match_post(first: date) -> Post:
    """Takes a month. Gives the post on the stars with the most gunas for
    one birth star. Each month has the next of the 27 stars."""
    star = (first.year * 12 + first.month) % len(NAKSHATRAS)
    facts = star_facts(star)
    totals: dict[str, float] = {}
    for table in facts["tables"]:
        for row in table["first"] + table["others"]:
            if not row["star"].startswith(facts["name"]):
                most = max(row["groom"], row["bride"], totals.get(
                    row["star"], 0
                ))
                totals[row["star"]] = most
    best = sorted(totals, key=lambda name: -totals[name])[:STARS_SHOWN]
    return Post(
        first.replace(day=STAR_DAY), f"star-match-{STAR_IDS[star]}",
        "Birth star match, of 36", f"{facts['name']} and marriage",
        [(name, f"up to {totals[name]:g}") for name in best],
        f"The birth stars with the most gunas for {facts['name']}. A number "
        "after a star is its pada. The total is one old custom and no "
        f"verdict on two people. {facts['name']} with every other star:",
        url_for("star_partners", star=STAR_IDS[star]),
        "#gunamilan #nakshatra", "Moon",
    )


def sky_posts(place: Place, city: str, first: date, after: date
              ) -> list[Post]:
    """Takes a city and the days that posts are about. Gives a post for each
    change of a slow planet and each eclipse that counts."""
    posts = []
    for planet, indian in PLANETS:
        for year in {first.year, after.year}:
            for event in planet_events(planet, year):
                day = event.moment.date()
                if not first <= day < after:
                    continue
                title = f"{planet} {event.text}"
                posts.append(Post(
                    ahead(day), slug(title), f"{indian} gochar", title,
                    [(day_words(day), f"{clock(event.moment)} in India")],
                    f"{title} on {day_words(day)}, at {clock(event.moment)}. "
                    "What it means for each rashi:",
                    url_for("transits", year=year), "#gochar #jyotish",
                    planet,
                ))
    start, end = (datetime(day.year, day.month, day.day, tzinfo=INDIA)
                  for day in (first, after))
    for eclipse in eclipses_between(start, end):
        if not eclipse.counts:
            continue
        sight = seen_from(eclipse, place.latitude, place.longitude)
        name = NAMES[eclipse.kind]
        day = eclipse.middle.astimezone(INDIA).date()
        words = f"It cannot be seen from {CITIES[city]}, so no sutak."
        if sight is not None:
            words = f"It can be seen from {CITIES[city]}."
        posts.append(Post(
            ahead(day), slug(name), "Grahan", name,
            [(day_words(day), words)],
            f"{name} on {day_words(day)}. {words} The hours for your city:",
            url_for("eclipses", city=city), "#grahan #panchang",
            "Rahu",
        ))
    return posts


def tool_posts(first: date, after: date, others: list[Post]) -> list[Post]:
    """Takes a month and its other posts. Gives posts about the tools that
    need something from the visitor, on free days, in the order of
    TOOL_POSTS. Each month begins with other tools: a year has every tool
    about marriage and about work, and the other tools take turns, one a
    month. A tool whose page has a post already gives its place to the
    next."""
    taken = {post.day for post in others}
    pages = {post.path for post in others}
    groups: dict[str, list[Tool]] = {name: [] for name in TOOL_POSTS}
    for group, members in GROUPS:
        name = group if group in groups else REST
        groups[name].extend(tool for tool in members if "city" not in
                            tool.needs and tool.needs != "Nothing")
    free = [day for day in
            (first + timedelta(days=number)
             for number in range((after - first).days)) if day not in taken]
    step = max(len(free) // len(TOOL_POSTS), 1)
    months = first.year * 12 + first.month - FIRST_MONTH
    posts = []
    for number, day in enumerate(free[step // 2::step][:len(TOOL_POSTS)]):
        name = TOOL_POSTS[number]
        earlier = TOOL_POSTS[:number].count(name)
        begin = [tool.endpoint for tool in groups[name]
                 ].index(FIRST_TOOLS[name])
        place = begin + months * TOOL_POSTS.count(name) + earlier
        tool = groups[name][place % len(groups[name])]
        while url_for(tool.endpoint) in pages:
            place += 1
            tool = groups[name][place % len(groups[name])]
        pages.add(url_for(tool.endpoint))
        needs = f"You need: {tool.needs[0].lower()}{tool.needs[1:]}."
        posts.append(Post(
            day, slug(tool.title), "Free tool", tool.title,
            [(tool.shows, ""), ("", needs)],
            f"{tool.line} {needs} Free, without an account:",
            url_for(tool.endpoint), "#kundli #jyotish",
            TOOL_PLANETS[number % len(TOOL_PLANETS)],
        ))
    return posts


def month_posts(place: Place, city: str, year: int, month: int
                ) -> list[Post]:
    """Takes a city and a month. Gives all its posts in the order of days."""
    first, after = month_edges(year, month)
    # Their posts come out DAYS_BEFORE, and so inside the month.
    lead = timedelta(days=DAYS_BEFORE)
    about = (first + lead, after + lead)
    posts = [
        support_post(first), *list_posts(place, city, first),
        *day_posts(place, city, *about), *sky_posts(place, city, *about),
        rashi_match_post(first), star_match_post(first),
        *new_year_posts(first), *valentine_posts(first),
        *autopay_post(first),
    ]
    posts.append(sample_post(first, after, {post.day for post in posts}))
    posts.extend(tool_posts(first, after, posts))
    return sorted(posts, key=lambda post: (post.day, post.name))


# --- The files ---------------------------------------------------------------

def link_of(post: Post, site: str, ref: str) -> str:
    """Takes a post, the site's address and a referral code or "". Gives the
    complete link."""
    link = (site or SITE_MISSING) + post.path
    if ref:
        link += ("&" if "?" in post.path else "?") + f"ref={ref}"
    return link


def write_posts(posts: list[Post], folder: Path, site: str, ref: str
                ) -> list[str]:
    """Takes the posts and a folder. Writes the pictures, captions.txt and
    the notes to read before posting.

    Gives the names of pictures from an earlier run that no post uses any
    more. They stay, because somebody may have changed them by hand.
    """
    folder.mkdir(parents=True, exist_ok=True)
    texts = []
    older = {picture.name for picture in folder.glob("20*.png")}
    for post in posts:
        name = f"{post.day.isoformat()}-{post.name}.png"
        older.discard(name)
        (folder / name).write_bytes(post_image(
            post.label, post.title, post.rows, short_address(site),
            post.planet,
        ))
        texts.append(
            f"{day_words(post.day)}\nPicture: {name}\n\n{post.caption}\n"
            f"{link_of(post, site, ref)}\n{post.tags}\n"
        )
    (folder / NOTES_FILE).write_text(NOTES, encoding="utf-8", newline="\n")
    (folder / "captions.txt").write_text(
        f"\n{'-' * 60}\n".join(texts), encoding="utf-8", newline="\n"
    )
    return sorted(older)


def write_daily(first: date, city: str, folder: Path, site: str, ref: str
                ) -> None:
    """Takes a month, a city and a folder. Writes aaj ka rashifal for each
    day of the month, as messages for a WhatsApp channel."""
    place = city_places(default_index())[city]
    link = f"{site or SITE_MISSING}{url_for('rashifal_today')}"
    if ref:
        link += f"?ref={ref}"
    first, after = month_edges(first.year, first.month)
    texts = []
    for number in range((after - first).days):
        day = first + timedelta(days=number)
        texts.append(channel_text(day, place, CITIES[city], link) + "\n")
    (folder / DAILY_FILE).write_text(
        f"\n{'-' * 60}\n".join(texts), encoding="utf-8", newline="\n"
    )


def read_arguments(arguments: list[str]) -> argparse.Namespace:
    """Takes the words after the command. Gives them checked."""
    reader = argparse.ArgumentParser(
        prog="python -m vama_web.posts", description=__doc__.split("\n")[1],
    )
    reader.add_argument("month", help="such as 2027-02")
    reader.add_argument("--city", default=FIRST_CITY, choices=sorted(CITIES))
    reader.add_argument("--site", default="", help="https://your-site")
    reader.add_argument("--ref", default="", help="a referral code")
    found = reader.parse_args(arguments)
    if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", found.month):
        reader.error("Write the month as 2027-02.")
    if found.ref and not read_ref_code(found.ref):
        reader.error("This is not a referral code, such as INSTA.")
    found.ref = read_ref_code(found.ref)
    return found


def make_month(app: Flask, month: str, city: str) -> list[Post]:
    """Takes the app, "2027-02" and a city. Gives the posts of the month."""
    place = city_places(default_index())[city]
    year, number = (int(part) for part in month.split("-"))
    with app.test_request_context():
        return month_posts(place, city, year, number)


def main(arguments: list[str]) -> int:
    """Makes the posts of one month. Gives the exit status."""
    from . import create_app
    from .settings import DEVELOPMENT, load_env_file

    wanted = read_arguments(arguments)
    this_year = datetime.now(INDIA).year
    if int(wanted.month[:4]) not in (this_year, this_year + 1):
        print("The site has pages for this year and the next one only.")
        return 2
    load_env_file()
    with TemporaryDirectory(ignore_cleanup_errors=True) as empty:
        # Nobody visits this copy of the site, so it needs no SECRET_KEY, and
        # it never opens the orders of the real one.
        app = create_app({
            "ENV_NAME": DEVELOPMENT, "ORDERS_DB": Path(empty) / "none.db",
        })
        site = (wanted.site or app.config["SITE_URL"] or "").rstrip("/")
        posts = make_month(app, wanted.month, wanted.city)
    folder = FOLDER / wanted.month
    older = write_posts(posts, folder, site, wanted.ref)
    with app.test_request_context():
        write_daily(date.fromisoformat(f"{wanted.month}-01"), wanted.city,
                    folder, site, wanted.ref)
    print(f"{len(posts)} pictures, captions.txt and {DAILY_FILE} are in "
          f"{folder}.")
    if older:
        print(f"From an earlier run, and not in captions.txt any more: "
              f"{', '.join(older)}.")
    if wanted.ref:
        print(f"The links count for {wanted.ref}. If that code is new, add "
              f"it: python -m vama_web.referrals add {wanted.ref} Posts")
    if not site:
        print(f"The links begin with {SITE_MISSING}. Add --site with your "
              "address to get finished links.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
