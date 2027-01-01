"""What the first page lists: the free tools, the steps and reasons to trust us.

The paid reports are listed in vama/reports/__init__.py, the bundle in
vama_web/bundle.py and the questions in vama_web/faq.py. The order of the
groups of reports is here.
"""

from vama.reports.base import ReportType

from .cleanup import KEEP_DAYS

FREE_TOOLS = (
    {"icon": "chart", "title": "Birth chart (D1)",
     "promise": "In North or South Indian style."},
    {"icon": "ninth", "title": "Navamsa chart (D9)",
     "promise": "For marriage and inner strength."},
    {"icon": "tenth", "title": "Dashamsa chart (D10)",
     "promise": "The chart of work and career."},
    {"icon": "star", "title": "Rashi, nakshatra, lagna",
     "promise": "Moon sign, birth star, rising sign."},
    {"icon": "sunrise", "title": "Birth panchang",
     "promise": "Tithi, yoga, karana, sunrise and more."},
    {"icon": "clock", "title": "Dasha periods",
     "promise": "Exact dates, and what runs now."},
    {"icon": "saturn", "title": "Sade Sati dates",
     "promise": "Every cycle of your life, calmly explained."},
    {"icon": "ninth-points", "title": "Ashtakavarga",
     "promise": "The points of all twelve signs."},
    {"icon": "bars", "title": "Strongest planet",
     "promise": "Seven planets scored, every point shown."},
    {"icon": "mars", "title": "Manglik check",
     "promise": "Counted three ways, with cancellations."},
    {"icon": "nodes", "title": "Kala Sarpa check",
     "promise": "Which side each planet is on."},
    {"icon": "download", "title": "PDF and picture",
     "promise": "Print your kundli or share the chart."},
)


# The groups of paid reports, in the order in which the topic buttons and the
# pages for Any 3 and gifts show them. Each report names its group itself. The
# cards of the shop do not follow the groups but the order of REPORTS.
GROUPS = ("Love & Marriage", "Career & Money", "Timing", "Self & Destiny")

# The word for a group on the buttons above the cards, and its short name in
# shop.css, which hides the other cards when a button is chosen.
TOPICS = {
    "Love & Marriage": ("love", "Marriage"),
    "Career & Money": ("work", "Work & money"),
    "Timing": ("dates", "Good dates"),
    "Self & Destiny": ("self", "Self & future"),
}

# The question on the card of each report, at most 31 characters: one line on a
# phone, two beside the cover on a wide screen. The big words at the top of the
# sample report stand below it as the answer, so the two must fit together.
QUESTIONS = {
    "spouse": "When am I likely to marry?",
    "milan": "How well do our kundlis match?",
    "love": "Which way does my chart lean?",
    "harmony": "Where do we two clash most?",
    "career": "When is my best time for work?",
    "business": "A job, or my own business?",
    "wealth": "When is a good time for income?",
    "muhurta": "Which date suits my occasion?",
    "yogas": "Which yogas are in my chart?",
    "places": "Does my chart point abroad?",
    "karmic": "Where do Rahu and Ketu lead?",
    "numerology": "What is my main number?",
    "year": "Which are my best months for love, work and money?",
}

# What a report asks for besides the birth details, in a few words.
ALSO_NEEDS = {
    "partner": "Needs both birth details",
    "occasion": "For your town and occasion",
    "numbers": "Checks the name you type",
}


def report_groups(reports: tuple[ReportType, ...]) -> list[dict]:
    """Takes the paid reports. Gives them in their groups."""
    groups = []
    for title in GROUPS:
        members = []
        for report in reports:
            if report.group == title:
                members.append(report)
        if members:
            groups.append({"title": title, "reports": members})
    return groups


def report_cards(reports: tuple[ReportType, ...]) -> list[dict]:
    """Takes paid reports. Gives their cards in the same order."""
    cards = []
    for report in reports:
        cards.append({
            "report": report, "topic": f"about-{TOPICS[report.group][0]}",
            "question": QUESTIONS[report.id],
        })
    return cards


# The short list near the top of a page (_shelf.html): four reports that need
# only the birth details of one person. On the first page, on a kundli page that
# begins with "When may I meet my spouse?", and on other kundli pages.
SHELF = ("spouse", "career", "love", "wealth")
SHELF_AFTER_MEETING = ("love", "spouse", "career", "wealth")
SHELF_OTHERWISE = ("year", "career", "wealth", "karmic")


def shelf_cards(
    reports: tuple[ReportType, ...], ids: tuple[str, ...]
) -> list[dict]:
    """Takes the reports on sale and the ids of a shelf. Gives their cards in
    the order of the shelf."""
    by_id = {card["report"].id: card for card in report_cards(reports)}
    return [by_id[report_id] for report_id in ids if report_id in by_id]


def topic_buttons(reports: tuple[ReportType, ...]) -> list[dict]:
    """Takes the paid reports. Gives the buttons that show one topic only."""
    buttons = []
    for group in report_groups(reports):
        topic, word = TOPICS[group["title"]]
        buttons.append({"id": topic, "word": word})
    return buttons


def how_it_works(sales_on: bool, ai_writes: bool) -> list[dict]:
    """Takes what is switched on. Gives the three steps on the first page."""
    if not sales_on:
        deeper = (
            "Read a complete sample of each report. They cannot be bought at "
            "the moment."
        )
    elif ai_writes:
        deeper = (
            "Choose a report, pay once without any autopay, and read it a "
            "few minutes later. Keep the link and the PDF."
        )
    else:
        deeper = (
            "Choose a report, pay once without any autopay, and read it "
            "straight away. Keep the link and the PDF."
        )
    return [
        {"title": "Enter the birth details",
         "text": "Date, time and place. No sign-up, no phone number."},
        {"title": "Read your free kundli",
         "text": "Charts, dashas and clear answers, ready in a second. Save "
                 "it as a PDF."},
        {"title": "Go deeper if you like", "text": deeper},
    ]


def reasons_to_trust(source_url: str) -> list[dict]:
    """Takes the address of the source code, or "". Gives the six reasons."""
    if source_url:
        open_source = {
            "icon": "code", "title": "Open source",
            "text": "The complete code is public, so anyone can check how a "
                    "result is made.",
            "link": source_url, "link_text": "Read the code",
        }
    else:
        open_source = {
            "icon": "code", "title": "Soon open source",
            "text": "We are preparing the complete code for release, so that "
                    "anyone can check how a result is made.",
        }
    return [
        {"icon": "saturn", "title": "Positions from the real sky",
         "text": "Swiss Ephemeris, a precise astronomy library, gives the "
                 "position of every planet."},
        {"icon": "scales", "title": "Checked against other software",
         "text": "We compared 400 random charts with PyJHora, which follows "
                 "the method of Jagannatha Hora. Every sign and mahadasha "
                 "date was the same."},
        {"icon": "list", "title": "Every rule is shown",
         "text": "Each answer lists the houses, planets and points behind it. "
                 "You can check it by hand."},
        {"icon": "calm", "title": "No fear, nothing to sell on top",
         "text": "No frightening predictions, no gemstones, no paid pujas. "
                 "The remedies in our reports are simple and free."},
        {"icon": "lock", "title": "Your details stay private",
         "text": "No sign-up, no ads on the site, no tracking. Free kundlis are "
                 f"deleted after {KEEP_DAYS} days, unless you order a report."},
        open_source,
    ]
