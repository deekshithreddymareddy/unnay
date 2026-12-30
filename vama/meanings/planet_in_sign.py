"""What each of the nine planets tends to mean in each of the twelve signs.

PLANET_IN_SIGN["Mars"]["Leo"] is a Meaning with two texts: what it tends to
mean, and what tends to help. The signs are sidereal, as in the rest of Unnay.

The old texts behind it:
- Brihat Jataka 17 (Moon) and 18 (Sun, and Mars to Saturn) in the signs.
- Saravali 22 (Sun), 23 (Moon) and 25 to 29 (Mars to Saturn).
- Phaladeepika 9.14 to 9.18 for a planet that is exalted, in its own sign, in
  a friend's or an enemy's sign, or debilitated.

The texts follow the direction of these verses in calm words of our own. Where
a verse is harsh, we describe the tension in it and its useful side. What the
verses say about illness, death, crime and children is left out. A debilitated
planet has to work harder. It is not called bad.

Rahu and Ketu are not in these chapters. They rule no sign here, and the old
texts do not agree on where they are exalted. Their entries rest on general
tradition: Rahu makes the themes of a sign stronger and more unusual, Ketu
makes them familiar and a little distant.
"""

from . import Meaning

PLANET_IN_SIGN = {
    "Sun": {
        "Aries": Meaning(
            means=(
                "The Sun is exalted here, so confidence tends to come without "
                "long preparation. When a situation is messy and everyone "
                "waits, you may already be giving out the tasks. A duty you "
                "have accepted is carried with loyalty. Taking orders suits "
                "you less, and you can push back before you have heard them "
                "to the end."
            ),
            helps=(
                "Ask for a second view before you announce the decision."
            ),
        ),
        "Taurus": Meaning(
            means=(
                "Your pride often rests on solid things, such as good work, "
                "savings, fine cloth and a tidy home. Music or a trained "
                "voice may matter too. In a heated meeting you tend to keep "
                "your manners while others lose theirs. Changing your mind in "
                "public can feel like losing face, so old positions are "
                "sometimes held too long."
            ),
            helps=(
                "Now and then, look at an old opinion and note what has "
                "changed since you formed it."
            ),
        ),
        "Gemini": Meaning(
            means=(
                "You like to be respected for what you know. Explaining suits "
                "you, your language is usually correct, and your polite style "
                "can keep a talk going with almost anyone. With five "
                "interests open at once, however, people may struggle to say "
                "what you are really an expert in."
            ),
            helps=(
                "Choose one subject for the year and let the others be "
                "hobbies."
            ),
        ),
        "Cancer": Meaning(
            means=(
                "Your confidence tends to rise and fall with the mood of the "
                "people close to you. You may take on work that was not yours "
                "to do, carry it with quiet dignity and then feel hurt when "
                "nobody mentions it. Plans begun with warmth can lose "
                "strength once the feeling changes. On secure days you often "
                "lead kindly."
            ),
            helps=(
                "Tell people what you took on for them while you can still "
                "say it kindly."
            ),
        ),
        "Leo": Meaning(
            means=(
                "At home in its own sign, the Sun shines steadily. You are "
                "likely to lead by presence and to give a task your whole "
                "heart when it is yours alone. Crowds may look to you, yet a "
                "day in the hills or a quiet hour often restores you better. "
                "Being corrected in front of others can be hard to swallow."
            ),
            helps=(
                "Let a trusted person criticise you freely, and leave your "
                "answer for the next day."
            ),
        ),
        "Virgo": Meaning(
            means=(
                "You would rather be useful than loud. Neat writing, exact "
                "sums and the patience to repair what others throw away often "
                "earn you respect bit by bit. One small mistake may bother "
                "you longer than ten good results please you. Bolder people "
                "can collect the credit while you are still checking."
            ),
            helps=(
                "Keep a page of finished work and show it when your role is "
                "discussed."
            ),
        ),
        "Libra": Meaning(
            means=(
                "The Sun is debilitated here, which means confidence has to "
                "be built with more care. You may look at every side, adjust "
                "to a partner or a group, and only later ask what you "
                "wanted yourself. When that question comes early, the same "
                "habit tends to turn into fairness, and people often trust "
                "you as a go-between."
            ),
            helps=(
                "Write down your own answer before you ask anyone else for "
                "theirs."
            ),
        ),
        "Scorpio": Meaning(
            means=(
                "Difficult work tends to wake you up. A fault nobody can find "
                "or a subject that others avoid may hold you long after "
                "everyone has gone home. You argue with the same force, so a "
                "disagreement can become a matter of honour when a simple "
                "question would have settled it."
            ),
            helps=(
                "A night's sleep between the sharp words and your reply tends "
                "to cool the matter."
            ),
        ),
        "Sagittarius": Meaning(
            means=(
                "You feel most yourself when your work serves a principle. "
                "Teachers, seniors and relatives may respect your "
                "straightforward manner, and you often train others gladly, "
                "whether in a sport, a craft or a subject. The weak spot is a "
                "lecture given to a friend who only wanted company."
            ),
            helps=(
                "Before giving advice, ask if the other person wants ideas or "
                "just an ear."
            ),
        ),
        "Capricorn": Meaning(
            means=(
                "Recognition tends to arrive late here and through plain "
                "work. Many with this Sun begin with tasks that seem below "
                "their ability, learn every step of them and rise without "
                "much noise. Worry about money or rank can make you hold back "
                "praise, and relatives may read your silence as coldness."
            ),
            helps=(
                "Say a word of praise when you think it, even if the work is "
                "not finished."
            ),
        ),
        "Aquarius": Meaning(
            means=(
                "You tend to stand a little outside the group, even while you "
                "work for it. A cause may hold your loyalty for years, while "
                "a boss with a title but no skill is likely to hear your "
                "questions. Such frankness can make recognition slow to come. "
                "Friends sometimes feel that they come second to the idea."
            ),
            helps=(
                "Stay in touch with a few friends who care for none of your "
                "causes."
            ),
        ),
        "Pisces": Meaning(
            means=(
                "You often win respect through warmth instead of command. "
                "Lively talk can make you popular, and trade or work linked "
                "with water or faraway places may suit you. The trouble "
                "begins with a friendly yes. To please someone you might "
                "promise more than the day can hold, then avoid the person "
                "who is waiting."
            ),
            helps=(
                "Check your calendar before you say yes, and name a date you "
                "can keep."
            ),
        ),
    },
    "Moon": {
        "Aries": Meaning(
            means=(
                "Feelings arrive fast and leave fast. A flare-up at breakfast "
                "may be forgotten by lunch on your side, while the other "
                "person is still thinking about your words. Self-respect "
                "matters more to you than comfort, and sitting still with a "
                "sad mood can feel harder than any task."
            ),
            helps=(
                "A brisk walk before an important talk tends to take the "
                "early heat out of it."
            ),
        ),
        "Taurus": Meaning(
            means=(
                "The mind often rests easily in this sign, where the Moon is "
                "exalted. You can calm others just by staying slow and kind, "
                "and you forgive more than you mention. Good food and "
                "familiar songs go a long way. Comfort may also hold you in "
                "place, so an arrangement that no longer suits you goes on "
                "because it is cosy."
            ),
            helps=(
                "Small changes, such as a new route or a new dish, make the "
                "bigger ones feel less strange."
            ),
        ),
        "Gemini": Meaning(
            means=(
                "Your mind likes company. You often guess what people are "
                "thinking before they finish, lighten a heavy talk with a "
                "joke and feel better after telling someone about your day. "
                "Quiet evenings may turn into a dozen open chats, and a "
                "feeling can get explained so well that you forget to feel "
                "it."
            ),
            helps=(
                "Put the phone in another room for the last half hour of the "
                "evening."
            ),
        ),
        "Cancer": Meaning(
            means=(
                "The Moon rules this sign, so your feelings and your home are "
                "closely tied. Even a rented room tends to look lived in "
                "within a week, and a kindness may be remembered for decades. "
                "Moods can rise and fall like a tide, and savings sometimes "
                "do the same. A gentle word usually reaches you where "
                "pressure only closes the door."
            ),
            helps=(
                "Mark your mood on a calendar for a month, and its pattern "
                "may begin to show."
            ),
        ),
        "Leo": Meaning(
            means=(
                "You love in a big, loyal and rather proud way. Generosity "
                "comes easily, principles stay firm and you are often the one "
                "who speaks up for a person being treated badly. A forgotten "
                "greeting or a careless joke can sit in you far longer than "
                "it deserves, because you rarely admit that it hurt."
            ),
            helps=(
                "Mention the small hurt on the same day, in one plain "
                "sentence."
            ),
        ),
        "Virgo": Meaning(
            means=(
                "Care, for you, is a practical thing. It may show when you "
                "fix a form, remember a preference or notice that someone has "
                "not eaten, and your words are usually gentle and true. The "
                "mind keeps a running list of what could be better, so rest "
                "can feel like something to be earned."
            ),
            helps=(
                "Write tomorrow's list before dinner, then let the evening "
                "have no tasks in it."
            ),
        ),
        "Libra": Meaning(
            means=(
                "Few things calm you like fair dealing and a peaceful home. "
                "Tension between people reaches you at once, you dislike "
                "taking what is not yours, and buying and selling may come "
                "naturally. Decisions can wobble, since every opinion you "
                "hear seems reasonable for about an hour."
            ),
            helps=(
                "For small choices, set a time limit and take the option you "
                "liked first."
            ),
        ),
        "Scorpio": Meaning(
            means=(
                "Inner calm may take more effort here, because the Moon is "
                "debilitated in this sign. You tend to feel strongly and show "
                "little, and you might test people quietly before trusting "
                "them. That guarded heart has a brave and useful side, since "
                "others often bring you troubles they dare not tell anyone "
                "else."
            ),
            helps=(
                "Telling the whole story to someone you trust can make the "
                "week feel lighter."
            ),
        ),
        "Sagittarius": Meaning(
            means=(
                "Hope is your usual weather. Speech flows, several projects "
                "begin because each one sounds wonderful, and anyone who "
                "taught you something may have your thanks for years. "
                "Pressure makes you stubborn while a kind request gets almost "
                "anything, so people who push you can miss how willing you "
                "are."
            ),
            helps=(
                "When someone pushes, ask for the reason and a day to think "
                "it over."
            ),
        ),
        "Capricorn": Meaning(
            means=(
                "You tend to treat a feeling like a task, quietly and when "
                "its turn comes. Good advice is heard, money is kept for a "
                "proper need, and your manners hold even on a tired day. "
                "Music or writing may show a softer side that surprises "
                "people. Those close to you might wait a long time for a "
                "tender word."
            ),
            helps=(
                "A private notebook gives feelings a place to go when talking "
                "is hard."
            ),
        ),
        "Aquarius": Meaning(
            means=(
                "Friends can be a second family to you. Long walks, flowers "
                "and a pleasant scent may please you more than grand outings, "
                "and you watch your own moods as if from across the street. "
                "Spirits and fortunes tend to go up and down by turns, and in "
                "a low week you are more likely to vanish than to call."
            ),
            helps=(
                "Agree with a friend on a short message that simply means you "
                "would like company."
            ),
        ),
        "Pisces": Meaning(
            means=(
                "You soak up the mood of a place like a cloth in water. "
                "Music, stories and courteous talk come naturally, and you "
                "may win over even people who arrived ready to dislike you. "
                "It can be hard to tell whose sadness you are carrying. A "
                "sudden irritable hour is often a sign of too much company."
            ),
            helps=(
                "After a crowded day, twenty quiet minutes near water or "
                "music can settle the mind."
            ),
        ),
    },
    "Mars": {
        "Aries": Meaning(
            means=(
                "Mars stands in its own sign, and you tend to act before "
                "doubt has time to speak. You start early, say the blunt "
                "truth and often take the weaker side in a quarrel. Slow "
                "partners and long meetings can wear out your patience. "
                "Somewhere at home there may also be a cupboard of things "
                "begun with great excitement."
            ),
            helps=(
                "Find someone steady to finish with before you run to the "
                "next start."
            ),
        ),
        "Taurus": Meaning(
            means=(
                "Your strength goes into earning, feeding and holding on. "
                "Several people may lean on you without anyone noticing, and "
                "music, cooking or craft can take up a surprising amount of "
                "your force. You tend to hear advice politely and then do it "
                "your own way. When someone meddles with your money or "
                "belongings, your words may turn rough."
            ),
            helps=(
                "Name your limit early and softly, while it still takes only "
                "one sentence."
            ),
        ),
        "Gemini": Meaning(
            means=(
                "You fight with words and work with quick hands. A new tool "
                "may be mastered in an afternoon, a friend is often helped "
                "before asking, and several jobs tend to run side by side. "
                "Each message can feel urgent, so your effort scatters. In an "
                "argument you sometimes win the point and lose the mood."
            ),
            helps=(
                "An hour without alerts lets a single task have all your "
                "speed."
            ),
        ),
        "Cancer": Meaning(
            means=(
                "Effort has to find its way around moods here, where Mars is "
                "debilitated. House, land, kitchen and family can bring out "
                "your fiercest work, yet anger often goes silent and leaks "
                "out later in a slammed cupboard. Spoken early, that same "
                "heat tends to become loyal, tireless care."
            ),
            helps=(
                "Physical chores such as scrubbing or gardening give anger "
                "something useful to do."
            ),
        ),
        "Leo": Meaning(
            means=(
                "Courage with a touch of theatre suits you. You are often "
                "busy from morning to night, act boldly when people are "
                "watching and take hardship without complaint as long as your "
                "dignity is safe. Waiting for permission can feel unbearable, "
                "and you might take over a task that someone else was quietly "
                "doing well."
            ),
            helps=(
                "Ask who already owns the job before you step in to rescue "
                "it."
            ),
        ),
        "Virgo": Meaning(
            means=(
                "Your force likes to be exact. You may be steady with fiddly "
                "repairs, plan a job down to its last screw and disagree in a "
                "sweet voice. Worry about what could go wrong tends to delay "
                "the bold move. Money slips away in small sums, often on "
                "tools and upgrades that were meant to save it."
            ),
            helps=(
                "Decide beforehand how good is good enough, and stop when you "
                "reach it."
            ),
        ),
        "Libra": Meaning(
            means=(
                "You often act best with someone beside you. Your strength "
                "lies in bargaining, persuading and speaking up for fairness, "
                "and a good opponent can bring you to life. Wanting to win "
                "and wanting to be liked pull in different directions, so "
                "anger may come out as charm with a sharp edge, or as endless "
                "debate."
            ),
            helps=(
                "Settle what you want from a discussion before it begins, and "
                "stop once you have it."
            ),
        ),
        "Scorpio": Meaning(
            means=(
                "In its own sign of still water, Mars works out of sight. You "
                "may plan in silence, keep going when a task turns unpleasant "
                "and master a trade that needs nerve or sharp tools. Few "
                "people can match your stamina in a long contest, though an "
                "old wrong is also remembered in every detail."
            ),
            helps=(
                "Count what an old quarrel still costs you in time and "
                "attention."
            ),
        ),
        "Sagittarius": Meaning(
            means=(
                "For something you believe in, you can run a long way. Hard "
                "work often makes you more cheerful, you like to compete in "
                "the open, and powerful people do not impress you when they "
                "seem wrong. Saying so bluntly may cost more than the point "
                "was worth. A flash of anger near the finish sometimes spoils "
                "a good result."
            ),
            helps=(
                "Read an angry message aloud once before it leaves your "
                "phone."
            ),
        ),
        "Capricorn": Meaning(
            means=(
                "Mars is exalted here, because drive and discipline pull the "
                "same cart. You may set a distant goal, respect procedure, "
                "climb step by step and protect the people who depend on you. "
                "Authority often settles on you through results. The price "
                "can be a stern tone, and a habit of measuring even free "
                "hours by what they produced."
            ),
            helps=(
                "A weekly game or walk with no target and no score tends to "
                "loosen the stern tone."
            ),
        ),
        "Aquarius": Meaning(
            means=(
                "You often work best when nobody stands behind you. Left "
                "alone, you may tinker with a system until it runs better, or "
                "push through a change that a group has put off for years. "
                "Old rules can pull you into fights you had not planned. An "
                "angry exit sometimes undoes months of patient effort, "
                "however good your idea was."
            ),
            helps=(
                "Before you walk out of a plan, write down what would make "
                "you stay."
            ),
        ),
        "Pisces": Meaning(
            means=(
                "Action here moves like a river, sometimes rushing and "
                "sometimes still. You tend to sense what people want before "
                "they ask, work well far from your home town and make brave "
                "efforts for someone in need. Praise lifts you and a cold "
                "remark from a relative can drain you, so some battles are "
                "left halfway."
            ),
            helps=(
                "Break a large effort into small dated steps, so that a low "
                "mood stops only one of them."
            ),
        ),
    },
    "Mercury": {
        "Aries": Meaning(
            means=(
                "Thoughts leave your mouth almost as soon as they are born. "
                "You may write briskly, doubt what everyone else accepts and "
                "enjoy an argument as a kind of sport. Firm on Monday and "
                "changed by Thursday, your opinions can confuse people. Quick "
                "deals sometimes cost money that took long to earn."
            ),
            helps=(
                "Let a purchase or a contract wait until you have read it "
                "twice."
            ),
        ),
        "Taurus": Meaning(
            means=(
                "You think at walking pace and remember what you learn. Your "
                "speech tends to be soft, sensible and pleasant to hear, "
                "which helps in teaching, selling, singing or handling money "
                "with care. New methods may get a slow welcome, and once a "
                "view has settled, even good evidence has to knock for a "
                "while."
            ),
            helps=(
                "Try the new tool on a small task first, while the old one "
                "stays within reach."
            ),
        ),
        "Gemini": Meaning(
            means=(
                "Mercury is in its own sign, so words, numbers and jokes come "
                "quickly. You may explain the same thing to a beginner and to "
                "an expert, write with ease and argue either side of a "
                "debate. Facts can get stretched for a good story, and peace "
                "is sometimes traded for one more clever point."
            ),
            helps=(
                "Finish one article or chapter fully before you open the "
                "next."
            ),
        ),
        "Cancer": Meaning(
            means=(
                "Memory and feeling do much of your thinking. Who said what "
                "at a gathering years ago, how an old family story goes, "
                "which line of a song made people cry, all this tends to stay "
                "with you. Talk with relatives can turn touchy, because a "
                "remark made in passing is easily heard as a judgement."
            ),
            helps=(
                "When a comment stings, ask what was meant before you answer "
                "it."
            ),
        ),
        "Leo": Meaning(
            means=(
                "You speak as if there were a stage, and people often listen. "
                "Big ideas, headlines and confident summaries suit you, and "
                "you can be warmer to strangers than to your own circle. "
                "Small facts may slip your memory, and it is hard to admit a "
                "gap in your knowledge when everyone is looking."
            ),
            helps=(
                "Keep names, figures and promises in one notebook and glance "
                "at it before you speak."
            ),
        ),
        "Virgo": Meaning(
            means=(
                "Mercury is both exalted and at home here, its strongest "
                "seat. You may sort confusion into clear steps, catch the "
                "error that everyone missed and write or calculate with "
                "patient skill. Being right so often has a price, since a "
                "correction offered as help can land as criticism. The person "
                "you correct most is usually yourself."
            ),
            helps=(
                "Mention what already works before you mention what needs "
                "changing."
            ),
        ),
        "Libra": Meaning(
            means=(
                "You can say no so kindly that nobody minds. Contracts, "
                "teaching, hosting or trade may go well for this reason, and "
                "people tend to leave a talk with you feeling heard. "
                "Sometimes each of them also leaves believing that you are on "
                "their side. Pleasant company can loosen your purse as easily "
                "as your tongue."
            ),
            helps=(
                "End a discussion by saying plainly what you yourself think."
            ),
        ),
        "Scorpio": Meaning(
            means=(
                "Your questions go under the surface. You notice a hesitation "
                "in a voice, keep a secret for years and often enjoy puzzles, "
                "research or searching accounts for what is missing. "
                "Suspicion can run ahead of proof, and a well-aimed remark "
                "might hurt more than you meant."
            ),
            helps=(
                "Look for an innocent explanation too, and give it a fair "
                "hearing."
            ),
        ),
        "Sagittarius": Meaning(
            means=(
                "You ask what a thing means before you ask how it works. "
                "Teaching, law, advising or writing with a wide view may suit "
                "you, and a group often listens when you speak. Small print "
                "can escape you. So can the difference between a theory that "
                "sounds noble and one that has been checked."
            ),
            helps=(
                "Read the final draft once just for numbers, names and dates."
            ),
        ),
        "Capricorn": Meaning(
            means=(
                "Your thinking is careful and dry, and it likes a plan it can "
                "stand on. You may speak little, choose practical subjects "
                "and do exact work for a project that carries someone else's "
                "name. By the time you feel sure enough to talk, the meeting "
                "has often moved on. What you finally say tends to be sound."
            ),
            helps=(
                "Prepare a point in advance and say it early, while the room "
                "is still fresh."
            ),
        ),
        "Aquarius": Meaning(
            means=(
                "Ideas attract you more when they are unusual or useful to "
                "many. Friends with a stubborn device or a strange problem "
                "often find you, and you may help for nothing and stay modest "
                "about it. Explaining the method in simple words can be the "
                "harder half. Once the puzzle is solved, the project itself "
                "sometimes loses its pull."
            ),
            helps=(
                "Explain your idea to someone outside the field and keep the "
                "words that worked."
            ),
        ),
        "Pisces": Meaning(
            means=(
                "Facts and figures may need extra care, since Mercury is "
                "debilitated in this watery sign. You tend to think in "
                "pictures, read a person's mood sooner than a page and show "
                "fine skill in stitching, design or other handwork. Dates and "
                "receipts can drift away, while the heart of a matter rarely "
                "does."
            ),
            helps=(
                "Put every appointment and bill in one fixed place the moment "
                "it appears."
            ),
        ),
    },
    "Jupiter": {
        "Aries": Meaning(
            means=(
                "Your faith likes to act. Instead of talking about courage, "
                "you may put a hesitant friend's name on the list and go "
                "along on the first day. You tend to give freely, spend as "
                "boldly as you earn and take the lead when a group has lost "
                "its direction. Being so sure can make your advice sound like "
                "an order."
            ),
            helps=(
                "Offer guidance as a question first, and let the other person "
                "choose the pace."
            ),
        ),
        "Taurus": Meaning(
            means=(
                "Wisdom here has its feet on the ground. Friends may come to "
                "you for sensible advice about money, food or land, and they "
                "are usually fed while they ask. Good things tend to gather "
                "around you, and so does the habit of taking a little more, "
                "whether on the plate or in the cupboard."
            ),
            helps=(
                "Clear a shelf now and then, and pass useful things on to "
                "someone who wants them."
            ),
        ),
        "Gemini": Meaning(
            means=(
                "Learning and talking feed each other in you. Books and "
                "courses pile up, a friendly phrase is ready for a hard "
                "moment, and elders and juniors often get the same courtesy. "
                "Knowing a little about everything can stand in the way of a "
                "firm belief, and you might quote others when people want "
                "your own view."
            ),
            helps=(
                "After each book or course, write three lines on what you now "
                "think."
            ),
        ),
        "Cancer": Meaning(
            means=(
                "Jupiter is exalted in Karka (Cancer), where knowledge and "
                "kindness meet. When life gets confusing, friends tend to "
                "phone you first, because you listen for the worry behind the "
                "question. Truthful words often sound gentle when you say "
                "them. So much goodwill can attract more requests than a week "
                "has space for, and saying no may feel unkind."
            ),
            helps=(
                "Keep one evening a week closed to requests, however good the "
                "reason sounds."
            ),
        ),
        "Leo": Meaning(
            means=(
                "You teach and encourage on a grand scale. You may push a shy "
                "junior onto the stage and then clap the loudest, and people "
                "often turn to you when a task needs both courage and good "
                "sense. Friendship is given fully. A break with someone is "
                "remembered just as fully, so pride might keep a useful door "
                "shut."
            ),
            helps=(
                "Send the opening message yourself when a friendship has gone "
                "quiet."
            ),
        ),
        "Virgo": Meaning(
            means=(
                "Big questions turn into useful steps in your hands. You may "
                "help people with a clear method instead of a speech, and "
                "patient study tends to pay off bit by bit. Faith comes "
                "slowly, since every idea has to pass an inspection first. A "
                "good opening can close while you are looking at its last "
                "detail."
            ),
            helps=(
                "Choose the few facts you truly need, and decide when you "
                "have them."
            ),
        ),
        "Libra": Meaning(
            means=(
                "Friends and partners in trade may bring you their disputes, "
                "because you weigh both sides and stay pleasant. You often "
                "have a generous taste in drama, clothes or design, and "
                "dealings with distant places can go well. The temptation is "
                "to keep everyone content. An honest opinion sometimes "
                "becomes so soft that nobody can use it."
            ),
            helps=(
                "Give the kind part and the honest part of your advice in one "
                "talk."
            ),
        ),
        "Scorpio": Meaning(
            means=(
                "You want to see what lies beneath a belief before you accept "
                "it. Old texts, psychology or research may hold you for "
                "hours, and hard phases often make you a stronger guide for "
                "others. A fierce tone can creep in when people skim the "
                "surface, and knowledge is sometimes guarded as if it were a "
                "secret."
            ),
            helps=(
                "Teach something you learned the hard way to someone just "
                "starting out."
            ),
        ),
        "Sagittarius": Meaning(
            means=(
                "The teacher in you is easy to see, for Jupiter rules this "
                "sign. You tend to help without counting, love study and "
                "distant places, and hold to your principles even when it "
                "costs you something. Quiet hours with a book matter as much "
                "as company. Strong belief can make other people's paths look "
                "like detours."
            ),
            helps=(
                "A good book that argues against your view can sharpen it "
                "more than ten that agree."
            ),
        ),
        "Capricorn": Meaning(
            means=(
                "Jupiter is debilitated here, which tends to make hope more "
                "cautious. You trust effort before luck, expect little and "
                "may learn most while working under others or far from home. "
                "Optimism has to be earned through experience, and that is "
                "also its worth, because your advice is usually realistic and "
                "tested on yourself."
            ),
            helps=(
                "Look back once a month at what went better than you had "
                "expected."
            ),
        ),
        "Aquarius": Meaning(
            means=(
                "Your idea of wisdom leaves nobody out. You may find teachers "
                "in places that others overlook, care about fair rules and "
                "become someone a community turns to. Helping a whole crowd "
                "can be easier for you than sitting with a single worried "
                "friend. A careless public remark sometimes costs you part of "
                "the goodwill you have earned."
            ),
            helps=(
                "Offer someone an afternoon of your time instead of your "
                "opinion."
            ),
        ),
        "Pisces": Meaning(
            means=(
                "This is Jupiter's own water sign, calm on the surface and "
                "wide below. Old teachings may open up to you with ease, and "
                "in confusing times you often guide people by listening "
                "longer than they expect. Practical limits can blur when "
                "trust comes so naturally. A quiet pride in being the wise "
                "one might keep you from asking for help."
            ),
            helps=(
                "Let someone else advise you now and then, and try it before "
                "you judge it."
            ),
        ),
    },
    "Venus": {
        "Aries": Meaning(
            means=(
                "Love and taste move quickly here. You may show interest "
                "openly, enjoy the early spark, buy the bright thing on sight "
                "and bring nerve to a team that lacks a leader. What is won "
                "in a hurry can lose its shine in a hurry, and impatience in "
                "a quarrel might say more than the heart means."
            ),
            helps=(
                "Wait a few days before a costly purchase or a big romantic "
                "gesture."
            ),
        ),
        "Taurus": Meaning(
            means=(
                "Pleasure is simple and solid here, in a sign that belongs to "
                "Venus. Soft cloth, good food, plants and music please you, "
                "and you tend to earn such comforts through your own ability "
                "and take your people along. Letting go is often the "
                "difficult part, be it a possession or a fixed idea of how "
                "the kitchen is arranged."
            ),
            helps=(
                "Lend out a favourite book or dish, and see how little is "
                "lost by it."
            ),
        ),
        "Gemini": Meaning(
            means=(
                "Your charm travels through words. A message from you may be "
                "saved for years, and music, media or design can bring "
                "income. New friends tend to arrive without pushing out the "
                "old ones. Someone who cannot hold a conversation often bores "
                "you, yet your own lightest joke sometimes hides a feeling "
                "that deserves a plain sentence."
            ),
            helps=(
                "Once in a while, write a letter in which nothing is a joke."
            ),
        ),
        "Cancer": Meaning(
            means=(
                "You love by looking after people. A favourite dish, a "
                "remembered song or a warm bed for a guest may say more than "
                "a speech from you, and your gentle sense of what is right "
                "wins goodwill. Shyness and pride can sit side by side, so "
                "you might wait for others to guess your wish and feel let "
                "down."
            ),
            helps=(
                "Ask directly for a small kindness, and enjoy it without "
                "testing it."
            ),
        ),
        "Leo": Meaning(
            means=(
                "You like to love in style. A celebration may be planned "
                "weeks ahead, the gift is generous, and the person you care "
                "for often feels like the guest of honour. Your own turn "
                "matters too. An evening when nobody notices you can leave "
                "you oddly empty, because admiration is easy to mistake for "
                "affection."
            ),
            helps=(
                "Notice who stays to help after the party, and thank them in "
                "private."
            ),
        ),
        "Virgo": Meaning(
            means=(
                "Ease in love and enjoyment may take some practice, as Venus "
                "is debilitated here. Affection tends to come out as help, "
                "such as a mended bag or a cupboard put right. You find "
                "beauty in clean, careful work and can earn from more than "
                "one skill. When someone praises you, you might reply with a "
                "list of flaws."
            ),
            helps=(
                "Answer a compliment with a plain thank you, and let it "
                "stand."
            ),
        ),
        "Libra": Meaning(
            means=(
                "Here Venus sits in its own airy sign and values grace "
                "between people. You dress well, host well, work diligently "
                "for the life you like and may bring quarrelling friends back "
                "to the same table. Harmony can become a rule that nobody "
                "voted for, and your displeasure often stays politely "
                "unspoken until it is large."
            ),
            helps=(
                "Practise a mild no on small matters, where little depends on "
                "it."
            ),
        ),
        "Scorpio": Meaning(
            means=(
                "Half measures in love rarely interest you. You tend to be "
                "intensely loyal, you notice a change of tone at once, and "
                "music or art with a dark, strong flavour may hold you. When "
                "pride or jealousy joins in, a simple question can turn into "
                "a cross-examination. Owing nobody anything feels safe, "
                "though it sometimes keeps kindness out."
            ),
            helps=(
                "Say which reassurance you would like, instead of looking for "
                "clues."
            ),
        ),
        "Sagittarius": Meaning(
            means=(
                "You like beauty with space to breathe. People may warm to "
                "your honest affection, your festive clothes and your habit "
                "of inviting one more guest, and common values matter to you "
                "more than perfect looks. Grand promises come easily too, so "
                "a partner or friend might wonder which of your lovely plans "
                "are serious."
            ),
            helps=(
                "Put a date on the last lovely plan, then dream up the next."
            ),
        ),
        "Capricorn": Meaning(
            means=(
                "You warm up slowly, and then you tend to stay. Mature, "
                "reliable people often attract you, and a single well-made "
                "thing pleases you more than ten pretty ones. Love is shown "
                "through duty, like an errand done without being asked. "
                "Feelings can be budgeted as strictly as money, until a "
                "sudden splurge or a lonely evening shows what was missing."
            ),
            helps=(
                "Keep a small sum and a free hour each week for pure "
                "enjoyment."
            ),
        ),
        "Aquarius": Meaning(
            means=(
                "Many of your bonds begin as friendship, and the best ones "
                "may stay partly that. You are often widely liked, feel at "
                "ease with people whom others find odd and care more for good "
                "talk than for ornaments. When someone comes close quickly, "
                "you can grow restless and step back, which is easily read as "
                "a change of heart."
            ),
            helps=(
                "Tell people when you want space, and also when you plan to "
                "be back."
            ),
        ),
        "Pisces": Meaning(
            means=(
                "Venus is exalted here and gives without keeping count. You "
                "may be courteous to everyone, keep your word to the people "
                "you love, and find real nourishment in music, film or "
                "poetry. Kind eyes can polish a person into something finer "
                "than they are, so disappointment sometimes follows a very "
                "beautiful beginning."
            ),
            helps=(
                "Give a new friendship some ordinary days before you decide "
                "who the person is."
            ),
        ),
    },
    "Saturn": {
        "Aries": Meaning(
            means=(
                "Saturn is debilitated here, as its slow pace meets a sign "
                "that wants everything now. You may rush, get blocked, feel "
                "irritated and have to repeat a step that patience would have "
                "saved. Over the years this can teach an independent "
                "discipline, the sort that needs no supervisor and starts "
                "again without drama."
            ),
            helps=(
                "Begin with the dullest step, while your drive is still "
                "fresh."
            ),
        ),
        "Taurus": Meaning(
            means=(
                "You tend to build security brick by brick. Every rupee may "
                "be looked at twice, income often comes from several small "
                "sources, and older people take a liking to you. The fear of "
                "not having enough can stay long after the need has gone. In "
                "a group you sometimes keep your wish to yourself until "
                "others have decided."
            ),
            helps=(
                "Choose a savings goal with a clear end point, and celebrate "
                "when you reach it."
            ),
        ),
        "Gemini": Meaning(
            means=(
                "You like your facts in order, even when life delivers them "
                "loose. Steady practice can make you good at languages, "
                "forms, codes or procedures, and people often rely on your "
                "sober summary. Speaking freely may feel risky. You might "
                "rehearse a phone call, or turn back to your work when a chat "
                "becomes personal."
            ),
            helps=(
                "Talk a little each day with someone who does not grade your "
                "words."
            ),
        ),
        "Cancer": Meaning(
            means=(
                "Tenderness comes wrapped in duty here. You may have learned "
                "early to manage your feelings, speak softly and be useful, "
                "and the old texts describe more ease and respect from the "
                "middle years. Closeness can feel like one more "
                "responsibility, and family disagreements are sometimes "
                "handled with distance when warmth would do more."
            ),
            helps=(
                "Spend an afternoon with people you like on something that "
                "has no use at all."
            ),
        ),
        "Leo": Meaning(
            means=(
                "Respect tends to come slowly here, one finished task after "
                "another. You may know long hours of study, writing or heavy "
                "duty, and also the feeling of watching someone louder take "
                "the credit. Bosses can be a sore subject, since you see "
                "their weak points clearly. Put in charge yourself, you might "
                "turn out stricter than you meant to be."
            ),
            helps=(
                "Note your own results, so that your worth does not hang on "
                "one person's praise."
            ),
        ),
        "Virgo": Meaning(
            means=(
                "Little escapes your slow, careful eye. You tend to check "
                "twice, follow the method, help others without making a show "
                "and feel uneasy when a task is called done too early. The "
                "circle of friends is often small, and so much caution can "
                "turn into delay, as the plan gets cleaner while the work "
                "waits."
            ),
            helps=(
                "Start with a rough version on purpose and improve it "
                "afterwards."
            ),
        ),
        "Libra": Meaning(
            means=(
                "Saturn is exalted here, where patience serves fairness. When "
                "others shout, you may be the calm voice that both sides "
                "accept, and you tend to keep an agreement long after the "
                "excitement is over. Seniority often grows step by step out "
                "of this trust. The cost can be a formal manner that keeps "
                "even friends at arm's length."
            ),
            helps=(
                "Tell a friend about a mistake of your own, and leave the "
                "judge's chair empty."
            ),
        ),
        "Scorpio": Meaning(
            means=(
                "You often stay with a hard task when others have left, and "
                "you say little about what it cost. Money, plans and private "
                "matters are closely guarded. A grievance can be guarded in "
                "the same way until it turns bitter. Accepting help may feel "
                "like handing over a key, so only a few people ever hold one."
            ),
            helps=(
                "Put the grievance on paper, then decide which part still "
                "needs action."
            ),
        ),
        "Sagittarius": Meaning(
            means=(
                "Principles are lived here more than preached. You tend to "
                "speak little, teach by example, stay faithful to an "
                "institution and gain a good name that grows with the years. "
                "Belief has to pass the test of practice, and this can make "
                "you slow to trust joy, new ideas or a teacher who laughs a "
                "lot."
            ),
            helps=(
                "Try an unfamiliar view for a week before you weigh it."
            ),
        ),
        "Capricorn": Meaning(
            means=(
                "In Makara (Capricorn) Saturn is at home, and long work feels "
                "natural. Plans may reach years ahead, seniors and juniors "
                "get equal politeness, and you can end up running things "
                "because you stayed and knew how they worked. Rest often "
                "looks like laziness to you. Softer talents tend to wait "
                "behind the next duty."
            ),
            helps=(
                "Write leisure into the timetable, since a written plan is "
                "one you tend to respect."
            ),
        ),
        "Aquarius": Meaning(
            means=(
                "Saturn rules this sign and thinks in systems here. You may "
                "work for large groups, keep a rule even when nobody checks, "
                "and take on undertakings that need stamina more than "
                "applause. Small talk can tire you and your plain speech "
                "sometimes lands hard, so people tend to respect you long "
                "before they feel close to you."
            ),
            helps=(
                "Ask a colleague or neighbour how the weekend went, and stay "
                "for the answer."
            ),
        ),
        "Pisces": Meaning(
            means=(
                "When plans dissolve, you often stay calm and ask who needs "
                "help first. Modest, patient skill in art, policy or support "
                "work can bring you more authority in the later part of life. "
                "You may carry duties that nobody gave you, simply because "
                "they were lying there. Putting them down tends to bring "
                "guilt before it brings relief."
            ),
            helps=(
                "List the duties you accepted and those that just arrived, "
                "and hand back one of the second kind."
            ),
        ),
    },
    "Rahu": {
        "Aries": Meaning(
            means=(
                "You may want to be the first in your circle to try a thing, "
                "whether it is a new trade, a new city or a new version of "
                "yourself. Rahu adds hunger to the wish to go ahead alone. "
                "Starting can become more exciting than arriving. Lessons "
                "skipped in a hurry are sometimes learned the long way, on "
                "the road."
            ),
            helps=(
                "Learn the basics from someone who has done it before you "
                "announce the launch."
            ),
        ),
        "Taurus": Meaning(
            means=(
                "Comfort and beautiful things seem to shine brighter for you "
                "than for most. You may find an unusual way to earn, try food "
                "nobody at home can name or follow fashion from another "
                "country. Part of the pleasure is showing that you have "
                "arrived. Enough can be hard to define, and last month's "
                "dream often feels ordinary already."
            ),
            helps=(
                "Put the wish on a dated list, and buy it only if it still "
                "appeals a month later."
            ),
        ),
        "Gemini": Meaning(
            means=(
                "One screen is rarely enough for your curiosity. You pick up "
                "trends, languages and apps early, talk your way into "
                "interesting places and often connect people who would not "
                "have met. Rumour and fact can blend when news moves so "
                "quickly, and a mind full of openings may find it hard to "
                "finish a page."
            ),
            helps=(
                "Look for a second source when a piece of news is very "
                "surprising."
            ),
        ),
        "Cancer": Meaning(
            means=(
                "The longing for home takes unusual roads here. You may feel "
                "like a guest in familiar places, settle far from where you "
                "grew up, or find a family feeling among people of very "
                "different backgrounds. Nostalgia can paint the past warmer "
                "than it was, and the wish to be needed might tie you to "
                "other people's dramas."
            ),
            helps=(
                "A fixed weekly habit, such as a long Sunday breakfast, can "
                "make any place feel like yours."
            ),
        ),
        "Leo": Meaning(
            means=(
                "Being seen matters to you, perhaps more than you admit. You "
                "may have a feel for cameras and audiences, and the nerve to "
                "claim a role before anyone offers it. Attention can work "
                "like salty water, though, and each round leaves you "
                "thirstier. The work that earned it sometimes gets only the "
                "time that remains."
            ),
            helps=(
                "Make something each month that you show to no one for at "
                "least a week."
            ),
        ),
        "Virgo": Meaning(
            means=(
                "Improving things can become a passion for you. A better app, "
                "a cleaner method or a page of data may keep you up late, and "
                "you sometimes untangle what has defeated a whole team. "
                "Perfection tends to move away as you come closer. The hunt "
                "for a mistake can go on long after everything works."
            ),
            helps=(
                "Give each improvement a closing time and leave the rest for "
                "a later version."
            ),
        ),
        "Libra": Meaning(
            means=(
                "Relationships are where your curiosity goes exploring. "
                "People from other cultures often fascinate you, you "
                "negotiate with surprising skill and know how to present "
                "yourself to almost anyone. The picture of a perfect match "
                "can outshine the real person, and you might agree to a deal "
                "because of how it looks."
            ),
            helps=(
                "Imagine the offer or the person on an ordinary Tuesday, then "
                "look again."
            ),
        ),
        "Scorpio": Meaning(
            means=(
                "Few words attract you like the word secret. You may enjoy "
                "detective work, study how power really moves in a group and "
                "stay composed when the truth comes out. A single clue can "
                "keep you awake far too late. Trust also moves in jumps, "
                "given in an evening and sometimes taken back in a minute."
            ),
            helps=(
                "Set an end time for the search and tell someone what you "
                "have found so far."
            ),
        ),
        "Sagittarius": Meaning(
            means=(
                "Far horizons and big beliefs excite you. You may travel for "
                "learning, question the ideas you grew up with and gather "
                "wisdom from teachers who would refuse to sit at one table. A "
                "new truth is sometimes taken up with great zeal, and you "
                "might speak as an expert on a subject you met last month."
            ),
            helps=(
                "Stay with one teacher or book long enough to meet its boring "
                "chapters."
            ),
        ),
        "Capricorn": Meaning(
            means=(
                "Ambition gets an extra engine here. You may aim for a "
                "position nobody expected of you, and your outsider's eye "
                "often spots a shorter staircase to the top. Each skipped "
                "step can cost some of the trust that a slow climb builds. A "
                "title also tends to look more solid from below than from "
                "inside."
            ),
            helps=(
                "Check that each step up also teaches you a skill you can "
                "take with you."
            ),
        ),
        "Aquarius": Meaning(
            means=(
                "The future feels more familiar to you than the past. You may "
                "spot a social change while it is still a whisper, and you "
                "often find your people through technology, networks or some "
                "unusual group. A long list of contacts can still leave an "
                "empty evening. Now and then you keep playing the rebel with "
                "nothing left to oppose."
            ),
            helps=(
                "Meet a friend face to face each week, over something as "
                "ordinary as tea."
            ),
        ),
        "Pisces": Meaning(
            means=(
                "Your imagination has few fences. Films, music or spiritual "
                "questions can absorb you for hours, and a foreign place may "
                "feel oddly like home. A strong wish sometimes dresses up as "
                "intuition, which makes the two hard to tell apart. Meanwhile "
                "an official email waits for its answer, because the story in "
                "your head tends to be better."
            ),
            helps=(
                "Do the practical chore in the morning, while the day is "
                "still clear."
            ),
        ),
    },
    "Ketu": {
        "Aries": Meaning(
            means=(
                "Courage seems to come to you ready-made. You may act alone, "
                "decide in a flash and feel oddly little need to celebrate "
                "afterwards. Because you seldom speak of your own wishes, "
                "people can only guess at them. When they guess wrong, a "
                "burst of temper sometimes surprises even you."
            ),
            helps=(
                "Tell others your reason before you act, even if it takes "
                "only a moment."
            ),
        ),
        "Taurus": Meaning(
            means=(
                "Possessions sit lightly with you. A natural feel for voice, "
                "food or money is often there, yet interest may fade just "
                "when comfort is reached, and you live well with few things. "
                "Savings and papers can be treated too casually, and others "
                "sometimes mistake your indifference for criticism of their "
                "taste."
            ),
            helps=(
                "Set a fixed day in the month aside for bills, savings and "
                "papers."
            ),
        ),
        "Gemini": Meaning(
            means=(
                "Words come easily, and you may trust them less than most "
                "people do. You tend to notice the gap between what is said "
                "and what is meant, prefer one exact sentence to a long chat "
                "and drop gossip without regret. Friends can read distance "
                "into a message that has stayed unanswered for days."
            ),
            helps=(
                "Send a short reply now and a proper one at the weekend."
            ),
        ),
        "Cancer": Meaning(
            means=(
                "Belonging is felt quietly here, somewhat from the doorway. "
                "You may sense a family mood without a word being said and "
                "keep old memories to yourself, though no single house feels "
                "fully yours. Giving care is often easier than receiving it. "
                "Just when others want to look after you, you might slip out "
                "of the room."
            ),
            helps=(
                "Let someone cook for you or carry your bag without rushing "
                "to repay it."
            ),
        ),
        "Leo": Meaning(
            means=(
                "Applause leaves you rather cool. You may have real talent on "
                "a stage or at the head of a group, yet step aside as soon as "
                "the lights come on. People tend to like this freedom from "
                "vanity. Good work can remain unseen because of it, and "
                "honest praise is sometimes brushed away like dust."
            ),
            helps=(
                "Sign your name under what you make, even when you would "
                "prefer to slip away."
            ),
        ),
        "Virgo": Meaning(
            means=(
                "Your hands seem to know how to fix things before you have "
                "read the manual. The root of a problem is often found with "
                "little effort, while forms, schedules and daily upkeep soon "
                "bore you. Order comes in bursts, and a spotless desk can be "
                "followed by weeks of cheerful chaos."
            ),
            helps=(
                "Tie a short tidy-up to something you already do every day."
            ),
        ),
        "Libra": Meaning(
            means=(
                "You often see through politeness within minutes. This can "
                "make you a fair judge in a dispute, since neither side "
                "charms you. Long compromise may tire you, and in company "
                "your thoughts sometimes wander off while you are still "
                "nodding. You tend to be content alone, so closeness becomes "
                "something you choose freely."
            ),
            helps=(
                "Stay with the other person's topic a little longer than "
                "feels natural."
            ),
        ),
        "Scorpio": Meaning(
            means=(
                "In a crisis you may be the calmest person in the room. "
                "Hidden tensions are sensed early, research holds your full "
                "attention, and an old attachment can be ended in one clean "
                "cut. To the other person that cut may feel cold. Friends "
                "sometimes wonder if they matter, because you tend to mention "
                "trouble only when it is over."
            ),
            helps=(
                "Explain an ending in kind words, even when the matter is "
                "closed for you."
            ),
        ),
        "Sagittarius": Meaning(
            means=(
                "Belief is an inner matter for you, and labels interest you "
                "little. A ready sense of right and wrong may have been there "
                "early, and a teacher who repeats what you already feel soon "
                "loses you. Doubt and faith can swap places overnight. Advice "
                "is sometimes dismissed before its useful part is heard."
            ),
            helps=(
                "Keep the useful line from a piece of advice, even when the "
                "rest does not fit."
            ),
        ),
        "Capricorn": Meaning(
            means=(
                "Status means less to you than to the people who chase it. "
                "You may know by instinct how an organisation works, carry "
                "responsibility calmly and leave a title behind without "
                "looking back. Near the summit, effort can fade for lack of a "
                "reason. Work that is plainly useful to someone tends to "
                "bring it back."
            ),
            helps=(
                "Write down whom your work is useful to, and read it when the "
                "goal feels empty."
            ),
        ),
        "Aquarius": Meaning(
            means=(
                "Crowds and causes make you thoughtful more than "
                "enthusiastic. You may understand what makes a group tick, "
                "help it with one sharp idea and go home early without "
                "explaining why. Being different needs no show in your case, "
                "though old contacts can fall away simply because nobody "
                "picked up the phone."
            ),
            helps=(
                "Keep a short list of people worth calling, and ring one of "
                "them each Sunday."
            ),
        ),
        "Pisces": Meaning(
            means=(
                "Silence is good company for you, and very little may be "
                "needed to make you content. You often sense a thing before "
                "anyone explains it, and an hour alone can restore what a "
                "busy day took. Ordinary tasks sometimes seem far away, as if "
                "seen through mist. People around you may have to ask a "
                "question twice."
            ),
            helps=(
                "Begin the day with something you can touch, such as watering "
                "plants or making tea."
            ),
        ),
    },
}
