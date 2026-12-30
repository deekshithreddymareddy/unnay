"""Topic tags for the sentences of the meaning tables.

Every book uses the same tables (planet in house, planet in sign, lord in
house, signs, nakshatras and transits). A career book should not print a tip
about romance, and a marriage book should not print a tip about clients. So
each sentence gets topic tags:

work    career, colleagues, clients, business and trade
money   income, spending, savings, bills and prices
love    partners, romance, marriage and affection
home    home, family, parents and relatives

A sentence with no tag is general and fits every book. A book names the tags
it keeps, and pick() leaves out every sentence with a tag outside them.

The tags come from keyword patterns. Some words mean something else in a
phrase ("spend time", "earn trust", "pay a price"), so PHRASES are taken out
of the sentence first, with their own tags. OVERRIDES give the tags of whole
sentences that the keywords get wrong; every table was read once for it.

This is our own method for choosing text (modern method). It changes no
astrology.
"""

import re

TAGS = ("work", "money", "love", "home")

# "house" is also the astrology word ("the seventh house", "your 7th
# house"). It counts as a home only when no ordinal stands before it.
_HOME_HOUSE = (
    r"(?<!first )(?<!second )(?<!third )(?<!fourth )(?<!fifth )(?<!sixth )"
    r"(?<!seventh )(?<!eighth )(?<!ninth )(?<!tenth )(?<!eleventh )"
    r"(?<!twelfth )(?<!hidden )(?<!\d[a-z][a-z] )(?<!\d\d[a-z][a-z] )"
    r"houses?"
)

# The keywords of each tag, as parts of a regular expression. They match whole
# words only, with small and capital letters alike.
KEYWORDS = {
    "work": (
        r"careers?", r"jobs?", r"colleagues?", r"bosse?s?", r"offices?",
        r"applications?", r"promotions?", r"clients?", r"customers?",
        r"seniors?", r"rivals?", r"projects?", r"business(?:es)?",
        r"trade", r"trading", r"traders?", r"employers?", r"employees?",
        r"workplaces?", r"professions?", r"professional(?:ly|s)?",
        r"managers?", r"deadlines?", r"contracts?", r"interviews?",
        r"salar(?:y|ies)", r"at work", r"working (?:day|days|life|style|week)",
        r"work life", r"your work", r"daily work", r"public role",
        r"people in charge", r"superiors?", r"job titles?", r"deals",
        r"shops?", r"shopkeepers?", r"public life", r"workload",
        r"paid work", r"work talk", r"work meetings?", r"roles?", r"posts?",
        r"sales", r"selling", r"targets?", r"assignments?",
        r"qualifications?", r"institutions?", r"overtime", r"commute",
        r"reputation", r"titles?",
    ),
    "money": (
        r"money", r"spend(?:s|ing|er|ers)?", r"spent", r"purses?",
        r"bills?", r"rupees?", r"banks?", r"banking", r"savings?",
        r"expenses?", r"expensive", r"prices?", r"incomes?",
        r"earn(?:s|ed|ing|ings)?", r"shopping", r"wealth", r"wealthy",
        r"financ\w*", r"budgets?", r"purchases?", r"buy(?:s|ing)?",
        r"bought", r"pay(?:s|ing|ment|ments)?", r"paid", r"payday",
        r"coins?", r"gains", r"salar(?:y|ies)", r"debts?", r"taxe?s?",
        r"fees?", r"rent", r"inheritance", r"assets?", r"luxur\w+",
        r"bargains?", r"cash", r"accounts", r"riches", r"profits?",
        r"possessions", r"funds?", r"reserves?", r"sums?",
    ),
    "love": (
        r"partners?", r"partnerships?", r"romance", r"romantic",
        r"love", r"loves", r"loving", r"lovers?", r"loved ones?",
        r"marriages?", r"married", r"marry(?:ing)?", r"spouses?",
        r"hugs?", r"fond(?:ness)?", r"affection(?:s|ate)?", r"bonds?",
        r"weddings?", r"courtship", r"flirt\w*", r"sweethearts?",
        r"beloved", r"intima\w+", r"matters of the heart",
        r"evenings? for two", r"life partners?", r"close ties",
    ),
    "home": (
        r"homes?", r"homeward\w*", r"households?", r"relatives?",
        r"family", r"families", r"mothers?", r"fathers?", r"parents?",
        r"parental", r"kitchens?", r"roofs?", r"domestic", r"siblings?",
        r"brothers?", r"sisters?", r"in-laws", r"propert(?:y|ies)",
        r"grandparents?", _HOME_HOUSE, r"housing", r"guests?",
        r"neighbou?rs?", r"neighbourhoods?", r"rooms", r"address",
        r"grew up", r"raised you", r"birthplace",
    ),
}

# Phrases in which a keyword means something else. They are taken out of the
# sentence before the keywords are matched, and their own tags are added.
PHRASES = {
    r"spend(?:s|ing)? (?:an? |the |one |every |more |less |some |much |"
    r"little |long |your |their )?(?:time|hours?|days?|evenings?|weekends?|"
    r"months|years?|afternoons?|mornings?|energy|effort|attention|breath)":
        frozenset(),
    r"spent (?:time|hours|days|years|energy)": frozenset(),
    r"(?:time|hours?|days?) spent": frozenset(),
    r"earn(?:s|ed|ing)? (?:you |the |your |their |a |real )?(?:\w+'s )?"
    r"(?:trust|respect|goodwill|loyalty|praise|place|right|keep|thanks|"
    r"credit)": frozenset(),
    r"to be earned": frozenset(),
    r"gains? (?:strength|ground|weight|speed|depth)": frozenset(),
    r"(?:has|have|had|with) (?:its|a) price": frozenset(),
    r"(?:gone|go|goes|going|went) home": frozenset(),
    r"project(?:s|ing)? (?:confidence|calm|authority|strength|warmth)":
        frozenset(),
    r"pay(?:s)? (?:a|the|its) price": frozenset(),
    r"at (?:a|the) price": frozenset(),
    r"the price of": frozenset(),
    r"pays? off": frozenset(),
    r"pay(?:s|ing)? attention": frozenset(),
    r"pays to": frozenset(),
    r"pay(?:s|ing)? (?:you )?back": frozenset(),
    r"fits? the bill": frozenset(),
    r"bank(?:s)? on": frozenset(),
    r"trade(?:s)?[- ]offs?": frozenset(),
    r"trade(?:s|d)? away": frozenset(),
    r"buy(?:s|ing)? time": frozenset(),
    r"fond of": frozenset(),
    r"love of (?:learning|books|knowledge|ideas|order|detail|beauty|"
    r"truth|words|music|freedom|study)": frozenset(),
    r"out of love for it": frozenset(),
    r"for the love of it": frozenset(),
    r"(?:feel|feels|felt|be|is|are) at home": frozenset(),
    r"at home (?:in|with|among|anywhere|here|there)": frozenset(),
    r"close to home": frozenset(),
    r"business partners?": frozenset({"work"}),
    r"partners? in (?:trade|business)": frozenset({"work"}),
    r"trading partners?": frozenset({"work"}),
    r"partners? in crime": frozenset(),
    r"mother tongue": frozenset(),
    r"home truths?": frozenset(),
}

_NONE = frozenset()
_WORK = frozenset({"work"})
_MONEY = frozenset({"money"})
_LOVE = frozenset({"love"})
_HOME = frozenset({"home"})

# Whole sentences whose keywords mislead, with their right tags. Every table
# was read once to fill this. tests/test_sentence_tags.py checks that each
# one is still a sentence of a table.
OVERRIDES: dict[str, frozenset] = {
    # General sentences that only borrow a keyword.
    "Losing a title or a patron can hurt you more than losing money.": _NONE,
    "Secrets tend to find you, and psychology, old family stories or "
    "mysteries of any kind may hold you for hours.": _NONE,
    "Rahu does well here, and you may meet useful people in places your "
    "family would find odd.": _NONE,
    "Set a gentle alarm for meals, bills and calls when you disappear into "
    "your own world.": _NONE,
    "The price can be a stern tone, and a habit of measuring even free hours "
    "by what they produced.": _NONE,
    "You tend to help without counting, love study and distant places, and "
    "hold to your principles even when it costs you something.": _NONE,
    "A careless public remark sometimes costs you part of the goodwill you "
    "have earned.": _NONE,
    "Study the easy chapter at home and take the hard one to a library.":
        _NONE,
    "Your love of big truths might leave little patience for slow "
    "listeners.": _NONE,
    "Your luck tends to be spent on others.": _NONE,
    "You may treat people evenly, speak pleasantly and profit from simply "
    "being yourself.": _NONE,
    "The price is a crowded phone, with many acquaintances and perhaps few "
    "who know how you really are.": _NONE,
    "You tend to spend yourself freely.": _NONE,
    "Kind speech is a real asset here.": _NONE,
    "Efforts of earlier years may start to pay here.": _NONE,
    "Boldness tends to pay here.": _NONE,
    "Unfinished business looks for a plan.": _NONE,
    "passion for a project, a game or a person, with some impatience": _NONE,
    "You like to be the one others count on, and a simple thank you in front "
    "of people can mean more than payment.": _NONE,
    "You keep the receipts, remember who promised what, and check a finished "
    "job once more before bed.": _NONE,
    "It tends to go into targets, schedules and standards, and you may be "
    "stricter with yourself than any boss would be.": _NONE,
    "A loaded ox cart moves slowly, and it brings the harvest home.": _NONE,
    "Once you are fond of a person, a house or a plan, you tend to stay with "
    "it and make it grow.": _NONE,
    "Your mind searches in the same way, for the next book, the better shop, "
    "the fuller answer.": _NONE,
    "Your discoveries tend to come home like trophies, and you tell them "
    "with drama.": _NONE,
    "You may wander off into new ideas, jobs or moods, yet you tend to come "
    "back to a few simple things that feel like home.": _NONE,
    "through fresh starts, generous patience and coming home again": _NONE,
    "You care like the head of a household.": _NONE,
    "This can make you a gifted negotiator, a sharp reader of contracts and "
    "a friend who is hard to fool.": _NONE,
    "Titles interest you less than command, and you may start a large "
    "project alone before the helpers have even been asked.": _NONE,
    "Rest, affection and good company are at home here.": _NONE,
    "The picture is a couch at the end of a working day, and Bhaga is the "
    "god who hands out each person's portion of good things.": _NONE,
    "In a group of friends, you are often the one who remembers who was "
    "promised a lift home.": _NONE,
    "The strain comes when you keep a one sided bargain too long, out of "
    "pride in being reliable.": _NONE,
    "Show a friend your work while it is still slightly unfinished, and ask "
    "what they enjoy about it.": _NONE,
    "by bending a little, trading fairly and staying independent": _NONE,
    "Sad stories tend to earn a discount from you, and you may wait for a "
    "sign where a plain decision was needed.": _NONE,
    "In everyday life that may be a sting when a classmate or colleague "
    "arrives first.": _NONE,
    "You may proofread a friend's application and remember the food they "
    "avoid.": _NONE,
    "Soil, old buildings, food or the history of money may interest you.":
        _NONE,
    "Big ideas are asked to pay their rent here.": _NONE,
    "Pushan walks ahead on the road, finds lost cattle and brings travellers "
    "home.": _NONE,
    "Hardship that would shake others may find you still standing, doing "
    "the next job.": _NONE,
    "Others may trust you with their houses, papers or money, because you "
    "treat them with care.": _NONE,
    "You tend to pick up tension between other people and may feel it is "
    "your job to mend it.": _NONE,
    "Even inside a group you love, you tend to stand a little apart.": _NONE,
    "Selling, teaching or simply telling a story may go well for you, and "
    "you like your pleasures with variety and plenty of company.": _NONE,
    "You climb slowly, keep your post in bad weather, and may forget that "
    "others are allowed to help.": _NONE,
    "Less noise and fewer roles tend to help you notice what still "
    "matters.": _NONE,
    "The question of who you are without your roles comes up.": _NONE,
    "Labels do not hold you for long, and you tend to drop a role just when "
    "others have got used to it.": _NONE,
    "Put one duty down each week, and notice that the house still stands "
    "without it.": _NONE,
    "Silence after a quarrel, dull routine and too many open messages can "
    "make your thoughts run in circles, often late in the evening when the "
    "house is quiet.": _NONE,
    "You may travel for learning, question the ideas you grew up with and "
    "gather wisdom from teachers who would refuse to sit at one table.":
        _NONE,
    "You may think about a new place, role or direction before the old one "
    "is wound up.": _NONE,
    "For a while a cause, a plan or a worry may fill the whole house.": _NONE,
    "Ask a colleague or neighbour how the weekend went, and stay for the "
    "answer.": _NONE,
    "Friends may help you generously at one time and cost you a good deal at "
    "another, and people outside your family can have a hand in your "
    "growth.": _NONE,
    "Friends can be a second family to you.": _NONE,
    "Friends tend to become a second family, and contentment comes in "
    "bright patches, mostly on days when you have stopped comparing.": _NONE,
    "Under the sharp edge there is a feeding, protective streak, like the "
    "six star mothers who raised Kartikeya.": _NONE,
    "Jyeshtha means the eldest, whatever your place in the family.": _NONE,
    "You may feel that you represent something larger than yourself, such "
    "as a family name, a school or an old craft.": _NONE,
    "Who said what at a gathering years ago, how an old family story goes, "
    "which line of a song made people cry, all this tends to stay with "
    "you.": _NONE,
    "A half answer may bother you until you have dug down to where a "
    "problem began, in a machine, a family story or your own mood.": _NONE,
    "You tend to look for what is hidden, whether it is a hard subject, a "
    "family story or the reason a system fails, and this can make you an "
    "unusually thorough researcher.": _NONE,
    "Names, dates and family jokes stay in your memory, and you can speak "
    "for a group with wit, though sometimes too grandly.": _NONE,
    "Solitude can also be your workshop, and a quiet room, an institution or "
    "a place far from home may see your finest work.": _NONE,
    "You trust effort before luck, expect little and may learn most while "
    "working under others or far from home.": _NONE,
    "You may write, draw or study in long private stretches, feel drawn to "
    "foreign subjects, or learn far from home.": _NONE,
    "You tend to sense what people want before they ask, work well far from "
    "your home town and make brave efforts for someone in need.": _NONE,
    "Good food, generous words and a full shelf of books tend to belong to "
    "your idea of wealth.": _NONE,
    "Films, music or spiritual questions can absorb you for hours, and a "
    "foreign place may feel oddly like home.": _NONE,
    "Mitra looks after bonds between people, so a letter answered after "
    "years or a seat saved for a late friend is your style.": _NONE,
    "Open hands win affection.": _NONE,
    "Venus adds a real appetite for good food, art and affection.": _NONE,
    "Small services are your way of being fond, and so, less happily, are "
    "small corrections.": _NONE,
    "You tend to show affection by providing: a packed lunch, a lift to the "
    "station, a form filled in on time.": _NONE,
    "Your affections run strong behind the smile.": _NONE,
    "You may protect your people fiercely, and treat a loved one's mood as "
    "your own weather.": _NONE,
    "The verses also note heavy moods, and a loved one who can talk you "
    "round.": _NONE,
    "You may be courteous to everyone, keep your word to the people you "
    "love, and find real nourishment in music, film or poetry.": _NONE,
    "Partnerships mean a lot to you, and a lonely victory can taste rather "
    "flat.": _NONE,
    "Slow partners and long meetings can wear out your patience.": _NONE,
    "Openings often reach you through someone who likes you, because you are "
    "the one who remembers birthdays and calls old colleagues.": _NONE,
    "Hopes can multiply faster than you can follow them, and being left out "
    "of a gathering may hurt more than a missed profit.": _NONE,
    "Test a strong belief by explaining it to someone who grew up quite "
    "differently.": _NONE,
    "Once in a while, join a group where you hold no post and just help with "
    "the chairs.": _NONE,
    "Write down what 'enough' looks like before you set the next target.":
        _NONE,
    "Libraries, retreats, foreign places and large institutions often feed "
    "an inner life that few people know about.": _NONE,
    "Reserve one evening a week for a plan that is only yours.": _NONE,
    "You tend to reinvent yourself, and hunger for experience can carry you "
    "into rooms where nobody from your circle has been.": _NONE,
    "A weekly game or walk with no target and no score tends to loosen the "
    "stern tone.": _NONE,
    "A favourite dish, a remembered song or a warm bed for a guest may say "
    "more than a speech from you, and your gentle sense of what is right "
    "wins goodwill.": _NONE,
    "Writing, games, performance or clever hobbies may turn practice into "
    "something people enjoy, and those who grew up near you can be your "
    "first audience.": _NONE,
    "That fighting mood can reach the wrong address, and those on your side "
    "sometimes get the hard tone.": _NONE,
    "The classical verse places this Moon far from its birthplace, moving "
    "about and doing well there.": _NONE,
    "slowly, through patience, calm speech and quiet reserves": _NONE,
    "Typing, mimicry, card games and quick sums may suit you, and you can "
    "talk your way out of a corner almost too smoothly.": _NONE,
    "You arrange rooms, teams and conversations well, and may redo a choice "
    "several times because one side still looks heavier.": _NONE,
    "Principles matter to you more than titles.": _NONE,
    "It tends to be a better season for research, repairs and honest sums "
    "than for big promises.": _NONE,
    "Old photographs, birthdays and the way each guest takes tea tend to "
    "stay in your memory.": _NONE,
    "Your taste shows in small touches, such as a well folded napkin, and a "
    "late guest can unsettle you.": _NONE,
    "Trade, settling arguments and making guests feel welcome tend to come "
    "naturally.": _NONE,
    "A captain's role or paying the whole restaurant bill with a flourish "
    "may suit you, and second place can feel very quiet.": _NONE,
    "Your words are persuasive and sometimes a shade more colourful than the "
    "facts, though your heart is softer than your sales pitch.": _NONE,

    # Work, where no work keyword stands.
    "In a heated meeting you tend to keep your manners while others lose "
    "theirs.": _WORK,
    "You may take on work that was not yours to do, carry it with quiet "
    "dignity and then feel hurt when nobody mentions it.": _WORK,
    "Recognition tends to arrive late here and through plain work.": _WORK,
    "By the time you feel sure enough to talk, the meeting has often moved "
    "on.": _WORK,
    "Prepare a point in advance and say it early, while the room is still "
    "fresh.": _WORK,
    "You may work for large groups, keep a rule even when nobody checks, and "
    "take on undertakings that need stamina more than applause.": _WORK,
    "Modest, patient skill in art, policy or support work can bring you "
    "more authority in the later part of life.": _WORK,
    "You may aim for a position nobody expected of you, and your outsider's "
    "eye often spots a shorter staircase to the top.": _WORK,
    "The strain is that you may treat an ordinary day like a contest, or say "
    "yes to work that belongs to someone else.": _WORK,
    "Ending work at a fixed hour, even with a task open, tends to keep you "
    "fresh.": _WORK,
    "You may be given responsibility because people trust your fairness, "
    "and work in teaching, law, public service or leadership can suit "
    "you.": _WORK,
    "Three working rules, short enough to remember, tend to help when "
    "pressure rises.": _WORK,
    "Work and personality are hard to pull apart.": _WORK,
    "Your best work tends to happen across a table.": _WORK,
    "When the room likes you, a yes might slip out before the terms are "
    "clear.": _WORK,
    "Your working path may have tunnels in it.": _WORK,
    "In a stuck phase it is tempting to blame the system, which rarely "
    "shortens the tunnel.": _WORK,
    "You tend to want work that means something.": _WORK,
    "Teach someone one of your tasks, so the work can run for a day without "
    "you.": _WORK,
    "It is tempting, though, to measure a good year only by its numbers.":
        _WORK,
    "Much of your best work may happen out of sight.": _WORK,
    "You may gain through service, competition, overtime or work in an "
    "unfamiliar place.": frozenset({"work", "money"}),
    "You may make your name with the file nobody wanted.": _WORK,
    "Pair up with someone who enjoys checklists and give them real credit.":
        _WORK,
    "People often feel hosted by you more than managed.": _WORK,
    "You may become known for a personal style, a skilled pen or the habit "
    "of taking charge, and standing tends to grow year by year after an "
    "uneven start.": _WORK,
    "Introduce yourself once in a while without mentioning what you do.":
        _WORK,
    "Standing might dip before it recovers.": _WORK,
    "Keep your list of skills up to date, so a change finds you prepared.":
        _WORK,
    "Its thanks tend to be modest, so your own measure of success matters.":
        _WORK,
    "Your position may come under review, sometimes simply because the work "
    "around you is being rearranged.": _WORK,
    "Keep a short record of finished work, so that your results can speak "
    "for you.": _WORK,
    "Recognition tends to lag, and shortcuts are noticed quickly.": _WORK,
    "If you keep your methods clean, the name you build in this period can "
    "outlast the pressure.": _WORK,
    "Work can open a side door.": _WORK,
    "A new field, technology or an unusual contact may lift you into view "
    "faster than the normal ladder, and the old text speaks of gain.": _WORK,
    "Attention tends to grow as well, including for small mistakes.": _WORK,
    "Learn one new tool properly and let your results introduce you.": _WORK,
    "Give a brief update each week, so that your quiet work stays "
    "visible.": _WORK,
    "More responsibility can be offered, together with more eyes on how you "
    "use it.": _WORK,
    "Ambition is turned up, along with the wish to be seen.": _WORK,
    "Authority often comes to you through reliability, and the cost can be "
    "long hours, lonely decisions and little applause on the way.": _WORK,
    "The old texts speak of ministers and farmers here, people who carry "
    "weight and wait for a harvest.": _WORK,
    "Fame can become the goal while the craft waits, and a quick climb may "
    "leave gaps that critics enjoy pointing out.": _WORK,
    "Hand over one visible task completely, including the credit for it.":
        _WORK,
    "The price of so much daylight is that a free Sunday can feel like "
    "wasted time and delegating like losing control.": _WORK,
    "Before you accept a new duty, decide which present one it replaces.":
        _WORK,
    "Tackle the one awkward conversation of the week before lunch on "
    "Monday.": _WORK,
    "Its shape may change more than once, the way the Moon does, before it "
    "feels right.": _WORK,
    "In public work you tend to look after people: clients, guests, learners "
    "or a team that feels like a family.": _WORK,
    "You may build a name through quality, reliability and good sense about "
    "costs rather than through noise.": _WORK,
    "Your public style is likely to be talkative, well informed and handy "
    "with words, figures or tools.": _WORK,
    "You often do your best work when your name is on it.": _WORK,
    "Careful work is your calling card.": _WORK,
    "The public sees tact, while your team may sometimes wait for a plain "
    "yes or no.": _WORK,
    "This is a climber's sign in the chart of work.": _WORK,
    "Systems, networks and work that serves many people tend to draw you.":
        _WORK,
    "Results often come through a team, though you like to choose your own "
    "method.": _WORK,
    "Your public work may have an artistic, gentle or helpful touch.": _WORK,
    "Kindness can also fill your day with unpaid extras, so fixed hours and "
    "written agreements tend to protect your best work.": _WORK,

    "Handled openly, a former rival can turn into a reliable partner.": _WORK,

    # Work and something else.
    "Leave work talk outside at mealtimes, for yourself and for others.":
        frozenset({"work", "home"}),
    "Choose two evenings a week when the front door closes on work.":
        frozenset({"work", "home"}),
    "Give work a shelf, a bag or a corner that gets closed in the evening.":
        frozenset({"work", "home"}),
    "Work talk and close talk tend to mix.": frozenset({"work", "love"}),
    "Two full calendars can end up deciding how much you see of each "
    "other.": frozenset({"work", "love"}),
    "Enter shared time in the calendar before the work meetings fill it.":
        frozenset({"work", "love"}),

    # Love, where no love keyword stands or a word misleads.
    "The Sun sets in the seventh house, so your wishes may step back while "
    "you study the other person's.": _LOVE,
    "A fair hearing can end such a quarrel fast.": _LOVE,
    "The seventh house gives Saturn strength, and a promise tends to be a "
    "serious matter for you.": _LOVE,
    "Put an evening of plain fun into the calendar with the same respect as "
    "a meeting.": _LOVE,
    "Teasing might tip into rivalry, especially when both of you want the "
    "last word.": _LOVE,
    "Learn something together that is new to both, so nobody is the "
    "expert.": _LOVE,
    "Settle small house questions by turns, one time your way and one time "
    "theirs.": frozenset({"love", "home"}),
    "Two people with firm ideas under one roof can clash over small things "
    "such as keys, guests and curtains.": frozenset({"love", "home"}),
    "Shared belief binds, while a difference in values tends to show only "
    "once daily decisions begin.": _LOVE,
    "Talk early about what each of you considers a good life.": _LOVE,
    "Put a date on every joint decision, even a date that can move.": _LOVE,
    "Someone beside you may have a real say in how much you save.":
        frozenset({"love", "money"}),
    "Much of what you gain may come through somebody beside you.":
        frozenset({"love", "money"}),
    "The person at your side often has ambitions of equal size.": _LOVE,
    "Key people may enter your life through messages, courses, short trips "
    "or the neighbourhood.": _LOVE,
    "Expecting a partner to be a teacher as well can be a heavy role for "
    "them.": _LOVE,
    "Distance may belong to your close ties, with people you meet far away "
    "or online.": _LOVE,
    "Agree on one unhurried talk a week with the person who counts most.":
        _LOVE,
    "Share one slow meal a week with someone close, with all phones out of "
    "reach.": _LOVE,
    "Promises between two people are looked at soberly.": _LOVE,
    "Space between two people may be needed, and is best spoken about.":
        _LOVE,
    "Distance may enter your one-to-one ties, sometimes only because you are "
    "busy inside yourself.": _LOVE,
    "Saying that you need quiet tends to be kinder than simply growing "
    "quiet.": _LOVE,
    "A celebration may be planned weeks ahead, the gift is generous, and the "
    "person you care for often feels like the guest of honour.": _LOVE,
    "When someone comes close quickly, you can grow restless and step back, "
    "which is easily read as a change of heart.": _LOVE,
    "You tend to choose a person who holds the same beliefs and still leaves "
    "you room to roam.": _LOVE,
    "Loyalty here is shown in practical ways, such as cooking, repairing, "
    "saving and staying.": _LOVE,
    "You may want equal rights, separate interests and freedom from fixed "
    "roles.": _LOVE,
    "You may love sleep, silence, travel or a life with a large private room "
    "in it, and money can leave quickly when you are tired or cross.": _MONEY,

    # Money, where no money keyword stands or a word misleads.
    "Money may come and go like a tide, sometimes through food, family ties "
    "or dealing with the public.": _MONEY,
    "Use a small part of each gain soon, so that the reward feels real.":
        _MONEY,
    "State the plain number first, and tell the exciting story "
    "afterwards.": _MONEY,
    "Speech often turns guarded when figures are mentioned.": _MONEY,
    "Firm figures tend to come harder to you.": _MONEY,
    "Travel, study abroad, guests, gifts and good causes may take a fair "
    "slice of what comes in, and distant places can feel strangely "
    "familiar.": _MONEY,
    "What you keep tends to come from what you dare.": _MONEY,
    "What you save seldom sits alone.": _MONEY,
    "There is real generosity in this, and you often value freedom more than "
    "a large balance.": _MONEY,
    "Early years can feel tighter than later ones.": _MONEY,
    "Comparing your portion with a cousin's rarely motivates you for long.":
        _MONEY,
    "Generosity tends to get muddled when gifts and expectations travel in "
    "one envelope.": _MONEY,
    "What comes in tends to go out again, often for a decent reason.":
        _MONEY,
    "The yearly total, though, can puzzle you.": _MONEY,
    "You can be clever at seeing value in what others have written off.":
        _MONEY,
    "Plans grow quickly now, and so can the costs that come with them.":
        _MONEY,
    "Settle group costs on the day itself, while everyone is still in a good "
    "mood.": _MONEY,
    "A simple plan for their costs keeps them light, and a rare inner "
    "discovery may come with them.": _MONEY,
    "Agree early on what is yours, what is theirs and what is common.":
        _MONEY,
    "Tell a friend why you want the thing, and listen for the weak spot in "
    "your story.": _MONEY,
    "restlessness at home, well spent on repairs and heavy cleaning": _HOME,

    # Home, where no home keyword stands.
    "Once a year, visit a place you might like to live in, just to keep the "
    "question open.": _HOME,
    "Take one familiar object along whenever you settle into a new room.":
        _HOME,
    "Brew the same tea each evening, wherever you happen to live.": _HOME,
    "Take a familiar object along when you change place or routine.": _HOME,
    "Roots are strong here.": _HOME,
    "Visit a new place for a few days before you decide it is not for you.":
        _HOME,
    "Because you do so much yourself, you can get bossy about how others "
    "hold the broom.": _HOME,
    "Your door tends to be open.": _HOME,
    "Set an end time when you invite people, and enjoy them fully until "
    "then.": _HOME,
    "Peace may wait for you at some distance from where you began.": _HOME,
    "A dripping tap repaired on the first day tends to stay a small "
    "matter.": _HOME,
    "Somewhere in this you tend to learn that rest depends less on the walls "
    "than on the mood inside.": _HOME,
    "A repair or a move may take up your evenings, and good friends might "
    "live too far away to drop in.": _HOME,
    "A move, a modern rebuild or life in another culture may occupy you.":
        _HOME,
    "Foundations are tested.": _HOME,
    "Cook one dish from your early years when a day feels rootless.": _HOME,
    "With so much close at hand, you might decide that the world beyond the "
    "gate has little to add.": _HOME,
    "Too much settled comfort can dull the appetite for the next goal.":
        _HOME,
    "Out of this you often develop a fine feeling for the mood of a room, "
    "and a talent for making old places fresh again.": _HOME,
    "From this you often learn what you truly need around you, which is "
    "less than most people think.": _HOME,
    "Your part is often to listen without carrying everything.": _HOME,
    "You tend to remember people by the tea they drank at your table, and "
    "comfort, a good vehicle and old friends may mean more to you than a "
    "grand title.": _HOME,
    # Hurts, trust and quarrels between two people: the money book (polish
    # round 2) found them among its general sentences.
    "Trust is the harder lesson: a broken promise can be kept on file for "
    "years, and a quarrel may go on inside you long after it has ended.":
        _LOVE,
    "Mention the small hurt on the same day, in one plain sentence.": _LOVE,
    "When a comment stings, ask what was meant before you answer it.":
        _LOVE,
}

# A sentence that starts with one of these words leans on the sentence before
# it. If that one was left out, this one goes too.
BACK_REFERENCES = (
    "This", "That", "These", "Those", "Such", "It", "Its", "They", "Their",
    "Them", "So", "But", "Yet", "There", "Here", "Then", "Still", "Both",
    "Even so", "The same", "In return", "Either way", "Otherwise",
    "From this", "Out of this", "Through this", "Somewhere in this",
    "Over time this", "Over the years this", "Agreeable as that is",
    "When that", "When they", "Some of it", "Much of it", "With such",
    "Whether they", "Putting them", "Living up to such", "Help that comes",
    "Worry can make them", "Sometimes each of them",
)

_KEYWORD_PATTERNS = {
    tag: re.compile(rf"\b(?:{'|'.join(words)})\b", re.IGNORECASE)
    for tag, words in KEYWORDS.items()
}
_PHRASE_PATTERNS = [
    (re.compile(rf"\b{phrase}\b", re.IGNORECASE), tags)
    for phrase, tags in PHRASES.items()
]
_BACK_REFERENCE = re.compile(
    rf"^(?:{'|'.join(BACK_REFERENCES)})\b"
)


def split_sentences(text: str) -> list[str]:
    """Takes a text. Gives its sentences, with the spaces made single.

    A sentence ends with ".", "!" or "?" and a space. A text without such an
    end, such as "through quick starts", is one sentence. An empty text gives
    no sentence.
    """
    plain = " ".join(text.split())
    if not plain:
        return []
    return re.split(r"(?<=[.!?])\s+", plain)


def without_phrases(sentence: str) -> tuple[str, frozenset]:
    """Takes a sentence. Gives it without the PHRASES, and their tags.

    "You spend time with books" becomes "You   with books", so "spend" no
    longer counts as money.
    """
    tags = set()
    for pattern, phrase_tags in _PHRASE_PATTERNS:
        if pattern.search(sentence):
            tags.update(phrase_tags)
            sentence = pattern.sub(" ", sentence)
    return sentence, frozenset(tags)


def tags_of(sentence: str) -> frozenset:
    """Takes one sentence. Gives its topic tags, an empty set if general.

    OVERRIDES come first. Otherwise the PHRASES are taken out and the
    keywords of every tag are matched in what is left.
    """
    plain = " ".join(sentence.split())
    if plain in OVERRIDES:
        return OVERRIDES[plain]
    rest, tags = without_phrases(plain)
    found = set(tags)
    for tag, pattern in _KEYWORD_PATTERNS.items():
        if pattern.search(rest):
            found.add(tag)
    return frozenset(found)


def matched_words(sentence: str) -> list[str]:
    """Takes one sentence. Gives "tag:word" for every keyword found in it.

    Only for checking the tags by eye. OVERRIDES are not applied.
    """
    rest, _tags = without_phrases(" ".join(sentence.split()))
    words = []
    for tag, pattern in _KEYWORD_PATTERNS.items():
        for match in pattern.finditer(rest):
            words.append(f"{tag}:{match.group().lower()}")
    return words


def is_kept(sentence: str, keeps) -> bool:
    """Takes a sentence and the tags a book keeps. True if it fits the book.

    A general sentence always fits. A tagged one fits when every one of its
    tags is kept.
    """
    return tags_of(sentence) <= frozenset(keeps)


def pick(text: str, keeps) -> str:
    """Takes a table text and the tags a book keeps. Gives the part that fits.

    Sentences with a tag outside keeps are left out. A kept sentence that
    starts with a back-reference ("This", "They", "So" and so on) goes too
    when the sentence before it was left out, because it would lean on
    nothing. If nothing is left, it gives "".
    """
    kept = []
    previous_dropped = False
    for sentence in split_sentences(text):
        if not is_kept(sentence, keeps):
            previous_dropped = True
            continue
        if previous_dropped and _BACK_REFERENCE.match(sentence):
            continue
        kept.append(sentence)
        previous_dropped = False
    return " ".join(kept)


def fits(line: str, keeps) -> bool:
    """Takes one "What helps" line and the tags a book keeps.

    True when every sentence of the line fits the book, so the whole line can
    be printed.
    """
    return all(is_kept(sentence, keeps) for sentence in split_sentences(line))
