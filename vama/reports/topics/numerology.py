"""Name and numbers: the word tables of the numerology report.

The first part is for the chapters that all reports share. It belongs to Vedic
astrology and has nothing to do with numbers. Its houses are the 1st for the
self (Brihat Parashara Hora Shastra 11.2), the 2nd for speech and written
papers (Phaladeepika 1.10), the 3rd for courage and instruction (Brihat
Parashara Hora Shastra 11.4, Phaladeepika 1.11) and the 10th for honour (Brihat
Parashara Hora Shastra 11.11). Reading the 3rd house as messages is modern.
Mercury is the giver of speech and the Sun the self (Brihat Parashara Hora
Shastra 3.12-13).

The second part is numerology. It follows Cheiro's Book of Numbers in our own
words. What he says about stones, illness and fate is left out. The texts on
daily life carry his short descriptions a little further, which is our step.
"""

from dataclasses import replace
from typing import NamedTuple

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from .questions import TALKS

# --- Vedic astrology: the shared chapters ----------------------------------

RULES = TopicRules(
    houses={
        1: (4, "self"), 2: (2, "speech"), 3: (2, "messages"),
        10: (2, "public name"),
    },
    planets={
        "Mercury": (2, "is the planet of speech and learning"),
        "Sun": (1, "stands for the self"),
    },
)

HOUSES = {
    1: "The 1st house is you, before anybody knows your name: your manner, "
       "your face and the first minute of every meeting.",
    2: "The 2nd house is the mouth of the chart. The old text lists speech "
       "here, and also letters and papers, so it covers what you say and what "
       "you sign.",
    3: "The 3rd house is nerve: the courage to send the message, to make the "
       "call and to speak up in a room. Reading it as messages is a modern "
       "step from the older words courage and instruction.",
    10: "The 10th house is the name that others know, next to the one your "
        "family uses. Honour and standing belong here.",
}

ROLES = {
    "Sun": Role(
        "being seen under your own name",
        "The Sun asks you to sign what you do. People may want to know who is "
        "behind an idea, so a clear introduction and a steady signature tend "
        "to serve you well in its time.",
    ),
    "Moon": Role(
        "a warm tone and many small talks",
        "The Moon softens the voice. Family, neighbours and the public may "
        "respond to how you say a thing more than to the thing itself, and "
        "your own mood can be heard in every call.",
    ),
    "Mars": Role(
        "direct words and quick replies",
        "Mars shortens sentences. It can help you say at last what you have "
        "put off, and it can also send a reply three minutes too early.",
    ),
    "Mercury": Role(
        "writing, learning and being understood",
        "Mercury is at home with letters, names and numbers. Forms, posts, "
        "exams and introductions may go more smoothly in its time, and a new "
        "language or skill tends to stick.",
    ),
    "Jupiter": Role(
        "a good word from respected people",
        "Jupiter lends weight to what you say. Teachers and elders may speak "
        "well of you, and your own advice is asked for more often, which "
        "makes it worth giving slowly.",
    ),
    "Venus": Role(
        "charm, taste and a pleasing style",
        "Venus cares how things look and sound. A profile, an invitation or a "
        "voice message made with care can open doors now, and compliments "
        "flow in both directions.",
    ),
    "Saturn": Role(
        "a name built by keeping your word",
        "Saturn listens to what you did, less to what you said. Praise may be "
        "rare in its time, while a promise kept for two years can settle your "
        "name for twenty.",
    ),
    "Rahu": Role(
        "new audiences and unusual platforms",
        "Rahu carries your words further than you planned. Strangers, screens "
        "and other countries may take notice, so checking a post twice before "
        "it leaves you is time well spent.",
    ),
    "Ketu": Role(
        "fewer words and more meaning",
        "Ketu turns the volume down. You may lose interest in explaining "
        "yourself, and the few things you still say or write tend to be the "
        "true ones.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "People look at you afresh this month. It suits a new introduction, a "
        "new photo or simply saying your name a little more slowly.",
        ("Rewrite the two lines with which you introduce yourself",
         "Choose one spelling of your name and use it everywhere online"),
        ("Talking about yourself longer than the other person can follow",
         "Changing your whole style because of one remark"),
        quiet="The way you introduce yourself is in view this month. It is a "
              "good time to draft a new introduction or photo and keep it "
              "ready, rather than to launch it.",
        quiet_try=("Draft the two lines with which you introduce yourself",
                   "Note every place online where your name is written"),
    ),
    2: MonthTheme(
        "The tongue is busy, and so is the pen. Family talks, papers and the "
        "tone of ordinary sentences matter more than big speeches.",
        ("Compare the spelling of your name on your main documents",
         "Say one kind thing at home that you usually only think"),
        ("A joke that sounds different in the family group",
         "Signing a paper after reading only its first page"),
    ),
    3: MonthTheme(
        "Messages want to go out. Calls, posts, short visits and first "
        "attempts come more easily than long planning.",
        ("Send the message that has waited in your drafts",
         "Record yourself speaking for one minute and listen once"),
        ("Answering in anger because the phone is in your hand",
         "Ten open chats and not one finished conversation"),
        quiet="Messages are the theme, at a slower pace. Drafts, notes and "
              "replies to old threads suit the month better than first "
              "attempts.",
        quiet_try=("Reread the message in your drafts and improve it",
                   "Answer one conversation that is still open"),
    ),
    4: MonthTheme(
        "Your voice drops to its private level. What is said at the kitchen "
        "table may count for more than anything said in public.",
        ("Ask an older relative how your name was chosen",
         "Sort old letters, certificates and photos into one box"),
        ("Using your office voice with the people at home",
         "Silence that others have to guess about"),
    ),
    5: MonthTheme(
        "Play returns to your words. Stories, songs, lessons and clever lines "
        "flow, and others may enjoy listening.",
        ("Write a page only because you feel like it",
         "Try out a new signature on scrap paper, just for fun"),
        ("Being witty at the cost of somebody who is present",
         "Posting the idea before you have written it down"),
        quiet="Play stays close to home this month. Stories and ideas can be "
              "collected in a notebook now and shared when your months grow "
              "stronger.",
        quiet_try=("Keep a page of ideas for names, lines or stories",
                   "Try out a new signature on scrap paper, just for fun"),
    ),
    6: MonthTheme(
        "Words are tools this month. Forms, complaints, corrections and clear "
        "instructions can clean up what has been annoying you.",
        ("Correct one wrong entry in a record or an account",
         "Shorten your longest standard message by half"),
        ("Winning an argument about a comma",
         "Criticism that arrives without any suggestion"),
        quiet="Words are tools this month, for small repairs. A list of what "
              "needs correcting, made now, is easy to work through later.",
        quiet_try=("List the records in which your name is spelt differently",
                   "Shorten your longest standard message by half"),
    ),
    7: MonthTheme(
        "The other person's words are half of the music. Listening may do more "
        "for your name now than speaking.",
        ("Repeat in your own words what the other side has said",
         "Learn to say a difficult name of somebody you meet often"),
        ("Saying yes only to end the conversation",
         "Letting somebody else describe what you think"),
    ),
    8: MonthTheme(
        "Some things are better said late, or to one person only. It is a "
        "month for privacy, passwords and careful questions.",
        ("Check which sites show your name and number",
         "Keep one confidence that would make a good story"),
        ("A guess that you repeat as if it were a fact",
         "Pressing a person who is not ready to talk"),
    ),
    9: MonthTheme(
        "Your words travel: to teachers, to other towns, to people of another "
        "faith or language. Large subjects suit your voice.",
        ("Read one long book instead of forty short posts",
         "Thank a teacher, by name, in writing"),
        ("Explaining life to people who asked for the time",
         "Quoting a source that you have never opened"),
        quiet="Large subjects are in view, for reading more than for speaking. "
              "What you learn this month can give your words weight later.",
        quiet_try=("Read one long book instead of forty short posts",
                   "Write down the questions you would like to ask a teacher"),
    ),
    10: MonthTheme(
        "Your name is said in rooms where you are not present. Good work shown "
        "with your name on it can speak for you.",
        ("Put your name on a piece of work that you are proud of",
         "Prepare three clear sentences for the next public moment"),
        ("A careless public comment at the end of a long day",
         "Taking silence from above as a judgement"),
        quiet="Your public name is in view this month. Work that will carry "
              "your name can be finished and checked now, and shown when your "
              "months grow stronger.",
        quiet_try=("Finish a piece of work that will carry your name",
                   "Prepare three clear sentences for the next public moment"),
    ),
    11: MonthTheme(
        "Groups carry your words now. Friends of friends may hear of you, and "
        "a kind mention can come from an unexpected side.",
        ("Introduce two people who could help each other",
         "Answer the group message that everybody else ignored"),
        ("Counting likes as if they were friends",
         "Promising in a group what only you will have to do"),
        quiet="Groups are the theme, in a quiet way. Keeping in touch with a "
              "few people now matters more than reaching many.",
        quiet_try=("Answer the group message that everybody else ignored",
                   "Thank one friend who once mentioned you to others"),
    ),
    12: MonthTheme(
        "The voice rests. Quiet, sleep and time without a screen may give your "
        "words back their weight.",
        ("Keep one evening a week free of messages",
         "Delete old accounts that still carry your name"),
        ("Late-night messages that could wait for daylight",
         "Feeling forgotten because the phone is quiet"),
    ),
}

# The shared chapters keep only general sentences (no work, money, love or home
# text), and the book has no D9 marriage reading (PLAN 1.3).
TOPIC = Topic(
    "name and voice", RULES, HOUSES, ROLES, MONTHS,
    keeps=frozenset(), marriage=False,
    areas={1: "self", 2: "speech and papers", 3: "messages",
           10: "public name"},
    talk=TALKS["numerology"],
)

# For a business or shop name, the "Try this" lines that speak of the
# buyer's own name or family become lines about the business name. The
# chart read is still the buyer's own (see numerology.bridge_section).
BUSINESS_TRIES = {
    1: dict(
        move=("Rewrite the two lines that introduce the business",
              "Choose one spelling of the name and use it everywhere online"),
        quiet_try=("Draft the two lines that introduce the business",
                   "Note every place online where the name is written"),
    ),
    2: dict(
        move=("Check that the name is spelled the same on the board, the "
              "bill book and the bank account",
              "Ask one customer how they would search for the business"),
        watch=("A joke on the business page that reads differently in print",
               "Signing a paper after reading only its first page"),
    ),
    4: dict(
        move=("Write down how and why the business name was chosen",
              "Sort the papers of the business into one file"),
    ),
    6: dict(
        quiet_try=("List the papers on which the business name is spelt "
                   "differently",
                   "Shorten your longest standard message by half"),
    ),
}


def business_months() -> dict:
    """Gives MONTHS with the business lines of BUSINESS_TRIES."""
    months = dict(MONTHS)
    for house, changes in BUSINESS_TRIES.items():
        months[house] = replace(MONTHS[house], **changes)
    return months


BUSINESS_TOPIC = replace(TOPIC, months=business_months())


# --- Numerology: the numbers 1 to 9 ----------------------------------------

class NumberText(NamedTuple):
    """What one number from 1 to 9 is said to mean."""

    planet: str  # its planet in Indian numerology
    pages: str  # where Cheiro describes it
    colours: str
    words: str  # three words for a table
    book: str  # what the book says, in our own words
    day: str  # how that may look in daily life
    edge: str  # where it may rub
    helps: tuple[str, str]
    wish: str  # goes on after "one side of you wants"
    path: str  # as the number of the full date
    tone: str  # as the number of a name or of one word
    company: str  # what a person of this number may bring to you
    year: str  # as a personal year
    year_more: str
    year_helps: str
    month: str  # as a personal month, at most 30 characters


NUMBERS = {
    1: NumberText(
        planet="Sun", pages="37 and 38",
        colours="gold, yellow, bronze and golden brown",
        words="independent, creative, ambitious",
        book="One is linked with the Sun. Cheiro describes people of this "
             "number as inventive, individual and clear in their views. They "
             "often like to lead, and they can be stubborn when others set "
             "the limits.",
        day="In daily life this may show in small things. You tend to have an "
            "opinion before the menu has gone round, and you would rather try "
            "your own way and correct it than follow a way you do not believe "
            "in. When nobody decides, people often turn to you.",
        edge="The same strength can be tiring for others. Being told how to do "
             "a thing may sting more than it was meant to, and asking for help "
             "can feel like losing. A shared decision is not a smaller one.",
        helps=("Give somebody else the first word in one talk each day.",
               "Keep one project that is entirely yours, however small."),
        wish="to lead and to begin things in your own way",
        path="As a direction in life, one is read as learning to stand on your "
             "own feet. Again and again you may find yourself at the start of "
             "something, where there is no example to copy.",
        tone="A name with the number one is read as clear and upright. It "
             "suggests somebody with a view of their own.",
        company="Somebody of number one may bring decision and warmth. They "
                "say what they want, which saves you a lot of guessing, and "
                "they like it when you do the same.",
        year="A year that suits a fresh start. Ideas and first steps of your "
             "own may get more room.",
        year_more="It opens a new round of nine, so what you begin can be "
                  "small and unfinished. A first attempt counts for more than "
                  "a perfect plan here.",
        year_helps="Write down three beginnings you would like to make, and "
                   "pick the one that is easiest to start this week.",
        month="Begin something small.",
    ),
    2: NumberText(
        planet="Moon", pages="40 and 41",
        colours="green, cream and white",
        words="gentle, imaginative, cooperative",
        book="Two is linked with the Moon. Cheiro describes people of this "
             "number as gentle, imaginative and artistic. They often work best "
             "beside others, and steady plans and more trust in themselves can "
             "help them.",
        day="You may notice the mood of a room before you notice the chairs. "
            "People tend to tell you things, and an idea often grows when you "
            "can talk it through with one person you trust.",
        edge="Because you hear every tone, a short reply can stay with you all "
             "evening. You may also change a good plan because somebody "
             "frowned. Not every frown is about you.",
        helps=("Sleep one night before you give up a plan of your own.",
               "Tell people early what you would like, before they guess."),
        wish="to share, to listen and to work beside somebody",
        path="As a direction in life, two is read as learning to join people "
             "and ideas without losing yourself between them. Partnership of "
             "every kind may be your best teacher.",
        tone="A name with the number two is read as soft and friendly. It "
             "suggests somebody who is easy to approach.",
        company="Somebody of number two may bring tact and imagination. They "
                "often feel what you mean before you have found the words, and "
                "they like gentleness in return.",
        year="A year that suits patience and teamwork. Gathering facts and "
             "building quietly can pay off later.",
        year_more="Progress may come through other people, so it can feel "
                  "slower than it is. Seeds that were put down a year earlier "
                  "often need this quiet time.",
        year_helps="Choose one person with whom you would like to build "
                   "something, and meet regularly.",
        month="Listen and work together.",
    ),
    3: NumberText(
        planet="Jupiter", pages="43 and 44",
        colours="mauve, violet and purple",
        words="ambitious, orderly, responsible",
        book="Three is linked with Jupiter. Cheiro describes people of this "
             "number as ambitious, orderly and careful with duty. They often "
             "take on responsibility well, and they can come across as bossy "
             "when they insist on their own way.",
        day="You may like a day that has a plan and a purpose. Rules do not "
            "trouble you when they make sense, and when you are trusted with "
            "a task, people seldom have to ask twice.",
        edge="It can be hard to be a small wheel in a large machine, or to "
             "watch others do badly what you would do well. Correcting people "
             "is a service only as long as they have asked for it.",
        helps=("Hand over one task completely, with the right to do it "
               "differently.",
               "Set your own measure for a good day, apart from praise."),
        wish="to grow, to organise and to be trusted with more",
        path="As a direction in life, three is read as learning to carry "
             "responsibility with a light hand. Positions of trust may come to "
             "you, and so may the question of how to use them kindly.",
        tone="A name with the number three is read as orderly and confident. "
             "It suggests somebody who can be trusted with a task.",
        company="Somebody of number three may bring order and ambition. They "
                "keep appointments, think ahead and like it when you take "
                "their plans seriously.",
        year="A year that suits expression, friends and creative work. It may "
             "feel lighter and more social.",
        year_more="What was prepared in the two years before can now be shown. "
                  "The risk is a scattered calendar, because nearly every "
                  "invitation sounds good.",
        year_helps="Finish one creative thing and show it to ten people, not "
                   "to everybody.",
        month="Share and create.",
    ),
    4: NumberText(
        planet="Rahu", pages="46 and 47",
        colours="electric blue, grey and half shades",
        words="original, reforming, loyal",
        book="Four is linked with Rahu in India and with Uranus in Cheiro's "
             "book. People of this number are described there as original "
             "thinkers who see things from another side. They tend to have few "
             "friends but are very loyal to them.",
        day="You may ask the question that nobody else asked, and mean it "
            "kindly. Things that everybody does the same way make you curious, "
            "and you often find a second road when the first one is closed.",
        edge="Seeing the other side can look like being against people. When "
             "you feel misunderstood you may go quiet, and then nobody learns "
             "what you had seen.",
        helps=("Say first what you agree with, then what you see differently.",
               "Look after the two or three friendships that really count."),
        wish="to see things differently and to change what does not work",
        path="As a direction in life, four is read as learning to build "
             "something real out of unusual ideas. Detours may turn out to be "
             "the way.",
        tone="A name with the number four is read as unusual and independent. "
             "It suggests somebody who does not follow the crowd.",
        company="Somebody of number four may bring a fresh angle. They seldom "
                "flatter, so when they like an idea of yours, you can believe "
                "it.",
        year="A year that suits steady work and order. Routine, thrift and "
             "finishing the basics can help.",
        year_more="It may look plain from outside. Yet a shelf, a habit or a "
                  "skill that is put in place now tends to carry the livelier "
                  "year that comes after it.",
        year_helps="Pick the one part of daily life that is always untidy, and "
                   "give it half an hour a week.",
        month="Put things in order.",
    ),
    5: NumberText(
        planet="Mercury", pages="49 and 50",
        colours="light grey, white and light shades",
        words="quick, versatile, friendly",
        book="Five is linked with Mercury. Cheiro describes people of this "
             "number as quick, versatile and easy to befriend. They often "
             "recover fast from setbacks, and regular rest and patience with "
             "slow work can help them.",
        day="You may think while walking, decide while talking and learn best "
            "by trying. New people seldom frighten you, and a dull afternoon "
            "can be saved by one good conversation.",
        edge="Speed has a price. Slow people and long forms may test you, and "
             "a head that never stops can tire the rest of you. Half-finished "
             "things tend to gather in corners.",
        helps=("Keep a list of open things, and close one before you open "
               "another.",
               "Plan a short walk between two busy blocks of the day."),
        wish="to move, to learn and to keep many doors open",
        path="As a direction in life, five is read as learning to use freedom "
             "well. Changes of place, work or interest may come often, and the "
             "art is to take the right things along.",
        tone="A name with the number five is read as light and easy to "
             "remember. It suggests somebody who gets on with many kinds of "
             "people.",
        company="Somebody of number five may bring speed, news and humour. "
                "They adapt to nearly everyone and like it when a plan has "
                "some air in it.",
        year="A year that suits movement, travel and learning. Plans may "
             "change, so keeping them flexible can help.",
        year_more="It stands in the middle of the nine years, like a window "
                  "that is opened to let fresh air in. Some things may move "
                  "without your push.",
        year_helps="Leave one weekend a month without a plan, and see what "
                   "comes to fill it.",
        month="Try something new.",
    ),
    6: NumberText(
        planet="Venus", pages="52 and 53",
        colours="blue, rose and pink",
        words="warm, artistic, determined",
        book="Six is linked with Venus. Cheiro describes people of this number "
             "as warm, magnetic and fond of beauty, home and music. They often "
             "make friends easily, and they can be firm once they have "
             "decided.",
        day="A cared-for table, a good song or a well-cut shirt may change "
            "your whole day. People tend to feel welcome near you, and you "
            "often remember what each of them likes.",
        edge="Kindness can turn into doing everything yourself. Under the soft "
             "manner sits a firm will, so a plan that was decided over your "
             "head may meet a polite and lasting no.",
        helps=("Let somebody else be the host once a month.",
               "Say the firm no early, while it can still be said softly."),
        wish="to care for people and to make life beautiful",
        path="As a direction in life, six is read as learning to love without "
             "managing. Home, family and friends may be where your most "
             "important work is done.",
        tone="A name with the number six is read as warm and pleasant. It "
             "suggests somebody people like to have around.",
        company="Somebody of number six may bring warmth and good taste. They "
                "remember birthdays, smooth over quarrels and like to be "
                "thanked for it now and then.",
        year="A year that suits home, family and shared duties. Warmth and a "
             "fair split of tasks can help.",
        year_more="People may lean on you more than usual. Much of the year's "
                  "satisfaction tends to come from a home, a friendship or a "
                  "promise that has been looked after.",
        year_helps="Talk once a season about who does what at home, before "
                   "anybody is annoyed.",
        month="Give time to home and family.",
    ),
    7: NumberText(
        planet="Ketu", pages="55 and 56",
        colours="pale green, white and yellow",
        words="thoughtful, independent, curious",
        book="Seven is linked with Ketu in India and with Neptune in Cheiro's "
             "book. People of this number are described there as independent, "
             "original and thoughtful. They often enjoy travel, books and "
             "ideas, and may care less about material things.",
        day="You may need time alone in the way others need company. A book, a "
            "journey or a long look out of the window can give you more than "
            "a full evening, and you often understand a thing days later, all "
            "at once.",
        edge="Others may read your distance as coolness. Practical matters "
             "such as bills and calls can wait too long, because the thought "
             "in your head seems more real than they are.",
        helps=("Give practical matters a fixed hour each week.",
               "Tell people that you are thinking, so they need not wonder."),
        wish="to understand, to be alone at times and to look deeper",
        path="As a direction in life, seven is read as learning to trust your "
             "own quiet judgement. You may come to things late and then know "
             "them better than those who were early.",
        tone="A name with the number seven is read as calm and a little "
             "mysterious. It suggests somebody who thinks before speaking.",
        company="Somebody of number seven may bring depth and quiet. They do "
                "not need small talk, and they like it when silence is not "
                "treated as a problem.",
        year="A year that suits study, quiet and finishing things well. A "
             "slower pace may feel right.",
        year_more="You might see fewer people and learn more from each. What "
                  "looks like standing still is often the year in which a "
                  "skill becomes your own.",
        year_helps="Choose one subject and one good book about it, and stay "
                   "with both for the whole year.",
        month="Read, think and rest.",
    ),
    8: NumberText(
        planet="Saturn", pages="58 to 60",
        colours="dark grey, dark blue, purple and black",
        words="deep, persistent, serious",
        book="Eight is linked with Saturn. Cheiro describes people of this "
             "number as deep, strong in character and persistent in any cause. "
             "They can seem reserved from outside, though he notes that they "
             "often have a warm heart.",
        day="You may be the person who is still there when the others have "
            "gone home. Quick success makes you a little suspicious, and what "
            "you have built slowly tends to stay built.",
        edge="People may not see how much you feel, because you seldom show "
             "it. You can also carry a duty long after it has stopped being "
             "yours. Putting it down is allowed.",
        helps=("Tell one person each week that you value them, in words.",
               "Look over your duties once a year, and hand one back."),
        wish="to build something solid and to see it through",
        path="As a direction in life, eight is read as learning to use "
             "strength with patience. Results may come later than for others, "
             "and they often rest on firmer ground.",
        tone="A name with the number eight is read as serious and solid. It "
             "suggests somebody who keeps going.",
        company="Somebody of number eight may bring patience and staying "
                "power. They promise little and do a lot, and they like it "
                "when their quiet effort is noticed.",
        year="A year that suits organised work and practical goals. Good "
             "judgement and tact can help.",
        year_more="It is read as a harvest year for effort of the earlier "
                  "ones, and as a year of plain accounts. Clear agreements "
                  "with people tend to matter more than speed.",
        year_helps="Name one practical goal, split it into four parts, and "
                   "give a season to each.",
        month="Organise and decide.",
    ),
    9: NumberText(
        planet="Mars", pages="64 to 66",
        colours="red, crimson, rose and pink",
        words="courageous, energetic, organising",
        book="Nine is linked with Mars. Cheiro describes people of this number "
             "as brave, strong willed and good at organising. They often get "
             "there through effort, and a pause before acting can help when "
             "they feel impatient.",
        day="You may feel best when there is something to do and somebody to "
            "do it for. Obstacles tend to wake you up, and in a muddle you are "
            "often the one who says who does what.",
        edge="The engine can start before the road is clear. Contradiction may "
             "feel like an attack, above all at home, where nobody else has "
             "put on armour.",
        helps=("Count to nine before you answer a message that annoys you.",
               "Give your energy a regular outlet, such as a sport or a long "
               "walk."),
        wish="to act, to protect and to win an honest contest",
        path="As a direction in life, nine is read as learning to fight for "
             "something larger than yourself. Courage may be asked of you more "
             "than once, and generosity after the victory too.",
        tone="A name with the number nine is read as bold and energetic. It "
             "suggests somebody who takes action.",
        company="Somebody of number nine may bring courage and drive. They "
                "stand beside you when things get difficult, and they like a "
                "straight answer better than a polite one.",
        year="A year that suits finishing, sharing and letting go of what is "
             "complete. It can clear the way for a new cycle.",
        year_more="Cupboards, projects and old grudges all belong to it. You "
                  "may find that several things end by themselves once you "
                  "stop holding them up.",
        year_helps="Make a list of what is really finished, and close one item "
                   "a month.",
        month="Finish and share.",
    ),
}

# The number of a business or shop name, in place of NumberText.tone, which
# speaks of a person. Our own words after Cheiro's short descriptions.
BUSINESS_TONES = {
    1: "A name with the number one is read as clear and upright. On a "
       "signboard it suggests a firm that knows what it offers.",
    2: "A name with the number two is read as soft and friendly. On a "
       "signboard it suggests a place where customers feel at ease.",
    3: "A name with the number three is read as orderly and confident. On a "
       "signboard it suggests a firm that keeps its appointments.",
    4: "A name with the number four is read as unusual and independent. On a "
       "signboard it suggests a firm that does things its own way.",
    5: "A name with the number five is read as light and easy to remember. "
       "On a signboard it suggests a lively place with many kinds of "
       "customers.",
    6: "A name with the number six is read as warm and pleasant. On a "
       "signboard it suggests a place that customers like to come back to.",
    7: "A name with the number seven is read as calm and a little "
       "mysterious. On a signboard it suggests a firm with special "
       "knowledge.",
    8: "A name with the number eight is read as serious and solid. On a "
       "signboard it suggests a firm that has been there for years.",
    9: "A name with the number nine is read as bold and energetic. On a "
       "signboard it suggests a firm that gets things done quickly.",
}


# --- Numerology: the compound numbers --------------------------------------

class CompoundText(NamedTuple):
    """What one of the numbers from 10 to 52 is said to mean."""

    picture: str  # the old picture name, only where it is a calm one
    title: str
    text: str


# Cheiro, chapter XIII, pages 80 to 85, in our own calm words. Numbers that he
# gives the same meaning are in SAME_COMPOUND below.
COMPOUNDS = {
    10: CompoundText(
        "Wheel of Fortune", "Confidence and change",
        "A number of confidence, faith and plans that can be carried out. It "
        "speaks of ups and downs, with much depending on what the person "
        "wants.",
    ),
    11: CompoundText(
        "", "Patience with other views",
        "A number of two strong sides that may pull in different directions. "
        "It suggests patience, clear agreements and checking things for "
        "oneself.",
    ),
    12: CompoundText(
        "", "Giving with balance",
        "A number of giving much to the plans of others. It suggests keeping "
        "time and space for one's own plans too.",
    ),
    13: CompoundText(
        "", "Change and renewal",
        "A number of changing plans and places. Cheiro writes that it is not "
        "as unfavourable as people think, and that power can come from "
        "understanding it.",
    ),
    14: CompoundText(
        "", "Movement and exchange",
        "A number of movement, people and dealings. Cheiro links it with "
        "change in business, and it suggests care before relying on others.",
    ),
    15: CompoundText(
        "", "Charm and expression",
        "A number of eloquence, music, art and personal charm. Cheiro links it "
        "with receiving help and favours from others.",
    ),
    16: CompoundText(
        "", "Flexible plans",
        "A number that suggests planning early and keeping a second way open. "
        "It can be read as a call to build on firm ground.",
    ),
    17: CompoundText(
        "Star of the Magi", "Peace and lasting work",
        "A number of peace and goodwill. Cheiro links it with rising above "
        "hard times and with a name that is remembered.",
    ),
    18: CompoundText(
        "", "Calm in discussion",
        "A number in which material wishes and inner values may pull apart. It "
        "suggests calm words, above all within the family.",
    ),
    19: CompoundText(
        "The Sun", "Joy and esteem",
        "A bright number that Cheiro links with happiness, esteem, honour and "
        "plans that go well.",
    ),
    20: CompoundText(
        "The Awakening", "A new purpose",
        "A number of new purpose, new plans and a call to act. It can ask for "
        "patience, and it speaks more of meaning than of money.",
    ),
    21: CompoundText(
        "Crown of the Magi", "Steady progress",
        "A number of progress, recognition and success that tends to come "
        "after long effort.",
    ),
    22: CompoundText(
        "", "Dreams and clear sight",
        "A number of good nature and big dreams. It suggests checking facts "
        "for oneself and not leaning too much on the opinions of others.",
    ),
    23: CompoundText(
        "Royal Star of the Lion", "Support from others",
        "A number that Cheiro links with success, help from senior people and "
        "good support for plans.",
    ),
    24: CompoundText(
        "", "Helpful company",
        "A number that Cheiro links with help from people of standing, and "
        "with gain through affection and good company.",
    ),
    25: CompoundText(
        "", "Strength through experience",
        "A number of strength that comes from experience and from watching "
        "people and things closely. The early part may ask for more effort.",
    ),
    26: CompoundText(
        "", "Careful partnership",
        "A number about working with others. It suggests choosing partners "
        "with care, reading the terms and weighing advice.",
    ),
    27: CompoundText(
        "The Sceptre", "Ideas that bear fruit",
        "A number of authority and creative thinking. Cheiro suggests that "
        "people with this number carry out their own ideas.",
    ),
    28: CompoundText(
        "", "Promise and preparation",
        "A number of great promise with mixed signs. It suggests saving, "
        "planning ahead and putting agreements in writing.",
    ),
    29: CompoundText(
        "", "Trust built slowly",
        "A number that can bring uncertain moments with people. It suggests "
        "building trust step by step and staying true to oneself.",
    ),
    30: CompoundText(
        "", "The thinker",
        "A number of thought and looking back. Cheiro calls it neither good "
        "nor bad, because it depends on what the person wants from it.",
    ),
    31: CompoundText(
        "", "The quiet worker",
        "A number of quiet thought and of people who are content on their own. "
        "It can suit independent work, and time with others may balance it.",
    ),
    32: CompoundText(
        "", "Own judgement",
        "A number of communication and of bringing people together. Cheiro "
        "calls it favourable when the person holds to their own judgement.",
    ),
    37: CompoundText(
        "", "Friendship and partnership",
        "A number that Cheiro links with good friendships, affection and "
        "partnerships of all kinds.",
    ),
    43: CompoundText(
        "", "Starting afresh",
        "A number of big changes and of plans that may need several tries. It "
        "suggests patience and small steps.",
    ),
    51: CompoundText(
        "", "The leader's energy",
        "A number of strong energy and quick progress. Cheiro links it with "
        "leaders of a cause, and it suggests tact with rivals.",
    ),
}

# These have the meaning of another number (Cheiro, pages 84 and 85).
SAME_COMPOUND = {
    33: 24, 34: 25, 35: 26, 36: 27, 38: 29, 39: 30, 40: 31, 41: 32, 42: 24,
    44: 26, 45: 27, 46: 37, 47: 29, 48: 30, 49: 31, 50: 32, 52: 43,
}


def compound_text(number: int) -> CompoundText | None:
    """Takes a total. Gives its meaning, or None below 10 and above 52."""
    number = SAME_COMPOUND.get(number, number)
    return COMPOUNDS.get(number)


# The texts of COMPOUNDS that speak of a person or a family, in the words of a
# business or shop name. Our own words after the same pages of Cheiro.
BUSINESS_COMPOUND_TEXTS = {
    18: "A number in which material wishes and inner values may pull apart. "
        "It suggests calm words with partners and customers.",
    27: "A number of authority and creative thinking. Cheiro's reading "
        "suggests that a firm with this number does best with its own ideas.",
    31: "A number of quiet thought and independent work. For a firm it can "
        "suit specialist work, and regular contact with customers may "
        "balance it.",
}


def business_compound_text(number: int) -> CompoundText | None:
    """Takes the total of a business name. Gives its meaning as
    compound_text does, in the words of a business: no family, and "the
    owner" where Cheiro speaks of the person.
    """
    compound = compound_text(number)
    if compound is None:
        return None
    number = SAME_COMPOUND.get(number, number)
    text = BUSINESS_COMPOUND_TEXTS.get(number, compound.text)
    return compound._replace(text=text.replace("the person", "the owner"))


# --- Numerology: two numbers side by side ----------------------------------

# How the birth number and the number of the full date get on.
TOGETHER = {
    "same": "Both numbers are the same, so nothing inside you argues about the "
            "direction. What you are and what you are read as growing into "
            "point the same way. The other side of it is that there is no "
            "natural counterweight, so friends of other numbers can do you "
            "good.",
    "friendly": "In this table the two are friendly. They tend to help each "
                "other: the first gives the manner, the second the direction, "
                "and you may hardly notice where one ends.",
    "neutral": "In this table the two are neutral. They neither help nor "
               "disturb each other, so you may feel like two people on "
               "different days, and both of them are you.",
    "less": "In this table the two match less. That is often felt as two "
            "wishes at once. Many people with such a pair become good at "
            "switching, because they have practised it all their lives.",
}
