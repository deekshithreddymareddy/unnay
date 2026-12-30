"""What it tends to mean when the lord of one house sits in another house.

The lord of a house is the planet that rules the sign on that house. It carries
the matters of its own house into the house where it sits. The first key is the
house that the planet rules, the second key is the house it sits in.

The table follows the direction of Brihat Parashara Hora Shastra, chapter 24
(effects of the house lords, numbered as in R. Santhanam's edition), in calm
words of our own. Verse 24.1 is the lord of the first house in the first house,
24.13 the lord of the second house in the first house, and so on up to 24.144.
Where the old text is harsh or speaks of illness, death or family losses, the
entry describes an everyday tension instead, and its useful side. The examples
from modern life, most fields of work and all "helps" lines are our own.

Many planets rule two houses, so two entries can fit one planet. Verses
24.145-148 say that both are read together, that opposite results cancel out,
and that the strength of the planet decides how clearly they show.
"""

from . import Meaning

LORD_IN_HOUSE = {
    # Lord of house 1: self
    1: {
        1: Meaning(
            "You tend to run on your own steam. Decisions come from inside, "
            "and people usually notice your manner before they know your "
            "work. The other side is restlessness, because once a thing is "
            "yours to decide, you may change your mind about it more than "
            "once.",
            "Give a fresh decision one night's sleep before you announce it.",
        ),
        2: Meaning(
            "Much of who you are goes into what you build up, such as "
            "savings, knowledge and a good name in the family. You may feel "
            "most like yourself when your word is respected. Paid bills "
            "give you the same calm. A remark about your spending can land "
            "as a remark about you.",
            "Keep a small fund that is only for enjoyment, so that thrift "
            "does not turn into worry.",
        ),
        3: Meaning(
            "Courage grows here by doing. You tend to learn a skill by "
            "trying it in public, whether that means writing the message, "
            "making the call or taking the short trip yourself. With so many "
            "small efforts in the air, the large one may have to wait.",
            "Pick the one task that scares you a little and do it before the "
            "easy ones.",
        ),
        4: Meaning(
            "You carry your home with you. A quiet room, familiar food and "
            "the people who raised you tend to shape how you feel about "
            "yourself. Others often find you gracious company, yet a move or "
            "a repair at home may unsettle you more than a hard day outside.",
            "One corner of the house that is only yours tends to bring your "
            "good mood back.",
        ),
        5: Meaning(
            "You like to make your mark through ideas, study and play. "
            "Seniors often warm to you because you bring something of your "
            "own instead of copying. Criticism of your work can feel like "
            "criticism of you, and a sharp reply may come out before the "
            "thought is finished.",
            "Show a draft to a friendly critic early, before you have grown "
            "too fond of it.",
        ),
        6: Meaning(
            "Daily duty asks a lot of you, and you often define yourself by "
            "the problems you can solve. This can build real toughness and "
            "skill in competition. The strain is that you may treat an "
            "ordinary day like a contest, or say yes to work that belongs to "
            "someone else.",
            "Ending work at a fixed hour, even with a task open, tends to "
            "keep you fresh.",
        ),
        7: Meaning(
            "You often find out what you think while talking to someone "
            "else. A partner can shape your sense of self, and you may move "
            "to stay near the right person. At work, clients and even rivals "
            "tend to sharpen your views. Keeping your own view can be the "
            "harder part when somebody close has a stronger one.",
            "Settle what you want before the meeting, then listen to what "
            "the other side wants.",
        ),
        8: Meaning(
            "Surfaces bore you. You tend to look for what is hidden, whether "
            "it is a hard subject, a family story or the reason a system "
            "fails, and this can make you an unusually thorough researcher. "
            "Your path may change direction several times, and you can be "
            "guarded about your plans.",
            "Let someone you trust know what you are working through, even "
            "in two lines.",
        ),
        9: Meaning(
            "Good guidance seems to find you, often through a teacher, a "
            "book or a long trip at the right moment. People tend to like "
            "how you speak about what you believe. Because things may open "
            "easily, you can leave the dull middle part of a task to others.",
            "After a lucky opening, do the dull paperwork in the same week.",
        ),
        10: Meaning(
            "You tend to be known by what you do. Work, reputation and a "
            "sense of self run close together, and what you own is often "
            "earned by your own hands. A slow month in your career may "
            "therefore feel like a verdict on you, although it is only a "
            "slow month.",
            "Time with people who knew you before your career tends to put a "
            "bad week in proportion.",
        ),
        11: Meaning(
            "Friends, groups and big wishes pull you forward. You often gain "
            "by simply being present in the right circle, and people may "
            "remember you when something good is being handed out. It can "
            "also leave you busy pleasing many, with little time for the few "
            "who matter most.",
            "A short list of your closest people makes it easier to decline "
            "the other invitations.",
        ),
        12: Meaning(
            "Part of you lives away from the crowd. You may do well in "
            "distant places, in quiet research or in work that nobody sees, "
            "and solitude tends to restore you. Effort and money can leak "
            "into things that give little back, which may leave you "
            "irritated with yourself.",
            "A quick look at the week's spending and hours shows where both "
            "slipped away.",
        ),
    },
    # Lord of house 2: family, speech and money kept
    2: {
        1: Meaning(
            "You tend to know to the rupee what you have, what your work is "
            "worth and how to ask for it. Earnings may come through your own "
            "name and voice more than through family backing. Relatives can "
            "find you hard in money talk, because you often answer the "
            "figure and overlook the feeling.",
            "A kind word before the money talk tends to change how the "
            "figures are heard.",
        ),
        2: Meaning(
            "Saving, speaking and family stand on their own feet here. You "
            "often hold on well to what you earn. At the dinner table, "
            "people may wait for your word. The weak spot is pride, as a "
            "strong position can turn into a fixed opinion about how "
            "everyone else handles money.",
            "Ask how others in the family see a purchase before you give "
            "your verdict.",
        ),
        3: Meaning(
            "What you keep tends to come from what you dare. Selling, "
            "writing, teaching a skill or bringing two people together may "
            "feed your savings. Your voice tends to grow stronger with use. "
            "You "
            "can hold hard-earned money very tightly, even on a day when "
            "treating a friend would cost little.",
            "Set aside a small fixed sum each month for treating others.",
        ),
        4: Meaning(
            "Savings often turn into something you can stand on, such as a "
            "home, furniture, land or a reliable vehicle. Family habits "
            "around food and speech tend to come straight from the house you "
            "grew up in. Comfort can quietly become expensive, because "
            "almost every rupee finds a use at home.",
            "Note the yearly cost of running the home once, and many small "
            "decisions get easier.",
        ),
        5: Meaning(
            "Clever ideas and savings feed each other. Lessons, designs, "
            "articles or sound advice may bring you money, and the household "
            "can come to expect that you find the smart way to pay for "
            "things. Your purse is often weakest when you are amused or in "
            "love, since a charming idea hides its price.",
            "Price your creative work before you begin it, while your head "
            "is still cool.",
        ),
        6: Meaning(
            "Money tends to arrive through solving problems, careful service "
            "and holding your place against competition. The family purse "
            "may feel pressure from rivals, fees or disputes, and harsh "
            "words can cost more than the thing you argued about. With clean "
            "records, the same rivalry often turns to your advantage.",
            "Keep bills and written agreements in one folder, so an argument "
            "ends quickly.",
        ),
        7: Meaning(
            "Savings are often tied to another person. A partner may shape "
            "how much you keep. In business, a steady client or customer "
            "may shape your income. You tend to speak your best lines in "
            "one-to-one talks. Trouble can start when each side silently "
            "assumes a different rule about who pays.",
            "Agree early on what is yours, what is theirs and what is "
            "common.",
        ),
        8: Meaning(
            "Savings can sit in places that are hard to see or slow to "
            "reach, such as land, a joint account or an old family "
            "arrangement. You may own more than people guess while the cash "
            "in hand goes up and down. Money matters at home often stay half "
            "spoken, and half a sentence is easy to misunderstand.",
            "A reserve that you do not touch in good months makes the lean "
            "ones calmer.",
        ),
        9: Meaning(
            "Learning tends to pay you back. Money may come through "
            "teaching, advice, travel or the goodwill of a mentor, and "
            "family values often decide what you consider worth paying for. "
            "Early years can feel tighter than later ones. You might also "
            "give a small lecture where a simple answer would do.",
            "Put a part of what you earn into a good book or course each "
            "season.",
        ),
        10: Meaning(
            "Your voice and your money sense show up at work. You may earn "
            "respect by managing budgets, speaking for a team or building a "
            "family name into something public. Home talk can shrink to "
            "targets and salaries when office habits follow you to the "
            "table.",
            "Leave work talk outside at mealtimes, for yourself and for "
            "others.",
        ),
        11: Meaning(
            "What you save seldom sits alone. It tends to grow through "
            "contacts, group projects and plain diligence, and friends may "
            "hand you the common purse because you count correctly. Knowing "
            "when enough is enough can be the hard part, since each goal you "
            "reach is likely to suggest a bigger one.",
            "Give each savings goal a purpose as well as a number, and "
            "stopping becomes easier.",
        ),
        12: Meaning(
            "Savings have a way of travelling. You may spend on distant "
            "places, comfort, giving or a bold plan that is a little too "
            "early, and the family purse can look emptier than your income "
            "suggests. There is real generosity in this, and you often value "
            "freedom more than a large balance.",
            "Move savings away on the day money arrives, before the spending "
            "begins.",
        ),
    },
    # Lord of house 3: effort, skills and siblings
    3: {
        1: Meaning(
            "Much of what you can do is self-taught. Courage, quick hands "
            "and a habit of trying first and reading the manual later tend "
            "to carry you, and what you own may be the result of your own "
            "push. Formal study can feel slow, so a gap in the basics may "
            "stay open for years.",
            "Go back to a basic you skipped and learn it properly from the "
            "start.",
        ),
        2: Meaning(
            "Effort here likes a visible reward. You tend to work hard once "
            "you see what it brings to the savings box or the family table, "
            "and may drift when you do not. Skills with words, food, "
            "accounts or voice can pay. Comparing your portion with a "
            "cousin's rarely motivates you for long.",
            "Split a long task into parts and give each finished part a "
            "small treat.",
        ),
        3: Meaning(
            "Initiative feels natural to you. Messages get answered, tools "
            "get used, and siblings or neighbours may be lively allies. You "
            "often cheer up simply by being busy with your hands. Staying "
            "power is what can go missing, since a new small project tends "
            "to appear before the last one is done.",
            "Keep only two projects on your desk and park the rest on a "
            "list.",
        ),
        4: Meaning(
            "Your drive tends to go into the home. You may repair, decorate, "
            "cook or work from the house, and practical courage often shows "
            "when the family needs something arranged. Because you do so "
            "much yourself, you can get bossy about how others hold the "
            "broom.",
            "Hand over a household job completely, including the way it is "
            "done.",
        ),
        5: Meaning(
            "Skill meets imagination here. Writing, games, performance or "
            "clever hobbies may turn practice into something people enjoy, "
            "and those who grew up near you can be your first audience. You "
            "tend to chase the fun stage of learning, so the fiftieth "
            "repetition is often the real test.",
            "Practise the difficult ten minutes first and keep the enjoyable "
            "part as dessert.",
        ),
        6: Meaning(
            "Your courage sharpens in competition. You may build skill "
            "through daily drills, technical work or jobs that others call "
            "too tiring, and it often pays. Friction with siblings, "
            "neighbours or teammates can arise when helping turns into "
            "proving who works harder.",
            "Thank a teammate by name in front of others, and the contest "
            "often ends.",
        ),
        7: Meaning(
            "Your efforts often point towards another person. At work you "
            "tend to do best with a customer or a senior to answer to, and "
            "negotiation may be learnt on the job. In a close bond, shared "
            "tasks tend to bring out your best effort. Early attempts can be "
            "bumpy, while cooperation usually gets easier with practice.",
            "Begin a new partnership with a small trial task before you plan "
            "the big one.",
        ),
        8: Meaning(
            "You may be the one who opens the broken machine, reads the old "
            "file or asks the question everyone avoids. Such courage often "
            "works out of sight, so the credit can go to whoever presented "
            "the result. You tend to wait long and then act at once, which "
            "may startle those beside you.",
            "Keep a simple log of what you did, with dates, so your work "
            "stays visible.",
        ),
        9: Meaning(
            "Luck and you tend to meet halfway, because you write first, "
            "travel out or ring the bell. An older person's advice is not "
            "something you swallow whole, and teachers may interest you most "
            "when you can test what they say. A partner or close companion "
            "can also bring a chance that effort alone did not.",
            "Try a mentor's method once exactly as given, and only then "
            "change it.",
        ),
        10: Meaning(
            "What you practise with your hands, voice or pen may become your "
            "public role. You often rise by doing the task in front of "
            "everyone instead of waiting for a title, and others tend to see "
            "your success as self-made. Working without pause can make your "
            "courage look like impatience.",
            "Let a piece of work stand for a day before you show it to "
            "seniors.",
        ),
        11: Meaning(
            "You tend to ask when others stay silent. Trading, selling or a "
            "small venture may bring gains this way, even where your formal "
            "training is thin. The people you win over also want to be "
            "served, and promises can pile up faster than you are able to "
            "keep them.",
            "Write each promise down the moment you make it, with a day "
            "beside it.",
        ),
        12: Meaning(
            "Your effort may go to places where few people watch, such as "
            "overseas clients, night hours, private writing or help given "
            "without a bill. Some of it can vanish into side trips and "
            "half-begun plans. Someone close who believes in you often helps "
            "to gather the loose ends.",
            "Decide before you start how many hours an idea deserves.",
        ),
    },
    # Lord of house 4: home, mother and property
    4: {
        1: Meaning(
            "People may guess what kind of house you grew up in, because its "
            "manners, food and learning tend to show in how you treat them. "
            "Guests often relax around you within minutes. A home or vehicle "
            "can mean a lot to you, and leaving what is familiar takes "
            "longer than you admit.",
            "Take a familiar object along when you change place or routine.",
        ),
        2: Meaning(
            "The house and the purse support each other. Family food, "
            "stories and property matters may shape your savings, and you "
            "tend to know how to make a home comfortable without waste. You "
            "can be a shade too clever when persuading relatives, and they "
            "usually notice.",
            "Put family money matters on paper in plain words that everyone "
            "can read.",
        ),
        3: Meaning(
            "Peace of mind comes through doing. You may paint the wall "
            "yourself, tutor neighbours in the front room or turn a "
            "household skill into income. Sitting still can feel odd to you, "
            "and the house sometimes becomes another item on the task list.",
            "An evening with no repair, call or errand lets the home rest "
            "too.",
        ),
        4: Meaning(
            "Roots are strong here. You often draw calm from your home town, "
            "your own language and a settled room, and people may trust you "
            "with property or the care of a place. Comfort has its price, "
            "since an opening far away can look less attractive than it is.",
            "Visit a new place for a few days before you decide it is not "
            "for you.",
        ),
        5: Meaning(
            "A warm home and a lively mind work together. You may study best "
            "in a familiar chair, fill the house with music, games or "
            "guests, and be liked for it. Feelings colour your judgement a "
            "little, so a cosy idea can win over a sound one.",
            "Check a big plan away from home once, in a plain room or a "
            "cafe.",
        ),
        6: Meaning(
            "Home rarely runs by itself for you. Repairs, duties or "
            "disagreements may claim your evenings, and early family life "
            "can have taught you to manage alone. That independence is "
            "useful. Old irritation might still be carried into the kitchen "
            "when it belongs to the office.",
            "Take ten quiet minutes between the day's work and the first "
            "talk at home.",
        ),
        7: Meaning(
            "Home, for you, may be a person as much as a place. A partner "
            "often shapes where and how you live, and you can give up family "
            "property or habits for the sake of peace. In larger gatherings "
            "you tend to go quiet, though you know the subject well.",
            "Bring a prepared sentence to the next gathering and say it "
            "early.",
        ),
        8: Meaning(
            "Your sense of home may go through several versions. Moves, "
            "renovations or unfinished family matters can keep the ground "
            "shifting, and you tend to guard your private feelings well. "
            "From this you often learn what you truly need around you, which "
            "is less than most people think.",
            "Know the three things you really need in a home, and the next "
            "change feels smaller.",
        ),
        9: Meaning(
            "The values of your first home tend to guide you far beyond it. "
            "You may feel settled among books, teachers or people who think "
            "about larger questions, and living away from your birthplace "
            "can suit you. Family views sometimes pass for truths, until a "
            "long trip shows another way of living.",
            "Ask an older person how a family habit began, and decide "
            "whether it still fits.",
        ),
        10: Meaning(
            "At work you often remember the tea, the keys and the new "
            "person's name. Property, vehicles, education, food or "
            "hospitality may enter your career, and others can trust you to "
            "look after a place as if it were a home. Your own rest tends to "
            "be what you trade away for standing.",
            "Choose two evenings a week when the front door closes on work.",
        ),
        11: Meaning(
            "Your door tends to be open. Friends may become a second family, "
            "gatherings often happen at your place, and gains can come "
            "through property, vehicles or people from your home town. You "
            "give generously, sometimes more than your own quiet can bear.",
            "Set an end time when you invite people, and enjoy them fully "
            "until then.",
        ),
        12: Meaning(
            "Peace may wait for you at some distance from where you began. "
            "You might live in another city or country, rent more than you "
            "own, or spend a good deal on comfort and repairs. A dreamy "
            "streak can let household matters slide until they grow noisy.",
            "A dripping tap repaired on the first day tends to stay a small "
            "matter.",
        ),
    },
    # Lord of house 5: study, creativity, romance and judgement
    5: {
        1: Meaning(
            "People tend to meet your mind first. Quick judgement, a "
            "creative habit or a love of learning may be what they remember "
            "long after they forget your name. You can be sparing with your "
            "ideas, though, and now and then a bit too clever in getting "
            "your way.",
            "Give away a good idea now and then and watch what comes back.",
        ),
        2: Meaning(
            "Relatives may bring you the form, the big purchase or the hard "
            "choice to think through. You often speak well, and teaching, "
            "writing or advice can turn learning into earnings. Good taste "
            "may cost you a little extra, and being the clever one in the "
            "family is sometimes tiring.",
            "Let someone else explain things at the next family meal and "
            "simply enjoy it.",
        ),
        3: Meaning(
            "Ideas want to move here. You tend to think by writing, chatting "
            "or making things with your hands, and siblings or friends "
            "nearby may join in your hobbies. A good story sometimes leaves "
            "your lips before you ask whether it was meant to be passed on.",
            "Keep a notebook for thoughts that are still too fresh to tell.",
        ),
        4: Meaning(
            "Thinking and comfort belong together for you. Study may go best "
            "in a settled place, and a love of learning often starts with "
            "someone at home who read, sang or asked questions. You can be a "
            "gentle teacher. Leaving a cosy subject for a harder one might "
            "take a push.",
            "Study the easy chapter at home and take the hard one to a "
            "library.",
        ),
        5: Meaning(
            "You tend to trust your own taste. Learning for pleasure, making "
            "things and laughing with friends may come easily, and romance "
            "often brings out your playful side. The cost is a soft spot for "
            "your first idea, which can seem too good to edit.",
            "Come back to a finished piece after a week and cut one part of "
            "it.",
        ),
        6: Meaning(
            "Your intelligence tends to wake up when there is a problem. "
            "Exams, contests, technical study or fault-finding may suit you, "
            "and you often learn by correcting mistakes. The same sharp eye "
            "can spoil a hobby or a romance if everything gets marked like "
            "homework.",
            "A sketch, song or recipe that nobody grades tends to loosen a "
            "strict mind.",
        ),
        7: Meaning(
            "Romance and partnership sit close to each other. You may be "
            "drawn to people you can learn or laugh with. At work, your "
            "judgement often serves clients well. You tend to see the best "
            "version of someone first, which is kind, though it can delay a "
            "plain question.",
            "Ask the practical question in the first weeks, while it is "
            "still light.",
        ),
        8: Meaning(
            "An easy subject may lose you within a week. Research, "
            "psychology, mystery stories or anything with a locked door can "
            "hold you for hours, and you often know more than you say. Study "
            "might change course midway. A choice that you turn over alone "
            "for too long tends to grow heavier than it is.",
            "Give a heavy question an hour of daylight, because it tends to "
            "look larger at night.",
        ),
        9: Meaning(
            "A love of learning meets good teachers. You may write, publish "
            "or study far longer than your courses require, and people often "
            "trust your sense of right and wrong. Big ideas can crowd out "
            "small facts, and a strong view might sound more final than you "
            "intend.",
            "Look for an example that speaks against your opinion before you "
            "publish it.",
        ),
        10: Meaning(
            "Your ideas like a stage. Creative skill, sound judgement or a "
            "gift for teaching may shape your career, and recognition often "
            "follows work that has your fingerprints on it. Play can harden "
            "into performance, so a hobby may lose its charm once it has an "
            "audience.",
            "Keep a hobby off your public profile and enjoy doing it badly.",
        ),
        11: Meaning(
            "What you learn tends to find its crowd. Friends, online groups "
            "or a professional circle may carry your ideas further than you "
            "could alone, and creative skill often turns into gains. "
            "Applause is pleasant company, yet it can steer you towards what "
            "is popular instead of what is good.",
            "Make every third piece for your own taste, whatever the crowd "
            "happens to like.",
        ),
        12: Meaning(
            "Imagination works best behind a closed door. You may write, "
            "draw or study in long private stretches, feel drawn to foreign "
            "subjects, or learn far from home. In love, too, you can be shy. "
            "Much of what you make might stay in a drawer, because showing "
            "it feels like giving it up.",
            "An unfinished page, sent to a person you trust, often makes the "
            "next page easier.",
        ),
    },
    # Lord of house 6: service, competition and daily work
    6: {
        1: Meaning(
            "You tend to meet life with your sleeves rolled up. Rivals, "
            "deadlines and practical problems often bring out your strength, "
            "and your calm in a busy week may be well known. That fighting "
            "mood can reach the wrong address, and those on your side "
            "sometimes get the hard tone.",
            "Before you answer sharply, ask yourself whether this person is "
            "on your team.",
        ),
        2: Meaning(
            "Daily work and daily bread are closely linked. You may earn "
            "through service, problem solving, debate or a post away from "
            "your home town, and your tongue can win an argument neatly. At "
            "the family table the same skill tends to bruise more than it "
            "settles.",
            "Save the winning argument for work and bring a question home.",
        ),
        3: Meaning(
            "Small frictions test your nerve here. Messages may be misread, "
            "helpers go their own way, and a sibling or neighbour can "
            "compete over trifles. Through this you often learn patient, "
            "exact communication. Skill grows by steady practice, even if "
            "confidence arrives after the result and not before it.",
            "Read an annoyed message twice and answer it after tea.",
        ),
        4: Meaning(
            "Work tends to follow you home. The house may double as an "
            "office, need frequent repair or host old disagreements, and "
            "peace there has to be arranged like any other task. You can be "
            "clever at turning property or practical service into income.",
            "Give work a shelf, a bag or a corner that gets closed in the "
            "evening.",
        ),
        5: Meaning(
            "Problems are puzzles to you. A practical mind may do well in "
            "exams, analysis, sports or teaching a technical skill, though "
            "results can rise and fall from term to term. Friends and "
            "romance sometimes catch your habit of correcting, which you "
            "mean as kindness.",
            "Offer praise first and keep the correction until someone asks "
            "for it.",
        ),
        6: Meaning(
            "Competition meets its match here. You often handle disputes, "
            "routines and heavy schedules with a cool head, and rivals may "
            "tire before you do. Strangers tend to receive your patience "
            "more easily than relatives. Income from service can be solid "
            "without being dazzling.",
            "Treat the next request from a relative as you would treat a "
            "polite client.",
        ),
        7: Meaning(
            "Partnership comes with tasks attached. You may meet important "
            "people through work, argue over duties, or deal with clients "
            "who test your patience before they trust you. Handled openly, a "
            "former rival can turn into a reliable partner. Keeping score, "
            "however, tends to cool the warmest tie.",
            "Divide chores and duties out loud, and look at the split again "
            "every few months.",
        ),
        8: Meaning(
            "Calls for your help may come when things are already tangled. "
            "Audits, old files, repair work or cleaning up after someone "
            "else's mistake can suit your steady nerves, and tough opponents "
            "often lose their hold quietly. It is easy here to brood over "
            "who took advantage of whom.",
            "Close a finished dispute in writing and put the file out of "
            "sight.",
        ),
        9: Meaning(
            "Good fortune tends to wear work clothes. It may come through "
            "practical trades, building materials, legal matters or service "
            "in another place, with busy seasons and thin ones. Teachers and "
            "beliefs get questioned, sometimes hotly, before you accept "
            "them. What survives your questions is often worth keeping.",
            "Argue with an idea on paper before you argue with the person "
            "who teaches it.",
        ),
        10: Meaning(
            "You may make your name with the file nobody wanted. Service, "
            "law, technical fields or debate can lift your career, sometimes "
            "far from where you started, and you often speak well under "
            "pressure. Authority tends to rub you the wrong way. A senior "
            "might become an opponent where a clear talk would have been "
            "enough.",
            "Bring seniors a complaint together with a possible solution.",
        ),
        11: Meaning(
            "Rivals can be oddly useful to you. Gains may come through "
            "tenders, contests, service contracts or a dispute that ends in "
            "your favour, and hard workers often gather around you. "
            "Friendship gets strained when favours are counted or when two "
            "friends chase the same prize.",
            "Tell a friend openly when you both want the same thing.",
        ),
        12: Meaning(
            "Some of your labour goes unseen or unpaid. You may work behind "
            "the scenes, in large institutions or in another country, and "
            "fines, fees or quarrels can quietly eat your reserves. Fighting "
            "every small point costs more than it returns. Stepping back is "
            "often your stronger move.",
            "Drop the argument that has already cost more hours than the "
            "matter is worth.",
        ),
    },
    # Lord of house 7: partner and clients
    7: {
        1: Meaning(
            "Other people are part of how you see yourself. You tend to "
            "read a face quickly and to adjust, and important people may "
            "come looking for you. Clients often value this skill. The cost "
            "is hesitation, since a choice can feel unsafe until somebody "
            "agrees with it.",
            "Make one small choice a day without asking anyone.",
        ),
        2: Meaning(
            "Someone beside you may have a real say in how much you save. A "
            "partner can bring better habits with money. In business, a "
            "client or close associate may bring income and contacts, and "
            "you often bargain pleasantly. Decisions tend to drag, however, "
            "when you want both sides to be content before anything is "
            "settled.",
            "Put a date on every joint decision, even a date that can move.",
        ),
        3: Meaning(
            "Key people may enter your life through messages, courses, short "
            "trips or the neighbourhood. A partner tends to spur you on to "
            "try things, and working side by side can be half the bond. "
            "Teasing might tip into rivalry, especially when both of you "
            "want the last word.",
            "Learn something together that is new to both, so nobody is the "
            "expert.",
        ),
        4: Meaning(
            "Closeness, for you, tends to mean making a home. A partner may "
            "hold strong views about the house. At work, clients often "
            "respond to your honest, homely warmth. Two people with firm "
            "ideas under "
            "one roof can clash over small things such as keys, guests and "
            "curtains.",
            "Settle small house questions by turns, one time your way and "
            "one time theirs.",
        ),
        5: Meaning(
            "Friendship, humour and courtship flow into each other here. You "
            "may fall for a bright mind, enjoy partners who like to learn, "
            "or build creative work with someone else. Joy keeps such ties "
            "alive. When life turns practical, the lighter tone can hide "
            "things that need a serious hour.",
            "Plan the fun evening and the money talk on two different days.",
        ),
        6: Meaning(
            "One-to-one relations may take steady work. A "
            "late reply, an uneven split of duties or two ideas of what tidy "
            "means can cause friction, and you might choose people who need "
            "your help. Over time this often teaches you to set clear terms "
            "and to disagree without a grudge.",
            "Name a small annoyance on the day it happens, while it is still "
            "small.",
        ),
        7: Meaning(
            "You tend to meet others eye to eye. Agreements matter to you, "
            "and capable people with views of their own may feel drawn to "
            "that. Such strong company is a gift that asks for "
            "give and take, because neither side likes to be managed.",
            "Repeat the other person's point in your own words before you "
            "add yours.",
        ),
        8: Meaning(
            "Bonds tend to change you. A partner may bring shared money, a "
            "complicated story or a sudden turn in plans, and trust grows "
            "slowly through honest, private talks. In business, joint "
            "ventures tend to need written terms. You often sense "
            "what is not being said. Left unspoken on both sides, though, it "
            "can become a wall.",
            "A regular hour when either side may ask about common money "
            "keeps small doubts small.",
        ),
        9: Meaning(
            "People from another city, culture or field of study may play a "
            "large part in your life. A partner can bring luck, teach you a "
            "wider view or join you in many plans. Shared belief binds, "
            "while a difference in values tends to show only once daily "
            "decisions begin.",
            "Talk early about what each of you considers a good life.",
        ),
        10: Meaning(
            "Work talk and close talk tend to mix. You may build a career "
            "around clients, negotiation or a business with someone else. "
            "The person at your side often has ambitions of equal size. "
            "Two full calendars can end up deciding how much you see of each "
            "other.",
            "Enter shared time in the calendar before the work meetings fill "
            "it.",
        ),
        11: Meaning(
            "Love sometimes begins as friendship inside a group. At work, "
            "an introduction by a client may bring you into circles where "
            "you gain. You tend to enjoy people most when there are "
            "many of them. A quiet evening for two can then be the first "
            "thing that gets cancelled.",
            "Leave some evenings out of the group chat altogether.",
        ),
        12: Meaning(
            "Distance may belong to your close ties, with people you meet "
            "far away or online. A partner can be a source of cost as well "
            "as comfort, and you might swing between giving freely and "
            "counting every coin. Clients far away may bring both income and "
            "expense. Shared plans for travel or quiet time can do the bond "
            "good.",
            "Agree a monthly spending limit with the person who pays the "
            "costs with you, one that neither of you has to explain.",
        ),
    },
    # Lord of house 8: change, research and shared money
    8: {
        1: Meaning(
            "You may start over more than once, with a new style, new work "
            "or a new set of beliefs. Others tend to sense a private, "
            "watchful side, and you can be hard to fool and useful in a "
            "crisis. Ready-made answers rarely convince you, which is "
            "honest, though it may keep you at the edge of a group.",
            "A habit that stays the same through every change, such as a "
            "morning walk, tends to steady you.",
        ),
        2: Meaning(
            "Money kept and money shared tend to mix here. Savings may be "
            "touched by sudden costs, joint accounts or old family "
            "arrangements, and what was given away is not easily called "
            "back. You can become careful and well informed because of it. "
            "Speech often turns guarded when figures are mentioned.",
            "Write down who holds what before any money changes hands.",
        ),
        3: Meaning(
            "Your effort tends to come in tides. You may work with great "
            "focus on something hidden or technical, then lose interest for "
            "weeks, and contact with siblings or neighbours can have silent "
            "spells. Research, editing and detective work often use this "
            "rhythm well.",
            "On a flat day, do ten minutes of the task and let that be "
            "enough.",
        ),
        4: Meaning(
            "A house may take you longer than others to call your own. "
            "Moves, unclear property papers or family matters that nobody "
            "explained can make you careful about putting down roots. Out of "
            "this you often develop a fine feeling for the mood of a room, "
            "and a talent for making old places fresh again.",
            "Complete property papers, kept in one place, tend to let the "
            "mind rest.",
        ),
        5: Meaning(
            "Your mind prefers to dig. Learning may seem slow at the start, "
            "because you want the reason beneath the rule, yet what you "
            "finally grasp tends to stay. Creative work can draw on strong "
            "inner changes. Quick judgement under pressure is less your "
            "style, and romance might feel all or nothing.",
            "Ask for a day to think when someone wants an answer on the "
            "spot.",
        ),
        6: Meaning(
            "You may come out of a hard stretch tougher than your rivals. "
            "When plans collapse you often keep working, and you can spot an "
            "opponent's weak point early. The habit of expecting trouble "
            "tends to remain after the trouble has gone, so an easy day may "
            "feel suspicious.",
            "Before you sleep, name something that simply went well today.",
        ),
        7: Meaning(
            "Partnerships may arrive with surprises. A partner may reveal a "
            "new side, and each turn teaches you to read people more "
            "closely. Joint money may need fresh rules. Strong ties often "
            "come after a difficult talk. In business, a client may change "
            "terms, and a deal built on a handshake alone can wobble.",
            "Put joint plans in writing, including how either side can step "
            "out.",
        ),
        8: Meaning(
            "You may stay clear-headed where matters are hidden or tangled, "
            "as in research, crisis work or funds that belong to several "
            "people. Sudden turns often find you calmer than you expected to "
            "be. Your sharp eye for faults can also draw you into blame, "
            "both given and received.",
            "Describe what went wrong without naming who did it, and see "
            "what changes.",
        ),
        9: Meaning(
            "Belief gets tested until it either breaks or holds. A teacher "
            "may disappoint you, a long trip may overturn an opinion, and "
            "your own view of life is often pieced together from unusual "
            "sources. The gain is honest thinking. Mentors sometimes read "
            "your doubts as disrespect.",
            "Tell a teacher what you value in their advice before you "
            "question the rest.",
        ),
        10: Meaning(
            "Working life may change its shape more than once. "
            "Restructuring, a new field or a task nobody else understands "
            "can come your way, and research, audit, insurance or crisis "
            "roles often fit. Standing might dip before it recovers. Office "
            "gossip tends to cost you more than it costs others.",
            "Keep your list of skills up to date, so a change finds you "
            "prepared.",
        ),
        11: Meaning(
            "Gains may come late, indirectly or through other people's "
            "resources. Early on your circle can be small or unreliable, "
            "while later you often find a few friends who know your whole "
            "story. Group money asks for care, since a vague arrangement "
            "tends to end in cool silence.",
            "Choose two or three friends for the long run and see them "
            "without an occasion.",
        ),
        12: Meaning(
            "Endings and quiet places often do you more good than you "
            "expect. You may research alone, work far away or let go of "
            "things others cling to, and out of this can come real inner "
            "freedom. Money tends to slip out through forgotten contracts, "
            "late fees or small private comforts.",
            "Go through old subscriptions and agreements twice a year and "
            "close what is unused.",
        ),
    },
    # Lord of house 9: teachers, fortune, long travel and belief
    9: {
        1: Meaning(
            "People often trust you early. Good teachers, timely help and a "
            "hopeful outlook may colour your whole manner, and learning "
            "tends to stay a lifelong habit. A person who is used to open "
            "doors can misjudge how heavy the same door is for somebody "
            "else.",
            "When something goes well, pass the contact or the tip on to the "
            "next person.",
        ),
        2: Meaning(
            "What you have studied often comes out in how you talk, and it "
            "may earn for you too. Languages, counsel, culture or teaching "
            "can bring income, and people tend to enjoy listening. Family "
            "tradition may be a real support. It can also make some choices "
            "feel decided before you were asked.",
            "Ask yourself which family sayings you really believe, and keep "
            "those.",
        ),
        3: Meaning(
            "Luck likes it when you move. Writing, short trips, courses and "
            "friendly talk may bring the chances that waiting does not, and "
            "somebody of your own age can act as a guide. You tend to pick "
            "up wisdom in small pieces, so a complete course of study might "
            "remain half read.",
            "Finish one book or course before you order the next.",
        ),
        4: Meaning(
            "Good openings may reach you through the home. Property, a "
            "vehicle, sound schooling or the goodwill of elders can ease "
            "your way, and your house sometimes becomes a place where others "
            "come to learn. With so much close at hand, you might decide "
            "that the world beyond the gate has little to add.",
            "Invite someone with very different views to dinner now and "
            "then.",
        ),
        5: Meaning(
            "You may be the student a teacher remembers, because you tend to "
            "come back with a second question. Study and good guidance build "
            "your judgement, and others often learn to rely on it. Writing, "
            "teaching or creative work can carry a message. Your love of big "
            "truths might leave little patience for slow listeners.",
            "Explain your idea to a beginner and notice where they get lost.",
        ),
        6: Meaning(
            "Luck here tends to look like effort. You may have to compete "
            "for a seat, defend a belief or earn a teacher's respect through "
            "plain hard work, and help often arrives later than hoped. What "
            "you gain this way is solid knowledge. Rivals can even sharpen "
            "your principles.",
            "Apply early and keep copies, because persistence is your best "
            "supporter.",
        ),
        7: Meaning(
            "Other people tend to bring you luck. Once a partnership begins, "
            "your world may widen through travel, study or a new circle. You "
            "often look up to those you choose. "
            "Expecting a partner to be a teacher as well can be a heavy role "
            "for them.",
            "Thank a partner for ordinary things, not only for wise ones.",
        ),
        8: Meaning(
            "Help from teachers may come late, stop midway or arrive through "
            "a person you did not expect. A plan for study or travel can "
            "need a second attempt. You tend to learn most in times of "
            "change, from old books, research and odd conversations, and you "
            "often hold such knowledge more firmly than any lesson.",
            "Keep a second plan for every course or trip you care about.",
        ),
        9: Meaning(
            "You may carry a feeling that life makes sense, and it tends to "
            "show. Teachers, study, travel and tradition often support you, "
            "and a worried friend can leave your company with more hope. "
            "Help that comes so regularly is easy to take for granted, and "
            "you might wonder why others hesitate so much.",
            "Once in a while, learn from someone younger or less trained "
            "than you.",
        ),
        10: Meaning(
            "Principles and profession pull in one direction. You may be "
            "given responsibility because people trust your fairness, and "
            "work in teaching, law, public service or leadership can suit "
            "you. Seniors often speak up for you. Living up to a good name "
            "might feel heavy on ordinary days.",
            "Three working rules, short enough to remember, tend to help "
            "when pressure rises.",
        ),
        11: Meaning(
            "Your circle tends to grow slowly and well. Gains may come "
            "through mentors, old classmates, foreign contacts or work that "
            "does some wider good, and older friends are often the ones who "
            "think of you when a chance comes up. You can assume too quickly "
            "that everyone means as well as you do.",
            "Check the facts of a friendly offer as carefully as those of a "
            "stranger.",
        ),
        12: Meaning(
            "Your luck tends to be spent on others. Travel, study abroad, "
            "guests, gifts and good causes may take a fair slice of what "
            "comes in, and distant places can feel strangely familiar. It is "
            "a generous way to live, though tiring when the host has nothing "
            "left in the cupboard.",
            "Fix a yearly sum for giving and hospitality, then give it with "
            "a light heart.",
        ),
    },
    # Lord of house 10: career and standing
    10: {
        1: Meaning(
            "Work and personality are hard to pull apart. You may become "
            "known for a personal style, a skilled pen or the habit of "
            "taking charge, and standing tends to grow year by year after an "
            "uneven start. When job and self are one, free time can feel "
            "like idleness.",
            "Introduce yourself once in a while without mentioning what you "
            "do.",
        ),
        2: Meaning(
            "Career feeds the family table. You may work with money, food, "
            "speech or a family enterprise, and fair pay matters to you as a "
            "sign of respect. People often value your word in financial "
            "matters. A title without income tends to leave you cold, even "
            "if it might lead somewhere.",
            "Before you turn down a low fee, ask what else the task could "
            "teach.",
        ),
        3: Meaning(
            "Speaking up tends to build your career. Media, sales, training, "
            "travel or hands-on skill may carry you, and loyal helpers can "
            "play a part. Honest words win you respect. Many small "
            "assignments might keep you running without raising you a step.",
            "Each quarter, choose the one assignment that moves you upward "
            "and protect its hours.",
        ),
        4: Meaning(
            "Firm ground tends to make you bold at work. Property, vehicles, "
            "schools, farming or your home town may be part of the job, or "
            "it simply happens from home. People often feel hosted by you "
            "more than managed. Moving away for a larger role can cost more "
            "inner peace than the salary shows.",
            "Look at the commute, the rooms and the neighbourhood before you "
            "accept a role.",
        ),
        5: Meaning(
            "Room for ideas is what your working day often needs most. "
            "Teaching, design, strategy, entertainment or advising may suit "
            "you, and cheerfulness can be part of your professional "
            "reputation. Routine wears you down sooner than effort does. A "
            "brilliant start sometimes needs a patient colleague to finish "
            "it.",
            "Pair up with someone who enjoys checklists and give them real "
            "credit.",
        ),
        6: Meaning(
            "People may bring you the jobs that went wrong. Service, "
            "operations, technical repair or a crowded field can draw on "
            "your skill, though recognition and pay often lag behind it. "
            "Rivals keep you alert. When each complaint feels personal, the "
            "day tends to end with little strength left over.",
            "Keep written proof of results and bring it along when pay is "
            "discussed.",
        ),
        7: Meaning(
            "Your best work tends to happen across a table. Clients, "
            "contracts, trade or a joint venture may carry your career, and "
            "people often trust your straight way of talking. A partner can "
            "influence where the work goes. When the room likes you, a yes "
            "might slip out before the terms are clear.",
            "Sleep on a contract, however pleasant the meeting was.",
        ),
        8: Meaning(
            "Your working path may have tunnels in it. Breaks, a change of "
            "field or long unseen preparation can interrupt the visible "
            "career, and expert skill in difficult matters often grows "
            "there. In a stuck phase it is tempting to blame the system, "
            "which rarely shortens the tunnel.",
            "Use a quiet phase to finish a qualification or a serious piece "
            "of research.",
        ),
        9: Meaning(
            "You tend to want work that means something. Teachers, higher "
            "study, publishing or a post in another place may lift your "
            "career, and seniors often see you as a person of principle. A "
            "useful but plain job can look too small to you, although it "
            "might be the very step that leads on.",
            "On a plain working day, think of the one person your work makes "
            "things easier for.",
        ),
        10: Meaning(
            "You may pick up almost any kind of task, stay loyal to those "
            "who trained you and step forward when somebody has to be "
            "responsible. Colleagues tend to lean on you for that reason. "
            "Private life can end up with whatever hours the job leaves "
            "over.",
            "Teach someone one of your tasks, so the work can run for a day "
            "without you.",
        ),
        11: Meaning(
            "Effort at work tends to turn into results you can count. Large "
            "organisations, sales or community projects may reward you, and "
            "colleagues often become friends. A cheerful mood follows when "
            "targets are met. It is tempting, though, to measure a good year "
            "only by its numbers.",
            "Put a goal that has nothing to do with income on your yearly "
            "list.",
        ),
        12: Meaning(
            "Much of your best work may happen out of sight. Foreign "
            "employers, research units, charities, night shifts or support "
            "roles can suit you, while dealings with offices and officials "
            "might cost time and fees. You are often more skilled than your "
            "reputation says, and that gap may worry you.",
            "Put your name on your work where you can, so the people who "
            "decide know whose it is.",
        ),
    },
    # Lord of house 11: gains, friends and networks
    11: {
        1: Meaning(
            "Friends and openings tend to find you without much chasing. You "
            "may treat people evenly, speak pleasantly and profit from "
            "simply being yourself. Hopes are large here. Since so much "
            "seems possible, you might judge a quite decent result by the "
            "one you had imagined.",
            "Look up last year's wishes and tick off those that quietly came "
            "true.",
        ),
        2: Meaning(
            "Gains have a habit of staying. Income from networks, trade or "
            "several small sources may settle into savings, and family "
            "members often benefit from the people you know. You can be "
            "open-handed with relatives. Generosity tends to get muddled "
            "when gifts and expectations travel in one envelope.",
            "Decide for yourself whether money given to family is a gift, "
            "and say so.",
        ),
        3: Meaning(
            "Your network tends to grow when you make or do things with "
            "people. Workshops, messages, short trips and practical skill "
            "may bring profit, and siblings or old schoolmates can turn into "
            "useful allies. Being handy at so much has a price, because "
            "others often find it easy to hand you their jobs.",
            "Name your main skill in one line, so people know what to call "
            "you for.",
        ),
        4: Meaning(
            "Wishes often take the form of a house. Gains may come through "
            "property, vehicles, relatives on the maternal side or friends "
            "from your home town, and they tend to flow back into comfort. A "
            "full, friendly house is lovely. Too much settled comfort can "
            "dull the appetite for the next goal.",
            "Leave one item on the home wish list open for a whole year.",
        ),
        5: Meaning(
            "Good friends feed your mind. You may gain through teaching, "
            "creative work, clubs or well-judged ideas, and romance can "
            "start inside a circle with common interests. Happiness tends to "
            "rise when you learn in company. The taste of the group might "
            "slowly replace your own.",
            "Form an opinion on a book or film before you read what friends "
            "say.",
        ),
        6: Meaning(
            "Income tends to ask for sweat. You may gain through service, "
            "competition, overtime or work in an unfamiliar place. When a "
            "friend wants the same post as you, you often find out how "
            "strong the friendship is. Tests of friendship can leave you "
            "with a small, honest circle, and a habit of checking who did more.",
            "With a good friend, agree openly on the things you do not "
            "compete for.",
        ),
        7: Meaning(
            "Much of what you gain may come through somebody beside you. A "
            "partner or their family can put in a good word, and you tend to "
            "repay it generously. At work, loyal clients often speak well of "
            "you. You often let the other "
            "person lead. Agreeable as that is, your own wishes may wait too "
            "long in the queue.",
            "Say your own wish aloud before a joint plan is fixed.",
        ),
        8: Meaning(
            "Profits may take detours. A project turns, a group breaks up or "
            "a payment comes in much later through joint funds, and you "
            "learn to plan for more than one outcome. You can be clever at "
            "seeing value in what others have written off. Hopes, though, "
            "tend to need a second start.",
            "Count money only when it has arrived, and plan the month from "
            "that.",
        ),
        9: Meaning(
            "Gain and good conduct seem to travel together. Mentors, "
            "universities, travel or people in respected posts may further "
            "your goals, and you are often valued for keeping your word. "
            "With such well-placed friends, it can be easy to overlook the "
            "quiet person at the edge of the group who has the better idea.",
            "Ask a newcomer in your circle what they would do differently.",
        ),
        10: Meaning(
            "Your contacts tend to add to your standing. Associations, "
            "clients or former colleagues may speak well of you, and "
            "disciplined work often turns a good connection into a real "
            "post. People respect your self-control. Friendships can become "
            "slightly official when every chat has some use.",
            "Meet an old friend with no agenda and your phone in another "
            "room.",
        ),
        11: Meaning(
            "One contact tends to lead to the next. You may learn something "
            "from a friend, use it in a project and meet three more people "
            "there, so that knowledge and gains rise side by side. The price "
            "is a crowded phone, with many acquaintances and perhaps few who "
            "know how you really are.",
            "A call with no purpose, just to hear how someone is, tends to "
            "bring people closer.",
        ),
        12: Meaning(
            "What comes in tends to go out again, often for a decent reason. "
            "Friends abroad, good causes, travel or comforts may draw on "
            "your gains, and you mix easily with people far from your own "
            "background. Open hands win affection. The yearly total, though, "
            "can puzzle you.",
            "Split incoming money into three parts on arrival, to keep, to "
            "use and to give.",
        ),
    },
    # Lord of house 12: expenses, rest and distant places
    12: {
        1: Meaning(
            "You tend to spend yourself freely. Time, money and attention "
            "may flow out to others or into private dreams, and you often "
            "need more rest and solitude than your friends expect. Foreign "
            "places can suit you. Behind a gentle, slightly absent manner "
            "you might notice far more than you say.",
            "Leave one evening a week empty on purpose, and guard it kindly.",
        ),
        2: Meaning(
            "Your words are often soft, and they can make your savings soft "
            "as well. Money may leave through family requests, treats or "
            "causes that touched you at the right moment. Kind speech is a "
            "real asset here. Firm figures tend to come harder to you.",
            "Answer a request for money with a friendly sentence that asks "
            "for a day.",
        ),
        3: Meaning(
            "Effort and withdrawal take turns. You may practise a skill "
            "alone, write in private or keep some distance from siblings and "
            "neighbours, and looking after your own needs can come first for "
            "a while. Solitary work often bears fruit this way. Silence, "
            "however, tends to be read as coldness.",
            "Send a short message that says you are busy and not upset.",
        ),
        4: Meaning(
            "Home can be a costly friend. Repairs, moves, rent or vehicles "
            "may take a steady bite out of income, and you might live far "
            "from the place that raised you. Somewhere in this you tend to "
            "learn that rest depends less on the walls than on the mood "
            "inside.",
            "Set up a repair fund for the house before you plan its "
            "decoration.",
        ),
        5: Meaning(
            "Study and imagination wander far. You may spend on courses, "
            "art, romance or trips in search of inspiration, and attention "
            "can drift away just before the exam or the deadline. Foreign "
            "languages, film, music or quiet writing often suit such a mind. "
            "Finishing is the harder half.",
            "Study in short blocks with a real break between them.",
        ),
        6: Meaning(
            "A loss can make you a better manager. A fee paid twice or a "
            "month that ran short often teaches you to check, compare and "
            "save, and large institutions or overseas teams may value that "
            "care. What tends to linger is irritation with your own people, "
            "who might not even know what they did.",
            "Walk around the block before you write the angry reply.",
        ),
        7: Meaning(
            "Partnerships may cost you something, in money, time or "
            "distance. You might be close to a person who travels, lives "
            "elsewhere or needs much space, and clients can expect more than "
            "was agreed. You tend to give without a word, and what nobody "
            "mentions is easy to overlook.",
            "State what is included in the price before the first favour "
            "begins.",
        ),
        8: Meaning(
            "Old texts are kind to this meeting of two hidden houses. You "
            "may stay pleasant and collected where others panic, and gains "
            "can come through something that was given up or thought lost. "
            "Research and solitude tend to feed you. Few people may know how "
            "much you handle alone.",
            "Accept the next offer of help, even if you could manage alone.",
        ),
        9: Meaning(
            "You may find your beliefs away from the usual places, on a long "
            "trip, in foreign study or in private reading. Advice from "
            "elders can sound out of date to you, and you often prefer to "
            "learn from your own mistakes. Teachers and friends might feel "
            "used if they hear from you only in times of need.",
            "Write to a former teacher when you want nothing from them.",
        ),
        10: Meaning(
            "Professional life comes with expenses, visible and hidden. "
            "Travel, licences, clothes, unpaid hours or demanding officials "
            "may eat into what the career brings. You often serve an "
            "institution loyally, at times in a distant place. Its thanks "
            "tend to be modest, so your own measure of success matters.",
            "List what your work really costs you in a month, hours "
            "included.",
        ),
        11: Meaning(
            "Gains and expenses use one door. Friends may help you "
            "generously at one time and cost you a good deal at another, and "
            "people outside your family can have a hand in your growth. "
            "International groups often suit you. Common bills tend to stay "
            "with whoever is too polite to mention them.",
            "Settle group costs on the day itself, while everyone is still "
            "in a good mood.",
        ),
        12: Meaning(
            "Rest, distance and spending are all strongly marked. You may "
            "love sleep, silence, travel or a life with a large private room "
            "in it, and money can leave quickly when you are tired or cross. "
            "Used with intention, solitude often becomes your best workshop.",
            "When a bad mood wants to go shopping, let it wait until "
            "breakfast.",
        ),
    },
}
