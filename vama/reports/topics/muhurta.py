"""Good dates: the word tables for the chapters that all reports share.

The houses depend on what is begun, so each activity has its own Topic. What a
planet and a month do for a beginning is the same for all of them.

Houses: Brihat Parashara Hora Shastra 11.2-13, one verse for each house. The
4th stands there for land, houses and vehicles, the 7th for trade and travel,
the 3rd for journeys, the 5th for learning. Contracts under the 7th and papers
under the 3rd are modern readings of these. The natural planets of a house are
from Phaladeepika 15.17. Mars for land and Venus for vehicles are the usual
meanings of these planets (Phaladeepika, chapter 2).
"""

from typing import NamedTuple

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from ..timing_words import WindowNames
from .questions import talk_for_date

# What follows after "your", such as "The houses of your launch".
NAMES = {
    "business": "launch",
    "home": "new home",
    "vehicle": "vehicle",
    "property": "property",
    "contract": "contract",
    "journey": "journey",
    "study": "studies",
    "wedding": "wedding",
}

RULES = {
    "business": TopicRules(
        houses={
            10: (4, "enterprise"), 7: (2, "trade"), 11: (2, "gains"),
            2: (1, "funds"),
        },
        planets={
            "Mercury": (1, "is the planet of trade"),
            "Jupiter": (1, "is a natural planet of the 10th house"),
        },
    ),
    "home": TopicRules(
        houses={
            4: (4, "home"), 11: (2, "wishes fulfilled"), 2: (1, "family"),
            1: (1, "the self"),
        },
        planets={
            "Moon": (1, "is the natural planet of home"),
            "Mars": (1, "is the planet of land and walls"),
        },
    ),
    "vehicle": TopicRules(
        houses={
            4: (4, "vehicles"), 11: (2, "gains"), 3: (1, "short trips"),
            2: (1, "savings"),
        },
        planets={
            "Venus": (1, "is the planet of vehicles and comfort"),
            "Moon": (1, "is a natural planet of the 4th house"),
        },
    ),
    "property": TopicRules(
        houses={
            4: (4, "land and property"), 11: (2, "gains"), 2: (1, "savings"),
            9: (1, "good fortune"),
        },
        planets={
            "Mars": (1, "is the planet of land"),
            "Mercury": (1, "is a natural planet of the 4th house"),
        },
    ),
    "contract": TopicRules(
        houses={
            7: (4, "agreements"), 3: (2, "papers and messages"),
            11: (2, "gains"), 2: (1, "words and money"),
        },
        planets={
            "Mercury": (1, "is the planet of writing"),
            "Jupiter": (1, "is the planet of good counsel"),
        },
    ),
    "journey": TopicRules(
        houses={
            9: (4, "long journeys"), 3: (2, "short trips"),
            12: (1, "distant places"), 7: (1, "travel and meetings"),
        },
        planets={
            "Moon": (1, "is the planet of movement"),
            "Jupiter": (1, "is a natural planet of the 9th house"),
        },
    ),
    "study": TopicRules(
        houses={
            5: (4, "learning"), 4: (2, "schooling"), 9: (2, "teachers"),
            2: (1, "speech and memory"),
        },
        planets={
            "Mercury": (1, "is the planet of study"),
            "Jupiter": (1, "is the planet of teachers"),
        },
    ),
    "wedding": TopicRules(
        houses={
            7: (4, "marriage"), 2: (2, "family"), 11: (2, "wishes fulfilled"),
            5: (1, "affection"),
        },
        planets={
            "Venus": (2, "is the natural planet of marriage"),
            "Jupiter": (1, "is the planet of blessings"),
        },
    ),
}

HOUSES = {
    "business": {
        10: "The 10th house is the signboard over the door. It shows how a "
            "venture stands in public and how well you carry the weight of "
            "being the person in charge.",
        7: "The 7th house is the counter, with you on one side and everybody "
           "else on the other: customers, suppliers and partners.",
        11: "The 11th house shows what comes in once the doors are open, and "
            "who tells others about you.",
        2: "The 2nd house is the cash box and the price list. It speaks about "
           "what you keep back and how plainly you name your price.",
    },
    "home": {
        4: "The 4th house is the home itself: its walls, its kitchen, and the "
           "feeling of closing your own door in the evening.",
        11: "The 11th house shows wishes that come true. A place you have "
            "long pictured to yourself belongs here.",
        2: "The 2nd house stands for the people who eat at your table and for "
           "the things you bring along from the old place.",
        1: "The 1st house is you. A home that fits your own rhythm is easier "
           "to live in than one that only looks right.",
    },
    "vehicle": {
        4: "The 4th house carries vehicles in the old texts, next to land and "
           "houses. It shows how much ease they may add to your days.",
        11: "The 11th house is where a wish becomes a thing you can touch, "
            "with a key and a number plate.",
        3: "The 3rd house is the daily road: short trips, errands and visits "
           "to people near you. A vehicle earns its place here.",
        2: "The 2nd house is your savings. It shows how comfortably a large "
           "purchase sits beside all the smaller ones.",
    },
    "property": {
        4: "The 4th house is land, fields and buildings. It shows how you "
           "relate to a piece of ground that carries your name.",
        11: "The 11th house shows what remains in your hands when the papers "
            "are done.",
        2: "The 2nd house stands for what a family gathers over the years. "
           "Property is one of the slowest forms of it.",
        9: "The 9th house is the favourable wind: a fair seller, an honest "
           "clerk, good advice at the right hour.",
    },
    "contract": {
        7: "The 7th house is the other side of the table. An agreement is "
           "only as good as the understanding between both chairs.",
        3: "The 3rd house is the paper itself: drafts, letters, messages and "
           "the hand that writes the name.",
        11: "The 11th house shows what both sides hope to have once the "
            "agreement is kept.",
        2: "The 2nd house stands for the given word and for the figures in "
           "it. Clear terms are its natural language.",
    },
    "journey": {
        9: "The 9th house is the long road, with everything it teaches: other "
           "towns, other customs, teachers you did not expect.",
        3: "The 3rd house is the short road and the courage to set out at "
           "all. Packing, tickets and messages belong to it.",
        12: "The 12th house is the far end of the road, where nobody knows "
            "your name and the nights are spent in a strange bed.",
        7: "The 7th house stands for the people you meet and travel with. "
           "The old texts count travel itself among its matters.",
    },
    "study": {
        5: "The 5th house is the mind at play with an idea. It shows how you "
           "understand things, and what you enjoy finding out.",
        4: "The 4th house is the desk and the classroom: the settled place in "
           "which learning becomes a habit.",
        9: "The 9th house stands for teachers and higher learning. The right "
           "guide may save you a long detour.",
        2: "The 2nd house holds what you can repeat aloud. The old texts put "
           "speech and memorised learning here.",
    },
    "wedding": {
        7: "The 7th house is the person who stands beside you on that day, "
           "and the daily life that starts the morning after.",
        2: "The 2nd house is the family that grows by one more place at the "
           "table. Two households meet here.",
        11: "The 11th house is the circle of guests and friends, and the wish "
            "that has brought all of them together.",
        5: "The 5th house is affection: the jokes, the songs and the warmth "
           "that no guest list can plan.",
    },
}

ROLES = {
    "Sun": Role(
        "a start under your own name, seen by others",
        "The Sun likes a start with a face to it. In its time it helps to say "
        "openly what you are beginning and who answers for it. Elders and "
        "officials tend to notice, for better or worse.",
    ),
    "Moon": Role(
        "a start that needs the right mood and company",
        "The Moon begins things by feeling. Plans may change twice before "
        "lunch in its time, yet a start that your people are happy with tends "
        "to find a warm welcome.",
    ),
    "Mars": Role(
        "a quick start, with little patience for delay",
        "Mars wants to begin before the chairs are set out. Its time is good "
        "for the first hard push, and a checklist beside you keeps the speed "
        "from costing more than it saves.",
    ),
    "Mercury": Role(
        "a start on paper: lists, quotes and calls",
        "Mercury begins with a pencil. Its time favours comparing offers, "
        "asking the fourth question and getting every date in writing, which "
        "makes the day itself much calmer.",
    ),
    "Jupiter": Role(
        "a start with a good adviser and room to grow",
        "Jupiter gives a beginning a wider purpose. Good advice is easier to "
        "find in its time, and people may open doors for you. Its one fault "
        "is planning for twice as many guests as can come.",
    ),
    "Venus": Role(
        "a pleasant start that people enjoy",
        "Venus cares how a beginning feels and looks. Its time is kind to "
        "agreements, invitations and everything with a touch of beauty, and "
        "less kind to a tight budget.",
    ),
    "Saturn": Role(
        "a slow start on firm ground",
        "Saturn asks to see the foundations first. A beginning in its time "
        "may be late, small and short of applause. What is started that way "
        "often needs no second start.",
    ),
    "Rahu": Role(
        "an unusual start, with new tools or places",
        "Rahu opens a side door that nobody in the family has used. Its time "
        "can bring sudden offers and modern methods. A day of thinking "
        "between the offer and the answer tends to pay.",
    ),
    "Ketu": Role(
        "a small, quiet start without show",
        "Ketu begins by taking things away: the extra plan, the second name, "
        "the long guest list. What is left may look modest, and it is usually "
        "the part that mattered.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "This month belongs to the person who begins. Your own energy is the "
        "main tool now, and others tend to follow your lead.",
        ("Write in one sentence what you are starting and why",
         "Do the first small step yourself instead of passing it on"),
        ("Beginning only because you are tired of waiting",
         "Deciding for people who wanted to be asked"),
        quiet="This month turns to the person who begins, in a quiet way. "
              "Be clear with yourself about what you start and why before "
              "you show it to others.",
        quiet_try=("Write in one sentence what you are starting and why",
                   "Get the first small step ready, so it waits for the day"),
    ),
    2: MonthTheme(
        "Money and words come to the front. It is the month to know what the "
        "start costs, down to the sweets and the stamps.",
        ("Make one full list of costs, with a line for what you forgot",
         "Agree with your family on the limit before the day comes"),
        ("Paying the small extras without counting them",
         "Hard words about money at the dinner table"),
    ),
    3: MonthTheme(
        "Now calls, forms and short trips do the work. A plan gets legs this "
        "month, mostly through twenty little errands.",
        ("Book the visits and phone calls that keep slipping",
         "Ask somebody who did the same last year what went wrong"),
        ("Sending papers without reading the last page",
         "So many messages that nobody knows the final time"),
        quiet="Calls, forms and short trips come to the front. Errands done "
              "now make the day itself calmer.",
        quiet_try=("List the calls and forms the day will need",
                   "Ask somebody who did the same last year what went wrong"),
    ),
    4: MonthTheme(
        "The base matters now: the place, the family, the papers in the "
        "drawer. What stands firm at home tends to hold outside too.",
        ("Put all documents for the start in one folder",
         "Walk through the place once at the hour you plan to use"),
        ("Moving ahead while somebody at home is still unhappy",
         "Leaving repairs until the week before"),
    ),
    5: MonthTheme(
        "A lighter month, good for names, designs and bright ideas. Enjoying "
        "the plan is part of making it work.",
        ("Try out the idea on three people who will be honest",
         "Choose the one detail that makes it yours"),
        ("Changing the plan each time a new idea arrives",
         "Betting on good weather or good luck alone"),
        quiet="Names, designs and ideas come to the front. They can be tried "
              "out on paper before anything is fixed.",
        quiet_try=("Sketch two names or designs and sleep on them",
                   "Choose the one detail that makes it yours"),
    ),
    6: MonthTheme(
        "This month brings the dull and useful part: permits, queues, "
        "checks and repairs. Whatever can go wrong shows itself early.",
        ("Test everything once as if it were the real day",
         "Settle the oldest open bill or complaint"),
        ("Arguing with the person behind the counter",
         "Taking on a favour that eats the preparation time"),
    ),
    7: MonthTheme(
        "The other side decides as much as you do now. Partners, sellers, "
        "clients or in-laws may each bring their own calendar.",
        ("Ask the others first which dates they cannot make",
         "Put shared decisions into one short message to all"),
        ("Saying yes to a date that is wrong for you",
         "Hearing a question as a refusal"),
    ),
    8: MonthTheme(
        "Hidden things surface: old papers, unclear shares, forgotten terms. "
        "It is a good month to look closely and a slow one for show.",
        ("Read the clause or the record that everybody skips",
         "Choose a reserve day and tell only those who need to know"),
        ("Covering a doubt with a bigger celebration",
         "Secrets between people who start together"),
    ),
    9: MonthTheme(
        "Good counsel is close at hand. Elders, teachers and people from "
        "other places may see what you are too near to see.",
        ("Ask one experienced person to look over the plan",
         "Learn how the same start is made in another town"),
        ("Collecting advice until none of it fits together",
         "Promising more than the first year can hold"),
    ),
    10: MonthTheme(
        "The public month. A beginning made now is seen, and it tends to be "
        "remembered by the people whose opinion counts for you.",
        ("Tell the people who matter before they hear it from others",
         "Decide who is in charge on the day itself"),
        ("Dressing up something that is only half ready",
         "Forgetting to thank those who worked behind the curtain"),
        quiet="The public side of a start comes to the front. It is a good "
              "month to prepare what people will see later.",
        quiet_try=("Draft the announcement now and send it nearer the day",
                   "Decide who is in charge on the day itself"),
    ),
    11: MonthTheme(
        "Friends, networks and results. Help offered earlier may come back "
        "now, and a shared start is easier than a lonely one.",
        ("Say exactly what kind of help you would like",
         "Invite the group that will use or enjoy what you begin"),
        ("Counting on people who only said perhaps",
         "Comparing your start with somebody else's third year"),
        quiet="Friends and networks come to the front. Ask now for the help "
              "that you will need on the day.",
        quiet_try=("Say exactly what kind of help you would like",
                   "Write down whom to invite once the date is fixed"),
    ),
    12: MonthTheme(
        "A month for closing. The space for something new often has to be "
        "cleared first, and rest is part of the preparation.",
        ("End the subscription, lease or task that the new start replaces",
         "Keep one empty day before and one after the date"),
        ("Small costs that run on unnoticed",
         "Starting late at night because the day was lost"),
    ),
}


# The sentence tags that the shared chapters keep for each activity (see
# vama/meanings/sentence_tags.py). A journey and a vehicle keep only general
# sentences.
KEEPS = {
    "business": frozenset({"work", "money"}),
    "home": frozenset({"home", "money"}),
    "vehicle": frozenset(),
    "property": frozenset({"home", "money"}),
    "contract": frozenset({"work", "money"}),
    "journey": frozenset(),
    "study": frozenset({"work"}),
    "wedding": frozenset({"love", "home"}),
}

# The start itself, after "For": "For an opening that is already planned".
START_WORDS = {
    "business": "an opening",
    "home": "a move",
    "vehicle": "a vehicle purchase",
    "property": "a registration",
    "contract": "a signing",
    "journey": "a journey",
    "study": "a course",
    "wedding": "a wedding",
}

# The first sentence of a month card in this report. The months come from
# the five-year clock; the day itself comes from the almanac.
MONTH_LEADS = {
    "stronger": "{month} is one of your stronger months for this kind of "
                "start{dasha}.",
    "ordinary": "{month} gives ordinary support for this kind of "
                "start{dasha}; the day you choose matters more.",
    "quieter": "{month} is one of your quieter months{dasha}: a modest start "
               "that can grow suits it, on a well-chosen day.",
}


def names_for(activity: str) -> WindowNames:
    """Takes an activity. Gives the window names and tips of its book.

    Every tip begins with the ten dates, because they answer the question
    of this report. The five-year windows are for a plan without a date.
    """
    ten = (
        f"For {START_WORDS[activity]} that is already planned, use the ten "
        "dates."
    )
    return WindowNames(
        month_leads=dict(MONTH_LEADS),
        open_tip=f"{ten} Your strongest stretch is open already, so a plan "
                 "without a date can begin in it too.",
        near_tip=f"{ten} For a plan that has no date yet, your strongest "
                 "stretch opens in {start}.",
        middle_tip=f"{ten} For a plan that has no date yet, note {{start}}, "
                   "the first month of your strongest stretch.",
        far_tip=f"{ten} The five-year windows only matter for a plan that has "
                "no date yet. {line}",
    )


def areas_of(activity: str) -> dict[int, str]:
    """Takes an activity. Gives its houses with their names, such as
    {10: "enterprise"}, from RULES."""
    areas = {}
    for house, (_, name) in RULES[activity].houses.items():
        areas[house] = name
    return areas


def topic_for(activity: str) -> Topic:
    """Takes an activity, such as "home". Gives its Topic."""
    return Topic(
        NAMES[activity], RULES[activity], HOUSES[activity], ROLES, MONTHS,
        keeps=KEEPS[activity], marriage=activity == "wedding",
        areas=areas_of(activity), names=names_for(activity), sky=True,
        talk=talk_for_date(NAMES[activity]),
    )


TOPICS = {name: topic_for(name) for name in NAMES}


# --- Words for the chapters that only this report has -----------------------

class Occasion(NamedTuple):
    """What the report says about one activity."""

    doing: str  # goes on after "for": "opening your business"
    list_name: str  # goes on after "the old lists for": "a shop"
    moment: str  # what counts as the beginning, a full phrase
    old: tuple[str, ...]  # what the old books look at
    basis: str  # whether the rule is old or carried over
    helps: tuple[str, str]


OCCASIONS = {
    "business": Occasion(
        doing="opening your business",
        list_name="a shop",
        moment="the first sale, the first bill or the first client served",
        old=(
            "The old books had a market street in mind. Their verse on opening "
            "a shop looks for stars that make things stay, such as Rohini and "
            "the three Uttaras, and for stars that make things move, such as "
            "Ashwini, Pushya and Hasta. A shop wants both: goods that leave "
            "and customers who return.",
            "Two details are special to this verse. It likes the Moon or Venus "
            "in the rising sign: one stands for the crowd, the other for the "
            "pleasure of buying. And it leaves out Aquarius as rising sign.",
            "An online store or an office did not exist then. We read the "
            "first real transaction as the opening, not the day on which a "
            "company was registered.",
        ),
        basis="This is a classical rule for exactly this purpose.",
        helps=(
            "Plan one real sale inside the window, even a very small one.",
            "Keep speeches and photographs for after the window, when nobody "
            "watches the clock.",
        ),
    ),
    "home": Occasion(
        doing="moving into your home",
        list_name="entering a home",
        moment="the first time you step over the threshold to live there",
        old=(
            "Entering a home has a chapter of its own in Muhurta Chintamani. "
            "The stars it names are calm ones: the fixed stars, which stand "
            "for staying, and the gentle ones, which stand for peace between "
            "people. A home is not meant to be exciting.",
            "The rising sign should stay put as well. The books prefer Taurus, "
            "Leo, Scorpio and Aquarius, the four fixed signs, and leave out "
            "the four movable ones. They also like to see the fourth house of "
            "that hour empty, like a room that waits for its people.",
            "Lunar months matter here more than for most activities. Some "
            "months are simply not used for moving in. The list of months is "
            "longer for a rented, older or repaired home than for a new "
            "building, and this report uses the longer list for the ten dates.",
        ),
        basis="This is a classical rule for exactly this purpose.",
        helps=(
            "Carry one or two things of daily use over the threshold in that "
            "hour. The furniture can come on any day.",
            "Cook or share something simple there on the same day, so that the "
            "house is used at once.",
        ),
    ),
    "vehicle": Occasion(
        doing="buying your vehicle",
        list_name="a horse or chariot",
        moment="taking the key and driving the first metres yourself",
        old=(
            "No old verse speaks about a scooter or a car. The nearest ones "
            "are about buying a horse and mounting a chariot, and they ask for "
            "stars that move: Ashwini with its horse's head, Punarvasu, Swati, "
            "Shravana and their relatives.",
            "Fixed stars such as Rohini are only a fair choice here. What is "
            "good for a house, staying where it is, is not what one wishes for "
            "a vehicle.",
            "So this is an old rule carried over to a new thing. It speaks "
            "about the hour of delivery. It does not know the model, the price "
            "or the condition of the vehicle.",
        ),
        basis="This is an old rule carried over to a modern purchase.",
        helps=(
            "Ask the showroom a week earlier whether delivery in this hour is "
            "possible, with all papers ready.",
            "Finish the inspection before the window opens, so that nothing is "
            "rushed for the sake of the clock.",
        ),
    ),
    "property": Occasion(
        doing="registering your property",
        list_name="taking possession of land",
        moment="handing in the papers at the office",
        old=(
            "The old verse is about taking possession of land. Its list of "
            "stars is one of the longest, with fourteen first choices, because "
            "land was the most common thing to change hands.",
            "For the rising sign a modern author, B. V. Raman, asks for one of "
            "the fixed signs. Land does not move, and the hour is meant to say "
            "the same. He also names Monday, Wednesday, Thursday and Saturday.",
            "A registration office has its own clock. So only hours between "
            "9 AM and 6 PM are offered here, and a token or a slot may still "
            "decide the exact minute.",
        ),
        basis="The stars are classical. Using them for a registration, and the "
              "rules for weekday and lagna, are modern.",
        helps=(
            "Ask the office how appointments work before you settle on a date.",
            "Have every name in the papers spelled the same way well before "
            "the day.",
        ),
    ),
    "contract": Occasion(
        doing="signing your contract",
        list_name="a treaty or alliance",
        moment="the moment of the last signature",
        old=(
            "The nearest old verse is about a treaty between two sides. It "
            "names only three stars as first choices: Pushya, Anuradha and "
            "Purva Phalguni. Anuradha belongs to Mitra, the friend, who was "
            "the keeper of agreements.",
            "The verse adds two fine points. Venus, the planet of good "
            "relations, is welcome in the rising sign or opposite to it. And "
            "among the karanas, the half days, Taitila is praised.",
            "A treaty between kingdoms is not a lease or an order. We carry "
            "the rule over because both need the same thing, two sides who "
            "mean what they write. The hour says nothing about the terms.",
        ),
        basis="This is an old rule carried over to a modern contract.",
        helps=(
            "Read the final text aloud once before the day. An hour cannot "
            "mend a sentence.",
            "Let the other side know the time early. A hurried partner is "
            "worse than an ordinary hour.",
        ),
    ),
    "journey": Occasion(
        doing="starting your journey",
        list_name="a journey",
        moment="leaving your own front door",
        old=(
            "Setting out was serious business when roads were long, so the "
            "chapter on journeys is the strictest of all. It names nine stars "
            "as first choices, among them Ashwini, Pushya, Hasta and Revati.",
            "Your own star has more weight here than anywhere else. For other "
            "starts, four of the nine taras give fewer points or are closed in "
            "part. For a journey the books leave them out altogether.",
            "The hour of the train or flight is fixed by others. The tradition "
            "counts the moment you leave home, which is easier to choose. Some "
            "people put a bag at a neighbour's house in the good hour and "
            "travel later.",
        ),
        basis="This is a classical rule for exactly this purpose.",
        helps=(
            "Pack the evening before. A good hour spent looking for a "
            "charger is lost.",
            "If your departure time is fixed, use the window to send your "
            "luggage ahead or to lock the door and wait at the station.",
        ),
    ),
    "study": Occasion(
        doing="starting your course",
        list_name="learning",
        moment="opening the first lesson or attending the first class",
        old=(
            "Two books give lists for the start of learning, and they do not "
            "fully agree. We use only what both allow. The first choices are "
            "quick and light stars, such as Hasta, Shravana, the star of "
            "listening, and Ashwini.",
            "The rising sign should be a dual one: Gemini, Virgo, Sagittarius "
            "or Pisces. These are the signs of Mercury and Jupiter, the two "
            "planets of study, and they bend easily, as a learner does.",
            "Both the forenoon and the hour around midday are preferred. The "
            "old pupil learned with the rising light, and many people still "
            "remember best what they read before lunch.",
        ),
        basis="This is a classical rule for exactly this purpose.",
        helps=(
            "Study for twenty minutes inside the window, even if the course "
            "itself begins on another day.",
            "Decide that morning when the second lesson takes place. The "
            "second one makes a habit.",
        ),
    ),
    "wedding": Occasion(
        doing="your wedding",
        list_name="a wedding",
        moment="the main ceremony that your priest names",
        old=(
            "Of all beginnings, a wedding has the most rules. The two books we "
            "follow give the same eleven stars, and they name no second "
            "choices at all. So this list is short by nature.",
            "The Sun's sign decides the season. Weddings are placed while the "
            "Sun is in Aries, Taurus, Gemini, Scorpio, Capricorn or Aquarius. "
            "The rest of the year is not used in this tradition.",
            "Jupiter and Venus have to be clear of the Sun, because they stand "
            "for blessings and for the bond itself. The seventh house of the "
            "hour is best empty, as it is the place of the partner.",
        ),
        basis="These are classical rules, but only a part of those that a "
              "priest looks at.",
        helps=(
            "Take the list along as a starting point, and let your priest "
            "strike out what does not fit your family's custom.",
            "Ask both families for their impossible dates before you fall in "
            "love with one of these.",
        ),
    ),
}

# The kind of star (MC 2.2-2.8) and what it lends to a beginning. The old text
# gives the kind and its works. The wording of each star is ours, and it takes
# up the symbol or deity.
STAR_NOTES = {
    "Ashwini": "A swift star, with the two riders who arrive at dawn. It suits "
               "a start that should be up and running the same day.",
    "Bharani": "A fierce star that carries heavy things to their end. The old "
               "lists keep it for demanding work, not for friendly openings.",
    "Krittika": "A mixed star with fire and a blade in its picture. It cuts "
                "and cleans well, which is rarely the mood of a first day.",
    "Rohini": "A fixed star whose picture is a loaded cart. What begins under "
              "it is meant to grow roots and bear for a long time.",
    "Mrigashira": "A gentle star, always searching like the deer. It is kind "
                  "to starts that still have to find their way.",
    "Ardra": "A sharp star of rain and clear air afterwards. Only learning "
             "gets a place under it, because a question may be sharp.",
    "Punarvasu": "A movable star whose name promises a return. It is liked for "
                 "everything that goes out and comes back, such as travellers.",
    "Pushya": "A swift star that feeds whatever it touches. Many almanacs "
              "treat it as the friendliest star of all for beginnings.",
    "Ashlesha": "A sharp star that holds on tightly. The books use it for "
                "difficult work behind closed doors, not for openings.",
    "Magha": "A fierce star of thrones and forefathers. Among our lists only "
             "the wedding has it, where two family lines meet.",
    "Purva Phalguni": "A fierce star by its group and a cheerful one by its "
                      "god. The verse on alliances makes an exception for it.",
    "Uttara Phalguni": "A fixed star ruled by the god of promises between "
                       "people. It favours what is meant to be kept.",
    "Hasta": "A swift star with a hand as its picture. Whatever is made, "
             "handed over or written down sits well under it.",
    "Chitra": "A gentle star that shines like a polished stone. It likes a "
              "start that is also good to look at.",
    "Swati": "A movable star, a young shoot that bends in the wind. It helps "
             "things that need freedom and fresh air to grow.",
    "Vishakha": "A mixed star with its eyes fixed on one goal. The lists pass "
                "over it, since it has more drive than patience.",
    "Anuradha": "A gentle star of friendship and loyal company. Very few "
                "lists leave it out, and agreements like it most.",
    "Jyeshtha": "A sharp star of the eldest and the responsible. It suits "
                "taking charge of trouble, and less a light beginning.",
    "Mula": "A sharp star that goes down to the root. It clears old ground. "
            "Weddings and, less often, journeys find a place in its time.",
    "Purva Ashadha": "A fierce star, proud and hard to turn round. The lists "
                     "for friendly starts do without it.",
    "Uttara Ashadha": "A fixed star of the victory that comes late and stays. "
                      "Slow, serious undertakings are at home here.",
    "Shravana": "A movable star with an ear as its picture. It favours "
                "lessons, news and roads, and everything that begins by "
                "listening.",
    "Dhanishta": "A movable star with a drum. Rhythm, movement and shared "
                 "effort carry what is begun under it.",
    "Shatabhisha": "A movable star with a quiet, exact mind. It is useful for "
                   "starts that need order more than applause.",
    "Purva Bhadrapada": "A fierce star with two faces. The old authors keep it "
                        "away from most openings.",
    "Uttara Bhadrapada": "A fixed star, deep and steady like still water. It "
                         "gives a start a long breath.",
    "Revati": "A gentle star, the last of the circle, which brings travellers "
              "and cattle safely home. It ends one round and opens the next.",
}

# What each weekday lends to a start: its planet and a few words.
WEEKDAY_NOTES = (
    ("the Moon", "people come easily, and moods change easily too"),
    ("Mars", "plenty of push, which the old lists find too sharp here"),
    ("Mercury", "papers, trade and talk run smoothly"),
    ("Jupiter", "good advice and goodwill are close at hand"),
    ("Venus", "a pleasant tone, and people enjoy taking part"),
    ("Saturn", "slow and firm, for what has to last"),
    ("the Sun", "visible and official, a little stiff for small starts"),
)

TITHI_NOTES = {
    "Nanda": "joy: the group of festive starts",
    "Bhadra": "wellbeing: steady and useful work",
    "Jaya": "victory: effort, contests and courage",
    "Rikta": "empty: kept free for clearing and closing",
    "Purna": "full: things that are meant to be complete",
}

# What a rising sign lends to the hour, after "Taurus rising: ".
LAGNA_NOTES = {
    "Aries": "a quick opening that needs a second breath",
    "Taurus": "fixed and fruitful, for what should stay",
    "Gemini": "talk, trade and a light hand",
    "Cancer": "care and movement, close to the family",
    "Leo": "fixed and proud, with a clear person in front",
    "Virgo": "order, detail and useful work",
    "Libra": "balance between two sides, and a market mood",
    "Scorpio": "fixed and deep, for a serious purpose",
    "Sagittarius": "a wide road and a good teacher",
    "Capricorn": "a climb that begins slowly",
    "Aquarius": "fixed and public, for a group",
    "Pisces": "soft and open, good for learning",
}

# The nine taras: what each is called in plain words, and what it lends to a
# date. The names of the 3rd, 5th and 7th are not translated. The rule of
# the rounds (MC 4.13 with the commentary Piyushadhara): in the first round
# of nine stars the 3rd, 5th and 7th are closed; in the second only one
# quarter of the star is, and the rest is allowed with 4 points; in the
# third they are open with 4 points. The report says this once, above the
# cards, so each card only names its own case.
TARA_NOTES = {
    1: ("your own star again", "The day speaks in your own voice. That is "
        "personal, but a little too close for a fresh start, so it gives only "
        "a part of the points. It is still allowed, except for a wedding in "
        "the first round."),
    2: ("increase", "The day tends to add something: means, contacts or "
        "confidence. It is one of the five supporting taras."),
    3: ("not a supporting star", "In the first round the star of the day "
        "does not support your birth star, so a first step waits and routine "
        "work goes on as usual. Its later rounds are allowed with fewer "
        "points."),
    4: ("comfort", "The day tends to feel safe and friendly. Starts that "
        "involve a family or a home like it."),
    5: ("not a supporting star", "In the first round the star of the day "
        "pulls in another direction than your own, and such a day suits "
        "finishing better than opening. From the second round on it passes "
        "with 4 points."),
    6: ("achievement", "The day favours reaching what you set out to do. "
        "Plans with a clear goal sit well on it."),
    7: ("not a supporting star", "This is the third star that the tradition "
        "does not use for beginnings in the first round. It is a good day "
        "for tidying up after an earlier one. In the second and third round "
        "it is allowed."),
    8: ("friend", "The day stands beside you like a friend. Cooperation and "
        "agreements come more easily."),
    9: ("close friend", "The day is called the best friend of the birth star. "
        "Help may arrive without being asked for."),
}

# The rounds of nine stars, counted from the birth star, as words.
ROUND_WORDS = {1: "first", 2: "second", 3: "third"}

# What the Moon's place, counted from the birth Moon, lends to a day.
MOON_PLACES = {
    1: "close to your own feelings, so you act from the heart",
    2: "attention on means and family",
    3: "courage and energy for a push",
    4: "the mind wants to stay at home",
    5: "ideas flow, and plans may wander",
    6: "strength for obstacles and rivals",
    7: "people meet you halfway",
    8: "the mind looks inward; kept free of starts",
    9: "a wide view, with the feet less sure",
    10: "work and reputation are well lit",
    11: "gains and friendly company",
    12: "energy flows out; better for rest",
}
