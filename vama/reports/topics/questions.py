"""The words of two shared parts: the questions people ask, and the steps of
the twelve-month plan.

The answers themselves are calculated from the chart (vama/reports/answers.py).
A Talk only gives each report its own questions, one closing line for each
answer, and its own steps. Nothing here promises a result or tells anybody
what to decide.
"""

from dataclasses import dataclass, field

# The six questions, by the fact that answers them:
# begin   the band of this month and the next stronger months
# lean    the strongest planet behind the topic
# care    the weakest planet behind the topic
# help    the place of Jupiter and the houses it aspects
# change  the next antardasha
# missed  the second window, and how far the report looks
QUESTIONS = ("begin", "lean", "care", "help", "change", "missed")


@dataclass(frozen=True)
class Talk:
    """The questions and the steps of one report."""

    # {"begin": (the question, the closing line of its answer)}
    questions: dict[str, tuple[str, str]]
    # {"stronger": four steps}, and the same for "ordinary" and "quieter".
    # Empty for a report that plans its quarters in its own way.
    steps: dict[str, tuple[str, str, str, str]] = field(default_factory=dict)


# Love or Arranged asks "Are you seeing someone now?" (love.status_of). Its
# questions and steps exist three times: for a reader who is seeing someone,
# for a single reader, and for a reader who did not say, in words that fit
# both. A single reader was told "Let your families hear good things about
# each other" (30 December 2026).
LOVE_TOGETHER = Talk(
    {
        "begin": (
            "Is this a good time to talk about marriage at home?",
            "The first talk goes best on a calm day, with one person and "
            "not the whole family.",
        ),
        "lean": (
            "What works in my favour?",
            "Show this side to both families, in small ways and often.",
        ),
        "care": (
            "Where may talks get stuck?",
            "If a talk gets stuck here, name the point aloud and set a "
            "day to return to it.",
        ),
        "help": (
            "Who in my circle may speak for us?",
            "One respected voice from these circles can open a talk that "
            "two people cannot open alone.",
        ),
        "change": (
            "When may the mood around marriage change?",
            "People often listen in a new way after such a change, so an "
            "old question can be asked again.",
        ),
        "missed": (
            "What if my strongest months pass without a decision?",
            "A decision that both of you make freely is worth more than "
            "one that fits a calendar.",
        ),
    },
    {
        "stronger": (
            "Have the main talk with your family in these weeks.",
            "Let the two families meet for a meal without an agenda.",
            "Speak about a date, even a rough one.",
            "Ask the elder who likes you both to say a word.",
        ),
        "ordinary": (
            "Let your families hear good things about each other.",
            "Agree between the two of you what you want to say, and "
            "when.",
            "Answer one worry of your family with a plain fact.",
            "Spend time together that has nothing to do with plans.",
        ),
        "quieter": (
            "Listen more than you argue, and write the worries down.",
            "Talk with each other about work, place and money first.",
            "Give relatives time to get used to the idea.",
            "Keep promises small and keep every one of them.",
        ),
    },
)

LOVE_BOTH = Talk(
    {
        "begin": LOVE_TOGETHER.questions["begin"],
        "lean": (
            "What works in my favour?",
            "Show this side at home and to the people you meet, in small "
            "ways and often.",
        ),
        "care": LOVE_TOGETHER.questions["care"],
        "help": (
            "Who in my circle may speak up for me?",
            "One respected voice from these circles can open a talk that "
            "is hard to open alone.",
        ),
        "change": LOVE_TOGETHER.questions["change"],
        "missed": (
            "What if my strongest months pass without a decision?",
            "A decision that is made freely is worth more than one that "
            "fits a calendar.",
        ),
    },
    {
        "stronger": (
            "Have the main talk with your family in these weeks.",
            "Say yes to one meeting that you might have put off.",
            "Speak about a time frame, even a rough one.",
            "Ask an elder who is on your side to say a word.",
        ),
        "ordinary": (
            "Let your family hear good things: about the person, or about "
            "what you hope for.",
            "Decide what you want to say at home, and when.",
            "Answer one worry of your family with a plain fact.",
            "Spend an evening on something that has nothing to do with "
            "plans.",
        ),
        "quieter": (
            "Listen more than you argue, and write the worries down.",
            "Get clear about work, place and money before the big "
            "questions.",
            "Give relatives time to get used to the idea.",
            "Keep promises small and keep every one of them.",
        ),
    },
)

LOVE_SINGLE = Talk(
    {
        "begin": LOVE_TOGETHER.questions["begin"],
        "lean": (
            "What works in my favour?",
            "Show this side when you meet someone new, and at home, in "
            "small ways and often.",
        ),
        "care": LOVE_TOGETHER.questions["care"],
        "help": (
            "Who in my circle may speak up for me?",
            "One respected voice from these circles can open a talk at "
            "home, or an introduction, that is hard to open alone.",
        ),
        "change": LOVE_TOGETHER.questions["change"],
        "missed": (
            "What if my strongest months pass without a decision?",
            "A decision that you make freely is worth more than one that "
            "fits a calendar.",
        ),
    },
    {
        "stronger": (
            "Tell your family in these weeks what kind of partner you hope "
            "for.",
            "Say yes to one introduction or invitation that you would "
            "usually skip.",
            "Meet a person you like a second time, somewhere ordinary.",
            "Ask an elder who is on your side to keep their eyes open.",
        ),
        "ordinary": (
            "Tell two people you trust that you are open to meeting "
            "someone.",
            "Decide what you want to say at home, and when.",
            "Answer one worry of your family with a plain fact.",
            "Spend time with friends that has nothing to do with the "
            "search.",
        ),
        "quieter": (
            "Listen more than you argue, and write the worries down.",
            "Get clear about work, place and money for yourself first.",
            "Give relatives time to get used to what you want.",
            "Keep promises small and keep every one of them.",
        ),
    },
)


TALKS = {
    "career": Talk(
        {
            "begin": (
                "Is this a good time to apply or ask for more?",
                "A quiet month is still useful: the CV, the examples and the "
                "names of three people to call can all be ready before a "
                "stronger one opens.",
            ),
            "lean": (
                "Which strength can carry my career?",
                "Look for tasks in which this side of you is used every week, "
                "not once a year.",
            ),
            "care": (
                "What may slow me down at work?",
                "It often helps to do this part early in the day, or next to "
                "a colleague who finds it easy.",
            ),
            "help": (
                "Where may support at work come from?",
                "One honest talk a month with a senior person from these "
                "circles can do more than ten applications.",
            ),
            "change": (
                "When may the mood at work change next?",
                "A review of your duties in the weeks around this date tends "
                "to be well timed.",
            ),
            "missed": (
                "What if nothing moves in my strongest months?",
                "A stretch supports a step that you take. It does not close "
                "a door when it ends.",
            ),
        },
        {
            "stronger": (
                "Apply, ask or present: put the largest career step of the "
                "year here.",
                "Ask for the talk about your role, with three results on one "
                "page.",
                "Say yes to the task that more people will see.",
                "Call the two contacts who know what you want to do next.",
            ),
            "ordinary": (
                "Finish one task that you can show to others later.",
                "Learn the one skill that keeps coming up in the openings you "
                "like.",
                "Keep a short list of results while they are fresh.",
                "Meet one person from another department or firm for tea.",
            ),
            "quieter": (
                "Bring your CV and your profile up to date, without sending "
                "them yet.",
                "Clear old tasks from the desk, so that a new one finds "
                "room.",
                "Ask a colleague you trust what you do better than you "
                "think.",
                "Read, train and rest more than you push.",
            ),
        },
    ),
    # The report does not ask whether the reader has a business, and 4 in 10
    # are told that their chart leans to a job. So no step takes customers, a
    # shop or a website for granted: each fits an idea, a side project and a
    # running business (30 December 2026).
    "business": Talk(
        {
            "begin": (
                "Is this a good time to start or grow?",
                "A small paid trial fits almost any month. A large opening "
                "fits the stronger ones better.",
            ),
            "lean": (
                "What is my strongest tool as an owner?",
                "Keep this task for yourself, even when others offer to take "
                "it over.",
            ),
            "care": (
                "Which part of a business may tire me?",
                "This is the first task to share, or to put on a fixed hour "
                "in the week.",
            ),
            "help": (
                "Where may good customers and helpers come from?",
                "Ask in these circles first, before you pay for "
                "advertising.",
            ),
            "change": (
                "When may the pace change for my own business?",
                "It is a good moment to look once more at the plan: prices, "
                "offers and agreements.",
            ),
            "missed": (
                "What if I am not ready for my best months?",
                "A tested offer in an ordinary month is worth more than a "
                "rushed one in a strong month.",
            ),
        },
        {
            "stronger": (
                "Open, launch or announce: show your main offer, or your "
                "first one, in these weeks.",
                "Ask five people who know your work for an introduction.",
                "Put a clear price on one offer and say it without an "
                "excuse.",
                "Settle the agreement that has been waiting for a yes.",
            ),
            "ordinary": (
                "Serve one customer, your first or your fiftieth, so well "
                "that they talk about it.",
                "Try one new way of finding buyers, on a small scale.",
                "Write down how you do the main task, so that others can "
                "help.",
                "Meet one possible partner and only listen.",
            ),
            "quieter": (
                "Look through the costs of your plan or your business and "
                "drop one that brings nothing.",
                "Put the quiet things in order: your tools, your notes and "
                "the list of what you offer.",
                "Test one idea with three friendly people who might pay for "
                "it.",
                "Bring papers and accounts up to date, and find out which "
                "licence your kind of work asks for.",
            ),
        },
    ),
    "wealth": Talk(
        {
            "begin": (
                "Is this a good time to work on my income?",
                "In any month, one clear question to one client or employer "
                "is a real step.",
            ),
            "lean": (
                "Which side of me tends to bring money in?",
                "More hours for this side usually change more than more "
                "hours in general.",
            ),
            "care": (
                "Where may money slip away?",
                "A fixed rule, written once, protects better here than good "
                "intentions every day.",
            ),
            "help": (
                "Where may good money chances come from?",
                "Tell people in these circles what you do, in one plain "
                "sentence.",
            ),
            "change": (
                "When may my flow of income change?",
                "A look at regular costs just before this date gives you a "
                "clean start.",
            ),
            "missed": (
                "What if a strong stretch passes without a rise?",
                "Savings and skills that you built in it stay with you, and "
                "they count in the next one.",
            ),
        },
        {
            "stronger": (
                "Ask for the rise, the better rate or the late payment.",
                "Offer your best-paid skill to three new people.",
                "Put a fixed part of anything extra aside on the day it "
                "arrives.",
                "Finish the agreement that brings regular income.",
            ),
            "ordinary": (
                "Write down where last month's money went, in ten lines.",
                "Improve one thing you sell or do for pay.",
                "Compare two regular bills with other offers.",
                "Build the small reserve that lets you say no.",
            ),
            "quieter": (
                "Keep large purchases for later, and plan them on paper.",
                "Close one old subscription, card or account that you do not "
                "use.",
                "Learn the one skill that better-paid people in your field "
                "have.",
                "Put papers, receipts and policies in one place.",
            ),
        },
    ),
    "spouse": Talk(
        {
            "begin": (
                "Is this a good time to look or to say yes?",
                "Meeting people is fine in every month. The stronger ones "
                "simply tend to bring more movement.",
            ),
            "lean": (
                "What may draw a good partner to me?",
                "Let this side of you be seen in the first meetings, without "
                "making a show of it.",
            ),
            "care": (
                "Where may I be too strict or too shy?",
                "Tell a kind person about it once. It tends to feel smaller "
                "afterwards.",
            ),
            "help": (
                "Who may help me to meet the right person?",
                "A friendly word to people in these circles gives them "
                "permission to think of you.",
            ),
            "change": (
                "When may my chances feel different?",
                "New energy often shows in small things first: an "
                "invitation, a message, a visit.",
            ),
            "missed": (
                "What if I am still single after my strongest months?",
                "The dates show support, not a deadline. A good marriage "
                "can begin in any year of life.",
            ),
        },
        {
            "stronger": (
                "Say yes to introductions, and meet in person early.",
                "Tell family or friends clearly what you are looking for.",
                "Have the honest talk about plans, place and children.",
                "Bring two families to one table, if both of you want that.",
            ),
            "ordinary": (
                "Go where you meet new people twice a month.",
                "Update your profile with one recent, natural photo.",
                "Write down three things that matter and three that do not.",
                "Give a slow but kind contact a second meeting.",
            ),
            "quieter": (
                "Finish old stories, so that a new one finds an open door.",
                "Look after sleep, friends and your own plans.",
                "Talk with a happily married person about how it began.",
                "Let a pause be a pause, and do not read it as a no.",
            ),
        },
    ),
    "love": LOVE_BOTH,
    "harmony": Talk(
        {
            "begin": (
                "Is this a good time for a difficult talk?",
                "Whatever the month, one topic, one hour and a walk "
                "afterwards make a talk easier.",
            ),
            "lean": (
                "What do I bring that keeps us close?",
                "Your partner may take this for granted. It is still one of "
                "the best things you give.",
            ),
            "care": (
                "Where do I tend to need more patience?",
                "Saying \"this is my slow side today\" often stops a quarrel "
                "before it begins.",
            ),
            "help": (
                "What can lift our mood when we are stuck?",
                "Plan one thing from this side of life together, without "
                "talking about problems.",
            ),
            "change": (
                "When may the tone between us change?",
                "Tell each other in that month what is new for you. It saves "
                "guessing.",
            ),
            "missed": (
                "What if we argue in a month that looks calm?",
                "Stars describe weather, and couples still have weekdays. A "
                "repair on the same evening counts most.",
            ),
        },
        {
            "stronger": (
                "Settle the question you have been moving around.",
                "Take the trip or the free weekend together now.",
                "Agree on one plan for the home for the year.",
                "Say aloud what you like about each other's effort.",
            ),
            "ordinary": (
                "Keep one evening a week without phones.",
                "Share one task differently for a month and see how it "
                "feels.",
                "Meet friends you both like.",
                "Ask one question about the other's week and only listen.",
            ),
            "quieter": (
                "Keep large decisions for a calmer month, if they can wait.",
                "Agree on a word that ends a quarrel for the night.",
                "Give each other an hour alone without asking why.",
                "Eat, sleep and walk first. Then talk.",
            ),
        },
    ),
    "yogas": Talk(
        {
            "begin": (
                "Is this a good time to show what I can do?",
                "Practice counts in every month. The stronger ones are for "
                "letting others see it.",
            ),
            "lean": (
                "Which planet carries my talents?",
                "Choose one field where this planet is at work each day, and "
                "stay with it for a year.",
            ),
            "care": (
                "Which talent may wake up late?",
                "Late is not less. A teacher, a routine or a partner tends "
                "to bring this side forward.",
            ),
            "help": (
                "Where may my talents find support?",
                "People from these circles may see a gift in you before you "
                "do, so ask them what they notice.",
            ),
            "change": (
                "When may another talent come forward?",
                "Try something small from its field in the first weeks, and "
                "watch how it feels.",
            ),
            "missed": (
                "What if a yoga has shown nothing so far?",
                "A yoga describes a talent. It tends to show when it is used "
                "and when its planets run a period.",
            ),
        },
        {
            "stronger": (
                "Show your best piece of work to people who can use it.",
                "Enter, publish, perform or apply with one thing that is "
                "ready.",
                "Ask someone you admire for an hour of advice.",
                "Take the lead in one task that fits your strongest yoga.",
            ),
            "ordinary": (
                "Practise one talent four times a week for twenty minutes.",
                "Finish something small, so that you have it to show.",
                "Join one group where your talent is ordinary.",
                "Teach a beginner what you already know.",
            ),
            "quieter": (
                "Go back to the basics of the thing you do best.",
                "Collect ideas and leave the finished form for later.",
                "Write down which praise you hear again and again.",
                "Rest a talent that has worked hard this year.",
            ),
        },
    ),
    "karmic": Talk(
        {
            "begin": (
                "Is this a time for a new step or for looking back?",
                "Both belong to the axis. An active month suits a first try, "
                "and a quiet one suits understanding it.",
            ),
            "lean": (
                "Which strength can I trust on this path?",
                "When the unfamiliar side feels hard, begin with this "
                "strength and go from there.",
            ),
            "care": (
                "Where may I need more patience with myself?",
                "Growth here often shows only when you look back over a "
                "year.",
            ),
            "help": (
                "Where may guidance come from?",
                "Guidance can be a person, a book or a plain question at the "
                "right moment.",
            ),
            "change": (
                "When may the lesson change its tone?",
                "Write one page about the time that is ending. It shows what "
                "you have already learned.",
            ),
            "missed": (
                "What if I miss an active stretch?",
                "The same lesson tends to come back in another form, so "
                "nothing is lost.",
            ),
        },
        {
            "stronger": (
                "Try the unfamiliar thing once, in a small form.",
                "Say yes to what makes you curious and a little nervous.",
                "Let go of one duty that you only keep out of habit.",
                "Tell one person which direction you are choosing.",
            ),
            "ordinary": (
                "Give the new side of life one fixed hour a week.",
                "Notice when you slip back into the old way, without "
                "blame.",
                "Read or hear someone who has gone this way before.",
                "Use an old strength in service of a new aim.",
            ),
            "quieter": (
                "Look back over the last year and name one change.",
                "Finish one thing that belongs to an earlier chapter.",
                "Keep some evenings empty, and see what comes up.",
                "Thank a person who taught you something hard.",
            ),
        },
    ),
    "places": Talk(
        {
            "begin": (
                "Is this a good time to plan a move or a long trip?",
                "Papers and research can begin in any month, because they "
                "take longer than most people think.",
            ),
            "lean": (
                "What helps me to settle in a new place?",
                "Use this side of you in the first weeks after an arrival, "
                "when everything is new.",
            ),
            "care": (
                "What may feel hard far from home?",
                "Plan a small routine for it before you leave. It travels "
                "well.",
            ),
            "help": (
                "Who may help me abroad or on the road?",
                "Look for people from these circles in the new place before "
                "you look for a flat.",
            ),
            "change": (
                "When may the wish to go change?",
                "Look at your list of places again around this date. The "
                "order may be a new one.",
            ),
            "missed": (
                "What if a visa or a plan takes longer?",
                "Offices have their own calendar. The plan stays good, and "
                "the later dates are there for it.",
            ),
        },
        {
            "stronger": (
                "Hand in the application or book the first visit.",
                "Travel to the place you think about, for a week at least.",
                "Talk with three people who already live there.",
                "Take the interview, the test or the course that opens the "
                "door.",
            ),
            "ordinary": (
                "Learn the language for ten minutes a day.",
                "Compare the cost of living in two cities on one page.",
                "Visit a nearer place that has something of the far one.",
                "Bring passports and certificates up to date.",
            ),
            "quieter": (
                "Collect papers and copies in one folder.",
                "Read about the rules of one country, from its own office.",
                "Ask what each person in the family wants from a move.",
                "Make home a little better while you plan.",
            ),
        },
    ),
    "numerology": Talk(
        {
            "begin": (
                "Is this a good time to introduce a name?",
                "A quiet month suits trying a name on friends. A stronger one "
                "suits the sign on the door.",
            ),
            "change": (
                "When may people hear me in a new way?",
                "It can be a natural moment to renew a profile, a card or a "
                "short text about yourself.",
            ),
            "missed": (
                "What if I launch a name outside these months?",
                "Clear spelling and steady use do more for a name than the "
                "month in which it starts.",
            ),
        },
        {
            "stronger": (
                "Announce the name, the brand or the page you have ready.",
                "Speak in public once, even for five minutes.",
                "Ask ten people to pass your name on.",
                "Put the final name on the sign, the card and the profile.",
            ),
            "ordinary": (
                "Use one spelling everywhere, letter by letter.",
                "Say the name to strangers and see whether they repeat it.",
                "Write a short line that explains what you do.",
                "Check that the web address and the phone entry agree.",
            ),
            "quieter": (
                "Collect ideas for names and leave them for a week.",
                "Remove old profiles that carry an old spelling.",
                "Practise saying your name slowly and clearly.",
                "Ask two friends which name they remember a day later.",
            ),
        },
    ),
    # Written about "the two", because a family may read this report too.
    "milan": Talk(
        {},
        {
            "stronger": (
                "Let both families meet, with time for tea and no "
                "decisions.",
                "Talk about the date and the kind of wedding the two would "
                "like.",
                "Settle where the two may live, and with whom.",
                "Take up the one question that is still open.",
            ),
            "ordinary": (
                "Let the two spend a plain day together: shopping, cooking, "
                "waiting in a queue.",
                "Speak about how money was handled in each home.",
                "Meet the oldest friends on both sides.",
                "Ask what a good Sunday looks like on each side.",
            ),
            "quieter": (
                "Collect the questions of both families in one list.",
                "Give the two a week without talk of plans.",
                "Speak once about how each of the two behaves when upset.",
                "Read this report again and mark what looks different in "
                "real life.",
            ),
        },
    ),
    "year": Talk({
        "begin": (
            "Is this month a good one to start something?",
            "Small starts are free of any calendar. Give the larger ones a "
            "month with more support.",
        ),
        "lean": (
            "What can I rely on this year?",
            "Put this side of you in charge of the plan that matters most.",
        ),
        "care": (
            "Where may this year ask for patience?",
            "Leave some free room around it, and the rest of the year gets "
            "easier too.",
        ),
        "help": (
            "Where may good luck and helpful people show up?",
            "Spend a little more time in these corners of life than you did "
            "last year.",
        ),
        "change": (
            "When may the year change its tone?",
            "Mark the date and compare the weeks before and after it.",
        ),
        "missed": (
            "What if a plan does not fit its best month?",
            "Move it to the next month with fair support. A good plan stays "
            "good for longer than one month.",
        ),
    }),
}


def talk_for_date(name: str) -> Talk:
    """Takes what a good date is wanted for, such as "new home". Gives the
    questions and steps of the report on good dates.
    """
    return Talk(
        {
            "begin": (
                f"Are these good months for my {name}?",
                "The month sets the background. The day and the hour in this "
                "report do the finer work.",
            ),
            "lean": (
                f"What in my chart speaks for my {name}?",
                "On the day itself, let this side of you set the tone.",
            ),
            "care": (
                "What deserves a second look before the day?",
                "Check it a week before, when there is still time to change "
                "something.",
            ),
            "help": (
                "Who may be a good person to have beside me?",
                "One calm helper with a list is worth more than many "
                "guests.",
            ),
            "change": (
                "When does my own time change?",
                "It colours the months that follow. The day is chosen by "
                "the almanac, so this change closes none of your dates.",
            ),
            "missed": (
                "What if none of the dates is possible?",
                "Take the best hour of a day that everybody can keep. A calm "
                "day tends to beat a perfect one full of hurry.",
            ),
        },
        {
            "stronger": (
                f"Place the main day for your {name} in these months.",
                "Send the invitations or confirm the appointment.",
                "Begin on time, with everything ready the evening before.",
                "Keep a second good date free, in case of rain or delay.",
            ),
            "ordinary": (
                "Compare two or three dates with everybody involved.",
                "Visit the place at the hour you have in mind.",
                "Ask about papers, bookings and opening hours.",
                "Make the list of who brings what.",
            ),
            "quieter": (
                "Collect offers and names, and decide later.",
                "Clear up what has to be finished first.",
                "Talk about what the day means to each of you.",
                "Leave a margin in the plan for slow replies.",
            ),
        },
    )
