"""Business or job: the rules for the months, and the word tables.

The houses of a business of your own are the 7th for trade, the 10th for
profession, the 11th for income, the 3rd for courage and the 2nd for wealth
(Brihat Parashara Hora Shastra 11.8, 11.11, 11.12, 11.4 and 11.3). Mercury is
the merchant (3.21). A job is read from the 6th house, which is modern practice,
from Saturn the servant (3.14-15) and from the Sun as service under a ruler
(Phaladeepika 2.1). The points are our own weighting.

The word tables describe these houses, signs and planets for working life
today. The wording is our own.
"""

from typing import NamedTuple

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from ..timing_words import WindowNames
from .questions import TALKS
from .work_sky import WORK_PASSING

# The months of a business of your own.
BUSINESS_RULES = TopicRules(
    houses={
        7: (4, "trade"), 10: (2, "career"), 11: (2, "gains"),
        3: (1, "courage"), 2: (1, "savings"),
    },
    planets={"Mercury": (2, "is the planet of trade")},
)
# The months of a job. The same points, with the 6th house in the first place.
JOB_RULES = TopicRules(
    houses={
        6: (4, "daily work"), 10: (2, "career"), 11: (2, "gains"),
        2: (1, "savings"),
    },
    planets={
        "Sun": (1, "stands for service under a leader"),
        "Saturn": (1, "is the planet of steady service"),
    },
)

HOUSES = {
    7: "The 7th house is the other side of the counter. Customers, partners "
       "and everybody you shake hands with on a deal belong here, which is why "
       "it leads the business side of this report.",
    10: "The 10th house is the signboard over the door. It counts for both "
        "paths: as an owner your own name is on it, and as an employee your "
        "position is.",
    6: "The 6th house is the attendance register: fixed hours, tasks given by "
       "others, and rivals who want the same seat. The job side of this report "
       "is read from here. For an owner it shows the daily grind behind the "
       "shop.",
    11: "The 11th house is the order book and the pay slip. It shows how work "
        "comes back as income, and which circles of people bring it.",
    3: "The 3rd house is the cold call, the first post, the trip to a customer "
       "who said maybe. Whoever works in their own name draws on it nearly "
       "every day.",
    2: "The 2nd house is the cash box, and also the voice that names a price. "
       "It tells how easily you may keep what comes in, on either path.",
}

ROLES = {
    "Sun": Role(
        "your own name on the door",
        "The Sun asks whose name is on the work. In its time an owner tends to "
        "step forward, speak for the firm and decide alone. Sharing the credit "
        "is the part that takes practice.",
    ),
    "Moon": Role(
        "closeness to customers and changing demand",
        "The Moon listens to the street. Demand may rise and fall more than "
        "usual, and the owner who notices a customer's mood early can adjust "
        "the offer before others do.",
    ),
    "Mars": Role(
        "a bold start and quick competition",
        "Mars opens the shutter before the paint is dry. It favours pilots, "
        "technical work and direct selling. Prices named in anger, or a race "
        "with the shop next door, tend to cost more than they bring.",
    ),
    "Mercury": Role(
        "trade, offers, accounts and contracts",
        "Mercury is the trader among the planets. Offers, calls, invoices and "
        "small deals tend to multiply in its time, and a clearly written price "
        "list can work like an extra salesperson.",
    ),
    "Jupiter": Role(
        "trust, advice and a wider market",
        "Jupiter brings the customer who says \"a friend sent me\". Advice, "
        "teaching and work that rests on trust may grow. Saying yes to more "
        "orders than one pair of hands can deliver is its usual trap.",
    ),
    "Venus": Role(
        "good partners, design and happy customers",
        "Venus cares how a thing looks and how people feel around it. "
        "Packaging, hospitality and partnerships tend to go well in its time. "
        "The bill for all that beauty deserves a look too.",
    ),
    "Saturn": Role(
        "slow building, records and loyal regulars",
        "Saturn builds a business brick by brick. New customers may come "
        "slowly, yet those who come tend to stay. Clean records and delivery "
        "on the promised day are its favourite advertisement.",
    ),
    "Rahu": Role(
        "new markets, online reach and fast growth",
        "Rahu looks beyond the home market: online platforms, distant buyers, "
        "ideas nobody around you has tried. Growth can be quick in its time, "
        "and so a small test before a large order is worth its cost.",
    ),
    "Ketu": Role(
        "a narrow speciality and fewer products",
        "Ketu shortens the menu. Products that never sold may finally go, and "
        "one narrow speciality can become the thing you are known for. Loud "
        "promotion tends to feel false now.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "The month begins with you: your face, your name, your way of "
        "working. On both paths people may ask what you stand for.",
        ("Describe what you offer in one sentence a neighbour understands",
         "Choose the one task at work that others link with your name"),
        ("Doing everything yourself because it feels faster",
         "Changing your whole direction after one compliment"),
        quiet="The month turns to you and your way of working. It suits "
              "sharpening how you describe your work more than showing it "
              "widely.",
        quiet_try=("Write the one sentence that says what you offer, and "
                   "test it on a neighbour",
                   "Note which of your tasks others already link with "
                   "your name"),
    ),
    2: MonthTheme(
        "Prices, pay and the value of your hour move to the front. It is a "
        "good time to look at figures you usually avoid.",
        ("Work out what one hour of your work really costs you",
         "Write last month's income and expenses on a single page"),
        ("Naming a price before you know the size of the task",
         "Mixing household money with the money of a project"),
    ),
    3: MonthTheme(
        "This is the month of knocking on doors. Calls, posts, samples and "
        "short trips may bring more than waiting does.",
        ("Show a sample to three people who are not your friends",
         "Answer every open message within one day, for one week"),
        ("Copying a rival's post instead of showing your own work",
         "Giving up on a contact after the first silence"),
        quiet="Calls, posts and samples are the theme. In a quieter month "
              "they suit getting ready: a list of people to contact and a "
              "sample that is finished.",
        quiet_try=("Make a list of ten people you could show a sample to",
                   "Finish one sample so that it is ready to show"),
    ),
    4: MonthTheme(
        "The place of work matters now: a room, a shelf, a desk, a quiet "
        "hour. What happens behind the counter decides how the front looks.",
        ("Give your own project a fixed corner, even a small one",
         "Sort the stock, the files or the toolbox"),
        ("Letting customers or colleagues call at any hour of the evening",
         "A bigger space before the smaller one is full"),
    ),
    5: MonthTheme(
        "Play has its place in trade. New products, test versions and small "
        "campaigns may come more easily this month.",
        ("Make a simple first version and let a few people try it",
         "Teach a short lesson about what you do"),
        ("Guessing what customers want instead of asking them",
         "Betting the whole season on one clever idea"),
        quiet="Ideas and test versions are the theme. In a quieter month "
              "they grow best on paper and in small trials with friends.",
        quiet_try=("Sketch a first version on paper before you build it",
                   "Ask three people what they would change in the idea"),
    ),
    6: MonthTheme(
        "Service is the theme. Complaints, queues and repairs show whether a "
        "promise holds, for an owner and for an employee alike.",
        ("Solve the complaint that has come up more than once",
         "Time one routine task and remove a step from it"),
        ("Lowering the price only to beat a competitor",
         "Carrying a colleague's duties for so long that they become yours"),
    ),
    7: MonthTheme(
        "The counter opens. Partners, clients and the terms between you and "
        "them take up most of the month.",
        ("Talk with a possible partner about duties, not only about dreams",
         "Ask a past customer what nearly stopped them from buying"),
        ("A handshake where both sides remember different terms",
         "Depending on one single client for nearly everything"),
        quiet="Partners, clients and terms are the theme. In a quieter "
              "month they suit reading and preparing agreements more than "
              "signing new ones.",
        quiet_try=("Write down the terms you would want from a partner",
                   "Read an old agreement again and mark what is unclear"),
    ),
    8: MonthTheme(
        "The fine print has its month. Taxes, shared money, hidden costs and "
        "plans for a bad week are dull subjects that can pay off.",
        ("List the costs that come once a year and spread them over months",
         "Agree on what happens to a project if one person leaves it"),
        ("An offer that has to be accepted today",
         "Keeping a problem from a partner until it has grown"),
    ),
    9: MonthTheme(
        "Look past your own street. Mentors, trade fairs, other towns and "
        "people with more experience may widen the plan.",
        ("Visit a person who has done for ten years what you are planning",
         "Read the basic rules of your trade or your profession once"),
        ("Collecting advice in place of making a choice",
         "Claims about your product that you cannot show"),
        quiet="Mentors and wider markets are the theme. In a quieter "
              "month, reading and quiet questions to experienced people "
              "fit better than large trips.",
        quiet_try=("Write three questions for a person with more "
                   "experience in your trade",
                   "Read the basic rules of your trade or profession once"),
    ),
    10: MonthTheme(
        "Now the signboard is lit. Owners may be judged by what they deliver, "
        "employees by what they lead, and both in public.",
        ("Put a finished piece of work where strangers can see it",
         "Talk with your manager about the next larger responsibility"),
        ("Giving a public promise with a date you have not checked",
         "Running your own project during hours that belong to your employer"),
        quiet="Your public name is the theme. In a quieter month it suits "
              "finishing the piece of work you want to show later.",
        quiet_try=("Finish one piece of work that you would like strangers "
                   "to see",
                   "Note what you would ask for in your next talk with a "
                   "manager"),
    ),
    11: MonthTheme(
        "The harvest and the crowd belong together. Old customers, former "
        "colleagues and groups may bring the next order or the next opening.",
        ("Thank the people who sent someone your way",
         "Ask two satisfied customers or colleagues for a few written lines"),
        ("Counting followers as if they were buyers",
         "Discounts for friends that nobody ever asked for"),
        quiet="Old customers, former colleagues and groups are the theme. "
              "In a quieter month, keeping in touch counts for more than "
              "asking for orders.",
        quiet_try=("Thank the people who sent someone your way",
                   "Update your list of past customers and colleagues"),
    ),
    12: MonthTheme(
        "The shutter comes halfway down. Distant buyers, quiet preparation and "
        "a look at unused costs fit better than a loud opening.",
        ("Cancel the subscription or tool that nobody used",
         "Write down what this year taught you about your own way of working"),
        ("Working through every night because the house is quiet",
         "Paying for advertising when you cannot yet answer the replies"),
    ),
}

# The book keeps the work and money sentences of the shared tables, and gives
# its main houses names that fit trade (PLAN 1.3).
KEEPS_TAGS = frozenset({"work", "money"})
AREAS = {
    2: "savings and the cash box",
    3: "effort, sales and messages",
    6: "daily work and employment",
    7: "trade and business partners",
    11: "income and networks",
    # Not houses of this book, but they appear in the month dates, which
    # would otherwise speak of romance and private affection.
    5: "new products, creative work and trial runs",
    12: "distant buyers, quiet preparation and costs to review",
}
# A strongest stretch far ahead gets only the line about the nearest good
# months: "Nothing here asks you to wait" was untrue in a quieter month.
WINDOW_NAMES = WindowNames(far_tip="{line}")
TOPIC = Topic(
    "own business", BUSINESS_RULES, HOUSES, ROLES, MONTHS,
    keeps=KEEPS_TAGS, areas=AREAS, names=WINDOW_NAMES,
    talk=TALKS["business"],
    passing=WORK_PASSING,
)


# --- Both paths in daily life -----------------------------------------------

# The sign on the 6th house: the workplace in which a job may feel right.
JOB_WEEK = {
    "Aries": "Monday morning suits you best when there is a clear target and "
             "nobody stands behind your chair. Urgent tasks tend to wake you "
             "up, and long meetings to make you restless.",
    "Taurus": "You may like a workplace that looks on Friday as it looked on "
              "Monday: the same desk, the same good people, pay on the same "
              "day. Constant reshuffles tend to tire you.",
    "Gemini": "Five small tasks may please you more than one large one. Calls, "
              "messages and a chat between two files keep the week light, and "
              "a silent office can feel long.",
    "Cancer": "A team that eats lunch together may matter as much as the "
              "title. You tend to work hardest for people you care about, and "
              "a cold remark can stay with you until the evening.",
    "Leo": "You may do your best on days when somebody sees the result. A "
           "small area that is clearly yours tends to be worth more to you "
           "than a large one with five names on it.",
    "Virgo": "Lists, checks and a process that runs cleanly may give you quiet "
             "joy. You tend to notice the error before others do, which is "
             "useful, and not loved by everybody.",
    "Libra": "Polite people and fair rules may keep you in a job for years. "
             "You often end up between two departments as the one who makes "
             "them talk to each other.",
    "Scorpio": "Give you a closed door and a knotty problem, and the hours may "
               "fly. Confidential work, audits and repairs tend to suit you. "
               "Office small talk usually does not.",
    "Sagittarius": "You may need to know what the work is for. A week with "
                   "some travel, training or fresh faces tends to lift you, "
                   "while narrow rules can make you argue.",
    "Capricorn": "Clear ranks, clear duties and a ladder with visible steps "
                 "may suit you. You tend to stay until the task is done, and "
                 "the others slowly get used to it.",
    "Aquarius": "A workplace that lets you improve the system can hold you for "
                "long. You often get on with the whole team and with nobody "
                "in particular, and flexible hours may mean a lot.",
    "Pisces": "Work that helps someone may carry you through a dull week. You "
              "tend to feel the mood of the whole floor, so a quiet hour "
              "before the first call is worth protecting.",
}

# The sign on the 3rd house: how you push your own work.
OWN_WEEK = {
    "Aries": "Left to yourself, you may start before breakfast and sell before "
             "the product is ready. The first three days of any week tend to "
             "be your best ones.",
    "Taurus": "Your own week may run like a small farm: regular hours, few "
              "words, one thing properly done. New customers have to wait a "
              "little until you warm up.",
    "Gemini": "Your phone may be your real office. You can talk to ten people "
              "before noon and mean it each time. Writing down what was "
              "promised to whom is the other half of that gift.",
    "Cancer": "You tend to sell by caring: you ask, you remember, you call "
              "back. On some days no message goes out at all, because the mood "
              "is not right.",
    "Leo": "You may push your work by showing yourself: on a stage, in a "
           "video, at the head of a table. A week without any response can "
           "feel longer than it is.",
    "Virgo": "Careful preparation is your way of selling. The offer is neat, "
             "the sums are right, and it may leave the house two days later "
             "than it could.",
    "Libra": "You tend to win people by agreeing on something first. Meetings "
             "over tea may bring you more than a hundred cold calls. A firm no "
             "to a bad deal takes some effort.",
    "Scorpio": "You may say little about your plan until it works. Then you "
               "stay with one promising customer until the answer is clear, "
               "and that patience is rare.",
    "Sagittarius": "You may sell the big picture and enjoy it. Enthusiasm "
                   "fills your calendar quickly, so the small follow-up on "
                   "Thursday needs a reminder.",
    "Capricorn": "Your own push tends to be slow, dry and reliable. You set a "
                 "number for the week and reach it, even when nobody claps.",
    "Aquarius": "You may spread the word through groups, platforms and odd "
                "ideas that nobody else tried. Doing the same thing twice in "
                "the same way is what bores you.",
    "Pisces": "You tend to follow a feeling for who needs your help. Good days "
              "flow by themselves, and a simple fixed plan may carry the "
              "others.",
}

# The sign on the 10th house: you as a boss, and the boss you work well with.
BOSS_BY_SIGN = {
    "Aries": ("decides on the spot and expects others to keep up",
              "gives you a goal, then gets out of the way"),
    "Taurus": ("keeps promises, pays on time and changes plans rarely",
               "is calm, predictable and generous with praise for solid work"),
    "Gemini": ("explains well, jokes often and has three ideas before lunch",
               "answers questions quickly and lets you vary your tasks"),
    "Cancer": ("knows when somebody in the team had a hard night",
               "treats the team a little like family without prying"),
    "Leo": ("stands in front when things go wrong and likes to be thanked",
            "is confident enough to let you shine as well"),
    "Virgo": ("sees every detail and may correct more than is needed",
              "knows the craft and gives exact feedback"),
    "Libra": ("hears both sides before deciding, sometimes for a long time",
              "is fair, polite and open to a good counter-argument"),
    "Scorpio": ("says little, notices much and protects loyal people",
                "trusts you with the difficult file and keeps a secret"),
    "Sagittarius": ("gives people a purpose and forgets the small rules",
                    "teaches, jokes and lets you see the whole plan"),
    "Capricorn": ("leads by working hardest and expects the same in return",
                  "has earned the position and shows you a way up"),
    "Aquarius": ("treats everyone as equal and likes to change the system",
                 "cares about results and not about who sits where"),
    "Pisces": ("understands excuses a little too well and inspires quietly",
               "is kind, patient and clear about deadlines"),
}


# --- The four ways to build -------------------------------------------------

class WayWords(NamedTuple):
    """The words for one of the four roles on the compass."""

    name: str  # "Founder"
    short: str  # goes on after "Founder: "
    about: str  # what the role is
    levels: dict[str, str]  # "clear", "fair" and "light": what the points say
    places: dict[int, str]  # the house of the lord, as a full sentence
    helps: str


WAYS = {
    "founder": WayWords(
        "Founder", "your own firm, your own name, your own decisions",
        "A founder carries the whole thing: the idea, the name on the bill and "
        "the last word. It is read from the 1st house, because the person and "
        "the firm are hard to tell apart.",
        {
            "clear": "The signs for this role are many in your chart. Standing "
                     "alone with a decision may feel natural to you, and "
                     "people tend to follow once you have made it.",
            "fair": "Some signs for this role are there and some are missing. "
                    "You may enjoy leading when the field is familiar, and "
                    "want a second opinion when it is not.",
            "light": "Few signs point to this role. Carrying everything alone "
                     "may cost you more than it gives, so early help with the "
                     "tasks you like least could change a lot.",
        },
        {
            1: "The lord of this house stays at home, so you yourself may be "
               "the product: your knowledge, your face, your way of doing it.",
            2: "Its lord sits in the house of savings and speech. A firm that "
               "grows from its own income, with a careful eye on cash, would "
               "be your kind of firm.",
            3: "Its lord sits in the house of courage, which fits a founder "
               "who sells in person and learns each skill on the way.",
            4: "Its lord sits in the house of home. You may prefer to build "
               "near your roots, from a base that nobody can take from you.",
            5: "Its lord sits in the house of ideas. Something you invented "
               "yourself may hold you longer than something you only resell.",
            6: "Its lord sits in the house of daily work, so you may found a "
               "thing by fixing a problem that others complain about.",
            7: "Its lord sits in the house of partners. Even as a founder you "
               "tend to think in pairs, and the first person you ask matters.",
            8: "Its lord sits in the house of change. You may take over, "
               "repair or turn around something old instead of starting on an "
               "empty field.",
            9: "Its lord sits in the house of teachers. A mentor, a belief or "
               "a foreign example may stand behind what you found.",
            10: "Its lord sits in the house of career, so being visible and "
                "being responsible may go together easily for you.",
            11: "Its lord sits in the house of gains and friends. Your network "
                "may become your first market, and your first helpers too.",
            12: "Its lord sits in the house of distant places. You may build "
                "quietly, far from home or for people you rarely see.",
        },
        "Write down three decisions that only you can take. Everything else "
        "can have another owner.",
    ),
    "partner": WayWords(
        "Partner", "a firm for two or more, with divided duties",
        "A partner shares the work, the worry and the result. It is read from "
        "the 7th house of trade and partnership. The old texts name trade "
        "there. Reading it for a business partner is the usual modern step.",
        {
            "clear": "The signs for this role are many. Working next to an "
                     "equal may bring out things in you that working alone "
                     "does not.",
            "fair": "The signs are mixed. A partnership may work well when "
                    "each person has their own field, and less well when both "
                    "do everything.",
            "light": "Few signs point to this role. That says nothing about "
                     "the people you know. It only means that shared "
                     "decisions may feel slow to you.",
        },
        {
            1: "Partners may come to you by themselves, because the lord of "
               "this house sits in your 1st house.",
            2: "A partner may come through the family or through matters of "
               "money, since the lord of this house sits in your 2nd. Clear "
               "shares keep such a bond friendly.",
            3: "A neighbour, a cousin or a person from an old chat group could "
               "become the partner, for the lord of this house sits in your "
               "3rd.",
            4: "With the lord of this house in your 4th, a partner may come "
               "from your home town, or the shared work may begin at a kitchen "
               "table.",
            5: "A shared course, hobby or creative project can be the meeting "
               "point, as the lord of this house sits in your 5th.",
            6: "The lord of this house sits in your 6th, so a present or "
               "former colleague may be the partner. Duties set out in writing "
               "help two hard workers stay friends.",
            7: "The lord of this house sits in its own house, which keeps the "
               "subject of partnership strong and simple: you may look for one "
               "equal, not for five helpers.",
            8: "With the lord of this house in your 8th, shared money is the "
               "point that needs the clearest words. The depth of such a "
               "partnership can be its strength.",
            9: "A teacher, a fellow traveller or a person from another region "
               "may be the partner, because the lord of this house sits in "
               "your 9th.",
            10: "The lord of this house sits in your 10th, so a partner may "
                "enter through your career, for instance as a client who likes "
                "how you work.",
            11: "Friends and large groups are the natural meeting point, for "
                "the lord of this house sits in your 11th.",
            12: "With the lord of this house in your 12th, a partner may live "
                "in another city or country, and much of the work may happen "
                "by message.",
        },
        "Before any shared project, let each person write down who does what, "
        "and then compare the two lists.",
    ),
    "freelancer": WayWords(
        "Freelancer", "one skill, many clients, no staff",
        "A freelancer sells a skill by the hour or by the piece and carries no "
        "shop on their back. It is read from the 3rd house, the house of "
        "courage, hands and messages.",
        {
            "clear": "The signs for this role are many. Your own hands and "
                     "your own voice may be enough to begin with, and you tend "
                     "to like it that way.",
            "fair": "The signs are in the middle. Freelance work may suit you "
                    "for a season or for one type of client, more than as a "
                    "whole life plan.",
            "light": "Few signs point to this role. Asking for the next order "
                     "again and again may wear you down, so regular clients "
                     "or a team could matter more.",
        },
        {
            1: "The lord of the 3rd house sits in your 1st, so the skill you "
               "sell may be one that people already link with you.",
            2: "With the 3rd lord in your 2nd house, the skill may involve "
               "voice, words, food or figures.",
            3: "The 3rd lord stays in its own house. Writing, design, repairs, "
               "media or any craft of the hands may be what you sell.",
            4: "Because the 3rd lord sits in your 4th house, you may work best "
               "from home, with skills around houses, vehicles or comfort.",
            5: "The 3rd lord in your 5th house favours creative or teaching "
               "skills, the kind that also look like play.",
            6: "Solving small urgent problems may be the skill, as the 3rd "
               "lord sits in your 6th house. Think of support, repairs or "
               "corrections.",
            7: "Since the 3rd lord sits in your 7th house, dealing with people "
               "may itself be the skill: sales, mediation or representation.",
            8: "Research, analysis or restoring old things may be the skill, "
               "for the 3rd lord sits in your 8th house.",
            9: "With the 3rd lord in your 9th house, translation, travel, "
               "training or writing about a subject you believe in may suit.",
            10: "The 3rd lord in your 10th house points to a skill that is "
                "shown in public and builds a name with each order.",
            11: "One client may bring the next through a group, because the "
                "3rd lord sits in your 11th house. Skills for communities and "
                "events fit too.",
            12: "As the 3rd lord sits in your 12th house, clients may be far "
                "away, and quiet work done alone may be the product.",
        },
        "Keep a list of past clients and write to one of them every week, also "
        "in weeks with enough work.",
    ),
    "side": WayWords(
        "Side project", "something of your own next to a job",
        "A side project keeps the pay slip and adds a small thing of your own. "
        "It is read from the 6th house of daily work, and from its link with "
        "the 7th house of trade.",
        {
            "clear": "The signs for this mix are many. A fixed working day may "
                     "give your own idea the calm it needs, and the idea may "
                     "make the job lighter.",
            "fair": "Part of the signs are there. The mix may go well as long "
                    "as the project stays small and has its own hours.",
            "light": "Few signs point to this mix. Two kinds of duty at once "
                     "may feel like two half things, so one path at a time "
                     "could be more restful.",
        },
        {
            1: "The 6th lord sits in your 1st house, so you tend to take duty "
               "personally. The project may need a fixed closing hour.",
            2: "With the 6th lord in your 2nd house, the job may feed the "
               "savings while the project stays free to grow slowly.",
            3: "The 6th lord in your 3rd house may put both into your phone. "
               "A second number keeps them apart.",
            4: "Because the 6th lord sits in your 4th house, the project may "
               "live at home. One table that is never cleared can do wonders.",
            5: "The 6th lord in your 5th house suits a project that began as a "
               "hobby, such as teaching, games, craft or design.",
            6: "The 6th lord stays in its own house. Your job may already show "
               "you a daily problem that a small service could solve.",
            7: "Since the 6th lord sits in your 7th house, the job may teach "
               "you about customers. What belongs to the employer has to stay "
               "there.",
            8: "With the 6th lord in your 8th house, a quiet project without a "
               "public opening may suit, such as research or restoring things.",
            9: "The 6th lord in your 9th house fits weekend teaching, guiding "
               "or writing next to regular work.",
            10: "Your position may open doors for the project, as the 6th "
                "lord sits in your 10th house. A word with the employer keeps "
                "it clean.",
            11: "With the 6th lord in your 11th house, colleagues and friends "
                "may become the first customers.",
            12: "As the 6th lord sits in your 12th house, early mornings or "
                "late evenings may be the project's time, so rest needs a "
                "place in the plan as well.",
        },
        "Give the project two fixed hours a week, and read your job contract "
        "once for what it says about outside work.",
    ),
}


# --- Who does what ----------------------------------------------------------

class Task(NamedTuple):
    """One of the seven tasks that every firm has."""

    short: str  # one word for the drawing
    name: str
    lines: dict[str, str]  # for "strong", "medium" and "weak"


TASKS = {
    "Sun": Task("Deciding", "Deciding and standing in front", {
        "strong": "You may take the final word without losing sleep over it.",
        "medium": "Deciding goes well once the facts are on the table.",
        "weak": "A trusted person who says \"go\" can save you days.",
    }),
    "Moon": Task("Listening", "Listening to customers", {
        "strong": "You often sense what people want before they say it.",
        "medium": "Two good questions tend to bring out the wish.",
        "weak": "A short form or a friendly colleague may listen better.",
    }),
    "Mars": Task("Starting", "Starting and pushing through", {
        "strong": "The first step and the hard phone call may be yours.",
        "medium": "A date on the wall tends to get you moving.",
        "weak": "Someone who loves beginnings can open the door for you.",
    }),
    "Mercury": Task("Selling", "Selling, writing and accounts", {
        "strong": "Offers, sums and quick replies may be easy for you.",
        "medium": "Templates and a fixed hour for accounts help here.",
        "weak": "Books and contracts are good tasks to hand over early.",
    }),
    "Jupiter": Task("Planning", "Planning and giving advice", {
        "strong": "People may pay for your judgement, not only your hours.",
        "medium": "Your plans gain from one experienced reader.",
        "weak": "A mentor can hold the long view while you do the work.",
    }),
    "Venus": Task("Design", "Design and good relations", {
        "strong": "You may make things pleasant, from the box to the tone.",
        "medium": "With a good example before you, your taste is sound.",
        "weak": "A designer or a warm host can be worth their fee.",
    }),
    "Saturn": Task("Delivery", "Routine, records and delivery", {
        "strong": "What you promise for Friday tends to arrive on Friday.",
        "medium": "A weekly checklist may keep the routine alive.",
        "weak": "Fixed reminders, or a patient organiser, fill this gap.",
    }),
}


# --- The dasha lords on both paths ------------------------------------------

# For each planet: what its antardasha may do for a job, and for a business of
# your own.
PATH_LORDS = {
    "Sun": (
        "In a job, its time tends to bring you closer to the people in charge.",
        "In your own business, customers may want to deal with you in person.",
    ),
    "Moon": (
        "In a job, shifts, teams or duties may change more often.",
        "In your own business, everyday goods and services for families may "
        "draw more interest.",
    ),
    "Mars": (
        "In a job, targets and technical tasks may suit you, and slow "
        "approvals may not.",
        "In your own business, it favours a small, quick trial over a long "
        "plan.",
    ),
    "Mercury": (
        "In a job, reports, training and internal openings may come up.",
        "In your own business, talks with buyers and suppliers tend to pick "
        "up.",
    ),
    "Jupiter": (
        "In a job, a senior person may guide you or give you more trust.",
        "In your own business, word of mouth may do part of the selling.",
    ),
    "Venus": (
        "In a job, a pleasant team may matter more than a new title.",
        "In your own business, a fresh look or a good partner may lift the "
        "mood.",
    ),
    "Saturn": (
        "In a job, long service and reliability tend to be counted.",
        "In your own business, regular customers matter more now than new "
        "ones.",
    ),
    "Rahu": (
        "In a job, a new technology or an unusual department may open up.",
        "In your own business, buyers may appear from places you never aimed "
        "at.",
    ),
    "Ketu": (
        "In a job, expert work in a quiet corner may please you most.",
        "In your own business, it tends to show which offer you could drop.",
    ),
}


# --- Fits best with ---------------------------------------------------------

class PartnerWords(NamedTuple):
    """The words for one type of business partner."""

    name: str
    about: str  # two sentences
    helps: str


PARTNERS = {
    "Sun": PartnerWords(
        "The captain",
        "This partner decides, stands in front and signs with a full name. "
        "You may gain a clear direction, and need a field in which your own "
        "word is final.",
        "Agree on who speaks for the firm in public.",
    ),
    "Moon": PartnerWords(
        "The host",
        "This partner remembers every customer's name and feels at once "
        "when somebody is unhappy. Plans may change with the mood of the day.",
        "Settle prices and dates in the morning, in writing.",
    ),
    "Mars": PartnerWords(
        "The engine",
        "This partner calls, builds, drives there and gets it done before "
        "others have discussed it. Patience with forms and slow clients tends "
        "to be short.",
        "Let one person start things and the other one finish them.",
    ),
    "Mercury": PartnerWords(
        "The trader",
        "This partner sells, calculates and writes the offer while still on "
        "the phone. You may gain speed and contacts, and have to ask which of "
        "ten ideas is the real one.",
        "Look at the accounts together on a fixed day.",
    ),
    "Jupiter": PartnerWords(
        "The adviser",
        "This partner brings experience, a good name and calm judgement. "
        "Customers may trust the firm sooner. Details of the day can slip "
        "through, because the view is so wide.",
        "Put one practical person in charge of the calendar.",
    ),
    "Venus": PartnerWords(
        "The charmer",
        "This partner makes the place, the product and the talk pleasant. "
        "Customers may come back for the feeling alone. Hard words to a late "
        "payer are not their strength.",
        "Decide early who writes the reminder when a bill stays open.",
    ),
    "Saturn": PartnerWords(
        "The organiser",
        "This partner keeps lists, watches costs and delivers on the day. You "
        "may gain a floor under your feet. New ideas have to wait for a free "
        "line in the plan.",
        "Keep a small fixed budget for experiments, so that both get a turn.",
    ),
}

# The sign on the 7th house: the customers who may suit you.
CUSTOMERS = {
    "Aries": "People who decide quickly, dislike waiting and pay for speed. "
             "They may leave as fast as they came, unless you surprise them "
             "again.",
    "Taurus": "People who want quality they can touch and who stay with a "
              "seller for years. They may need a long time before the first "
              "purchase.",
    "Gemini": "Curious, talkative buyers, often students, writers or traders "
              "themselves. They compare everything, and a quick reply tends to "
              "win them.",
    "Cancer": "Families, and buyers who want to feel looked after. A kind word "
              "may count more with them than a discount.",
    "Leo": "People who enjoy being treated as someone special. They may pay "
           "well for style and for a seller who remembers their name.",
    "Virgo": "Careful buyers who read the label and ask about every detail. "
             "Once the work is correct, they tend to stay and to send others.",
    "Libra": "Couples, firms and buyers with taste, who like a fair deal and a "
             "friendly tone. They may take time to choose between two good "
             "options.",
    "Scorpio": "People with a serious or private matter who want discretion. "
               "Trust grows slowly with them and then holds.",
    "Sagittarius": "Travellers, learners and people with a cause. They may buy "
                   "because of what you stand for, and they like an honest "
                   "story.",
    "Capricorn": "Firms, offices and older or very busy people who want "
                 "reliability. They bargain hard once and may then sign for "
                 "long.",
    "Aquarius": "Groups, communities and buyers who like new technology. They "
                "may forgive a rough edge if the idea is fresh.",
    "Pisces": "Dreamers, artists and people who need help with something that "
              "is hard to explain. Clear terms protect both sides here.",
}

# The house of the 11th lord: how the customers may hear about you.
NEWS_TRAVELS = {
    1: "They may hear of you because you are seen. Your own face and name can "
       "do more than a logo.",
    2: "The family and its circle may pass your name on, and a tasting, a "
       "sample or a clear price can do the rest.",
    3: "Messages, short videos, leaflets and the people on your street may "
       "carry the news.",
    4: "The neighbourhood may come first. A board outside the house, or the "
       "people of your home town, can spread the word.",
    5: "Workshops, shows, games and creative posts may bring them, above all "
       "the younger ones.",
    6: "They may come because you solved a problem for a colleague, or because "
       "a competitor did not.",
    7: "One satisfied buyer may bring the next, and partners may open their "
       "own address book.",
    8: "The news may travel quietly, from one person in need of a solution to "
       "another.",
    9: "Teachers, travel, articles and people of other regions may carry your "
       "name further than you expect.",
    10: "Your position or a visible piece of work may be the best "
        "advertisement.",
    11: "Groups, clubs and online communities may be the place, since friends "
        "of friends count for a lot here.",
    12: "Distant contacts may bring them, for example platforms abroad, "
        "travellers or large institutions.",
}

# The planet that colours the 7th house: why customers may come back.
KEEPS = {
    "Sun": "They may come back for a clear word and a person who takes "
           "responsibility.",
    "Moon": "They may come back because they felt understood, even when "
            "something went wrong.",
    "Mars": "They may come back because you act at once when there is a "
            "problem.",
    "Mercury": "They may come back for quick answers and terms that are easy "
               "to follow.",
    "Jupiter": "They may come back for honest advice, including the advice to "
               "buy less.",
    "Venus": "They may come back because it was pleasant, from the first hello "
             "to the packing.",
    "Saturn": "They may come back because the delivery is on time, every "
              "time.",
    "Rahu": "They may come back to see what is new, so a fresh offer now and "
            "then matters.",
    "Ketu": "They may come back because hardly anybody else knows this one "
            "thing so well.",
}
