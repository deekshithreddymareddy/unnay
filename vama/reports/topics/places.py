"""Travel and change of place: the word tables for the chapters that all reports
share.

The first part is for the Vedic chapters. The second part, from ANGLE_NAMES on,
is for the world map, which is a modern Western method.

Houses (Brihat Parashara Hora Shastra): the 3rd for journeys (11.4), the 4th
for home, land and vehicles (11.5), the 9th for visits to holy places (11.10)
and the 12th for expenses (11.13). Reading the 9th for all long journeys and
the 12th for distant places is common practice today, not a verse. The same is
true for the Moon and Rahu as the planets of movement and of foreign places.
"""

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from ..timing_words import WindowNames
from .questions import TALKS

RULES = TopicRules(
    houses={
        9: (4, "long journeys"), 12: (2, "distant places"),
        3: (2, "short trips"), 4: (1, "home"),
    },
    planets={
        "Moon": (1, "is read today as the planet of movement"),
        "Rahu": (1, "is read today as the planet of foreign places"),
    },
)

HOUSES = {
    9: "The 9th house looks beyond the horizon. The old text names visits to "
       "holy places here, and today it is read for every long journey that "
       "changes how you see the world.",
    12: "The 12th house is the far shore: hotels, airports, other languages "
        "and the cost of getting there. It also shows how well you rest in a "
        "bed that is not your own.",
    3: "The 3rd house is the house of journeys in the old list. In daily life "
       "it is the packed bag, the early train and the courage to ask a "
       "stranger for the way.",
    4: "The 4th house is the place you come back to. Before a change of place "
       "works, this house usually has its say, because it stands for roots, "
       "rooms and familiar streets.",
}

ROLES = {
    "Sun": Role(
        "trips with a clear purpose",
        "The Sun travels with a reason. In its time a visit to a capital, a "
        "head office or a person in charge may matter more than a holiday, "
        "and you tend to enjoy places where you are expected by name.",
    ),
    "Moon": Role(
        "frequent movement and the pull of home",
        "The Moon never stays long in one sign, and its time is often like "
        "that. Short stays, visits to family and changes of plan come easily, "
        "and the mood of a place may count for more than its sights.",
    ),
    "Mars": Role(
        "quick departures and active trips",
        "Mars books first and packs later. Its time suits treks, sport, "
        "field work and journeys with a target. A day of rest between two "
        "stops can keep the pleasure in it.",
    ),
    "Mercury": Role(
        "short trips, tickets, talks and languages",
        "Mercury likes timetables. Courses, fairs, meetings and weekend trips "
        "tend to multiply in its time, and learning twenty words of the local "
        "language may open more than a guidebook does.",
    ),
    "Jupiter": Role(
        "long journeys that teach something",
        "Jupiter turns a journey into a lesson. Study, teaching, holy places "
        "and visits to wise people are natural in its time, and you may come "
        "home with a wider idea of what is possible.",
    ),
    "Venus": Role(
        "pleasant trips, good company and beauty",
        "Venus chooses the window seat. Its time is kind to holidays for two, "
        "to art, food and music in other cities, and to friendships that "
        "begin on the road.",
    ),
    "Saturn": Role(
        "long stays, duties and careful plans",
        "Saturn does not travel for fun. In its time a posting, a long "
        "project or a duty may take you somewhere for months, and papers "
        "can be slow. What is arranged early tends to go smoothly.",
    ),
    "Rahu": Role(
        "foreign places and unusual routes",
        "Rahu points past the map you know. Contact with other cultures, a "
        "country nobody in your circle has seen, or work across time zones "
        "may come up. Checking each detail twice suits this time.",
    ),
    "Ketu": Role(
        "quiet places and few plans",
        "Ketu travels light. Its time may bring less wish for crowds and more "
        "for a hill, a library or a place where nobody knows you. Some trips "
        "fall away, and you may not miss them.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "You carry the month yourself. Where you go tends to follow your own "
        "wish now and not the plans of other people.",
        ("Choose one place from your lists and read about it for an evening",
         "Check which dates on your papers run out next"),
        ("Planning a trip only to prove something",
         "Leaving with a full head and an empty list"),
    ),
    2: MonthTheme(
        "The budget speaks first this month. Family wishes and the price of a "
        "journey may need one honest talk.",
        ("Write down what a trip costs in full, with food and local buses",
         "Ask at home who would like to come along"),
        ("A cheap ticket with expensive rules",
         "Promising gifts from every stop"),
    ),
    3: MonthTheme(
        "This is a month of short distances. Day trips, calls and quick visits "
        "may do more for you than one great journey.",
        ("Take a train to a town two hours away that you never visited",
         "Send a message to one contact in another city"),
        ("Too many small errands on one route",
         "Answering travel messages while you are tired"),
    ),
    4: MonthTheme(
        "Home is the place that matters now. The wish to move or to repaint "
        "the room is often the same wish in two sizes.",
        ("Bring something from a favourite place into your daily room",
         "List what your home gives you that no hotel has"),
        ("Judging your home by one bad week",
         "Rushing a change of address"),
    ),
    5: MonthTheme(
        "Travel for joy has its turn. Places with music, games, study or good "
        "company may suit you better than a strict tour.",
        ("Plan a day with no goal except pleasure",
         "Learn a song or a dish from a place on your map"),
        ("Spending the whole budget on the first day",
         "Posting each view before you have looked at it"),
        quiet="Travel for joy has its turn, on a small scale. A day out near "
              "home may suit you better than a long tour.",
        quiet_try=("Plan one day near home with no goal except pleasure",
                   "Learn a song or a dish from a place on your map"),
    ),
    6: MonthTheme(
        "The practical side comes up: forms, bookings, repairs and routines. "
        "Dull work now often makes a later trip light.",
        ("Sort tickets, copies and numbers into one folder",
         "Test the bag, the charger and the shoes you own"),
        ("Arguments at counters and help desks",
         "Squeezing a trip between two deadlines"),
    ),
    7: MonthTheme(
        "The company matters more than the destination. A journey for two, or "
        "a visit to somebody far away, is the natural theme.",
        ("Ask your travel partner for their three wishes",
         "Invite a contact from another city to a video call"),
        ("Deciding for two without asking",
         "Comparing this trip with one from years ago"),
    ),
    8: MonthTheme(
        "Plans may change below the surface. Look at the conditions closely "
        "before you fix the final dates.",
        ("Read the cancellation rules before the hotel photos",
         "Think of a second route for the trip you care about"),
        ("Rumours about a place from people who never went",
         "Holding on to a plan only because it is old"),
    ),
    9: MonthTheme(
        "The horizon calls. Long journeys, holy places, teachers and higher "
        "study stand in the light, and so does the question why you travel.",
        ("Put a first date on the journey you keep talking about",
         "Read one good book by a writer from that place"),
        ("Collecting countries like stamps",
         "Lecturing your hosts about their own city"),
        quiet="The horizon is on your mind in a quieter month. Reading, study "
              "and planning a long journey suit it better than booking one.",
        quiet_try=("Write down why the long journey you keep talking about "
                   "matters to you",
                   "Read one good book by a writer from that place"),
    ),
    10: MonthTheme(
        "Work decides the route. A meeting, a fair or a project in another "
        "city may be the reason to pack.",
        ("Tell your team which places you would gladly visit for work",
         "Add a free evening to a business trip"),
        ("Working through the only view of the sea",
         "Saying yes to each trip because it looks important"),
        quiet="Work may decide the route later. This quieter month suits "
              "getting the papers and contacts for a work trip ready.",
        quiet_try=("List the places you would gladly visit for work",
                   "Check the documents a work trip would need"),
    ),
    11: MonthTheme(
        "Friends and groups carry you further now. Somebody in your network "
        "often knows somebody in the city you think about.",
        ("Ask in one group who has lived in a place on your list",
         "Plan a reunion in a city that is new for everyone"),
        ("A group trip where nobody is in charge of the booking",
         "Following the loudest voice to a place you do not like"),
        quiet="Friends and groups can still carry you further, at a slower "
              "pace. Questions asked now may bring answers for a later trip.",
        quiet_try=("Ask in one group who has lived in a place on your list",
                   "Collect the dates that suit everyone for a later reunion"),
    ),
    12: MonthTheme(
        "Distance and rest belong together this month. Faraway places, "
        "retreats and long sleep are its natural subjects.",
        ("Keep one weekend free of screens and visitors",
         "Make a list of places where you felt truly rested"),
        ("Small costs that nobody wrote down",
         "Travelling to escape a talk that is due at home"),
    ),
}

# The book's own words for its windows and months. The tips speak about
# journeys, papers and plans instead of "a step".
NAMES = WindowNames(
    month_leads={
        "stronger": "{month} is one of your stronger months for "
                    "travel{dasha}.",
        "ordinary": "{month} gives ordinary support for travel{dasha}: "
                    "steady planning pays.",
        "quieter": "{month} is one of your quieter months for travel{dasha}: "
                   "prepare a journey rather than start it.",
    },
    month_again={
        "stronger": "{month} is still one of your stronger months for travel",
        "ordinary": "{month} is an ordinary month for travel again",
        "quieter": "{month} is still one of your quieter months for travel",
    },
    open_tip="Your strongest stretch for travel is open already. Choose the "
             "one journey or visit that matters most and begin with it.",
    near_tip="Your strongest stretch for travel opens in {start}. Get the "
             "papers for the journey that matters most ready now.",
    middle_tip="Note {start}, the first month of your strongest stretch for "
               "travel, and use the months before it for papers and plans.",
)

# Places keeps only general sentences of the shared tables: a book about
# the map has no use for tips on romance or on clients (PLAN 1.3). It has no
# chapter on Jupiter, Saturn, Rahu and Ketu in the sky: that chapter stood
# word for word in the career book, and the year ahead already dates their
# sign changes in the words of travel (places.travel_date_line).
TOPIC = Topic(
    "travel", RULES, HOUSES, ROLES, MONTHS,
    keeps=frozenset(),
    sky=False,
    areas={
        9: "long journeys", 12: "distant places", 3: "short trips",
        4: "home and roots",
    },
    names=NAMES,
    talk=TALKS["places"],
)


# --- The world map ---------------------------------------------------------

# Our plain names for the four lines. In books they are called ASC, MC, DSC
# and IC.
ANGLE_NAMES = {
    "ASC": "rising line", "MC": "peak line", "DSC": "setting line",
    "IC": "root line",
}
# What a planet and a line stand for, to be joined: "drive and pace in work
# and public life".
PLANET_WORDS = {
    "Sun": "confidence and being seen",
    "Moon": "feelings and belonging",
    "Mars": "drive and a fast pace",
    "Mercury": "talk, trade and learning",
    "Jupiter": "growth and opportunity",
    "Venus": "affection, beauty and ease",
    "Saturn": "patience and structure",
    "Rahu": "new and unfamiliar things",
    "Ketu": "quiet and letting go",
}
ANGLE_WORDS = {
    "ASC": "in how you come across", "MC": "in work and public life",
    "DSC": "with partners and other people", "IC": "in home and private life",
}

# How each of the 36 lines is read. The ten lines that earn points for a theme
# have a longer text. A reading joins the planet with the angle, as modern
# authors do. The words are our own.
LINE_TEXTS = {
    ("Sun", "MC"): (
        "Here the Sun stood at its highest point when you were born. The line "
        "is read as one of visibility: people may notice your work sooner, and "
        "you may feel more willing to stand behind it with your name. It fits "
        "a talk, an award, a first office or a project that needs a face."
    ),
    ("Jupiter", "MC"): (
        "Jupiter at its highest point is read as growth in public life. "
        "Teachers, seniors and generous clients tend to be the theme, along "
        "with openings that are larger than the job you came for. The cost "
        "may be a crowded calendar, since so much sounds worth doing."
    ),
    ("Venus", "MC"): (
        "With Venus at the top, goodwill does part of the work. The line is "
        "linked with design, hospitality, art, beauty and every job in which "
        "people have to like you first. Hard bargaining may feel less natural "
        "along it."
    ),
    ("Venus", "DSC"): (
        "Venus was setting here, and the setting point stands for the other "
        "person. Of all lines this is the one named most often for love. It "
        "is read as warmth between two people, easy company and the kind of "
        "talk that makes a short walk long."
    ),
    ("Venus", "ASC"): (
        "Venus was rising here, so its charm is read as resting on you. "
        "Others may find you easy to approach, and you may take more pleasure "
        "in clothes, food and company. First meetings are the strong side of "
        "this line."
    ),
    ("Moon", "DSC"): (
        "The Moon was setting here. The line is read as emotional closeness: "
        "people who ask how you slept and remember the answer. Feelings can "
        "also move faster along it, so a calm second meeting is worth having."
    ),
    ("Jupiter", "DSC"): (
        "Jupiter was setting here, which is read as luck with people. "
        "Partners, hosts and friends may widen your view, and some of them "
        "tend to have a teacher's streak. It is a line for someone who likes "
        "to grow by company."
    ),
    ("Moon", "IC"): (
        "The Moon stood at its lowest point here, under your feet. It is the "
        "line most often linked with feeling at home. A rented room may soon "
        "seem like your own, old memories can come up, and sleep and slow "
        "mornings matter more than plans."
    ),
    ("Venus", "IC"): (
        "Venus at the lowest point is read as a gentle private life. Think of "
        "a pleasant room, good food on a small table and neighbours who greet "
        "you. The line asks for little activity. It suits a stay where the "
        "evenings are the best part."
    ),
    ("Jupiter", "IC"): (
        "Jupiter at the lowest point is read as a generous home. There may be "
        "more space, more guests and a hopeful mood behind the door. Study at "
        "home, a family visit or a quiet month with books belongs to this "
        "line."
    ),
    ("Sun", "ASC"): (
        "The Sun was rising here. The line is read as a place of confidence, "
        "where you may speak up sooner and be taken for the one in charge."
    ),
    ("Sun", "DSC"): (
        "The Sun was setting here. Strong, visible people may play the larger "
        "part along this line, and you may learn by standing next to them."
    ),
    ("Sun", "IC"): (
        "The Sun was at its lowest point here. The line is read as pride in "
        "home and origin, and as a good place to ask where you come from."
    ),
    ("Moon", "ASC"): (
        "The Moon was rising here. You may show your feelings more openly "
        "along this line and pick up the mood of a street within minutes."
    ),
    ("Moon", "MC"): (
        "The Moon was at its highest point here. The line is read as contact "
        "with the public, for instance in care, food, travel or media."
    ),
    ("Mercury", "ASC"): (
        "Mercury was rising here. Conversation tends to come easily along "
        "this line, and you may pass for younger and quicker than at home."
    ),
    ("Mercury", "MC"): (
        "Mercury was at its highest point here. The line is read as busy work "
        "with words, numbers and trade, with a phone that rarely rests."
    ),
    ("Mercury", "DSC"): (
        "Mercury was setting here. Talkative, curious people may cross your "
        "way along it, and a good question can start a friendship."
    ),
    ("Mercury", "IC"): (
        "Mercury was at its lowest point here. The line is read as a home "
        "full of books, calls and visitors, good for study and writing."
    ),
    ("Jupiter", "ASC"): (
        "Jupiter was rising here. It is read as optimism that others can see, "
        "and as a place where doors may open because you expect them to."
    ),
    ("Mars", "ASC"): (
        "You may act faster and look more direct. Sport and hands-on work "
        "fit, long waiting does not."
    ),
    ("Mars", "MC"): (
        "Work can feel like a race. That may suit a start-up phase, a "
        "workshop or a contest."
    ),
    ("Mars", "DSC"): (
        "Other people may be frank and competitive. A sparring partner is "
        "easier to find than a quiet one."
    ),
    ("Mars", "IC"): (
        "Home may be a busy place with projects and noise. Rest needs a fixed "
        "hour."
    ),
    ("Saturn", "ASC"): (
        "You may come across as older and more serious. It suits a time of "
        "study or of working alone."
    ),
    ("Saturn", "MC"): (
        "Progress at work is read as slow and lasting. Responsibility may "
        "arrive before praise."
    ),
    ("Saturn", "DSC"): (
        "People may take longer to warm to you. The few who do tend to be "
        "reliable."
    ),
    ("Saturn", "IC"): (
        "A home here can feel bare at first. Simple rooms and clear duties "
        "are its better side."
    ),
    ("Rahu", "ASC"): (
        "You may try out a new version of yourself. Curiosity helps, and so "
        "does one friend who knows the old one."
    ),
    ("Rahu", "MC"): (
        "Work may take unusual turns, with technology or foreign contacts. "
        "Plans tend to change on the way."
    ),
    ("Rahu", "DSC"): (
        "You may meet people quite unlike those at home. Knowing them takes "
        "more than one evening."
    ),
    ("Rahu", "IC"): (
        "Home habits may be turned around here. It suits a season of trying "
        "things more than a settled year."
    ),
    ("Ketu", "ASC"): (
        "You may prefer to watch and not to be watched. A quiet visitor is "
        "at ease here."
    ),
    ("Ketu", "MC"): (
        "Titles and targets may matter less. Research and work behind the "
        "scenes fit better."
    ),
    ("Ketu", "DSC"): (
        "Company may feel optional. A few deep talks suit this line more than "
        "many contacts."
    ),
    ("Ketu", "IC"): (
        "It is read as a simple, inward home. Reflection comes easily and "
        "decoration seems beside the point."
    ),
}

# Why a city is on a list, short enough for a table.
SHORT_REASONS = {
    ("Sun", "MC"): "being seen for your work",
    ("Jupiter", "MC"): "growth and wider openings",
    ("Venus", "MC"): "goodwill and creative work",
    ("Venus", "DSC"): "warmth between two people",
    ("Venus", "ASC"): "charm at the first meeting",
    ("Moon", "DSC"): "closeness and care",
    ("Jupiter", "DSC"): "people who help you grow",
    ("Moon", "IC"): "feeling at home",
    ("Venus", "IC"): "a gentle, pleasant home",
    ("Jupiter", "IC"): "a generous, hopeful home",
}

# What kind of visit goes with the closest planet, short enough for a table.
VISITS = {
    "Sun": "a talk or a proud moment",
    "Moon": "family and old friends",
    "Mars": "sport, a trek or a contest",
    "Mercury": "a course, a fair, good talks",
    "Jupiter": "study, teachers, wide plans",
    "Venus": "music, food and company",
    "Saturn": "quiet work on a long task",
    "Rahu": "something you never tried",
    "Ketu": "silence and a light bag",
}


# --- Hubs, capitals and life abroad ----------------------------------------

# A city of at least this many people may lead a list, stand in the key
# points or get an idea card. Smaller places stay in the tables and in one
# "Also close" line, because a buyer can rarely act on a small island.
BIG_CITY = 500_000
# A national capital counts as a big city from this many people on.
SMALLEST_CAPITAL = 50_000
# The national capitals of our list that have fewer than BIG_CITY people.
# cities.json has no capital flag, so they are listed here by GeoNames id.
CAPITALS = (
    "3703443",  # Panama City
    "588409",  # Tallinn
    "3352136",  # Windhoek
    "2179537",  # Wellington
    "2172517",  # Canberra
    "290030",  # Doha
    "3621849",  # San Jose, Costa Rica
    "2088122",  # Port Moresby
    "933773",  # Gaborone
    "3378644",  # Georgetown
    "146268",  # Nicosia
    "934154",  # Port Louis
    "290340",  # Manama
    "3374333",  # Praia
    "3413829",  # Reykjavik
    "1282027",  # Male
    "1252416",  # Thimphu
    "2198148",  # Suva
    "1820906",  # Bandar Seri Begawan
    "285787",  # Kuwait City
    "3573890",  # Port of Spain
    "4035413",  # Apia
    "241131",  # Victoria, Seychelles
    "4032402",  # Nuku'alofa
)

# Cities that many people from India move to for work or study, by region.
# Every one of them is in vama/data/cities.json (GeoNames ids).
HUBS = (
    ("In the Gulf", (
        "292223",  # Dubai
        "292968",  # Abu Dhabi
        "290030",  # Doha
    )),
    ("In South-East Asia", (
        "1880252",  # Singapore
        "1735161",  # Kuala Lumpur
    )),
    ("In Europe", (
        "2643743",  # London
        "2950159",  # Berlin
    )),
    ("In North America", (
        "6167865",  # Toronto
        "6173331",  # Vancouver
        "5913490",  # Calgary
        "5128581",  # New York
        "5391959",  # San Francisco
    )),
    ("In Australia and New Zealand", (
        "2147714",  # Sydney
        "2158177",  # Melbourne
        "2193733",  # Auckland
    )),
)

# How a slower line between 500 and 1,100 km may colour a visit.
SLOW_PACE = {
    "Saturn": "a slower, more serious pace",
    "Mars": "a quicker pace",
    "Rahu": "something unfamiliar",
}

# The five signs that astrologers read today for life in distant places
# (modern practice; PLAN 1.6). {lord} and {house} are filled in.
ABROAD_SIGNS = {
    "twelfth": "Your 12th lord, {lord}, sits in your {house} house",
    "ninth": "Your 9th lord, {lord}, sits in your {house} house",
    "lagna": "Your lagna lord, {lord}, sits in your {house} house",
    "rahu": "Rahu, read today as the planet of foreign places, {where}",
    "dasha": "{lord}, lord of your {period} until {end}, {how}",
    "dasha_next": "{lord}, lord of your next antardasha from {start}, {how}",
}
# The same signs when they are not there, for the proof box.
ABROAD_MISSING = {
    "twelfth": "12th lord in the 1st, 9th or 12th house: no",
    "ninth": "9th lord in the 1st, 9th or 12th house: no",
    "lagna": "Lagna lord in the 9th or 12th house: no",
    "rahu": "Rahu in the 9th or 12th house, or with their lords: no",
    "dasha": "A dasha lord of the next six months linked with the 9th or "
             "12th house: no",
}
# What the count tends to mean. The keys are the most signs for each text.
ABROAD_READINGS = (
    (1, "So your chart does not lean strongly either way. A move or a stay "
        "tends to follow your own plans more than your planets."),
    (3, "Such a chart is often read as one that brings contact with distant "
        "places, through journeys, work or people, without saying where it "
        "leads."),
    (5, "Charts like this are often read as open to a life that crosses "
        "borders, through work, study or family. Many people with such a "
        "chart still live happily where they were born."),
)
# The same three in a few words, for the box at the top of the report.
ABROAD_SHORT = (
    (1, "Your chart does not lean strongly either way"),
    (3, "Often read as contact with distant places"),
    (5, "Often read as open to a life that crosses borders"),
)

# Each house as a side of travel, for the days of the year ahead. The same
# idea as the month themes above: our own wording (modern method).
TRAVEL_AREAS = {
    1: "how you travel", 2: "the travel budget", 3: "short trips",
    4: "home and roots", 5: "trips for joy", 6: "papers and bookings",
    7: "travel with others", 8: "plans that change", 9: "long journeys",
    10: "work trips", 11: "trips with friends", 12: "distant places and rest",
}
# What a planet that enters a house tends to bring to that side of travel.
PLANET_STEPS = {
    "Sun": "light falls on",
    "Mars": "more pace in",
    "Mercury": "talks, tickets and papers about",
    "Jupiter": "more room for",
    "Venus": "ease and good company in",
    "Saturn": "slow, steady work on",
    "Rahu": "new and unusual turns in",
}
# "What helps" for the houses of travel, in place of the general lines.
HOUSE_HELPS = {
    9: "Plan one journey a year that teaches you something, and write down "
       "afterwards what it changed.",
    12: "Keep the evening before a long trip free for rest and the last "
        "papers.",
    3: "Keep a small bag half packed for short trips. It makes a yes "
       "easier.",
    4: "Take one familiar thing on every journey. Home travels well in "
       "small objects.",
}

# How a rising sign tends to settle into a new place, and how the Moon's
# sign tends to meet a new city and missing home, by the element of the sign
# (fire, earth, air, water: the usual order from Aries). The elements are
# classical; these travel readings are our own wording (modern method). They
# stand in place of the general lagna and Moon texts in this book.
SETTLE_LAGNA = (
    "A fire sign rising tends to meet a new place head on: you may explore "
    "first and unpack later, and a city often feels like an adventure before "
    "it feels like home.",
    "An earth sign rising tends to settle into a new place through routine: "
    "a fixed way to work, a known shop and a tidy room make a city your own.",
    "An air sign rising tends to settle into a new place through people: a "
    "few good conversations, a class or a club can open a city to you.",
    "A water sign rising tends to take in the mood of a new place slowly: "
    "the first weeks may feel strange, and a quiet corner of your own helps "
    "you settle.",
)
SETTLE_MOON = (
    "With the Moon in a fire sign, a new city tends to lift your mood at "
    "first; missing home may show later as restlessness, which plans and "
    "outings ease.",
    "With the Moon in an earth sign, missing home tends to ease once daily "
    "life is in order: familiar food, a regular bedtime and a steady week.",
    "With the Moon in an air sign, missing home tends to ease through talk: "
    "regular calls and new friends matter more to you than the place itself.",
    "With the Moon in a water sign, missing home may be felt deeply in the "
    "first months; a few things from home near you tend to help.",
)
SETTLE_HELPS = {
    "lagna": "In the first week in a new place, do the one thing your rising "
             "sign settles through, before anything else.",
    "moon": "Before a long stay, plan how you will keep in touch with home "
            "in the first month.",
}
