"""Rahu and Ketu: the word tables of the report, and its topic.

What is classical and what is modern:

- Reading Ketu's end of the axis as "what comes easily" and Rahu's end as "what
  you are learning" is a MODERN reading. The old books that were read for this
  project do not have it. It became known through Western astrologers of the
  20th century (Dane Rudhyar, Martin Schulman). HOUSE_AXES, SIGN_AXES, the
  tables for D9 and for the seasons are our own words for this idea.
- What Rahu and Ketu do in a house leans on Phaladeepika 8.25-33.
- Rahu and Ketu give the results of the planet they join (Brihat Parashara Hora
  Shastra 34.16): RAHU_WITH and KETU_WITH.
- The Atmakaraka and the Karakamsha are classical (Brihat Parashara Hora
  Shastra 32 and 33). A meaning for each planet as Atmakaraka is our wording,
  from what the planet stands for (Phaladeepika 2.1-7).

Never write here that a past life is a fact.
"""

from typing import NamedTuple

from ...chart_rules import LIFE_AREAS
from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from ..timing_words import WindowNames
from .questions import TALKS


class HouseAxis(NamedTuple):
    """Rahu in one house and Ketu in the opposite one: the side of life."""

    theme: str  # goes on after "Your story runs"
    easy: str  # Ketu's house: what comes easily
    learning: str  # Rahu's house: what you are learning
    pattern: str  # the pattern that repeats
    daily: str  # how it shows in daily life
    balance: str  # both ends together
    helps: tuple[str, str]
    people: str  # people who balance the axis: "people who ..."
    people_why: str
    setting: str  # a setting that balances the axis
    setting_why: str


class SignAxis(NamedTuple):
    """Rahu in one sign and Ketu in the opposite one: the manner."""

    theme: str  # goes on after "from" in "The manner changes"
    old_way: str  # Ketu's sign: how you act without thinking
    new_way: str  # Rahu's sign: the manner you are trying out
    pattern: str  # the pattern that repeats
    daily: str  # how it shows in daily life
    balance: str  # both ends together
    helps: tuple[str, str]
    learn: str  # a way of learning
    learn_why: str


# The key is Rahu's house. Ketu is always in the house opposite to it.
HOUSE_AXES = {
    1: HouseAxis(
        theme="from other people's wishes to a voice of your own",
        easy=(
            "The seventh house is the other person: partner, client, the one "
            "across the table. With Ketu there, you tend to read people "
            "quickly and fit yourself around them without being asked. You "
            "often know which restaurant your friend wants before the friend "
            "does. Compromise costs you little, so little that you may not "
            "notice you are doing it."
        ),
        learning=(
            "The first house is you: your name, your face, your own yes and "
            "no. Rahu makes this the new country. To say what you want, "
            "before anyone else has spoken, can feel rude and thrilling at "
            "the same time. You may try on several versions of yourself, and "
            "each one teaches you something about the person underneath."
        ),
        pattern=(
            "The pattern often goes like this. You meet someone, adjust a "
            "little, then a little more, until the shared life fits them "
            "perfectly. One day you feel like a guest in it and pull away, "
            "which surprises everybody. Later it begins again with another "
            "person, a new boss or a business partner."
        ),
        daily=(
            "On an ordinary day it may be small. You say \"anything is fine\" "
            "when lunch is ordered. You rewrite a message three times so that "
            "nobody could mind it. A decision that is yours alone, such as a "
            "haircut or a course, waits until somebody approves."
        ),
        balance=(
            "The aim is not to push others away. Your feeling for people is "
            "real, and Rahu's end grows best when it uses it. A clear \"I "
            "would like this\", said early and kindly, tends to keep a bond "
            "alive longer than ten silent favours."
        ),
        helps=(
            "Once a day, answer a small question with your real preference "
            "before you hear anyone else's.",
            "Keep one evening a week that belongs to your own plan, and "
            "protect it as you would protect a friend's.",
        ),
        people="people who ask for your opinion and then wait for it",
        people_why=(
            "Ketu in your 7th house gives way early, so a patient question "
            "leaves room for your 1st house"
        ),
        setting="a project with your own name on it, however small",
        setting_why="Rahu in the 1st house learns by being visible",
    ),
    2: HouseAxis(
        theme="from other people's storms to something steady of your own",
        easy=(
            "The eighth house holds what is hidden, shared or suddenly "
            "changed. Ketu there often makes you calm where others lose their "
            "footing. You may know how to handle a family secret, a tangled "
            "contract or a project that everyone else has given up. People "
            "hand you their keys and their confessions, and you seldom ask "
            "why."
        ),
        learning=(
            "The second house is what you keep: savings, food on the table, "
            "your word. Rahu gives it an unusual shine. Slow, plain building "
            "is the lesson here, the kind where nothing happens except that "
            "the amount is a little larger than last month. Speaking simply "
            "about money, and about what you are worth, belongs to it too."
        ),
        pattern=(
            "A typical round may begin with calm. Things are in order, and "
            "after a while the calm feels like boredom. Then somebody's "
            "emergency appears, you give your time, your savings or your "
            "sleep to it, and you are brilliant. When it is over, your own "
            "basket is empty and the building starts again from the first "
            "brick."
        ),
        daily=(
            "You may know a friend's finances better than your own. The "
            "savings plan gets postponed because something more urgent came "
            "up. At dinner you might hold back the sentence that matters and "
            "later say it too sharply, or tell a secret to fill a silence."
        ),
        balance=(
            "Your steadiness in a storm is a gift, and nobody asks you to "
            "lose it. Rahu's end simply adds a floor under it. Someone with "
            "regular savings, simple words and a full kitchen can help others "
            "in their hard weeks without being emptied by them."
        ),
        helps=(
            "Move a small fixed amount to savings on the day money arrives, "
            "before anyone can tell you a story.",
            "Decide in advance how many hours or rupees a rescue may take, "
            "and tell the other person kindly.",
        ),
        people="people with plain habits who talk about money without drama",
        people_why=(
            "Ketu in your 8th house is used to upheaval, and calm company "
            "shows your 2nd house how steadiness looks"
        ),
        setting="a kitchen, a garden or a trade where things grow slowly",
        setting_why="Rahu in the 2nd house learns from what can be kept",
    ),
    3: HouseAxis(
        theme="from the big idea to your own daily effort",
        easy=(
            "The ninth house is belief, teachers and the far view. Ketu there "
            "often lets you grasp the meaning of a thing before its details. "
            "A moral question may be clear to you at once, and you can live "
            "with few certainties. Because the summit is in sight, the path "
            "up to it sometimes seems hardly worth describing."
        ),
        learning=(
            "The third house is the hand, the pen, the neighbour and the "
            "short road. Rahu draws you to practice. You learn by doing a "
            "thing badly, then less badly, and by telling people about it in "
            "simple words. Courage in this house is not grand. It is the "
            "tenth phone call after nine without an answer."
        ),
        pattern=(
            "The repeating scene may be this one. You see the whole plan, "
            "explain it with fire, and everybody is impressed. Then come the "
            "emails, the drafts and the rehearsals, and the idea loses its "
            "colour. A new and even larger vision arrives just in time to "
            "excuse you from finishing the last one."
        ),
        daily=(
            "Perhaps you own courses that stop at lesson four. You may answer "
            "a simple question with a philosophy, or correct a friend's "
            "opinion when a short \"how was your day\" was wanted. Messages "
            "wait, since a proper reply seems to need a proper mood."
        ),
        balance=(
            "A wide view without steps stays a dream, and steps without a "
            "view become a treadmill. You already have the view. When you "
            "tie it to one small skill that you repeat every day, the two "
            "ends start to feed each other, and people can finally see what "
            "you meant."
        ),
        helps=(
            "Cut the big idea into pieces of twenty minutes, and do one piece "
            "before talking about it.",
            "Explain your plan to a ten year old neighbour, or as if to one, "
            "until no difficult word is left.",
        ),
        people="people who practise something every day and laugh at mistakes",
        people_why=(
            "Ketu in your 9th house knows the goal, while your 3rd house "
            "picks up the habit of trying"
        ),
        setting="a workshop, a writing group or a local team",
        setting_why="Rahu in the 3rd house learns through hands and messages",
    ),
    4: HouseAxis(
        theme="from public duty to a place where you can rest",
        easy=(
            "The tenth house is the visible role: work, rank, duty. With Ketu "
            "there, you may step into responsibility as if you had done it "
            "before. Others argue about who is in charge, and you are already "
            "doing the job. Titles do not warm you much, which is why you can "
            "be trusted with them."
        ),
        learning=(
            "The fourth house is the inner room: home, rest, the people who "
            "know you without your title. Rahu makes it attractive and a "
            "little strange. How does one sit in a room with nothing to "
            "achieve? What kind of home do you want, apart from the one that "
            "looks right? These are real questions for you, and they tend to "
            "take years."
        ),
        pattern=(
            "The pattern often has two acts. In the first you are needed "
            "outside, and the private side waits: the shelf, the visit, the "
            "holiday. In the second the longing for a home grows so strong "
            "that you want to change everything at once, a new flat, a new "
            "town. Then duty calls, and the boxes stay half unpacked."
        ),
        daily=(
            "Work messages may be answered from the sofa. You can organise an "
            "event for a hundred people, yet forget to ask at home who wants "
            "tea. When somebody asks how you feel, you might report what you "
            "have done today."
        ),
        balance=(
            "Nobody needs you to give up your place in the world. It becomes "
            "lighter when there is a door behind which you do not perform. A "
            "person who has slept well, eaten at their own table and been "
            "teased by someone who loves them tends to lead better the next "
            "morning."
        ),
        helps=(
            "Choose an hour after which the working day is over, and let one "
            "person at home or a friend remind you of it.",
            "Finish one corner of your home completely, so that your eyes "
            "have a place to rest.",
        ),
        people="people who are not impressed by your job and like your company",
        people_why=(
            "Ketu in your 10th house can do without applause, and your 4th "
            "house learns what closeness is"
        ),
        setting="a home base with fixed habits, near trees or old friends",
        setting_why="Rahu in the 4th house learns by settling down",
    ),
    5: HouseAxis(
        theme="from the wishes of the group to something you create yourself",
        easy=(
            "The eleventh house is the network: friends, groups, shared aims "
            "and gains. Ketu there often means that contacts come without "
            "chasing. You can sit at almost any table, and you sense what a "
            "group wants before it has voted. A big crowd may tire you after "
            "a while, yet blending in is easy, because there nobody looks too "
            "closely."
        ),
        learning=(
            "The fifth house is the stage, the notebook, the game. Rahu wants "
            "you to make something that nobody asked for and to enjoy it. "
            "That includes showing it while it is imperfect, and saying out "
            "loud that you are proud. Play is serious here. So is romance, "
            "where you may practise being chosen for yourself and not for "
            "your usefulness."
        ),
        pattern=(
            "It may return in this form. You put a clever idea into a team, "
            "the team carries it off, and you shrug. Years later you find "
            "that your best work stands under other names. Then comes a burst "
            "of wanting to shine, perhaps with a risky bet or a dramatic "
            "crush, and after it you slip back into the crowd."
        ),
        daily=(
            "In the group chat you might collect opinions for an hour when "
            "you knew the answer at the start. A drawing, a song or a "
            "business idea lies in a drawer because it is \"only a hobby\". "
            "You may find it easier to applaud than to bow."
        ),
        balance=(
            "The group is your soil and the creation is your plant. Friends "
            "who cheer, test and share are useful, as long as they do not "
            "choose the seed. You tend to do well when you make the thing "
            "alone first and bring it to the many afterwards."
        ),
        helps=(
            "Give one private project a fixed hour in the week, and tell no "
            "group about it until it has a shape.",
            "When praise comes, say \"thank you, I enjoyed making it\", and "
            "stop there.",
        ),
        people="people who make things and show their unfinished work",
        people_why=(
            "Ketu in your 11th house blends in, and makers give your 5th "
            "house the courage to stand out"
        ),
        setting="a studio, a stage, a classroom or a place to play",
        setting_why="Rahu in the 5th house learns by creating and enjoying",
    ),
    6: HouseAxis(
        theme="from drifting and dreaming to useful daily work",
        easy=(
            "The twelfth house is the quiet shore: sleep, solitude, distance, "
            "imagination. Ketu feels at home there, and so do you. An empty "
            "afternoon does not frighten you. You may find peace in places "
            "where others reach for the phone, and you often understand "
            "people who have fallen out of step with the world."
        ),
        learning=(
            "The sixth house is the working day with its lists, rivals, "
            "repairs and small victories. Rahu sharpens your appetite for it. "
            "You learn that order can be a kind of kindness, that a fair "
            "contest does not harm you, and that one solved problem at eleven "
            "in the morning can lift a whole mood. Phaladeepika sees gain "
            "through competition here."
        ),
        pattern=(
            "The wheel may turn between fog and frenzy. For a time you let "
            "things float, and the post, the bills and the promises float "
            "too. Then it all arrives on one day. You fight heroically, win, "
            "feel used up and float away again. The dream was never the "
            "problem. The missing part is the dull middle, a little every "
            "day."
        ),
        daily=(
            "You may start the morning with no plan and reach the evening "
            "tired, unable to say from what. An unpleasant letter can lie "
            "unopened for a week. At the same time you might be the one who "
            "stays late to help a colleague nobody else noticed."
        ),
        balance=(
            "Quiet is your well, and work is the bucket. Without the well you "
            "grow hard, and without the bucket the water reaches no one. Two "
            "or three fixed habits, kept small enough to survive a bad day, "
            "tend to protect your dreams better than any escape."
        ),
        helps=(
            "Begin with the task you would most like to avoid, for fifteen "
            "minutes only, before the day gets loud.",
            "Keep a quiet half hour in the plan as well, so that rest is a "
            "choice and not a hiding place.",
        ),
        people="people who keep their word in small things and stay cheerful",
        people_why=(
            "Ketu in your 12th house tends to drift, and reliable company "
            "gives your 6th house a rhythm"
        ),
        setting="a place of service with clear tasks, such as a help desk",
        setting_why="Rahu in the 6th house learns by solving real problems",
    ),
    7: HouseAxis(
        theme="from doing it all alone to real partnership",
        easy=(
            "The first house is your own person, and Ketu there makes you "
            "oddly complete by yourself. You may travel, decide and even "
            "celebrate alone without missing much. Pressure from outside "
            "slides off. You tend to know who you are, or at least you have "
            "stopped asking, and that calm can be felt."
        ),
        learning=(
            "The seventh house is the mirror across the table. Rahu makes "
            "other people fascinating: partners, clients, rivals who turn "
            "into friends. The lesson is to let someone count. That means "
            "asking before deciding, staying in the room during a "
            "disagreement and finding out that half of a shared plan can be "
            "more than the whole of your own."
        ),
        pattern=(
            "You might recognise this round. Somebody fascinates you, often "
            "a person from quite another world. You come very close, very "
            "fast. As soon as they want a say in your days, the old "
            "independence wakes up, and you go silent or simply do it your "
            "way. They leave, or you do, and solitude feels right until the "
            "next fascination."
        ),
        daily=(
            "You may book the tickets and mention it afterwards. Help is "
            "refused before it is fully offered. In a team you could carry "
            "the heavy end alone, and then wonder why the others stand "
            "around."
        ),
        balance=(
            "Independence is the ground you stand on, and it is what makes "
            "you interesting as a partner. It becomes a wall only when nobody "
            "may enter. Two people who could both live alone, and who ask "
            "each other anyway, are a good picture of your axis in balance."
        ),
        helps=(
            "Before a decision that touches someone else, ask \"how would "
            "that be for you\" and leave a pause.",
            "Accept one offer of help each week, even for a thing you can do "
            "better yourself.",
        ),
        people="people who stay friendly while they disagree with you",
        people_why=(
            "Ketu in your 1st house walks off easily, and a calm partner "
            "gives your 7th house a reason to stay"
        ),
        setting="work in pairs, a practice for two or contact with clients",
        setting_why="Rahu in the 7th house learns from the other person",
    ),
    8: HouseAxis(
        theme="from holding on tightly to trusting change",
        easy=(
            "The second house is your own store: what you own, eat, say and "
            "hold dear. Ketu there keeps it simple. You tend to know how much "
            "is enough, and you can live from a small suitcase. Your values "
            "were settled early. Nobody has to explain to you that a thing is "
            "only a thing."
        ),
        learning=(
            "The eighth house is the part of life that cannot be counted in "
            "advance: shared money, deep trust, endings that clear the "
            "ground. Rahu pulls you towards what lies under the surface. You "
            "are learning to open your books and your heart to another "
            "person, to ask the awkward question, and to let a chapter end "
            "when it is over."
        ),
        pattern=(
            "The story may repeat itself as a closed hand. You keep your "
            "affairs separate and plain, and feel safe. Then something calls "
            "for trust: a joint plan, a deep bond, a change nobody ordered. "
            "You hold back until the pressure is high, and then you leap, "
            "with everything, in one night. Afterwards you close the hand "
            "more firmly than before."
        ),
        daily=(
            "You might change the subject when a talk becomes personal, or "
            "answer \"all fine\" too fast. A joint account or a common plan "
            "is to be discussed next month, always next month. On the "
            "other side, a mystery series or a family secret can keep you "
            "awake until two."
        ),
        balance=(
            "Your simple values are an anchor, and an anchor is most useful "
            "on a ship that sails. Change tends to frighten you less when you "
            "take what matters along. Trust in small portions, with clear "
            "words on paper where money is shared, suits both ends."
        ),
        helps=(
            "Tell one trusted person something true that you would normally "
            "keep to yourself, and notice that the sky stays up.",
            "When a thing has ended, mark it: return the key, close the file, "
            "thank the people.",
        ),
        people="people who can keep a secret and can also speak about feelings",
        people_why=(
            "Ketu in your 2nd house keeps things to itself, and depth in "
            "others invites your 8th house to open"
        ),
        setting="research, repair, or any team that shares risk openly",
        setting_why="Rahu in the 8th house learns by looking beneath things",
    ),
    9: HouseAxis(
        theme="from clever effort to a larger meaning",
        easy=(
            "The third house is skill, nerve and the quick message. Ketu "
            "there often puts ability into your hands. You may pick up a "
            "tool, an app or an instrument and simply use it. Courage comes "
            "without speeches. Phaladeepika speaks of strength and a good "
            "name through effort in this place."
        ),
        learning=(
            "The ninth house asks what it is all for. Rahu sends you after "
            "teachers, far places and ideas that are larger than the next "
            "task. You may question the faith or the rules you grew up with, "
            "partly to see if they hold. Learning to be a student again, "
            "openly and for years, is the heart of it."
        ),
        pattern=(
            "Perhaps the loop looks like this. You solve what is in front of "
            "you, then the next thing, and you are good at it. After some "
            "years the busy days feel like running on the spot. A grand "
            "answer appears, a teacher, a country, a movement, and you throw "
            "yourself into it. The first crack in the teacher sends you back "
            "to your tools, a little more doubtful each time."
        ),
        daily=(
            "Ten tabs are open, each with a half-read article. You may fix a "
            "neighbour's router in minutes and then spend the evening asking "
            "yourself whether you are in the right profession. Arguments "
            "about opinions can end in a joke, because the real question "
            "would take too long."
        ),
        balance=(
            "Skill gives your search honest feet. A belief that you can "
            "practise on a Tuesday is worth more to you than a beautiful "
            "theory, and a skill that serves something you believe in stops "
            "being a trick. Keep the hands busy while the question stays "
            "open."
        ),
        helps=(
            "Choose one serious book or course, and stay with it to the last "
            "page before you judge it.",
            "Ask of each large task: whom does this serve, and would I still "
            "do it if nobody clapped?",
        ),
        people="teachers and travellers who admit what they do not know",
        people_why=(
            "Ketu in your 3rd house is quick, and honest teachers slow you "
            "down enough for your 9th house to learn"
        ),
        setting="a university, a long journey or a circle that reads together",
        setting_why="Rahu in the 9th house learns by widening the view",
    ),
    10: HouseAxis(
        theme="from the safety of home to a place in public view",
        easy=(
            "The fourth house is the private room, and with Ketu there you "
            "carry it inside you. You may be content with few comforts, and a "
            "quiet evening restores you. Phaladeepika adds that home can be "
            "away from the place of birth. People who need shelter often find "
            "it with you, even if you do not call it that."
        ),
        learning=(
            "The tenth house is the rooftop, where everybody can see you. "
            "Rahu wants a role, a name, a piece of work that stands in the "
            "open. The lesson is to be measured and not melt. You learn to "
            "speak to seniors, to carry a decision with your signature under "
            "it, and to let strangers have an opinion about you."
        ),
        pattern=(
            "The same choice may come back in new clothes. An offer appears "
            "that would make you visible. You feel the pull, and then home, "
            "mood or family circumstances supply a good reason to wait. Later "
            "you watch someone less able stand on that spot. The ambition, "
            "kept indoors too long, can then break out in one hurried jump."
        ),
        daily=(
            "You may do the work and let another person present it. A phone "
            "call to an important office is put off until after lunch, then "
            "until Monday. Yet a chance remark about your abilities from "
            "somebody senior can stay with you for weeks."
        ),
        balance=(
            "The inner room is what keeps your public role human. You do not "
            "have a choice between warmth and success here. Rather, the one "
            "who can go home and take the uniform off tends to last longer on "
            "the rooftop than the one who lives there."
        ),
        helps=(
            "Once a month, put your name on something that people outside "
            "your circle can see.",
            "Plan the quiet evening after a public day in advance, so that "
            "the visible part has a soft landing.",
        ),
        people="people with experience in public roles who speak plainly",
        people_why=(
            "Ketu in your 4th house prefers the back room, and a seasoned "
            "guide shows your 10th house how visibility works"
        ),
        setting="a role with a title, a counter, a microphone or an office",
        setting_why="Rahu in the 10th house learns by carrying a public task",
    ),
    11: HouseAxis(
        theme="from a private talent to aims you share with many",
        easy=(
            "The fifth house is talent, study and play. Ketu there often "
            "gives a gift that arrived without much practice: a feel for "
            "numbers, words, music or strategy. You may understand a thing in "
            "one flash and lose interest the moment it is understood. What "
            "you create has its own stamp, whether you want it or not."
        ),
        learning=(
            "The eleventh house is the wide circle: friends, users, "
            "communities, results that reach beyond you. Rahu does well here "
            "in the old books. You are learning to put the talent into a "
            "larger pot, to work for an aim that is not your own idea, and to "
            "accept that a good thing may grow through people you have never "
            "met."
        ),
        pattern=(
            "It might go round like this. You make something special and want "
            "it admired in the right way. The group changes it, shares it or "
            "ignores it, and you feel misunderstood. So you retreat with your "
            "gift, polish it alone and miss the people. Then a new circle "
            "promises to be the one that finally sees you."
        ),
        daily=(
            "In a meeting you may wait for the perfect moment to present your "
            "idea, while three average ones are accepted. You could answer a "
            "friend's news with your own better story. An invitation to a "
            "group feels tiring until you are there, and then you stay the "
            "longest."
        ),
        balance=(
            "The wide circle does not swallow your talent, it gives it work. "
            "A song needs listeners and a formula needs engineers. You keep "
            "the freedom to create alone in the morning. In the afternoon, "
            "let others use, bend and even improve what you made."
        ),
        helps=(
            "Offer your skill to a group for one clear task, and let the "
            "group decide how to use it.",
            "Follow up with two new contacts after every event, with a short "
            "and ordinary message.",
        ),
        people="people who build things together and share the credit",
        people_why=(
            "Ketu in your 5th house works alone, and generous teams show your "
            "11th house what many hands can do"
        ),
        setting="a community, an online project or a large network",
        setting_why="Rahu in the 11th house learns through shared aims",
    ),
    12: HouseAxis(
        theme="from constant duty to rest, distance and letting go",
        easy=(
            "The sixth house is work, order and opposition, and the old books "
            "praise Ketu there. You tend to see the fault in a system at "
            "once. Rivals do not impress you. While others discuss who is "
            "responsible, you have already repaired it, and you may be known "
            "as the person to call when something is stuck."
        ),
        learning=(
            "The twelfth house is the far shore, where nothing is counted. "
            "Rahu draws you to foreign places, silence, dreams and giving "
            "without a receipt. You are learning to stop before you are "
            "empty. It may feel like laziness at first. In truth it is a "
            "skill, and like every skill it has beginners."
        ),
        pattern=(
            "The circle often starts with a favour. You solve it, so more "
            "comes, and soon the day is made of other people's repairs. You "
            "complain a little and take the next one. At some point the wish "
            "to disappear becomes huge, and you vanish into a trip, a screen "
            "or a long silence. Back at the desk, everything is waiting, and "
            "you begin to repair."
        ),
        daily=(
            "Your holiday may contain a list. You could tidy a friend's "
            "kitchen while they are still telling their story. At night the "
            "mind goes through tomorrow's errors one by one. A free afternoon "
            "appears, and within ten minutes it has a purpose."
        ),
        balance=(
            "Work is the bank on which your river runs, so keep it. The other "
            "end adds the water. A person who can let a small fault stay a "
            "fault, and who plans their quiet as carefully as their tasks, "
            "tends to solve the large problems better."
        ),
        helps=(
            "Leave one small thing imperfect every day, on purpose, and watch "
            "what happens.",
            "Plan time away early in the year, with no aim except to be "
            "somewhere else.",
        ),
        people="gentle people who like you when you are doing nothing",
        people_why=(
            "Ketu in your 6th house earns its place by work, and such company "
            "lets your 12th house rest"
        ),
        setting="a quiet room, a foreign town, music or time near the sea",
        setting_why="Rahu in the 12th house learns by letting go",
    ),
}

# The key is Rahu's sign, 0 = Aries. Ketu is always in the opposite sign.
SIGN_AXES = {
    0: SignAxis(
        theme="weighing every side to one honest decision",
        old_way=(
            "Libra is your practised manner. You hear both sides, soften the "
            "wording and find the sentence that everyone can sign. Good taste "
            "and fairness sit in you like grammar. What is missing is often "
            "the last step, the one where somebody has to choose."
        ),
        new_way=(
            "Aries goes first and thinks on the way. Rahu in this sign wants "
            "you to risk a clear start: the first offer, the direct question, "
            "the plain no. The early attempts may come out louder than "
            "planned. That is how a new manner sounds before it finds its "
            "volume."
        ),
        pattern=(
            "You may smile and agree for so long that the final no arrives "
            "as an explosion. Others then see the temper and miss the hundred "
            "quiet concessions that came before it."
        ),
        daily=(
            "Choosing a phone can take six weeks and a table of advantages. "
            "Then you grab one in a passing sale because you are tired of the "
            "table."
        ),
        balance=(
            "Let Libra ask \"is it fair\" once, and let Aries answer by "
            "evening. Speed with good manners is a rare mixture, and you have "
            "the parts for it."
        ),
        helps=(
            "Give small choices a limit of two minutes.",
            "Say your no in the first week, while it is still a quiet one.",
        ),
        learn="short trials: start, stumble, correct, start again",
        learn_why="Rahu in Aries understands a thing by beginning it",
    ),
    1: SignAxis(
        theme="living at high intensity to calm and lasting enjoyment",
        old_way=(
            "Scorpio is the manner you know by heart. You look behind the "
            "curtain, expect a hidden motive and keep your own cards close. "
            "Strong feeling seems normal to you. Where nothing is at stake, "
            "you may start to wonder what is wrong."
        ),
        new_way=(
            "Taurus sits down, tastes the food and stays. Rahu in this sign "
            "makes simple, solid things attractive, sometimes a little too "
            "shiny. You are trying out patience, a regular rhythm and the "
            "thought that a pleasant day does not hide a trap."
        ),
        pattern=(
            "Peace arrives, and you test it. A small suspicion, a sharp "
            "question, a late-night search, and the calm is gone. Afterwards "
            "you long for exactly the quiet that you have just shaken."
        ),
        daily=(
            "You might read a short message five times for its second "
            "meaning. A good meal with someone who has no secrets can feel "
            "dull for an hour and then surprisingly restful."
        ),
        balance=(
            "Depth needs a chair to sit on. Your instinct for the truth can "
            "stay, while the body learns that most evenings are only "
            "evenings. Things you can touch, cook, plant or repair are good "
            "teachers."
        ),
        helps=(
            "Enjoy one thing a day slowly, without a screen next to it.",
            "Wait until morning before you act on a suspicion.",
        ),
        learn="slow repetition with the senses: touch it, taste it, build it",
        learn_why="Rahu in Taurus keeps what the body has practised",
    ),
    2: SignAxis(
        theme="having the answer to asking a better question",
        old_way=(
            "Sagittarius speaks through you when you are not paying attention. "
            "You see the principle, put it in one sentence and go on to the "
            "next thing. "
            "Honesty and a wide horizon come free of charge. Detail bores you, "
            "and a fact that does not fit can be waved aside with a good "
            "story."
        ),
        new_way=(
            "Gemini is curious about everything and sure of little. Rahu in "
            "this sign makes you collect voices, languages, apps and odd "
            "facts. You are learning to say \"tell me more\" where you used "
            "to say \"the point is\". Two opinions can live in your head at "
            "once without a fight."
        ),
        pattern=(
            "You may feel sure of a truth, meet someone who knows the details "
            "and feel caught. Then comes the next truth. The repair "
            "each time would have been one modest question at the start."
        ),
        daily=(
            "Somebody describes a problem, and you have the solution before "
            "the second sentence. Later it turns out that they had a "
            "different problem."
        ),
        balance=(
            "Curiosity brings the pieces and conviction gives them a frame. "
            "Keep your sense of direction, and let it be corrected by people "
            "who have read the small print."
        ),
        helps=(
            "Ask two questions before you give one opinion.",
            "Talk once a week with a person who sees the matter differently.",
        ),
        learn="conversation, short texts and many examples",
        learn_why="Rahu in Gemini learns by asking, comparing and naming",
    ),
    3: SignAxis(
        theme="managing everything to feeling and caring",
        old_way=(
            "Capricorn is your default. You plan, carry, postpone the "
            "pleasure and get it done. In difficult weeks people lean on you "
            "like on a wall. A wall, however, is seldom asked how it feels, "
            "and may forget that it has an answer."
        ),
        new_way=(
            "Karka, the sign of the Crab, feels first and manages later. Rahu "
            "in this sign makes closeness fascinating: home cooking, old "
            "songs, being needed and needing. You are learning to show the "
            "soft side before the problem is solved, and to be cared for "
            "without a reason."
        ),
        pattern=(
            "When things get tender, you may become practical. Someone cries, "
            "and you make a list. They feel unheard, you feel unthanked, and "
            "both go to bed early. The same evening can repeat itself with "
            "different people for years."
        ),
        daily=(
            "You could schedule a call with a relative like a meeting, "
            "fifteen minutes, three topics. Then one smell from a kitchen "
            "takes you back twenty years, and the rest of the day is soft."
        ),
        balance=(
            "Structure is a fine thing to give to people you love, as long as "
            "they also get you. The strong wall with a window in it is the "
            "picture to keep. Your sense of duty then protects something warm."
        ),
        helps=(
            "Ask \"do you want help or company\" before you solve anything.",
            "Say once a day how you are, without mentioning a task.",
        ),
        learn="a familiar group, stories and a teacher who cares",
        learn_why="Rahu in Karka remembers what was learned with feeling",
    ),
    4: SignAxis(
        theme="a cool distance to a heart that shows itself",
        old_way=(
            "Aquarius is the seat you take without thinking, a little above "
            "the scene. You see how groups work, treat people as equals and "
            "stay reasonable when feelings run high. The view is excellent "
            "from up there. It can also be a little cold."
        ),
        new_way=(
            "Leo steps into the light and means it. Rahu in this sign gives "
            "you an appetite for being seen, for warmth, play and generous "
            "gestures. You are learning to say \"this matters to me\" without "
            "hiding behind a theory or a joke."
        ),
        pattern=(
            "Often you may stand apart and tell yourself that attention is "
            "silly. Then you do something quite theatrical to get it, feel "
            "embarrassed and return to the back row. The wish was fine. It "
            "only waited too long."
        ),
        daily=(
            "You might give a brilliant speech about fairness in general and "
            "forget a friend's birthday. On stage, at karaoke or with a "
            "puppy, another person appears, and people ask where you have "
            "been hiding."
        ),
        balance=(
            "The clear view keeps the warm heart fair, and the heart gives "
            "the view a reason. You can lead as one among equals, with your "
            "own colour on the jacket."
        ),
        helps=(
            "Praise one person a day by name, for one exact thing.",
            "Share something you made while it still makes you nervous.",
        ),
        learn="performing: show it, hear the response, show it again",
        learn_why="Rahu in Leo grows when somebody is watching kindly",
    ),
    5: SignAxis(
        theme="feeling with everyone to helping in exact, useful steps",
        old_way=(
            "Pisces flows in you like a tune. You feel with others, forgive "
            "early and trust that things will sort themselves out. Often they "
            "do. The outline is what gets lost: where you end and the other "
            "person begins, what was promised, what it costs."
        ),
        new_way=(
            "Virgo takes out a pencil. Rahu in this sign is drawn to method, "
            "detail and the pleasure of a thing that works. You are learning "
            "to break a wave of feeling into steps, to check the result and "
            "to improve it by a small amount."
        ),
        pattern=(
            "You may promise with the heart and then drown in the doing. "
            "Shame about the unfinished part makes you avoid the person, who "
            "would have been happy with a tenth of what you offered."
        ),
        daily=(
            "The bag contains three lists from three different weeks. "
            "Sometimes a strict new system arrives on Monday, with colours, "
            "and by Thursday it has dissolved."
        ),
        balance=(
            "Feeling tells you where help is needed, and method makes it "
            "arrive. Neither is nobler than the other. A good host's warmth "
            "and a good host's shopping list belong to the same person."
        ),
        helps=(
            "Turn each promise into a date and a first step.",
            "Choose one simple system, and keep it for a full season.",
        ),
        learn="step by step instructions, feedback and careful practice",
        learn_why="Rahu in Virgo trusts what has been tested",
    ),
    6: SignAxis(
        theme="acting alone and first to deciding with the other person",
        old_way=(
            "Aries is in your reflexes. You move, and the thinking catches "
            "up. Courage, speed and frank words need no preparation. In a "
            "group of hesitating people this is a blessing. Between two "
            "people it can feel like a door that opens only outwards."
        ),
        new_way=(
            "Libra waits for the other half of the sentence. Rahu in this "
            "sign finds partnership, beauty and negotiation exciting. You are "
            "learning to slow down by one beat, to ask for the other view and "
            "to look for a result that both can live with."
        ),
        pattern=(
            "You may win the argument and lose the evening. After some rounds "
            "you swing over, agree to everything to keep the peace, and feel "
            "like an actor. Then the old spark jumps, and the next round "
            "begins."
        ),
        daily=(
            "Your \"we are going\" may come before anyone was asked. On the "
            "other hand you can spend a surprising hour choosing a gift, "
            "because you truly want it to be right."
        ),
        balance=(
            "Directness keeps fairness honest. Tell people early what you "
            "want, and ask with equal interest what they want. Between these "
            "two sentences lies most of your lesson."
        ),
        helps=(
            "Count to five after the other person stops speaking.",
            "Present two options where you would normally announce one.",
        ),
        learn="working with a partner, taking turns and comparing notes",
        learn_why="Rahu in Libra sees a thing best through another's eyes",
    ),
    7: SignAxis(
        theme="habit and a steady pace to depth and honest change",
        old_way=(
            "Taurus has furnished your inner house, sparsely and well. You "
            "keep to what is proven, hold your pace and cannot be rushed. This "
            "steadiness does many people good. It may also let you stay in a "
            "chair that stopped being comfortable two years ago."
        ),
        new_way=(
            "Scorpio knocks on the floor to hear whether something lies "
            "underneath. Rahu in this sign is drawn to secrets, strong bonds "
            "and total honesty. You are learning to look at the thing that "
            "everyone walks around, and to let it change you."
        ),
        pattern=(
            "A matter may need a frank word, and you make tea. It waits. You "
            "grow stubborn, it grows larger, and in the end it is changed by "
            "events and not by you. Then you are surprised by how light you "
            "feel."
        ),
        daily=(
            "You might order the same dish for the tenth time while reading "
            "about a detective who risks everything. A drawer with old "
            "letters or papers stays closed, and you always know that it is "
            "there."
        ),
        balance=(
            "Calm is what makes depth safe. With your steady pace you can "
            "stay with a difficult subject longer than nervous people can. "
            "Let the habit carry you to the truth, one honest talk at a time."
        ),
        helps=(
            "Open one closed drawer, real or not, every season.",
            "Say the uncomfortable thing calmly, in daylight, and early.",
        ),
        learn="research, quiet focus and one subject at full depth",
        learn_why="Rahu in Scorpio wants to know what lies beneath",
    ),
    8: SignAxis(
        theme="a thousand facts to one direction",
        old_way=(
            "Gemini keeps your pockets full. Facts stick to you without "
            "effort, and the right word is there when you want it, often a "
            "short one. You seldom need to show how much you know. After a "
            "busy day, though, you may not be able to say what it was about."
        ),
        new_way=(
            "Sagittarius draws the bow and looks at one point far away. Rahu "
            "in this sign longs for meaning, distance and a big honest goal. "
            "You are learning to choose one road and be changed by it, and to "
            "say what you believe even if a clever friend could pick it "
            "apart."
        ),
        pattern=(
            "You may collect opinions until every road looks equally good. "
            "Then one enthusiastic voice decides for you. When it "
            "disappoints, you go back to collecting, with one more anecdote "
            "for dinner."
        ),
        daily=(
            "A short search for a train time can end, forty minutes later, "
            "with the history of railways. You may know the answer to most "
            "quiz questions and not bother to say it."
        ),
        balance=(
            "The many facts are good luggage for a long journey, once there "
            "is a journey. Pick the direction first. Your quick mind then has "
            "something to be quick about."
        ),
        helps=(
            "Write down one aim for the year in a single plain sentence.",
            "Read one long book for every fifty short articles.",
        ),
        learn="a long course, a journey or a teacher with a whole philosophy",
        learn_why="Rahu in Sagittarius learns when it sees the purpose",
    ),
    9: SignAxis(
        theme="moods and memories to structure and quiet authority",
        old_way=(
            "Karka, the Crab, moves in you like a tide. You sense who is "
            "upset, remember who said what and look after people without "
            "being asked. Where you feel safe, you are generous. Where you do "
            "not, you walk sideways and wait."
        ),
        new_way=(
            "Capricorn looks at the mountain and packs food for three days. "
            "Rahu in this sign is drawn to rank, plans and solid results. You "
            "are learning to do the thing on a day when you do not feel like "
            "it, and to carry responsibility without taking each remark to "
            "heart."
        ),
        pattern=(
            "A critical word may send you back into the shell, and the plan "
            "goes with you. Weeks later you come out, find that time has "
            "passed and begin again at the foot of the mountain. The path was "
            "never too steep. It was interrupted."
        ),
        daily=(
            "Your performance may depend on who sat next to you at breakfast. "
            "At the same time you study successful people with great "
            "interest, down to the way they sign their letters."
        ),
        balance=(
            "Care is the reason and structure is the form. Someone who looks "
            "after people and also keeps the timetable is trusted with more "
            "and more. Let the calendar hold you on the days when the tide is "
            "out."
        ),
        helps=(
            "Keep one promise to yourself every day at the same hour.",
            "Wait a night before you decide that a remark was about you.",
        ),
        learn="clear stages, exams, seniors and a long steady climb",
        learn_why="Rahu in Capricorn respects what has been earned",
    ),
    10: SignAxis(
        theme="doing things in your own grand style to building with many",
        old_way=(
            "Leo is how you enter without planning it. People tend to look to "
            "you for the lead, and you can give warmth and courage for an "
            "evening and then walk off before the applause. You may not care "
            "for the crown. Still, you are used to doing things your own way, "
            "from the first idea to the last lamp."
        ),
        new_way=(
            "Aquarius is interested in the idea more than in who had it. Rahu "
            "in this sign is drawn to networks, technology, reform and odd "
            "friends. You are learning to serve an aim that would also do "
            "well without you, and to find that restful."
        ),
        pattern=(
            "You may join a cause and end up carrying it, because your way is "
            "quicker than a vote. The others become an audience. When you "
            "grow tired of the part and step out, the whole thing stands "
            "still. The next cause welcomes you with open arms, and the clock "
            "starts again."
        ),
        daily=(
            "You might plan the party, light the lamps and slip out before "
            "the speech that thanks you. Then you help a complete stranger "
            "online for an hour, with no name shown, and sleep very well."
        ),
        balance=(
            "The warm heart is what most movements lack. Bring yours, and let "
            "the others hold the tools as well. People tend to remember the "
            "one who made everybody else feel seen."
        ),
        helps=(
            "Give the credit for one success this month to the whole team.",
            "Let the group choose a plan that is not yours, and help it "
            "succeed.",
        ),
        learn="groups of equals, open projects and experiments",
        learn_why="Rahu in Aquarius learns by joining many minds",
    ),
    11: SignAxis(
        theme="getting everything right to trusting what cannot be measured",
        old_way=(
            "Virgo sharpens your eye before you open it. You notice the wrong "
            "date, the loose button and the weak argument. Being useful is "
            "your way of loving. The same eye, turned inwards at night, can "
            "find fault with a day that was perfectly good."
        ),
        new_way=(
            "Pisces lets the edges blur. Rahu in this sign is drawn to music, "
            "faith, film, the sea and all that cannot be proved. You are "
            "learning to leave a question open, to forgive a mistake without "
            "correcting it and to rest in something larger than your plan."
        ),
        pattern=(
            "The search for the flaw may begin as care and end as distance. "
            "You improve a person, a plan or a home until no one dares to "
            "touch it. Tired of your own standards, you then escape for a "
            "while into dreams, screens or endless sleep."
        ),
        daily=(
            "You could spot the one wrong letter on a menu of six pages, "
            "while your own desk waits for one of its tidy days. An hour "
            "later, a line of an old song stops you in the middle of the "
            "room, and no mistake matters at all."
        ),
        balance=(
            "Precision is a lamp, and mercy is the hand that holds it. Use "
            "the sharp eye for the work and the soft one for people, yourself "
            "included. Good enough, said with a smile, is a full sentence."
        ),
        helps=(
            "End the day by naming three things that were good enough.",
            "Listen to music for ten minutes while doing nothing else.",
        ),
        learn="music, images, silence and learning by being present",
        learn_why="Rahu in Pisces takes things in before it can explain them",
    ),
}

# --- The star, the host and the company -------------------------------------

# The lord of the nakshatra in which Rahu stands: the kind of teacher.
RAHU_STAR = {
    "Sun": "The teacher here is the Sun. You may learn fastest when you are "
           "given a real responsibility and someone looks you in the eye "
           "afterwards.",
    "Moon": "The teacher here is the Moon. Moods, people and everyday care "
            "tend to teach you more than a syllabus, so a kind setting makes a "
            "great difference.",
    "Mars": "The teacher here is Mars. A challenge with a clear goal may wake "
            "you up, while long preparation tends to put the same wish to "
            "sleep.",
    "Mercury": "The teacher here is Mercury. Reading, comparing and talking it "
               "through often open the door, and a notebook may be your best "
               "companion.",
    "Jupiter": "The teacher here is Jupiter. A good mentor or a serious book "
               "can shorten the road, provided that you let yourself be "
               "corrected.",
    "Venus": "The teacher here is Venus. You may learn through attraction, "
             "art and friendship, and lessons without any beauty in them tend "
             "to slide off.",
    "Saturn": "The teacher here is Saturn. Progress may look slow from week to "
              "week and large from year to year, so a record of small steps "
              "can encourage you.",
    "Rahu": "Rahu is its own teacher here. You may have to find your own way, "
            "with few examples around you, and an honest friend is worth a lot "
            "when the road has no signs.",
    "Ketu": "The teacher here is Ketu, the other end of your own axis. New "
            "things may open through something you once put aside, so old "
            "notebooks deserve a second look.",
}

# The lord of the nakshatra in which Ketu stands: the colour of the old skill.
KETU_STAR = {
    "Sun": "The star belongs to the Sun. So what comes easily may have a quiet "
           "dignity: you can take charge for an hour and hand the chair back.",
    "Moon": "The star belongs to the Moon. So what comes easily is often a "
            "sense for atmosphere, and you may feel a change in a room before "
            "a word is said.",
    "Mars": "The star belongs to Mars. So what comes easily may be decisive "
            "action, a clean cut at the right moment, with little pride in it.",
    "Mercury": "The star belongs to Mercury. So what comes easily often sits "
               "in words, numbers or hands, and you may forget that others had "
               "to study it.",
    "Jupiter": "The star belongs to Jupiter. So what comes easily may be good "
               "judgement, and people ask for your view more often than you "
               "offer it.",
    "Venus": "The star belongs to Venus. So what comes easily often has grace: "
             "you may create harmony or beauty in passing and then walk on.",
    "Saturn": "The star belongs to Saturn. So what comes easily may be "
              "patience, and you can carry a dull or heavy stretch that would "
              "send others home.",
    "Rahu": "The star belongs to Rahu, the other end of your axis. So even "
            "what comes easily may carry a hunger in it, and an old talent "
            "could pull you into new country.",
    "Ketu": "The star is Ketu's own. So what comes easily tends to be very "
            "inward, a certainty without words, and it may be hard to share "
            "until you find a picture for it.",
}

# The lord of Rahu's sign. It is called the host in this report.
RAHU_HOST = {
    "Sun": "With the Sun as host, the learning tends to go through "
           "responsibility, a visible role and a healthy pride in good work.",
    "Moon": "With the Moon as host, the learning tends to go through feeling, "
            "daily rhythm and the people you look after.",
    "Mars": "With Mars as host, the learning tends to go through action, "
            "courage and the way you handle your own heat.",
    "Mercury": "With Mercury as host, the learning tends to go through words, "
               "skill, trade and clear thinking.",
    "Jupiter": "With Jupiter as host, the learning tends to go through "
               "teachers, trust and questions of meaning.",
    "Venus": "With Venus as host, the learning tends to go through "
             "relationships, taste and what you find worth your time.",
    "Saturn": "With Saturn as host, the learning tends to go through time, "
              "work and promises that are kept when nobody looks.",
}
RAHU_HOST_STRENGTH = {
    "strong": "This host is strong in your chart. The house is well kept, so "
              "curiosity may turn into real ability fairly soon.",
    "medium": "This host has ordinary strength. It opens the door when you "
              "knock, and it rarely carries you over the step.",
    "weak": "This host has less strength of its own. The wish may therefore "
            "run ahead of the means, and smaller stages with good company tend "
            "to suit it.",
}
KETU_HOST = {
    "Sun": "Its host is the Sun, so the old ease tends to show in how you "
           "carry authority, often without looking for it.",
    "Moon": "Its host is the Moon, so the old ease tends to show in care, "
            "memory and a feeling for what people lack.",
    "Mars": "Its host is Mars, so the old ease tends to show in action under "
            "pressure and in technical skill.",
    "Mercury": "Its host is Mercury, so the old ease tends to show in quick "
               "understanding and a light hand with words.",
    "Jupiter": "Its host is Jupiter, so the old ease tends to show in advice "
               "that is wiser than your years or your title.",
    "Venus": "Its host is Venus, so the old ease tends to show in charm, taste "
             "and a talent for making others comfortable.",
    "Saturn": "Its host is Saturn, so the old ease tends to show in endurance "
              "and in doing without.",
}
KETU_HOST_STRENGTH = {
    "strong": "It is strong, which makes this end comfortable. The comfort "
              "itself is the thing to watch, because a good chair is hard to "
              "leave.",
    "medium": "It has ordinary strength, so this end supports you without "
              "holding you back very much.",
    "weak": "It is a weaker planet in your chart. What comes easily may "
            "therefore stay half used, and a little regular practice could "
            "bring it to life.",
}

# A planet in the same sign as a node (Brihat Parashara Hora Shastra 34.16).
RAHU_WITH = {
    "Sun": "The Sun stands with Rahu. Your wish to be somebody may be larger "
           "than usual, and so may your doubt about it. You can grow into "
           "unusual positions, and you tend to do best when the role is bigger "
           "than your ego.",
    "Moon": "The Moon stands with Rahu. Your mind takes in a great deal, "
            "faster than it can sort. Imagination and a feeling for crowds are "
            "the gift, and a strong mood may need a night's sleep before it "
            "is believed.",
    "Mars": "Mars stands with Rahu. There is an engine in the lesson, and you "
            "may go where others only look. The speed is useful for new "
            "ground, while friction tends to grow when nobody is told where "
            "you are heading.",
    "Mercury": "Mercury stands with Rahu. Your learning may run through "
               "screens, languages, code or clever trade. You can talk your "
               "way into many rooms, and the facts are what let you stay "
               "there.",
    "Jupiter": "Jupiter stands with Rahu. You may test beliefs and teachers "
               "more sharply than most people do. Out of this can grow a "
               "wisdom of your own, once the pleasure of contradiction has "
               "worn off.",
    "Venus": "Venus stands with Rahu. Attraction and taste may lead you off "
             "the usual road, to art, people or places unlike those you grew "
             "up with. The shine of a thing and its worth are two questions "
             "here.",
    "Saturn": "Saturn stands with Rahu. The hunger has a brake, and the brake "
              "has a hunger. You may feel held back for long stretches and "
              "then find that the slow years have built something solid in an "
              "unusual field.",
}
KETU_WITH = {
    "Sun": "The Sun stands with Ketu. You may be able to lead and not care "
           "for the crown. Others can take this for modesty or for lack of "
           "interest, so it helps to say which of the two it is.",
    "Moon": "The Moon stands with Ketu. You may sense much and speak of "
            "little. Feelings often arrive complete and leave without a trace, "
            "and the people near you can be glad of a running commentary.",
    "Mars": "Mars stands with Ketu. Action may be so natural to you that it "
            "happens before the thought. Skill with tools, sport or systems is "
            "often there, along with a short fuse that you yourself forget in "
            "an hour.",
    "Mercury": "Mercury stands with Ketu. You may reach the answer by a "
               "shortcut that you cannot explain. It suits puzzles, code and "
               "research, and others can follow you once you draw the missing "
               "steps.",
    "Jupiter": "Jupiter stands with Ketu. A sense of meaning may have been "
               "with you early, without much need for teachers. Your advice "
               "can be good, and you tend to give it once and not repeat it.",
    "Venus": "Venus stands with Ketu. You may enjoy beauty and closeness "
             "without wanting to own them. It gives a light touch in love and "
             "art, while those who love you might wish for a clearer sign.",
    "Saturn": "Saturn stands with Ketu. You may carry duty as if it weighed "
              "nothing, and withdraw when it is done. Old tasks can stick to "
              "you, simply because you never complained about them.",
}

# --- The two ends in D9 -----------------------------------------------------

# Rahu's sign in D9. It goes on after "In the long run the learning may lean
# towards".
RAHU_D9 = (
    "courage, and the freedom to begin again",
    "patience, and the art of having enough",
    "good questions, and friends who think differently",
    "warmth, and a place where others feel at home",
    "joy in what you make, shown without apology",
    "careful work that makes someone's day easier",
    "fair partnership, where two people decide together",
    "truth told quietly, even when it changes things",
    "faith in a direction, and the generosity to teach it",
    "lasting work, and the calm that comes with it",
    "shared aims, and respect for people unlike you",
    "compassion, and peace with what stays unfinished",
)

# --- The seasons: the nodes in the sky, counted from the lagna --------------

# The key is the house that Rahu passes. Short, for a table.
SEASON_WORDS = {
    1: "Your own direction asks for attention, partnerships for fewer words",
    2: "Savings and speech move forward, shared matters get simpler",
    3: "Practice and contacts call, old beliefs loosen",
    4: "Home and rest call, the public role matters less",
    5: "Creating and playing call, some groups fade",
    6: "Order and daily work call, escapes lose their charm",
    7: "The other person moves into focus, solo plans step back",
    8: "Trust and change call, possessions weigh less",
    9: "Study and distance call, busy errands fade",
    10: "The public role calls, home becomes simpler",
    11: "Networks and aims call, private play steps back",
    12: "Rest and distance call, old duties can be put down",
}

# What to look for at each return and half return, from the first one at about
# nine years on. Those after the last one use the last text.
RETURN_QUESTIONS = (
    "At about nine, the nodes in the sky stand the other way round for the "
    "first time. What did you love then that nobody had to teach you?",
    "The first full return often falls between school and a wider life. Which "
    "decision of that time was really yours?",
    "This half return comes in the late twenties. Which early plan did you "
    "let go, and what took its place?",
    "The second full return falls in the later thirties. What kind of task or "
    "person came back then, in a new form?",
    "This half return comes around the middle forties. What had become so "
    "easy that you stopped noticing it?",
    "The third full return falls in the middle fifties. Which wish from "
    "younger years knocked again?",
    "This half return comes in the middle sixties. What could you hand over, "
    "and to whom?",
    "The fourth full return falls in the middle seventies. Which story do you "
    "tell differently now?",
    "This half return comes in the early eighties. What has proved to be "
    "worth keeping?",
    "With this return the circle closes once more. What would you like to "
    "pass on in your own words?",
)

# --- The Atmakaraka ---------------------------------------------------------


class Soul(NamedTuple):
    """A planet as Atmakaraka, or its sign in D9."""

    means: str
    helps: str


ATMAKARAKA = {
    "Sun": Soul(
        "With the Sun as Atmakaraka, the red thread of your life may be "
        "self-respect. You tend to come back to the same question: can I stand "
        "behind this with my own name? Positions, seniors, public duty and "
        "your relation to authority may all play a part in it. The gift is "
        "courage with a sense of service. The exercise is to shine without "
        "needing the room to be dark.",
        "Do one good piece of work that nobody can trace back to you.",
    ),
    "Moon": Soul(
        "With the Moon as Atmakaraka, the red thread of your life may be "
        "care. You tend to measure a day by how people felt in it. Home, "
        "memory, food and the moods of others can move you more than any "
        "title. The gift is a calm that others can borrow. The exercise is to "
        "care without swimming away on every tide, and to count yourself among "
        "the people you look after.",
        "Give your own mood a name each evening, before you deal with "
        "anyone else's.",
    ),
    "Mars": Soul(
        "With Mars as Atmakaraka, the red thread of your life may be "
        "strength. You tend to learn who you are when something resists you. "
        "Contests, land, machines, team mates and fair fights can all belong "
        "to it. The gift is the courage to protect. The exercise is to "
        "choose your battles so well that most of them are never fought.",
        "Put your energy into one hard physical or technical task before a "
        "difficult talk.",
    ),
    "Mercury": Soul(
        "With Mercury as Atmakaraka, the red thread of your life may be "
        "understanding. You tend to turn every experience into words, numbers "
        "or a joke. Trade, study, friendship and messages can shape your path "
        "more than grand events do. The gift is a mind that connects "
        "people. The exercise is to say the true thing when a clever one would "
        "be easier.",
        "Explain one thing a week so clearly that the listener could explain "
        "it onwards.",
    ),
    "Jupiter": Soul(
        "With Jupiter as Atmakaraka, the red thread of your life may be "
        "meaning. You tend to ask what a thing is good for, and for whom. "
        "Teachers, books, belief and the wish to guide others can return at "
        "every turn. The gift is generosity with knowledge. The exercise is to "
        "stay a student, above all on the days when everyone calls you an "
        "expert.",
        "Learn something from a person half your age, and thank them for it.",
    ),
    "Venus": Soul(
        "With Venus as Atmakaraka, the red thread of your life may be "
        "relationship. You tend to find yourself through what and whom you "
        "love. Beauty, comfort, art and the fine balance between two people "
        "can teach you more than solitude does. The gift is the ability to "
        "make life pleasant for others. The exercise is to love without "
        "bargaining, and to know the difference between wanting and valuing.",
        "Make one ordinary thing beautiful for somebody, with no occasion.",
    ),
    "Saturn": Soul(
        "With Saturn as Atmakaraka, the red thread of your life may be "
        "constancy. You tend to grow through time, work and the tasks that "
        "others leave behind. Delay and duty can feel like old acquaintances. "
        "The gift is that people rely on you, and rightly. The exercise is to "
        "carry what is yours, to put down what is not, and to let yourself be "
        "helped now and then.",
        "Once a month, return one duty that was never really yours.",
    ),
}

# The Atmakaraka's sign in D9: Brihat Parashara Hora Shastra 33.2-8 where the
# verse has a usable text (Taurus, Libra, Capricorn, Aquarius, Pisces). The
# other signs get the nature of the sign (4.6-24).
KARAKAMSHA = (
    "Aries here speaks of courage, activity and a wish to lead. What matters "
    "most to you may become clear only when you move first and explain later.",
    "Taurus here is linked by the old text with happiness from steady, earthy "
    "things. Comfort that you have built yourself may say more about your "
    "purpose than a loud success.",
    "Gemini here speaks of words, skill and company. Your purpose may be found "
    "in conversation, in teaching small things well or in bringing two people "
    "together.",
    "Karka here speaks of care, feeling and calm. You may be most yourself "
    "where somebody can rest because you are there.",
    "Leo here speaks of dignity and of acting openly. You may feel closest to "
    "your purpose when you take a stand in daylight and others find courage "
    "in it.",
    "Virgo here speaks of trade, careful work and usefulness. A thing made "
    "well, at an honest price, for someone who needs it, can satisfy you "
    "deeply.",
    "Libra here is linked by the old text with trade and skill with fine "
    "things. Fair exchange, good taste and the balance between two sides may "
    "be your natural ground.",
    "Scorpio here speaks of intensity and depth. You may find your purpose "
    "where others stop looking, in research, in crisis or in a bond that "
    "bears the truth.",
    "Sagittarius here speaks of learning, aim and high ideals. You may be at "
    "your best when a distant goal makes today's effort light.",
    "Capricorn here is linked by the old text with gains, which we read as the "
    "fruit of patient, practical work. Your purpose may look plain from "
    "outside and stand for a very long time.",
    "Aquarius here is linked by the old text with building wells and ponds for "
    "everybody. Work whose users you never meet may give you the most lasting "
    "joy.",
    "Pisces here is the sign that the old text praises most. It speaks of "
    "virtue, faith and letting go, so your purpose may lie in kindness that "
    "keeps no accounts.",
)

# Other planets in the Atmakaraka's D9 sign (33.13-18), as a short phrase.
WITH_KARAKAMSHA = {
    "Sun": "public service",
    "Moon": "learning and an enjoyment of life",
    "Mars": "work with metal, fire and technical processes",
    "Mercury": "trade, crafts, arts and quick thinking",
    "Jupiter": "learning, good deeds and spiritual study",
    "Venus": "public affairs and an enjoyment of life",
    "Saturn": "the family's line of work, or a good name in your own",
    "Rahu": "machines and technology",
    "Ketu": "trade on a large scale",
}

# --- What fits --------------------------------------------------------------

# A way of learning, by the lord of Rahu's star.
STAR_LEARN = {
    "Sun": "taking charge of one real task and answering for it",
    "Moon": "learning beside people you like, in a relaxed place",
    "Mars": "a contest, a deadline or a hands-on challenge",
    "Mercury": "writing notes and explaining it to somebody else",
    "Jupiter": "one good mentor over several years",
    "Venus": "learning with a friend, with music, pictures or good design",
    "Saturn": "a fixed time each week, kept for a long while",
    "Rahu": "new tools, online courses and unusual experiments",
    "Ketu": "going back to an old interest and taking it further",
}
# People who tend to teach you, by the host of Rahu.
HOST_PEOPLE = {
    "Sun": "people who carry responsibility and keep their warmth",
    "Moon": "caring people who remember how you were feeling last week",
    "Mars": "active people who act on what they say",
    "Mercury": "quick, well-read people who enjoy a real discussion",
    "Jupiter": "teachers, elders and others who think in decades",
    "Venus": "artists, hosts and anyone with a sense for harmony",
    "Saturn": "patient people who have done one thing for twenty years",
}
# A setting for the first step, by the house in which Rahu's host sits.
HOST_SETTING = {
    1: "anything you can start by yourself, without permission",
    2: "the family table, or work with food, money or voice",
    3: "your own neighbourhood, short trips and online posts",
    4: "your home, with a room or a desk kept free for it",
    5: "a class, a club or a game",
    6: "your normal working day",
    7: "a project with one partner",
    8: "a research corner or a long talk in private",
    9: "a course, a library or a place far from home",
    10: "your workplace, where the result can be seen",
    11: "a group of friends or a professional network",
    12: "a retreat, a foreign city or an hour of solitude",
}

# --- The dashas of the nodes ------------------------------------------------

PERIOD_WORDS = {
    "Rahu": (
        "A Rahu period turns up the volume at the learning end. New places, "
        "people and wishes may appear faster than you can sort them, mostly "
        "in matters of {area}. It tends to be a fine time for a first attempt "
        "and a poor one for believing every promise.",
        "Keep one old habit unchanged while everything else is new.",
    ),
    "Ketu": (
        "A Ketu period turns the volume down. Something that used to fill your "
        "days, often in matters of {area}, may lose its taste for a while. "
        "That can feel empty and be useful at once, since it shows what you "
        "would still do without any applause.",
        "Finish and clear things now, and leave a little space open before "
        "you fill it again.",
    ),
}
# When in its dasha a node is said to give most (Brihat Parashara Hora Shastra
# 47.3-4), by the third of the sign it stands in. For the nodes the usual order
# is turned round.
STRONGEST_PART = {1: "end", 2: "middle", 3: "beginning"}

# --- What the houses say ----------------------------------------------------

# A house at one end of the birth axis.
AXIS_HOUSES = {
    1: "Every road in a chart begins in the 1st house, with your body, your "
       "name and the way you enter a room. As one end of the axis it asks how "
       "much of you may be visible.",
    2: "The 2nd house keeps what is yours: money, food, family ties and your "
       "word. As one end of the axis it asks what you can call enough.",
    3: "The 3rd house works with hands, messages and nerve. As one end of the "
       "axis it asks what you are willing to practise.",
    4: "The 4th house lies deepest in the chart, like the foundation of a "
       "building. As one end of the axis it asks where you can put your bag "
       "down.",
    5: "The 5th house is the place of study, invention and joy. As one end of "
       "the axis it asks what you would make if nobody marked it.",
    6: "The 6th house is the working day with its repairs and rivals. As one "
       "end of the axis it asks what you can improve, and what you can leave.",
    7: "The 7th house is the person opposite you, in love and in trade. As one "
       "end of the axis it asks how two wills fit into one plan.",
    8: "The 8th house deals with change, shared money and what is kept hidden. "
       "As one end of the axis it asks whom you trust, and how far.",
    9: "The 9th house looks beyond the town wall to teachers, belief and "
       "distant places. As one end of the axis it asks what you live for.",
    10: "The 10th house stands highest, and everyone can see it. As one end of "
        "the axis it asks which task carries your name.",
    11: "The 11th house gathers friends, networks and results. As one end of "
        "the axis it asks which hopes you share with others.",
    12: "The 12th house is the far edge of the chart, with rest, distance and "
        "expense. As one end of the axis it asks what you can let go of.",
}
# The houses that are read with the axis, if they are not an end of it. The old
# text takes the past birth from the 9th lord and the next one from the 5th
# (Phaladeepika 14.24), so these two belong to the subject by tradition.
SUPPORT_HOUSES = {
    9: "When the old books speak of what a person brings along, they look at "
       "the lord of the 9th house, not at Ketu. We read this house as your "
       "store of trust: good teachers, guidance and what you believe in.",
    5: "Phaladeepika ties the lord of the 5th house to what comes next, and so "
       "it belongs to this subject. In daily life it is the house where "
       "learning becomes your own, through study, ideas and the joy of "
       "trying.",
    1: "The 1st house stands for the one who has all these experiences. Its "
       "lord shows with how much strength you can hold both ends of the axis "
       "together.",
}
SUPPORT_AREAS = {9: "guidance and trust", 5: "learning and ideas", 1: "self"}

# --- The planets and the months ---------------------------------------------

ROLES = {
    "Sun": Role(
        "standing behind your own choices",
        "A Sun period asks who is steering. You may be pushed to sign with "
        "your own name, and a pattern that depended on someone else's approval "
        "tends to become visible.",
    ),
    "Moon": Role(
        "feelings and memories that point the way",
        "Old scenes can rise in a Moon period, through a smell, a song or a "
        "visit. They often show where the pattern began, and tenderness works "
        "better with them than analysis.",
    ),
    "Mars": Role(
        "the nerve to break a habit",
        "Mars supplies the push that a tired habit needs. You may say or do in "
        "one day what was put off for a year. The only art is to cut the habit "
        "and spare the people.",
    ),
    "Mercury": Role(
        "finding words for the pattern",
        "What has a name can be changed, and Mercury is good at names. Talks, "
        "notes, courses and a clear look at your own phrases may bring more "
        "movement than a big decision.",
    ),
    "Jupiter": Role(
        "teachers, trust and a wider view",
        "Jupiter tends to send someone who has walked the road before you. The "
        "view gets wider, and a lesson that felt like a fault may start to "
        "look like a subject you are studying.",
    ),
    "Venus": Role(
        "learning through closeness and pleasure",
        "Under Venus, people are the classroom. Affection, taste and shared "
        "plans show you how you choose, and a lesson that comes with pleasure "
        "is often kept longer.",
    ),
    "Saturn": Role(
        "practice, patience and honest results",
        "Saturn repeats the exercise until it sits. Progress may feel slow and "
        "the days plain, yet what you change in these years tends to stay "
        "changed.",
    ),
    "Rahu": Role(
        "new ground at the learning end",
        "Rahu speaks for itself now. The unfamiliar end of your axis may come "
        "to meet you through strong wishes, new people and unusual offers. "
        "Try much, and bind yourself to little at first.",
    ),
    "Ketu": Role(
        "letting go of what is finished",
        "Ketu takes the sound out of a habit, so that you hear how empty or "
        "how full it is. A skill you thought you had outgrown may turn out to "
        "be the tool you were looking for.",
    ),
}

# In a quiet month (the bottom third of this person's own months) the theme
# drops its push and the "Try this" list turns to noticing (quiet, quiet_try).
MONTHS = {
    1: MonthTheme(
        "The pattern is easiest to see in yourself this month: in the mirror, "
        "in your first reaction, in the tone of your good morning. A fresh "
        "habit has a fair chance now.",
        ("Choose one reaction that you would like to change, and only one",
         "Ask a friend which phrase you use all the time"),
        ("Inventing a whole new self by the weekend",
         "Taking every comment as a verdict"),
        quiet="Your own reactions are worth watching this month: the first "
              "word you say, the face you make, the tone of your good "
              "morning. Seeing them clearly is enough for now.",
        quiet_try=("Note one reaction a day that came before you could "
                   "think",
                   "Ask a friend which phrase you use all the time"),
    ),
    2: MonthTheme(
        "Words and possessions hold the mirror. What you buy, keep and repeat "
        "at the table tells you what you are afraid to run out of.",
        ("Give away three things that belong to an older you",
         "Notice which sentence from your family you still say"),
        ("Shopping as an answer to an empty evening",
         "Keeping silent now and being bitter later"),
        quiet="Words and possessions hold the mirror. A quiet look at what "
              "you buy, keep and repeat at the table shows what feels like "
              "enough to you.",
        quiet_try=("List the three things you would keep if you moved "
                   "tomorrow",
                   "Notice which sentence from your family you still say"),
    ),
    3: MonthTheme(
        "Small brave acts count. A call, a first page or a short trip in an "
        "unusual direction may teach you more than another month of thinking.",
        ("Do one thing this week that you have only talked about",
         "Write a diary line each evening, no longer than a text message"),
        ("Explaining your growth to people who only asked the time",
         "Ten beginnings without a second day"),
        quiet="Messages, small trips and daily practice show the pattern "
              "this month. Watch where you start with energy and where you "
              "stop.",
        quiet_try=("Write a diary line each evening, no longer than a text "
                   "message",
                   "Note which task you keep starting and which you keep "
                   "putting off"),
    ),
    4: MonthTheme(
        "Roots ask for a visit. Old rooms, old photos and old moods may show "
        "where a pattern learned to walk.",
        ("Ask an older person how decisions were made in their youth",
         "Make one corner where you can sit and think"),
        ("Blaming the past for this morning",
         "Cleaning the whole house to avoid one talk"),
    ),
    5: MonthTheme(
        "Learning becomes a game again. Curiosity, romance and creative "
        "attempts let you try the unfamiliar end without much at stake.",
        ("Take up something in which you are a complete beginner",
         "Show a half-finished idea to a kind person"),
        ("Dropping a thing because you are not good at it at once",
         "Mistaking excitement for direction"),
        quiet="Curiosity and play are good teachers this month, even in a "
              "small way. Notice what you would try if nobody marked it.",
        quiet_try=("Keep a list of things you would like to learn, without "
                   "starting any yet",
                   "Spend an hour on a hobby you set aside long ago"),
    ),
    6: MonthTheme(
        "The lesson wears working clothes. It sits in the route to the "
        "office, the untidy shelf and the colleague who always presses the "
        "same button.",
        ("Change one small link in a daily chain, such as the first ten "
         "minutes",
         "Solve an old annoyance completely"),
        ("Turning self-improvement into a second job",
         "Fixing others to avoid your own list"),
        quiet="The lesson wears working clothes. Your daily routine shows "
              "the pattern this month, link by link, if you watch it "
              "rather than fight it.",
        quiet_try=("Write down your first ten minutes of the working day, "
                   "just as they are",
                   "Note which small annoyance comes back every week"),
    ),
    7: MonthTheme(
        "Other people reflect you clearly now. Whoever irritates or enchants "
        "you most may be showing the end of the axis that you use least.",
        ("Ask someone close what they see you repeating",
         "Agree on one new rule for an old argument"),
        ("Giving your partner the homework that is yours",
         "Ending a talk by leaving the room"),
        quiet="Other people hold up a mirror this month. Notice who "
              "irritates or enchants you, and which end of your axis they "
              "seem to stand for.",
        quiet_try=("Ask someone close what they see you repeating",
                   "Listen to an old argument once without answering it"),
    ),
    8: MonthTheme(
        "Below the surface something is ready to be let go. Honest, private "
        "work suits this month better than announcements.",
        ("Write down a worry, then the smallest thing you could do about it",
         "Close one old matter properly, with thanks or with a signature"),
        ("Digging in somebody else's secrets",
         "Deciding everything on the darkest evening"),
    ),
    9: MonthTheme(
        "Distance helps. A teacher, a journey or a good book may give you the "
        "sentence that puts years of experience in order.",
        ("Find someone who has already learned what you are learning",
         "Spend a day in a place where nobody knows you"),
        ("Preaching a truth that is two weeks old",
         "Looking for a guide who does the walking for you"),
    ),
    10: MonthTheme(
        "What you have practised in private is seen in public. A duty or a "
        "decision may ask you to act from the new end of the axis.",
        ("Accept one task that the old you would have passed on",
         "Tell a senior person plainly what you are working towards"),
        ("Playing a role after the curtain has fallen",
         "Being so busy that the old habit drives"),
        quiet="Your public role shows the pattern this month. Notice which "
              "tasks you take on by habit and which you pass on.",
        quiet_try=("Write down one task the old you would pass on, and why",
                   "Prepare quietly what you would say to a senior person "
                   "about your aims"),
    ),
    11: MonthTheme(
        "Friends and groups show how far you have come. Some circles know "
        "only the earlier you, and others are curious about the next one.",
        ("Join a circle in which your new interest is normal",
         "Thank a friend who told you the truth"),
        ("Laughing along at a joke about who you used to be",
         "Comparing your chapter two with someone's chapter ten"),
        quiet="Friends and groups show how far you have come. Notice which "
              "circles know only the earlier you.",
        quiet_try=("Thank a friend who told you the truth",
                   "Look up a group in which your new interest is normal, "
                   "and read before you join"),
    ),
    12: MonthTheme(
        "The circle winds down. Rest, sleep and solitude sort the experiences "
        "of the year without being told how.",
        ("Read your notes of the last twelve months in one sitting",
         "Leave one evening a week empty"),
        ("Escaping when a short pause would do",
         "Beginning the next lesson before this one has settled"),
    ),
}

# The month bands and window names of this book. A month is "most active",
# "active" or "quiet" for this person, from their own range of months
# (timing_words.py); a quiet month is good for noticing the pattern.
NAMES = WindowNames(
    strongest="Most active stretch",
    another="Next most active stretch",
    quiet="Quietest stretch",
    quiet_note="good for noticing and finishing",
    least="Least active stretch",
    least_note="still active for you",
    also="Another active stretch",
    labels={
        "strongest": "Most active", "another": "Next", "quiet": "Quietest",
        "least": "Least", "also": "Also active",
    },
    bands={"stronger": "most active", "ordinary": "active", "quieter": "quiet"},
    inside_rest="the activity lies in {months}",
    another_quiet=(
        "It is the most active time apart from the most active stretch, but "
        "its months lie in the {band} third of your own range: good for "
        "noticing the pattern."
    ),
    best_quiet=(
        "Single months are more active, so these months lie in the {band} "
        "third of your own range; no six months in a row are more active."
    ),
    month_leads={
        "stronger": "{month} is one of your most active months{dasha}: a "
                    "good time to practise your Rahu side.",
        "ordinary": "{month} is an active month for you{dasha}: steady "
                    "practice on this theme pays.",
        "quieter": "{month} is one of your quiet months{dasha}: good for "
                   "noticing the pattern rather than pushing it.",
    },
    month_again={
        "stronger": "{month} is still one of your most active months",
        "ordinary": "{month} is an active month again",
        "quieter": "{month} is still one of your quiet months",
    },
    open_tip=(
        "Your most active stretch is open already. Choose one small step at "
        "Rahu's end and begin with it."
    ),
    near_tip=(
        "Your most active stretch opens in {start}. Choose one small step at "
        "Rahu's end and get it ready now."
    ),
    middle_tip=(
        "Note {start}, the first month of your most active stretch, and use "
        "the months before it to watch the pattern."
    ),
    low_even=(
        "No six months here reach 5.5 of 10, the mark our scale calls "
        "supportive. Your months are fairly even, so regular practice matters "
        "more than timing. Your most active stretch is still a good place for "
        "a first step."
    ),
)

# The pattern of each axis in three short steps, for the page that sums up
# the book: how it starts, how it grows, and where you can turn. The key is
# Rahu's house. Our own words, from HOUSE_AXES.
PATTERN_STEPS = {
    1: ("You meet someone and adjust a little, then a little more.",
        "One day the shared life fits only them, and you pull away.",
        "Name your own wish while the first small choice "
        "is still open."),
    2: ("Calm and order begin to feel like boredom.",
        "Someone's emergency arrives, and you give it your time, savings or "
        "sleep.",
        "Set aside your own share before you agree to "
        "help."),
    3: ("You see the whole plan and explain it with fire.",
        "The emails and drafts arrive, and the idea loses its colour.",
        "Finish one small piece before a new vision is "
        "let in."),
    4: ("Duty outside comes first, and the private side waits.",
        "The longing for a home grows until you want to change everything "
        "at once.",
        "Settle one small corner of home now, without "
        "waiting for the big move."),
    5: ("You give a clever idea to a team, and the team carries it off.",
        "Later a burst of wanting to shine arrives, often with a hasty leap.",
        "Keep one project of your own, with your name on "
        "it, all the time."),
    6: ("Things are left to float: the post, the bills, the promises.",
        "It all arrives on one day, and you fight until you are used up.",
        "Do a little of the dull middle every day."),
    7: ("Someone from another world fascinates you, and you come close "
        "fast.",
        "When they want a say in your days, the old independence wakes up.",
        "Before you go silent, ask how the matter looks "
        "for them."),
    8: ("You keep your affairs separate and plain, and feel safe.",
        "The call for trust builds until you leap, all at once.",
        "Share one true thing early, while the step is "
        "still small."),
    9: ("You solve what is in front of you, and then the next thing.",
        "The busy days start to feel empty, and a grand answer pulls you in.",
        "Stay with one teacher or book long enough to "
        "test it fairly."),
    10: ("An offer appears that would make you visible.",
         "Home, mood or family give a good reason to wait, and the chance "
         "passes.",
         "Say yes to one small visible task before the "
         "reasons arrive."),
    11: ("You make something special and want it admired in the right way.",
         "The group changes it or ignores it, and you retreat with your "
         "gift.",
         "Offer the gift for one clear shared task and "
         "let the group use it."),
    12: ("A favour leads to more favours, until the day is made of other "
         "people's repairs.",
         "The wish to disappear grows, and you vanish for a while.",
         "Plan rest early, so that it never has to turn into an "
         "escape."),
}

# One practice for Ketu's end: how to keep the easy gift without living in
# it. The key is Rahu's house, so Ketu stands in the opposite one.
EASY_PRACTICE = {
    1: "Keep your gift for partnership: once a week, help someone else's "
       "plan without giving up your own.",
    2: "Keep your calm in other people's storms, and use it after your own "
       "basket is filled.",
    3: "Keep your sense for the larger idea, and write it in one line before "
       "you start the work.",
    4: "Keep your skill with public duty: do the work well, and then go home "
       "on time.",
    5: "Keep your ease with groups: share one finished thing of your own "
       "with them.",
    6: "Keep your ease with quiet and imagination: one unplanned hour a "
       "week, after the work is done.",
    7: "Keep your self-reliance for the tasks that are truly yours alone.",
    8: "Keep your steady hand with money and things; it makes the leaps at "
       "the other end calmer.",
    9: "Keep your practical skill, and use it as the tool for one larger "
       "aim.",
    10: "Keep one quiet evening at home each week, and use it to rest rather "
        "than to hide.",
    11: "Keep practising your private talent, and let one piece of it out "
        "each month.",
    12: "Keep your skill at fixing things for one task a day, and let the "
        "rest wait.",
}

# What a planet in the same sign adds to a node, in a few words, for the
# core pages: "so this ease also carries ...".
COMPANY_NOTES = {
    "Sun": "pride and the wish to lead",
    "Moon": "moods, memories and care",
    "Mars": "push and quick decisions",
    "Mercury": "words, plans and trade",
    "Jupiter": "teaching, trust and belief",
    "Venus": "affection, taste and comfort",
    "Saturn": "duty, slow work and patience",
}


def make_topic(rahu_house: int, atmakarakas: tuple[str, ...]) -> Topic:
    """Takes Rahu's house and the Atmakaraka. Gives the topic of one chart.

    The houses differ from chart to chart. The main house is Rahu's, then comes
    Ketu's, and then the 9th, the 5th and the 1st until there are four. A tie
    gives two Atmakarakas, and both get the points.
    """
    ketu_house = (rahu_house + 5) % 12 + 1
    lords = {
        rahu_house: (4, LIFE_AREAS[rahu_house]),
        ketu_house: (2, LIFE_AREAS[ketu_house]),
    }
    houses = {
        rahu_house: AXIS_HOUSES[rahu_house],
        ketu_house: AXIS_HOUSES[ketu_house],
    }
    for house in (9, 5, 1):
        if house in houses or len(houses) == 4:
            continue
        lords[house] = (1, SUPPORT_AREAS[house])
        houses[house] = SUPPORT_HOUSES[house]

    planets = {
        "Rahu": (2, "stands for what you are learning"),
        "Ketu": (2, "stands for what comes easily"),
    }
    for planet in atmakarakas:
        planets[planet] = (2, "is your Atmakaraka, the planet of the soul")
    # The book is about the person as a whole, so the shared chapters keep
    # only general sentences of the meaning tables (no work, money, love or
    # home lines).
    return Topic(
        "life lesson", TopicRules(lords, planets), houses, ROLES, MONTHS,
        keeps=frozenset(), names=NAMES, talk=TALKS["karmic"],
    )
