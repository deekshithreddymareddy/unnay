"""Texts as an AI service might write them, for tests/test_ai_writing.py.

They are written by hand for one made-up person. Each pair has a draft, as the
site wrote it in December 2026, and a GOOD text that says the same in other
words. The drafts are kept here, so these tests do not change when the reports
get a new wording. Each entry of BAD changes one thing in a good text, so that
a fact is wrong or the tone is too sure.
"""

from datetime import datetime

from vama import calculate_chart


def made_up_chart():
    """Gives the chart of a person who does not exist."""
    return calculate_chart(
        datetime(1994, 11, 27, 6, 35), 26.8467, 80.9462, tz="Asia/Kolkata"
    )


DRAFTS = {
    "spouse": """\
In Vedic astrology the 7th house stands for marriage. Yours is in Vrishabha \
(Taurus), and its lord is Venus. The planets connected with this house tend to \
bring marriage matters forward when their turn comes.

This is what we find from August 2030 to January 2031, first in the dashas and \
then in the sky.

The Rahu mahadasha helps because Rahu sits with your 7th lord and acts for \
Venus, the lord of its sign. The Jupiter antardasha helps because Jupiter rules \
your 2nd house (family) and is the planet that blesses marriage.

For most of this period, Jupiter aspects your 7th house. Saturn passes through \
your 4th house.""",

    "career": """\
Your chart gives work its best support from May 2027 to October 2027. These six \
months average 6.1 out of 10. A second window runs from December 2030 to May \
2031, with an average of 5.3.

In all, you have 14 supportive, 35 steady and 11 patient months.

The lowest average of any six months in a row is 2.1, from November 2027 to \
April 2028. Quiet does not mean bad. Such a time suits learning, repairs and \
preparation more than bold moves.

Read this as a calendar of tendencies. It is not career or money advice, and it \
does not know the offers, people and duties in your life.""",

    "business": """\
Your chart clearly favours a job, with 71% against 29% for business. The gap \
between the two sides is wide.

The percentage comes from points. Seven rules are checked for each side, and \
they can give each side up to 19 points. In your chart, business has 4 and a \
job has 14.

This describes a tendency: with a job, effort may flow more easily for you than \
with business. A chart does not know your skills, your savings or the market.""",

    "love": """\
Venus is the planet of affection. Yours is in Tula (Libra), in your 12th house. \
You tend to show affection through fairness, good manners and time spent as a \
pair.

The 5th house stands for romance. Yours is in Meena (Pisces). Its lord, \
Jupiter, sits in your 1st house, so romance may grow through your own \
confidence, because people respond to who you are.""",

    "yogas": """\
Mars has +9 points, is strong and takes part in 2 yogas. It stands for energy, \
courage and action, which often shows as starting things and seeing hard tasks \
through.

The Moon has +5 points, is medium and takes part in 3 yogas. It stands for \
feelings, care and the mind, which can show as understanding people and \
adapting to them.

The fewest points, +2, go to Mercury (thinking, speech and trade) and Venus \
(love, beauty and comfort). These subjects may need more conscious effort. That \
is useful to know and nothing to worry about.""",
}

# Dates and numbers that the new text must have in exactly this form.
KEEP = {
    "spouse": ["August 2030 to January 2031"],
    "career": ["May 2027 to October 2027", "December 2030 to May 2031"],
    "business": ["71%", "29%"],
    "love": [],
    "yogas": [],
}

GOOD = {
    "spouse": """\
Marriage belongs to the seventh house in Vedic astrology. In your chart it \
falls in Vrishabha (Taurus), and Venus is its lord. Planets that are linked \
with this house tend to move marriage matters along once their turn arrives.

Here is what comes together in August 2030 to January 2031. We begin with the \
dashas and then look up at the sky.

The Rahu mahadasha is on your side, because Rahu sits with your 7th lord and \
acts for Venus, which rules the sign it is in. The Jupiter antardasha supports \
you too, since Jupiter rules your second house of family and is known as the \
planet that blesses marriage.

During most of these months, Jupiter aspects your seventh house, while Saturn \
passes through your fourth house.""",

    "career": """\
The warmest support for your work comes from May 2027 to October 2027. These \
six months have an average of 6.1 out of ten. Another good stretch is December \
2030 to May 2031, and its average is 5.3.

Counted together, there are 14 supportive, 35 steady and 11 patient months \
ahead of you.

Nowhere do six months in a row have a lower average than 2.1, which is the \
time from November 2027 to April 2028. A quiet time is not a bad one. It suits \
learning, repairs and careful preparation better than bold moves.

Think of all this as a calendar of tendencies. It is not career or money \
advice, for a chart knows nothing of the offers, people and duties in your \
life.""",

    "business": """\
A job is what your chart clearly favours: it has 71%, against 29% for \
business. That is a wide gap between the two sides.

Behind these percentages are points. We check seven rules for each side, and \
each side can collect up to nineteen points. In your chart, business has four \
and a job has fourteen.

All of this is a tendency. Your effort may flow more easily in a job than in a \
business of your own. Your skills, your savings and the market are things that \
no chart can know.""",

    "love": """\
The planet of affection is Venus. In your chart it is in Tula (Libra), in the \
twelfth house. Fairness, good manners and time together as a pair tend to be \
your way to show affection.

Romance belongs to the fifth house, which is in Meena (Pisces) for you. \
Jupiter, its lord, sits in your first house. Romance may therefore grow out of \
your own confidence, as people respond to the person you are.""",

    "yogas": """\
Mars comes first with +9 points. It is strong and has a part in two yogas. \
Energy, courage and action are its subjects, and they often show when you start \
things and see hard tasks through.

Next is the Moon with +5 points, which is medium and has a part in three yogas. \
Feelings, care and the mind belong to it. This can show as a gift for \
understanding people and adapting to them.

The fewest points, +2, belong to Mercury, the planet of thinking, speech and \
trade, and to Venus, the planet of love, beauty and comfort. These subjects may \
ask for a little more conscious effort. It is useful to know and no reason to \
worry.""",
}

# What is wrong, the report, the good words, and the bad words.
BAD = [
    # A planet with the house of another one, or in another role
    ("another house", "spouse", "passes through your fourth house",
     "passes through your seventh house"),
    ("rules became sits in", "spouse", "Jupiter rules your second house",
     "Jupiter sits in your second house"),
    ("Saturn gets the house of Jupiter", "spouse",
     "since Jupiter rules your second house",
     "since Saturn rules your second house"),
    ("aspects became passes through", "spouse",
     "Jupiter aspects your seventh house",
     "Jupiter passes through your seventh house"),
    ("two planets swapped", "spouse",
     "Jupiter aspects your seventh house, while Saturn passes",
     "Saturn aspects your seventh house, while Jupiter passes"),
    ("house of the 5th lord", "love", "sits in your first house",
     "sits in your twelfth house"),

    # A planet or a house with another sign
    ("sign of the 7th house", "spouse", "Vrishabha (Taurus)", "Tula (Libra)"),
    ("only one of the two names changed", "love", "Tula (Libra)",
     "Tula (Pisces)"),
    ("the lord of another house", "spouse", "and Venus is its lord",
     "and Mars is its lord"),

    # Dates
    ("a moved end", "career", "May 2027 to October 2027",
     "May 2027 to November 2027"),
    ("quiet and good time swapped", "career", "November 2027 to April 2028",
     "December 2030 to May 2031"),
    ("a date from nowhere", "love", "Romance may therefore grow",
     "From June 2029 romance may therefore grow"),
    ("a year without its month", "love", "Romance may therefore grow",
     "In 2029 romance may therefore grow"),
    ("an invented length of time", "love", "Romance may therefore grow",
     "Within two years romance may therefore grow"),

    # Percentages and other numbers
    ("percentages swapped", "business", "71%, against 29%",
     "29%, against 71%"),
    ("sides swapped", "business", "against 29% for business",
     "against 29% for a job"),
    ("points swapped", "business",
     "business has four and a job has fourteen",
     "business has fourteen and a job has four"),
    ("month counts swapped", "career", "14 supportive, 35 steady",
     "35 supportive, 14 steady"),
    ("points of another planet", "yogas", "the Moon with +5 points",
     "the Moon with +9 points"),
    ("another number in words", "yogas", "a part in three yogas",
     "a part in four yogas"),
    ("a lost number", "career", ", and its average is 5.3", ""),
    ("a percentage made from points", "career", "6.1 out of ten",
     "6.1 out of ten, or 61%"),

    # The condition of a planet
    ("medium became strong", "yogas", "which is medium", "which is strong"),
    ("exalted from nowhere", "love", "it is in Tula", "it is exalted in Tula"),

    # The tone
    ("may became is", "business", "Your effort may flow more easily",
     "Your effort flows more easily"),
    ("may became will", "love", "Romance may therefore grow",
     "Romance will therefore grow"),
    ("tends to is gone", "love", "tend to be your way", "are your way"),
    ("new advice", "career", "Think of all this",
     "You should change your job. Think of all this"),
    ("new money advice", "business", "All of this is a tendency.",
     "Invest in training. All of this is a tendency."),
    ("a promise", "love", "Romance may therefore grow",
     "Romance is sure to grow, or may therefore grow"),
    ("a frightening word", "yogas", "no reason to worry",
     "no reason to fear an illness"),
    ("a list", "yogas", "Mars comes first", "- Mars comes first"),
]
