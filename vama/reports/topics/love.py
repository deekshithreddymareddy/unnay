"""Love or family match: the word tables of this report.

The first part is for the chapters that all reports share. The second part is
for the chapters that only this report has.

Where the houses and planets come from (BPHS is Brihat Parashara Hora Shastra,
PD is Phaladeepika):

- 7th house, marriage: BPHS 11.8 and PD 1.13.
- 2nd house, family: BPHS 11.3.
- 9th house, teacher and father: PD 1.14. Reading it as elders is modern.
- 11th house, fulfilment: PD 1.15. Reading it as friends and wishes is modern.
- 5th house: the old lists say learning and intelligence (BPHS 11.6, PD 1.12).
  Reading it as romance is modern.
- Venus, love and marriage: PD 15.16. Moon, the heart: PD 15.15. Mars, courage:
  PD 15.15. Jupiter, good judgement: PD 15.16.

The tables on Mars, the Moon and Jupiter in the signs, on the stars, on D9, on
the ways to meet and on the kinds of person carry these old meanings over to
modern life. They are our own wording, and the report says so.
"""

from dataclasses import replace
from typing import NamedTuple

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from .love_sky import MARRIAGE_PASSING
from .questions import LOVE_SINGLE, LOVE_TOGETHER, TALKS

# The order decides which planets get a section of their own. The points behind
# the dates are those of vama/spouse_timing.py, not these.
RULES = TopicRules(
    houses={
        7: (4, "marriage"), 5: (2, "romance"), 2: (2, "family"),
        11: (2, "friends and wishes"), 9: (1, "elders"),
    },
    planets={
        "Venus": (3, "is the planet of love and marriage"),
        "Moon": (1, "stands for the heart"),
        "Jupiter": (2, "is the planet that blesses marriage"),
        "Mars": (1, "gives the courage for a first step"),
    },
)

HOUSES = {
    7: "The 7th house is the person opposite you: the one who becomes your "
       "equal. Both ways of finding a partner end at this door, so it counts "
       "for love and for family involvement alike.",
    5: "The 5th house is the spark before anything is settled: a crush, a "
       "shared joke, the film you both still talk about. A strong tie with "
       "this house speaks for a partner of your own finding.",
    2: "The 2nd house is the table you grew up at. It shows how your people "
       "talk, what they hold dear, and how a new person is received there.",
    11: "The 11th house is the wider circle, where a friend says: you two "
        "have to meet. It also holds your wishes, including the one that you "
        "rarely say aloud.",
    9: "The 9th house belongs to elders, teachers and the values that were "
       "handed to you. It shows whose blessing would make a yes feel whole.",
}

# A table can name one planet three times, so the first texts stay short: up
# to 30 characters.
ROLES = {
    "Sun": Role(
        "clear wishes, a frank word",
        "The Sun makes you surer about whom you want beside you. In its time "
        "you may introduce someone openly, or ask an elder for a frank view, "
        "and half-hearted meetings lose their charm.",
    ),
    "Moon": Role(
        "feelings and visits at home",
        "The Moon brings feelings to the surface. You may want a partner who "
        "fits into ordinary evenings, and a visit at someone's home can say "
        "more than five meetings in a cafe.",
    ),
    "Mars": Role(
        "first steps and plain words",
        "Mars shortens the distance between liking and saying so. A message "
        "may be sent that has waited for months. At home the same heat can "
        "turn a talk about marriage into a contest, so short talks work best.",
    ),
    "Mercury": Role(
        "chats and new introductions",
        "Mercury fills the phone with messages. New contacts, profiles and "
        "introductions by people of your own age tend to come in its time, "
        "and humour can tell you early whether two minds fit.",
    ),
    "Jupiter": Role(
        "good advice and serious talks",
        "Jupiter is a friend of weddings in this tradition. Its time often "
        "brings well-meant advice, a respected person who knows somebody, and "
        "talks in which both sides speak about the long run.",
    ),
    "Venus": Role(
        "romance, warmth and parties",
        "Venus turns your attention to affection. Invitations, music and "
        "celebrations may put you in the same room as someone you like, and "
        "you tend to show your warmest side without trying.",
    ),
    "Saturn": Role(
        "patience and lasting promises",
        "Saturn asks whether a feeling can carry ordinary weeks. Fewer people "
        "may come into question in its time, and those who stay tend to mean "
        "it. Elders often have more to say now.",
    ),
    "Rahu": Role(
        "new circles, surprising people",
        "Rahu leads past the usual circle: another city, another language, an "
        "app you swore you would never use. The pull can be strong, so a few "
        "slow weeks show what is real in it.",
    ),
    "Ketu": Role(
        "distance and quiet reflection",
        "Ketu thins out the guest list. You may feel less need to be paired "
        "off just because others are, and an old idea of the right partner "
        "can fall away and make room for a truer one.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "The light is on you this month. How you come across counts, and so "
        "does knowing what you want before anybody asks.",
        ("Write down what you hope for in a partnership, in three honest lines",
         "Notice which company leaves you most at ease"),
        ("Talking about yourself for a whole first meeting",
         "Reading a slow reply as an opinion about you"),
        quiet="This month is about you, at a calm pace. It suits getting clear "
              "on what you want before anybody asks.",
        quiet_try=("Write down what you hope for in a partnership, in three "
                   "honest lines",
                   "Keep the evenings that leave you rested"),
    ),
    2: MonthTheme(
        "Family is the stage now. Meals, visits and family talk may bring the "
        "subject of marriage to the table, with or without your help.",
        ("Tell your family one thing that matters to you in a partner",
         "Ask at home how they picture the first meeting of two families"),
        ("Old family stories that get mixed with today's question",
         "Agreeing to a meeting only to end an argument"),
        quiet="Family is in the background of the month. It suits listening "
              "at home and noting what matters most to your family.",
        quiet_try=("Note what your family asks about most, and think about "
                   "your answers",
                   "Ask at home how they picture the first meeting of two "
                   "families"),
    ),
    3: MonthTheme(
        "Messages and short trips carry the month. A light tone often opens "
        "more than a careful speech.",
        ("Write first, with a question that cannot be answered by yes",
         "Meet someone halfway, for an hour and a cup of tea"),
        ("Long chats that never become a meeting",
         "Sending screenshots of private messages to the whole group"),
        quiet="Messages and short trips are in the background. The month "
              "suits answering what is open rather than starting many new "
              "chats.",
        quiet_try=("Reply to the messages that matter, and let the rest wait",
                   "Plan a short outing for one of your stronger months"),
    ),
    4: MonthTheme(
        "Home and calm are in focus. It is a month to notice with whom you "
        "can sit in silence, and what kind of home you imagine.",
        ("Share a simple meal at home, with others around if you like",
         "Talk with your family while doing something else, such as cooking"),
        ("Letting the mood at home decide about a person you hardly know",
         "Hiding in comfort when a friendly invitation is waiting"),
    ),
    5: MonthTheme(
        "Romance, hobbies and laughter have room this month, and nothing has "
        "to be decided yet.",
        ("Say yes to the concert, the class or the game night",
         "Pay a sincere compliment and leave it at that"),
        ("Planning the wedding after the second coffee",
         "Comparing a real person with a scene from a film"),
        quiet="Romance and hobbies are on the calendar at a gentle pace. The "
              "month suits enjoying what you already have.",
        quiet_try=("Keep one hobby evening free each week",
                   "Notice what made you laugh this month, and with whom"),
    ),
    6: MonthTheme(
        "Everyday habits show themselves. Small frictions teach you more about "
        "a match than candlelight does.",
        ("Run an ordinary errand together and watch how you share it",
         "Clear up one misunderstanding that is older than a month"),
        ("Testing a person in secret instead of asking",
         "Counting who wrote last and who paid last"),
    ),
    7: MonthTheme(
        "The month belongs to the two of you, or to the place beside you that "
        "is still free. Serious talks and first meetings fit this theme.",
        ("Meet in person instead of sending one more message",
         "Ask what a good marriage looks like to the other person"),
        ("Saying what pleases and meaning something else",
         "Letting two families talk while the two of you stay silent"),
        quiet="Partnership is the theme, at a slower pace. The month suits "
              "listening and getting to know someone better over big "
              "questions.",
        quiet_try=("Ask one question about daily life, and listen to the "
                   "whole answer",
                   "Write down what a good partnership means to you"),
    ),
    8: MonthTheme(
        "Things turn private. Trust grows in quiet talks now, and big "
        "announcements can wait a few weeks.",
        ("Share one worry about marriage with somebody you trust",
         "Give a hesitant person time, and name a day to speak again"),
        ("Rumours from relatives about a person you have not met",
         "Looking through old profiles and old photos late at night"),
    ),
    9: MonthTheme(
        "Elders, travel and values have the word. A view from further away "
        "may make a crowded question simple.",
        ("Ask an older couple what they wish they had asked each other",
         "Talk about customs and freedom before they become a quarrel"),
        ("Treating an opinion as a duty because it comes from an elder",
         "Lecturing your family about modern times"),
    ),
    10: MonthTheme(
        "Work and public life take up the days. Someone may notice you while "
        "you do what you are good at.",
        ("Go to the event after work that you usually skip",
         "Say openly how much time your work leaves for a partner"),
        ("Presenting a partner, or yourself, like a list of achievements",
         "Cancelling a meeting for a task that could wait"),
        quiet="Work takes up the days. The month suits keeping your evenings "
              "free over adding new events.",
        quiet_try=("Say openly how much time your work leaves for a partner",
                   "Keep one evening each week free of work"),
    ),
    11: MonthTheme(
        "Friends open doors this month. Groups, celebrations and online "
        "circles may hold an introduction that nobody planned.",
        ("Tell two close friends plainly what you hope for",
         "Go along to a gathering where you know only the host"),
        ("Asking ten people for their opinion about one person",
         "Chasing popularity when one good talk was the wish"),
        quiet="Friends are around you at a slower pace. The month suits time "
              "with a few close friends over large gatherings.",
        quiet_try=("Meet one close friend and talk about what you hope for",
                   "Write down three wishes for a marriage"),
    ),
    12: MonthTheme(
        "The pace slows down. Distance, rest and time alone show you whom you "
        "miss and what you can let go of.",
        ("Write a letter that you may or may not send",
         "Spend a quiet weekend with no plans and no big questions"),
        ("Making a lonely evening the judge of your whole future",
         "Promising visits and journeys that you cannot keep"),
    ),
}

# "Try this" in the month cards for a reader who said that they are single.
# Only the months whose usual lines fit both cases less well are here.
SINGLE_TRY = {
    1: ("Write down what you are looking for, in three honest lines",
        "Choose a photo that looks like you on a normal day"),
    4: ("Invite someone to a simple meal, with others around if you like",
        "Talk with your family while doing something else, such as cooking"),
    11: ("Tell two friends plainly that you would like to meet someone",
         "Go along to a gathering where you know only the host"),
    12: ("Write a letter that you may or may not send",
         "Spend a quiet weekend without any search at all"),
}
# The same for a reader who said that they are seeing someone.
TOGETHER_TRY = {
    1: ("Tell the person you are seeing one thing you hope for in a shared "
        "life",
        "Notice which company leaves you both most at ease"),
    # Only the months with more support for a talk at home tell the reader
    # to speak (TALK_TRY, added in love.talk_cards); this month prepares.
    2: ("Prepare what you want to say at home, in two calm sentences",
        "Ask at home how they picture the first meeting of two families"),
    3: ("Send one message in the day that has nothing to do with plans",
        "Take a short trip together, even for an afternoon"),
    4: ("Share a simple meal with the person you are seeing, with family "
        "around if you like",
        "Talk with your family while doing something else, such as cooking"),
    5: ("Plan one evening that is only fun, with no talk of the future",
        "Pay a sincere compliment and leave it at that"),
    7: ("Talk about where each of you would like to live later on",
        "Ask what a good marriage looks like to the other person"),
    10: ("Keep one evening each week free of work for the two of you",
         "Say openly how much time your work leaves for a partner"),
    11: ("Introduce the person you are seeing to one close friend",
         "Plan a small gathering with friends from both sides"),
}
# The first "Try this" line of the month cards with more support for a talk
# at home (love.talk_months), for a reader who is seeing someone: the first
# such month, then the others.
TALK_TRY = {
    "seeing": ("Speak at home about the person you are seeing, in two calm "
               "sentences",
               "A calm month to speak at home, or to follow up a first talk"),
    "known": ("Suggest a first meeting of the two families, short and "
              "ordinary",
              "A calm month for the next talk at home about the two of you"),
}
# The answers of the order question "Are you seeing someone now?" (see
# vama_web/extras.py). An empty answer means that nothing was said.
STATUSES = ("single", "seeing", "known")

TOPIC = Topic(
    "marriage", RULES, HOUSES, ROLES, MONTHS,
    keeps=frozenset({"love", "home"}), marriage=True,
    areas={7: "marriage and partnership"},
    # The marriage timing counts Jupiter and Saturn in the sky itself, so
    # the chapter on the slow planets in the sky is left out, as in the
    # spouse and milan books.
    sky=False,
    division="D9",
    talk=TALKS["love"],
    passing=MARRIAGE_PASSING,
)


def topic_for(status: str) -> Topic:
    """Takes the answer to "Are you seeing someone now?". Gives the topic
    with the "Try this" lines of the month cards, the closing lines of the
    questions and the steps of the plan for that answer.

    Without an answer the usual lines, which fit both cases, are kept. The
    month cards are never sent to an AI service.
    """
    changes = {}
    talk = TOPIC.talk
    if status == "single":
        changes, talk = SINGLE_TRY, LOVE_SINGLE
    if status in ("seeing", "known"):
        changes, talk = TOGETHER_TRY, LOVE_TOGETHER
    if not changes:
        return TOPIC
    months = {}
    for house, theme in MONTHS.items():
        months[house] = theme
        if house in changes:
            months[house] = replace(theme, move=changes[house])
    return replace(TOPIC, months=months, talk=talk)


# --- Mars, the Moon and Jupiter, read for love -----------------------------

# Mars by sign, Aries to Pisces: how you show that you are interested.
INTEREST_BY_SIGN = (
    "You tend to say it straight. A clear \"I would like to see you again\" "
    "fits you better than a month of hints, and a refusal may sting for a day "
    "and then be over.",
    "You show interest by staying. You turn up again, remember the favourite "
    "sweet and keep your word, long before you name the feeling. Nobody can "
    "hurry you into it.",
    "You flirt with words. A quick joke, a link to a song or a question at "
    "midnight may be your first step, and you often write to find out whether "
    "you like someone.",
    "You move sideways, the way a shy person crosses a room. You may offer "
    "help or food first, and you tend to wait for a small signal before you "
    "show more.",
    "You like to make an entrance. A generous plan, a good seat at the show "
    "or an open compliment may be your way, and you enjoy it when the effort "
    "is noticed.",
    "You fix things. A mended charger, a corrected form or a well-planned "
    "route can be a declaration from you, though the other person may need a "
    "hint to read it as one.",
    "You ask politely and leave the door open. You may weigh a first message "
    "for days, since you would like it to please both of you. Once invited, "
    "you are a charming companion.",
    "You watch before you act, and then you mean it. Interest from you tends "
    "to be quiet and concentrated: few words, full attention, and a memory "
    "for everything that was said.",
    "You invite people along. A trip, a talk or a plan for next month may be "
    "on the table within an hour, and your openness makes it easy to say yes.",
    "You take it seriously from the start. You tend to plan the meeting, "
    "arrive on time and ask real questions, and your interest shows in effort "
    "more than in sweet words.",
    "You become a friend first. You may share an unusual idea, a project or a "
    "group before anything romantic is said, and the other person can be the "
    "last to notice.",
    "You drop gentle hints. A song, a look or a kind act may carry the "
    "message, and you often hope to be understood without having to ask.",
)

# One small thing that helps, for the same signs of Mars.
INTEREST_HELPS = (
    "After your clear sentence, leave a pause that is long enough for theirs.",
    "Say the feeling aloud once. Reliability alone can look like politeness.",
    "Turn the third good chat into a meeting.",
    "Ask for one hour of someone's time, with a place and a day.",
    "Let the other person choose the second plan.",
    "Add one warm sentence to the practical help.",
    "Send the second draft of the message. The seventh is rarely better.",
    "Tell them one thing about yourself for each thing you found out.",
    "Put a real date behind one of the plans you made together.",
    "Leave one hour of the meeting without any plan.",
    "Say at some point that this is more than friendship for you.",
    "Follow a hint with a plain question, so that nobody has to guess.",
)

# The Moon by sign: what lets you relax with a new person.
HEART_BY_SIGN = (
    "Your heart opens when something happens. Doing things side by side calms "
    "you more than talking about feelings, and a person who can laugh after a "
    "short quarrel may feel like home.",
    "Your heart opens slowly and through the senses. Good food, a familiar "
    "place and an unhurried voice help, while sudden changes of plan can make "
    "you close the shutters.",
    "Your heart opens in conversation. You need someone who answers, asks "
    "back and can take a joke, and a long silence may worry you more than a "
    "disagreement.",
    "Your heart opens where it is safe. You notice who is kind to a waiter "
    "or a lost stranger, and you tend to warm up once you have seen a person "
    "among their own people.",
    "Your heart opens when it is appreciated. A sincere word in front of "
    "others can stay with you for weeks, and you give twice as much back when "
    "you feel chosen.",
    "Your heart opens through small proofs. A kept appointment, a remembered "
    "detail or a tidy apology may convince you more than a bouquet, and you "
    "like to be useful too.",
    "Your heart opens in good company. Politeness, fairness and a shared "
    "taste calm you, and you may find it hard to relax while something "
    "unfriendly hangs in the air.",
    "Your heart opens late and then completely. You tend to test the ground "
    "before you show anything tender, and one kept secret can bring you "
    "closer than a hundred messages.",
    "Your heart opens outdoors, on the road and over big questions. Honesty "
    "lets you breathe, and you may feel crowded by a person who wants to know "
    "where you are every hour.",
    "Your heart opens when someone proves steady. You may look calm while you "
    "are deeply moved, and you tend to trust people who respect your work and "
    "your time.",
    "Your heart opens when it is left some space. Friendship comes first, and "
    "a person who accepts your odd habits without comment can get closer than "
    "one who praises you.",
    "Your heart opens through moods, music and shared quiet. You often sense "
    "how someone feels before they say it, and gentleness impresses you more "
    "than success.",
)

# Jupiter by sign: which promise you believe, and whose advice reaches you.
TRUST_BY_SIGN = (
    "a person who acts on a good principle without waiting for company. "
    "Advice reaches you when it is short and leaves the decision to you",
    "a person who builds patiently and shares what they have. Advice reaches "
    "you when it has been tested in real life",
    "a person who stays curious and can change an opinion. Advice reaches you "
    "in the form of a good question",
    "a person who looks after others without keeping accounts. Advice reaches "
    "you when it comes from somebody who clearly wishes you well",
    "a person who is generous when nobody is watching. Advice reaches you "
    "when your dignity is respected along the way",
    "a person whose small habits match their large words. Advice reaches you "
    "when it is precise, and when praise is not used as sugar",
    "a person who can see both sides and still decide. Advice reaches you "
    "best in a calm talk between equals",
    "a person who can hear an uncomfortable truth. Advice reaches you when it "
    "is given in private and kept there",
    "a person who lives by what they believe, with a laugh. Advice reaches "
    "you through teachers, books and people who have travelled",
    "a person who keeps a promise when it has become inconvenient. Advice "
    "reaches you when it is modest and backed by experience",
    "a person who treats everyone alike. Advice reaches you when it comes "
    "from a friend and leaves room for an unusual answer",
    "a person who forgives easily and means it. Advice reaches you through "
    "kindness, long before it reaches you through argument",
)

# What the condition of Mars, the Moon and Jupiter adds, and what may help.
LOVE_PLANET_LEVELS = {
    "Mars": {
        "strong": "Mars is strong in your chart, so a first step may cost you "
                  "less than it costs others.",
        "medium": "Mars has ordinary strength in your chart. Your courage "
                  "tends to grow with the second and third try.",
        "weak": "Mars has less strength of its own in your chart. You may "
                "prefer to be found, and a friend who makes the first contact "
                "can be a real help.",
    },
    "Moon": {
        "strong": "The Moon is strong in your chart, so you may find your "
                  "balance again soon after a disappointment.",
        "medium": "The Moon has ordinary strength in your chart. Rest and "
                  "good company usually settle your mood within a day or two.",
        "weak": "The Moon has less strength of its own in your chart. "
                "Feelings may swing more at the start, so give a new person "
                "more than one kind of day.",
    },
    "Jupiter": {
        "strong": "Jupiter is strong in your chart, so your judgement of "
                  "people is an ally you can lean on.",
        "medium": "Jupiter has ordinary strength in your chart. Your judgement "
                  "of people tends to be sound when you are not in a hurry.",
        "weak": "Jupiter has less strength of its own in your chart. Doubts "
                "about your own judgement may come up, and a wise friend can "
                "lend you a second pair of eyes.",
    },
}
LOVE_PLANET_HELPS = {
    "Moon": {
        "strong": "Tell people what calms you. They would like to know.",
        "medium": "Meet once when you are tired. Kindness on such a day "
                  "counts double.",
        "weak": "Sleep before you answer a message that has moved you.",
    },
    "Jupiter": {
        "strong": "Ask yourself what you would tell a friend in your place.",
        "medium": "Write down what you noticed after each of the first three "
                  "meetings, and compare.",
        "weak": "Name one person whose judgement you trust, and tell them "
                "early.",
    },
}

# The star of Venus has a lord. It adds what first catches your attention.
ATTENTION_BY_STAR_LORD = {
    "Sun": "a person who stands up straight for something",
    "Moon": "a soft voice and a person who listens",
    "Mars": "energy, courage and a quick comeback",
    "Mercury": "wit, and a mind that is never bored",
    "Jupiter": "good sense, and a person who makes others feel wiser",
    "Venus": "charm, good manners and a sense for beautiful things",
    "Saturn": "calm, seriousness and a person who does not push",
    "Rahu": "something unusual that you cannot quite explain",
    "Ketu": "a quiet person who needs no audience",
}

# What the dignity of a planet in D9 adds for love. The words go on after "In
# D9, the chart that tradition reads for marriage, it stands in Pisces, ".
D9_IN_LOVE = {
    "exalted": "its best sign, so this side of you may shine more in a "
               "settled bond than in the first weeks",
    "own": "a sign of its own, so a partner can rely on this side of you for "
           "a long time",
    "friend": "among friends, so this side of you tends to stay pleasant "
              "under daily pressure",
    "neutral": "on neutral ground, so this side of you becomes what the two "
               "of you make of it",
    "enemy": "where it has to adapt, so this side of you may need a patient "
             "partner and a few clear words",
    "debilitated": "where it is shy, so this side of you may grow through "
                   "practice and through a partner who encourages it",
}

# Two planets of relationship that are related at birth.
TIES = {
    ("Venus", "Mars"): (
        "Affection and courage work as a pair in you. Liking someone and "
        "showing it tend to happen on the same day."
    ),
    ("Venus", "Moon"): (
        "Affection and feeling speak one language in you. When you are fond "
        "of someone, your mood shows it, and tenderness comes without a plan."
    ),
    ("Venus", "Jupiter"): (
        "Affection and good judgement sit together in you. You may fall for "
        "people whom your wiser self also likes."
    ),
    ("Moon", "Mars"): (
        "Feeling and action are wired closely in you. You may defend a loved "
        "one within seconds, and hurt can come out as heat."
    ),
    ("Moon", "Jupiter"): (
        "Feeling and good judgement support each other in you. Comfort, "
        "advice and hope tend to come to you from people as well as to them."
    ),
    ("Mars", "Jupiter"): (
        "Courage and good judgement share a road in you. Once something seems "
        "right to you, you may speak up for it in front of both families."
    ),
}


# --- The family, the marriage house and D9 ---------------------------------

# How the lord of the lagna sees the lord of the 2nd house, and the other way
# round: the compound friendship of BPHS 3.55-58, from 2 down to -2. Reading
# it for talks at home is modern.
HOW_YOU_HEAR_THEM = {
    2: "You tend to take your family's wishes seriously without being asked. "
       "Their view may feel like a second voice of your own, so keep an ear "
       "open for the first one.",
    1: "You tend to hear the care behind your family's questions, even when "
       "the question itself is clumsy.",
    0: "You tend to weigh your family's view like any other good argument: "
       "some of it convinces you, and some of it does not.",
    -1: "A family opinion may sound like pressure to you before you have "
        "heard it to the end. A day between their words and your answer often "
        "changes the tone.",
    -2: "You may feel that your family speaks about another person when they "
        "speak about you. Telling them who you are today can do more than "
        "defending yourself.",
}
HOW_THEY_HEAR_YOU = {
    2: "In the other direction, your family is likely to make room for what "
       "you want once you say it clearly.",
    1: "In the other direction, your family tends to meet you with goodwill, "
       "and a good reason may be enough.",
    0: "In the other direction, your family may want to think it over. Facts "
       "about a person help them more than feelings.",
    -1: "In the other direction, your first sentence may meet a \"but\". It "
        "is often a habit of the house more than a real no.",
    -2: "In the other direction, you may need several talks and one calm ally "
        "until your wish is heard as you mean it.",
}
COMPOUND_WORDS = {
    2: "a great friend", 1: "a friend", 0: "neutral", -1: "a rival",
    -2: "a great rival",
}

# By the sign on the 2nd house: what tends to work in a talk with such a
# family.
FAMILY_TALK_HELPS = (
    "Give the first loud reaction an hour, and then repeat your point in one "
    "sentence.",
    "Bring facts about daily life. Work, home and plans calm this family more "
    "than praise does.",
    "Come with one clear question. Otherwise the talk covers everything and "
    "settles nothing.",
    "Start with how you feel, and let them look after you a little.",
    "Let the person you like be introduced with honour, and early.",
    "Answer the practical questions on one page before they are asked.",
    "Speak with each of them alone first. Nobody here likes to disagree in "
    "public.",
    "Tell one trusted person first, and ask them to keep it to themselves.",
    "Speak about values and character before you speak about attraction.",
    "Choose the right time, greet the eldest first, and bring a plan.",
    "Say openly that your way is a little unusual. That may win them over.",
    "Tell the story of how you met. This family decides with the heart.",
)

# By the sign on the 2nd house: what tends to reach such a family when a
# partner is first mentioned (modern reading of the 2nd house, BPHS 11.3).
LISTENS_TO = (
    "a short, clear sentence said with confidence. Long explanations tend to "
    "lose them",
    "steady facts about daily life: work, a home and a plan for the coming "
    "years",
    "a lively talk with room for questions, and a good reason for each answer",
    "how the person treats you, and whether you are happy and looked after",
    "respect: a partner introduced with honour, and the family's name kept in "
    "mind",
    "practical details, answered calmly and in order",
    "fairness and good manners, and a talk without raised voices",
    "trust that is earned slowly, in private, and kept there",
    "values, character and the person's way of life",
    "a clear plan, the right moment and respect for the eldest",
    "honesty about what is new or unusual, said plainly and early",
    "feelings, and the story of how the two of you met",
)

# Who to tell first, by the rule in love.who_first (modern).
WHO_FIRST = {
    "elder": "an elder you respect, such as a grandparent, an uncle or aunt, "
             "or a family friend of the older generation",
    "parent": "the parent or relative who is easiest for you to talk to",
    "ally": "one ally of your own age, such as a sibling, a cousin or a "
            "close family friend",
}
# From this age on, a grandparent is no longer the elder to turn to.
OWN_GENERATION_AGE = 45
WHO_FIRST_LATER = {
    **WHO_FIRST,
    "elder": "somebody whose judgement counts in your family, such as an "
             "older brother or sister, an uncle or aunt, or a family friend "
             "of many years",
}

# How the lord of the 2nd house sees the lord of the lagna (the compound
# friendship of BPHS 3.55-58), read for bringing a partner home (modern).
FAMILY_WELCOME = {
    2: "Your family's planet sees yours as a great friend, so a partner you "
       "bring home tends to be met with goodwill once the first surprise is "
       "over.",
    1: "Your family's planet sees yours as a friend, so a calm, clear word "
       "from you tends to be heard.",
    0: "Your family's planet is neutral towards yours, so facts about the "
       "person may count for more at home than feelings.",
    -1: "Your family's planet sees yours as a rival, so a first \"but\" is "
        "likely. It is often a habit of the house more than a real no.",
    -2: "Your family's planet sees yours as a great rival, so the talk may "
        "need patience, several short visits and one calm ally beside you.",
}

# How to open the first talk at home, by the same friendship (how the 2nd
# lord sees the lagna lord, BPHS 3.55-58). Reading it this way is modern.
OPEN_TALK = {
    2: "you can open with the plain news: that there is someone, and that "
       "you would like them to meet this person.",
    1: "open with the news and one good reason: who the person is, and why "
       "they matter to you.",
    0: "open with facts before feelings: what the person does, where they "
       "live, and how long you have known each other.",
    -1: "ask for a calm hour, not for an answer. Say that nobody has to "
        "decide anything today.",
    -2: "bring one calm ally into the first talk, and ask only to be heard "
        "this time. The answers can come in a second talk.",
}

# By the sign on the 2nd house: what to avoid in that first talk (modern
# reading of the 2nd house, BPHS 11.3). The words go on after "Avoid".
AVOID_AT_HOME = (
    "a long speech. Say it in one sentence and let the first reaction pass",
    "a sudden announcement. Give them time, and bring facts about work and "
    "home",
    "vague answers. Expect many questions, and have a reason for each answer",
    "a cool, matter-of-fact tone. Say how the person cares for you",
    "letting them hear it from someone else first",
    "arriving without answers to practical questions about work, home and "
    "plans",
    "a scene in front of others. Speak calmly, and to each person alone first",
    "letting the news reach them before you tell them yourself",
    "starting with looks or attraction. Begin with values and character",
    "a rushed talk at a busy moment. Choose the time, and greet the eldest "
    "first",
    "hiding what is unusual about the match. Say it plainly and early",
    "a list of facts with no story. Tell them how the two of you met",
)

# The house of the 7th lord, read for marriage itself. Our own modern
# wording of the house meanings (BPHS chapters 11 and 24), one sentence each.
MARRIAGE_BY_HOUSE = {
    1: "Marriage may shape how you see yourself, and a partner may become "
       "part of your daily life from the start.",
    2: "Family may be part of your marriage: shared meals, a shared way of "
       "speaking and a household that both of you build.",
    3: "Talk and shared activity may carry your marriage: messages, short "
       "trips and doing things side by side.",
    4: "Home may be at the heart of your marriage: a settled household, and "
       "perhaps a partner from familiar surroundings.",
    5: "Romance may stay part of your marriage: shared fun and affection, "
       "and often a match that begins as a love story.",
    6: "Daily routines may matter in your marriage: fair shares of the "
       "chores, and perhaps a partner met through work.",
    7: "Marriage stands at the centre here: a partnership of equals that "
       "carries its own weight in your life.",
    8: "Your marriage may grow deep and private: trust that builds slowly, "
       "and a close tie with the other family.",
    9: "Shared values may guide your marriage: a partner with similar "
       "beliefs, perhaps met through study, travel or a teacher.",
    10: "Work and public life may meet your marriage: a partner met through "
        "your profession, or a marriage that many people see.",
    11: "Friendship may carry your marriage: a partner from your wider "
        "circle, and shared wishes that you work towards together.",
    12: "Distance or a quiet private life may be part of your marriage, for "
        "example a partner from another city.",
}

# The lord of the D9 lagna in the houses of D9: what keeps a bond alive. The
# words go on after "so a long bond may live from".
BOND_BY_HOUSE = {
    1: "two people who each keep a clear self. You bring your whole character "
       "into a marriage, with little acting",
    2: "shared meals, shared words and a common way with money. A pet phrase "
       "that only the two of you know can carry a difficult week",
    3: "doing things together: errands, small trips, a skill that both of you "
       "learn. Messages in the middle of the day may matter more than gifts",
    4: "a home that feels right to both. Who cooks, who rests and who holds a "
       "key are small questions with large roots for you",
    5: "play and admiration. A bond stays fresh for you as long as you can "
       "still make each other laugh",
    6: "fair shares of the daily load. A partner who takes over a tiring task "
       "without a word may touch you deeply",
    7: "real companionship. You may be at your best as one of two, with "
       "decisions that are made at the same table",
    8: "trust that goes below the surface. Honest talks about what is hard to "
       "say tend to bring you closer than easy days do",
    9: "shared beliefs and a common direction. A journey, a teacher or a "
       "question about life may bind you more than routine does",
    10: "respect for what each of you does in the world. Pride in the other "
        "person's work can be a form of love for you",
    11: "friendship, and friends around you. A couple that keeps its doors "
        "open may suit you better than a closed pair",
    12: "quiet time away from everybody. A closed door, a late walk or a trip "
        "to a place where nobody knows you may do wonders",
}


# --- How the two ways could mix --------------------------------------------

class Bridge(NamedTuple):
    """One possible link between your own choice and your family."""
    name: str  # for the table
    means: str  # what it may look like if the chart has it
    helps: str  # one small idea


# A love match that the family welcomes: romance reaches the family.
LOVE_TO_FAMILY = (
    Bridge(
        "5th lord linked with the 2nd lord",
        "The person you like and the people you come from are not strangers "
        "to each other for long.",
        "Let a first visit be short and ordinary, with tea and no speeches.",
    ),
    Bridge(
        "5th lord linked with the 9th lord",
        "What your heart picks may agree with the values of your elders more "
        "often than they expect.",
        "Tell an elder what you respect in the person before you tell what "
        "you adore.",
    ),
    Bridge(
        "Venus and Jupiter related",
        "Affection and good counsel pull the same way. Someone respected may "
        "speak up for your choice.",
        "Choose one calm person at home who hears the news first.",
    ),
    Bridge(
        "1st lord linked with the 2nd lord",
        "Your own word carries weight in the family, so a clear wish of yours "
        "is heard.",
        "Say \"I have decided to get to know this person\" instead of asking "
        "what everyone thinks.",
    ),
)

# An introduction that becomes love: the family opens the door, romance enters.
FAMILY_TO_LOVE = (
    Bridge(
        "7th lord linked with the 2nd or 9th lord",
        "An introduction by relatives or elders can reach the right door.",
        "Describe the person you hope for in terms of character, so that the "
        "suggestions fit you.",
    ),
    Bridge(
        "7th lord linked with the 5th lord",
        "Marriage and romance share a thread, so a formal start may turn "
        "playful sooner than you think.",
        "Make the third meeting one that is only fun.",
    ),
    Bridge(
        "Venus tied to the 7th house or its lord",
        "Warmth tends to gather where a promise is possible. Getting to know "
        "somebody with a shared aim can make you fonder, not cooler.",
        "Tell the other person early what you enjoyed about the meeting.",
    ),
    Bridge(
        "Venus and the Moon related",
        "Your mood follows your affection. A person who is good to you in "
        "small things may grow on you week by week.",
        "Give a kind but unspectacular first meeting a second one.",
    ),
)

# How many of its four bridges the first mixed way has.
BRIDGES_TO_FAMILY = {
    0: "Not one of its four bridges is in your chart. People cross without one "
       "too: with time, good manners and a person on the other side who waves.",
    1: "One of its four bridges is in your chart. One is enough to cross, if "
       "you know where it stands.",
    2: "Two of its four bridges are in your chart, which is fair ground for "
       "this way.",
    3: "Three of its four bridges are in your chart, so this mix lies close "
       "to you.",
    4: "All four of its bridges are in your chart. This is as open as this "
       "way can be in our count.",
}
# The same for the second one.
BRIDGES_TO_LOVE = {
    0: "Your chart has none of the four bridges for it. An introduction can "
       "still grow into love. It may simply need more meetings and less "
       "audience.",
    1: "Your chart has one bridge for it. That gives an introduction one good "
       "place to take root.",
    2: "Your chart has two of the four bridges for it, so half of the way is "
       "already laid out.",
    3: "Your chart has three of the four bridges for it. A polite beginning "
       "may well turn into something warm.",
    4: "Your chart has all four bridges for it. Few charts are this friendly "
       "to a love that begins with an introduction.",
}


# --- Fits best with --------------------------------------------------------

class Setting(NamedTuple):
    """A place or an occasion where two people may meet."""
    title: str  # the title of its card
    short: tuple[str, str]  # two short lines for the drawing
    means: str  # what a meeting there may be like
    helps: str  # one idea


# By house: where the lords of the 5th, 7th and 11th house and Venus sit.
SETTINGS = {
    1: Setting(
        "Wherever you are fully yourself", ("Being", "yourself"),
        "Nobody has to arrange this one. People may approach you in the middle "
        "of your normal life, because something in your manner invites them.",
        "Go alone to something that you love. Alone, you are easier to talk "
        "to.",
    ),
    2: Setting(
        "Family tables and family friends", ("Family", "tables"),
        "A meal, a festival or an old friend of the family may put two people "
        "next to each other who then forget the others.",
        "Offer to help the host. Kitchens start better talks than sofas.",
    ),
    3: Setting(
        "Messages, neighbours and short trips", ("Messages,", "short trips"),
        "It may begin with a reply, a shared lift or a train seat, and with "
        "somebody close to your own age.",
        "Keep the first exchange light, and suggest a short meeting within a "
        "week.",
    ),
    4: Setting(
        "Home ground and your home town", ("Home", "ground"),
        "The right person may have been close for years: a street away, a "
        "school apart, or at the same wedding as a guest.",
        "On your next visit home, meet the people you only know from photos.",
    ),
    5: Setting(
        "Classes, stages and hobbies", ("Classes,", "hobbies"),
        "Two people who are busy enjoying something notice each other without "
        "pressure. Study, music, sport or theatre can be that something.",
        "Choose a course that meets every week. The fourth evening does more "
        "than the first.",
    ),
    6: Setting(
        "The workplace and the daily round", ("Daily", "routine"),
        "You may see this person often before you really see them: at the "
        "next desk, at the gym, in the same queue.",
        "Be clear and considerate when you work together. One friendly "
        "question is enough, and a no stays a no.",
    ),
    7: Setting(
        "Introductions with a clear purpose", ("Direct", "introductions"),
        "A meeting in which both know why they are there may suit you well. "
        "It can come from relatives, a matchmaking site or a business contact.",
        "Agree on two meetings before either of you gives an answer.",
    ),
    8: Setting(
        "Small, private circles", ("Private", "circles"),
        "It may start with a confidential talk, a shared task or a chance "
        "meeting that neither of you tells anyone about.",
        "Let the story stay between the two of you until you know what it is.",
    ),
    9: Setting(
        "Journeys, campuses and shared beliefs", ("Journeys,", "study"),
        "Higher study, a pilgrimage, a lecture or a holiday group may bring "
        "someone who thinks about the same large questions.",
        "Travel with a group now and then instead of with the same two "
        "friends.",
    ),
    10: Setting(
        "Professional life", ("Work and", "profession"),
        "People may first respect what you do and then get curious about who "
        "you are. A conference or a joint project can be the start.",
        "Stay for the half hour after the official part is over.",
    ),
    11: Setting(
        "Friends, groups and online circles", ("Friends,", "groups"),
        "A friend of a friend, a group chat or a large celebration may hold "
        "the introduction that no one planned.",
        "Tell your friends what you hope for. They cannot guess it.",
    ),
    12: Setting(
        "Distant places and quiet settings", ("Distant", "places"),
        "Another city, another country, a retreat or a late online talk may "
        "bring you together. Distance can be part of the story from the start.",
        "Plan early how and when you will see each other in daily life.",
    ),
}


class Person(NamedTuple):
    """A kind of person, by the planet that stands for them."""
    title: str
    means: str  # how such a person tends to be
    notice: str  # how you may notice them
    helps: str  # what works well between you


# No looks, no gender and no background: only character.
PERSONS = {
    "Sun": Person(
        "The clear one",
        "Someone with a backbone, who decides, takes responsibility and likes "
        "to be proud of the people around them.",
        "They answer for a mistake before anyone asks.",
        "Praise what is real, and keep some ground of your own.",
    ),
    "Moon": Person(
        "The caring one",
        "Someone who senses moods, remembers birthdays and makes a room "
        "comfortable for others.",
        "They ask whether you got home well, and they mean the question.",
        "Say how you feel in plain words, so that they do not have to guess.",
    ),
    "Mars": Person(
        "The active one",
        "Someone direct and brave, who would rather try a thing than discuss "
        "it, and who can argue without holding a grudge.",
        "They suggest a plan while others still compare calendars.",
        "Do things together, and agree on how you stop a quarrel.",
    ),
    "Mercury": Person(
        "The playful thinker",
        "Someone quick and curious, full of questions, news and wordplay, who "
        "stays young in the mind.",
        "They remember the odd detail you mentioned last time.",
        "Keep talking, also about the dull things. Silence is hard for them.",
    ),
    "Jupiter": Person(
        "The wise friend",
        "Someone with principles and a generous laugh, who sees the good in "
        "people and gives advice a little too readily.",
        "Others turn to them when something has to be judged fairly.",
        "Share a belief or a subject, and allow each other a different view.",
    ),
    "Venus": Person(
        "The warm companion",
        "Someone affectionate and sociable, with taste and tact, who prefers "
        "peace to being right.",
        "They make the people beside them feel like good company.",
        "Make time for beautiful, useless things, and settle quarrels early.",
    ),
    "Saturn": Person(
        "The steady one",
        "Someone serious and patient, perhaps older in manner than in years, "
        "who promises little and keeps it.",
        "They are on time, and they are still there at the clearing up.",
        "Give it time. Warmth comes later here, and then it tends to stay.",
    ),
}

# Rahu or Ketu in the 7th house. They rule no sign, so they get no points here.
NODE_IN_SEVENTH = {
    "Rahu": "Rahu sits in your 7th house. Whatever the kind of person, they "
            "may think or live differently from what your circle expects.",
    "Ketu": "Ketu sits in your 7th house. Whatever the kind of person, they "
            "may be private, and need time alone as others need company.",
}
