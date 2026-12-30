"""The Moon in the twelve houses from the birth Moon: the text of one day.

Phaladeepika 26.12 gives one word for each house: rise of fortune, loss of
wealth, success, fear, sorrow, freedom from illness, happiness, trouble,
illness, wishes fulfilled, joy and spending. The words here follow that order
in a calm modern reading. The hard words are left out, because a page for one
person in twelve cannot know such things: those houses are called quiet, with
a hint how to use a quiet day. Never illness, loss or fear.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class DayMeaning:
    """What a day with the Moon in one house is read for."""

    theme: str  # up to 30 characters, stands on its own
    reading: str
    helps: str
    later: str  # what to leave aside on this day


MOON_DAY = {
    1: DayMeaning(
        "A fresh start",
        "The Moon passes your own rashi. The day is read as personal: people "
        "notice you more, and your mood sets the tone around you.",
        "Begin the thing that has your own name on it, even if it is small.",
        "Other people's errands, unless they are truly urgent.",
    ),
    2: DayMeaning(
        "Count and speak softly",
        "The Moon passes the sign of money, food and speech. Small costs add "
        "up on such a day, and words weigh more than usual.",
        "Write down what you spend, and share a simple meal at home.",
        "A big purchase, or a talk about who owes what.",
    ),
    3: DayMeaning(
        "Courage pays",
        "The Moon passes the sign of effort, short trips and messages. It is "
        "read as one of the best places for getting your way by asking.",
        "Send the message, make the call or knock on the door today.",
        "Waiting for others to begin.",
    ),
    4: DayMeaning(
        "Home first",
        "The Moon passes the sign of home and rest. It is read as a quiet "
        "place: the mind goes back to family matters and wants a safe corner.",
        "Tidy one room or cook something familiar, and go to bed early.",
        "A new beginning outside the house, if you can choose the day.",
    ),
    5: DayMeaning(
        "Let the mind settle",
        "The Moon passes the sign of ideas and play. The mind is lively and "
        "takes things to heart, so guesses feel more certain than they are.",
        "Use the ideas for a hobby or for study, and check facts twice.",
        "Bets on luck, and answers to a teasing remark.",
    ),
    6: DayMeaning(
        "Clear the desk",
        "The Moon passes the sign of daily work. It is read as a helpful "
        "place: what stood in the way gives in to steady effort.",
        "Finish the task you have pushed from day to day.",
        "Long discussions about work that would take ten minutes.",
    ),
    7: DayMeaning(
        "Better together",
        "The Moon passes the sign of partners, across from your own. It is "
        "read as a pleasant place: company is easy, and agreements come "
        "sooner.",
        "Meet, talk and share a table with the person who matters to you.",
        "Deciding alone what concerns two people.",
    ),
    8: DayMeaning(
        "Go slowly",
        "The Moon stands in the 8th sign from yours, which custom calls "
        "Chandrashtama. New beginnings are left for another day, and routine "
        "work goes on as always.",
        "Leave ten minutes more for each journey, and keep to what you know.",
        "First steps, promises and big talks. The Moon moves on in about two "
        "days.",
    ),
    9: DayMeaning(
        "Learn something",
        "The Moon passes the sign of teachers, faith and long roads. The old "
        "books are not of one mind about this place, so take it as a middling "
        "day with room for thought.",
        "Read, listen to an elder or plan a journey.",
        "Extra tasks that only tire you.",
    ),
    10: DayMeaning(
        "Work gets seen",
        "The Moon passes the sign of work and name. It is read as one of the "
        "best places of the month for reaching what you set out to do.",
        "Show your work, ask for the meeting or send the application.",
        "Small chores that hide the one large task.",
    ),
    11: DayMeaning(
        "Friends and gains",
        "The Moon passes the sign of friends and income. It is read as the "
        "most cheerful place of all, good for groups and for results.",
        "Call a friend who knows something you need, and send that invoice.",
        "Sitting at home with a plan that needs other people.",
    ),
    12: DayMeaning(
        "Finish and let go",
        "The Moon passes the sign of rest and spending, the last before your "
        "own. It is read as a quiet place that suits endings more than "
        "beginnings.",
        "Close one open matter, give something away and sleep a little "
        "longer.",
        "Buying on a whim, and new plans. The Moon reaches your own rashi in "
        "about two days.",
    ),
}

# What the kind of the Moon's star is good for, the same for all rashis
# (Muhurta Chintamani 2.2-2.8).
STAR_DAYS = {
    "fixed": "what should last: a foundation, a home or a promise",
    "movable": "movement: a journey, a vehicle or a walk in a garden",
    "fierce": "bold steps and hard talks, and less for tender ones",
    "mixed": "daily work and duties that are already under way",
    "swift": "trade, learning and quick errands",
    "gentle": "friendship, music, clothes and kind words",
    "sharp": "clean cuts: sorting, repairing and saying no",
}
