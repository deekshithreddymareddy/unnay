"""What planets add to each other, and to a house, when they meet.

Two planets are linked when they share a sign or when one aspects the other
(Phaladeepika 15.30 names both among the five links between planets). What
such a link tends to mean is told here in our own calm words, from the usual
nature of the planets. The texts name no job, no money, no romance and no
family, so they fit every book (tests/test_company.py checks this).

PAIRS           two planets in one sign, in full sentences
ON_PLANET       how a planet colours another one that it aspects; goes on
                after "Saturn aspects it from your 4th house"
ON_HOUSE        the same for a house
RETROGRADE      a planet that moved backwards at birth
COMBUST         a planet that stood close to the Sun
LORD_STRENGTH   how the strength of its lord shows in a house
"""


def pair(first: str, second: str) -> frozenset:
    """Takes two planets. Gives their key in PAIRS."""
    return frozenset({first, second})


PAIRS = {
    pair("Sun", "Moon"):
        "Will and mood pull in one direction here, so you may be hard to "
        "distract once you care about something. A second opinion helps, "
        "because both voices in you say the same thing.",
    pair("Sun", "Mars"):
        "Will and drive stand side by side: you tend to decide fast and act "
        "at once. Counting to ten before a sharp reply saves this pair a lot "
        "of repair.",
    pair("Sun", "Mercury"):
        "Thinking and self-expression walk close together in this pair, "
        "which often gives a clear, quick way of explaining things. It is one "
        "of the most common pairs, because Mercury never moves far from the "
        "Sun.",
    pair("Sun", "Jupiter"):
        "Confidence meets judgement. People may ask for your view early in "
        "life, and you tend to do best when you teach what you know instead "
        "of defending it.",
    pair("Sun", "Venus"):
        "Self-respect meets charm. You may care how things look and how they "
        "are said, and praise for good taste can please you more than praise "
        "for effort.",
    pair("Sun", "Saturn"):
        "The wish to shine meets the wish to do it properly. Recognition may "
        "come later than you hope and then stay, because it rests on what you "
        "have really done.",
    pair("Sun", "Rahu"):
        "Ambition gets a louder voice here. You may feel drawn to stages that "
        "nobody around you has tried, and a plain look at the facts keeps the "
        "picture honest.",
    pair("Sun", "Ketu"):
        "This pair cares little for applause. You may do fine things and then "
        "step aside, so letting one or two people know what you did tends to "
        "help.",
    pair("Moon", "Mars"):
        "Feeling turns into action quickly. You may answer a problem by "
        "getting up and doing something, which is a gift on most days and "
        "calls for a pause on the others.",
    pair("Moon", "Mercury"):
        "Heart and mind talk to each other all day. You may find words for "
        "moods that others only sense, and writing a worry down often makes "
        "it half as large.",
    pair("Moon", "Jupiter"):
        "Warmth meets trust in life. This pair tends to lift the mood of a "
        "room, and kindness that you gave years ago may come back from "
        "unexpected sides.",
    pair("Moon", "Venus"):
        "Comfort, beauty and a friendly tone matter a good deal to this pair. "
        "You may settle a quarrel with a good meal, and harsh surroundings "
        "tire you sooner than hard tasks.",
    pair("Moon", "Saturn"):
        "Feelings are taken seriously here and shown carefully. You may seem "
        "calmer than you are, and one person who knows the difference is "
        "worth a great deal.",
    pair("Moon", "Rahu"):
        "Moods can grow large quickly and pass just as quickly. Curiosity is "
        "the strong side of this pair; regular meals and regular sleep give "
        "it a floor.",
    pair("Moon", "Ketu"):
        "You may sense things before you can explain them, and want time "
        "alone without a reason. Quiet hours tend to give this pair its best "
        "ideas.",
    pair("Mars", "Mercury"):
        "Quick hands meet a quick mind. Debate, repair and anything technical "
        "may come easily, and the first draft of a reply is better kept for "
        "an hour.",
    pair("Mars", "Jupiter"):
        "Drive gets a direction. You tend to push hardest for something you "
        "believe in, and a clear aim turns restless energy into steady steps.",
    pair("Mars", "Venus"):
        "Wanting and enjoying stand close together. There may be warmth, "
        "style and impatience in the same hour, and creative tasks give this "
        "pair a good outlet.",
    pair("Mars", "Saturn"):
        "One foot is on the pedal and one on the brake. This may feel slow "
        "from inside, yet it often builds the stamina to finish what others "
        "leave half done.",
    pair("Mars", "Rahu"):
        "Courage gets an unusual turn. You may go first where no path is "
        "marked, and it helps to check the rules once before the start.",
    pair("Mars", "Ketu"):
        "Energy comes in short, exact bursts. You may solve in an afternoon "
        "what waited for months, and then want to be left in peace.",
    pair("Mercury", "Jupiter"):
        "Details meet the wide view. Learning, explaining and giving advice "
        "tend to suit this pair, as long as one of the many ideas gets "
        "finished.",
    pair("Mercury", "Venus"):
        "Words come with a pleasant tone. You may write, speak or design in a "
        "way that people like at once, and a joke at the right moment opens "
        "many doors.",
    pair("Mercury", "Saturn"):
        "Thought is slow, exact and hard to shake. You may prefer to say "
        "nothing until you are certain, and what you put on paper tends to "
        "hold.",
    pair("Mercury", "Rahu"):
        "The mind likes what is new, foreign or clever. Languages, screens "
        "and odd questions may hold you for hours; reading the small print "
        "twice suits this pair.",
    pair("Mercury", "Ketu"):
        "You may understand something in one step and then find it hard to "
        "explain how. Short notes for others make this gift useful.",
    pair("Jupiter", "Venus"):
        "Two generous planets share one place. Good taste, good manners and "
        "good advice may come together, and the word enough is worth "
        "practising.",
    pair("Jupiter", "Saturn"):
        "Hope and realism share one table. You tend to grow in long, solid "
        "steps, and plans made with this pair often still stand years later.",
    pair("Jupiter", "Rahu"):
        "Belief meets the wish to test it. You may question what teachers "
        "say and find your own way to the same place, or to a better one.",
    pair("Jupiter", "Ketu"):
        "Meaning matters more than display. Study, silence or service may "
        "give you a calm that others look for in busier places.",
    pair("Venus", "Saturn"):
        "Warmth is shown through reliability more than through big words. "
        "Taste tends to be simple and lasting, and trust grows slowly and "
        "well.",
    pair("Venus", "Rahu"):
        "You may be drawn to what is different: another culture, a new style, "
        "an unusual person. Taking time to look twice keeps the pleasure "
        "real.",
    pair("Venus", "Ketu"):
        "Fine taste meets a wish for little. You may enjoy something deeply "
        "and still be able to let it go, which others can read as distance.",
    pair("Saturn", "Rahu"):
        "Patience and restlessness share one place. Large, unusual aims may "
        "become real when they are cut into dull little steps.",
    pair("Saturn", "Ketu"):
        "This pair likes few things, done carefully. You may carry more than "
        "you say, and sharing one task early tends to lighten the rest.",
}

# Three ways to say it, used in turn, so that no line of a report repeats.
ON_PLANET = {
    "Sun": (
        "which brings it into the open",
        "which gives it more confidence",
        "which asks it for a clear stand",
    ),
    "Moon": (
        "which adds feeling and a changing rhythm",
        "which makes it softer and more alert to people",
        "which ties it to your moods",
    ),
    "Mars": (
        "which adds speed and some heat",
        "which pushes it to act sooner",
        "which gives it courage and less patience",
    ),
    "Mercury": (
        "which adds words, questions and quick changes",
        "which makes it more curious",
        "which helps it to explain itself",
    ),
    "Jupiter": (
        "which gives it support and good judgement",
        "which widens its view and calms it",
        "which tends to bring helpful people to it",
    ),
    "Venus": (
        "which gives it a friendly tone",
        "which adds taste and ease",
        "which helps it to agree with others",
    ),
    "Saturn": (
        "which slows it down and makes it last",
        "which asks it for order and patience",
        "which gives it weight and a longer view",
    ),
    "Rahu": (
        "which makes it hungry for something new",
        "which adds an unusual turn",
        "which draws it to unfamiliar ground",
    ),
    "Ketu": (
        "which makes it quieter and more selective",
        "which takes the noise out of it",
        "which turns it inward",
    ),
}

ON_HOUSE = {
    "Sun": (
        "puts these matters in view",
        "brings pride and a clear will to them",
        "makes you want to lead here",
    ),
    "Moon": (
        "makes you care about them in waves",
        "adds feeling and frequent small changes",
        "keeps your mood and these matters close",
    ),
    "Mars": (
        "brings energy, and sometimes haste",
        "makes you act here rather than wait",
        "adds courage and sharp edges",
    ),
    "Mercury": (
        "brings talk, notes and many small moves",
        "keeps the mind busy here",
        "adds skill in explaining what you want",
    ),
    "Jupiter": (
        "is the kindest look of all, and often brings support",
        "tends to bring advice, growth and goodwill",
        "gives these matters room to grow",
    ),
    "Venus": (
        "adds charm and a wish for harmony",
        "makes these matters more pleasant",
        "helps people to meet you halfway here",
    ),
    "Saturn": (
        "asks for patience and rewards it with lasting results",
        "brings duty, order and slow progress",
        "makes you careful here, and thorough",
    ),
    "Rahu": (
        "adds appetite and an unusual route",
        "opens these matters to new and foreign things",
        "makes you want more here than is usual",
    ),
    "Ketu": (
        "makes you need less here than others do",
        "adds insight and a little distance",
        "simplifies these matters",
    ),
}

RETROGRADE = {
    "Mars": "Mars moved backwards in the sky when you were born. Its drive "
            "then tends to work inwards first: you may plan an effort several "
            "times in your head before anybody sees it.",
    "Mercury": "Mercury moved backwards in the sky when you were born. You "
               "may think things through a second time and find the mistake "
               "that everybody else passed over.",
    "Jupiter": "Jupiter moved backwards in the sky when you were born. You "
               "may trust your own conclusions more than ready-made answers, "
               "and arrive at your beliefs step by step.",
    "Venus": "Venus moved backwards in the sky when you were born. Your "
             "likes may be private and slow to form, and they often differ "
             "from the fashion of the day.",
    "Saturn": "Saturn moved backwards in the sky when you were born. You may "
              "set yourself stricter rules than anyone asks for, so it helps "
              "to check now and then which of them are still useful.",
}

COMBUST = {
    "Moon": "The Moon stood close to the Sun, so its light was faint that "
            "night. You may keep feelings to yourself until somebody asks "
            "twice.",
    "Mars": "Mars stood close to the Sun, which tradition calls combust. Its "
            "energy tends to serve your main aim and has little left for side "
            "battles.",
    "Mercury": "Mercury stood close to the Sun, which tradition calls "
               "combust. Your views and your person may feel like one thing, "
               "so a calm outside reader is useful.",
    "Jupiter": "Jupiter stood close to the Sun, which tradition calls "
               "combust. Good advice may be in you long before you trust "
               "yourself to say it aloud.",
    "Venus": "Venus stood close to the Sun, which tradition calls combust. "
             "You may give more than you ask for, and saying a wish plainly "
             "tends to help.",
    "Saturn": "Saturn stood close to the Sun, which tradition calls combust. "
              "Duty and pride may argue in you, and small finished tasks tend "
              "to settle it.",
}

# Goes on after "Its lord, Mars, ".
LORD_STRENGTH = {
    "strong": (
        "is strong in your chart, so these matters have good legs to stand on",
        "is one of your stronger planets, and that steadies these matters",
        "has strength of its own, which these matters can draw on",
    ),
    "medium": (
        "has ordinary strength, so these matters tend to answer to what "
        "you put in",
        "is of middle strength: steady attention tends to move these "
        "matters along",
        "stands in the middle of the strength table, so habits count for "
        "more here than luck",
    ),
    "weak": (
        "has less strength of its own, so time and other people's help matter "
        "more here",
        "is among your lighter planets, and these matters may bloom later than others",
        "is not among your stronger planets, so small steps suit these "
        "matters better than big ones",
    ),
}
