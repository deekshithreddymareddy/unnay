"""Wealth: the word tables of the Money and Wealth Report.

The first part is for the chapters that all reports share. The houses are the
11th for income, the 2nd for savings, the 9th for fortune and the 5th for
judgement (Brihat Parashara Hora Shastra 11.3, 11.6, 11.10 and 11.12; 34.2-7
names the 5th and 9th specially for wealth). Jupiter is the planet of wealth in
Phaladeepika 15.16, and 2.6 gives Venus comfort and stored goods.

The second part has the tables of the report's own chapters. Nothing here may
say what to do with money on a certain date. It describes habits and kinds of
work.
"""

from ...topic_timing import TopicRules
from ..book_facts import MonthTheme, Role, Topic
from ..timing_words import WindowNames
from .questions import TALKS
from .work_sky import WORK_PASSING

RULES = TopicRules(
    houses={
        11: (4, "income"), 2: (3, "savings"), 9: (2, "fortune"),
        5: (2, "judgement and skill"),
    },
    planets={
        "Jupiter": (2, "is the natural planet of wealth"),
        "Venus": (1, "is a natural planet of comfort and stored goods"),
    },
)

HOUSES = {
    11: "The 11th house is the door through which money comes in. Payments, "
        "bonuses, regular customers and the people who send them to you are "
        "read here.",
    2: "The 2nd house is the cupboard behind that door. It shows what is "
       "still there at the end of the month, and how calmly you can talk "
       "about it.",
    9: "The 9th house is the tailwind: good advice, good timing and the "
       "elders or teachers who think well of you. It does not earn by itself, "
       "yet it often decides where your effort lands.",
    5: "The 5th house is the head that makes the plan. Study, ideas and sound "
       "judgement belong to it, and so does the moment when a clever thought "
       "turns into something people pay for.",
}

ROLES = {
    "Sun": Role(
        "pay that follows your name and position",
        "The Sun links income with standing. In its time pay may follow "
        "responsibility, a clear title or the approval of somebody senior, "
        "and a price named with quiet confidence tends to be accepted sooner.",
    ),
    "Moon": Role(
        "money in waves, close to people and daily needs",
        "The Moon brings money in waves. Work with food, care, homes or the "
        "wider public may do well, while the amount can change from month to "
        "month. A buffer takes the mood out of it.",
    ),
    "Mars": Role(
        "earning by effort, speed and technical skill",
        "Mars earns by doing. Overtime, repairs, projects with a deadline and "
        "work that others find too hard may pay well now. Money can also "
        "leave at the same speed, because waiting feels like losing.",
    ),
    "Mercury": Role(
        "several small sources, talks and trade",
        "Mercury likes many small streams more than one wide river. Side "
        "work, writing, numbers, messages and dealing may all bring something "
        "in, and a tidy list of who owes you an answer is worth real money.",
    ),
    "Jupiter": Role(
        "growth, trust and paid knowledge",
        "Jupiter tends to widen income through trust. People may pay for what "
        "you know, pass your name on or offer a larger role. Expenses like to "
        "grow along with it, because everything looks affordable.",
    ),
    "Venus": Role(
        "pleasant work, design and good relations",
        "Venus earns by pleasing. Design, beauty, hospitality, music and a "
        "kind way with customers are favoured in its time. The same taste "
        "wants its share, so comforts may claim a part of what arrives.",
    ),
    "Saturn": Role(
        "slow, regular pay and tidy books",
        "Saturn pays late and pays reliably. Long contracts, patient work and "
        "simple living may build more than a lucky month could. The early "
        "part of its time often feels tight until the routine holds.",
    ),
    "Rahu": Role(
        "unusual sources and quick changes",
        "Rahu opens odd doors: new technology, distant customers or a kind of "
        "work that had no name ten years ago. Income may jump and drop, and "
        "an offer that glitters deserves a second, slower reading.",
    ),
    "Ketu": Role(
        "less interest in money, more in mastery",
        "Ketu loosens the grip on figures. You may care more about doing one "
        "thing very well, and income then tends to come from a rare skill. "
        "Bills and reminders like to be forgotten in such a time.",
    ),
}

MONTHS = {
    1: MonthTheme(
        "You are your own best argument this month. How you appear and how "
        "clearly you say what you do may influence what people offer you.",
        ("Write one sentence that says what people pay you for",
         "Renew the photo, card or page where customers find you"),
        ("Spending on looks to feel more confident",
         "Lowering a price before anybody has asked"),
        quiet="How you appear and how clearly you say what you do are worth "
              "polishing this month, so that they are ready for busier ones.",
        quiet_try=("Write one sentence that says what people pay you for",
                   "Gather a few examples of finished work in one place"),
    ),
    2: MonthTheme(
        "The cupboard itself is the theme: what is in it, what is missing and "
        "who talks about it. Figures and family often share one table now.",
        ("Write down what is left over at the end of each week",
         "Speak with your family about one shared money habit"),
        ("A sharp word about who spent what",
         "Small treats that appear on the bill every single day"),
    ),
    3: MonthTheme(
        "Income may follow your feet and your phone this month. Short trips, "
        "calls and a bit of courage tend to bring more than waiting does.",
        ("Remind three people kindly about an open answer or payment",
         "Offer a small, clearly described service to a new contact"),
        ("Costs of travel and data that nobody adds up",
         "Promising a low price in the heat of a good talk"),
        quiet="Calls, messages and short trips are the theme this month. Use "
              "them to tidy your contacts and to hear what people need, more "
              "than to press for an answer.",
        quiet_try=("Update the list of people who owe you an answer",
                   "Write a short description of a service you could offer "
                   "later"),
    ),
    4: MonthTheme(
        "Money matters move home. The running costs of the house, the vehicle "
        "and daily comfort ask for a calm look.",
        ("Sort the papers and bills of the household into one folder",
         "Find one repair that is cheaper now than later"),
        ("Making the home nicer because the week was hard",
         "Carrying everybody's costs without saying a word"),
    ),
    5: MonthTheme(
        "Ideas have a price tag this month. A skill, a course or a creative "
        "habit may show you how it could earn its keep.",
        ("Put a price on one idea or lesson and tell two people about it",
         "Learn the one function of your tools that saves an hour a week"),
        ("Taking a chance because it feels like play",
         "Giving creative work away for praise alone"),
        quiet="Ideas are the theme this month. It is a good time to shape "
              "one, try it on a friend and work out what it could be worth "
              "later.",
        quiet_try=("Write down one idea or lesson and what it could cost",
                   "Learn the one function of your tools that saves an hour "
                   "a week"),
    ),
    6: MonthTheme(
        "This is a month for loose ends: late bills, corrections and the "
        "small print. Careful work may bring back money you had forgotten.",
        ("Check last month's bills line by line and query one mistake",
         "Deliver the piece of work that holds up a payment"),
        ("Arguing over a tiny sum until it costs a customer",
         "Taking on extra work with no agreed price"),
        strong="Income has support this month, and the theme is loose ends: "
               "late bills, corrections and the small print. Careful work "
               "may bring back money you had forgotten.",
    ),
    7: MonthTheme(
        "The other side of the counter comes into view. Customers, partners "
        "and the person you share costs with have a say in your income.",
        ("Agree in writing who pays for what, and by when",
         "Ask a good customer what they would like next"),
        ("Saying yes to terms you have not read",
         "Paying for harmony again and again"),
    ),
    8: MonthTheme(
        "Hidden figures come up: fees, old arrangements, money held together "
        "with others. It is a good month to look and a slow one to act.",
        ("List every subscription and automatic payment you have",
         "Ask for the missing paper in an old arrangement"),
        ("A secret about money that grows by being kept",
         "Counting on a payment that has no date"),
        strong="Income has support this month, while hidden figures also "
               "come up: fees, old arrangements and money held together with "
               "others. Read them closely before you agree to anything new.",
    ),
    9: MonthTheme(
        "The tailwind month. A teacher, an elder or someone from far away may "
        "see a possibility in your work that you had overlooked.",
        ("Ask a person you respect how they price their work",
         "Look at a course that could raise the value of your skill"),
        ("Believing that a good feeling replaces a plan",
         "Generous promises made on a festive evening"),
        quiet="Advice is the theme this month. A teacher, an elder or someone "
              "from far away may point to a possibility that is worth "
              "preparing.",
        quiet_try=("Ask a person you respect how they price their work",
                   "Read up on a course that could raise the value of your "
                   "skill"),
    ),
    10: MonthTheme(
        "Work and income stand side by side in full light. What you deliver "
        "now may be remembered when the next offer is made.",
        ("Show the result of your work in figures to the client or the "
         "person who decides",
         "Ask to talk about your rate or your pay, with your reasons on one "
         "page"),
        ("Costs that only serve the status of your job",
         "Working longer hours for the same amount without noticing"),
        quiet="Work and income stand side by side this month. Keep a record "
              "of what you deliver now, so that it is ready when you next "
              "talk about your rate or your pay.",
        quiet_try=("Note the results of your work in figures, for later",
                   "Put your reasons for a better rate or pay on one page"),
    ),
    11: MonthTheme(
        "The main door of income stands open in this month. Friends, groups "
        "and regular customers are the most likely to walk through it.",
        ("Send the invoice on the day the work is finished",
         "Tell your circle plainly which work you are free for"),
        ("Dividing a gain in your head before it has come",
         "Group plans where one person, often you, pays first"),
        quiet="Friends, groups and regular customers are the theme this "
              "month. Keep in touch and keep your invoices up to date; the "
              "bigger asks suit a stronger month.",
        quiet_try=("Send the invoice on the day the work is finished",
                   "Thank one regular customer or contact in person"),
    ),
    12: MonthTheme(
        "The flow turns outward: travel, rest, gifts and quiet costs. A clear "
        "limit makes generosity pleasant instead of surprising.",
        ("Set a limit for travel and gifts before the month begins",
         "Cancel one service you have not used since last year"),
        ("Late-night orders that seem small one by one",
         "Being too tired to open the envelope or the message"),
        strong="Income has support this month, while money also flows "
               "outward: travel, rest and gifts. Keep them inside a limit set "
               "before the month begins, and the good month stays good.",
    ),
}

# The book's own first sentence of a month card: the band of the month is
# about income, not about the Sun's theme (which may be costs).
NAMES = WindowNames(
    month_leads={
        "stronger": "{month} is one of your stronger months for "
                    "income{dasha}.",
        "ordinary": "{month} gives ordinary support to income{dasha}: steady "
                    "work pays.",
        "quieter": "{month} is one of your quieter months{dasha}: prepare "
                   "this theme rather than launch it.",
    },
    month_again={
        "stronger": "{month} is still one of your stronger months for income",
        "ordinary": "{month} is an ordinary month for income again",
        "quieter": "{month} is still one of your quieter months for income",
    },
)

# The shared chapters keep only sentences about money and work (or about
# nothing in particular), and name the four money houses as the rooms of the
# money map do.
TOPIC = Topic(
    "income", RULES, HOUSES, ROLES, MONTHS,
    keeps=frozenset({"money", "work"}),
    names=NAMES,
    passing=WORK_PASSING,
    areas={
        11: "income and gains", 2: "savings", 9: "fortune and good advice",
        5: "judgement, skill and ideas",
    },
    talk=TALKS["wealth"],
)


# --- The natural money style -----------------------------------------------

ELEMENTS = ("fire", "earth", "air", "water")  # of Aries, Taurus, Gemini, ...
ELEMENT_WORDS = {
    "fire": "fire, which wants to move",
    "earth": "earth, which wants to keep",
    "air": "air, which wants to exchange",
    "water": "water, which wants to protect",
}

# The element of the sign on the 2nd house, and where most of the seven planets
# stand in D2: "Sun", "Moon" or "both". Our own wording, a modern method.
# (name, what it tends to look like, one habit that suits it)
MONEY_STYLES = {
    ("fire", "Sun"): (
        "the Starter",
        "You tend to earn by going first. An open task, an empty shop or a "
        "question nobody answers can wake your energy, and money often "
        "follows that first step. Keeping the books of something that already "
        "runs may bore you, so the second year needs more care than the "
        "first.",
        "Find the person who likes finishing, and begin things together.",
    ),
    ("fire", "both"): (
        "the Torch Bearer",
        "You may earn by making others want to join. Part of you pushes ahead "
        "and part of you looks back to see who is coming along. Generosity is "
        "your quickest advertisement and also your quickest expense, because "
        "you like to pay for the round.",
        "Decide the cost of a generous gesture before you enter the room.",
    ),
    ("fire", "Moon"): (
        "the Warm Host",
        "Money tends to reach you through people who feel welcome with you. "
        "You give energy, remember birthdays and often earn from loyalty more "
        "than from pressure. Pride can make it hard to mention the bill to "
        "somebody you have just looked after.",
        "Let a printed price list speak for you when the talk gets friendly.",
    ),
    ("earth", "Sun"): (
        "the Builder",
        "You tend to trust what can be touched, measured and repaired. Income "
        "may grow through skill that stands on its own feet, and you would "
        "rather own a good tool than a good story. Doing everything yourself "
        "is the hidden cost, since your hours have an end.",
        "Once a year, hand over one task that you only keep out of habit.",
    ),
    ("earth", "both"): (
        "the Gardener",
        "You may think in seasons. Something is planted, something is watered "
        "and something is ready, and you tend to keep all three going at "
        "once. Others can find you slow until they compare the result after "
        "five years. Dry beds are sometimes watered far too long.",
        "Give each plan a date on which you look at it with fresh eyes.",
    ),
    ("earth", "Moon"): (
        "the Storekeeper",
        "A full shelf lets you sleep well. You tend to save in small regular "
        "steps, know the price of daily things and take care of what you "
        "have. Family may rely on your reserves. The cost is worry, which can "
        "go on counting when there is already enough.",
        "Write down the amount that means enough, and read it on worried "
        "days.",
    ),
    ("air", "Sun"): (
        "the Negotiator",
        "You tend to earn with words, terms and good timing. A talk about "
        "conditions can be fun for you where others feel embarrassed, and you "
        "may spot a fair middle quickly. A new deal is sometimes more "
        "exciting than the delivery of the last one.",
        "Close one agreement completely before you open the next.",
    ),
    ("air", "both"): (
        "the Connector",
        "Your capital is the list of people you know and what each of them "
        "needs. You may earn by bringing two sides together, explaining or "
        "translating. Income can come from several directions, which is "
        "pleasant to talk about and harder to keep track of.",
        "Keep one page with all your sources of income, and update it "
        "monthly.",
    ),
    ("air", "Moon"): (
        "the Diplomat",
        "You tend to earn because people like to deal with you again. Fair "
        "words, patience and a feeling for the other side may bring steady "
        "customers. Your own price can be the thing you explain least "
        "clearly, since you already see why it might be too much for them.",
        "Practise saying your price aloud, followed by a pause.",
    ),
    ("water", "Sun"): (
        "the Diver",
        "You may earn where others do not look. Research, repairs, sensitive "
        "matters or a difficult specialty can hold you for years, and you "
        "tend to keep figures to yourself. Secrecy protects you, and it also "
        "keeps away the people who could bring you work.",
        "Tell one trusted person each month what you are able to do.",
    ),
    ("water", "both"): (
        "the River Pilot",
        "You tend to feel where things are moving before the numbers show it. "
        "Income may rise and fall with your involvement, so work you believe "
        "in pays better than work you only accept. A strong mood can also "
        "make a month look richer or thinner than it is.",
        "Look at the figures first and ask your feeling second, every Monday.",
    ),
    ("water", "Moon"): (
        "the Well Keeper",
        "Money is safety for the people you love, more than it is freedom for "
        "you. You tend to save for others, earn through care and remember who "
        "helped you. Your well is deep, and sometimes everybody draws from it "
        "except the person who keeps it.",
        "Give your own name a line in the family budget.",
    ),
}

# The sign on the 2nd house: how you hold what is yours.
SAVING_BY_SIGN = {
    "Aries": "Aries on this house holds money with a loose, quick hand. You "
             "may save in bursts, when there is a target, and forget about it "
             "once the target is reached.",
    "Taurus": "Taurus on this house holds on well. You may prefer one good "
              "thing to five cheap ones, and a familiar sum in reserve tends "
              "to calm you more than a clever plan.",
    "Gemini": "Gemini on this house likes to keep things moving. You may have "
              "two wallets, three lists and a good memory for prices, and "
              "still wonder where Tuesday's cash went.",
    "Cancer": "Karka (Cancer) on this house saves for the nest. How safe "
              "you feel about money may follow the mood at home, and old "
              "things with a story are hard for you to let go.",
    "Leo": "Leo on this house likes money to have style. You may give with "
           "pleasure, dislike counting coins in public and save best for "
           "something you can be proud of.",
    "Virgo": "Virgo on this house keeps receipts. You may notice a small "
             "mistake in a long bill, and you tend to enjoy making one tool "
             "or garment last for years.",
    "Libra": "Libra on this house wants money matters to be fair. You may "
             "split a bill to the last rupee for the sake of balance, and "
             "spend more easily when somebody chooses with you.",
    "Scorpio": "Scorpio on this house keeps figures private. You may hold a "
               "reserve that nobody knows about, and cut a cost completely "
               "from one day to the next once you have decided.",
    "Sagittarius": "Sagittarius on this house trusts that more is on the way. "
                   "You may spend gladly on books, journeys and guests, and "
                   "round figures in the hopeful direction.",
    "Capricorn": "Capricorn on this house saves like someone climbing stairs. "
                 "You may do without today so that a distant goal comes one "
                 "step closer, and rarely mention it.",
    "Aquarius": "Aquarius on this house has its own system. You may live "
                "simply for months and then spend on something nobody "
                "expected, often a tool, a gadget or a cause.",
    "Pisces": "Pisces on this house holds money like water in two hands. You "
              "may give before you count, and a quiet automatic habit tends "
              "to protect you better than strict rules.",
}

# The lord of the 11th house: how income likes to arrive.
INCOME_BY_LORD = {
    "Sun": "Your 11th lord is the Sun, so income likes to come with a title, "
           "a signature or the trust of someone in charge. Being overlooked "
           "can cost you more than being busy.",
    "Moon": "Your 11th lord is the Moon, so income may rise and fall like a "
            "tide. Regular contact with many people keeps the tide coming, "
            "above all where a daily need is served.",
    "Mars": "Your 11th lord is Mars, so income tends to answer to action. A "
            "call made today may do more than a perfect plan next month, and "
            "a little competition wakes you up.",
    "Mercury": "Your 11th lord is Mercury, so income likes words, numbers and "
               "variety. Several modest sources may suit you better than one "
               "large one, as long as somebody keeps the list.",
    "Jupiter": "Your 11th lord is Jupiter, so income tends to follow trust. "
               "What you know, teach or explain may pay you back, often "
               "through people who were helped earlier.",
    "Venus": "Your 11th lord is Venus, so income may arrive through good "
             "relations, taste and a pleasant manner. People tend to pay "
             "gladly where they also enjoy themselves.",
    "Saturn": "Your 11th lord is Saturn, so income likes order and time. It "
              "may start small, come late and then keep coming, which suits "
              "long agreements better than quick wins.",
}

# --- D2 --------------------------------------------------------------------

# What a planet in the Sun's or the Moon's hora says about money. Our own
# wording on Brihat Parashara Hora Shastra 7.13-16.
HORA_WORDS = {
    "Sun": {
        "Sun": "Its own half. Confidence may be one of your assets, and you "
               "tend to earn more when you decide yourself.",
        "Moon": "Here the Sun works by moonlight. Standing may come "
                "through the people you care for, before it comes through a "
                "title.",
    },
    "Moon": {
        "Sun": "The Moon is out in the daylight. You may earn with feeling in "
               "a busy, public place, and need quiet evenings to recover.",
        "Moon": "Its own half. A sense for what people need may feed your "
                "income, and saving for the home comes naturally.",
    },
    "Mars": {
        "Sun": "Mars likes this side. Effort may turn into income without "
               "long detours, above all where a task is urgent.",
        "Moon": "Mars has to slow down here. Energy may serve the family or a "
                "team first, and pay tends to improve when you name a clear "
                "end to the job.",
    },
    "Mercury": {
        "Sun": "Mercury is at ease in both halves. On this side your words "
               "may earn by leading, presenting and setting terms.",
        "Moon": "Mercury is at ease in both halves. On this side your words "
                "may earn by listening, explaining and keeping in touch.",
    },
    "Jupiter": {
        "Sun": "Jupiter likes this side. Advice with your own name on it may "
               "be worth more than you charge today.",
        "Moon": "Jupiter is a guest on this side. Wisdom may be given away "
                "over tea, so a polite border between a favour and paid work "
                "can help.",
    },
    "Venus": {
        "Sun": "Venus would rather be in softer light. You may pay for "
               "quality in order to impress, where you would be happier with "
               "comfort.",
        "Moon": "Venus likes this side. Taste, kindness and a sense of "
                "comfort may draw money gently towards you.",
    },
    "Saturn": {
        "Sun": "Saturn feels watched on this side. Work may be steady and "
               "still go unnoticed until you point to it yourself.",
        "Moon": "Saturn likes this side. Patience may become a quiet source "
                "of income, with customers who stay for years.",
    },
}

# How many of the seven planets are in a hora they like, and how we call it.
# In 20,000 random moments 3, 4 or 5 made up three quarters of all cases.
HORA_LEVELS = {
    "more": "This is a supportive count. Only about one chart in nine has six "
            "or seven.",
    "usual": "This is an ordinary count: about three charts in four have "
             "three, four or five.",
    "fewer": "This is a low count, which about one chart in eight has. It "
             "asks for a little more planning, and nothing else.",
}

# --- Jupiter and Venus -----------------------------------------------------

PLENTY_WORDS = {
    "Jupiter": {
        "strong": "Jupiter is the planet of growth and good counsel, and "
                  "yours can carry weight. Decisions that you make with a "
                  "wide view and some patience may serve you well, and others "
                  "could come to rely on your judgement in practical matters.",
        "medium": "Jupiter is the planet of growth and good counsel, and "
                  "yours works at an ordinary level. It tends to give back "
                  "what you bring: a plan you have thought through usually "
                  "grows, and a hasty yes mostly does not.",
        "weak": "Jupiter is the planet of growth and good counsel, and yours "
                "has less strength of its own. Hopes may run ahead of the "
                "figures, so a second opinion from a sober friend can be "
                "worth a great deal to you.",
    },
    "Venus": {
        "strong": "Venus stands for comfort, taste and what is stored at "
                  "home. Yours is firm, so an eye for quality may serve you "
                  "in work as well as in private life, and people tend to "
                  "enjoy what you have chosen or made.",
        "medium": "Venus stands for comfort, taste and what is stored at "
                  "home. Yours is of middle strength: pleasure and budget "
                  "usually keep the peace, with a small quarrel around "
                  "festivals and journeys.",
        "weak": "Venus stands for comfort, taste and what is stored at home. "
                "Yours is on the modest side, so spending may promise more "
                "joy than it brings. A day of waiting before a larger wish "
                "often shows whether it was yours at all.",
    },
}

# --- The four money lords in the twelve houses -----------------------------

# Short, calm words on Brihat Parashara Hora Shastra 24.13-24, 24.49-60,
# 24.97-108 and 24.121-132. Only money and standing are taken from the verses.
# Where a verse says nothing about money, the words come from the two houses.
LORD_WORDS = {
    2: {
        1: "earning through your own person and service to others",
        2: "savings that stand on their own feet",
        3: "courage, good sense and a careful hand with money",
        4: "comfort, a home and solid belongings",
        5: "money through knowledge and good ideas",
        6: "gains through competition, with a plan for savings",
        7: "savings linked with partners and customers",
        8: "land and reserves that are slow to reach, with a plan for savings",
        9: "hard work, skill and a good teacher",
        10: "respect at work and solid earnings",
        11: "diligence, a good name and income from many sides",
        12: "bold plans, with savings that need a plan",
    },
    5: {
        1: "learning, and care with what you own",
        2: "honour and earnings through knowledge",
        3: "skill of your own that you guard well",
        4: "a clear head, comfort and the role of an adviser",
        5: "sound judgement and loyal friends",
        6: "a mind that earns by solving problems",
        7: "respect and helpfulness in dealings with others",
        8: "patient research before results",
        9: "writing, teaching and a name that travels",
        10: "recognition for what you know",
        11: "learning and skill that turn into income",
        12: "ideas that ripen in quiet places",
    },
    9: {
        1: "good timing, learning and respect",
        2: "knowledge that people value and pay for",
        3: "support from siblings or equals",
        4: "comfort, a home and things that last",
        5: "learning and prosperity side by side",
        6: "modest steps that add up",
        7: "good fortune through other people",
        8: "fortune that takes its time",
        9: "a generous share of good openings",
        10: "a high place and the goodwill of many",
        11: "gains that come in day by day",
        12: "spending on guests and good causes",
    },
    11: {
        1: "a person whom gains tend to find",
        2: "income that turns into savings and skills",
        3: "handiness in many kinds of work",
        4: "gains through home, land and relatives",
        5: "gains through learning and pleasant work",
        6: "income after effort, perhaps away from home",
        7: "gains through a partner or their circle",
        8: "income with detours, so reserves matter",
        9: "gains through skill and good fortune together",
        10: "respect, clear thinking and an honest name",
        11: "gains in most things you take on",
        12: "income that likes to be spent on good causes",
    },
}

# --- Strengths -------------------------------------------------------------

# The money house with the most points in the sarvashtakavarga.
BEST_HOUSE = {
    2: ("Your strongest room: savings",
        "No money house of yours has more points than the 2nd. Keeping may "
        "come easier to you than earning, so a modest income can carry you "
        "further than others expect."),
    5: ("Your strongest room: judgement",
        "No money house of yours has more points than the 5th. Your head "
        "may be your best earner: learning, planning and a good idea tend to "
        "show in your income sooner or later."),
    9: ("Your strongest room: fortune",
        "No money house of yours has more points than the 9th. Teachers, "
        "elders and good timing may come to your side, so an honest question "
        "to the right person can save you months."),
    11: ("Your strongest room: income",
         "No money house of yours has more points than the 11th. Payment, "
         "contacts and results may find you more easily than most people, "
         "above all when many know what you do."),
}

# The strongest of the planets that stand behind your money.
BEST_PLANET = {
    "Sun": "You can stand behind a price without looking away. People tend to "
           "sense who answers for a result, and they may pay more gladly for "
           "that.",
    "Moon": "You notice what people are missing before they can name it. That "
            "feeling for daily needs may lead you to work that is asked for "
            "in every season.",
    "Mars": "You get things done while others still discuss them. A job that "
            "is finished on time, with clean edges, may be your best "
            "advertisement.",
    "Mercury": "You count, compare and explain with ease. A clear offer, a "
               "correct bill and a quick answer may be worth more to your "
               "customers than a low price.",
    "Jupiter": "People tend to trust your view of things. That trust may be "
               "the most valuable thing you own, because it brings work "
               "without advertising.",
    "Venus": "You make dealings pleasant. A friendly tone, good taste and "
             "small attentions may bring people back when the cheaper offer "
             "is long forgotten.",
    "Saturn": "You keep going. Regular work, simple needs and promises that "
              "are kept may build something in ten years that talent alone "
              "seldom reaches.",
}

# --- Leaks -----------------------------------------------------------------

# Where money likes to go: the planets in the 12th house, or its lord.
# (title, text, one habit)
SPENDING = {
    "Sun": (
        "Paying to look the part",
        "Some of your money may go into keeping up a position: the better "
        "seat, the larger gift, the bill you quickly reach for. It rarely "
        "feels like a cost, because it buys respect for an evening.",
        "Ask once a month which of your costs would stay if nobody saw them.",
    ),
    "Moon": (
        "Comfort for a tired day",
        "Food, small treats and things for the family may be bought by "
        "feeling more than by need. A hard day tends to end in an order, and "
        "ten such days make a surprising total.",
        "Plan one cheap pleasure in advance for the evening you know is hard.",
    ),
    "Mars": (
        "Speed that costs extra",
        "You may pay for things to happen now: express delivery, a quick "
        "repair, a new tool before the old one was checked. Anger can also be "
        "expensive, when a point of pride decides.",
        "Sleep on every purchase that begins with the word now.",
    ),
    "Mercury": (
        "Many small payments",
        "Apps, courses, gadgets, rides and fees may each be too small to "
        "notice. Together they tend to form the largest line of your month, "
        "and no single one of them looks guilty.",
        "Read your bank statement aloud to yourself on the first Sunday.",
    ),
    "Jupiter": (
        "A yes that came too easily",
        "Your generosity may run ahead of the account. Teachers, causes, "
        "relatives and guests can count on you, and a hopeful forecast often "
        "covers the gap until the month is over.",
        "Set aside an amount for giving, and let that amount say no for you.",
    ),
    "Venus": (
        "Beauty with a price tag",
        "Clothes, decoration, travel and good company may take more than "
        "planned, since each of them really does make life nicer. Quality is "
        "your excuse, and it is sometimes even true.",
        "Keep a wish list, and only choose from wishes older than a month.",
    ),
    "Saturn": (
        "Costs from delay",
        "Late fees, put-off repairs and cheap things that had to be replaced "
        "may take their part quietly. Saving at the wrong place can be an "
        "expensive kind of thrift.",
        "Pay what is due on a fixed day of the month, with tea and music.",
    ),
    "Rahu": (
        "The pull of the new",
        "Anything new, foreign or clever may call your wallet by name. The "
        "wish can be strong in the evening and strangely quiet a week later, "
        "when the parcel is already there.",
        "Wait one week for anything you had never heard of last month.",
    ),
    "Ketu": (
        "Looking away from figures",
        "You may simply not look. Old subscriptions, forgotten deposits and "
        "unread letters can leak for years, because figures feel like "
        "somebody else's subject.",
        "Ask a friendly, orderly person to go through the papers with you.",
    ),
}

# When the 2nd or the 11th lord stands in the 6th, 8th or 12th house. The
# research says to call this "savings grow with a plan".
SECOND_LORD_HARD = {
    6: ("Savings under daily pressure",
        "Your 2nd lord works in the house of tasks and rivals. Fees, disputes "
        "and the wish to be right may nibble at what you keep, while good "
        "records often bring it back.",
        "Savings grow with a plan here: one folder, one date, one amount."),
    8: ("Savings out of sight",
        "Your 2nd lord stands in the house of hidden and shared things. What "
        "you own may sit where it is hard to reach, or belong half to an old "
        "arrangement, so cash in hand can feel thin.",
        "Savings grow with a plan here: keep a part of them simple, visible "
        "and in your own name."),
    12: ("Savings with travel fever",
         "Your 2nd lord stands in the house of spending. Money may leave as "
         "quickly as it was set aside, mostly for good reasons, and a full "
         "month can end with an ordinary balance.",
         "Savings grow with a plan here: let them leave your account on the "
         "day the pay comes in."),
}
ELEVENTH_LORD_HARD = {
    6: ("Income that has to be asked for twice",
        "Your 11th lord stands among tasks and competitors. Payment may come "
        "after corrections, reminders or a longer queue, so a part of your "
        "earning power can get stuck in paperwork.",
        "Agree on the date of payment before the work begins."),
    8: ("Income with detours",
        "Your 11th lord stands in the house of change. A payment can be "
        "split, moved or held up by a decision you do not see, and a source "
        "may close before the next one opens.",
        "Plan each month with the money that has arrived, and treat the rest "
        "as a pleasant surprise."),
    12: ("Income that is spent on arrival",
         "Your 11th lord stands in the house of expenses. The date of a "
         "payment and the date of a larger cost may fall close together, as "
         "if the two had an appointment.",
         "Give every payment three days of rest before you use it."),
}

# The money house with the fewest points in the sarvashtakavarga.
LIGHT_HOUSE = {
    2: ("The cupboard is the lightest spot",
        "No money house of yours has fewer points than the 2nd. Earning "
        "may be easier for you than keeping, and the leak sits less in large "
        "costs than in the missing habit of setting something aside.",
        "Begin with an amount so small that skipping it would feel silly."),
    5: ("The plan is the lightest spot",
        "No money house of yours has fewer points than the 5th. Judgement "
        "may be good and still come too late, after the decision was made by "
        "mood, hurry or a persuasive friend.",
        "Write down the reason for a larger decision in one line before you "
        "make it."),
    9: ("The tailwind is the lightest spot",
        "No money house of yours has fewer points than the 9th. Help and "
        "good timing may be a little late, so plans that depend on a lucky "
        "break tend to cost you more than plans that do not.",
        "Build each plan so that it also works without help, and welcome the "
        "help if it comes."),
    11: ("The door is the lightest spot",
         "No money house of yours has fewer points than the 11th. Work may "
         "be done well and still be paid slowly or too modestly, because "
         "asking feels like the hardest part of the job.",
         "Send a friendly reminder on the first day a payment is late."),
}

# When Jupiter or Venus has little strength.
WEAK_PLENTY = {
    "Jupiter": (
        "Hopeful arithmetic",
        "Jupiter is one of your weaker planets. The picture of how things "
        "could go may be painted in warm colours, with the costs in pencil "
        "somewhere at the edge.",
        "Work out the plain version of a plan before the beautiful one.",
    ),
    "Venus": (
        "Comfort that does not comfort",
        "Venus is one of your weaker planets. You may spend on pleasant "
        "things and enjoy them less than expected, which invites the next "
        "attempt.",
        "Remember the three purchases you still enjoy, and look for more of "
        "that kind.",
    ),
}

# When the 12th house has more points than the 11th.
MORE_OUT = (
    "The way out is wider than the way in",
    "Your 12th house of expenses has more points than your 11th house of "
    "income. The old texts prefer it the other way round. Read calmly, it "
    "says that costs tend to find you without an invitation.",
    "Look at your fixed costs twice a year and let one of them go.",
)
FEW_HORAS = (
    "Planets outside their favourite half",
    "Few of your planets stand in the hora they like in D2. Money matters may "
    "not run by instinct, so what others do by feeling works better for you "
    "with a short written rule.",
    "Choose one rule for spending, and keep it for a year before you change "
    "it.",
)

# --- The five years --------------------------------------------------------

# One idea for each year. A level may come five times, so it has five ideas.
YEAR_IDEAS = {
    "good": (
        "It is a natural year to raise your rate or ask for a raise, or to "
        "offer something new.",
        "Regular customers and good references are easier to win in such a "
        "year, and they stay when it is over.",
        "What comes in above the usual may be a chance to make the next quiet "
        "year comfortable.",
        "Try to finish and bill the long jobs in this year, while answers "
        "tend to come quickly.",
        "A supportive year also suits teaching someone else a part of your "
        "work, so that it can grow.",
    ),
    "steady": (
        "Income tends to follow the hours and the care you put in, at an even "
        "pace.",
        "This is a fitting year to improve one skill that people already pay "
        "you for.",
        "Tidy accounts, clear prices and kept promises may do more for you "
        "now than a new idea.",
        "An even year is a good time to learn what your work really costs you "
        "in hours.",
        "Small raises in quality often become visible a year later, so this "
        "is when to begin them.",
    ),
    "careful": (
        "Think of this as the year of the roof: repair it while life is "
        "quiet.",
        "Simple living can feel like freedom in such a year, as long as it "
        "is your own choice.",
        "Payments may take longer, so a calm reserve and friendly reminders "
        "are worth a lot.",
        "It suits study, sorting and the slow preparation of something that "
        "may earn later.",
        "Comparing your year with that of a friend helps little. Your own "
        "steady habits count for more.",
    ),
    # A quieter year in which Jupiter touches the 2nd or 11th house in at
    # least half of the months (wealth.JUPITER_YEAR). The first sentence of
    # its card is JUPITER_QUIET_YEAR.
    "contacts": (
        "A contact, a referral or a small extra job is the likely shape of "
        "an opening this year.",
        "Say yes to the modest job that brings a new contact; small wins add "
        "up.",
        "It suits widening your circle: meet the people who could send you "
        "work in a stronger year.",
        "Let small jobs show your work to new people, and keep the larger "
        "asks for a stronger year.",
        "Keep a note of every new contact this year. Some of them may matter "
        "later.",
    ),
}
# This idea is only used in a year in which Jupiter touches neither the 2nd
# nor the 11th house, so that a Jupiter year is never "the year of the roof".
ROOF_IDEA = YEAR_IDEAS["careful"][0]
# The bridge between a quieter year (or stay) and Jupiter at a money door.
JUPITER_QUIET_YEAR = (
    "Your running periods are quieter this year, so expect openings through "
    "contacts and small wins rather than a jump."
)
JUPITER_QUIET_STAY = (
    "Jupiter touches your money house, but your running periods are quiet, "
    "so expect openings through contacts and small wins rather than a jump."
)

# The dasha of the lord OF a house, in calm words for work and money, adapted
# from Phaladeepika 20.2-13.
DASHA_WORDS = {
    1: "confidence and a better standing",
    2: "family support and earning through speech",
    3: "courage, good news and help from equals",
    4: "comfort at home and a firmer base",
    5: "respect for your advice and judgement",
    6: "getting ahead of rivals",
    7: "pleasant dealings with partners and customers",
    8: "old obligations settled, with a fresh rise afterwards",
    9: "good fortune and the favour of elders",
    10: "undertakings that succeed and a good name",
    11: "steady income and useful friends",
    12: "spending on good causes and honours far from home",
}

# One way to use a good and a careful window, by the lord of the antardasha.
GOOD_STEPS = {
    "Sun": "ask the client or the person who decides, and ask under your own "
           "name",
    "Moon": "stay visible to the people you serve, and keep your offer simple",
    "Mars": "take the difficult job with a clear end and a clear price",
    "Mercury": "write, call and follow up, because answers come by message",
    "Jupiter": "offer what you know, and let satisfied people speak for you",
    "Venus": "show work that pleases the eye, and deal with people you like",
    "Saturn": "aim for the long agreement instead of the quick success",
    "Rahu": "try the unusual source in a small, well-checked way",
    "Ketu": "offer the one skill in which few people can replace you",
}
CAREFUL_STEPS = {
    "Sun": "let results speak, and leave questions of rank for later",
    "Moon": "keep daily costs even, whatever the mood of the week says",
    "Mars": "take twice the usual time before you agree to a cost",
    "Mercury": "read every bill and message to the end",
    "Jupiter": "cut the plan in half and do that half well",
    "Venus": "enjoy what you already own, and repair what you like",
    "Saturn": "keep to a simple routine and expect answers to be late",
    "Rahu": "let exciting offers wait until they are dull enough to check",
    "Ketu": "open every letter on the day it comes",
}

# --- Fits best with --------------------------------------------------------

# Seven ways to earn, one for each planet. "houses" are two sides of life that
# belong to it. A modern method: it leans on the meanings of the houses (Brihat
# Parashara Hora Shastra 11) and on livelihood by planet (Phaladeepika 5).
INCOME_STYLES = {
    "Sun": {
        "name": "A steady salary", "houses": (6, 10),
        "what": "one employer, a fixed amount and a clear role",
        "fits": "Your duties, your title and your pay are written down here. "
                "A respected house behind you can free your mind for the work "
                "itself, and raises tend to follow visible responsibility.",
        "try": "Ask what the next step is called, in the organisation or "
               "with your main client, and what it needs.",
    },
    "Mercury": {
        "name": "Trade and dealing", "houses": (3, 7),
        "what": (
            "goods or services that pass through your hands, with a margin"
        ),
        "fits": "Here you stand in the middle, between those who make "
                "something and those who need it. Quick arithmetic, many "
                "contacts and a good memory for wishes tend to be your tools, "
                "and no two weeks look the same.",
        "try": "Note which questions customers ask you three times a week.",
    },
    "Mars": {
        "name": "Craft and technical skill", "houses": (3, 6),
        "what": "a trade in your hands, paid by the job or the hour",
        "fits": "This is income from a skill that can be seen at work: "
                "repairing, building, cooking, operating or coding. The "
                "result speaks for you, and a full order book tends to come "
                "from work that did not have to be done twice.",
        "try": "Take pictures before and after each job and show them.",
    },
    "Jupiter": {
        "name": "Teaching and advice", "houses": (5, 9),
        "what": "knowledge that others pay for, in lessons or by the hour",
        "fits": "People come to you with a question and pay for the answer. "
                "Teaching, training, guiding and explaining tend to grow by "
                "word of mouth, and your price can rise with experience "
                "instead of with longer hours.",
        "try": "Turn the advice you give most often into a fixed offer.",
    },
    "Venus": {
        "name": "Creative work", "houses": (1, 5),
        "what": "design, music, writing or beauty with your own signature",
        "fits": "What you offer carries your taste and is known by it. "
                "Income of this kind tends to be uneven, so a regular "
                "customer or a class on the side can give it a floor, and "
                "your name slowly becomes part of the price.",
        "try": "Show three finished pieces instead of thirty beginnings.",
    },
    "Saturn": {
        "name": "Rent-like steady income", "houses": (2, 4),
        "what": "income that repeats, such as a let room, a licence or a "
                "service contract",
        "fits": "Here money comes from things that were set up once and then "
                "looked after. A room that is let, a yearly service contract, "
                "equipment for hire or a licence tends to suit people who are "
                "patient and keep things in order.",
        "try": "Ask which of your jobs could become a yearly agreement.",
    },
    "Moon": {
        "name": "Team work with people", "houses": (7, 11),
        "what": "a shared result in a group that serves the public",
        "fits": "Several people pull one cart here: a "
                "shop, a clinic desk, a kitchen, a family firm or a service "
                "team. You tend to feel what the group and the public need, "
                "and a shared result often pays you better than a lonely one.",
        "try": "Agree early on how the team divides a good month.",
    },
}
# Said when "A steady salary" fits best, for people who work for themselves.
ANCHOR_CLIENTS = (
    "If you work for yourself, this reads as one or two anchor clients on a "
    "fixed monthly fee."
)
