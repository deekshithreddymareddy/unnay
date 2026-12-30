# SPDX-License-Identifier: AGPL-3.0-or-later
"""All free tools on one page: /free-tools.

Each tool stands under the kind of question it answers, with one line on what
it shows and one on what it asks for. Many visitors do not know their time of
birth, so they see at once which tools work without it.

A new free page gets its line here. A test compares this list with FREE_PAGES
in counts.py, so none can be forgotten.
"""

from dataclasses import dataclass

from flask import Flask, render_template, request, url_for

from vama.reports.base import MINIMUM_AGE

from .free_tools import listing
from .info_pages import site_address
from .star_ids import whatsapp_link

ONE_BIRTH = "One person's birth date, time and place"
TWO_BIRTHS = "The birth details of both people"
TWO_STARS = "The nakshatra and pada of both"
CITY = "Nothing, only your city"
TITLE = "Free Vedic astrology tools"


@dataclass(frozen=True)
class Tool:
    """One free tool: its name, what it shows, what it asks for and its
    page."""
    title: str
    shows: str
    needs: str
    endpoint: str

    @property
    def line(self) -> str:
        """The name and what it shows, such as "Will I settle abroad? Which
        of the five signs for a life abroad you have."."""
        mark = "" if self.title.endswith("?") else ":"
        return f"{self.title}{mark} {self.shows}"


MARRIAGE = "Marriage"
WORK = "Work, money and moving"
# The groups in the order of the page: a name of the group and its tools.
GROUPS = (
    (MARRIAGE, (
        Tool("When will I get married?",
             "The age your chart favours most, and the signs behind it.",
             ONE_BIRTH, "marriage_age"),
        Tool("Future spouse",
             "What your chart says about the partner you may meet.",
             ONE_BIRTH, "future_spouse"),
        Tool("Why is my marriage delayed?",
             "How many signs ask for patience, and how many help.",
             ONE_BIRTH, "marriage_delay"),
        Tool("Can I marry during Sade Sati?",
             "When yours runs, and if your best months lie in it.",
             ONE_BIRTH, "sade_sati_marriage"),
        Tool("Upapada lagna",
             "The marriage point of your chart, counted step by step.",
             ONE_BIRTH, "upapada"),
        Tool("Love or arranged marriage?",
             "Which way your chart leans, and the strongest reason.",
             ONE_BIRTH, "love_or_arranged"),
        Tool("When will I find love?",
             "When you may meet someone, by yourself or introduced.",
             ONE_BIRTH, "find_love"),
        Tool("Will my parents agree to my love marriage?",
             "How many of four signs of a welcome your chart has.",
             ONE_BIRTH, "parents_agree"),
        Tool("Love compatibility",
             "Where two charts agree and where they may rub.",
             TWO_BIRTHS, "love_match"),
        Tool("Guna Milan score",
             "The 36-guna total of two people, koota by koota.",
             TWO_BIRTHS, "guna_milan"),
        Tool("Kundli not matching?",
             "Which of four reasons is meant, and what sets it aside.",
             TWO_BIRTHS, "not_matching"),
        Tool("Mangal dosha check",
             "Whether a chart is Manglik, counted three ways.",
             ONE_BIRTH, "mangal_dosha"),
        Tool("Nadi dosha check",
             "Whether two people share a nadi, and what sets it aside.",
             TWO_STARS, "nadi_dosha"),
        Tool("Bhakoot dosha check",
             "How two Moon signs stand: 2/12, 5/9, 6/8 or neither.",
             TWO_STARS, "bhakoot_dosha"),
        Tool("Match by name",
             "The 36 gunas from the first sounds of two names.",
             "Two names", "name_match"),
        Tool("Match by birth star",
             "The 36 gunas and the ten poruthams of a couple.",
             TWO_STARS, "star_match"),
        Tool("Rashi match",
             "Two Moon signs, with the 36 gunas for every birth star.",
             "The rashi of both", "rashi_match"),
        Tool("Compare proposals",
             "Up to five proposals side by side.",
             "Your birth star and theirs", "compare_matches"),
        Tool("What does your score mean?",
             "How common a Guna Milan score is, and what it leaves out.",
             "A score from any app", "guna_meaning"),
        Tool("Is your matching app right?",
             "Four test couples to type into any kundli matching app.",
             "Nothing", "app_check"),
        Tool("Wedding dates",
             "Every good date of the year, also for two birth stars.",
             CITY, "wedding_dates_start"),
        Tool("Marriage biodata",
             "A one-page PDF in three colours, ready to share.",
             "What you want to print on it", "biodata"),
    )),
    (WORK, (
        Tool("When will I get a job?",
             "The half-year that favours a new job, and why.",
             ONE_BIRTH, "job_timing"),
        Tool("Which career suits me?",
             "The kind of work your chart supports most.",
             ONE_BIRTH, "which_career"),
        Tool("Will I get a government job?",
             "How many of seven signs of a sarkari naukri you have.",
             ONE_BIRTH, "government_job"),
        Tool("When should I sit my exam?",
             "The half-years for an exam and for study.",
             ONE_BIRTH, "exam_timing"),
        Tool("Job or business?",
             "Which of the two your chart leans to, and why.",
             ONE_BIRTH, "job_or_business"),
        Tool("Money and Dhan Yoga",
             "Your money style, and the Dhana yogas of your chart.",
             ONE_BIRTH, "money_style"),
        Tool("Will I settle abroad?",
             "Which of the five signs for a life abroad you have.",
             ONE_BIRTH, "life_abroad"),
    )),
    ("Yogas, doshas and Saturn", (
        Tool("Raj Yoga check",
             "Whether your chart has one, and which planets form it.",
             ONE_BIRTH, "raj_yoga"),
        Tool("Kaal Sarp check",
             "Which side of Rahu and Ketu each planet is on.",
             ONE_BIRTH, "kaal_sarp"),
        Tool("Pitra dosh check",
             "Six signs of it in calm words, and how common each is.",
             ONE_BIRTH, "pitra_dosh"),
        Tool("Sade Sati dates",
             "When Saturn's seven and a half years run for each rashi.",
             "Your Moon sign", "sade_sati"),
    )),
    ("Your year and good days", (
        Tool("My year by date of birth",
             "Which side leads your next 12 months: love, work or money.",
             ONE_BIRTH, "my_year"),
        Tool("Which mahadasha am I in?",
             "The dasha that runs now, and all your periods for life.",
             ONE_BIRTH, "mahadasha"),
        Tool("Varshphal",
             "The planet that leads your own year, and when it begins.",
             ONE_BIRTH, "varshphal"),
        Tool("Aaj ka rashifal",
             "What today is good for, for each of the 12 rashis.",
             "Your Moon sign", "rashifal_today"),
        Tool("Yearly rashifal",
             "The best supported months for each of the 12 rashis.",
             "Your Moon sign", "rashifal_start"),
        Tool("Planet transits",
             "When Saturn, Jupiter, Rahu and Ketu change signs.",
             "Nothing", "transits_start"),
        Tool("Today's panchang",
             "Tithi, Rahu Kaal and Choghadiya for any day.",
             CITY, "panchang_start"),
        Tool("Good dates (muhurat)",
             "Griha pravesh, vehicles, shops, property and namkaran.",
             CITY, "muhurat_index"),
        Tool("Kharmas dates",
             "When Kharmas begins and ends, and the good dates after it.",
             CITY, "kharmas"),
        Tool("Chaturmas and other waiting times",
             "All times of the year in which weddings wait, and why.",
             CITY, "chaturmas"),
        Tool("Grahan dates",
             "Every eclipse, with its hours and sutak in your city.",
             CITY, "eclipses"),
        Tool("Festival dates",
             "Holi, Raksha Bandhan, Diwali and more, with their hours.",
             CITY, "festivals"),
        Tool("Ekadashi dates",
             "Each fast of the year and when to break it.",
             CITY, "ekadashi"),
        Tool("Pradosh dates",
             "Each Pradosh Vrat, with the hours of the worship.",
             CITY, "pradosh"),
        Tool("Sankashti dates",
             "Each fast for Ganesha, with the moonrise in your city.",
             CITY, "sankashti"),
        Tool("Purnima dates",
             "Each full Moon: the fast, the bath and the moonrise.",
             CITY, "purnima"),
        Tool("Amavasya dates",
             "Each new Moon: the bath and the day for the ancestors.",
             CITY, "amavasya"),
    )),
    ("Rashi, names and numbers", (
        Tool("Rashi and nakshatra",
             "Your Moon sign, birth star, pada and lagna.",
             ONE_BIRTH, "birth_signs"),
        Tool("Kundli without birth time",
             "Which rashi and star your birth date allows, hour by hour.",
             "The birth date and place", "no_birth_time"),
        Tool("Rashi by name",
             "The rashi and the nakshatra that go with a name.",
             "One name", "name_rashi"),
        Tool("Baby name letters",
             "The sounds a child's name begins with by custom.",
             "The child's birth date, time and place", "baby_letters"),
        Tool("Numerology",
             "Your birth number and destiny number, with every sum.",
             "A birth date", "numerology"),
    )),
)


# What the page shows first in each group: the questions most people come with.
# The rest follow in the order of GROUPS, which posts.py also counts through,
# so a tool moves up here and not there.
SHOWN_FIRST = (
    "marriage_age", "guna_milan", "mangal_dosha", "love_or_arranged",
    "name_match", "love_match", "future_spouse", "find_love",
    "wedding_dates_start", "biodata",
    "job_timing", "which_career", "government_job", "job_or_business",
    "sade_sati", "pitra_dosh", "kaal_sarp",
    "rashifal_today", "panchang_start", "my_year", "muhurat_index",
    "festivals", "ekadashi", "rashifal_start",
    "birth_signs", "baby_letters", "numerology", "name_rashi",
)


def shown_groups() -> list[tuple[str, list[Tool]]]:
    """Gives the groups for the page, each with SHOWN_FIRST on top."""
    def place(tool: Tool) -> int:
        """Gives where the tool stands. Equal places keep their order."""
        if tool.endpoint in SHOWN_FIRST:
            return SHOWN_FIRST.index(tool.endpoint)
        return len(SHOWN_FIRST)

    return [(name, sorted(tools, key=place)) for name, tools in GROUPS]


def tool_count() -> int:
    """Gives the number of free tools: those of GROUPS and the kundli."""
    count = 1
    for _, tools in GROUPS:
        count += len(tools)
    return count


def add_tool_list(app: Flask) -> None:
    """Takes the app. Adds the page with all free tools, and their number
    for the first page."""
    def list_path() -> list[str]:
        """Gives the address of the page, for the sitemap."""
        return [url_for("free_tool_list")]

    app.extensions.setdefault("sitemap", []).append(list_path)

    def friend_link() -> str:
        """Gives the address that opens WhatsApp with the name and the link
        of the tool of this page, or "" on any other page. The message holds
        nothing that the visitor typed."""
        for _group, tools in GROUPS:
            for tool in tools:
                if url_for(tool.endpoint) == request.path:
                    address = f"{site_address(app)}{request.path}"
                    return whatsapp_link(
                        f"{tool.line} Free, without an account: {address}"
                    )
        return ""

    @app.context_processor
    def count_of_tools() -> dict:
        """Gives every page the number of free tools and friend_link."""
        return {"tool_count": tool_count(), "friend_link": friend_link}

    @app.get("/free-tools")
    def free_tool_list():
        """Gives the page with all free tools."""
        return render_template(
            "tool_list.html", groups=shown_groups(), title=TITLE,
            minimum_age=MINIMUM_AGE, **listing(app, TITLE, "free_tool_list"),
        )
