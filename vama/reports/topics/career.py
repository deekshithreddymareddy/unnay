"""Career: the word tables for the chapters that all reports share.

The houses are the 10th for career, the 6th for daily work, the 2nd for income
and the 11th for gains (Brihat Parashara Hora Shastra 11.3, 11.7 and 11.11-12).
The natural planets of work are from Phaladeepika 15.17.
"""

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from .questions import TALKS
from .work_sky import WORK_PASSING

RULES = TopicRules(
    houses={
        10: (4, "career"), 11: (2, "gains"), 2: (1, "income"),
        6: (1, "daily work"),
    },
    planets={
        "Sun": (1, "is one of the natural planets of work"),
        "Saturn": (1, "is one of the natural planets of work"),
        "Mercury": (1, "is one of the natural planets of work"),
        "Jupiter": (1, "is one of the natural planets of work"),
    },
)

HOUSES = {
    10: "The 10th house is the top of the chart, the place everybody can see. "
        "It stands for your role, your seniors and what you are known for.",
    6: "The 6th house is the working day itself: tasks, rivals, deadlines and "
       "the people you serve. A career is won or lost here in small pieces.",
    2: "The 2nd house shows what stays with you after the work is done: income "
       "that is kept, and the words with which you ask for it.",
    11: "The 11th house is where effort turns into results. It also stands for "
        "colleagues, networks and the people who pass on your name.",
}

ROLES = {
    "Sun": Role(
        "visibility, responsibility and contact with seniors",
        "The Sun puts your work in the light. In its time people in charge may "
        "look at you more closely, which suits a role with your own name on "
        "it, and suits hiding less well.",
    ),
    "Moon": Role(
        "work with people and changing routines",
        "The Moon makes work personal and changeable. Contact with the public "
        "tends to grow, schedules may shift, and your mood has more say in "
        "what you get done than you would like.",
    ),
    "Mars": Role(
        "drive, competition and fast decisions",
        "Mars brings the push to begin. Technical tasks, targets and contests "
        "may go well in its time, while long meetings and slow colleagues can "
        "try your temper.",
    ),
    "Mercury": Role(
        "learning, numbers, contacts and clear messages",
        "Mercury opens the inbox. Courses, interviews, reports and deals on "
        "small matters tend to multiply, and the person who writes the clear "
        "summary often gains the most.",
    ),
    "Jupiter": Role(
        "growth, trust and good advisers",
        "Jupiter widens the view. Teachers, seniors and good clients may take "
        "an interest in you, and tasks that need judgement come your way. The "
        "cost is a full calendar, because it is easy to say yes.",
    ),
    "Venus": Role(
        "cooperation, taste and pleasant work relations",
        "Venus smooths the way between people. Work in pairs, design, service "
        "and everything that should look good is favoured, and a friendly tone "
        "can settle what arguments could not.",
    ),
    "Saturn": Role(
        "duty, structure and slow, lasting results",
        "Saturn counts hours and keeps records. Its time may feel heavy with "
        "duty, yet a position built in it tends to stand for years, because "
        "nothing in it was a gift.",
    ),
    "Rahu": Role(
        "new fields, technology and unusual openings",
        "Rahu pulls you towards what is new in your line of work: technology, "
        "foreign contacts or a field your family does not know. Openings can "
        "be real and sudden, so reading the small print pays.",
    ),
    "Ketu": Role(
        "focus, research and letting go",
        "Ketu cuts away. A task, a title or an ambition may lose its taste, "
        "and what remains is the part of your work that you would do without "
        "applause. Specialists often do their best work now.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "This month puts you in front. How you present yourself counts as much "
        "as what you deliver, and a fresh start in one task fits well.",
        ("Update your profile and the photo that goes with it",
         "Say clearly which task you would like to own"),
        ("Taking a neutral remark about your work personally",
         "Starting three things because all of them are exciting"),
        quiet="This month turns to how you come across at work. It suits "
              "polishing your profile and your way of presenting more than a "
              "new start.",
        quiet_try=("Update your profile and the photo that goes with it",
                   "Write down which task you would like to own next"),
    ),
    2: MonthTheme(
        "The focus moves to pay and to how you speak about your value. It is a "
        "month of figures, offers and careful words.",
        ("List what you achieved, with numbers, before any talk about pay",
         "Put a fair price on one piece of your work"),
        ("Promises about money that are only spoken",
         "A sharp tone with the people who handle the accounts"),
        quiet="The focus moves to pay and to how you speak about your value. "
              "Gathering your figures now makes a later talk about pay easier.",
        quiet_try=("List what you achieved, with numbers, for a later talk "
                   "about pay",
                   "Find out what similar roles are paid"),
    ),
    3: MonthTheme(
        "Effort and messages carry this month. Short trips, calls and small "
        "pushes may open more than one grand plan.",
        ("Write to five people you have not spoken to for a year",
         "Practise one skill for twenty minutes a day"),
        ("Sending a message while you are still annoyed",
         "Letting many small errands eat the best hours"),
        quiet="Effort and messages carry this month, at a calmer pace. Small, "
              "regular practice suits it better than a burst of new contacts.",
        quiet_try=("Practise one skill for twenty minutes a day",
                   "Reply to the messages that have waited longest"),
    ),
    4: MonthTheme(
        "Work looks inward: the desk, the base, the team behind you. What you "
        "put in order now tends to carry the busier months that follow.",
        ("Clear your workspace and the oldest folder on your computer",
         "Agree at home on the hours that belong to work"),
        ("Bringing the mood of the office to the dinner table",
         "A move or change of office that nobody has thought through"),
        quiet="Work looks inward: the desk, the base, the team behind you. A "
              "calmer month is a good time to put them in order.",
    ),
    5: MonthTheme(
        "Ideas flow more freely. It is a month for proposals, creative work "
        "and learning something because you like it.",
        ("Turn one idea into a page that others can read",
         "Offer to teach or present what you know"),
        ("Falling in love with a plan before checking its cost",
         "Taking a big risk because the last one went well"),
        quiet="Ideas come up, while support is calmer. Write them down and test "
              "them on paper before you show them.",
        quiet_try=("Turn one idea into a page and keep it for later",
                   "Learn something small because you like it"),
    ),
    6: MonthTheme(
        "The working day itself is the theme: backlog, competition and "
        "routine. Plain, steady work tends to be noticed now.",
        ("Finish the three tasks that have waited longest",
         "Fix the one step in your routine that always goes wrong"),
        ("Office arguments that are not yours",
         "Saying yes to every request until nothing is done well"),
        quiet="The working day itself is the theme: backlog and routine. "
              "Clearing old tasks suits this month better than taking on new "
              "ones.",
    ),
    7: MonthTheme(
        "Other people hold the key this month: clients, partners and the other "
        "side of the table. Agreements go better when both can win.",
        ("Meet the client or colleague you usually only write to",
         "Put a working agreement in writing"),
        ("Giving way on everything to keep the peace",
         "Judging a partner by one bad day"),
        quiet="Other people hold the key this month: clients and colleagues. "
              "Listening and clear notes do more now than new agreements.",
        quiet_try=("Meet the client or colleague you usually only write to",
                   "Write down what each side expects from a working "
                   "agreement"),
    ),
    8: MonthTheme(
        "Things happen below the surface: reviews, audits, changes of plan. "
        "Research and careful reading suit this month more than show.",
        ("Read the contract, the policy or the data that nobody reads",
         "Make a backup plan for the project you depend on"),
        ("Office rumours, above all the interesting ones",
         "Forcing a decision while facts are still missing"),
        quiet="Things happen below the surface: reviews and changes of plan. "
              "It is a month for reading, checking and backing up.",
    ),
    9: MonthTheme(
        "The view gets wider. Teachers, travel, higher study and people from "
        "other places may show you the next step.",
        ("Ask a senior person for twenty minutes of advice",
         "Apply for the course or the conference"),
        ("Preaching to colleagues who did not ask",
         "Planning the far future while this week's work waits"),
        quiet="The view gets wider, at a calmer pace. Reading about a course "
              "or a field prepares the next step.",
        quiet_try=("Find out what the course or the conference asks of you",
                   "Ask a senior person for twenty minutes of advice"),
    ),
    10: MonthTheme(
        "Work is more on show this month. Results are seen, and so are "
        "mistakes, so prepared work tends to shine.",
        ("Show a finished piece of work to the people who decide",
         "Ask for the role, the review or a good reference"),
        ("Working so visibly that you forget to rest",
         "Arguing with someone senior in front of others"),
        quiet="Work is on show this month, while support is calmer. Finishing "
              "and checking your work prepares it for a stronger month.",
        quiet_try=("Finish one piece of work to show later",
                   "Note what you would ask for in your next review"),
    ),
    11: MonthTheme(
        "Earlier effort comes back as contacts, answers and gains. Groups and "
        "friends matter more than solo work now.",
        ("Join the group where people of your field meet",
         "Follow up on every open application or invoice"),
        ("Counting a gain before it has arrived",
         "Spending time with a network that only takes"),
        quiet="Earlier effort may come back slowly this month. Keeping in "
              "touch with your groups prepares later gains.",
        quiet_try=("Follow up on every open application or invoice",
                   "Keep in touch with the group where people of your field "
                   "meet"),
    ),
    12: MonthTheme(
        "The year of work breathes out. Distant contacts, quiet tasks and rest "
        "are favoured, and what is finished can be let go.",
        ("Close accounts, files and projects that are over",
         "Plan real time off before the next start"),
        ("Hidden costs in travel or subscriptions",
         "Starting something loud before you have rested"),
        quiet="The year of work breathes out. Closing files and planning rest "
              "suit this month.",
    ),
}

# The book keeps the work and money sentences of the shared tables, and the
# general ones (sentence_tags.py). Its houses get their career names.
TOPIC = Topic(
    "career", RULES, HOUSES, ROLES, MONTHS,
    keeps=frozenset({"work", "money"}),
    areas={
        10: "career and public role", 6: "daily work and service",
        2: "income and what you keep", 11: "gains, colleagues and networks",
        # LIFE_AREAS adds romance to the 5th; a career book reads it for
        # study and ideas.
        5: "study and creativity",
    },
    division="D10",
    talk=TALKS["career"],
    passing=WORK_PASSING,
)
