"""The nine mahadashas: what each long period tends to bring.

Where it comes from:
- Brihat Parashara Hora Shastra, chapter 47, says for each planet when its
  dasha goes well, when it asks for care, and for some planets how the
  beginning, the middle and the end differ. The verses are named in each
  entry, numbered as in R. Santhanam's edition.
- The lengths and the order are those of the Vimshottari dasha.
- "helps" is our own: a small habit, not a remedy.

The old verses promise kingdoms and elephants, and some threaten illness,
prison or loss of family. We keep their direction and say it in terms of
today. What they say about illness, danger, death and children is left out, and
so are the rituals.
"""

from typing import NamedTuple


class DashaMeaning(NamedTuple):
    """The mahadasha of one planet."""
    themes: str  # what the period tends to be about
    helped: str  # when it goes well, and what it then tends to bring
    care: str  # when it asks for care, and what for
    course: str  # how beginning, middle and end differ; "" if not said
    helps: str  # one sentence: a small habit that tends to help
    verses: str  # the verses of chapter 47


DASHA_MEANINGS = {
    "Sun": DashaMeaning(
        "Six years about position, duty and being seen. People in charge "
        "play a larger part: a boss, a public office, your father.",
        "The old book expects most when the Sun is exalted or in its own "
        "sign, in an angle, a trine or the 11th house, or together with the "
        "lord of the 9th or 10th house. Then it speaks of recognition, a "
        "post with responsibility, and money that comes with it.",
        "It asks for care when the Sun is debilitated, in the 6th, 8th or "
        "12th house, or close to Saturn, Mars, Rahu or Ketu. Then there "
        "can be friction with people in charge, and money may go out faster "
        "than it comes in.",
        "If Jupiter or Venus supports a Sun like that, the middle of the "
        "six years tends to be easier.",
        "Put agreements with a boss or an office in writing, and keep your "
        "own word on small things.",
        "7 to 15",
    ),
    "Moon": DashaMeaning(
        "Ten years about home, feelings and the people you care for. Moods, "
        "moves and the mother tend to matter more than before.",
        "The old book expects most when the Moon is exalted, in its own "
        "sign or near full, in an angle, a trine or the 11th house, or with "
        "a benefic. Then it speaks of comfort at home, celebrations, a "
        "vehicle or a house, and goodwill from many people.",
        "It asks for care when the Moon is waning, debilitated, or in the "
        "6th, 8th or 12th house with Saturn, Mars, Rahu or Ketu. Then the "
        "mind tends to be restless and money comes and goes.",
        "With such a Moon, good and slow stretches take turns through the "
        "ten years.",
        "Keep a regular sleep and one fixed day for money matters, so that "
        "a mood does not decide.",
        "16 to 26",
    ),
    "Mars": DashaMeaning(
        "Seven years about drive, courage and property. Brothers and "
        "sisters, land and anything that needs a decision come forward.",
        "The old book expects most when Mars is exalted or in its own sign, "
        "in an angle, a trine, the 2nd, 3rd or 11th house, or seen by a "
        "benefic. Then it speaks of land, a higher position, and gains won "
        "through effort.",
        "It asks for care when Mars is debilitated, badly placed, or tied to "
        "other malefics. Then the results that you work for tend to come "
        "late, and tempers are short.",
        "The book says that the ease comes early in the seven years and "
        "that the end asks for more.",
        "Use the first years for the hard projects, and wait a day before "
        "you answer in anger.",
        "27 to 33",
    ),
    "Rahu": DashaMeaning(
        "Eighteen years about wanting more: new fields, foreign places, "
        "unusual people. Life often moves away from what the family knows.",
        "The old book expects most when Rahu is with benefics or a planet "
        "that forms a yoga, in an angle, a trine, the 3rd or the 11th "
        "house. Then it speaks of a new home, honour in other countries, "
        "and wishes that come true through helpful friends.",
        "It asks for care when Rahu is in the 8th or 12th house or tied to "
        "malefics. Then a position can change without warning and the mind "
        "finds little rest.",
        "The book calls the beginning the hard part and the middle the good "
        "one. The end brings change again, so it is a time to hold on to "
        "what you have built.",
        "Check offers that sound too good with someone who has nothing to "
        "gain from them.",
        "34 to 43",
    ),
    "Jupiter": DashaMeaning(
        "Sixteen years about growth, learning and trust. Teachers, "
        "marriage, family and faith tend to take more room.",
        "The old book expects most when Jupiter is exalted or in its own "
        "sign, in an angle, a trine or the 11th house. Then it speaks of "
        "respect, family happiness, study that bears fruit, and wishes that "
        "come true with help from above you.",
        "It asks for care when Jupiter is combust, debilitated, or in the "
        "6th or 8th house with malefics. Then a position may feel "
        "uncertain, and family or students need more of your time.",
        "With such a Jupiter, the book expects a slow start and gains in "
        "the middle and at the end.",
        "Learn one thing in depth, and promise a little less than you think "
        "you can do.",
        "44 to 51",
    ),
    "Saturn": DashaMeaning(
        "Nineteen years about work, patience and what lasts. Duties grow, "
        "and results tend to follow effort with a delay.",
        "The old book expects most when Saturn is exalted, in its own or a "
        "friend's sign, or in the 3rd, 9th or 11th house. Then it speaks of "
        "a solid position, recognition for service, and savings that grow.",
        "It asks for care when Saturn is debilitated, combust, or in the "
        "6th, 8th or 12th house. Then there may be distance from the "
        "family, and a setback at work can take time to mend.",
        "",
        "Pick one duty that you can keep for years, and leave free time in "
        "each week before others fill it.",
        "52 to 60",
    ),
    "Mercury": DashaMeaning(
        "Seventeen years about learning, trade and talk. Business, "
        "writing, accounts, friends and young people come forward.",
        "The old book expects most when Mercury is exalted, in its own or a "
        "friend's sign, in an angle, a trine or the 11th house. Then it "
        "speaks of knowledge, a good name, and money from business.",
        "It asks for care when Mercury is with malefics or in the 6th, 8th "
        "or 12th house. Then there can be quarrels with relatives, travel "
        "that tires you, and work that others give you to do.",
        "The book sees money and learning at the beginning, recognition in "
        "the middle, and an end that asks for care.",
        "Write agreements down, and finish one course before you begin the "
        "next.",
        "61 to 70",
    ),
    "Ketu": DashaMeaning(
        "Seven years about letting go and looking inward. Old aims lose "
        "their pull, and quiet work, research or faith gain it.",
        "The old book expects most when Ketu is in an angle, a trine, the "
        "3rd, 6th or 11th house, or with benefics. Then it speaks of wishes "
        "that come true, a happy family, and travel to other countries.",
        "It asks for care when Ketu is in the 2nd, 8th or 12th house with "
        "malefics. Then there are long and tiring journeys, and a position "
        "or a friendship may come to an end.",
        "The book expects a good beginning and a more anxious middle.",
        "Keep up two or three friendships on purpose, because this period "
        "makes it easy to withdraw.",
        "71 to 77",
    ),
    "Venus": DashaMeaning(
        "Twenty years about love, comfort and beauty. Marriage, vehicles, "
        "art and good company tend to take more room.",
        "The old book expects most when Venus is exalted or in its own "
        "sign, in an angle or a trine, or rules the 9th or 10th house. Then "
        "it speaks of weddings and celebrations in the family, a vehicle, a "
        "good income, and meetings with people you love.",
        "It asks for care when Venus is debilitated or in the 6th, 8th or "
        "12th house. Then there can be quarrels with relatives, a dip in "
        "business, and strain between partners.",
        "",
        "Enjoy it, and put a fixed share of the income aside before the "
        "comforts take it.",
        "78 to 89",
    ),
}
