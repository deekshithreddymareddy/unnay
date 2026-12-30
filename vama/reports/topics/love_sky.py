"""What a planet's change of house tends to bring for somebody who hopes to
marry, in the words of the month cards.

The shared table (vama/meanings/transits.py, PASSING) speaks about work,
money, love and home alike, and a marriage book keeps only its lines on love
and home (sentence_tags.fits). For every other house a card said only "its
work turns to career and public role". These lines say what that house means
for meeting somebody, and they give Jupiter and Saturn a line for each house.
Two shared lines of Mercury (6th and 12th house) spoke of lists and notes;
they have words of this book too.

They are our own words, after the usual meaning of the house and the nature
of the planet. Jupiter aspects the 5th, 7th and 9th house from its own, and
Saturn the 3rd, 7th and 10th (Brihat Parashara Hora Shastra, chapter 26), so
the lines name the houses from which each of them looks at the 7th. Nothing
here promises a meeting.
"""

SEVENTH = "and it looks at your 7th house of marriage from here"

MARRIAGE_PASSING = {
    "Sun": {
        2: "family talk turns to you, and what you say at home is heard",
        6: "daily duties fill the days, so keep one evening free for people",
        8: "a private month, better for honest talks than for first meetings",
        10: (
            "you are seen more at work and in public, where a good word "
            "about you can travel"
        ),
        12: (
            "a quieter spell, good for rest and for thinking over what "
            "you wish for in a partner"
        ),
    },
    "Mercury": {
        2: "plans and proposals are talked over at home, and clear words help",
        6: (
            "a small misunderstanding can be cleared with a short, "
            "friendly message"
        ),
        8: "what you held back can be asked, kindly and in private",
        10: (
            "news of somebody suitable may reach you through colleagues "
            "or seniors"
        ),
        12: (
            "thoughts turn inward, a good time to write down what you "
            "would like to say"
        ),
    },
    "Venus": {
        6: (
            "small kindnesses in daily life are noticed, also by people "
            "you see every day"
        ),
        8: "closeness grows in private talks more than in company",
        10: "you tend to be seen at your best in public and at functions",
        11: (
            "pleasant gatherings, and friends who may introduce you to "
            "somebody"
        ),
        12: (
            "a wish for quiet affection, and warm thoughts for somebody "
            "far away"
        ),
    },
    "Mars": {
        2: (
            "words at the family table come out sharper, so pause before "
            "a reply"
        ),
        6: (
            "energy goes into duties and deadlines, which can leave "
            "little patience by evening"
        ),
        8: (
            "strong feelings run below the surface, and calm words carry "
            "them best"
        ),
        10: "drive at work is high, so keep part of the week for people",
        12: (
            "effort goes on out of sight, and enough rest keeps your "
            "temper kind"
        ),
    },
    "Jupiter": {
        1: f"more confidence and goodwill around you, {SEVENTH}",
        2: (
            "goodwill in the family, a kind season for talks at home "
            "about marriage"
        ),
        3: (
            "more courage to reach out, also through siblings and "
            f"cousins, {SEVENTH}"
        ),
        4: (
            "warmth at home, and a good season for somebody to meet your "
            "family"
        ),
        5: (
            "its blessing falls on liking and romance, where a friendship"
            " can deepen"
        ),
        6: (
            "help tends to come through daily duties and through serving "
            "others"
        ),
        7: (
            "it passes through your house of marriage itself, where "
            "tradition likes to see it most"
        ),
        8: (
            "depth and trust come first, and honest talks count for more "
            "than many meetings"
        ),
        9: "elders, teachers and good fortune tend to stand behind your plans",
        10: (
            "respect in public life grows, which widens the circle of "
            "people who think of you"
        ),
        11: f"friends and long-held wishes gain, {SEVENTH}",
        12: (
            "a more inward season, with interest in distant places and "
            "the people there"
        ),
    },
    "Saturn": {
        1: f"a serious season in which you take stock of yourself, {SEVENTH}",
        2: "family matters and promises ask for patience and plain words",
        3: (
            "steady effort counts, and reaching out works best in small "
            "regular steps"
        ),
        4: (
            "duties at home grow, and so may the wish for a settled home "
            "of your own"
        ),
        5: f"feelings are tested for staying power, {SEVENTH}",
        6: (
            "long, steady work on daily habits, which clears the ground "
            "for other plans"
        ),
        7: (
            "it passes through your house of marriage itself, where "
            "promises are made slowly and meant to last"
        ),
        8: (
            "a slow, private season that asks for patience with change "
            "and with other people's families"
        ),
        9: (
            "plans are measured against real life, and the advice of "
            "elders weighs more"
        ),
        10: f"duties in public life grow, {SEVENTH}",
        11: "fewer but truer friends, and wishes that ripen slowly and last",
        12: (
            "a time to finish, to rest and to let old ties go before "
            "something new"
        ),
    },
}
