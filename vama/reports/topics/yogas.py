"""Yogas: the word tables for the chapters that all reports share.

In those chapters the topic is called "your talent", because a yoga is read as
a talent, and because the word also fits a chart without any yoga.

The houses are those whose lords form a Raja yoga: the trines 9 and 5 and the
angles 10, 4 and 7 (Brihat Parashara Hora Shastra 34.11-15 and 39.33-37). The
1st house belongs to them too. It has its own section in "Where you start
from", so it is not described twice.

The points of the planets are not here. They come from the yogas of the chart
(see talent_links in yoga_facts.py), and the houses give only one point each.
"""

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from .questions import TALKS
from .work_sky import WORK_PASSING

RULES = TopicRules(
    houses={
        9: (1, "good fortune"), 10: (1, "action that is seen"),
        5: (1, "ideas and learning"), 4: (1, "inner ground"),
        7: (1, "partners"),
    },
    # The planets that form the yogas take this place (see topic_for).
    planets={},
)

HOUSES = {
    9: "The 9th house is the best of the trines. When its lord joins the lord "
       "of an angle, the old books speak of a Raja yoga, because good fortune "
       "meets a place where something can be done with it.",
    10: "The 10th house is the strongest of the angles. A talent that reaches "
        "it through its lord or its planets tends to be seen by people who "
        "never asked to see it.",
    5: "The 5th house is the second trine. It holds what you seem to have "
       "brought along: quick understanding, taste, and the joy of making "
       "something for its own sake.",
    4: "The 4th house is the angle under your feet. It shows whether a gift "
       "has a quiet room, a home and a calm mind from which it can work.",
    7: "The 7th house is the angle opposite you. Many gifts stay half asleep "
       "until another person asks for them, and this house describes that "
       "person's side of the table.",
}

ROLES = {
    "Sun": Role(
        "a talent that is asked to show its face",
        "The Sun wakes what can stand in daylight. Gifts that carry your own "
        "signature tend to do well in its time, and modest ones may be pushed "
        "to the front before they feel ready.",
    ),
    "Moon": Role(
        "a gift led by feeling and instinct",
        "The Moon wakes talents through people. Something you do for others "
        "without thinking, such as listening, cooking or calming, may turn "
        "out to be the rare thing about you.",
    ),
    "Mars": Role(
        "courage to use the gift, and impatience with it",
        "Mars wakes a talent by putting it under pressure. A contest, a "
        "deadline or a rival can bring out in a week what practice alone did "
        "not bring out in a year.",
    ),
    "Mercury": Role(
        "practice, exchange and many small trials",
        "Mercury wakes a talent by taking it apart and naming the pieces. "
        "Notes, lessons and conversations multiply, and a skill you could not "
        "explain before may become one you can teach.",
    ),
    "Jupiter": Role(
        "teachers, trust and a wider use for the gift",
        "Jupiter wakes a talent by finding it a purpose. Someone with more "
        "experience may see what you have, and the gift can grow from a "
        "private pleasure into something that serves a group.",
    ),
    "Venus": Role(
        "grace, enjoyment and people who like the result",
        "Venus wakes what is pleasing in a talent. The same skill may be "
        "offered with better taste now, and friends or partners often open a "
        "door that effort had only leaned against.",
    ),
    "Saturn": Role(
        "slow proof, and a gift that becomes a craft",
        "Saturn wakes a talent by testing it. The shine wears off and the "
        "working hours remain, and a gift that survives this usually belongs "
        "to you for the rest of your working life.",
    ),
    "Rahu": Role(
        "an unusual stage and a large appetite",
        "Rahu puts a talent on a stage it was not made for: another country, "
        "a new technology, a strange audience. That can wake it overnight, "
        "and it can also tempt you to promise more than you have practised.",
    ),
    "Ketu": Role(
        "fewer talents, used more deeply",
        "Ketu takes the applause away and looks at what is left. Gifts you "
        "used only to impress may fall asleep, and one that needs no audience "
        "often becomes remarkably precise.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "The spotlight rests on you as a person. People may judge the gift by "
        "the way you carry it, so an honest introduction is worth more than a "
        "clever one.",
        ("Finish the sentence \"I am good at\" without a joke or an excuse",
         "Let one person see your best work who has never seen it"),
        ("Comparing your first try with someone's hundredth",
         "Changing your whole style after a single comment"),
        quiet="You as a person are in view. A quieter month suits getting "
              "your introduction ready more than giving it.",
        quiet_try=("Write down in one line what you are good at",
                   "Gather two or three pieces of work you would show"),
    ),
    2: MonthTheme(
        "This month asks what your gift is worth and how you speak about it. "
        "Store and sort what you have already made.",
        ("Collect your finished pieces in one folder or on one shelf",
         "Say a kind, exact sentence about someone else's skill"),
        ("Giving away hours of skilled work out of politeness",
         "Boasting at the family table and regretting it later"),
    ),
    3: MonthTheme(
        "Hands and voice want practice. Short daily tries tend to do more for "
        "a talent now than one long and perfect session.",
        ("Practise for fifteen minutes on ten days in a row",
         "Send a small piece of work to a friend and ask for one remark"),
        ("Dropping an exercise as soon as it becomes dull",
         "Teasing a relative or colleague about their efforts"),
    ),
    4: MonthTheme(
        "A gift needs a place to live. The month favours corners, tables, "
        "instruments and the peace of mind in which you use them.",
        ("Set up a spot at home that is only for this one skill",
         "Ask an older relative which talent runs in the family"),
        ("Waiting for the ideal room before you begin",
         "Letting a quarrel at home eat the evening you had set aside"),
    ),
    5: MonthTheme(
        "Play returns. What you make for pleasure may come out better than "
        "what you make for a purpose, and learning feels light.",
        ("Make something useless and beautiful",
         "Try your skill in a form you have never used"),
        ("Showing a raw idea to the harshest critic you know",
         "Giving up a lovely hobby because it does not pay"),
        quiet="Play is in view. In a quieter month, small private tries "
              "tend to serve a talent better than a show.",
        quiet_try=("Sketch, hum or tinker for half an hour without a goal",
                   "Note three ideas and keep them for a stronger month"),
    ),
    6: MonthTheme(
        "Talent meets housekeeping. The dull parts of a skill, such as "
        "scales, drills and corrections, are the useful ones now.",
        ("Work on the weakest link of your best skill",
         "Offer the skill where someone has a real problem to solve"),
        ("Treating every correction as an attack",
         "Competing with a person who is not even in the race"),
    ),
    7: MonthTheme(
        "Your gift looks for its counterpart. A partner, an audience or an "
        "honest opponent may draw out what you cannot reach alone.",
        ("Do one thing together that you usually do alone",
         "Ask a person you trust what they come to you for"),
        ("Letting the other side choose all the music",
         "Hiding your skill so that nobody feels smaller"),
    ),
    8: MonthTheme(
        "Digging is favoured more than showing. Old notes, buried wishes and "
        "a skill you once dropped may still have life in them.",
        ("Open the notebook or the case you closed years ago",
         "Study how a master of your field really works"),
        ("Keeping a talent secret until it has gone stale",
         "Reading a slow week as a sign that the gift has left"),
    ),
    9: MonthTheme(
        "Teachers come closer, living ones and those in books. The month "
        "likes long views and gratitude to the people who taught you.",
        ("Write to a former teacher and say what stayed with you",
         "Hear or watch someone who is far better than you"),
        ("Collecting lessons instead of using them",
         "Trusting a big name more than your own ear"),
    ),
    10: MonthTheme(
        "The gift goes to work. What you can do may be seen, named and put to "
        "use by people who decide things.",
        ("Use your best talent in plain view at least once",
         "Accept a task that is slightly too large for you"),
        ("Performing so hard that the work becomes thin",
         "Taking credit that belongs to the whole team"),
        quiet="Your gift at work is in view. A quieter month suits finishing "
              "and polishing what others will see later.",
        quiet_try=("Finish one piece of work to the standard you want",
                   "Note what you would like to be asked to do next"),
    ),
    11: MonthTheme(
        "Friends carry the news of what you can do. One good word in the "
        "right circle may count for more than a month of self-praise.",
        ("Join a circle where your skill is normal, not special",
         "Introduce two gifted people to each other"),
        ("Saying yes to every group and practising with none",
         "Measuring a gift by the number of likes"),
        quiet="Friends and circles are in view. In a quieter month, staying "
              "in touch tends to do more than asking for a good word.",
        quiet_try=("Send a short note to someone whose work you admire",
                   "Go to one meeting of a circle and mostly listen"),
    ),
    12: MonthTheme(
        "Let the field lie open. A talent that rests for some weeks often "
        "comes back with a new idea nobody forced.",
        ("Take a few days without practice, on purpose",
         "Use your gift once where no one knows your name"),
        ("Calling a pause laziness",
         "Starting a large project from sheer guilt"),
    ),
}

# The shared chapters keep the sentences about work and money and the
# general ones, because a yoga is read here as a talent that is used (PLAN
# 1.3). The D9 section gives the general "what lasts" reading.
TOPIC = Topic(
    "talent", RULES, HOUSES, ROLES, MONTHS,
    keeps=frozenset({"work", "money"}),
    checked=False,
    talk=TALKS["yogas"],
    passing=WORK_PASSING,
    by_points=True,
)
