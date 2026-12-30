"""Planets that pass through a house in the sky, for the dated lines.

FROM_MOON: Jupiter, Saturn, Rahu and Ketu in the houses counted from the birth
Moon, with the Moon's own sign as 1. The order of helpful and less helpful
places follows Phaladeepika 26.2 and 26.18-24, and Brihat Samhita 104.25-45
for pictures and details. Helpful are:

Jupiter          2, 5, 7, 9, 11
Saturn           3, 6, 11
Rahu and Ketu    3, 6, 10, 11 (26.2 reads them like the Sun)

FROM_LAGNA: the same planets in the houses counted from the lagna. PASSING: the
Sun, Mercury, Venus and Mars in those houses. Both join the nature of the
planet with the area of life of the house. This is common practice today. The
old texts count transits from the Moon.
"""

from . import Meaning

FROM_MOON = {
    "Jupiter": {
        1: Meaning(
            means=(
                "Plans grow quickly now, and so can the costs that come with "
                "them. You may think about a new place, role or direction "
                "before the old one is wound up. Old texts link this place "
                "with spending and quick words, and a night's sleep before a "
                "big yes tends to help."
            ),
            helps=(
                "Write down what a new plan costs in hours as well as in "
                "rupees before you agree."
            ),
        ),
        2: Meaning(
            means=(
                "This is one of the kinder places for Jupiter. Income and "
                "savings may find a better rhythm, the mood at the family "
                "table tends to soften, and people often give more weight to "
                "what you say."
            ),
            helps=(
                "A fixed day each month for looking at your savings makes "
                "good use of this time."
            ),
        ),
        3: Meaning(
            means=(
                "More effort may be needed for the same result. A role can "
                "shift, a message may wait for its answer, and good friends "
                "are often busy elsewhere. What you practise patiently in "
                "these months tends to become a skill of your own."
            ),
            helps=(
                "One polite reminder a week usually works better than five "
                "worried messages in a day."
            ),
        ),
        4: Meaning(
            means=(
                "Home may ask for more than it gives for a while. Relatives "
                "can bring their worries to you, or a house matter drags on, "
                "and even a holiday might not feel quite restful. Your part "
                "is often to listen without carrying everything."
            ),
            helps=(
                "Keep one corner and one hour at home that belong only to "
                "you."
            ),
        ),
        5: Meaning(
            means=(
                "Ideas tend to come easily and find a friendly audience. "
                "Study, creative work and romance often gain from this "
                "passage. Somebody in a senior position may take an interest "
                "in you. The people you meet now often raise your standards."
            ),
            helps=(
                "Show an unfinished idea to one wise person while it is still "
                "easy to change."
            ),
        ),
        6: Meaning(
            means=(
                "Daily duties may feel heavier, and treats that usually cheer "
                "you can seem a little flat. Rivals or difficult relatives "
                "tend to test your manners. The useful side is order: pending "
                "tasks, dues and loose agreements can be cleared one by one."
            ),
            helps=(
                "Answer a provoking message the next morning, when the facts "
                "are easier to see."
            ),
        ),
        7: Meaning(
            means=(
                "Other people often bring the good news now. Partnership, "
                "agreements and shared plans tend to move with more goodwill, "
                "and a trip for a happy purpose may come up. Your words are "
                "likely to sound warmer than usual."
            ),
            helps=(
                "Tell the people who matter to you what you hope to build "
                "together."
            ),
        ),
        8: Meaning(
            means=(
                "Progress can go underground for a time. Trips may take more "
                "energy, a bill may need a second look, and results often "
                "arrive later than planned. It tends to be a better season "
                "for research, repairs and honest sums than for big promises."
            ),
            helps=(
                "Leave some extra days and some extra money in every plan."
            ),
        ),
        9: Meaning(
            means=(
                "Of all the places Jupiter visits, this one may be the most "
                "welcome. Teachers, higher study, travel and sound advice "
                "tend to come closer, and work you began earlier may reach a "
                "good finish. Doors often open through somebody who trusts "
                "you."
            ),
            helps=(
                "Choose one subject you respect and study it with a real "
                "teacher."
            ),
        ),
        10: Meaning(
            means=(
                "Your position may come under review, sometimes simply "
                "because the work around you is being rearranged. Praise can "
                "be slow, and a title might matter less than solid results. "
                "Modest, careful steps tend to protect what you have built."
            ),
            helps=(
                "Keep a short record of finished work, so that your results "
                "can speak for you."
            ),
        ),
        11: Meaning(
            means=(
                "Efforts of earlier years may start to pay here. Gains, "
                "helpful friends and recognition are the classical themes, "
                "and a new position or a wider circle often belongs to them. "
                "With so many invitations, the risk is only to spread "
                "yourself thin."
            ),
            helps=(
                "Pick the two hopes that matter most and tell your friends "
                "about them."
            ),
        ),
        12: Meaning(
            means=(
                "Money and attention may flow outward, for travel, for others "
                "or for things that looked cheaper at first. You can feel "
                "tempted off your chosen road by a pleasant detour. Quiet "
                "study, rest and kind acts without an audience tend to suit "
                "these months."
            ),
            helps=(
                "A simple list of what may be spent, and on what, keeps "
                "generosity cheerful."
            ),
        ),
    },
    "Saturn": {
        1: Meaning(
            means=(
                "Life may slow down and turn more serious, and you tend to "
                "feel it in person. Familiar company can seem further away, "
                "and simple things may take two attempts. This stretch often "
                "shows which duties are really yours, and it rewards a plain, "
                "regular day."
            ),
            helps=(
                "Set fixed times for waking, working and resting, and let "
                "them carry you."
            ),
        ),
        2: Meaning(
            means=(
                "Money matters ask for a steady hand in this period. Family "
                "talk can also be drier than you wish. Order in papers, "
                "spending and promises tends to pay off well beyond this "
                "time."
            ),
            helps=(
                "Note every expense for one month before you decide what to "
                "change."
            ),
        ),
        3: Meaning(
            means=(
                "Patience may finally begin to show results. Courage grows "
                "from practice, helpers often turn up, and a better role or "
                "steadier income may follow long effort. People who once "
                "blocked your way tend to have less hold on you."
            ),
            helps=(
                "Put the hardest phone call or task of the day first."
            ),
        ),
        4: Meaning(
            means=(
                "Comfort can be harder to find under your own roof. A repair "
                "or a move may take up your evenings, and good friends might "
                "live too far away to drop in. Matters of house and papers "
                "usually go better when they are handled slowly, with each "
                "step checked."
            ),
            helps=(
                "Repair one small thing at home each week and leave the rest "
                "in peace."
            ),
        ),
        5: Meaning(
            means=(
                "Thinking may feel like walking through sand. Decisions, "
                "exams or creative work often need more drafts, and romance "
                "can turn thoughtful. Quick bets on a clever idea tend to "
                "disappoint now, while steady practice leaves something you "
                "can keep."
            ),
            helps=(
                "Sleep on a decision twice, and explain it aloud to a calm "
                "friend."
            ),
        ),
        6: Meaning(
            means=(
                "This is a strong place for Saturn, and the old texts are "
                "unusually cheerful about it. Discipline tends to beat "
                "rivals, long disputes may lose their heat, and the daily "
                "workload can become something you master rather than fear."
            ),
            helps=(
                "Use this orderly stretch to close old files and pending "
                "disputes."
            ),
        ),
        7: Meaning(
            means=(
                "Dealings with a partner may become more formal. Clients and "
                "the public may ask for written terms. Travel or long hours "
                "can keep you away from home, and unspoken expectations tend "
                "to come to the table. Bonds that rest on clear terms often "
                "come out firmer."
            ),
            helps=(
                "Agree on one unhurried talk a week with the person who "
                "counts most."
            ),
        ),
        8: Meaning(
            means=(
                "Progress tends to be slow and steady, so finishing older "
                "work pays more than a bold new start. Delays and unclear "
                "money matters usually ease once each one is put in writing. "
                "Simple routines tend to carry you well in these months."
            ),
            helps=(
                "Plan only the next step and the one after it."
            ),
        ),
        9: Meaning(
            means=(
                "Support from teachers and seniors may be quieter for a time, "
                "so your own judgement tends to lead. Good projects often "
                "need extra paperwork, and starting it early keeps them "
                "moving. You tend to find out which principles you would hold "
                "without applause."
            ),
            helps=(
                "Read the rules of an application fully before you send it, "
                "then send it early."
            ),
        ),
        10: Meaning(
            means=(
                "Work may hand you a post or a load that looks larger than "
                "its reward. Recognition tends to lag, and shortcuts are "
                "noticed quickly. If you keep your methods clean, the name "
                "you build in this period can outlast the pressure."
            ),
            helps=(
                "Agree in writing on what your job includes and where it "
                "ends."
            ),
        ),
        11: Meaning(
            means=(
                "Here Saturn often settles an old account in your favour. "
                "Income, respect and the loyalty of seasoned friends may "
                "grow, usually in step with the work you have already put in. "
                "Success can make the tongue a little sharp, and old "
                "companions are often the first to feel it."
            ),
            helps=(
                "Thank the people who stood by you when the results were "
                "still far off."
            ),
        ),
        12: Meaning(
            means=(
                "A more sober phase tends to begin here. Some efforts may "
                "take longer to bear fruit, and a little room in the budget "
                "for surprises keeps expenses calm. Letting go of what is "
                "finished often makes the following years lighter."
            ),
            helps=(
                "Finish or cancel one old commitment before you accept a new "
                "one."
            ),
        ),
    },
    "Rahu": {
        1: Meaning(
            means=(
                "Restlessness may sit very close to you. You can want a new "
                "look, a new circle or a new life by Monday, while your moods "
                "are harder to read than usual. Strong wishes tell you "
                "something, though they tend to exaggerate."
            ),
            helps=(
                "Wait until a wish has lasted a full month before you build "
                "on it."
            ),
        ),
        2: Meaning(
            means=(
                "Money may tempt you with speed. Gadgets, subscriptions and "
                "offers with small print can nibble at savings, and a "
                "careless sentence at home tends to travel further than "
                "planned. Plain accounts and plain speech often keep this "
                "passage harmless."
            ),
            helps=(
                "Let a full night go by between seeing an offer and paying "
                "for it."
            ),
        ),
        3: Meaning(
            means=(
                "Boldness tends to pay here. You may find the nerve to "
                "publish, call, pitch or travel where you used to hesitate, "
                "and modern tools often help your voice reach strangers. It "
                "is usually counted among Rahu's happier places."
            ),
            helps=(
                "Send the message you have drafted and redrafted, after one "
                "check of the facts."
            ),
        ),
        4: Meaning(
            means=(
                "Home can lose its usual quiet. An urge to move, rebuild or "
                "get away may run into as many opinions as there are "
                "relatives, and property papers tend to need a second look. "
                "Peace often comes in smaller portions now, such as an "
                "evening without screens."
            ),
            helps=(
                "Ask for every promise about a house or vehicle on paper."
            ),
        ),
        5: Meaning(
            means=(
                "Your imagination may run ahead of the facts. A thrilling "
                "idea, a risky game or a dazzling person can look like a "
                "short road. The old texts ask for care with money here, and "
                "a simple spending limit keeps that easy. Creative "
                "experiments on a small scale tend to be the better outlet."
            ),
            helps=(
                "Give your wildest idea a tiny budget and an honest test."
            ),
        ),
        6: Meaning(
            means=(
                "Competition can bring out your clever side. Rivals may "
                "underestimate you, tangled problems often yield to an "
                "unusual method, and heavy workdays tend to feel like a game "
                "you know. Phaladeepika simply calls this place happy."
            ),
            helps=(
                "Choose the knot that everyone avoids and give it your first "
                "hour."
            ),
        ),
        7: Meaning(
            means=(
                "New people may fascinate you long before you know them. An "
                "offer can sound splendid at the first meeting and smaller at "
                "the third, and an existing bond tends to dislike guessing "
                "games. Time is often the best judge of character."
            ),
            helps=(
                "Meet new contacts several times, in ordinary settings, "
                "before signing anything."
            ),
        ),
        8: Meaning(
            means=(
                "Hidden matters may stir: a forgotten form, a secret, a rule "
                "that nobody mentioned. Worry can make them look bigger in "
                "the evening than they are at breakfast. Careful study and "
                "routine checks tend to bring back your footing."
            ),
            helps=(
                "Keep passwords, policies and tax papers in one tidy place."
            ),
        ),
        9: Meaning(
            means=(
                "Old answers may stop convincing you. A foreign idea, a "
                "persuasive teacher or a far place can pull strongly, while "
                "steady support tends to thin out. Questions are good company "
                "here, as long as the new voice has to answer them too."
            ),
            helps=(
                "Look at who profits from a piece of advice before you follow "
                "it."
            ),
        ),
        10: Meaning(
            means=(
                "Work can open a side door. A new field, technology or an "
                "unusual contact may lift you into view faster than the "
                "normal ladder, and the old text speaks of gain. Attention "
                "tends to grow as well, including for small mistakes."
            ),
            helps=(
                "Learn one new tool properly and let your results introduce "
                "you."
            ),
        ),
        11: Meaning(
            means=(
                "Wide circles tend to work in your favour. Online contacts, "
                "large groups or people from another background may bring "
                "income and ideas, and a bold hope can come within reach. "
                "Appetite often grows along with success, which can make a "
                "good result look small."
            ),
            helps=(
                "Decide beforehand what a good result looks like, and "
                "celebrate when it comes."
            ),
        ),
        12: Meaning(
            means=(
                "Spending tends to drift towards escape, such as trips, late "
                "screens and things bought at midnight, so a short weekly "
                "look at it helps. Distant places can attract you. The same "
                "pull tends to serve you when it is given a frame, such as a "
                "planned journey or a quiet project."
            ),
            helps=(
                "Put the phone in another room an hour before sleep."
            ),
        ),
    },
    "Ketu": {
        1: Meaning(
            means=(
                "You may feel a little absent from your own life, as if "
                "watching it through glass. Old goals can lose their shine "
                "before new ones appear. Less noise and fewer roles tend to "
                "help you notice what still matters."
            ),
            helps=(
                "A daily walk without music or phone often brings you back to "
                "yourself."
            ),
        ),
        2: Meaning(
            means=(
                "Interest in money may fade for a while, and a short monthly "
                "check keeps the small items in view. At home you might speak "
                "so briefly that others fill in the rest. A simpler way of "
                "living tends to feel right, as long as the sums are done."
            ),
            helps=(
                "Put regular payments on a calendar, so that they run without "
                "your mood."
            ),
        ),
        3: Meaning(
            means=(
                "A quiet kind of courage tends to grow. You may need fewer "
                "words, fewer opinions and less permission, and skilled work "
                "with hands or tools often goes well. Tradition counts this "
                "as one of the helpful places for Ketu."
            ),
            helps=(
                "Practise one craft for a short time daily, without showing "
                "it to anyone yet."
            ),
        ),
        4: Meaning(
            means=(
                "The feeling of being at home can loosen for a while. You may "
                "clear out rooms, live out of a bag or sit among relatives "
                "with your thoughts elsewhere. Small habits, like tea in the "
                "same cup, tend to give you a floor to stand on."
            ),
            helps=(
                "Cook one dish from your early years when a day feels "
                "rootless."
            ),
        ),
        5: Meaning(
            means=(
                "Inspiration may come in odd flashes with long pauses between "
                "them. Study can drift, and in romance you might hold back "
                "without knowing why. Choices about money made on a hunch "
                "tend to deserve an extra look."
            ),
            helps=(
                "Catch stray ideas in a notebook and judge them a week later."
            ),
        ),
        6: Meaning(
            means=(
                "Conflicts often lose their grip because you stop feeding "
                "them. You may cut through a messy task with one clean move, "
                "and rivals can find nothing to push against. Daily work "
                "tends to go best with few tools and little talk."
            ),
            helps=(
                "Drop one argument that no longer matters and use the free "
                "evening well."
            ),
        ),
        7: Meaning(
            means=(
                "Distance may enter your one-to-one ties, sometimes only "
                "because you are busy inside yourself. An agreement can feel "
                "stale, or a partner's wishes hard to read. Saying that you "
                "need quiet tends to be kinder than simply growing quiet."
            ),
            helps=(
                "Share one slow meal a week with someone close, with all "
                "phones out of reach."
            ),
        ),
        8: Meaning(
            means=(
                "Something may come to an end without much announcement, such "
                "as a habit, an arrangement or a long worry. The gap can feel "
                "strange at first. Research, inner work and sorting old "
                "papers tend to suit this inward time."
            ),
            helps=(
                "Clear one drawer at a time, and let the empty space stay "
                "empty a while."
            ),
        ),
        9: Meaning(
            means=(
                "Big beliefs may grow thin, and advice that once guided you "
                "can sound like an echo. Support from mentors tends to be "
                "quieter. Your own experience often becomes the teacher, "
                "though it usually takes its time with the lesson."
            ),
            helps=(
                "Return to one book that shaped you and read it with today's "
                "eyes."
            ),
        ),
        10: Meaning(
            means=(
                "You may care less about applause, and your work can become "
                "better for it. Expert tasks, research or a role behind the "
                "scenes often bring quiet gains here. A boss might misread "
                "this calm as lack of interest."
            ),
            helps=(
                "Give a brief update each week, so that your quiet work stays "
                "visible."
            ),
        ),
        11: Meaning(
            means=(
                "Benefits may come when you are not chasing them. One old "
                "contact or a small circle of specialists can do more for you "
                "than a crowded list. Some friendships tend to fall away "
                "lightly, leaving room for the true ones."
            ),
            helps=(
                "Write to a friend you have missed, with no favour to ask."
            ),
        ),
        12: Meaning(
            means=(
                "The wish to withdraw can be strong. Retreats, far places and "
                "time alone may call you. Small spending is easy to lose "
                "track of in these months, so a weekly look at expenses keeps "
                "it clear. Solitude often feeds you now, while bills and "
                "messages still wait for an answer at the door."
            ),
            helps=(
                "A fixed weekly call with one friend keeps time alone from "
                "turning into distance."
            ),
        ),
    },
}

FROM_LAGNA = {
    "Jupiter": {
        1: (
            "Growth turns towards you as a person. You may feel more hopeful, "
            "take up more room and rethink where your life is heading."
        ),
        2: (
            "What you earn, save and say may find a wider frame. Family talks "
            "can turn to plans, and wishes often grow as quickly as income."
        ),
        3: (
            "You may write, call and travel nearby more than usual. A skill "
            "learnt for fun can grow, although too many small projects often "
            "crowd the week."
        ),
        4: (
            "Thoughts tend to turn homewards, to more space, a better kitchen "
            "and a calmer mind. Property plans may grow larger than they "
            "first looked."
        ),
        5: (
            "Creative work, study and romance receive a generous push. This "
            "can be a good time to learn something purely out of love for it."
        ),
        6: (
            "Good judgement is asked for in small things, such as a routine, "
            "a helper or an old dispute. Useful habits may grow, and so may "
            "the pile of tasks."
        ),
        7: (
            "Other people may become your teachers. Talks about marriage, a "
            "partnership or an agreement often begin in goodwill, with large "
            "hopes on both sides."
        ),
        8: (
            "Understanding tends to grow here before anything shows outside. "
            "You may study a hidden subject, or speak more openly about "
            "shared money and old worries."
        ),
        9: (
            "A teacher, a course or a long trip may show you a larger map. "
            "Questions of belief often feel less like duty and more like "
            "curiosity."
        ),
        10: (
            "Your career may get room to grow. More responsibility can be "
            "offered, together with more eyes on how you use it."
        ),
        11: (
            "Groups can open doors that stay closed to one person. Friends, "
            "income from earlier effort and long-held hopes often meet in the "
            "same conversation."
        ),
        12: (
            "What grows now often grows out of sight. Rest, distant places "
            "and generous giving may attract you, and the expenses tend to "
            "follow a step behind."
        ),
    },
    "Saturn": {
        1: (
            "The weight of responsibility rests on you personally. You may "
            "become more sober, choose fewer things and take them more "
            "seriously."
        ),
        2: (
            "Money habits come under an honest lamp. A modest budget kept for "
            "long tends to teach more than a strict one, and family talks may "
            "be brief."
        ),
        3: (
            "Practice may count for more than talent now. Writing, messages "
            "and short trips tend to go better with preparation and a fixed "
            "hour."
        ),
        4: (
            "Foundations are tested. A house, a property paper or a family "
            "duty can take real work, and slow repairs may prove their worth "
            "later."
        ),
        5: (
            "Play turns into practice. You may stay with one subject or craft "
            "until you master it, while romance tends to prefer honesty to "
            "sparkle."
        ),
        6: (
            "Steady habits can settle problems that cleverness has left open. "
            "The workload may be heavy, yet rivals often tire before you do."
        ),
        7: (
            "Promises between two people are looked at soberly. A marriage or "
            "partnership may be defined more clearly, delayed or made firmer. "
            "Contracts may be reworded with care."
        ),
        8: (
            "Papers long left in the dark ask to be sorted, such as taxes or "
            "joint accounts. Progress tends to be slow, thorough and mostly "
            "invisible."
        ),
        9: (
            "Beliefs are checked against real life. Higher study or a long "
            "trip may have a working purpose, and the advice of elders is "
            "often weighed twice."
        ),
        10: (
            "Career carries the main load. Your reputation is often built in "
            "such years through reliability, long hours and clean methods."
        ),
        11: (
            "A few dependable contacts tend to matter more than many new "
            "ones. Income may follow old effort slowly, and large hopes are "
            "cut to a workable size."
        ),
        12: (
            "Unfinished business looks for a plan. Work far from home or "
            "behind the scenes may take more of your time, and expenses often "
            "need a firm limit."
        ),
    },
    "Rahu": {
        1: (
            "You may want to reinvent yourself, and can surprise people who "
            "know you well. Image, name and first impressions tend to occupy "
            "your mind."
        ),
        2: (
            "The appetite for income and fine things grows, and speech gets "
            "bolder. Unusual ways to earn may attract you, some more solid "
            "than others."
        ),
        3: (
            "Daring attempts may come more easily. Media and technology can "
            "carry your words to strangers, while half-checked news tends to "
            "travel just as far."
        ),
        4: (
            "Home can feel unsettled in an interesting way. A move, a modern "
            "rebuild or life in another culture may occupy you."
        ),
        5: (
            "Romance, play and creative risks gain a strong pull. Original "
            "ideas can flourish, though fascination may dress up as love."
        ),
        6: (
            "A stubborn daily hurdle may give way to an unusual method. "
            "Competition and office politics can sharpen you, and also follow "
            "you home."
        ),
        7: (
            "Someone from a different background may widen your view. A "
            "partner may fill your thoughts, sometimes more than they know. "
            "New clients and contacts tend to arrive quickly."
        ),
        8: (
            "Curiosity goes digging, in research, in secrets, in the small "
            "print of joint finances. Plans may turn suddenly, so clear "
            "documents tend to be useful."
        ),
        9: (
            "Far places and unusual teachers beckon. You may question what "
            "you were taught and look much further than before for something "
            "to believe in."
        ),
        10: (
            "Ambition is turned up, along with the wish to be seen. New "
            "industries or uncommon career moves can look very inviting."
        ),
        11: (
            "Big hopes pick up speed, often through online groups and wide "
            "networks. The crowd can carry you, and also choose your wishes "
            "for you."
        ),
        12: (
            "Foreign places, dreams and private escapes grow more tempting. A "
            "simple plan for their costs keeps them light, and a rare inner "
            "discovery may come with them."
        ),
    },
    "Ketu": {
        1: (
            "The question of who you are without your roles comes up. You may "
            "appear quieter, plainer and less eager to impress."
        ),
        2: (
            "You might need fewer things, and choose fewer words. The grip of "
            "possessions and family customs often loosens, which can puzzle "
            "the people at your table."
        ),
        3: (
            "One precise skill can grow while other interests rest. Chatter, "
            "short trips and constant effort tend to lose some of their "
            "appeal."
        ),
        4: (
            "Peace may be looked for inside rather than in rooms. You might "
            "clear out a house, think of leaving it or simply feel less tied "
            "to it."
        ),
        5: (
            "A full calendar of fun may appeal less than one sincere "
            "interest. Study and creative work often turn inward, and romance "
            "can grow quieter."
        ),
        6: (
            "Old quarrels and needless duties can be cut away. Daily work "
            "tends to become leaner, with sharper attention to detail."
        ),
        7: (
            "Space between two people may be needed, and is best spoken "
            "about. What you expect of a partner tends to shrink to the "
            "essentials. Clients may get fewer, plainer terms."
        ),
        8: (
            "Research and letting go often belong together now. Shared "
            "finances and hidden subjects may be seen with a cooler, more "
            "detached eye."
        ),
        9: (
            "Borrowed answers can lose their hold. A simple, personal sense "
            "of meaning may matter more to you than a certificate or a famous "
            "name."
        ),
        10: (
            "Titles and status may matter less for a time. You might change "
            "how you define good work, or prefer an expert role to a visible "
            "one."
        ),
        11: (
            "The goals that remain are usually the ones you would choose "
            "again. Social circles can get smaller, and a long wish list "
            "tends to shorten itself."
        ),
        12: (
            "Silence comes closer, through retreat, sleep or a distant place. "
            "Releasing an old expense or habit may feel like a relief."
        ),
    },
}

PASSING = {
    "Sun": {
        1: "fresh confidence and a good moment to show who you are",
        2: "a clear look at income, savings and the way you speak",
        3: "more courage for messages, short trips and first attempts",
        4: "home and family matters ask for your presence",
        5: "pride in creative work, study and matters of the heart",
        6: "a tidy, purposeful phase for daily work and pending tasks",
        7: (
            "attention turns from yourself to the people you meet one to one"
        ),
        8: "less show and more thought, with shared money under review",
        9: "interest in teachers, travel and the larger meaning of things",
        10: "your work becomes more visible, especially to people in charge",
        11: (
            "friends and groups take notice, and earlier efforts can bring "
            "results"
        ),
        12: "a quieter spell for rest, reflection and watching expenses",
    },
    "Mercury": {
        1: "quick thoughts, many questions and a talkative mood",
        2: "sums, prices and well-chosen words deserve attention",
        3: "a busy time for calls, writing, learning and short trips",
        4: "conversations at home and paperwork about house matters",
        5: "clever ideas, playful talk and a quicker grasp in study",
        6: "lists, corrections and small problems that can be solved",
        7: "talks, offers and agreements with another person",
        8: "a detective's mind for hidden details, taxes and fine print",
        9: "reading, courses and plans for a longer trip",
        10: "meetings, presentations and messages that shape your reputation",
        11: "useful news through friends, contacts and online groups",
        12: "thoughts wander, so notes and double checks are handy",
    },
    "Venus": {
        1: "more charm, an eye for style and ease with people",
        2: "kinder words, good food and a wish for beautiful things",
        3: "friendly messages and pleasure in music, words or short outings",
        4: "comfort at home, with a liking for guests and fresh decoration",
        5: "a lighter time for romance and creative work",
        6: "small courtesies smooth the working day and its frictions",
        7: "warmth, compromise and pleasant meetings in partnership",
        8: "private feelings and shared money call for tact and trust",
        9: "joy in travel, art from other places and inspiring company",
        10: "tact, good manners and a polished look can support your work",
        11: "enjoyable gatherings, kind friends and pleasant gains",
        12: "quiet pleasures, private affection and some spending on comfort",
    },
    "Mars": {
        1: "strong drive and a short fuse, best used in action",
        2: "a push to earn more, with sharper words and faster spending",
        3: "bold efforts, brisk messages and the nerve to go first",
        4: "restlessness at home, well spent on repairs and heavy cleaning",
        5: "passion for a project, a game or a person, with some impatience",
        6: "plenty of fight for hard tasks, deadlines and competition",
        7: "lively debates in one-to-one dealings, where listening helps",
        8: (
            "possible friction over shared money, better met with facts than "
            "heat"
        ),
        9: "strong opinions about beliefs, studies and travel plans",
        10: "ambition rises, and so can disagreement with people in charge",
        11: "team effort, firm goals and a drive to reach them",
        12: "effort behind the scenes, with rest and expenses worth watching",
    },
}

# Jupiter and Saturn in the houses counted from the lagna, as one short line
# for a dated list: the nature of the planet joined with the side of life of
# the house, in words that fit every book. A book with words of its own for
# a house uses those (Topic.passing). These are common practice today, like
# PASSING; nothing in them promises an event.
SLOW_PASSING = {
    "Jupiter": {
        1: (
            "more confidence and goodwill around you, and a wider view of "
            "your own path"
        ),
        2: (
            "income, family matters and the weight of your word are its "
            "themes here"
        ),
        3: (
            "new efforts, courses and contact with brothers, sisters and "
            "neighbours are its themes here"
        ),
        4: (
            "growth at home, where property, family and inner ease are the "
            "classical themes"
        ),
        5: (
            "study, ideas, children and matters of the heart are its "
            "themes here"
        ),
        6: (
            "more daily work and more help with it, a good season for "
            "better routines"
        ),
        7: (
            "partnership and agreements are its themes here, and good "
            "things may come through other people"
        ),
        8: (
            "depth, research and shared money come up, and trust is built "
            "quietly"
        ),
        9: (
            "teachers, elders, travel and good fortune are its themes here"
        ),
        10: "growth in your role and public name is the classical theme",
        11: "gains, friends and long-held wishes are the classical themes",
        12: (
            "a more inward season, with giving, learning and distant places "
            "in view"
        ),
    },
    "Saturn": {
        1: (
            "a serious season of taking stock of yourself and carrying your "
            "own load"
        ),
        2: "family matters and income ask for order, patience and plain words",
        3: (
            "steady effort counts, and skills built slowly now tend to last"
        ),
        4: (
            "duties at home grow, and matters of house and property move "
            "slowly"
        ),
        5: (
            "ideas, study and matters of the heart are tested for staying "
            "power"
        ),
        6: (
            "long, steady work on daily habits, where patience tends to be "
            "rewarded"
        ),
        7: (
            "partnership and agreements ask for patience, clear terms and "
            "promises kept"
        ),
        8: (
            "slow changes below the surface, and shared money asks for order"
        ),
        9: (
            "beliefs and plans for study or travel are tested, and elders "
            "may ask for your time"
        ),
        10: (
            "more duty and more weight in your public role, with results "
            "that come slowly"
        ),
        11: (
            "gains come through patience, older friends and work in large "
            "groups"
        ),
        12: (
            "a quieter season of finishing, with rest and costs worth "
            "watching"
        ),
    },
}
