"""Marriage timing: the word tables of the Marriage Timing Report.

The first part is for the chapters that all reports share. The second part is
for the chapters that only this report has. The report speaks to one person who
hopes to meet a partner, or who has met someone and thinks about marriage.

Where the houses and planets come from (BPHS is Brihat Parashara Hora Shastra,
PD is Phaladeepika). They are those of vama/spouse_timing.py:

- 7th house, marriage: BPHS 11.8 and PD 1.13.
- 2nd house, family: BPHS 11.3.
- 5th house: the old lists say learning and intelligence (BPHS 11.6). Reading
  it as romance is modern.
- 11th house, fulfilment of wishes: BPHS 11.12 and PD 1.15.
- Venus, the planet of marriage: PD 15.16. Jupiter, the planet whose blessing
  is asked for a marriage: a common reading of PD 15.16 and of the muhurta
  books, which want Jupiter well placed for a wedding.

All other tables carry these old meanings over to modern life in our own
words, and the report says so. None of them describes looks, caste, religion,
income or gender.
"""

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from ..timing_words import WindowNames
from .love_sky import MARRIAGE_PASSING
from .questions import TALKS

# The order decides which planets get a section of their own. The points behind
# the dates are those of vama/spouse_timing.py, not these.
RULES = TopicRules(
    houses={
        7: (4, "marriage"), 2: (2, "family"), 5: (2, "romance"),
        11: (2, "hopes fulfilled"),
    },
    planets={
        "Venus": (3, "is the planet of love and marriage"),
        "Jupiter": (2, "is the planet that blesses marriage"),
    },
)

HOUSES = {
    7: "The 7th house is the door through which another person comes into "
       "your life to stay. For the question of this report it is the main "
       "house: its sign, its planets and its lord describe the meeting and "
       "the bond that may follow.",
    2: "The 2nd house is the family table, the one you come from and the one "
       "you may set up. It shows how a new person is welcomed, and how words "
       "and money are handled once two lives share one kitchen.",
    5: "The 5th house is about liking somebody before anything is decided: "
       "attraction, courtship and the pleasure of a good conversation. Today "
       "it is read for romance. The old lists call it the house of "
       "intelligence.",
    11: "The 11th house is where long-held wishes come true, often through "
        "friends and introductions. Many people meet a partner through "
        "somebody they already know, and that path runs through this house.",
}

# The tip at the end of each house page, in place of the general tips of the
# meaning tables (book.house_section), which speak about money, study or
# daily habits. Our own words, about meeting a partner.
HOUSE_TIPS = {
    7: "Name a small annoyance on the day it happens, while it is still "
       "small. Two people who can do that tend to build a calm home.",
    2: "When you like someone, an easy meal with both families tells you "
       "more than a formal visit.",
    5: "Give liking a few relaxed meetings before you decide. A good "
       "conversation is a fair start.",
    11: "Tell two or three friends you trust that you are open to an "
        "introduction.",
}

# The tip at the end of "How strong these planets are", in place of a
# general one about work.
PLANETS_TIP = (
    "Each planet page below gives the next antardasha of that planet. Note "
    "those dates next to your strongest stretch."
)

# The short texts have at most 30 letters, because they stand in tables that
# can show the same planet several times.
ROLES = {
    "Sun": Role(
        "clarity about what you want",
        "The Sun makes your own wishes plain. In its time you may stop "
        "drifting through introductions and say clearly who you are looking "
        "for, and parents or seniors may voice an opinion of their own.",
    ),
    "Moon": Role(
        "feelings and family warmth",
        "The Moon opens the heart and turns it towards home. Its time may make "
        "you long for company and notice small kindnesses, and the older women "
        "of the family often take an interest in your plans.",
    ),
    "Mars": Role(
        "a push to act on attraction",
        "Mars cuts the waiting short. In its time you may decide fast, speak "
        "first or ask for an answer, which can move a slow matter forward if "
        "the other person is given time to keep up.",
    ),
    "Mercury": Role(
        "talk, messages and introductions",
        "Mercury fills the phone. Profiles, calls and long conversations "
        "belong to its time, and a person may win you over with words before "
        "anything else.",
    ),
    "Jupiter": Role(
        "blessing, trust and advice",
        "Jupiter is read as the planet that blesses a marriage. Its time tends "
        "to bring good advice, helpful elders and a wish for a bond built on "
        "shared values, so serious proposals often come up now.",
    ),
    "Venus": Role(
        "affection and attraction",
        "Venus is the planet of love and marriage itself. Its time tends to "
        "make you warmer and more noticed, invitations come more easily, and a "
        "relationship can find its tender side.",
    ),
    "Saturn": Role(
        "patience and commitment",
        "Saturn slows things down so that they can last. Its time may bring a "
        "sober and serious kind of match, and a promise made now tends to be "
        "well thought through.",
    ),
    "Rahu": Role(
        "new circles, unusual meetings",
        "Rahu pulls you towards the unfamiliar: a person from another city or "
        "background, or a way of meeting that nobody planned. Attraction can "
        "be strong and sudden, so a little time before deciding is useful.",
    ),
    "Ketu": Role(
        "inner clarity, fewer people",
        "Ketu makes you choosy. Crowds and small talk may lose their charm in "
        "its time, and you may know quickly who is not right, which leaves "
        "room for the one person who is.",
    ),
}

# A quieter month uses "quiet" and "quiet_try" instead of a theme that
# pushes (book.month_card). No theme begins with "The Sun": the card adds
# its own sentence about the Sun's house.
MONTHS = {
    1: MonthTheme(
        "Your own house is lit this month, so how you come across matters. "
        "People notice your mood and manner, and it is easier to say what "
        "you are looking for.",
        ("Write two lines about the partner you hope for",
         "Say yes to one invitation you would usually refuse"),
        ("Waiting to be asked when you could ask",
         "Judging yourself by one quiet week"),
        quiet="Your own house is lit, while the longer periods are quiet. A "
              "good month to get clear about what you want, and to look after "
              "yourself.",
        quiet_try=("Write two lines about the partner you hope for",
                   "Rest and plan before the busier months"),
    ),
    2: MonthTheme(
        "Family and the words spoken at home are in focus. Relatives may raise "
        "the subject of marriage, and how you answer them shapes the next "
        "steps.",
        ("Tell one trusted relative what matters to you",
         "Set a fair budget for the months of meeting people"),
        ("Letting others describe your wishes for you",
         "Promises about money that are only spoken"),
    ),
    3: MonthTheme(
        "Small efforts carry far now: a reply, a call, a short visit. "
        "Siblings, cousins and neighbours may know of somebody, and a light "
        "conversation can open a door.",
        ("Answer the messages you have left waiting",
         "Join one short outing with people of your age"),
        ("Reading too much into a slow reply",
         "Sending a long message late at night"),
        quiet="Messages and short visits are in view, though the longer "
              "periods are quiet. Keep in touch without expecting quick "
              "answers.",
        quiet_try=("Answer the messages you have left waiting",
                   "Catch up with a cousin or a neighbour you like"),
    ),
    4: MonthTheme(
        "Home is the theme: your own peace of mind and the place you come "
        "from. A calm, settled feeling makes it easier to meet people without "
        "strain.",
        ("Visit your home town or an old family friend",
         "Put your own room and routine in order"),
        ("Staying at home whenever you are invited out",
         "Moving house in a hurry"),
    ),
    5: MonthTheme(
        "Liking and being liked come more easily. Films, music, hobbies and "
        "good conversation are the natural setting for a first spark this "
        "month.",
        ("Go to a class, a show or a game that you enjoy",
         "Let a friendly talk run longer than planned"),
        ("Taking a fun evening for a promise",
         "Keeping score of who wrote first"),
        quiet="Hobbies and good conversation are in view, while the longer "
              "periods are quiet. Enjoy them for their own sake, without "
              "waiting for a spark.",
        quiet_try=("Go to a class, a show or a game that you enjoy",
                   "Spend an evening with friends who make you laugh"),
    ),
    6: MonthTheme(
        "Daily routine and work take most of your hours. A person you see "
        "often, at work or on the way, may turn out to be more interesting "
        "than you thought.",
        ("Keep one evening each week free of work",
         "Be friendly with the people you see every day"),
        ("Letting a busy week swallow every plan",
         "Office talk about your private life"),
    ),
    7: MonthTheme(
        "Your house of partnership is lit this month, the house that speaks "
        "most directly to the question of this report. Introductions, "
        "meetings and serious talks get extra light.",
        ("Meet the person you have only written to",
         "Give a promising introduction a second meeting"),
        ("Deciding after one awkward first meeting",
         "Agreeing to something only to please others"),
        quiet="Your house of partnership is lit, but the longer periods are "
              "quiet. A good month to get clear about what you want, not to "
              "push a decision.",
        quiet_try=("Write down what matters most to you in a partner",
                   "Get to know someone you have already met a little "
                   "better"),
    ),
    8: MonthTheme(
        "Matters below the surface come up: trust, privacy and shared money. "
        "This month suits honest talks with someone you already know more than "
        "a first meeting.",
        ("Ask what you would like to know, kindly and directly",
         "Keep private news private for now"),
        ("Searching old messages for doubts",
         "Pressing somebody for a quick answer"),
    ),
    9: MonthTheme(
        "Values, teachers and long journeys are in view. A person met through "
        "learning, travel or a gathering of shared beliefs may feel close "
        "quickly.",
        ("Attend a talk, a festival or a family function",
         "Ask an elder whose marriage you admire how they chose"),
        ("Turning a difference of opinion into a debate",
         "Speaking to elders for a person who is not there"),
        quiet="Values, teachers and long journeys are in view, while the "
              "longer periods are quiet. Learning and good company suit this "
              "month more than a decision.",
        quiet_try=("Attend a talk, a festival or a family function",
                   "Ask an elder whose marriage you admire how they chose"),
    ),
    10: MonthTheme(
        "Work and your public role are loud. Professional contacts, events and "
        "your standing among colleagues can lead to introductions.",
        ("Go to the professional event you usually skip",
         "Talk with your family about your plans for the next years"),
        ("Letting work fill the evenings you had kept free",
         "Treating a first meeting like an interview"),
    ),
    11: MonthTheme(
        "Friends and wishes fill the month. A friend may introduce you to "
        "somebody, and group outings suit meeting people better than formal "
        "settings.",
        ("Tell close friends that you are open to meeting someone",
         "Say yes to a group trip or a celebration"),
        ("Comparing your story with those of your friends",
         "Spending time only with people who are already in pairs"),
        quiet="Friends and wishes are in view, while the longer periods are "
              "quiet. Time with good friends is worth having for its own "
              "sake.",
        quiet_try=("Say yes to a group trip or a celebration",
                   "Help a friend with a plan of their own"),
    ),
    12: MonthTheme(
        "The pace slows and turns inward. Rest, a journey or quiet time alone "
        "can show you clearly what you want, and a person from far away may "
        "appear.",
        ("Plan a short trip to a place that is new to you",
         "Rest well before a busier season"),
        ("Spending money to lift a low mood",
         "Reading a quiet month as a sign that nothing moves"),
    ),
}

# A marriage book: the shared chapters keep love and home sentences, read
# D9 for marriage, call the 7th house by its marriage name, and leave out
# the chapter on the sky, because the marriage timing already counts
# Jupiter and Saturn in its scores (PLAN 1.3).
#
# The marriage score counts Jupiter and Saturn over the three marriage
# points, not from the Moon, so the chapter on dates does not say where they
# stand from the Moon (moon_sky). A quietest stretch that still averages 5.5
# or more is "least supported, still supportive on our scale". A quieter
# month card opens with a short sentence: its quiet theme follows, so "prepare
# this theme rather than launch it" is not said on every such card. The
# nearest run of stronger months has one name in the key points, the tips,
# the card tags and "The next 12 months": "stronger" is the band word of the
# chapter on dates, so the same months are never "good" in one place and
# "stronger" in another.
NAMES = WindowNames(
    nearest="nearest run of stronger months",
    nearest_line="Your nearest run of stronger months is {dates}.",
    supportive_note="still supportive on our scale",
    supportive_line=(
        "Even these months average 5.5 or more, the mark that our scale "
        "calls supportive."
    ),
    month_leads={
        "stronger": "{month} is one of your stronger months for this "
                    "theme{dasha}.",
        "ordinary": "{month} gives ordinary support{dasha}: steady work on "
                    "this theme pays.",
        "quieter": "{month} is one of your quieter months{dasha}.",
    },
)

TOPIC = Topic(
    "marriage", RULES, HOUSES, ROLES, MONTHS,
    keeps=frozenset({"love", "home"}),
    marriage=True,
    areas={7: "marriage and partnership"},
    names=NAMES,
    sky=False,
    moon_sky=False,
    division="D9",
    talk=TALKS["spouse"],
    passing=MARRIAGE_PASSING,
)


# --- The 7th house, Venus and Jupiter --------------------------------------

# How things tend to move with the kind of sign on the 7th house. The three
# kinds (movable, fixed, dual) are classical (BPHS 4); this reading of them for
# a marriage is a modern one.
SIGN_KIND_WORDS = {
    "movable": "a bond may start quickly once the right person appears, and "
               "decisions are often made on the move",
    "fixed": "a bond tends to grow slowly and then hold firmly, so the first "
             "meetings may feel unhurried",
    "dual": "there may be a period of comparing and second thoughts before a "
            "choice settles, which is a normal part of choosing well",
}

# Where Jupiter sits, read for marriage. Our own modern wording of the houses.
JUPITER_BY_HOUSE = {
    1: "people tend to trust you, and elders may take a kind interest in your "
       "marriage plans",
    2: "the family circle tends to support a match, and sensible talk about "
       "money and values comes naturally",
    3: "your own effort, messages and courage tend to open doors more than "
       "waiting does",
    4: "a peaceful home and the goodwill of the family tend to matter in your "
       "choice",
    5: "good judgement in love is favoured, and you may be drawn to a "
       "thoughtful person who likes to learn",
    6: "a match may grow out of daily routine or work, and patience with "
       "small problems helps it along",
    7: "Jupiter sits in the house of marriage itself, which the tradition "
       "reads as a blessing on partnership",
    8: "trust tends to grow slowly, and a bond deepens through private talks "
       "and shared plans",
    9: "values, teachers and elders may guide the choice, and shared beliefs "
       "can bring two people close",
    10: "your work and your good name may bring introductions, and respect "
        "for each other's goals matters",
    11: "friends and well-wishers may help, and a long-held wish tends to "
        "find its way",
    12: "a person from far away, or a meeting during travel, is possible, and "
        "quiet generosity marks your way of caring",
}

# Where the lord of the D9 7th house sits in D9: what the bond grows through.
D9_LORD_WORDS = {
    1: "your own effort and personality",
    2: "family life and shared savings",
    3: "talk, short trips and doing things side by side",
    4: "a settled and peaceful home",
    5: "shared fun, ideas and creativity",
    6: "daily routines and solving problems together",
    7: "partnership itself, two people as equals",
    8: "trust and the private side of life",
    9: "shared values, learning and travel",
    10: "work and a shared public role",
    11: "friends and shared hopes",
    12: "quiet time, rest and distant places",
}

# What a Venus in each dignity of D9 tends to add over the years, in our own
# words. D9 has no moolatrikona, so "own" stands for both.
VENUS_D9_WORDS = {
    "exalted": "affection tends to grow richer with the years",
    "own": "your way of loving tends to stay steady and dependable",
    "friend": "closeness tends to settle well once trust is there",
    "neutral": "your way of loving tends to follow the birth chart",
    "enemy": "closeness may need conscious care before it feels easy",
    "debilitated": "affection may show more in deeds than in words, and "
                   "practice makes it easier",
}

# The four elements of the sign on the 7th house, and the settings in which a
# first meeting may feel easy. The elements are classical (BPHS 4); the
# settings are a modern reading.
SETTING_BY_ELEMENT = (
    ("fire", "lively places where something happens, such as sport, travel "
             "or an event"),
    ("earth", "calm and practical settings, such as a shared meal, a walk or "
              "a family visit"),
    ("air", "places made for talking, such as a class, a club or a gathering "
            "of friends"),
    ("water", "quiet, personal settings where feelings can be shared without "
              "hurry"),
)


# --- Before, during and after the window -----------------------------------

# What the antardasha that runs before the best window suits, while you wait.
PREPARE_BY_PLANET = {
    "Sun": "getting clear about your own goals and what you would like in a "
           "partner",
    "Moon": "looking after your peace of mind and spending time with family",
    "Mars": "finishing what holds you back, such as studies or a move",
    "Mercury": "meeting people, describing yourself honestly and replying to "
               "messages",
    "Jupiter": "asking people whose marriages you respect how they chose",
    "Venus": "enjoying social life and letting new friendships grow",
    "Saturn": "building a steady base of work and daily routine",
    "Rahu": "trying new circles while keeping your own judgement",
    "Ketu": "learning what you do not want, which narrows the search usefully",
}

# What the first years of a partnership may centre on in each antardasha.
GROWTH_BY_PLANET = {
    "Sun": "finding a fair balance of who decides what, and respect for each "
           "other's work",
    "Moon": "making a home feel warm and learning each other's moods",
    "Mars": "energy for shared projects, and learning to disagree fairly",
    "Mercury": "a lot of talk and planning, from budgets to holidays",
    "Jupiter": "growth, good advice from elders and shared values",
    "Venus": "affection, comfort and time spent enjoying life together",
    "Saturn": "duties, routines and building something that lasts",
    "Rahu": "new places or unusual plans, and getting used to change together",
    "Ketu": "quiet closeness and letting go of habits from single life",
}
