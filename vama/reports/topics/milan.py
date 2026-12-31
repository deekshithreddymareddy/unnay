"""Kundli Milan: the word tables for the chapters that all reports share.

The report is about two people. The shared chapters read the buyer's chart, so
these texts speak to one person who thinks about a marriage with a certain
partner. They fit people who have just met and people who know each other well.

The houses are those of vama/spouse_timing.py: the 7th for marriage, the 2nd
for family, the 5th for romance and the 11th for hopes (Brihat Parashara Hora
Shastra 11.8, 11.3 and 11.12). The old lists read the 5th for learning (11.6);
romance is how it is read today. The short role texts have at most 30
letters, because they come several times in the tables.

Two versions of the book exist (the order question "ordered_by"): one for one
of the two people, which says "you" and "your partner", and one for a parent
or relative, which says "the bride" and "the groom". The tables about the pair
are written in neutral words ("both", "the two"), so that both versions can use
them. FAMILY_MONTHS and FAMILY_HELPS hold the tips of the family version.
"""

from dataclasses import replace

from ...meanings import Meaning
from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from ..timing_words import WindowNames
from .questions import TALKS

# The points of the months come from vama/spouse_timing.py, for both people.
# These rules only choose the houses and the planets that are explained.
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
    7: "The 7th house stands exactly opposite the lagna, the place of the "
       "other person. It shows how you meet somebody as an equal, what you "
       "look for across the table, and how you keep an agreement.",
    2: "The 2nd house is the household that grows around a couple: meals, "
       "shared savings, the tone of voice at home. When two families come "
       "together, they meet here.",
    5: "The 5th house keeps the light side of love: courtship, play, films "
       "and private jokes. Couples who look after it tend to go on liking "
       "each other, which is more than only living together.",
    11: "The 11th house holds what two people hope for and the friends who "
        "stand around them. A shared wish that is spoken aloud belongs here, "
        "and so does the guest list.",
}

ROLES = {
    "Sun": Role(
        "respect and clear roles",
        "The Sun asks what each of you is respected for. In its time a couple "
        "may sort out who decides what, and pride can be hurt by small "
        "things, so thanks that are said aloud go a long way.",
    ),
    "Moon": Role(
        "feelings, home and mothers",
        "The Moon brings feelings to the surface and makes the home matter. "
        "Moods may change quickly in its time, and a warm meal or a patient "
        "ear can do more for two people than a clever argument.",
    ),
    "Mars": Role(
        "courage, heat and decisions",
        "Mars ends the waiting. Proposals, plain words and quick steps belong "
        "to its time, and so do sparks, because two people with much energy "
        "may push at the same door from both sides.",
    ),
    "Mercury": Role(
        "talks, messages and plans",
        "Mercury keeps the conversation going. Long calls, lists and practical "
        "questions fill its time, and a couple that writes down its plans may "
        "find that half of the worries were misunderstandings.",
    ),
    "Jupiter": Role(
        "blessings, elders and trust",
        "Jupiter is the old planet of marriage blessings. Elders, teachers and "
        "shared values tend to come forward in its time, and a promise made "
        "with a wide view may feel natural rather than heavy.",
    ),
    "Venus": Role(
        "love, beauty and agreement",
        "Venus is the planet of love itself. Its time tends to soften voices "
        "and to bring invitations, music and a wish to please, and two people "
        "may find it easier to meet in the middle.",
    ),
    "Saturn": Role(
        "duty and ties that last",
        "Saturn tests whether a plan can carry weight. Weddings are not rare "
        "in its time, but they tend to be sober ones, with long talks about "
        "money, parents and places, and a bond that lasts because of it.",
    ),
    "Rahu": Role(
        "the unusual and other worlds",
        "Rahu opens the door to what is different: another city, another "
        "language, a way of meeting that the family did not expect. Wishes "
        "grow large in its time, so it helps to ask what is wanted in a year "
        "as well as tonight.",
    ),
    "Ketu": Role(
        "quiet, distance and depth",
        "Ketu needs room. One of you may want silence where the other wants an "
        "answer, and a relationship in its time grows through trust without "
        "many words more than through celebrations.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "The light falls on you as a person. Before two people can agree, each "
        "of them has to know what they want, and this month helps with your "
        "half of that.",
        ("Write down three things you hope to keep after a wedding",
         "Tell your partner one wish you have never said aloud"),
        ("Deciding for both of you because it is faster",
         "Reading a busy day as a lack of interest"),
        "The light falls on you as a person. Before two people can agree, each "
        "of them has to know what they want, and a calm month suits writing "
        "that down.",
        ("Write down three things you hope to keep after a wedding",
         "Note one wish you have never said aloud, to share it later"),
    ),
    2: MonthTheme(
        "Family, food and money come to the table. It is a natural time to "
        "learn how the other household speaks, saves and celebrates.",
        ("Share a meal with people who matter to your partner",
         "Talk about who pays for what, before it is needed"),
        ("Comparing the two families aloud",
         "A remark about spending that sounds like a judgement"),
    ),
    3: MonthTheme(
        "Messages, short trips and brothers, sisters or cousins set the pace. "
        "Many small contacts may bring you closer than one big evening.",
        ("Take a day trip to a place neither of you knows",
         "Call instead of typing when the subject is tender"),
        ("Settling a serious matter in a chat window",
         "Passing on what a cousin said about somebody"),
    ),
    4: MonthTheme(
        "The question of home moves into the centre: which town, which rooms, "
        "near whose parents. It can be talked about calmly long before "
        "anybody packs.",
        ("Draw the home each of you imagines, then compare",
         "Visit the streets where your partner grew up"),
        ("Treating one family's habits as the normal ones",
         "Leaving the subject of where to live until last"),
    ),
    5: MonthTheme(
        "Play comes back. Films, music, games and flirting do useful work now, "
        "because they remind two people why they chose to meet again.",
        ("Plan an evening in which no wedding topic is allowed",
         "Let your partner teach you a hobby"),
        ("Testing somebody's feelings with a game",
         "Posting in public what was meant for two"),
        "Light things have their place. A calm evening for two can remind both "
        "people why they chose to meet again.",
        ("Plan an evening in which no wedding topic is allowed",
         "Keep the weekends light and free of big plans"),
    ),
    6: MonthTheme(
        "Daily life asks for its share: work hours, chores, errands. How two "
        "people handle a full week says more than how they handle a holiday.",
        ("Do one dull task together from start to finish",
         "Agree on a fair split for one weekly chore"),
        ("Keeping a silent count of who did more",
         "Starting a difficult talk when both are tired"),
    ),
    7: MonthTheme(
        "The Sun stands in the house of the partner. Meetings, promises and "
        "open questions between the two of you get the most light now.",
        ("Ask the one question you have been walking around",
         "Put a meeting of both families on the calendar"),
        ("Giving in on everything and minding it later",
         "Letting others speak for the two of you"),
        "The Sun stands in the house of the partner. Open questions between "
        "the two of you can be written down now and talked over in a stronger "
        "month.",
        ("Write down the one question you have been walking around",
         "Find a date for a meeting of both families"),
    ),
    8: MonthTheme(
        "What usually stays private wants to be handled with care: old "
        "stories, shared accounts, fears. Trust can grow in one honest "
        "evening.",
        ("Talk about money you owe, own or share, with figures",
         "Say clearly which subjects need more time"),
        ("Digging in old chats for something to worry about",
         "Pressing for an answer that is not ready"),
    ),
    9: MonthTheme(
        "Values, beliefs and elders come into view. Two people may find out "
        "which customs they would like to keep, and which ones they will "
        "shape in their own way.",
        ("Ask an older couple what they learned in the first year",
         "Choose one custom from each side that you both like"),
        ("Turning a difference in belief into a contest",
         "Promising elders something your partner has not heard of"),
    ),
    10: MonthTheme(
        "Work and public roles are loud. The two careers need to fit around "
        "each other, and people outside may start to see you as a pair.",
        ("Lay the two work calendars side by side",
         "Tell your partner what success means to you"),
        ("Bringing the tone of the office into a tender talk",
         "Announcing news before both of you are ready"),
    ),
    11: MonthTheme(
        "Friends and hopes fill the weeks. It is a good time to be seen "
        "together, and to say out loud what you would like the next years to "
        "hold.",
        ("Introduce your partner to a friend who knows you well",
         "Make a list of ten things you want to do as a pair"),
        ("Measuring your story against that of other couples",
         "Saying yes to every invitation until nobody can rest"),
        "Friends and hopes fill the weeks. Wishes for the next years can be "
        "gathered calmly before they are said out loud.",
        ("Make a list of ten things you want to do as a pair",
         "Keep invitations few, with rest in between"),
    ),
    12: MonthTheme(
        "Things slow down and turn inward. Rest, distance or a journey can do "
        "a couple good, and so can an evening without any plan.",
        ("Keep one weekend free of visits and calls",
         "Forgive one small thing, and do not mention it again"),
        ("Spending on a celebration to hide a worry",
         "Taking a need for quiet as a closed door"),
    ),
}

# The same months for the family version: written about the couple, with tips
# for the families and without dating tips (no games, hobbies or posting).
FAMILY_MONTHS = {
    1: MonthTheme(
        "The light falls on each of the two as a person. Before two families "
        "can agree, each of the two needs to know what they want.",
        ("Ask each of the two, on their own, what they hope to keep after a "
         "wedding",
         "Let each family write down three wishes before the families compare"),
        ("Deciding for the couple because it is faster",
         "Reading a busy day as a lack of interest"),
    ),
    2: MonthTheme(
        "Family, food and money come to the table. It is a natural time for "
        "the two households to learn how the other speaks, saves and "
        "celebrates.",
        ("Share a meal with the people who matter to the other family",
         "Talk about who pays for what, before it is needed"),
        ("Comparing the two families aloud",
         "A remark about spending that sounds like a judgement"),
    ),
    3: MonthTheme(
        "Messages, short trips and brothers, sisters or cousins set the pace. "
        "Many small contacts between the families may do more than one big "
        "evening.",
        ("Arrange a short visit between the families, without an agenda",
         "Call instead of sending a message when the subject is tender"),
        ("Settling a serious matter in a group chat",
         "Passing on what a cousin said about somebody"),
    ),
    4: MonthTheme(
        "The question of home moves into the centre: which town, which rooms, "
        "near whose parents. It can be talked about calmly long before "
        "anybody packs.",
        ("Ask the couple to describe the home each of them imagines",
         "Visit the area where the other family lives"),
        ("Treating one family's habits as the normal ones",
         "Leaving the subject of where to live until last"),
    ),
    5: MonthTheme(
        "Lighter meetings do useful work. An easy outing lets the couple and "
        "the families see each other at ease, away from formal talks.",
        ("Plan a relaxed family outing with no wedding topic on the agenda",
         "Give the two some unhurried time to talk on their own"),
        ("Testing feelings through relatives",
         "Spreading news further than both families agreed"),
    ),
    6: MonthTheme(
        "Daily life asks for its share: work hours, chores, errands. How the "
        "two handle a full week says more than how they handle a holiday.",
        ("Ask the couple how their two work weeks would fit together",
         "Agree between the families on a fair split of the preparations"),
        ("Keeping a silent count of who did more",
         "Starting a difficult talk when everybody is tired"),
    ),
    7: MonthTheme(
        "The Sun stands in the house of the partner. Meetings, promises and "
        "open questions between the two families get the most light now.",
        ("Put a meeting of both families on the calendar",
         "Share the koota table with both families before the next meeting"),
        ("Agreeing to everything now and minding it later",
         "Letting others speak for the couple"),
        "The Sun stands in the house of the partner. Open questions between "
        "the families can be listed now and talked over in a stronger month.",
        ("Write down the open questions of both families",
         "Share the koota table with both families before the next meeting"),
    ),
    8: MonthTheme(
        "What usually stays private needs care: old stories, shared accounts, "
        "worries. Trust between the families can grow in one honest "
        "conversation.",
        ("Talk about money owed, owned or shared, with figures",
         "Say clearly which subjects need more time"),
        ("Searching old messages for something to worry about",
         "Pressing for an answer that is not ready"),
    ),
    9: MonthTheme(
        "Values, beliefs and elders come into view. The families may find out "
        "which customs both would like to keep, and which ones the couple "
        "will shape in their own way.",
        ("Ask an older couple what they learned in the first year",
         "Choose one custom from each side that both families like"),
        ("Turning a difference in belief into a contest",
         "Promising elders something the couple has not heard of"),
    ),
    10: MonthTheme(
        "Work and public roles are loud. The two careers need to fit around "
        "each other, and people outside may start to see the two as a pair.",
        ("Ask the couple to lay their two work calendars side by side",
         "Let each family say what a good future means to them"),
        ("Bringing the tone of the office into a tender talk",
         "Announcing news before the couple is ready"),
    ),
    11: MonthTheme(
        "Friends and hopes fill the weeks. It is a good time for the couple "
        "to be seen together, and for both families to say what they hope the "
        "next years hold.",
        ("Introduce the couple to a family friend who knows both sides",
         "Make one list of what both families hope for"),
        ("Measuring the couple against other couples",
         "Saying yes to every invitation until nobody can rest"),
        "Friends and hopes fill the weeks. Wishes for the next years can be "
        "gathered calmly before they are shared.",
        ("Gather the wishes of each family in one list",
         "Let the couple choose which wishes come first"),
    ),
    12: MonthTheme(
        "Things slow down and turn inward. Rest, distance or a journey can do "
        "the couple good, and so can a week without visits.",
        ("Keep one weekend free of visits and calls",
         "Forgive one small thing, and do not mention it again"),
        ("Spending on a celebration to hide a worry",
         "Taking a need for quiet as a closed door"),
    ),
}

# The words of the family version for the windows and the month cards. The
# months are those of the couple, so no sentence says "your".
FAMILY_NAMES = WindowNames(
    month_leads={
        "stronger": "{month} is one of the couple's stronger months for this "
                    "theme{dasha}.",
        "ordinary": "{month} gives ordinary support{dasha}: steady work on "
                    "this theme pays.",
        "quieter": "{month} is one of the couple's quieter months{dasha}: "
                   "prepare this theme rather than launch it.",
    },
    month_again={
        "stronger": "{month} is still one of the couple's stronger months",
        "ordinary": "{month} is an ordinary month again",
        "quieter": "{month} is still one of the couple's quieter months",
    },
    low_even=(
        "No six months here reach 5.5 of 10, the mark our scale calls "
        "supportive. The common support is fairly even, so the readiness of "
        "both families matters more than timing."
    ),
)

# keeps: the shared texts about love and home only. marriage: the D9 reading
# for marriage. sky: the sky is part of the marriage scores already, so the
# chapter about the slow planets is left out.
TOPIC = Topic(
    "marriage", RULES, HOUSES, ROLES, MONTHS,
    keeps=frozenset({"love", "home"}), marriage=True,
    areas={7: "marriage and partnership"}, sky=False,
    talk=TALKS["milan"],
)
FAMILY_TOPIC = replace(TOPIC, months=FAMILY_MONTHS, names=FAMILY_NAMES)

# What the families may do with each koota, in the family version, by the
# share of its points: "full", "some" or "none" (milan.share_of).
FAMILY_HELPS = {
    "varna": {
        "full": "Let both families hear how the couple sees its common aim.",
        "some": "Let both families hear how the couple sees its common aim.",
        "none": "Let each family say what it values most, and look for the "
                "overlap.",
    },
    "vashya": {
        "full": "Leave some decisions to the couple alone; both tend to pull "
                "the same way.",
        "some": "Let the two families take turns in hosting the meetings.",
        "none": "Keep the arrangements between the families short, clear and "
                "written down.",
    },
    "tara": {
        "full": "Share the koota table with both families before the next "
                "meeting.",
        "some": "Plan one step at a time, with a calm look back after the "
                "first meeting.",
        "none": "Plan one step at a time, with a calm look back after the "
                "first meeting.",
    },
    "yoni": {
        "full": "Give the couple unhurried time together at family meetings.",
        "some": "Give the couple some time on their own at each family "
                "meeting.",
        "none": "Ask the couple how much closeness and how much room each of "
                "them likes.",
    },
    "maitri": {
        "full": "Let the couple lead the conversation at the next meeting.",
        "some": "Give the couple a shared task, so that two ways of thinking "
                "meet.",
        "none": "Keep a short list of topics for family meetings, so that "
                "each one gets its time.",
    },
    "gana": {
        "full": "Plan the gatherings in the style that both families enjoy.",
        "some": "Mix calm and lively parts in the family gatherings.",
        "none": "Agree on simple rules for the gatherings: breaks, volume and "
                "who speaks for whom.",
    },
    "bhakoot": {
        "full": "Talk early about home and savings, with both families at the "
                "table.",
        "some": "Talk early about home and savings, with both families at the "
                "table.",
        "none": "Keep the money plans of the two families clear and written "
                "down.",
    },
    "nadi": {
        "full": "Let each of the two lead at the hours of the day that suit "
                "them.",
        "some": "Let each of the two lead at the hours of the day that suit "
                "them.",
        "none": "Plan family events with rest in between, because both tend "
                "to tire at the same time.",
    },
}

# Said in chapter 1 and on the order page (REPORT.details).
NO_PORUTHAMS = (
    "This report counts the 36-point Ashtakoota of North India; the ten "
    "poruthams, Papasamyam and Dasa Sandhi of Tamil Nadu and Kerala are shown "
    "in a chapter of their own and add no points."
)

# --- The ten poruthams ------------------------------------------------------
# For each porutham (vama/matching.py, PORUTHAMS): what it compares, and a
# calm line for a match and for no match. Four of them are read in the old
# books for subjects this site does not write about, so they have no lines:
# the report shows only the fact, with PORUTHAM_FACT_ONLY.
PORUTHAM_COMPARES = {
    "dina": "The count from the bride's star to the groom's, in rounds of "
            "nine",
    "gana": "The temperament groups of the two stars",
    "mahendra": "Whether the groom's star is the 4th, 7th, 10th and so on "
                "up to the 25th from the bride's",
    "stree": "Whether the groom's star lies more than 13 stars after the "
             "bride's",
    "yoni": "The animals of the two stars",
    "rasi": "How far the groom's Moon sign lies from the bride's",
    "rasi_lord": "The friendship of the lords of the two Moon signs",
    "vasya": "Whether the groom's sign is on the fixed list of signs drawn "
             "to the bride's",
    "rajju": "The five groups of stars named after the body: foot, waist, "
             "navel, neck and head",
    "vedha": "Fixed pairs of stars that the tables keep apart",
}
PORUTHAM_LINES = {
    "dina": {
        True: "The count ends on a helpful step, read as ease from day to "
              "day.",
        False: "The count ends on a step that this check does not count as "
               "helpful; the Tara koota reads the same two stars in both "
               "directions.",
    },
    "gana": {
        True: "The temperaments are close enough for this check.",
        False: "The temperaments differ; the Gana page of the eight kootas "
               "says how this may show at home.",
    },
    "yoni": {
        True: "The two animals are not one of the seven opposite pairs.",
        False: "The two animals are one of the seven opposite pairs; the "
               "Yoni page reads this as a difference in closeness and room.",
    },
    "rasi": {
        True: "The groom's sign lies beyond the 6th from the bride's, as "
              "this check asks.",
        False: "The groom's sign lies within the first six from the "
               "bride's; Bhakoot looks at the same two signs in another way.",
    },
    "rasi_lord": {
        True: "Neither lord sees the other as an opponent, read as two minds "
              "that get along.",
        False: "One lord sees the other as an opponent; Graha Maitri reads "
               "the same two lords with points.",
    },
    "vasya": {
        True: "The groom's sign is on the list, read as a natural pull "
              "between the two.",
        False: "The groom's sign is not on the list; Vashya reads the pull "
               "between the signs with a table of its own.",
    },
}
PORUTHAM_FACT_ONLY = (
    "Families who follow poruthams give this weight; we read no event from "
    "it."
)

# --- The eight kootas -------------------------------------------------------
# What a koota measures and how many points it gives is in vama/matching.py.
# The texts below say what a result tends to mean for daily life. They are our
# own, calm reading of the old groups, and the report says so.

# The four sign groups are the signs of water, fire, earth and air. Reading
# them as elements is a modern way to make the groups useful.
VARNA_ELEMENTS = {1: "water", 2: "fire", 3: "earth", 4: "air"}
# {(lower group, higher group): Meaning}
VARNA_PAIRS = {
    (1, 1): Meaning(
        "Two water signs look at life through feeling. Both may know that "
        "something is wrong before a word is said. The risk is that nobody "
        "says it, because each waits for the other one to notice.",
        "Once a week, say in plain words what you think the other one already "
        "knows.",
    ),
    (1, 2): Meaning(
        "The water sign asks how a thing feels, the fire sign asks when it "
        "starts. One protects what is there, the other one wants to win "
        "something new. A home needs both, though seldom in the same hour.",
        "Let the fire sign propose, and let the water sign choose the day.",
    ),
    (1, 3): Meaning(
        "Water and earth tend to settle well together. The water sign brings "
        "warmth into the rooms, and the earth sign makes sure that the roof "
        "holds. Change is what may tire both of them.",
        "Try one new thing every month, small enough that neither of you "
        "minds.",
    ),
    (1, 4): Meaning(
        "The water sign remembers the tone of a sentence, the air sign "
        "remembers its content. After the same talk, one of the two may still "
        "be moved while the other has gone on to the next subject.",
        "End a serious talk by each repeating what they heard.",
    ),
    (2, 2): Meaning(
        "Two fire signs like to begin. Plans are made standing up, and neither "
        "of the two enjoys being told. Respect matters more here than agreement, "
        "and a shared goal tends to keep the heat where it is useful.",
        "Divide the decisions by subject, so that each of you leads somewhere.",
    ),
    (2, 3): Meaning(
        "The fire sign sees the goal and the earth sign sees the bill. This "
        "can feel like being slowed down on one side and rushed on the other. "
        "Together the two views make plans that really happen.",
        "Agree on a sum up to which either of you may decide alone.",
    ),
    (2, 4): Meaning(
        "Fire and air feed each other. One has the spark, the other one the "
        "words for it, and an ordinary evening may end with a plan for the "
        "next summer. Finishing what was begun is the weaker side.",
        "Keep one list of started things, and close one before you open two.",
    ),
    (3, 3): Meaning(
        "Two earth signs trust what they can see. Work, savings and a tidy "
        "kitchen may be their common language. Praise can be rare, because "
        "doing things well is taken for granted on both sides.",
        "Thank each other for something that happens every day.",
    ),
    (3, 4): Meaning(
        "The earth sign wants to know what is needed, the air sign wants to "
        "know what is possible. Conversations may go in circles until "
        "somebody takes a pen. After that the two often make a useful pair.",
        "Put decisions on paper, with a name and a date beside each.",
    ),
    (4, 4): Meaning(
        "Two air signs live in conversation. News, jokes and ideas travel "
        "between the two all day, also across a distance. Feelings may be "
        "discussed so cleverly that nobody actually feels them.",
        "Now and then, sit together without talking about anything.",
    ),
}

VASHYA_WORDS = {
    "human": "the human signs", "four-footed": "the four-footed signs",
    "water": "the water group", "scorpion": "Scorpio, a group of its own",
}
VASHYA_PAIRS = {
    ("human", "human"): Meaning(
        "Both signs are pictured as people: the twins, the maiden, the one who "
        "holds the scales. Influence between the two tends to run through "
        "words. "
        "Whoever explains better wins the point, and the next day it may be "
        "the other one.",
        "When a talk is going round, let each of you speak for two minutes "
        "without a reply.",
    ),
    ("four-footed", "human"): Meaning(
        "One sign persuades, the other one moves. The human sign may win the "
        "argument while the four-footed sign has quietly gone its own way. "
        "The pull is there, but it works by habit more than by reasons.",
        "Show what you would like by doing it once, instead of explaining it "
        "again.",
    ),
    ("human", "water"): Meaning(
        "A human sign steers by reasons, the water group by mood and tide. "
        "Neither of the two is easy to direct for the other, which also means "
        "that nobody is ruled. Influence grows slowly, through kindness.",
        "Ask for things at a good moment; with this pair the hour matters "
        "more than the argument.",
    ),
    ("human", "scorpion"): Meaning(
        "Scorpio keeps its thoughts, and a human sign likes to hear them. Both "
        "may find each other interesting for exactly this reason. Pressure "
        "tends to close the door, patience opens it.",
        "Offer a story of your own before you ask for one.",
    ),
    ("four-footed", "four-footed"): Meaning(
        "Both signs have their own strength and their own territory. The two "
        "tend to understand each other without long speeches, and both notice "
        "quickly when somebody steps on their ground.",
        "Give each of you a corner, a shelf or an hour that the other one "
        "leaves alone.",
    ),
    ("four-footed", "water"): Meaning(
        "One of the two stands firm, the other one flows around. In daily life the "
        "water group often adapts first, and later the other side finds that "
        "it has changed as well. The pull is even in the long run.",
        "Ask openly whose turn it is to adapt this time.",
    ),
    ("four-footed", "scorpion"): Meaning(
        "Neither sign bends easily, and orders may bounce off in both "
        "directions. What often holds such a pair is respect between two "
        "people who could also manage alone.",
        "Turn demands into offers: say what you will do, then ask what the "
        "other one could do.",
    ),
    ("water", "water"): Meaning(
        "The two tend to fall into one rhythm: the same late tea, the same "
        "music. "
        "Influence goes back and forth without being noticed. When one of them "
        "is low, the other one may follow, so one steady friend outside helps.",
        "Keep one activity each that has nothing to do with the other person.",
    ),
    ("scorpion", "water"): Meaning(
        "Scorpio holds on, the water group gives way and returns. Feelings run "
        "deep on both sides, and much is sensed without being said. Guessing "
        "can replace asking, which is the thing to look out for.",
        "Check a guess with one friendly question before you act on it.",
    ),
    ("scorpion", "scorpion"): Meaning(
        "Both Moons stand in the one sign that has a group for itself. Each may "
        "recognise the other one's silence as their own. Trust is given rarely "
        "and then completely, and an old hurt is remembered by two.",
        "Agree on how the two of you end a quarrel, while there is none.",
    ),
}

# The nine places of one star counted from another. The common old names for
# the 3rd, 5th and 7th are harsh, so we use words of our own.
TARA_WORDS = {
    1: "the same place", 2: "gain", 3: "friction", 4: "comfort",
    5: "resistance", 6: "progress", 7: "strain", 8: "friendship",
    9: "close friendship",
}
TARA_MEANINGS = {
    1: "This star mirrors one's own. Habits and worries look familiar, so "
       "comfort comes easily, and so do shared blind spots.",
    2: "This star is read as bringing something in. The other person may "
       "supply contacts, ideas or simply the courage to ask for more.",
    3: "This star is read as rubbing a little. Plans tend to need two "
       "attempts, often because the timing of the other person is different.",
    4: "This star is read as a place to rest. After a long day the other "
       "person's company tends to calm, even without much talk.",
    5: "This star is read as pushing back. The other person may question what "
       "others let pass, which is tiring on Monday and useful by Friday.",
    6: "This star is read as helping things get done. Tasks that have waited "
       "for months may suddenly move when the other person joins in.",
    7: "This star is read as asking for effort. Closeness tends to grow after "
       "a clear word, and less by itself.",
    8: "This star is read as a friend. Good will is there before there is a "
       "reason for it, and mistakes are often forgiven quickly.",
    9: "This star is read as the closest of friends. The other person may "
       "believe in a plan before it has earned it.",
}
# By the lower of the two numbers, because they always come in pairs.
TARA_HELPS = {
    1: "With the same star, let a third person look at your bigger plans.",
    2: "Both counts are friendly here, so tell each other what the other one "
       "has made possible this year.",
    3: "Before a new plan, let the one who feels the friction name two worries "
       "first.",
    4: "When one of you needs rest and the other one needs effort, do the "
       "effort first and keep it short.",
    5: "Take an objection as a question about the plan, and answer it once, "
       "properly.",
}

YONI_NATURES = {
    "Horse": "The Horse loves freedom and fresh air. It comes close of its own "
             "will and shies away from a tight rein.",
    "Elephant": "The Elephant is calm, large in its feelings and slow to "
                "forget. It likes familiar company and gentle manners.",
    "Sheep": "The Sheep likes warmth, soft words and the comfort of belonging. "
             "It moves forward more easily beside somebody.",
    "Serpent": "The Serpent is watchful and sensitive to mood. It needs quiet "
               "and time before it comes out of its corner.",
    "Dog": "The Dog is open about its affection and likes to know where its "
           "people are. A cool greeting can spoil its day.",
    "Cat": "The Cat chooses its own hour for closeness. It can be very tender, "
           "and it likes to leave the room without explaining why.",
    "Rat": "The Rat is quick, clever and always gathering something. It shows "
           "care through useful little things.",
    "Cow": "The Cow is patient and giving. It shows love through food, calm "
           "and simply being there.",
    "Buffalo": "The Buffalo is strong, steady and fond of its routine. It "
               "dislikes being hurried, also in tender matters.",
    "Tiger": "The Tiger is proud and intense, and guards its own space. Its "
             "affection is strong when it feels respected.",
    "Deer": "The Deer is gentle, alert and easily startled. A soft approach "
            "brings it close, a loud one sends it away.",
    "Monkey": "The Monkey is playful and curious. It comes close through "
              "jokes, games and shared nonsense.",
    "Mongoose": "The Mongoose is brave and independent. It is the only animal "
                "with one star alone, and it likes to find its own way.",
    "Lion": "The Lion is warm, proud and generous with those it has chosen. It "
            "wants to be seen and admired a little.",
}
YONI_LEVELS = {
    0: Meaning(
        "The old table counts these two animals as opposites, so the instinct "
        "of one may surprise the other. In daily life this tends to show in "
        "small things: how much nearness, how much noise, how much time alone. "
        "Two people who speak about it often find a way that fits both.",
        "Tell each other what feels like closeness to you and what feels like "
        "too much, with one example each.",
    ),
    1: Meaning(
        "These two animals keep some distance in the old table. One of the two "
        "may "
        "look for nearness in a way that the other one does not read at once. "
        "It is a difference of language more than of feeling.",
        "Pick one sign that means 'I need a hug' and one that means 'I need an "
        "hour'.",
    ),
    2: Meaning(
        "These two animals are neutral to each other. There is no strong pull "
        "and no strong push, so ease grows through habit: the walk after "
        "dinner, the seat that is always kept free.",
        "Keep one small daily custom for two, such as the first cup of tea.",
    ),
    3: Meaning(
        "These two animals count as friends. Being near each other tends to "
        "feel natural, and small differences in pace are usually settled with "
        "a smile.",
        "Leave some closeness unplanned; this pair often does best without a "
        "schedule.",
    ),
    4: Meaning(
        "Both stars have the same animal, which is the closest result of this "
        "koota. The two may have similar ideas of nearness and of privacy. What "
        "is missing in one of them can be missing in the other as well.",
        "Borrow an idea from a couple that is quite different from you.",
    ),
}

MAITRI_MINDS = {
    "Sun": "A Moon ruled by the Sun thinks in clear lines and likes to stand "
           "by a decision.",
    "Moon": "A Moon in its own sign thinks with the heart and remembers how "
            "things felt.",
    "Mars": "A Moon ruled by Mars thinks fast and would rather try than "
            "discuss.",
    "Mercury": "A Moon ruled by Mercury thinks in words, compares options and "
               "enjoys a good question.",
    "Jupiter": "A Moon ruled by Jupiter looks for the meaning behind things "
               "and likes to give advice.",
    "Venus": "A Moon ruled by Venus weighs both sides and looks for what is "
             "pleasant and fair.",
    "Saturn": "A Moon ruled by Saturn thinks slowly and thoroughly, and plans "
              "for the rainy day.",
}
# By how the two lords see each other, in alphabetical order, or "same".
MAITRI_LEVELS = {
    "same": Meaning(
        "One planet rules both Moon signs, so the two minds have the same "
        "teacher. The two may finish each other's sentences, and they may also "
        "share the same stubborn point.",
        "When you agree very quickly, ask who could see it differently.",
    ),
    "friend friend": Meaning(
        "The two lords are friends of each other. Conversation tends to flow, "
        "and a disagreement often stays a disagreement about the matter and "
        "not about the person.",
        "Use the easy talk for the uneasy subjects too, such as money and "
        "parents.",
    ),
    "friend neutral": Meaning(
        "One lord is a friend, the other one is neutral. One mind may reach "
        "out a little more often. The other follows gladly, but seldom starts "
        "the conversation.",
        "Let the quieter one of you choose the subject once in a while.",
    ),
    "neutral neutral": Meaning(
        "The two lords are neutral to each other. The two may think in quite "
        "separate ways without being in each other's way. Friendship is built "
        "here by doing things together more than by thinking alike.",
        "Find a project in which both ways of thinking have a job.",
    ),
    "enemy friend": Meaning(
        "One lord is friendly, while the other one is counted as opposed. One "
        "of the two may feel understood sooner than the other. It tends to balance "
        "when the faster one asks one question more.",
        "Before you answer, repeat the other one's point in your own words.",
    ),
    "enemy neutral": Meaning(
        "One lord is neutral and the other one opposed, so the two minds start "
        "from different places. The same film, the same remark, two stories. "
        "Curiosity works better here than the wish to be right.",
        "Ask 'how did you come to that?' once before you disagree.",
    ),
    "enemy enemy": Meaning(
        "The two lords want different things, and the old table counts them as "
        "opposed in both directions. In daily life the two may argue about "
        "method while their aims are quite close. Naming the common aim first tends to "
        "help a lot.",
        "Start a difficult talk with the sentence on which both of you agree.",
    ),
}

GANA_NATURES = {
    "Deva": "The gentle group, called Deva, likes peace, courtesy and time to "
            "think. It may swallow a complaint to keep the mood.",
    "Manushya": "The practical group, called Manushya, stands with both feet "
                "in daily life. It weighs effort and result and has good and "
                "bad days like everybody.",
    "Rakshasa": "The strong-willed group, which the old books call Rakshasa, "
                "has intensity, independence and a direct tongue. The name "
                "describes a temperament. It is no judgement of a person.",
}
# In the order of GANA_GROUPS.
GANA_PAIRS = {
    ("Deva", "Deva"): Meaning(
        "Two gentle temperaments make a quiet house. Both tend to avoid "
        "a quarrel, which is pleasant, until a small matter has waited for "
        "half a year.",
        "Set a fixed time for complaints, with something sweet on the table.",
    ),
    ("Deva", "Manushya"): Meaning(
        "One of the two looks for harmony, the other one for a solution. These "
        "temperaments usually get along, with a little impatience on the "
        "practical side and a little hurt on the gentle side.",
        "Say first whether you want comfort or advice.",
    ),
    ("Deva", "Rakshasa"): Meaning(
        "One of the two speaks softly and the other one directly. What is plain "
        "honesty for one can sound like thunder to the other, and a polite "
        "hint may not be heard at all. Each of the two has what the other one "
        "could use.",
        "Let the direct one lower the volume, and let the gentle one say the "
        "full sentence.",
    ),
    ("Manushya", "Manushya"): Meaning(
        "Two practical temperaments tend to share the work of life without "
        "much theory. The two may forget to celebrate, because there is always "
        "something to be done first.",
        "Put one evening a month in the calendar that has no purpose.",
    ),
    ("Manushya", "Rakshasa"): Meaning(
        "One of the two takes life as it comes, the other one wants to change "
        "it. "
        "The practical side may find this exhausting, the strong-willed side "
        "may find the calm too slow. A clear task for the extra energy often "
        "brings peace.",
        "Choose one thing that may be changed this season, and let the rest "
        "be.",
    ),
    ("Rakshasa", "Rakshasa"): Meaning(
        "Two strong wills know each other's fire. Both tend to be honest, "
        "quick to flare up and quick to defend each other against the world. "
        "A quarrel here is loud and, with some care, short.",
        "Agree on a word that stops a quarrel for twenty minutes.",
    ),
}

# By the two counts between the Moon signs, the lower one first.
BHAKOOT_MEANINGS = {
    (1, 1): Meaning(
        "Both Moons are in one sign. The needs of the heart are alike, so "
        "family life has a common tone from the start. On a bad day both may "
        "need comfort at the same moment.",
        "Decide in good times who carries the evening when both are tired.",
    ),
    (2, 12): Meaning(
        "The two signs are neighbours, 2nd and 12th from each other. One side "
        "tends to gather and keep, the other one to spend and let go. Money, "
        "sleep and guests are the everyday places where this shows.",
        "Keep a common pot and two private ones, with amounts you both find "
        "fair.",
    ),
    (3, 11): Meaning(
        "The signs stand 3rd and 11th from each other, a relation of effort "
        "and gain. The two may work well as a team, with many plans, calls "
        "and friends around them.",
        "Give one plan a year the honour of being finished together.",
    ),
    (4, 10): Meaning(
        "The signs stand 4th and 10th from each other, home and career. One of "
        "them may hold the house while the other one looks outward, and the "
        "parts can change from year to year.",
        "Review the sharing of home and work once a year, before it has to be "
        "fought over.",
    ),
    (5, 9): Meaning(
        "The signs stand 5th and 9th from each other. They share an element "
        "and understand each other's joy. The old table still gives no points, "
        "because two dreamers may each follow their own ideal of family life.",
        "Talk about what a good ordinary Sunday looks like for each of you.",
    ),
    (6, 8): Meaning(
        "The signs stand 6th and 8th from each other, which is the least "
        "familiar angle. What is obvious for one heart has to be learned by "
        "the other one. Many couples find that this keeps them curious, once "
        "they stop expecting to be understood without words.",
        "Ask 'what would help you now?' instead of giving what would help you.",
    ),
    (7, 7): Meaning(
        "The two signs face each other. This is the angle of partners: each "
        "has what the other one lacks. Attraction and contrast come together, "
        "and the balance has to be found again from time to time.",
        "Praise the quality in the other one that you do not have.",
    ),
}

# A later tradition compares the three nadis with three natures. The verses of
# Muhurta Chintamani only name the groups.
NADI_NATURES = {
    "Adi": "light and quick",
    "Madhya": "warm and driven",
    "Antya": "calm and slow to change",
}
NADI_PAIRS = {
    # For a shared nadi the report adds milan.NADI_SAME_TEXT after the first
    # text, so these texts do not say again that both tire together.
    ("Adi", "Adi"): Meaning(
        "Two quick rhythms tend to speed each other up. Evenings fill "
        "themselves and plans change at noon.",
        "Put rest into the calendar like a visit that cannot be moved.",
    ),
    ("Madhya", "Madhya"): Meaning(
        "Two driven rhythms go at full heat together, and the two may "
        "achieve a lot as a pair.",
        "Two similar rhythms can tire at the same moments. Agree beforehand "
        "who slows down first when both are stretched.",
    ),
    ("Antya", "Antya"): Meaning(
        "Two calm rhythms make a steady home. Habits last for years, and "
        "nobody rushes anybody, though a needed change may wait a while.",
        "Take turns in being the one who starts something new each season.",
    ),
    ("Adi", "Madhya"): Meaning(
        "One rhythm is light and changes course, the other one is warm and "
        "heads for a goal. The first brings ideas, the second brings push. "
        "Together a day has movement in it.",
        "Let the quick one open the options, and the driven one close them.",
    ),
    ("Adi", "Antya"): Meaning(
        "One rhythm is quick, the other one calm. One of the two may be dressed "
        "while the other one is still looking for the keys. Over the years "
        "this difference often becomes a family joke and a real strength.",
        "Agree on a time to be ready and a time to leave, with fifteen minutes "
        "between them.",
    ),
    ("Madhya", "Antya"): Meaning(
        "One rhythm pushes, the other one steadies. The warm side gets things "
        "moving, the calm side sees to it that they last. Each may need to "
        "hear now and then that its pace is welcome.",
        "Plan one day at the fast pace and the next one at the slow pace.",
    ),
}

# --- Ways to live together --------------------------------------------------
# For the part "fits best with": one way for each koota, by how much of its
# points the pair has: all, some or none.
WAYS = {
    "varna": {
        "full": "Share one big aim, and say it to others as 'we'",
        "none": "Two separate fields to be proud of, and one common table",
    },
    "vashya": {
        "full": "Decide on the spot; both tend to move in the same direction",
        "some": "Take turns: one leads this month, the other one the next",
        "none": "Two free people with clear agreements, written and short",
    },
    "tara": {
        "full": "Support each other's plans openly, also in front of family",
        "some": "One plan at a time, with a check after the first month",
    },
    "yoni": {
        "full": "A home with few closed doors and long evenings for two",
        "some": "Fixed small habits of closeness, and free time for each",
        "none": "Two cosy corners in one home, and an invitation to visit",
    },
    "maitri": {
        "full": "Talk everything over; conversation is the strong side here",
        "some": "Learn something as a pair, so that the minds have a meeting "
                "place",
        "none": "A weekly talk with a list, where each point gets its time",
    },
    "gana": {
        "full": "One common style for guests, quarrels and weekends",
        "some": "A calm room for one of the two and a busy room for the other",
        "none": "Simple house rules about volume, pauses and apologies",
    },
    "bhakoot": {
        "full": "A joint plan for home and savings from early on",
        "none": "Separate pots and a common one, reviewed twice a year",
    },
    "nadi": {
        "full": "Split the day: each one leads in the hours that suit them",
        "none": "Protected quiet hours, because both tend to tire together",
    },
}

# --- Where one Moon falls in the other chart --------------------------------
# The house, counted from the lagna of the one who is spoken to. Comparing two
# charts in this way is a modern method.
MOON_IN_HOUSE = {
    1: "The other one's moods tend to be felt at once, as if they were one's "
       "own. Nearness is quick, and a little distance has to be chosen.",
    2: "The other one tends to feel at home at this person's table. Meals, "
       "family talk and shared savings may be where hearts open.",
    3: "The bond lives from messages, errands and small adventures. Many short "
       "contacts may count for more than one long evening.",
    4: "The other one brings a feeling of home. Quiet hours indoors, old songs "
       "and familiar food tend to matter here.",
    5: "The other one wakes the playful side. Laughter, music and a bit of "
       "courtship may stay part of the bond for years.",
    6: "Care shows itself in practical help here. A repaired lamp can be a "
       "declaration of love, and too much correcting can hurt.",
    7: "The other one's heart stands in the house of partnership itself. To be "
       "treated as equals tends to matter greatly to both.",
    8: "The other one touches what is usually kept private. Trust may grow "
       "slowly and then go very deep.",
    9: "The other one widens the view. Travel, study, belief and long talks "
       "about what is right may bring the two closer.",
    10: "The other one takes a real interest in work and goals. Being seen "
        "together and being proud of each other tends to matter.",
    11: "Friendship is the base here. The other one fits into the circle of "
        "friends, and shared hopes keep the bond young.",
    12: "The other one is close in quiet ways. Rest, journeys and time away "
        "from everybody may suit this bond best.",
}

# --- One person alone --------------------------------------------------------
# What a Moon sign tends to give in a marriage, and what it asks for. It carries
# the nature of the signs over to married life, as is commonly done today. The
# texts speak of the Moon, not of "you", because the section that uses them may
# be read by a parent as well (and may be rewritten by an AI, which must get the
# same text in both versions of the book).
MOON_SHARE = {
    "Aries": "A Moon in Aries tends to give courage: it acts, defends and "
             "starts again after a bad day. It needs a quick answer, and a "
             "partner who does not take a first reaction as the last word.",
    "Taurus": "A Moon in Taurus tends to give calm, good food and a promise "
              "that is kept. It needs time before a change, and comfort more "
              "than speeches.",
    "Gemini": "A Moon in Gemini tends to give talk, humour and a window to the "
              "world. It needs variety, and a partner who is happy to be asked "
              "ten questions at breakfast.",
    "Cancer": "A Moon in Karka (Cancer) tends to give care that notices "
              "everything. It needs to be asked how things are, and to feel "
              "that the door of the home is safely closed at night.",
    "Leo": "A Moon in Leo tends to give warmth, loyalty and a certain shine to "
           "ordinary days. It needs honest praise, and never to be corrected "
           "in front of others.",
    "Virgo": "A Moon in Virgo tends to give help that is exact: the form is "
             "filled in, the bag is packed. It needs thanks for small things, "
             "and permission to leave something imperfect.",
    "Libra": "A Moon in Libra tends to give fairness, charm and the will to "
             "find a middle. It needs a partner who says clearly what they "
             "want, so that nobody has to weigh for two.",
    "Scorpio": "A Moon in Scorpio tends to give depth: what it loves, it loves "
               "completely and in private. It needs trust that is never joked "
               "about, and time before it opens up.",
    "Sagittarius": "A Moon in Sagittarius tends to give hope, plans and an "
                   "honest opinion. It needs room to move, and a partner who "
                   "likes to grow together instead of keeping still.",
    "Capricorn": "A Moon in Capricorn tends to give reliability: it is there, "
                 "on time, also in the dull months. It needs respect for its "
                 "work, and somebody who brings a laugh when it forgets to.",
    "Aquarius": "A Moon in Aquarius tends to give friendship, tolerance and "
                "fresh ideas. It needs a bond without a leash, and patience "
                "when feelings arrive a day later than thoughts.",
    "Pisces": "A Moon in Pisces tends to give tenderness and a great deal of "
              "forgiveness. It needs a kind tone, quiet hours, and somebody "
              "who keeps an eye on the calendar.",
}

# The sign on the 7th house: how one likes to be met as an equal.
EQUAL_BY_SIGN = {
    "Aries": "a frank and lively partner, with whom a disagreement is over by "
             "dinner",
    "Taurus": "a steady partner, shared comfort and agreements that stay as "
              "they were made",
    "Gemini": "a partner to talk with, who brings news and changes the subject "
              "at the right time",
    "Cancer": "a caring partner, for whom family closeness is a daily matter",
    "Leo": "a warm, proud partner, with whom being seen together feels good",
    "Virgo": "a practical partner, who shows love through help and attention "
             "to detail",
    "Libra": "a polite and fair partner, with whom most things are decided "
             "together",
    "Scorpio": "an intense and private partner, with whom trust is worth more "
               "than ease",
    "Sagittarius": "an open partner with ideals, who enjoys travel, study and "
                   "plain words",
    "Capricorn": "a serious and patient partner, who builds slowly and keeps "
                 "to a plan",
    "Aquarius": "an independent partner, who is a friend first and needs air",
    "Pisces": "a gentle partner with imagination, who feels more than they "
              "explain",
}

# Where the 7th lord sits: which side of life a marriage tends to lean on.
SEVENTH_LORD_PLACES = {
    1: "one's own choices and the way one comes across",
    2: "family life, shared meals and careful savings",
    3: "messages, short trips and things learned side by side",
    4: "home, comfort and the place that feels like roots",
    5: "play, romance and ideas that belong only to the two",
    6: "daily work, help in practical matters and patience with routine",
    7: "the partnership itself, with clear and equal agreements",
    8: "deep trust, privacy and money that is handled together",
    9: "shared values, elders, learning and long journeys",
    10: "work, reputation and goals that each one respects",
    11: "friends, common hopes and the plans of a wider circle",
    12: "rest, quiet time for two and places far from home",
}

# How the two lords of the 7th houses see each other. Comparing them is a
# modern method.
SEVENTH_LORDS = {
    "same": "One planet rules both 7th houses. The two tend to expect "
            "similar things from a promise, so much can stay unspoken.",
    "good": "These two planets get along. What one of the two expects from "
            "a marriage tends to make sense to the other one.",
    "neutral": "These two planets are neutral to each other. Neither picture "
               "of marriage disturbs the other, and neither explains it, so a "
               "question now and then helps.",
    "mixed": "These two planets have a mixed relation. Some expectations fit "
             "at once, others need to be told, because they are not the same.",
    "opposed": "These two planets want different things. Each of the two may "
               "carry a picture of marriage that the other one has never seen, "
               "so telling each other about it is worth an evening.",
}

# How the other one may be in a period of each planet, and what they may like.
# It is read for the partner, so it says "they".
PERIODS_OF_PARTNER = {
    "Sun": "They may care more than usual about being respected, at work and "
           "at home. Ask for their opinion in front of others, and correct "
           "them only in private.",
    "Moon": "They may be softer, more changeable and more attached to home. A "
            "question about how they slept can matter more than a present.",
    "Mars": "They may be full of drive and short of patience. A shared task "
            "with a clear end suits them better than a long discussion.",
    "Mercury": "They may want to talk, learn and plan, sometimes late at "
               "night. Send the article, answer the message, join the list.",
    "Jupiter": "They may look for meaning, good advice and a wider plan. It "
               "is a kind time to talk about values and about elders.",
    "Venus": "They may long for beauty, ease and tenderness. A carefully "
             "chosen small thing can say more to them than a big promise.",
    "Saturn": "They may carry much duty and speak little about it. Relief in "
              "practical matters tends to reach them faster than cheering up.",
    "Rahu": "They may be restless and curious, with new wishes every month. "
            "Listen to the wish first, and ask about the plan a day later.",
    "Ketu": "They may need more silence than others expect. It is seldom "
            "about anyone else, and a calm presence without questions can do "
            "them good.",
}
