"""Couple harmony: the word tables for the chapters that all reports share.

The shared chapters read the buyer's chart. Their texts speak to one person who
lives with, or plans to live with, a partner. Everything about the partner is
in vama/reports/harmony.py, never here.

The houses of living together, with their sources (BPHS is Brihat Parashara
Hora Shastra, chapter 11, one verse for each house):

- 7th house, the partner and how two people meet as equals: BPHS 11.8.
- 4th house, home, comfort and peace of mind: BPHS 11.5.
- 5th house: the old list says learning and the mind (BPHS 11.6). Reading it
  as affection, play and romance is how it is read today.
- 2nd house, family and speech: BPHS 11.3.
- 3rd house: the old list says courage, effort and brothers and sisters
  (BPHS 11.4). Reading it as everyday talk and messages is modern.

The natural planets: Venus for affection and the partner, the Moon for the
mind and feelings, Mercury for speech (Phaladeepika chapter 15, the planets
and what they signify). The short role texts have at most 30 letters, because
they come several times in the tables.

The months of this book are joined for two charts (the lower score counts),
so its windows and bands have names of their own: calmer, ordinary and more
strained (NAMES). The shared line for books in which no six months reach 5.5
is switched off, because a joined score runs low for almost every couple;
harmony.HOW_CALM says so once instead.
"""

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from ..timing_words import WindowNames
from .questions import TALKS

# The order decides which planets get a section of their own in the shared
# chapters, and the points of the months for each of the two charts.
RULES = TopicRules(
    houses={
        7: (4, "partnership"), 4: (2, "home"), 5: (2, "affection"),
        2: (1, "family and speech"), 3: (1, "everyday talk"),
    },
    planets={
        "Venus": (2, "is the planet of affection"),
        "Moon": (2, "is the planet of feelings"),
        "Mercury": (1, "is the planet of speech"),
    },
)

HOUSES = {
    7: "The 7th house faces the lagna across the chart. It is the place of "
       "the person who stands opposite you as an equal, and of how you share "
       "decisions with them.",
    4: "The 4th house is the inside of the home: comfort, the mood in the "
       "rooms and the feeling of being able to rest. Two people share it "
       "every evening, whether they talk about it or not.",
    5: "The 5th house holds the light side of a bond: play, teasing, "
       "hobbies and the private jokes that only two people understand. It "
       "tends to fade first when life gets busy.",
    2: "The 2nd house is the family table and the voice used at it. How money "
       "is spoken about, and in what tone, belongs here as well.",
    3: "The 3rd house is daily contact: messages, small errands, quick calls "
       "and the courage to raise a difficult subject.",
}

ROLES = {
    "Sun": Role(
        "pride, roles and respect",
        "The Sun asks who decides and who is seen. In its time a remark about "
        "your choices may sting more than usual, and clear thanks for what "
        "the other does can cool many small disputes.",
    ),
    "Moon": Role(
        "moods, home and closeness",
        "The Moon turns attention to the home and to feelings. Moods may rise "
        "and fall faster in its time, and an evening without screens can do "
        "more for two people than any long talk.",
    ),
    "Mars": Role(
        "heat, honesty and quick words",
        "Mars speeds things up. Its time suits shared projects and plain "
        "words, and it can also turn a small remark into a debate, so a short "
        "pause before answering is worth a great deal.",
    ),
    "Mercury": Role(
        "talks, plans and messages",
        "Mercury fills the days with talk, lists and plans. Misreadings of "
        "messages are common in its time, so saying the important things face "
        "to face tends to work better than typing them.",
    ),
    "Jupiter": Role(
        "trust, patience and elders",
        "Jupiter widens the view. Its time tends to bring patience, good "
        "advice from older people and a wish to see the other side, though "
        "it may also bring a habit of lecturing.",
    ),
    "Venus": Role(
        "affection, ease and taste",
        "Venus softens the tone between two people. Outings, music, small "
        "gifts and the look of the home matter more in its time, and a "
        "friendly word may settle what a sharp one could not.",
    ),
    "Saturn": Role(
        "duty, distance and routine",
        "Saturn brings duties to the front. Its time may feel dry, with less "
        "room for fun, and a fixed weekly hour together keeps the bond warm "
        "while work and family take their share.",
    ),
    "Rahu": Role(
        "restless wishes, new roles",
        "Rahu stirs up wishes for something new: a move, a new role, a new "
        "circle. One of you may want change faster than the other, and naming "
        "the wish openly takes much of the strain out of it.",
    ),
    "Ketu": Role(
        "quiet, distance and letting go",
        "Ketu draws attention inward. One of you may seem far away or less "
        "interested in plans, which is usually about an inner sorting and not "
        "about the other person.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "The month puts your own needs in front. You may notice more clearly "
        "what you want from the bond, and say it more directly than usual.",
        ("Tell your partner one thing you would like more of",
         "Start a small habit that is only yours, such as a morning walk"),
        ("Taking a neutral remark about your looks or plans personally",
         "Deciding something for both of you without asking"),
        quiet="The month puts your own needs in front. Notice what you want "
              "from the bond, and keep it for a calmer evening to say.",
        quiet_try=("Write down one thing you would like more of, for later",
                   "Start a small habit that is only yours, such as a "
                   "morning walk"),
    ),
    2: MonthTheme(
        "Family, food and money talk fill the month. The tone of voice at the "
        "table may matter more than what is said.",
        ("Plan one meal together, from the shopping to the washing up",
         "Agree on one money question that has waited too long"),
        ("A sharp word about spending in front of others",
         "Old family stories used as arguments"),
        quiet_try=("Plan one meal together, from the shopping to the washing "
                   "up",
                   "Write the money questions down, and leave the deciding "
                   "for a calmer month"),
    ),
    3: MonthTheme(
        "Messages, errands and short trips keep you busy. Small courage helps "
        "now: raising a subject that both of you have avoided.",
        ("Take a short trip or a long walk together",
         "Write a note instead of a message for once"),
        ("Reading a tone into a short message that was not meant",
         "Errands that eat the evening you had planned"),
        quiet="Messages, errands and short trips keep you busy. Raise one "
              "avoided subject gently, in one sentence, on a calm evening, "
              "and leave the full talk for a calmer month.",
    ),
    4: MonthTheme(
        "The home itself is the theme: its rooms, its mood and its rules. "
        "What you put in order now tends to make the coming months easier.",
        ("Change one corner of the home so that both of you like it more",
         "Agree on quiet hours that both of you keep"),
        ("Bringing the stress of work into the evening",
         "A big change to the home that only one of you wants"),
    ),
    5: MonthTheme(
        "The light side of the bond is in focus: play, outings and humour. "
        "It is a good month to do something only for fun.",
        ("Plan an evening with no purpose except enjoying it",
         "Try a hobby that neither of you has tried before"),
        ("Competing over who is more fun or more right",
         "Spending on a treat that one of you did not want"),
        quiet="The light side of the bond is in focus: play, outings and "
              "humour. Small, easy fun suits the month better than a big "
              "plan.",
        quiet_try=("Plan a short evening with no purpose except enjoying it",
                   "Pick an old favourite film or walk rather than something "
                   "new"),
    ),
    6: MonthTheme(
        "Daily chores and small duties come up. Who does what at home may "
        "need a fresh look, and fairness counts more than speed.",
        ("Write down the chores and share them out again",
         "Fix the one daily task that always causes a sigh"),
        ("Keeping score of who did more",
         "Criticism that sounds like a list"),
    ),
    7: MonthTheme(
        "The month is about the two of you as equals. Agreements, plans and "
        "the balance of give and take are in the foreground.",
        ("Talk about one plan for the next year, side by side",
         "Thank your partner for something they do without being asked"),
        ("Giving in on everything to keep the peace",
         "Judging the whole bond by one difficult evening"),
        quiet_try=("Note one plan for the next year, to talk over in a "
                   "calmer month",
                   "Thank your partner for something they do without being "
                   "asked"),
    ),
    8: MonthTheme(
        "Things below the surface come up: shared money, old hurts, private "
        "worries. Patience and privacy help more than quick answers.",
        ("Talk about a worry while it is still small",
         "Sort one shared paper or account together"),
        ("Digging into the past in the middle of a quarrel",
         "Keeping a worry to yourself for weeks"),
    ),
    9: MonthTheme(
        "Ideas, beliefs and wider plans come up. Elders, teachers or a trip "
        "may show both of you a bigger picture.",
        ("Visit a place that means something to one of you",
         "Ask an older couple what helped them"),
        ("Preaching instead of talking",
         "Turning a small choice into a question of principle"),
    ),
    10: MonthTheme(
        "Work and public duties pull on the time you share. The home may need "
        "to make room for a busy month without feeling forgotten.",
        ("Agree on one evening a week that work does not touch",
         "Tell your partner what is happening at work, briefly"),
        ("Letting work stress decide the mood at home",
         "Promising time together and then not keeping it"),
    ),
    11: MonthTheme(
        "Friends, groups and shared hopes are in focus. Time with other "
        "people can refresh the bond, if both of you enjoy it.",
        ("Meet friends whom both of you like",
         "Say one wish for the coming year aloud to each other"),
        ("Comparing your bond with other couples",
         "A social calendar so full that you never meet alone"),
    ),
    12: MonthTheme(
        "The year breathes out. Rest, quiet time and letting go of old "
        "quarrels are favoured, and a little distance can do good for a "
        "while.",
        ("Plan real rest together, even if only for a weekend",
         "Let go of one old complaint for good"),
        ("Silences that are meant as a message",
         "Spending to cheer yourselves up"),
    ),
}

# The words of this book for its windows and months. Joined months are
# compared with each other: calmer, ordinary or more strained for the couple.
NAMES = WindowNames(
    strongest="Calmest stretch",
    another="Also calm",
    quiet="Most strained stretch",
    quiet_note="keep plans small and talks short",
    least="Least calm stretch",
    least_note="still ordinary for you",
    also="Also calm",
    labels={
        "strongest": "Calmest", "another": "Also calm", "quiet": "Strained",
        "least": "Least calm", "also": "Also calm",
    },
    bands={
        "stronger": "calmer", "ordinary": "ordinary",
        "quieter": "more strained",
    },
    month_leads={
        "stronger": "{month} is one of your calmer months together.",
        "ordinary": "{month} is an ordinary month for the two of you: "
                    "steady habits keep the peace.",
        "quieter": "{month} is one of your more strained months together: "
                   "keep plans small and talks short.",
    },
    month_again={
        "stronger": "{month} is still one of your calmer months together",
        "ordinary": "{month} is an ordinary month again",
        "quieter": "{month} is still one of your more strained months "
                   "together",
    },
    open_tip=(
        "Your calmest stretch is open now. Save the one conversation you keep "
        "postponing for these months."
    ),
    near_tip=(
        "Your calmest stretch opens in {start}. Save the one conversation you "
        "keep postponing for it."
    ),
    middle_tip=(
        "Note {start}, the first month of your calmest stretch, and save the "
        "one conversation you keep postponing for it."
    ),
    # A joined score runs low for almost every couple; HOW_CALM says so.
    low_even="",
    low_spread="",
)

# The book's own names of its houses, for the headings of the shared chapter.
AREAS = {
    7: "partnership and marriage", 4: "home and peace of mind",
    5: "affection and play", 2: "family and speech", 3: "everyday talk",
    6: "chores and daily routine", 10: "duties outside the home",
}

TOPIC = Topic(
    "relationship", RULES, HOUSES, ROLES, MONTHS,
    keeps=frozenset({"love", "home"}), marriage=True, areas=AREAS,
    names=NAMES, sky=False,
    talk=TALKS["harmony"],
)
