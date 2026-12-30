"""The year ahead: the word tables of the report, and its topic.

The topic of the shared chapters is called "your plans". Its houses are the
11th (hopes fulfilled), the 9th (good fortune), the 10th (action) and the 5th
(ideas), from Brihat Parashara Hora Shastra 11.6 and 11.10-12. How the months
of love, work and money score is not decided here: those numbers come from the
Marriage Timing, the Career and the Money report.

The Muntha is the lagna moved on by one sign for each year of life. It belongs
to the annual charts of the Tajika books (Hayanaratna, chapter 5; Tajika
Neelakanthi), and so does the ruler of the year (vama/varshphal.py). The words
for the twelve houses and the seven rulers are our own.
"""

from typing import NamedTuple

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from ..timing_words import WindowNames
from .questions import TALKS

RULES = TopicRules(
    houses={
        11: (3, "hopes fulfilled"), 9: (2, "good fortune"),
        10: (2, "action"), 5: (1, "ideas"),
    },
    planets={
        "Jupiter": (1, "is the natural planet of growth"),
        "Sun": (1, "is the natural planet of purpose"),
    },
)

HOUSES = {
    11: "The 11th house is where a wish turns into a result. For a single "
        "year it is the first house to read, because it shows how easily "
        "plans arrive and which friends carry them along.",
    9: "The 9th house holds what comes as a gift: good advice, a teacher, the "
       "right meeting on the right day. A plan with its support tends to move "
       "with little force.",
    10: "The 10th house is the doing itself. It shows how visible your steps "
        "are, and whether a plan leaves the notebook and meets the world.",
    5: "The 5th house is the first spark. It stands for ideas, study and what "
       "you do for joy, the part of a year that no calendar can order.",
}

ROLES = {
    "Sun": Role(
        "purpose, and being seen for it",
        "The Sun asks what the year is for. In its time a plan with your own "
        "name on it tends to move, and one you follow only to please others "
        "may lose its light.",
    ),
    "Moon": Role(
        "changing moods, family and the public",
        "The Moon makes a year move like a tide. Plans may grow quickly and "
        "rest again, and the people at home often decide the pace more than "
        "the calendar does.",
    ),
    "Mars": Role(
        "speed, courage and the first step",
        "Mars gives a year its starts. Something you have talked about for "
        "long may simply begin, and finishing it takes more patience than "
        "beginning it did.",
    ),
    "Mercury": Role(
        "messages, learning and many small plans",
        "Mercury fills a year with talk, papers and short trips. Several "
        "small plans may do better than a single large one, as long as "
        "someone keeps the list.",
    ),
    "Jupiter": Role(
        "growth, good advice and wider plans",
        "Jupiter makes a year roomy. Teachers and well-wishers tend to "
        "appear, and a plan may grow larger than you first drew it, which is "
        "pleasant and needs a limit.",
    ),
    "Venus": Role(
        "company, comfort and agreement",
        "Venus makes a year friendlier. Plans made with others are favoured, "
        "and so is everything that should be beautiful, while hard decisions "
        "may be put off with a smile.",
    ),
    "Saturn": Role(
        "structure, duty and slow results",
        "Saturn gives a year its bones. It may ask for early mornings and "
        "plain work, and what is built this way tends to be still standing "
        "when the next year begins.",
    ),
    "Rahu": Role(
        "new ground and sudden openings",
        "Rahu brings the unfamiliar into a year: another town, another "
        "circle, a tool you had never used. Openings may come fast, so a "
        "night's sleep before an answer is worth a lot.",
    ),
    "Ketu": Role(
        "clearing out and going deeper",
        "Ketu makes a year lighter. A plan you carried for the wrong reason "
        "may quietly drop away, and the one that stays tends to get your full "
        "attention.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "You are the subject of this month. A fresh habit, a new look or an "
        "open word about what you want tends to be noticed.",
        ("Choose the one plan of the year that is really yours",
         "Change a small habit on the day the Sun enters the sign"),
        ("Making every conversation about yourself",
         "Announcing more than you have begun"),
        quiet="You are the subject of this month. In a quieter one, it suits "
              "looking at your habits more than changing them all.",
        quiet_try=("Write one line about how you want this year to feel",
                   "Drop one small habit that no longer fits"),
    ),
    2: MonthTheme(
        "Money, food, family and the tone of your voice share this month. "
        "What you keep matters more than what you win.",
        ("Look at last month's spending without blaming anyone",
         "Have one unhurried meal with the family each week"),
        ("Words at the table that cannot be taken back",
         "Buying something large to lift a mood"),
    ),
    3: MonthTheme(
        "Calls, short trips and brothers, sisters or neighbours fill the "
        "days. Small brave steps count for more than plans on paper.",
        ("Send the message you have been drafting in your head",
         "Practise one thing for ten days in a row"),
        ("Starting a quarrel by text",
         "Filling every free hour with errands"),
    ),
    4: MonthTheme(
        "The month turns towards home. Rooms, parents and a quiet mind are "
        "the ground on which the rest of the year stands.",
        ("Repair or clear one corner of the home",
         "Visit or call an older relative without a reason"),
        ("Carrying the mood of the day through the front door",
         "Deciding about a move in a single evening"),
        quiet="The month turns towards home, at a slow pace. Rest here is "
              "useful work.",
        quiet_try=("Clear one drawer a week",
                   "Keep two evenings free of plans"),
    ),
    5: MonthTheme(
        "Ideas, children, study and play come forward. What you do gladly now "
        "may show you what to do next.",
        ("Give an afternoon to something you love and do not need",
         "Turn one idea into a page, a drawing or a list"),
        ("Taking a bold chance because the last one went well",
         "Laughing off an idea before it can stand"),
        quiet="Ideas, children, study and play come forward. In a quieter "
              "month, collect ideas and let them ripen.",
        quiet_try=("Keep a small book for ideas and only fill it",
                   "Read about something you know nothing of"),
    ),
    6: MonthTheme(
        "Daily order is the theme: duties, helpers, disputes and unfinished "
        "tasks. Dull work done now makes the coming months lighter.",
        ("Finish three small tasks that have waited longest",
         "Agree with others on who does what"),
        ("Doing everyone's share and resenting it",
         "Turning a small disagreement into a matter of honour"),
    ),
    7: MonthTheme(
        "The other person is at the centre: a partner, a client, someone "
        "across the table. Agreements tend to move when both sides speak.",
        ("Ask the other side what they need before you say what you need",
         "Put one shared plan into the calendar"),
        ("Saying yes only to keep the peace",
         "Expecting others to guess what is wrong"),
        quiet="The other person is at the centre. A quieter month suits "
              "listening more than settling things.",
        quiet_try=("Ask one person how the year looks from their side",
                   "Write down what you would want in an agreement"),
    ),
    8: MonthTheme(
        "Things under the surface come up: shared money, old papers, private "
        "thoughts. The month favours sorting over showing.",
        ("Put important papers and passwords in order",
         "Finish an old conversation kindly"),
        ("Reading a delay as a refusal",
         "Digging in matters that others wish to keep private"),
    ),
    9: MonthTheme(
        "The view widens. Travel, teachers, elders and beliefs come closer, "
        "and good advice may arrive without being asked for.",
        ("Plan a journey or a course, even a short one",
         "Thank someone who once taught you"),
        ("Collecting advice in place of deciding",
         "Preaching to people who only wanted company"),
        quiet="The view widens. In a quieter month it suits reading and "
              "planning a journey more than leaving on one.",
        quiet_try=("Read a book by someone you disagree with",
                   "Look up what a journey or a course would take"),
    ),
    10: MonthTheme(
        "This is the public month. Work done now may be seen by people who "
        "decide things, so finished pieces are worth more than busy days.",
        ("Finish one thing that others can see",
         "Tell the right person what you are aiming for"),
        ("Answering every message and finishing nothing",
         "Letting home carry the whole price of a busy month"),
        quiet="The public side of life is in view. In a quieter month, "
              "polishing work serves you more than showing it.",
        quiet_try=("Prepare one piece of work for a stronger month",
                   "Ask for one honest remark about your work"),
    ),
    11: MonthTheme(
        "Friends, groups and results share this month. A wish spoken to the "
        "right person may travel further than you could carry it.",
        ("Tell two friends what you hope for this year",
         "Collect what is owed to you, in favours or in money"),
        ("Joining a third group when two already tire you",
         "Counting a result before it has arrived"),
        quiet="Friends, groups and results share this month. In a quieter "
              "one, keeping in touch is enough.",
        quiet_try=("Send a greeting to three people you miss",
                   "Note which wish of the year still matters"),
    ),
    12: MonthTheme(
        "The circle closes. Rest, distant places, giving and letting go are "
        "favoured, and a little emptiness makes room for the next round.",
        ("Leave some days blank on purpose",
         "Give away what has not been used for a year"),
        ("Filling the silence with spending",
         "Starting something large from tired hands"),
    ),
}

TOPIC = Topic(
    "plans", RULES, HOUSES, ROLES, MONTHS, talk=TALKS["year"],
    names=WindowNames(heading="Your windows for {topic}"),
)


class Muntha(NamedTuple):
    """What a year with the Muntha in one house turns around."""

    theme: str  # goes on after "a year of"
    long: str
    helps: str


# By the house counted from the birth lagna.
MUNTHA = {
    1: Muntha(
        "beginnings and your own direction",
        "The circle of twelve starts again, as it did at birth. Questions of "
        "who you are and how you wish to live may feel fresh, and habits "
        "chosen now tend to colour the whole round.",
        "Name one habit you would like to have for the next twelve years.",
    ),
    2: Muntha(
        "savings, family and your voice",
        "The year turns around what stays: the family table, what you put "
        "aside and the way you speak. Small, regular amounts tend to matter "
        "more than one large gain.",
        "Agree in the family on one thing to save for.",
    ),
    3: Muntha(
        "effort, courage and short journeys",
        "Results in such a year usually follow your own push. Brothers, "
        "sisters, neighbours and new skills may play a larger part than "
        "seniors or luck.",
        "Learn one skill that you can use within the same year.",
    ),
    4: Muntha(
        "home, parents and peace of mind",
        "Life leans inward. Rooms, roots and rest may ask for time that you "
        "had meant for work, and a calmer base tends to be the real result of "
        "the year.",
        "Give the home a fixed evening each week.",
    ),
    5: Muntha(
        "ideas, learning and joy",
        "The annual books are friendly to this place. Study, children, "
        "creative work and light-hearted company may bring more than strict "
        "planning would.",
        "Keep one project that has no purpose except joy.",
    ),
    6: Muntha(
        "daily work, order and patience with others",
        "The annual books ask for patience here. Tasks, rivals and small "
        "disputes may take their share of the year, and steady routine is "
        "what usually carries people through it well.",
        "Finish one old matter before you accept a new one.",
    ),
    7: Muntha(
        "partners and agreements",
        "Much of the year is decided together with someone else. A partner, a "
        "client or an open rival may show you your own wishes more clearly "
        "than you could alone.",
        "Put shared promises into plain written words.",
    ),
    8: Muntha(
        "change below the surface",
        "The annual books ask for patience here too. Shared money, old papers "
        "and private questions may need sorting, and what you clear away "
        "tends to make the following year much lighter.",
        "Do the paperwork early and leave some room in the calendar.",
    ),
    9: Muntha(
        "good fortune, teachers and long journeys",
        "This is one of the three places that the annual books like most. "
        "Advice, travel and trust in something larger may open what effort "
        "alone had not.",
        "Ask a person you respect for one honest opinion.",
    ),
    10: Muntha(
        "work that is seen",
        "This is one of the three places that the annual books like most. "
        "Your work may come into view, and a role with more say in it tends "
        "to be nearer than in other years.",
        "Decide early what you would like to be known for this year.",
    ),
    11: Muntha(
        "gains, friends and wishes",
        "This is one of the three places that the annual books like most. "
        "Friends and groups may carry your plans, and a wish that waited for "
        "long tends to have better chances.",
        "Tell your circle plainly what you are hoping for.",
    ),
    12: Muntha(
        "rest, distance and letting go",
        "The annual books ask for patience here as well. Spending, faraway "
        "places and time alone may grow, and the year often closes a round "
        "more than it opens one.",
        "Set a spending limit that still leaves room for rest.",
    ),
}


class Ruler(NamedTuple):
    """What a year ruled by one planet turns around."""

    theme: str  # goes on after "a year of"
    long: str
    helps: str


# The ruler of the year in the annual chart. The words are our own.
RULERS = {
    "Sun": Ruler(
        "purpose, seniors and being seen",
        "With the Sun as ruler a year tends to ask who you are in front of "
        "others. Seniors and officials may take notice, your father's side "
        "can matter more, and work done half in the dark seldom satisfies.",
        "Put your name on one piece of work that you are proud of.",
    ),
    "Moon": Ruler(
        "people, moods and changes of pace",
        "With the Moon as ruler a year moves in waves. The public, food, "
        "care and family may take a larger place, and plans tend to go best "
        "when they leave room for a change of mood.",
        "Fix only the next two weeks, and leave the rest in pencil.",
    ),
    "Mars": Ruler(
        "drive, contests and technical work",
        "With Mars as ruler a year likes speed. Tools, targets, property and "
        "sport may come forward, and courage tends to be paid better than "
        "waiting. A short temper costs more than usual too.",
        "Sleep one night before you answer a message that annoys you.",
    ),
    "Mercury": Ruler(
        "talk, learning and trade",
        "With Mercury as ruler a year runs on words and numbers. Messages, "
        "papers, courses, trade and younger people may bring the openings, "
        "and a clear question often moves more than a strong push.",
        "Keep one notebook for every promise, price and idea of the year.",
    ),
    "Jupiter": Ruler(
        "growth, teachers and trust",
        "With Jupiter as ruler a year tends to widen. Teachers, children, "
        "study, belief and fair advice may open doors, and generosity often "
        "finds its way back. The one risk is to say yes to too much.",
        "Before the largest decision, ask somebody with more years behind "
        "them.",
    ),
    "Venus": Ruler(
        "agreement, comfort and beauty",
        "With Venus as ruler a year looks for what pleases and joins. "
        "Relationships, art, clothes, vehicles and a kinder home may ask for "
        "time and money, and friendly terms tend to reach further than hard "
        "ones.",
        "Set a budget for beautiful things, and then enjoy them.",
    ),
    "Saturn": Ruler(
        "patience, duty and lasting work",
        "With Saturn as ruler a year goes at walking pace. Duties, older "
        "people, land and long tasks may fill it, and what is built slowly "
        "now tends to stand for many years.",
        "Give the task that you have put off longest one hour a week.",
    ),
}


class Plan(NamedTuple):
    """An everyday plan and where to look for its month."""

    name: str
    side: str  # "love", "work", "money" or "plans": whose months are used
    houses: tuple[int, ...]  # the Sun's houses that suit it
    why: str


PLANS = (
    Plan("Begin something in your own name", "work", (1, 5, 10),
         "a house of starting or of being seen"),
    Plan("Meet people and talk about marriage", "love", (5, 7, 11),
         "a house of romance, partnership or friends"),
    Plan("Talk about pay or a price", "money", (2, 10, 11),
         "a house of income, work or gains"),
    Plan("Learn or practise a skill", "plans", (3, 5, 9),
         "a house of practice, study or teachers"),
    Plan("Put the home in order", "plans", (2, 4),
         "a house of family or home"),
    Plan("Finish papers and old tasks", "work", (6, 8, 12),
         "a house of duties, papers or endings"),
    Plan("Travel or change the scene", "plans", (3, 9, 12),
         "a house of short, long or distant journeys"),
)

# What each quarter of a year is good for, by the side of life that leads it.
# Two lines each: the first and third quarter take the first one.
QUARTER_HELPS = {
    "love": (
        "Leave free evenings in this quarter; people need time more than "
        "plans do.",
        "Plan one day away together, or with the people you would like to "
        "know better.",
    ),
    "work": (
        "Place the task that others will judge into this quarter.",
        "Tell one senior or client in this quarter what you have finished.",
    ),
    "money": (
        "Look at income and spending together once in this quarter.",
        "Collect what others still owe you in this quarter.",
    ),
}
