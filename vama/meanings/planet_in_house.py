"""What each of the nine planets tends to mean in each of the twelve houses.

PLANET_IN_HOUSE[planet][house] has two texts: what the place tends to mean, and
one small thing that tends to help. Houses are whole signs counted from the
lagna.

The direction of the texts follows chapter 8 of Phaladeepika, which goes
through all planets house by house, and chapters 12 to 23 of Brihat Parashara
Hora Shastra, which go through the houses. Two general rules are kept in mind:

- Directional strength: Jupiter and Mercury in house 1, Moon and Venus in 4,
  Saturn in 7, Sun and Mars in 10.
- Sun, Mars, Saturn, Rahu and Ketu do well in houses 3, 6 and 11.

The old texts are short and often harsh. Here the same point is put calmly, as
a gift with its cost. Examples from modern life are our own.
"""

from . import Meaning

PLANET_IN_HOUSE = {
    "Sun": {
        1: Meaning(
            means=(
                "You walk into a room like someone who has been put in "
                "charge, and people often treat you that way. Orders from "
                "above can set your teeth on edge, and pride heats up "
                "quickly. Give you a task that matters and you are hard to "
                "stop, while the small daily chores may wait for somebody "
                "else."
            ),
            helps=(
                "Let someone else finish speaking first, and your own point "
                "tends to carry further."
            ),
        ),
        2: Meaning(
            means=(
                "Money and pride sit close together here. You like to pay the "
                "bill yourself, and you may spend to keep up a standard that "
                "nobody else at the table was measuring. A blunt word from "
                "you can silence a family meal, yet in a real muddle "
                "relatives often turn to the one who speaks plainly."
            ),
            helps=(
                "Before a big purchase, ask whether you would still want it "
                "if nobody saw it."
            ),
        ),
        3: Meaning(
            means=(
                "Waiting for permission does not suit you, and the Sun lends "
                "you plenty of courage here. Presenting, writing or leading a "
                "small team may bring out real force, and you are often "
                "generous with time and money. Relatives and close colleagues "
                "can feel overruled when a matter they cared about was "
                "settled without them."
            ),
            helps=(
                "Ask one relative or colleague for an opinion while the "
                "matter is still open."
            ),
        ),
        4: Meaning(
            means=(
                "The fourth house is the Sun's midnight, far from applause, "
                "and ease at home may take you some years to build. Duty "
                "often calls just when you sit down to rest. Family property "
                "and the family name can weigh on you, and the skill to learn "
                "is leading a household without ruling it."
            ),
            helps=(
                "Leave the boss's voice at the door and give the first half "
                "hour at home to small talk."
            ),
        ),
        5: Meaning(
            means=(
                "Your mind likes the front row. You may learn best when you "
                "can perform, compete or explain the subject to others, and a "
                "walk through hills or forest often clears your thinking. "
                "Praise matters more to you than you admit, so one lukewarm "
                "comment can sting for days."
            ),
            helps=(
                "Show unfinished work to one honest friend, so that feedback "
                "becomes ordinary."
            ),
        ),
        6: Meaning(
            means=(
                "You can walk into a messy office, sort out who does what and "
                "earn respect from people who first opposed you. Rank and a "
                "good name often come to you through such contests, which may "
                "be why you turn even a quiet hour's work into one."
            ),
            helps=(
                "Choose one rivalry worth your effort each month and let the "
                "smaller ones go."
            ),
        ),
        7: Meaning(
            means=(
                "The Sun sets in the seventh house, so your wishes may step "
                "back while you study the other person's. Partners with "
                "status or strong opinions tend to attract you, and then both "
                "of you want the final word. A fair hearing can end such a "
                "quarrel fast. With clients you tend to hold firm on terms "
                "and on respect."
            ),
            helps=(
                "Agree early on who decides what, before a small matter grows "
                "into a contest of pride."
            ),
        ),
        8: Meaning(
            means=(
                "Much of your effort happens where nobody is watching, so "
                "recognition may come late or by a side road. Losing a title "
                "or a patron can hurt you more than losing money. Yet you are "
                "often the useful one in hard moments, because you can find "
                "out what went wrong and say it openly."
            ),
            helps=(
                "Keep a private record of what you solved, for the days when "
                "no one mentions it."
            ),
        ),
        9: Meaning(
            means=(
                "Principles matter to you, and you may measure a person by "
                "whether they keep their word. A father figure, a teacher or "
                "a senior often looms large, as a model or as someone to "
                "argue with. You lead best for a cause you believe in, though "
                "conviction can come out as a verdict on others."
            ),
            helps=(
                "Test a strong belief by explaining it to someone who grew up "
                "quite differently."
            ),
        ),
        10: Meaning(
            means=(
                "The Sun stands highest here, as it does at noon, and your "
                "work is rarely hidden. Roles with a clear title and real "
                "responsibility tend to attract you, and people in authority "
                "often notice what you deliver. The price of so much daylight "
                "is that a free Sunday can feel like wasted time and "
                "delegating like losing control."
            ),
            helps=(
                "Hand over one visible task completely, including the credit "
                "for it."
            ),
        ),
        11: Meaning(
            means=(
                "You like to think big, and you often end up as the one who "
                "speaks for the team or the association. Influential friends "
                "can be a real source of income, as long as the friendship "
                "survives your habit of expecting loyalty on your own terms."
            ),
            helps=(
                "Once in a while, join a group where you hold no post and "
                "just help with the chairs."
            ),
        ),
        12: Meaning(
            means=(
                "You may do a great deal and still feel unseen. The Sun works "
                "away from the stage here, in a distant city, a large "
                "institution or a back office, and spending on appearances "
                "can be a way of asking to be noticed. Distance from a father "
                "figure or a boss often pushes you to find a direction of "
                "your own."
            ),
            helps=(
                "Spend some time each week on work that satisfies you even if "
                "it stays unsigned."
            ),
        ),
    },
    "Moon": {
        1: Meaning(
            means=(
                "Your face tends to tell the day's story before you say a "
                "word. You pick up the mood of a room at once, and strangers "
                "may trust you with their worries within minutes. A plan made "
                "in the evening can look quite different by morning, because "
                "your feelings shift with the weather and the company."
            ),
            helps=(
                "Sleep on a decision once, then check whether you still feel "
                "the same."
            ),
        ),
        2: Meaning(
            means=(
                "Soft words open doors for you, and you often know the one "
                "sentence that calms an argument. Money may come and go like "
                "a tide, sometimes through food, family ties or dealing with "
                "the public. A low mood tends to end in shopping, and your "
                "kitchen cupboard can show what sort of month it has been."
            ),
            helps=(
                "A fixed amount set aside on payday tends to hold up better "
                "than good intentions."
            ),
        ),
        3: Meaning(
            means=(
                "Your courage rises and falls with your mood. On a good day "
                "you may write to ten people, take a short trip and start a "
                "new hobby. On a flat one the phone stays face down, and if "
                "you feel taken for granted you can turn careful with your "
                "time, even close-fisted."
            ),
            helps=(
                "When interest in a hobby fades, finish one small piece "
                "before you pick the next."
            ),
        ),
        4: Meaning(
            means=(
                "The fourth house supports the Moon well, and home is where "
                "you recharge. You tend to remember people by the tea they "
                "drank at your table, and comfort, a good vehicle and old "
                "friends may mean more to you than a grand title. When you do "
                "move, a part of you can stay behind in the old kitchen for "
                "months."
            ),
            helps=(
                "Take one familiar object along whenever you settle into a "
                "new room."
            ),
        ),
        5: Meaning(
            means=(
                "You learn through stories and pictures more easily than "
                "through dry rules, and ideas may arrive while you are half "
                "dreaming. Your judgement of people is often sound, since you "
                "notice what they feel as well as what they argue. In romance "
                "and creative work your interest can wax and wane, and one "
                "cool reply may empty a whole afternoon."
            ),
            helps=(
                "Keep a notebook close, since your better ideas tend to visit "
                "at odd hours."
            ),
        ),
        6: Meaning(
            means=(
                "A tense colleague or an untidy desk can follow you home, "
                "because daily work touches your feelings. You may take every "
                "complaint personally and say yes to one favour too many. The "
                "same thin skin makes you good with customers, whose trouble "
                "you often sense before they have explained it."
            ),
            helps=(
                "Write tomorrow's three tasks on paper before dinner, so that "
                "they stop circling in your head."
            ),
        ),
        7: Meaning(
            means=(
                "You may look for a partner who feels like home, and your "
                "mood can rise or sink with theirs. People often find you "
                "easy to like, and that helps in any business with the "
                "public, though you tend to agree too early just to keep "
                "things pleasant."
            ),
            helps=(
                "Say your own wish aloud before you ask what the other person "
                "would like."
            ),
        ),
        8: Meaning(
            means=(
                "You sense what is left unsaid, and a change of tone can tell "
                "you more than a long speech. Secrets tend to find you, and "
                "psychology, old family stories or mysteries of any kind may "
                "hold you for hours. Your own feelings are harder to reach, "
                "and a worry can go round for weeks before anyone hears of "
                "it."
            ),
            helps=(
                "Telling one trusted person about a worry often shrinks it to "
                "its real size."
            ),
        ),
        9: Meaning(
            means=(
                "Goodwill tends to travel ahead of you, so many of your plans "
                "get a friendly start. Faith may be more a feeling than a set "
                "of rules for you, which means that a trip, a song or a kind "
                "teacher can change your outlook, and so can the next one "
                "after that."
            ),
            helps=(
                "After an inspiring talk, wait a few days before you rebuild "
                "your plans around it."
            ),
        ),
        10: Meaning(
            means=(
                "Your working life is likely to be seen by many people and to "
                "serve a daily need, such as food, care, teaching or "
                "supplies. Its shape may change more than once, the way the "
                "Moon does, before it feels right. Praise and gossip can both "
                "sway you, so a decent cause often steadies you better than "
                "applause."
            ),
            helps=(
                "Keep one skill constant while the job titles around it "
                "change."
            ),
        ),
        11: Meaning(
            means=(
                "Openings often reach you through someone who likes you, "
                "because you are the one who remembers birthdays and calls "
                "old colleagues. Hopes can multiply faster than you can "
                "follow them, and being left out of a gathering may hurt more "
                "than a missed profit."
            ),
            helps=(
                "Pick two friendships to water this month instead of "
                "answering everybody a little."
            ),
        ),
        12: Meaning(
            means=(
                "You may need more time alone than people guess, because the "
                "moods of others cling to you like smoke to a jacket. "
                "Disappearing without a word can puzzle those who care, and "
                "money tends to slip out through kindness or one more small "
                "comfort. Sleep, water, daydreams and faraway places often "
                "bring you back to yourself."
            ),
            helps=(
                "A short note such as 'resting today, back tomorrow' keeps "
                "closeness intact while you recover."
            ),
        ),
    },
    "Mars": {
        1: Meaning(
            means=(
                "You tend to act while others are still discussing. A sharp "
                "reply can be out of your mouth before the thought is "
                "complete, and a slow meeting may feel like punishment. When "
                "something has to be started, lifted or defended, though, "
                "people often look round for you first."
            ),
            helps=(
                "Hard exercise early in the day often leaves you more patient "
                "by evening."
            ),
        ),
        2: Meaning(
            means=(
                "Your words can be as direct as a hammer, useful in a "
                "negotiation and rough at a family meal. Income may come "
                "through sheer drive, technical skill or work with tools, "
                "machines and land. Cash tends to leave the pocket as quickly "
                "as it arrives, because waiting for a better price tests you."
            ),
            helps=(
                "Ask the price in two other places before you pay, as a game "
                "against yourself."
            ),
        ),
        3: Meaning(
            means=(
                "Boldness suits you here. You can teach yourself a skill with "
                "your own hands, set off at short notice and keep going long "
                "after the others have gone home. Few people manage to push "
                "you around, yet you may push a little yourself, especially "
                "with a relative or close colleague who works more slowly."
            ),
            helps=(
                "Give the slower person a part of the job that is entirely "
                "their own."
            ),
        ),
        4: Meaning(
            means=(
                "Peace at home may take some effort, since you relax by "
                "fixing, moving or arguing about something. Property, repairs "
                "and vehicles can take up much of your strength, and you tend "
                "to defend your own space fiercely. The same heat that builds "
                "a house can scorch a quiet evening in it."
            ),
            helps=(
                "Give your restless hands a repair job before a family "
                "discussion starts."
            ),
        ),
        5: Meaning(
            means=(
                "Your mind attacks a problem head on, which suits maths, "
                "engineering, sport, strategy games and debate. Love can "
                "begin in a hurry and quarrel in a hurry. Long theory and "
                "careful second drafts may test you, and a risky bet tends to "
                "tempt you most when your patience has run out."
            ),
            helps=(
                "Do the last two steps of a problem slowly, where haste tends "
                "to cost you the answer."
            ),
        ),
        6: Meaning(
            means=(
                "Opposition tends to sharpen you. You can handle deadlines, "
                "disputes and rivals that would tire most people, so "
                "demanding jobs with a clear target may suit you well. Once "
                "the battle is won you might look around for another, and "
                "colleagues can end up as opponents without knowing why."
            ),
            helps=(
                "Plan something enjoyable for the day after a big deadline, "
                "before a new quarrel fills it."
            ),
        ),
        7: Meaning(
            means=(
                "Lively, strong people who say what they think tend to "
                "attract you as partners. In business, deals move along when "
                "you are at the table, because you push for an answer. "
                "Disagreements can turn into contests about who wins. A hard "
                "bargain today may cost a loyal client tomorrow."
            ),
            helps=(
                "Postpone an argument by one walk around the block and pick "
                "it up with a cooler head."
            ),
        ),
        8: Meaning(
            means=(
                "When a thing breaks, you are often the one who opens it up. "
                "Machines, tangled accounts and questions that everybody "
                "avoided can hold your full attention, and pressure may even "
                "calm you. Inheritance and joint money are touchier ground, "
                "where you tend to speak harshly in a quarrel and remember it "
                "longer than you show."
            ),
            helps=(
                "In joint money matters, put the agreement on paper while "
                "everyone is still friendly."
            ),
        ),
        9: Meaning(
            means=(
                "You fight for what you believe, and you may win the trust of "
                "powerful people while annoying a few others on the way. "
                "Teachers, elders and rule books can expect hard questions "
                "from you. A tough trek or a cause that needs hands often "
                "teaches you more than any sermon, as long as you do not "
                "start preaching yourself."
            ),
            helps=(
                "Learn the strongest argument of the other side before the "
                "next debate."
            ),
        ),
        10: Meaning(
            means=(
                "Mars gains strength from standing at the top of the chart, "
                "and work is your playing field. In a crisis people often "
                "look to you, and those who deliver tend to find you "
                "generous. Praise from above can have its price, because "
                "junior colleagues may find the pace harsh and you can "
                "mistake a calm week for failure."
            ),
            helps=(
                "Count the quiet days as part of the job, since teams often "
                "need them to recover."
            ),
        ),
        11: Meaning(
            means=(
                "When you want something, you tend to chase it until it is "
                "yours, and gains may come through competition, technical "
                "work or bold friends. You stand up for your circle without "
                "being asked. Once you start setting the tempo for everybody, "
                "however, a friend can become a rival over a small matter of "
                "credit."
            ),
            helps=(
                "Name each person's part aloud when the team reaches a "
                "target."
            ),
        ),
        12: Meaning(
            means=(
                "Anger may go underground here. You can seem calm for weeks "
                "while frustration burns in private, then spend it in one "
                "sudden purchase or a night of arguments in your head. Work "
                "in far places, behind closed doors or on hidden technical "
                "problems can give this force something useful to do."
            ),
            helps=(
                "A long run, swim or cycle ride on the same evening tends to "
                "empty the day's anger."
            ),
        ),
    },
    "Mercury": {
        1: Meaning(
            means=(
                "The lagna is a favourite place of Mercury, and your mind is "
                "often the first thing people notice. You talk with wit, pick "
                "up new subjects quickly and may look younger than you are. "
                "Several conversations can run in you at once, so a listener "
                "may still be on the first point when you reach the last."
            ),
            helps=(
                "Close a few browser tabs, real and mental, before you begin "
                "something that matters."
            ),
        ),
        2: Meaning(
            means=(
                "Your own wits can feed you, through writing, sales, "
                "accounts, teaching or a clever idea at the right moment. You "
                "may enjoy a well turned phrase as much as a good meal. The "
                "calculator in your head seldom rests, so family favours can "
                "turn into sums, and an unwise purchase into a reasonable "
                "one."
            ),
            helps=(
                "Tell a friend why you want the thing, and listen for the "
                "weak spot in your story."
            ),
        ),
        3: Meaning(
            means=(
                "Messages, calls, notes and short errands fill your days, and "
                "you may be the link that keeps a family or an office "
                "informed. Clever hands help you with design, typing, crafts "
                "or instruments. So much traffic can leave you flat by "
                "evening, with ten things begun and two signed off."
            ),
            helps=(
                "An hour with the phone in another room often brings back "
                "your good humour."
            ),
        ),
        4: Meaning(
            means=(
                "Books, screens and lively talk tend to make a place feel "
                "like home to you. You often have a practical head for rent, "
                "papers and property, and friends may enjoy your kitchen "
                "table more than any cafe. Feelings can get explained instead "
                "of felt, and a quiet house may still be noisy inside your "
                "mind."
            ),
            helps=(
                "Keep one corner of the home free of work, chargers and "
                "unread papers."
            ),
        ),
        5: Meaning(
            means=(
                "Puzzles, wordplay, coding and clever games tend to keep you "
                "happy for hours. A subject may become fully clear only after "
                "you have taught it to someone, which makes you a cheerful "
                "coach. In romance you often fall for the conversation first, "
                "and then you can overthink a simple compliment."
            ),
            helps=(
                "Explain each new topic in five plain sentences to someone "
                "who has not studied it."
            ),
        ),
        6: Meaning(
            means=(
                "A mistake in a contract, a bill or a line of code tends to "
                "catch your eye before anyone else sees it. Few can out-talk "
                "you, so a whole morning may go into proving a point while "
                "the real task waits. Audits, editing and customer support "
                "give that sharp eye honest work, though your tone can need "
                "softening."
            ),
            helps=(
                "Read a sharp email aloud before sending it, and take out the "
                "line you enjoyed most."
            ),
        ),
        7: Meaning(
            means=(
                "Talking is how you come close to people, and a partner who "
                "enjoys a long discussion may matter more to you than a "
                "dazzling one. You often dress with care and have a natural "
                "feel for trade, clients and terms. Keeping every option open "
                "can look like doubt to someone who is waiting for a plain "
                "answer."
            ),
            helps=(
                "Give a clear yes, no or date for an answer, even in small "
                "matters."
            ),
        ),
        8: Meaning(
            means=(
                "Research suits you, since you like to follow a thread until "
                "the hidden reason shows itself. An innocent remark can get "
                "examined like evidence, and that may tire the people around "
                "you. Given tax papers, insurance or a rare subject, the same "
                "habit often makes you the person others lean on, and it can "
                "bring you a name."
            ),
            helps=(
                "Ask what a person meant before you start looking for clues."
            ),
        ),
        9: Meaning(
            means=(
                "Maps, languages, law, old scriptures or simply a good "
                "lecture can make your week, and you have a talent for "
                "putting big ideas into simple words. Knowing many viewpoints "
                "may delay the day you choose one, and wisdom tends to reach "
                "your notebook before it reaches your habits."
            ),
            helps=(
                "Take one idea from each book and try it in ordinary life for "
                "a week."
            ),
        ),
        10: Meaning(
            means=(
                "Planning, writing and dealing with people tend to carry your "
                "career, and tasks you begin are often well organised from "
                "the first day. You may wear two hats at work, such as "
                "trading and teaching, or numbers and design. Because you "
                "adapt so well, others can hand you every odd job until your "
                "main craft gets little time."
            ),
            helps=(
                "Describe your work in one line, and let that line decide "
                "which extra tasks fit."
            ),
        ),
        11: Meaning(
            means=(
                "Contacts are worth a great deal in your hands. Knowing who "
                "needs what is half your trade, and income may grow through "
                "networks, trade, media or several small sources side by "
                "side. A wide circle can stay shallow, though, and promises "
                "made cheerfully in a group chat may be forgotten by the "
                "following week."
            ),
            helps=(
                "Note each promise on the day you make it, however small it "
                "seems."
            ),
        ),
        12: Meaning(
            means=(
                "Your mind wanders to far places, and it may work better in "
                "silence than in meetings. Foreign languages, private "
                "writing, poetry or research behind the scenes can suit you. "
                "Thoughts tend to keep talking after the light is off, and an "
                "unread clause or a lost receipt can quietly cost money."
            ),
            helps=(
                "A page of free writing before bed often gives restless "
                "thoughts a place to park."
            ),
        ),
    },
    "Jupiter": {
        1: Meaning(
            means=(
                "Jupiter is well placed in the lagna, and people often take "
                "you for someone they can ask. You meet life with hope, think "
                "about right and wrong, and tend to recover from setbacks "
                "because you expect things to turn out decently. That trust "
                "can make you careless with details, and advice may flow "
                "before anyone has requested it."
            ),
            helps=(
                "Ask a person whether they want a solution or just a "
                "listener."
            ),
        ),
        2: Meaning(
            means=(
                "Good food, generous words and a full shelf of books tend to "
                "belong to your idea of wealth. You speak in a way that "
                "others trust, which may help you earn through teaching, "
                "advising, finance or family trade. Open hands can loosen the "
                "budget, and you might find it hard to refuse a relative who "
                "asks."
            ),
            helps=(
                "Decide on a yearly sum for gifts and family help, and give "
                "from it with an easy mind."
            ),
        ),
        3: Meaning(
            means=(
                "Big ideas have to travel by small steps here, through "
                "letters, lessons, short courses and patient practice. "
                "Someone close to you may become known before you do, and you "
                "can feel that your own wisdom is underrated. Effort and "
                "money tend to wait until you are convinced, which protects "
                "you and also slows you down."
            ),
            helps=(
                "Put one modest piece of what you know in front of others "
                "each month."
            ),
        ),
        4: Meaning(
            means=(
                "A large table, a settled home and people who drop by without "
                "calling tend to be your idea of a good life. Books and long "
                "talks bring you peace, and you may stay close to the people "
                "or the town that raised you. Such comfort can hold you back "
                "when a better opening waits elsewhere."
            ),
            helps=(
                "Once a year, visit a place you might like to live in, just "
                "to keep the question open."
            ),
        ),
        5: Meaning(
            means=(
                "Judgement is your gift, and people with power may quietly "
                "ask what you think. You learn by understanding the meaning "
                "behind a subject, and you tend to do well as a teacher, "
                "coach or planner. High ideals can leave you disappointed in "
                "ordinary romance, or in students who want only the exam "
                "answers."
            ),
            helps=(
                "Offer one question in place of one piece of advice and see "
                "what the other person finds."
            ),
        ),
        6: Meaning(
            means=(
                "Filing, follow-up and other small duties often wait until "
                "they become urgent, because routine can feel too narrow for "
                "your plans. A quarrel shows you in a better light. You would "
                "rather settle a matter than win it, so rivals may lose "
                "interest, and both sides tend to accept you as the fair one "
                "in law, welfare or staff matters."
            ),
            helps=(
                "Pair a dull chore with a lecture or podcast you enjoy."
            ),
        ),
        7: Meaning(
            means=(
                "You may look for a partner who is also a teacher, a friend "
                "and an honest critic. Warmth and fairness make you pleasant "
                "to deal with, and many agreements hold because both sides "
                "gained something. A new alliance can fill you with such hope "
                "that you promise more than an ordinary month is able to "
                "deliver."
            ),
            helps=(
                "Let a new agreement run for a small trial period before you "
                "widen it."
            ),
        ),
        8: Meaning(
            means=(
                "Rewards may take the long way round here, through modest "
                "posts, patient study or duties that few people applaud. "
                "Upheaval often sets you searching for meaning, and others "
                "may bring you questions they dare not ask elsewhere. With "
                "common funds or inheritance, trust can run ahead of the "
                "paperwork."
            ),
            helps=(
                "Read the small print with someone who enjoys details more "
                "than you do."
            ),
        ),
        9: Meaning(
            means=(
                "Faith in something larger tends to guide your choices, and "
                "this is one of Jupiter's happiest places. Good teachers may "
                "cross your path, and you could become one yourself, in a "
                "classroom or on the road. Kind luck can also make you lazy, "
                "so that preparation slides to the last evening and your "
                "truth seems right for everyone."
            ),
            helps=(
                "Thank a former teacher with a few specific lines about what "
                "stayed with you."
            ),
        ),
        10: Meaning(
            means=(
                "You would rather have a clean name than a quick promotion, "
                "and seniors often rely on your judgement for that reason, in "
                "education, law, finance or public service. High principles "
                "can harden into lecturing, and you might accept more duties "
                "than one diary is able to hold."
            ),
            helps=(
                "Before you accept a new duty, decide which present one it "
                "replaces."
            ),
        ),
        11: Meaning(
            means=(
                "Friends with wide horizons tend to pull you upward, and "
                "chances may arrive through teachers, elders or people you "
                "once helped for free. You like gains that can be passed "
                "around. Because plenty seems normal to you, goals can swell "
                "beyond what the year allows, and a modest but good offer may "
                "be overlooked."
            ),
            helps=(
                "Write down what 'enough' looks like before you set the next "
                "target."
            ),
        ),
        12: Meaning(
            means=(
                "You may give time or money where nobody hears about it, and "
                "good causes tend to cost you more than planned. Your private "
                "beliefs are easily misunderstood, and a sharp remark can "
                "slip out when someone mocks them. Libraries, retreats, "
                "foreign places and large institutions often feed an inner "
                "life that few people know about."
            ),
            helps=(
                "A quiet morning alone each month tends to refill what you "
                "give away."
            ),
        ),
    },
    "Venus": {
        1: Meaning(
            means=(
                "People often warm to you before you have done anything, "
                "because of your clothes, your voice or simply the way you "
                "greet them. Help tends to turn up without much asking. "
                "Wanting to be liked can bend your opinions, though, and one "
                "bad photo may spoil a good morning."
            ),
            helps=(
                "Try one small, polite disagreement a day, and notice how "
                "often people still like you."
            ),
        ),
        2: Meaning(
            means=(
                "A pleasant voice and a taste for fine things tend to meet "
                "here, so poetry, singing, food or fashion may be close to "
                "your earning. You know how to praise people so that it "
                "sounds true. Quality has its price, and many small treats "
                "can quietly eat the money meant for something grander."
            ),
            helps=(
                "Name the one beautiful thing you are saving for and put its "
                "picture near your wallet."
            ),
        ),
        3: Meaning(
            means=(
                "Your artistic side may need practice more than applause, as "
                "with music, sketching or writing that grows line by line. "
                "Friendly messages and short outings warm your ties with "
                "neighbours and cousins. You can be reserved with affection "
                "and careful with money, so people sometimes read you as cool "
                "when you are simply waiting for a sign."
            ),
            helps=(
                "Send the kind message while you are thinking of it, before "
                "you polish it."
            ),
        ),
        4: Meaning(
            means=(
                "Venus is at ease in the house of home, and your rooms may "
                "show it in soft light, flowers, music or a well chosen "
                "chair. Guests often leave feeling cared for, and a "
                "comfortable vehicle can please you as much as fine clothes. "
                "Keeping everything lovely costs money, and sometimes a "
                "useful quarrel that you avoided to protect the mood."
            ),
            helps=(
                "Repair or rearrange something you own before buying its "
                "replacement."
            ),
        ),
        5: Meaning(
            means=(
                "You may think most clearly while making something beautiful, "
                "and romance, art and play come to you without much effort. A "
                "subject without charm is another story, and its book can "
                "stay closed until the night before the test. Friends often "
                "lean on you when they have been treated unkindly, since you "
                "protect people without making a show of it."
            ),
            helps=(
                "Stay with a hobby past its first easy stage, where real "
                "style tends to appear."
            ),
        ),
        6: Meaning(
            means=(
                "Affection can turn into chores here, with you doing favours "
                "in the hope of being cherished. Money may also go on keeping "
                "everyone content. Your tact is real all the same, and few "
                "people stay angry with you, which is worth a lot in service "
                "jobs, design, hospitality or any office with two quarrelling "
                "desks."
            ),
            helps=(
                "Let a favour wait until someone asks for it clearly."
            ),
        ),
        7: Meaning(
            means=(
                "You do many things better in company, and a courteous "
                "partner can bring out your warmest side. Clients like "
                "dealing with you, so trade in clothes, events or anything "
                "pleasant may go well. Being liked so much is confusing as "
                "well as sweet, and your own plans tend to slip while you "
                "please another person."
            ),
            helps=(
                "Reserve one evening a week for a plan that is only yours."
            ),
        ),
        8: Meaning(
            means=(
                "Love for you may be private and intense, shown behind closed "
                "doors more than in public. The old texts link this place "
                "with comfort and wealth, which often arrive through pooled "
                "finances or someone else's support. You can keep a secret "
                "beautifully, though jealousy or unspoken tests may creep in "
                "where plain reassurance was wanted."
            ),
            helps=(
                "Ask for reassurance in simple words instead of waiting to "
                "see if it comes."
            ),
        ),
        9: Meaning(
            means=(
                "Respect and warmth go together in you, which may be why "
                "people of standing often take a liking to you. Lectures, "
                "journeys and cultured company tend to bring pleasant chances "
                "your way. You can fall in love with a place, a philosophy or "
                "someone from another background so quickly that the "
                "practical questions arrive late."
            ),
            helps=(
                "When a new place enchants you, ask someone who lives there "
                "about rent, rain and Monday mornings."
            ),
        ),
        10: Meaning(
            means=(
                "People may know you for doing your job with style. Work in "
                "art, media, beauty, diplomacy or hospitality can suit you, "
                "and a friendly office matters almost as much as the salary. "
                "Goodwill often lifts you, while awkward decisions, such as "
                "refusing a nice colleague, may be left lying on the desk."
            ),
            helps=(
                "Tackle the one awkward conversation of the week before lunch "
                "on Monday."
            ),
        ),
        11: Meaning(
            means=(
                "A party, a club or a common love of music can lead you to "
                "paid work, since social life and income often mix for you. "
                "Popularity takes upkeep, though, and evenings out, gifts and "
                "group trips may use up the very gains they brought."
            ),
            helps=(
                "Invite friends over for something simple, where the talk "
                "matters more than the bill."
            ),
        ),
        12: Meaning(
            means=(
                "This is a gentle place for Venus, which likes soft beds, "
                "private music, far shores and time out of sight. You may "
                "spend gladly on comfort, and your affection often shows in "
                "secret kindness. Longing can paint a distant person or "
                "country in prettier colours than the real one, and luxury "
                "tends to look cheaper at midnight."
            ),
            helps=(
                "Save late night orders in a list and look at them again in "
                "daylight."
            ),
        ),
    },
    "Saturn": {
        1: Meaning(
            means=(
                "You may have felt older than your age when you were young, "
                "with duties or doubts arriving early. A habit of expecting "
                "the worst can hide how capable you are, and some mornings "
                "are slow to start. Staying power is what Saturn gives in "
                "return, and people often grow lighter with it as the years "
                "go by."
            ),
            helps=(
                "Dress and begin as if the day might go well, even on a grey "
                "morning."
            ),
        ),
        2: Meaning(
            means=(
                "Money may be tight or tightly held early on, and comfort "
                "tends to build in later years, perhaps far from where you "
                "started. You weigh each word, so what you say usually "
                "counts. Family talk can feel dry or heavy with duty, and "
                "thrift may go on long after it is needed."
            ),
            helps=(
                "Put a little fun money into the budget, and spend it without "
                "an apology."
            ),
        ),
        3: Meaning(
            means=(
                "You can practise the same skill for years, and your courage "
                "shows as endurance more than noise. Starting is the hard "
                "part, since a heavy mood or one more doubt may hold you at "
                "the door. You think carefully and give more than you "
                "advertise, even if talk with relatives or neighbours tends "
                "to stay formal."
            ),
            helps=(
                "Begin with ten dull minutes, because the start tends to be "
                "the heaviest part."
            ),
        ),
        4: Meaning(
            means=(
                "Home may have taught you responsibility before it taught you "
                "rest. You often prefer an old, plain, solid house, and "
                "property could take patience and many papers before it feels "
                "settled. Emotional warmth can be hard to ask for, so you may "
                "repair the roof when a hug was meant."
            ),
            helps=(
                "Say the fond thing aloud now and then, even if it feels "
                "clumsy."
            ),
        ),
        5: Meaning(
            means=(
                "Learning tends to be slow and thorough for you, with results "
                "that last beyond the exam. You may distrust your own "
                "creativity and polish an idea until the right moment has "
                "gone. In love you take time to open up, and play can feel "
                "like a language learned late, though your humour is often "
                "wonderfully dry."
            ),
            helps=(
                "Do something badly for fun once a week, such as singing, "
                "drawing or dancing."
            ),
        ),
        6: Meaning(
            means=(
                "Long tasks, hard routines and difficult colleagues rarely "
                "scare you. Rivals often tire first, because you do the work "
                "properly every day, and people may value you most when order "
                "has broken down. Stubborn self-respect helps you stand firm, "
                "but it can also keep you in a thankless job for too long."
            ),
            helps=(
                "Review your workload every quarter and name one duty that "
                "has outlived its reason."
            ),
        ),
        7: Meaning(
            means=(
                "The seventh house gives Saturn strength, and a promise tends "
                "to be a serious matter for you. You may choose a partner "
                "slowly and prefer someone mature, steady and practical to "
                "someone who sparkles. Contracts and long term clients suit "
                "this patience. Affection, though, can shrink into schedules "
                "and duty when neither of you makes room for play."
            ),
            helps=(
                "Put an evening of plain fun into the calendar with the same "
                "respect as a meeting."
            ),
        ),
        8: Meaning(
            means=(
                "Worries may be carried alone, and further than necessary, so "
                "friends can mistake your silence for coldness. Money that "
                "you hold together with others tends to come with delays and "
                "conditions. Few people have your patience for an old "
                "archive, a tax tangle or a slow change, which is often why "
                "the difficult file lands on your desk."
            ),
            helps=(
                "Sort one old file or box at a time, and let the finished "
                "pile encourage you."
            ),
        ),
        9: Meaning(
            means=(
                "Ready made answers rarely satisfy you, and belief may come "
                "only after a long season of doubt. Tradition can feel like a "
                "cold room, and you might dismiss good advice because it "
                "sounds too hopeful. What you do come to trust has usually "
                "been tested, often through law, history, field work or a "
                "strict old teacher."
            ),
            helps=(
                "Follow one teacher or subject for a full year before you "
                "judge its worth."
            ),
        ),
        10: Meaning(
            means=(
                "Your career may resemble a mountain path, slow at first and "
                "impressive when you look back. The old texts speak of "
                "ministers and farmers here, people who carry weight and wait "
                "for a harvest. Authority often comes to you through "
                "reliability, and the cost can be long hours, lonely "
                "decisions and little applause on the way."
            ),
            helps=(
                "Mark each finished stage with a small celebration before you "
                "look up at the next slope."
            ),
        ),
        11: Meaning(
            means=(
                "Gains tend to come late, steadily and in a form that stays. "
                "A handful of proven friends may suit you better than a "
                "crowd, with older or experienced people among them. Large "
                "goals do not frighten you because you cut them into years, "
                "though you can postpone enjoying the results until some "
                "distant day that keeps moving."
            ),
            helps=(
                "Use a small part of each gain soon, so that the reward feels "
                "real."
            ),
        ),
        12: Meaning(
            means=(
                "Asking for help may feel harder than managing alone, and old "
                "regrets sometimes keep you company at night. Small expenses "
                "tend to be watched closely, until duty makes you pay for "
                "something large. Solitude can also be your workshop, and a "
                "quiet room, an institution or a place far from home may see "
                "your finest work."
            ),
            helps=(
                "Let one person help you with something small, just to keep "
                "the door from rusting."
            ),
        ),
    },
    "Rahu": {
        1: Meaning(
            means=(
                "Something about you stands out, perhaps your style, your "
                "accent or the road you came by. You tend to reinvent "
                "yourself, and hunger for experience can carry you into rooms "
                "where nobody from your circle has been. A borrowed image may "
                "fit so well that you forget which wishes are your own."
            ),
            helps=(
                "Every few months, list the things you enjoy that no one has "
                "ever applauded."
            ),
        ),
        2: Meaning(
            means=(
                "Money can fascinate you, and you may earn in unusual ways, "
                "through technology, foreign links or a powerful backer. Your "
                "words are persuasive and sometimes a shade more colourful "
                "than the facts, though your heart is softer than your sales "
                "pitch. Appetite for more tends to grow with each gain, at "
                "the table and at the bank."
            ),
            helps=(
                "State the plain number first, and tell the exciting story "
                "afterwards."
            ),
        ),
        3: Meaning(
            means=(
                "Fear tends to shrink once you move, so you may send the bold "
                "message or take the unknown route while others ask around. "
                "Media, marketing and self made projects suit your stubborn "
                "drive. Old friends and relatives can find themselves treated "
                "as competitors, especially when you grow faster than they "
                "expected."
            ),
            helps=(
                "Tell your old companions what you learned from them, while "
                "your new plans take off."
            ),
        ),
        4: Meaning(
            means=(
                "The next address often seems to hold the missing peace, so "
                "settling can be hard. You may move several times, or make a "
                "home quite unlike the one you grew up in. Friends tend to "
                "become a second family, and contentment comes in bright "
                "patches, mostly on days when you have stopped comparing."
            ),
            helps=(
                "Unpack fully, even for a short stay, and learn the names of "
                "two neighbours."
            ),
        ),
        5: Meaning(
            means=(
                "Your imagination likes odd theories and ideas that are ahead "
                "of the syllabus. Film, gaming, new software or a clever "
                "shortcut may hold you until dawn. Romance can turn into "
                "fascination, with more thrill than fondness, and a hunch "
                "tends to feel like proof before anyone has checked it."
            ),
            helps=(
                "Talk a brilliant idea through with a patient friend before "
                "you stake much on it."
            ),
        ),
        6: Meaning(
            means=(
                "You can be hard to beat, since you study the rules of a "
                "contest and then find the path nobody guarded. Strange "
                "disputes, difficult offices or messy systems may become your "
                "speciality and pay you well. The habit of scanning for "
                "rivals tends to stay on after work, when a harmless "
                "colleague can look like a plotter."
            ),
            helps=(
                "Check a suspicion against facts once, then give it the rest "
                "of the day off."
            ),
        ),
        7: Meaning(
            means=(
                "Partners from another region, culture or way of life may "
                "attract you, and ordinary matches can seem pale beside them. "
                "In trade you tend to do well with foreign clients, online "
                "buyers or new markets. Strong attraction can blur your eye "
                "for terms and character, and doing everything your own way "
                "may leave the other side guessing."
            ),
            helps=(
                "Take time to see a new partner on ordinary days, in traffic, "
                "in queues and when tired."
            ),
        ),
        8: Meaning(
            means=(
                "Hidden things tend to pull at you, from detective stories "
                "and old sciences to the money trail behind the news. Plans "
                "may change course at short notice, and you often come out of "
                "it with skills that nobody taught you. A private arrangement "
                "can look simple at first and take a great deal of explaining "
                "later."
            ),
            helps=(
                "Keep any common account so simple that a stranger could "
                "follow it."
            ),
        ),
        9: Meaning(
            means=(
                "You may oppose an inherited belief partly to see whether it "
                "holds. The old text sees the head of a village or group "
                "here, someone who speaks against the stream and is followed "
                "all the same. Distant travel and mixed traditions often "
                "attract you, though a dazzling speaker can win your trust "
                "faster than a quiet, honest one."
            ),
            helps=(
                "Look at how a teacher treats ordinary helpers before you "
                "adopt the teaching."
            ),
        ),
        10: Meaning(
            means=(
                "Ambition runs strong here, and you may become known for "
                "something that was hardly a job when you were born. Size, "
                "public attention and handling other people's business seldom "
                "frighten you. Fame can become the goal while the craft "
                "waits, and a quick climb may leave gaps that critics enjoy "
                "pointing out."
            ),
            helps=(
                "Spend one hour on the basic skill for every hour spent on "
                "being seen."
            ),
        ),
        11: Meaning(
            means=(
                "Big networks, big numbers and modern tools are often where "
                "your gains begin. Rahu does well here, and you may meet "
                "useful people in places your family would find odd. Wishes "
                "can grow like a list that adds two lines for each one "
                "crossed off, and some contacts tend to last just as long as "
                "the benefit does."
            ),
            helps=(
                "Once a month, call a friend from whom you want nothing at "
                "all."
            ),
        ),
        12: Meaning(
            means=(
                "You may feel freer where nobody knows your name, and foreign "
                "lands, late nights and private worlds tend to draw you in. "
                "Spending can leak away unseen, through forgotten "
                "subscriptions and sudden trips. A rich imagination is the "
                "better side of all this, useful in film, research or work "
                "across time zones."
            ),
            helps=(
                "Go through your bank statement every month with a cup of tea "
                "and a red pen."
            ),
        ),
    },
    "Ketu": {
        1: Meaning(
            means=(
                "You may come across as hard to place, present in the room "
                "and yet watching it from outside. Labels do not hold you for "
                "long, and you tend to drop a role just when others have got "
                "used to it. Sharp instinct is the gift, while people close "
                "to you can feel unthanked because so much stays unsaid."
            ),
            helps=(
                "Say thank you in words, even when your gratitude seems "
                "obvious to you."
            ),
        ),
        2: Meaning(
            means=(
                "Savings and possessions may interest you less than they "
                "interest your family, so money can drift unless someone "
                "keeps a list. You speak little or very bluntly, and a "
                "clipped sentence tends to sound harsher than intended. Meals "
                "often happen at other people's tables, and feeling at home "
                "among relatives may take time."
            ),
            helps=(
                "Automatic saving suits you, since it works while your "
                "attention is elsewhere."
            ),
        ),
        3: Meaning(
            means=(
                "While others discuss the risk, you may simply go and do it, "
                "without telling anyone first. Your hands are often gifted, "
                "for tools, instruments, code or sport, and they can bring "
                "you a good name. Messages are another matter, as you tend to "
                "reply late, and a friend or relative may wonder where you "
                "went."
            ),
            helps=(
                "Reply with one line today instead of a perfect page next "
                "week."
            ),
        ),
        4: Meaning(
            means=(
                "You may leave the place where you grew up, in body or in "
                "spirit, and live lightly in rooms that belong to others. "
                "Possessions, vehicles and property papers tend to slip from "
                "your attention. Few things tie you down, which gives "
                "freedom, but a quiet homesickness can visit even in a "
                "comfortable house."
            ),
            helps=(
                "Brew the same tea each evening, wherever you happen to live."
            ),
        ),
        5: Meaning(
            means=(
                "Understanding may strike you in a flash, without the steps a "
                "teacher wants to see. You can be drawn to symbols, chess, "
                "mathematics, programming or spiritual texts, and dislike "
                "learning for show. In romance you tend to step back just as "
                "things grow sweet, and talents may lie unused because they "
                "cost you no effort."
            ),
            helps=(
                "Write out the steps behind a quick answer, so that others "
                "can follow you."
            ),
        ),
        6: Meaning(
            means=(
                "The old texts are kindest to Ketu in the sixth house. "
                "Outer quarrels you tend to settle firmly and quickly. "
                "Whether they settle inside you is another matter. A stubborn "
                "problem often gives way to one clean cut from you, while the "
                "forms that go with it can be left for somebody else."
            ),
            helps=(
                "Finish the paperwork while the solution is fresh, before "
                "your interest moves on."
            ),
        ),
        7: Meaning(
            means=(
                "You can love someone sincerely and still keep a door open to "
                "your own silence. Partners may sense that a part of you is "
                "elsewhere, and bargaining for attention or status tends to "
                "bore you. Clients like your lack of pushiness, though deals "
                "can fade without a follow-up, and a slight may make you "
                "leave without explaining."
            ),
            helps=(
                "Ask one curious question a day, so that the other person "
                "knows you are really there."
            ),
        ),
        8: Meaning(
            means=(
                "You have a keen nose for what is hidden, which suits "
                "research, code, old languages or repair work. Plans and "
                "friendships can end abruptly, as you tend to move on faster "
                "than you talk about it. People who counted on you may be "
                "left with half an explanation, even where your reason was a "
                "good one."
            ),
            helps=(
                "Leave a short handover note before you walk away from "
                "something."
            ),
        ),
        9: Meaning(
            means=(
                "Inherited beliefs may fit you like somebody else's coat. "
                "Truth, for you, tends to be found alone, by experience, "
                "silence or long walks, and official teachers can lose your "
                "respect over one false tone. That gives an honest inner "
                "compass, yet fortunate offers may slip by because you "
                "distrust whatever comes with praise or ceremony."
            ),
            helps=(
                "Keep the useful half of a lesson, even when the teacher "
                "disappoints you."
            ),
        ),
        10: Meaning(
            means=(
                "You may become well known for a special skill and care "
                "strangely little about the title on the card. Boldness helps "
                "you begin, and obstacles tend to appear around rules, bosses "
                "and the parts of a job that feel empty. Changing track "
                "without much notice can confuse others, who saw a career "
                "where you saw a finished task."
            ),
            helps=(
                "Write down what the last role taught you before you pick the "
                "next one."
            ),
        ),
        11: Meaning(
            means=(
                "What you need tends to turn up, often through a person you "
                "hardly know or a chance you did not chase. You may put money "
                "aside without much fuss and enjoy good things quietly. Large "
                "groups can tire you, and because you seldom say what you "
                "hope for, friends might not know how to help."
            ),
            helps=(
                "Mention one wish openly to a friend, and let the answer "
                "surprise you."
            ),
        ),
        12: Meaning(
            means=(
                "Silence can feel like company to you, and later tradition "
                "sees this as a natural place for Ketu's inner search. You "
                "may lose track of hours in study, stillness or a distant "
                "town. Money tends to vanish on things you cannot name a week "
                "later, and pulling away can become a reflex when a simple "
                "talk would have done."
            ),
            helps=(
                "Set a gentle alarm for meals, bills and calls when you "
                "disappear into your own world."
            ),
        ),
    },
}
