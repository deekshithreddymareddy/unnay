"""Couple harmony: the word tables that only this report uses.

The calculation is in harmony.py. These tables only hold words.

The nature of the signs, element and pace, is from Brihat Parashara Hora
Shastra chapter 4: fire, earth, air and water, and movable, fixed and dual
signs. Reading them as styles of love, talk and temper in a couple is a modern
way of using them, and the report says so.

Every text here speaks about "you", "your partner" or "the two of you" and
never assumes a gender. Phrases without a subject go on after a short start
that the report writes, such as "your partner's love tends to show".
"""

from typing import NamedTuple

ELEMENTS = ("fire", "earth", "air", "water")
PACES = ("movable", "fixed", "dual")

# Two elements that sit well together, and two that pull apart.
EASY_ELEMENTS = (("air", "fire"), ("earth", "water"))
FAR_ELEMENTS = (("fire", "water"), ("air", "earth"))


def element_of(sign: int) -> str:
    """Takes a sign, 0 = Aries. Gives its element (BPHS chapter 4)."""
    return ELEMENTS[sign % 4]


def pace_of(sign: int) -> str:
    """Takes a sign, 0 = Aries. Gives "movable", "fixed" or "dual"."""
    return PACES[sign % 3]


def element_pair(first: str, second: str) -> str:
    """Takes two elements. Gives "same", "easy", "far" or "mixed"."""
    if first == second:
        return "same"
    pair = tuple(sorted((first, second)))
    if pair in EASY_ELEMENTS:
        return "easy"
    if pair in FAR_ELEMENTS:
        return "far"
    return "mixed"


# --- How love shows ----------------------------------------------------------

# Venus by sign. Goes on after "love tends to show".
VENUS_LOVE = (
    "quickly and openly: a sudden plan for the evening, a bold compliment, "
    "help that arrives before anyone asked for it",
    "through comfort and steadiness: good food, a tidy room, and the same "
    "small kindness kept up for years",
    "in words and messages: jokes, long chats and a link sent with the note "
    "'this made me think of you'",
    "through care at home: a meal kept warm, a worry remembered, a quiet "
    "question about how the day went",
    "warmly and generously: praise in front of others, thoughtful gifts and "
    "a wish to make the other person feel special",
    "in practical help: a problem fixed, a reminder given, a list made so "
    "that the other has less to carry",
    "through grace and fairness: a pleasant setting, polite words and an "
    "effort to keep both sides content",
    "deeply and privately: few words, strong attachment, and a long memory "
    "for what matters to the other person",
    "through shared plans and laughter: trips, big ideas, honest talk and "
    "room to breathe",
    "through duty kept: plans for the future, bills handled on time and "
    "promises that hold over the years",
    "as friendship first: freedom, interesting talk and help given without "
    "any fuss",
    "softly and with imagination: music, small surprises and forgiveness "
    "that comes quickly",
)

# What Venus's dignity adds, as a full sentence about "this Venus".
VENUS_DIGNITY = {
    "exalted": "This Venus stands in its sign of exaltation, so affection "
               "tends to flow without much effort and is easy to notice.",
    "moolatrikona": "This Venus stands in a sign of its own, so affection "
                    "tends to be steady and easy to read.",
    "own": "This Venus stands in a sign of its own, so affection tends to be "
           "steady and easy to read.",
    "friend": "This Venus stands on friendly ground, so warmth usually finds "
              "its way out without much trouble.",
    "neutral": "This Venus stands in a neutral sign, so how warmly it shows "
               "depends a good deal on the mood of the day.",
    "enemy": "This Venus stands in a sign where it has to adapt, so affection "
             "may be felt more than it is shown, and may need to be asked "
             "for.",
    "debilitated": "This Venus stands in its most modest sign, so love tends "
                   "to show through service more than through sweet words, "
                   "and praise may feel awkward to give or receive.",
}

# The sign on the 5th house. Goes on after "the light side of love comes out
# through".
FIFTH_PLAY = (
    "games, sport and anything with a little friendly competition",
    "good food, music and slow evenings at home",
    "word games, films with a lot to discuss, and short trips",
    "family meals, old photographs and cooking side by side",
    "celebrations, dressing up and a small stage of some kind",
    "useful hobbies, puzzles and learning a craft together",
    "art, design, music and pleasant company",
    "mysteries, deep talks and private time away from everyone",
    "travel, outdoor plans and big questions over tea",
    "projects with a goal, old places and patient hobbies",
    "friends, new ideas, groups and clever gadgets",
    "music, water, films and daydreams",
)

# The Moon's element: what helps the heart settle. Goes on after "settles
# with".
MOON_SETTLES = {
    "fire": "action: a walk, a plan, a problem solved quickly and then left "
            "behind",
    "earth": "routine and practical comfort: a meal, a tidy room and a clear "
             "next step",
    "air": "talk and space: thinking aloud, and time to see the matter from "
           "outside",
    "water": "quiet closeness and time, without being pushed to explain "
             "everything at once",
}

# The Moon's element: how an upset mood tends to look from outside. Goes on
# after "when upset, the mood".
MOON_UPSET = {
    "fire": "flares up quickly and cools down just as quickly",
    "earth": "goes quiet and firm, and holds on to its point for a while",
    "air": "turns cool and looks for arguments rather than words for "
           "feelings",
    "water": "withdraws, and the hurt may outlast the quarrel",
}

# Two Venus signs by their elements: "same", "easy", "far" or "mixed".
VENUS_PAIRS = {
    "same": "Both Venus signs share one element, so each of you tends to "
            "recognise the other's way of showing love at once.",
    "easy": "The elements of your two Venus signs sit well together. The ways "
            "differ, yet each tends to enjoy what the other gives.",
    "far": "The elements of your two Venus signs pull apart. Each of you may "
           "give love in a form the other overlooks, so naming it helps.",
    "mixed": "The elements of your two Venus signs are neither close nor far. "
             "Some gestures land at once, others need a word of explanation.",
}

# Two Moon signs by their elements.
MOON_PAIRS = {
    "same": "Your Moons share one element, so what settles one of you tends "
            "to settle the other.",
    "easy": "Your Moons stand in elements that support each other, so comfort "
            "given in one style is usually welcome in the other.",
    "far": "Your Moons stand in elements that pull apart, so comfort may need "
           "to be asked for in words.",
    "mixed": "Your Moons stand in elements that are neither close nor far, so "
             "comfort works best when each of you says what helps.",
}

# The two 7th lords by natural friendship, as "same", "good", "neutral",
# "mixed" or "opposed".
SEVENTH_PAIRS = {
    "same": "One planet rules both 7th houses, so your pictures of a good "
            "partner tend to have the same colours.",
    "good": "The two 7th lords get along, so your ideas of a good partner "
            "tend to fit together without much bargaining.",
    "neutral": "The two 7th lords are neutral to each other, so each of you "
               "brings a picture of a partner that is your own, and they "
               "neither clash nor merge by themselves.",
    "mixed": "One 7th lord is friendly to the other, the other is not, so one "
             "of you may adjust to the other's picture more than the other "
             "way round.",
    "opposed": "The two 7th lords stand apart, so your ideas of what a "
               "partner does may differ. Spoken expectations help more here "
               "than guessed ones.",
}

# --- How talk shows ----------------------------------------------------------

# Mercury by sign. Goes on after "words tend to come".
MERCURY_TALK = (
    "fast and direct, often before the thought is finished",
    "slowly and firmly; once said, they are hard to take back",
    "easily and in many directions, with questions and jokes",
    "with feeling, so the tone matters as much as the words",
    "warmly and with conviction, sometimes as a small speech",
    "precisely, with details and the odd correction",
    "politely and with balance, while hard things may stay unsaid",
    "carefully and to the point, with little wasted and little forgotten",
    "frankly and broadly, with the big picture before the detail",
    "dryly and practically, with a plan at the end",
    "coolly and logically, sometimes from an unusual angle",
    "softly and indirectly, through hints and pictures",
)

# Two Mercuries by their elements: a way to talk when it is tense.
TALK_PAIRS = {
    ("fire", "fire"): "Two quick speakers can talk over each other. Agree "
                      "on a pause word that either of you may say, and then "
                      "both stop for ten minutes.",
    ("earth", "fire"): "One of you wants to settle it now, the other wants to "
                       "think first. Fix a time later the same day, and keep "
                       "it.",
    ("air", "fire"): "Talk while walking. Moving keeps the heat down and "
                     "leaves room for new ideas.",
    ("fire", "water"): "The quicker one says less, and the quieter one is "
                       "asked once and then given time. Write down the one "
                       "sentence that matters most.",
    ("earth", "earth"): "Put the facts on the table: the bill, the calendar, "
                        "the list. Two practical minds settle faster with "
                        "paper in front of them.",
    ("air", "earth"): "Turn the ideas into one plan. The airy side lists the "
                      "options, the earthy side picks one, and both agree "
                      "on it.",
    ("earth", "water"): "Begin with care and then come to the practical part: "
                        "a cup of tea first, the plan second.",
    ("air", "air"): "Two talkers can talk past each other. Take turns of two "
                    "minutes, and repeat back what you heard before "
                    "answering.",
    ("air", "water"): "Logic meets feeling. Say what you feel before you say "
                      "why, and the other side tends to listen more "
                      "closely.",
    ("water", "water"): "Two sensitive hearts may both wait for the other to "
                        "begin. Agree that whoever notices the tension first "
                        "speaks first.",
}

# The temper of the Moon's star (gana, Muhurta Chintamani 6.29), in neutral
# words. Goes on after "tends to be".
GANA_TEMPER = {
    "Deva": "gentle in temper: hurt shows as silence or a sigh more often "
            "than as a raised voice",
    "Manushya": "practical in temper: being upset comes out as a complaint, "
                "followed by a wish to settle things",
    "Rakshasa": "strong-willed in temper: feelings come out plainly and with "
                "force, and then they pass",
}

# When the star and the sign of the Moon describe an upset mood differently,
# this says how the two go together. (gana, element of the Moon sign)
TEMPER_MEETS = {
    ("Deva", "fire"): "The star and the sign differ here, so the spark may "
                      "be quick inside while little of it is heard.",
    ("Manushya", "water"): "The star and the sign differ here: a complaint "
                           "may come first, and the silence after it.",
    ("Rakshasa", "earth"): "The star and the sign differ here: the words may "
                           "pass quickly, while the point behind them stays.",
    ("Rakshasa", "water"): "The star and the sign differ here: the words may "
                           "pass quickly, while the hurt behind them stays "
                           "longer.",
}

# Two tempers side by side, in the order Deva, Manushya, Rakshasa.
GANA_PAIRS = {
    ("Deva", "Deva"): "Both of you tend to avoid open quarrels. The risk is "
                      "not noise but silence: things that are never said.",
    ("Deva", "Manushya"): "One of you prefers to let things pass, the other "
                          "likes to talk them through and close them. "
                          "Usually this works, as long as the quieter side is "
                          "not rushed.",
    ("Deva", "Rakshasa"): "One of you is gentle and the other strong-willed. "
                          "Plain words that the one means as honesty may land "
                          "as harshness on the other.",
    ("Manushya", "Manushya"): "Both of you tend to be practical about "
                              "quarrels: say it, sort it, let it go. The risk "
                              "is a habit of small complaints.",
    ("Manushya", "Rakshasa"): "One of you wants to settle things, the other "
                              "wants to win the point first. Most quarrels "
                              "end well if the point is granted early.",
    ("Rakshasa", "Rakshasa"): "Both of you are strong-willed. Quarrels may be "
                              "loud and short. Neither likes to step back "
                              "first, so taking turns at it helps.",
}

# How the lords of the two Moon signs see each other (Graha Maitri, Muhurta
# Chintamani 6.27-28). The keys are the points of vama/matching.py.
MINDS = {
    5: "see each other as friends, so your ways of judging a matter tend to "
       "meet easily",
    4: "are friendly on one side and neutral on the other, so you usually "
       "come to the same view, one of you a little later",
    3: "are neutral to each other, so you tend to reach the same view by "
       "different roads",
    1: "are friendly on one side and opposed on the other, so one of you may "
       "give in more often than the other",
    0.5: "are neutral on one side and opposed on the other, so small "
         "decisions may take more talking than you expect",
    0: "see each other as opponents, so you may weigh the same facts quite "
       "differently",
}

# --- The friction points and the points of agreement -------------------------


class Point(NamedTuple):
    """One possible point of friction or of agreement."""
    short: str  # at most 17 letters, for the drawings
    title: str  # the heading
    source: str  # the rule behind it, or "modern method"
    daily: str  # how it tends to show in daily life
    talk: str  # a way to talk it through, or to use it


# "Moons well placed" when only one of the two Moons stands in a strong house
# of the other chart: the short name, the heading, and how it tends to show.
# {whose} is "Your partner's" or "Your", {other} is "your" or "your
# partner's".
ONE_MOON_SHORT = "One Moon well placed"
ONE_MOON_TITLE = "One Moon in a good house of the other"
ONE_MOON_DAILY = (
    "{whose} Moon falls in a house of {other} chart that tradition counts "
    "among the strong ones. Ease in each other's company tends to begin on "
    "that side."
)


FRICTION = {
    "temper": Point(
        "Two tempers", "Two different tempers",
        "Gana of the Moon stars, Muhurta Chintamani 6.29-30; points of "
        "Daivajna Manohara",
        "When something goes wrong at home, the two of you may not react at "
        "the same speed or volume. One may want to clear the air at once, the "
        "other may need the air to clear first. Each style can look like a "
        "lack of care to the other, when it is only another way of being "
        "upset.",
        "On a calm day, tell each other how you get upset, as in 'When I go "
        "quiet, I need an hour.' Then each knows what the other's silence or "
        "noise means.",
    ),
    "minds": Point(
        "Ways of weighing", "Two ways of weighing things",
        "Graha Maitri, the lords of the Moon signs, Muhurta Chintamani "
        "6.27-28",
        "This tends to show in small decisions: what counts as a good reason, "
        "how much detail is enough, whose worry is dealt with first. Neither "
        "way is wrong, yet each can feel slow or careless to the other.",
        "Before a joint decision, let each of you say in one sentence what "
        "matters most to you. Decide only after both sentences have been "
        "heard.",
    ),
    "distance": Point(
        "Moon distance", "The distance between your Moons",
        "Bhakoot, the count from Moon sign to Moon sign, Muhurta Chintamani "
        "6.31",
        "",  # depends on the distance, see DISTANCE_DAILY
        "",
    ),
    "pace": Point(
        "Speed of change", "Two speeds of change",
        "Movable, fixed and dual signs, Brihat Parashara Hora Shastra chapter "
        "4; the reading for a couple is a modern method",
        "One of you tends to want change soon, the other tends to keep what "
        "works. A move, a new routine or a new plan may excite one of you and "
        "tire the other.",
        "Give every big change a trial period with an end date. The one who "
        "wants it gets to try it, and the one who is unsure knows it can be "
        "undone.",
    ),
    "elements": Point(
        "Needs when upset", "Different needs when upset",
        "The elements of the Moon signs, Brihat Parashara Hora Shastra "
        "chapter 4; the reading for a couple is a modern method",
        "What calms one of you may unsettle the other. One wants to talk or "
        "act, the other wants quiet or a practical fix. In the middle of a "
        "quarrel each of you may offer exactly what the other does not need.",
        "Ask, do not guess: 'Do you want me to listen, help or give you "
        "time?' The question itself often lowers the heat.",
    ),
    "mars-home": Point(
        "Mars near home", "Mars close to home",
        "Mars in the 1st, 4th or 7th house, as read in Phaladeepika chapter 8",
        "Mars in the houses of the self, the home or the partner brings "
        "energy and directness into daily life. It is a help when there is a "
        "job to do, and it can turn a small remark into a debate.",
        "Give the energy a job: a shared task with a clear end, so that it "
        "goes into the work and not into the argument.",
    ),
    "mars-moon": Point(
        "Mars on a Moon", "One Mars on the other's Moon",
        "Mars of one chart on the Moon of the other; a modern method",
        "What the Mars side says as a plain fact, the Moon side may feel as a "
        "push. The Mars side, in turn, may not notice the sting until much "
        "later.",
        "The Mars side can soften the first words of a sentence. The Moon "
        "side can say 'that stung' early, before it grows.",
    ),
    "saturn-moon": Point(
        "Saturn on a Moon", "One Saturn on the other's Moon",
        "Saturn of one chart on the Moon of the other; a modern method",
        "The Saturn side may be cautious and dry where the Moon side hopes "
        "for warmth. Advice meant as care may sound like criticism, and the "
        "Moon side may feel judged.",
        "The Saturn side can add one warm sentence before any correction. The "
        "Moon side can ask: 'Is this advice or a complaint?'",
    ),
    "sevenths": Point(
        "Two 7th lords", "Two 7th lords that pull apart",
        "The lords of both 7th houses compared by natural friendship; a "
        "modern method",
        "What each of you expects from a partner was shaped differently. One "
        "may look for a team-mate, the other for shelter, and both feel they "
        "are giving more than they get.",
        "Write down three things each of you expects from a partner, and "
        "read the lists side by side. Usually only one point really differs.",
    ),
    "speech": Point(
        "Sharp words", "Sharp words at the table",
        "Sun, Mars, Saturn, Rahu or Ketu in the 2nd house of speech, as read "
        "in Phaladeepika chapter 8",
        "The 2nd house is the voice used at home. Firm planets there tend to "
        "make words blunt, above all about money and family, even when the "
        "meaning is kind.",
        "Agree that money and family matters are not discussed while eating. "
        "Set a short, fixed time for them instead.",
    ),
    "home": Point(
        "Restless home", "A restless home",
        "Sun, Saturn, Rahu or Ketu in the 4th house of home, as read in "
        "Phaladeepika chapter 8",
        "The 4th house is the feeling of being at rest at home. Firm planets "
        "there can make one of you restless indoors, or quick to find fault "
        "with the home itself.",
        "Give each of you one corner or one hour at home that belongs to "
        "them alone. Rest comes more easily when it is not shared every "
        "minute.",
    ),
    "mercury": Point(
        "Ways of talking", "Two ways of talking",
        "The elements of the Mercury signs, Brihat Parashara Hora Shastra "
        "chapter 4; the reading for a couple is a modern method",
        "Your Mercuries speak different languages. One may be quick and "
        "blunt, the other careful or indirect. A sentence that is clear to "
        "one may sound rude or vague to the other.",
        "When it matters, repeat what you heard in your own words before you "
        "answer. It is slow, and it saves time.",
    ),
    "steps": Point(
        "Out of step now", "Out of step at the moment",
        "The two running antardasha lords compared by natural friendship; a "
        "modern method",
        "The periods that run now in your two charts pull in different "
        "directions. One of you may be busy with one side of life while the "
        "other needs attention for another.",
        "Name the season you are in: 'This is a busy time for me.' Then the "
        "other does not have to guess why you seem far away.",
    ),
    "venus": Point(
        "Ways of loving", "Love shown in different ways",
        "The elements of the Venus signs, Brihat Parashara Hora Shastra "
        "chapter 4; the reading for a couple is a modern method",
        "Each of you may show love in a way the other does not count as "
        "love. One gives words or presents, the other gives help or time, "
        "and both wait for the kind they would give.",
        "Each of you names the three small things that make you feel cared "
        "for. Keep the list where both can see it.",
    ),
}

# The distance between the Moon signs, for the friction point "distance".
# Keyed by the smaller of the two counts.
# Plain words for the distance, not the counts of the old tables ("two and
# twelve"): signs next to each other, signs of one element (five and nine),
# and signs six and eight apart.
DISTANCE_TITLES = {
    2: "Different rhythms at home, with Moons in neighbouring signs",
    5: "Different ideas of what comes first, with Moons of one element",
    6: "Friction in daily matters, with Moons six and eight signs apart",
}
DISTANCE_DAILY = {
    2: "Moons in neighbouring signs tend to see the same day in different "
       "ways: one thinks of saving, the other of spending; one of the "
       "family, the other of freedom. It shows in money talk and in plans "
       "for visits.",
    5: "Moons in signs of one element often share ideals and still differ "
       "on what comes first: duty or freedom, family or friends, now or "
       "later. It shows when time and money have to be shared out.",
    6: "Moons six and eight signs apart tend to rub in daily matters: "
       "timing, order, small habits. Each may feel the other picks on "
       "details, while the other feels nothing is ever settled.",
}
DISTANCE_TALK = {
    2: "Keep one shared list of money plans and one of family plans, and "
       "look at both once a month together.",
    5: "When you disagree, ask which value is behind the wish. Two values "
       "can often both be served, two wishes rarely.",
    6: "Pick one daily habit at a time to agree on, and let the others "
       "be. Fewer rules, kept well, tend to keep the peace.",
}

AGREEMENT = {
    "temper": Point(
        "Same temper", "A temper you share",
        "Gana of the Moon stars, Muhurta Chintamani 6.29-30",
        "You tend to get upset in a similar way and to calm down at a "
        "similar speed. That makes it easier to read each other on a bad "
        "day.",
        "Use it on purpose: when one of you notices the other getting upset, "
        "do for them what calms you.",
    ),
    "minds": Point(
        "Friendly minds", "Minds that meet",
        "Graha Maitri, the lords of the Moon signs, Muhurta Chintamani "
        "6.27-28",
        "In daily life, minds that meet tend to show as a similar sense of "
        "what is reasonable.",
        "Let the easy agreements be fast. Save your long talks for the few "
        "questions where you really differ.",
    ),
    "distance": Point(
        "Good distance", "A kind distance between your Moons",
        "Bhakoot, Muhurta Chintamani 6.31",
        "Your Moon signs stand in one of the counts that the old texts call "
        "good. Shared plans for the home tend to grow without much pushing.",
        "Make one plan for the home each year that has both your names on "
        "it.",
    ),
    "elements": Point(
        "Moons in tune", "Moons in tune",
        "The elements of the Moon signs, Brihat Parashara Hora Shastra "
        "chapter 4; the reading for a couple is a modern method",
        "What calms one of you tends to calm the other as well. A quiet "
        "evening, a walk or a talk may work for both at once.",
        "Find the one thing that settles both of you, and keep it as a "
        "habit for difficult weeks.",
    ),
    "jupiter-moon": Point(
        "Jupiter on a Moon", "One Jupiter on the other's Moon",
        "Jupiter of one chart on the Moon of the other; a modern method",
        "The Jupiter side tends to calm and encourage the Moon side. Advice "
        "from this side is usually taken well.",
        "The Moon side can ask for a view on worries more often; the Jupiter "
        "side can listen before advising.",
    ),
    "venus-moon": Point(
        "Venus on a Moon", "One Venus on the other's Moon",
        "Venus of one chart on the Moon of the other; a modern method",
        "The Venus side tends to bring ease and pleasure into the Moon "
        "side's days. Small gestures from this side are felt strongly.",
        "Small and regular works best here: a flower, a song, a favourite "
        "snack. Big gestures are not needed.",
    ),
    "sevenths": Point(
        "7th lords agree", "Two 7th lords that get along",
        "The lords of both 7th houses compared by natural friendship; a "
        "modern method",
        "What each of you expects from a partner was shaped in similar "
        "ways. Roles at home may fall into place without long debates.",
        "Say aloud what works. Couples who name what is going well tend to "
        "keep it.",
    ),
    "venus": Point(
        "Love in tune", "Love shown in a similar way",
        "The elements of the Venus signs, Brihat Parashara Hora Shastra "
        "chapter 4; the reading for a couple is a modern method",
        "You tend to show love in ways the other easily recognises. Little "
        "is lost in translation.",
        "Keep the small habits of affection you already have. They carry more "
        "than they seem to.",
    ),
    "mercury": Point(
        "Talk in tune", "Talk in a similar key",
        "The elements of the Mercury signs, Brihat Parashara Hora Shastra "
        "chapter 4; the reading for a couple is a modern method",
        "Your ways of speaking are close. Jokes, hints and plain words tend "
        "to be understood as they were meant.",
        "Use this ease for the hard subjects too, not only for the pleasant "
        "ones.",
    ),
    "moons-placed": Point(
        "Moons well placed", "Each Moon in a good house of the other",
        "The Moon of one chart counted from the lagna of the other; a modern "
        "method",
        "Each Moon falls in a house of the other chart that tradition counts "
        "among the strong ones. You tend to feel at ease in each other's "
        "company.",
        "Plan time that is only for the two of you. It tends to recharge "
        "both of you.",
    ),
    "steps": Point(
        "In step now", "In step at the moment",
        "The two running antardasha lords compared by natural friendship; a "
        "modern method",
        "The periods that run now in your two charts point the same way. "
        "Shared plans may move more easily at present.",
        "Start a joint plan while the two periods agree, and fix its first "
        "step with a date.",
    ),
}

# --- Fits: things to do, tasks at home, ways to make peace -------------------

# By planet: things to do together. A planet speaks for both charts when it
# rules or sits in the 5th house, or rules the sign of the Moon or of Venus.
ACTIVITIES = {
    "Sun": "a day out with a clear plan, a morning walk, visiting a place "
           "with a proud history",
    "Moon": "cooking together, family visits, an evening near water",
    "Mars": "sport, a long hike, a building or repair project",
    "Mercury": "games, puzzles, a short course, reading the same book",
    "Jupiter": "learning something new together, travel to places of "
               "meaning, helping others",
    "Venus": "music, art, dressing up for an evening, decorating a room",
    "Saturn": "a garden, a slow craft, an early walk kept as a routine",
}

# By planet: the work at home that its stronger side may lead.
HOME_TASKS = {
    "Sun": "decisions that need one person in charge: papers and plans",
    "Moon": "cooking, caring for relatives and the mood of the home",
    "Mars": "repairs, heavy work and anything that needs quick action",
    "Mercury": "bills, bookings, messages and shopping lists",
    "Jupiter": "big plans, guests and contact with elders",
    "Venus": "hosting, gifts, decor and the look of the home",
    "Saturn": "routines, cleaning plans and keeping old things in order",
}

# By the element of a Moon: a way of making peace that suits it.
PEACE = {
    "fire": "Move first, talk later: a walk or a short drive, and then a "
            "fresh start without a long review of who said what.",
    "earth": "Make peace with something practical: a shared meal, a small "
             "favour, or fixing something together.",
    "air": "Make peace in words: a talk with turns, a written note, or a "
           "message that says it plainly.",
    "water": "Make peace in quiet: time side by side, and an apology that "
             "names the hurt and not only the facts.",
}

# What a dasha period tends to bring into a couple's days, for the part about
# the two clocks. One sentence each, about "a period of" the planet.
CLOCK_TEXTS = {
    "Sun": "questions of pride and of who decides, and a wish to be seen and "
           "thanked",
    "Moon": "moods, the home and the family, with feelings close to the "
            "surface",
    "Mars": "energy, plans and quick words, with more heat in both work and "
            "talk",
    "Mercury": "talk, messages, learning and plans, with more to do than to "
               "feel",
    "Jupiter": "patience, advice and a wider view, with older people closer "
               "to the home",
    "Venus": "affection, comfort and pleasure, and a wish for a pleasant "
             "home",
    "Saturn": "duty, routine and work, with less time and a slower, steadier "
              "pace",
    "Rahu": "restlessness and new wishes, with a pull towards something "
            "different",
    "Ketu": "inner sorting and some distance, with less interest in outer "
            "plans",
}

# --- Safety ----------------------------------------------------------------

# Said once in every report. Fear, threats and control are not a matter of
# astrology, and no planet explains or excuses them.
SAFETY = (
    "If you feel afraid of a partner, or are threatened or controlled, that "
    "is not a question for astrology, and no planet explains it. People you "
    "trust, or a local helpline, can help."
)
