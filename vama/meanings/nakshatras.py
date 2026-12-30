"""The 27 nakshatras: lord, symbol, deity, and what the Moon does in each.

Where it comes from:
- The character of the Moon in each star follows Brihat Jataka chapter 16,
  which is the same text as Brihat Samhita chapter 101.
- The deities follow Brihat Samhita 98.4-5. They are the same as in the
  Taittiriya Brahmana, apart from the differences noted below.
- The symbols are the ones most used today. Many are already in Muhurta
  Chintamani 2.59-60. Where that old list differs, a comment says so.
- The lords are those of the Vimshottari dasha.
- The four padas are our own reading. Each one takes its colour from the sign
  of its navamsa, which is named in the comment above the four texts.

Some old verses are harsh. We keep their direction and say it calmly: what is
difficult, and what it is good for. What they say about illness, marriage
partners and luck is left out.
"""

from typing import NamedTuple


class Star(NamedTuple):
    """One nakshatra."""
    lord: str  # the planet that rules it in the Vimshottari dasha
    symbol: str  # a short phrase, such as "a horse's head"
    deity: str  # a name and a few words on who that is
    moon: str  # the Moon in this star: character, strength and tension
    helps: str  # one sentence: a small habit that tends to help
    way: str  # goes on after "Its themes tend to work", for other planets
    padas: tuple[str, str, str, str]  # the Moon in quarter 1, 2, 3 and 4


NAKSHATRA_MEANINGS = {
    "Ashwini": Star(
        lord="Ketu",
        symbol="a horse's head",
        deity="the Ashvins, twin riders",
        moon=(
            "Feelings move in you like a horse that has heard the gate open. "
            "You tend to decide quickly, arrive early and offer help before "
            "anyone has finished explaining. The twin riders of the old hymns "
            "came at dawn to get people out of trouble, and you often play "
            "that part for friends. The classics add a capable hand and a "
            "liking for neat, well chosen clothes. Finishing is harder than "
            "starting, because a task may feel over once the rush is gone. "
            "Queues, long meetings and slow replies can test you most."
        ),
        helps=(
            "Before you rush to help, ask one question about what the person "
            "really wants."
        ),
        way="through quick starts and help that arrives early",
        # Navamsa: Aries, Taurus, Gemini, Cancer
        padas=(
            "The first impulse is very strong in this quarter. You may speak "
            "up, sign up or set out before others have agreed, and regret "
            "mostly the things you left untried.",
            "You like quick results that can be touched, such as a repaired "
            "fan or a cooked meal. Once your feet are planted, though, even "
            "this fast star may refuse to be pushed.",
            "Your tongue and fingers are as fast as your feet. Messages, "
            "jokes and clever fixes come easily, though several half read "
            "articles may be waiting for you at any time.",
            "The rescuer in you works closest to home. You pick up a worried "
            "tone on the phone at once, and may take it badly when quick care "
            "goes unnoticed.",
        ),
    ),
    "Bharani": Star(
        lord="Venus",
        # The old texts say the yoni.
        symbol="a vessel that shelters what grows",
        deity="Yama, keeper of dharma and fair limits",
        moon=(
            "Think of a vessel that carries something until it is ready. You "
            "tend to hold strong feelings inside for a long time, and when "
            "you finally decide, you mean it. Yama stands here as the keeper "
            "of fair rules, so a broken word may bother you more than a loud "
            "quarrel. The old texts praise this Moon as truthful, capable and "
            "able to see a task to its end. Venus adds a real appetite for "
            "good food, art and affection. The cost is pressure. You may "
            "carry too much, or judge slackness sharply."
        ),
        helps=(
            "Put one duty down each week, and notice that the house still "
            "stands without it."
        ),
        way="through restraint, duty and carrying things to the end",
        # Navamsa: Leo, Virgo, Libra, Scorpio
        padas=(
            "Pride helps you carry heavy tasks. You like to be the one others "
            "count on, and a simple thank you in front of people can mean "
            "more than payment.",
            "You keep the receipts, remember who promised what, and check a "
            "finished job once more before bed. Handing work to someone with "
            "looser habits may cost you some effort.",
            "Fairness matters most in your close ties. You try to weigh both "
            "sides before you speak, yet once you feel used, the sweetness "
            "may go quiet for days.",
            "No lid sits tighter than this one. You may tell nobody about a "
            "worry until you have solved it, and your loyalty tends to be "
            "strong, private and hard to shake.",
        ),
    ),
    "Krittika": Star(
        lord="Sun",
        symbol="a razor",  # others say a knife or a flame
        deity="Agni, the god of fire",
        moon=(
            "Fire can cook a meal and it can also burn the pan, and you "
            "probably know both sides in yourself. Your mind cuts quickly to "
            "what is wrong, whether in a report, a recipe or an excuse. The "
            "old books speak of a large appetite and a name that gets around, "
            "and people do tend to remember where you stood. Under the sharp "
            "edge there is a feeding, protective streak, like the six star "
            "mothers who raised Kartikeya. The trouble is the order. A blunt "
            "remark may leave your mouth before the kindness does."
        ),
        helps=(
            "Say what is good about a piece of work first, then name the one "
            "thing to fix."
        ),
        way="through sharp judgement, honest heat and protective care",
        # Navamsa: Sagittarius, Capricorn, Aquarius, Pisces
        padas=(
            "You argue for principles, often at the dinner table and often "
            "with joy. Much of it is good teaching, though not everyone came "
            "for a debate.",
            "Here the flame is kept low and useful. It tends to go into "
            "targets, schedules and standards, and you may be stricter with "
            "yourself than any boss would be.",
            "Your critical eye turns to systems and groups. An unfair rule at "
            "work or in the housing society can heat you up faster than "
            "anything said about you.",
            "Softness surrounds the blade. You can scold someone in the "
            "evening and cook for them an hour later, because other people's "
            "sadness tends to reach you quickly.",
        ),
    ),
    "Rohini": Star(
        lord="Moon",
        symbol="an ox cart",
        # Later lists say Brahma, who is the same creator.
        deity="Prajapati, the creator",
        moon=(
            "A loaded ox cart moves slowly, and it brings the harvest home. "
            "That is close to how your feelings work. Once you are fond of a "
            "person, a house or a plan, you tend to stay with it and make it "
            "grow. Honest words, a sweet voice, clean habits and a settled "
            "mind are the old marks of this star. You are often happiest "
            "where there is good food, soft cloth and nobody shouting. You "
            "may hold on too tightly, though. A change of flat, seat or "
            "routine can upset you more than you admit."
        ),
        helps=(
            "A new route, a new dish or a moved chair now and then tends to "
            "make bigger changes less of a shock."
        ),
        way="through slow growth, comfort and a love of beauty",
        # Navamsa: Aries, Taurus, Gemini, Cancer
        padas=(
            "Waiting for something to ripen can make you restless. You may "
            "buy what you like on sight, and you tend to jump up fast when "
            "someone speaks badly of your people.",
            "This is the most settled corner of a settled star. You could eat "
            "the same favourite breakfast for years, save carefully for good "
            "things, and dig your heels in when someone rushes you.",
            "Much of your charm is in your talk. Selling, teaching or simply "
            "telling a story may go well for you, and you like your pleasures "
            "with variety and plenty of company.",
            "Old photographs, birthdays and the way each guest takes tea tend "
            "to stay in your memory. You give a home its warmth, and a cold "
            "reply may hurt for a long time.",
        ),
    ),
    "Mrigashira": Star(
        lord="Mars",
        symbol="a deer's head",
        deity="Soma, the gentle god of the Moon and its nectar",
        moon=(
            "Picture a deer that lifts its head, sniffs the air and follows a "
            "scent into the trees. Your mind searches in the same way, for "
            "the next book, the better shop, the fuller answer. You often "
            "speak well, learn quickly and keep busy. Soma gives a gentle "
            "taste for what is sweet, while Mars keeps the legs moving. Your "
            "decision may change when a new possibility turns up, and loud or "
            "pushy people can make you shy away. Much of your pleasure lies "
            "in looking for things, even more than in having them."
        ),
        helps=(
            "Set a small limit on the search, such as three options, and then "
            "pick one of them."
        ),
        way="through curious searching, lively talk and changes of mind",
        # Navamsa: Leo, Virgo, Libra, Scorpio
        padas=(
            "Your discoveries tend to come home like trophies, and you tell "
            "them with drama. The search has some pride in it, so following "
            "another person's map can feel dull.",
            "Small tracks catch your eye. Comparing prices, checking sources "
            "and finding the odd mistake can be fun, though a choice may get "
            "lost in the list of its drawbacks.",
            "What you search for is often the right company. Good manners and "
            "similar taste draw you in, and you may ask several friends "
            "before you settle on a shirt.",
            "Your curiosity goes below the surface. You notice what people "
            "leave out, ask the quiet second question, and may keep following "
            "a puzzle long after the others have gone home.",
        ),
    ),
    "Ardra": Star(
        lord="Rahu",
        symbol="a teardrop",  # the old list has a bright stone
        deity="Rudra, the god of storms",
        moon=(
            "After a storm the air is clear, and that is often how your "
            "feelings go. They build up, break out in sharp words or tears, "
            "and leave you thinking more plainly than before. Rudra is the "
            "howling god of wind and rain, so calm surfaces may not convince "
            "you. The old books call this Moon proud and hot tempered, and a "
            "quick tongue can indeed cost you goodwill. The useful side is a "
            "strong, restless mind that studies hard problems and is not "
            "scared of somebody else's sorrow."
        ),
        helps=(
            "An angry message often reads differently after breakfast, so let "
            "it sleep in the drafts folder."
        ),
        way="through honest questions and storms that clear the air",
        # Navamsa: Sagittarius, Capricorn, Aquarius, Pisces
        padas=(
            "Big questions follow your storms. After an upset you may turn to "
            "a book, a teacher or a long trip, and come back with a view you "
            "defend loudly.",
            "Feelings are packed away until the work is done. You may look "
            "composed through a hard week, then snap over a small thing like "
            "a missing charger.",
            "Wires, codes and odd theories may attract you. A whole system "
            "can be easier for you to understand than one person's mood, and "
            "common opinion seldom settles a question.",
            "The rain falls softly here. Songs, films and strangers' stories "
            "can bring tears quickly, and you may need time alone to sort out "
            "which feelings are your own.",
        ),
    ),
    "Punarvasu": Star(
        lord="Jupiter",
        symbol="a quiver of arrows",  # the old list has a house
        deity="Aditi, the boundless mother of the gods",
        moon=(
            "Like an arrow that is shot and then put back into the quiver, "
            "you return. You may wander off into new ideas, jobs or moods, "
            "yet you tend to come back to a few simple things that feel like "
            "home. Aditi, whose name means without limits, lends you patience "
            "and room for other people's faults. Small pleasures often "
            "satisfy you, such as tea, sunlight and a decent book. The weak "
            "spot is repetition. You may forgive the same lateness again and "
            "again, or start over where a firmer plan was needed."
        ),
        helps=(
            "Write down what went wrong the first time before you begin "
            "again."
        ),
        way="through fresh starts, generous patience and coming home again",
        # Navamsa: Aries, Taurus, Gemini, Cancer
        padas=(
            "Starting again excites you more than it tires you. A failed "
            "attempt may sting until lunchtime, and by evening you could be "
            "sketching the next version.",
            "You return to what is solid. An old workplace, a family recipe "
            "or a savings habit may steady you after changes, and you dislike "
            "being hurried out of comfort.",
            "Ideas come back to you in new words. Explaining them with "
            "patience and humour is a strength, though you may hold two "
            "opinions on the same thing in one week.",
            "People who need a meal or a long talk often know where to find "
            "you. Your patience is widest in this quarter, and saying no to "
            "someone who is sad can be hard.",
        ),
    ),
    "Pushya": Star(
        lord="Saturn",
        symbol="a cow's udder",  # the old list has an arrow
        deity="Brihaspati, teacher of the gods",
        moon=(
            "The cow that gives milk day after day is a homely picture, and a "
            "fitting one. You tend to show affection by providing: a packed "
            "lunch, a lift to the station, a form filled in on time. "
            "Brihaspati brings respect for learning and good counsel, and "
            "Saturn as lord adds regular hours. Composed, well read, generous "
            "and easy to like is how the old verse puts it. What can wear you "
            "down is giving by habit, until help turns into advice nobody "
            "asked for and you feel taken for granted."
        ),
        helps=(
            "Let somebody else bring the food or do the driving once in a "
            "while."
        ),
        way="through patient feeding, good counsel and regular hours",
        # Navamsa: Leo, Virgo, Libra, Scorpio
        padas=(
            "You care like the head of a household. Others may lean on your "
            "confidence, and you give generously, as long as your place and "
            "your advice are respected.",
            "Help arrives in labelled boxes. You are good at timetables, "
            "menus and small repairs, and may worry over one missed item more "
            "than you enjoy the rest done well.",
            "You like a table laid with some grace and guests who get along. "
            "Peace matters so much that you may seat two people apart rather "
            "than ask what is wrong.",
            "A friend's secret may stay with you for years, and your help "
            "often comes without anyone knowing. People tend to be tested "
            "quietly before you let them near.",
        ),
    ),
    "Ashlesha": Star(
        lord="Mercury",
        symbol="a coiled serpent",  # the old list has a wheel
        deity="the Nagas, wise serpents",
        moon=(
            "A coiled serpent rests, watches and wastes no movement. You tend "
            "to sense what people want before they say it, and you choose "
            "your words with that in mind. This can make you a gifted "
            "negotiator, a sharp reader of contracts and a friend who is hard "
            "to fool. Serpents in the stories guard a treasure, and the old "
            "verses are stern about such holding back. In fair terms, trust "
            "comes slowly to you. You may keep information, money or hurt "
            "feelings in store long after the need has passed."
        ),
        helps=(
            "A plain request, said aloud to someone you trust, tends to get "
            "you further than a hint."
        ),
        way="through close watching, clever words and careful holding",
        # Navamsa: Sagittarius, Capricorn, Aquarius, Pisces
        padas=(
            "Your grasp of motives may go into teaching, advising or telling "
            "a gripping story. Being preached at, however, tends to send you "
            "straight out of the room.",
            "Career moves are often planned like a chess game here. You may "
            "use few words in meetings, think several turns ahead, and trust "
            "results more than compliments.",
            "You watch the group as much as the person. Office politics, "
            "online crowds and unwritten rules interest you, and some "
            "distance tends to keep you fair about them.",
            "Moods in a room soak into you, and you may guess the hurt behind "
            "a smile. With so much feeling about, your own plain wishes can "
            "be the hardest thing to read.",
        ),
    ),
    "Magha": Star(
        lord="Ketu",
        symbol="a royal throne",  # the old list has a house
        deity="the Pitris, honoured ancestors",
        moon=(
            "There is a throne in this star's picture, and ancestors stand "
            "behind it. You may feel that you represent something larger than "
            "yourself, such as a family name, a school or an old craft. That "
            "often gives you dignity, respect for elders and teachers, and a "
            "liking for big undertakings with many helpers. Being treated "
            "casually can hurt more than being refused. Yet the lord here is "
            "Ketu, the planet of letting go. You can want the seat of honour "
            "badly, receive it, and then wonder why you cared."
        ),
        helps=(
            "Ask an older person how something used to be done, and then do "
            "part of it your own way."
        ),
        way="through inherited standards, dignity and respect for roots",
        # Navamsa: Aries, Taurus, Gemini, Cancer
        padas=(
            "You take the front seat quickly. Titles interest you less than "
            "command, and you may start a large project alone before the "
            "helpers have even been asked.",
            "Tradition is something you can touch here. Good utensils, old "
            "recipes and heavy furniture may matter to you, and you like to "
            "keep a generous, well stocked table.",
            "The stories of your people travel with you. Names, dates and "
            "family jokes stay in your memory, and you can speak for a group "
            "with wit, though sometimes too grandly.",
            "Under the royal manner sits a tender heart. You tend to rule by "
            "looking after people, and a forgotten invitation can make you "
            "feel that you do not belong.",
        ),
    ),
    "Purva Phalguni": Star(
        lord="Venus",
        symbol="the front legs of a bed",  # others say a couch or a hammock
        # The Taittiriya Brahmana gives Aryaman here and Bhaga to the next
        # star. Brihat Samhita and most later books have it as below.
        deity="Bhaga, giver of good fortune and delight",
        moon=(
            "Rest, affection and good company are at home here. The picture "
            "is a couch at the end of a working day, and Bhaga is the god who "
            "hands out each person's portion of good things. You tend to "
            "speak sweetly, give freely and bring some shine into a dull "
            "room. The old texts also mention wandering, and work close to "
            "people of influence, where your tact may serve you well. Chores "
            "without charm can wait for weeks, though, and generous evenings "
            "may leave the purse thin."
        ),
        helps=(
            "Dull tasks tend to shrink when they come first, with music on "
            "and the evening kept free for people."
        ),
        way="through pleasure, warm company and generous giving",
        # Navamsa: Leo, Virgo, Libra, Scorpio
        padas=(
            "Stage light suits you. You may host, perform or dress with "
            "flair, and your mood can depend on whether the applause was warm "
            "or only polite.",
            "A party is often more fun for you once the list is ticked off. "
            "Your taste shows in small touches, such as a well folded napkin, "
            "and a late guest can unsettle you.",
            "You pair people, colours and dishes well, and a gathering tends "
            "to run smoothly under your eye. A plain refusal may be put off "
            "because it would spoil the tone.",
            "Your affections run strong behind the smile. You may laugh with "
            "many, yet give your real warmth to very few, and wish for the "
            "same in return.",
        ),
    ),
    "Uttara Phalguni": Star(
        lord="Sun",
        symbol="the back legs of a bed",
        deity="Aryaman, guardian of friendship and agreements",
        moon=(
            "In a group of friends, you are often the one who remembers who "
            "was promised a lift home. Aryaman is the god of agreements, "
            "hospitality and honourable friendship, and you tend to take such "
            "ties seriously. People may warm to you because you are useful "
            "and fair without making a show of it. The classics say this Moon "
            "earns through learning, so a skill you have studied properly can "
            "feed you well. The strain comes when you keep a one sided "
            "bargain too long, out of pride in being reliable."
        ),
        helps=(
            "Look at old promises once a year and renew only those that still "
            "suit both sides."
        ),
        way="through kept promises, useful friendship and practical kindness",
        # Navamsa: Sagittarius, Capricorn, Aquarius, Pisces
        padas=(
            "Your word is tied to your beliefs. You may support a friend's "
            "study plans, give frank advice, and lose patience with people "
            "who treat a promise as a mood.",
            "Contracts, clear roles and finished files can give you real "
            "satisfaction. You may show love by sorting out someone's "
            "paperwork, and forget to say the words that go with it.",
            "You could be the person who runs the alumni group or the society "
            "accounts. Everybody gets the same fair treatment, which your "
            "closest friends may find a little cool.",
            "Helping beyond what was agreed is normal for you, and you rarely "
            "count the hours. Of all the promises you make, the one about "
            "your own rest may slip first.",
        ),
    ),
    "Hasta": Star(
        lord="Moon",
        symbol="an open hand",
        deity="Savitar, the sun god who sets the day in motion",
        moon=(
            "Your hands think along with your head. Whether you cook, type, "
            "draw or repair, skill tends to arrive through touch and "
            "repetition. Savitar wakes the world at dawn, and you often have "
            "a talent for getting a slow morning or a sleepy team going. The "
            "ancient verses also mention a boldness that takes too much. In "
            "daily terms that can mean a small trick, a borrowed idea or a "
            "joke that goes too far. Since the Moon rules this star, your "
            "mood may show in the work, sure one day and fumbling the next."
        ),
        helps=(
            "Keep something for your hands nearby, such as clay, a sketchbook "
            "or vegetables to chop."
        ),
        way="through skilled hands, humour and clever handling",
        # Navamsa: Aries, Taurus, Gemini, Cancer
        padas=(
            "Your hand moves before the manual is opened. You fix things by "
            "trying, compete with a grin, and may break a part or two while "
            "you learn.",
            "Pottery, baking or a well kept ledger may please you. You like "
            "to repeat a step until it feels right, and you tend to expect a "
            "fair price for the result.",
            "Fingers and words play together. Typing, mimicry, card games and "
            "quick sums may suit you, and you can talk your way out of a "
            "corner almost too smoothly.",
            "You may mend a torn bag before its owner has noticed the hole. "
            "Working for people you love brings out your best touch, and "
            "tension at home can spoil it for days.",
        ),
    ),
    "Chitra": Star(
        lord="Mars",
        symbol="a bright jewel",  # the old list has a pearl
        deity="Tvashtar, craftsman of the gods",
        moon=(
            "Tvashtar shapes things for the gods, and you have something of "
            "that workshop in you. A crooked frame, a badly cut sleeve or a "
            "clumsy sentence may itch until you fix it. Colour, line and good "
            "design lift your mood, and you often like to dress with a touch "
            "that is yours alone. Mars gives the nerve to cut, rebuild and "
            "start again. The hard part is that people are not materials. You "
            "can be charming and still find it tough to leave somebody "
            "unimproved."
        ),
        helps=(
            "Show a friend your work while it is still slightly unfinished, "
            "and ask what they enjoy about it."
        ),
        way="through design, bold shaping and an eye for form",
        # Navamsa: Leo, Virgo, Libra, Scorpio
        padas=(
            "A grand plan, a striking outfit or a brave shade on the wall may "
            "please you. You build to be seen, and can lose interest in the "
            "parts that nobody looks at.",
            "Sanding, editing and measuring may go on long after others are "
            "satisfied. The result tends to be exact, modest in size and very "
            "clean, and also a little late.",
            "Beauty is a matter of proportion here. You arrange rooms, teams "
            "and conversations well, and may redo a choice several times "
            "because one side still looks heavier.",
            "You like to take a thing apart to its core before you shape it "
            "again. A piece may stay hidden until it is completely ready, and "
            "a careless remark about it can sting.",
        ),
    ),
    "Swati": Star(
        lord="Rahu",
        symbol="a young shoot in the wind",  # the old list has a coral
        deity="Vayu, the god of wind",
        moon=(
            "A young shoot bends in the wind and keeps its root. You tend to "
            "deal with pressure like that: you give way politely, wait, and "
            "go on growing in the direction you chose. Vayu needs open space, "
            "so freedom in your working hours and opinions matters a great "
            "deal. The classics praise a mild manner, kind speech and a gift "
            "for trade, and you may indeed bargain well without raising your "
            "voice. Because you can see many options, you might drift between "
            "them. Too much bending may also hide what you think."
        ),
        helps=(
            "Giving your opinion before you have heard the others tends to "
            "keep it from blowing away."
        ),
        way="by bending a little, trading fairly and staying independent",
        # Navamsa: Sagittarius, Capricorn, Aquarius, Pisces
        padas=(
            "The wind carries you far. Travel, new cultures and open debate "
            "refresh you, and you may change towns or subjects rather than "
            "live inside somebody else's rules.",
            "Your freedom is built brick by brick. Saving, learning a trade "
            "and waiting years for the right opening can seem worth it to "
            "you, if your hours become your own.",
            "You mix with all kinds of people and seldom borrow their "
            "opinions. When a group demands agreement, you may simply slip "
            "out of the room.",
            "Hard bargaining is not your way. Sad stories tend to earn a "
            "discount from you, and you may wait for a sign where a plain "
            "decision was needed.",
        ),
    ),
    "Vishakha": Star(
        lord="Jupiter",
        symbol="a triumphal arch",
        deity="Indra and Agni, power and fire together",
        moon=(
            "An arch stands at the end of the road, and your eyes keep going "
            "back to it. Once you have a goal, you may arrange your week, "
            "your friends and your spending around it. Indra and Agni "
            "together lend a competitive fire, and you tend to argue your "
            "case clearly. The old text names jealousy and quarrels as the "
            "shadow of so much wanting. In everyday life that may be a sting "
            "when a classmate or colleague arrives first. Reaching the goal "
            "can feel oddly empty if no new one is waiting."
        ),
        helps=(
            "Mark each stage that you reach with a small treat, before you "
            "look up at the next one."
        ),
        way="by fixing on a goal and arguing for it",
        # Navamsa: Aries, Taurus, Gemini, Cancer
        padas=(
            "You run straight at the arch. Contests wake you up, and you may "
            "win a race nobody else knew about, then wonder why the others "
            "look annoyed.",
            "Property, craft or a respected income may be your target. You "
            "tend to chew on a plan slowly, hold it firmly, and resist a "
            "better road once the first one feels safe.",
            "Two goals often pull at once here. You argue brilliantly for "
            "both, gather facts and contacts, and may need a friend to ask "
            "which one you really mean.",
            "Much of your ambition is for the people closest to you. You may "
            "work hard so that they can breathe easily, and take a slight "
            "against them very personally.",
        ),
    ),
    "Anuradha": Star(
        lord="Saturn",
        symbol="a lotus",  # the old list has a heap of offered rice
        deity="Mitra, the god of friendship",
        moon=(
            "A lotus opens above muddy water, and you often keep friendships "
            "alive in conditions where others give up. Mitra looks after "
            "bonds between people, so a letter answered after years or a seat "
            "saved for a late friend is your style. The classical verse "
            "places this Moon far from its birthplace, moving about and doing "
            "well there. You may make a home quickly among new faces. Saturn "
            "adds loyalty and some loneliness. You can go quiet when "
            "affection is not returned, and a missed meal may sour your mood."
        ),
        helps=(
            "A fixed hour each week for calling old friends tends to hold you "
            "steady, wherever you happen to live."
        ),
        way="through loyal friendship, discipline and unfamiliar places",
        # Navamsa: Leo, Virgo, Libra, Scorpio
        padas=(
            "You become the warm middle of a group. Planning the reunion or "
            "leading the team can suit you, and being left out of a plan may "
            "wound your pride.",
            "You may proofread a friend's application and remember the food "
            "they avoid. Small services are your way of being fond, and so, "
            "less happily, are small corrections.",
            "Working in pairs tends to bring out your best. You listen "
            "politely, divide a task fairly, and may find it strange to enjoy "
            "a film or a meal alone.",
            "When things get hard, you tend to stay. Your loyalty has great "
            "force, and you may need long proof before you believe that "
            "someone else would stay too.",
        ),
    ),
    "Jyeshtha": Star(
        lord="Mercury",
        symbol="a round earring",  # others say an umbrella or a charm
        deity="Indra, chief and protector of the gods",
        moon=(
            "Jyeshtha means the eldest, whatever your place in the family. "
            "You may have learned early to take charge, spot trouble and look "
            "as if you had everything in hand. Indra, the chief who protects "
            "the others, stands behind that habit. Old verses describe few "
            "friends, a decent and contented life and a quick temper. Put "
            "kindly, you choose people with care and dislike being handled. "
            "Mercury often gives a watchful mind and a dry wit. The load gets "
            "heavy when you let nobody see you tired, or when respect matters "
            "more than being close."
        ),
        helps=(
            "Let a person you trust see the untidy desk, the half made plan "
            "or the tired evening."
        ),
        way="through early responsibility, sharp judgement and protection",
        # Navamsa: Sagittarius, Capricorn, Aquarius, Pisces
        padas=(
            "Your advice often comes from hard experience, with a laugh at "
            "yourself now and then. Even so, you may expect people to follow "
            "it the first time.",
            "Authority fits you like a work coat. You keep order, hours and "
            "promises, rise more by patience than by speeches, and may find "
            "it awkward to ask a junior for help.",
            "You stand up for the outsider. Clear thinking tends to impress "
            "you more than rank, and you may lead from a slight distance, "
            "with few words and odd humour.",
            "Behind the firm face there is much sympathy. You may quietly "
            "take on another person's trouble, and need music or an empty "
            "evening before your patience returns.",
        ),
    ),
    "Mula": Star(
        lord="Ketu",
        symbol="a bundle of roots",  # the old list has a lion's tail
        # Iyer's table for Brihat Samhita 98 names Prajapati. The Taittiriya
        # Brahmana and most later books name Nirriti.
        deity="Nirriti, goddess who loosens what is worn out",
        moon=(
            "Roots are what you look for. A half answer may bother you until "
            "you have dug down to where a problem began, in a machine, a "
            "family story or your own mood. Nirriti loosens what no longer "
            "holds, and you can clear a cupboard or a stale plan with "
            "surprising calm. The old verses are kind here. They describe a "
            "proud, firm and gentle person who means no harm and enjoys good "
            "living. Others may feel that your questions pull too hard. Not "
            "every plant grows better for being dug up."
        ),
        helps=(
            "Before you clear something out, write down what it still does "
            "well for you or others."
        ),
        way="by digging to the root and clearing old ground",
        # Navamsa: Aries, Taurus, Gemini, Cancer
        padas=(
            "You pull at the root with both hands. Bold questions, quick "
            "exits and clean slates may mark your story, and calmer people "
            "sometimes need a moment to catch up.",
            "Soil, old buildings, food or the history of money may interest "
            "you. You dig for what is solid, and once you find it, you tend "
            "to keep it, polish it and enjoy it slowly.",
            "You take apart arguments, words and gadgets for fun, and each "
            "answer tends to bring three more questions. You might know where "
            "an idea came from better than where it leads.",
            "Family roots touch you most. You may ask about old houses, "
            "letters and silences at home, and feel tender and unsettled "
            "while the answers come.",
        ),
    ),
    "Purva Ashadha": Star(
        lord="Venus",
        # The old list has the elephant's tusk here and a couch for the next
        # star. Today the tusk is mostly given to Uttara Ashadha.
        symbol="a winnowing fan",
        deity="Apas, the waters",
        moon=(
            "Water slowly wears a stone smooth, and your confidence works "
            "like that. You may lose an argument in the morning and win it by "
            "evening, simply because you kept talking kindly and did not drop "
            "the point. The star's name speaks of an early victory, the one "
            "felt before the result is in. Apas, the waters, refresh people, "
            "and friends may come to you to feel hopeful again. Standing by "
            "them is an old mark of this Moon. So is pride. Admitting that "
            "you misjudged something can take you a long time."
        ),
        helps=(
            "A good friend who has permission to say that you are wrong can "
            "save you a long detour."
        ),
        way="through hope, persistence and the power to persuade",
        # Navamsa: Leo, Virgo, Libra, Scorpio
        padas=(
            "Your optimism has a loud, warm voice. Rallying a tired team or "
            "singing at a function can come naturally, and you prefer winning "
            "in public to winning on paper.",
            "You sort grain from husk with care, and may improve a draft many "
            "times before it leaves your desk. Doubt sits in the details, "
            "while your hope for the whole tends to hold.",
            "You may present your own wish so politely that it sounds like "
            "the other person's. Partnerships mean a lot to you, and a lonely "
            "victory can taste rather flat.",
            "The water goes underground here. You say less, want more, and "
            "may keep working on a goal for years after you told everyone you "
            "had dropped it.",
        ),
    ),
    "Uttara Ashadha": Star(
        lord="Sun",
        symbol="an elephant's tusk",  # others say a small bed
        deity="the Vishvedevas, all the gods together",
        moon=(
            "The later victory is the one that lasts, and you tend to prefer "
            "it. You may be slow to promise, careful about rules and willing "
            "to do the plain work that makes success hold. This star belongs "
            "to all the gods together, which suits someone who wants a result "
            "that many people can accept. Old authors praise its good "
            "manners, many friends and gratitude, and you probably do "
            "remember who helped you. The heavy side is seriousness. You may "
            "carry on alone beyond good sense, or feel guilty on a free "
            "afternoon."
        ),
        helps=(
            "Plan rest with the same care as work, and put it in the calendar "
            "in ink."
        ),
        way="through lasting effort, good principles and wide support",
        # Navamsa: Sagittarius, Capricorn, Aquarius, Pisces
        padas=(
            "Ethics, law or history may hold your interest. You tend to speak "
            "frankly about fairness, and a win that you cannot defend "
            "afterwards gives you little joy.",
            "Endurance is the plain word for this quarter. You climb slowly, "
            "keep your post in bad weather, and may forget that others are "
            "allowed to help.",
            "Public work, common tools and fair systems may interest you more "
            "than private success. You can spend months making a rule fair "
            "for all and find the thank you speech embarrassing.",
            "You often forgive what the rules would not. Saying where your "
            "duty ends can be hard, so other people's work may quietly land "
            "on your desk.",
        ),
    ),
    "Shravana": Star(
        lord="Moon",
        symbol="an ear",  # the old list has three footprints
        deity="Vishnu, who crossed the worlds in three steps",
        moon=(
            "You take in the world through your ears. Tone, lectures, songs "
            "and the pause before an answer may tell you more than a face "
            "does. Shravana means hearing, and learning by listening is its "
            "old gift, along with a good name that travels. Vishnu covered "
            "the worlds step by step, and you also like to go in order: hear, "
            "understand, pass it on. People tend to confide in you. Harsh "
            "words stay with you for a long time, though, and you may worry "
            "about what is being said in the next room."
        ),
        helps=(
            "A quiet hour without calls, news or other people's problems "
            "tends to rest your ears."
        ),
        way="by listening first and passing the knowledge on",
        # Navamsa: Aries, Taurus, Gemini, Cancer
        padas=(
            "You listen with one foot already moving. A hint is enough to get "
            "you started, and you may finish other people's sentences when "
            "they take too long.",
            "Voices and music settle in you here. What you learn slowly tends "
            "to stay for good, and you often speak in a soothing way, with an "
            "old saying at the right moment.",
            "Every conversation gives you material. You collect facts, "
            "accents and anecdotes, introduce people to each other, and may "
            "pass on a story before checking it.",
            "What you hear is the feeling under the words. Childhood songs "
            "and old quarrels may stay equally clear in your memory, and a "
            "raised voice can spoil your whole evening.",
        ),
    ),
    "Dhanishta": Star(
        lord="Mars",
        symbol="a drum",
        deity="the eight Vasus, givers of earthly wealth",
        moon=(
            "Life tends to go better for you with a beat in it. The drum is "
            "this star's sign, and music, sport or work that comes in clear "
            "rounds may keep you in good spirits. The eight Vasus stand for "
            "the good things of the earth, so earning, owning and giving away "
            "all interest you. The classics describe somebody brave and "
            "generous who is also keen on money, and the two can argue inside "
            "you. Mars keeps you active. In close ties you may drum on in "
            "your own rhythm and miss the other person's."
        ),
        helps=(
            "Decide beforehand what you want to give and what you want to "
            "keep, so that both feel good."
        ),
        way="through good timing, brave effort and an eye for value",
        # Navamsa: Leo, Virgo, Libra, Scorpio
        padas=(
            "You play the lead drum. A captain's role or paying the whole "
            "restaurant bill with a flourish may suit you, and second place "
            "can feel very quiet.",
            "You practise the difficult bar again and again, and your "
            "accounts tend to be neat. After a large, generous gift you may "
            "still fuss over a small delivery fee.",
            "An ensemble suits you better than a solo. Give and take and good "
            "timing with a partner matter, and you may haggle charmingly "
            "until both sides smile.",
            "You may compete hard without telling anyone that there is a "
            "race. Savings and plans are kept close, and your courage tends "
            "to show when others step back.",
        ),
    ),
    "Shatabhisha": Star(
        lord="Rahu",
        symbol="an empty circle",
        deity="Varuna, guardian of the waters and of truth",
        moon=(
            "Draw a circle and leave the inside empty. You know the value of "
            "that space. You may be friendly with many and still keep a room "
            "in yourself that hardly anybody enters. Varuna sees what is "
            "true, and you tend to say it, even when a softer sentence was "
            "available. Old texts call this Moon frank, daring and difficult "
            "to win over. Research, night hours and subjects that others find "
            "too hard may attract you. Solitude often clears your mind, yet "
            "too much of it can harden into a wall."
        ),
        helps=(
            "Tell people when you plan to be alone and when you are back, so "
            "that nobody has to guess."
        ),
        way="through private research, plain truth and independent methods",
        # Navamsa: Sagittarius, Capricorn, Aquarius, Pisces
        padas=(
            "You look for truth with a traveller's appetite. Foreign ideas "
            "and blunt debate please you, and you may leave a class or a "
            "group that dislikes questions.",
            "A tough subject is often mastered alone, hour by hour, with more "
            "proof than enthusiasm. In a first meeting you may seem colder "
            "than you feel.",
            "The circle is drawn most clearly at this point. You may think "
            "ahead of your group, care about people in general, and find "
            "small talk harder than a technical problem.",
            "Inside the circle there is water. Dreams, music and quiet "
            "sympathy fill your private hours, and you may vanish for a while "
            "instead of saying you are hurt.",
        ),
    ),
    "Purva Bhadrapada": Star(
        lord="Jupiter",
        symbol="the front legs of a cot",  # others say two swords or two faces
        deity="Aja Ekapad, the one footed being of sky and storm",
        moon=(
            "Aja Ekapad is one of the strangest gods of the old hymns, a one "
            "footed being of storm and high air. You may feel at home with "
            "odd ideas too, and a strong one can seize you. For a while a "
            "cause, a plan or a worry may fill the whole house. You tend to "
            "speak cleverly, earn by your wits and hold your purse tightly. "
            "The verses also note heavy moods, and a loved one who can talk "
            "you round. Jupiter often brings the wider view back once the "
            "heat has gone."
        ),
        helps=(
            "Talk a strong idea through with a calm friend before you build a "
            "whole week around it."
        ),
        way="through intense ideals, clear speech and sudden turns",
        # Navamsa: Aries, Taurus, Gemini, Cancer
        padas=(
            "Joining, cancelling or confronting can all happen within a day. "
            "Your heat may carry people along, and the apology for your tone "
            "often follows just as fast.",
            "Big ideas are asked to pay their rent here. You may put ideals "
            "into a farm, a kitchen or a budget, and hold on to money when "
            "you feel uneasy.",
            "Both sides of a question can sound right in your voice, and you "
            "may argue them aloud with yourself. Ideas arrive faster than you "
            "can sort them, so a notebook is often good company.",
            "You may protect your people fiercely, and treat a loved one's "
            "mood as your own weather. A belief tends to win you over when it "
            "comes from somebody who has been kind to you.",
        ),
    ),
    "Uttara Bhadrapada": Star(
        lord="Saturn",
        symbol="the back legs of a cot",  # the old list has twins
        deity="Ahirbudhnya, serpent of the still depths",
        moon=(
            "Far down in quiet water lies Ahirbudhnya, and your calm has "
            "something of that sea floor. You may hear everyone out, sleep on "
            "it and then settle the matter in a few words. The verses praise "
            "good speech, contentment and a decent way of outlasting "
            "opponents. Saturn teaches you to wait, and people often lean on "
            "you when plans collapse. What they may not notice is how long "
            "you carry a feeling before it surfaces. Patience and delay can "
            "also look alike from the inside, and an answer may come after "
            "the chance has gone."
        ),
        helps=(
            "Set a date for the decision, and let yourself think slowly until "
            "then."
        ),
        way="slowly, through patience, calm speech and quiet reserves",
        # Navamsa: Leo, Virgo, Libra, Scorpio
        padas=(
            "When nobody else steps forward, you may be the one who does. "
            "Your words tend to carry weight, and you could secretly enjoy "
            "that the room went silent.",
            "Sorting a crisis into small steps is a talent you may not even "
            "notice. Letting go is harder, because one loose end can follow "
            "you to dinner and sit down beside you.",
            "Two angry people may both feel heard by you, which makes you a "
            "natural referee. You tend to weigh things so patiently that they "
            "have sometimes made up before you decide.",
            "A current often reaches you long before it shows on the surface. "
            "Pressure may find you hard to move, and you can forgive someone "
            "years before you trust them again.",
        ),
    ),
    "Revati": Star(
        lord="Mercury",
        symbol="a fish",  # the old list has a drum
        # Iyer's table for Brihat Samhita 98 prints "Pushya", a slip for
        # Pushan, the name in the Taittiriya Brahmana and in later books.
        deity="Pushan, protector of travellers and herds",
        moon=(
            "Pushan walks ahead on the road, finds lost cattle and brings "
            "travellers home. You may do the same in small ways, such as "
            "waiting for the slowest walker or returning a stranger's wallet. "
            "Likeable manners, clean dealings and no greed for what others "
            "own are the old marks of this Moon. Mercury often brings "
            "imagination and an ear for language. Like a fish, you feel every "
            "current around you. Crowded places and other people's worries "
            "can tire you, and you may slip into daydreams when a firm answer "
            "is due."
        ),
        helps=(
            "Give your day a clear ending, such as a bath, a short walk or a "
            "closed laptop."
        ),
        way="through kind guidance, imagination and safe crossings",
        # Navamsa: Sagittarius, Capricorn, Aquarius, Pisces
        padas=(
            "You guide by stories and wide horizons. Teaching, travel and "
            "hopeful advice may suit you, and you can promise a little more "
            "company than your week allows.",
            "Booking the tickets and carrying the documents often falls to "
            "you. You look after people by being organised, while your own "
            "dreams may wait until the list is done.",
            "Your care reaches beyond the people you know. Street animals and "
            "odd causes may find a friend in you, although those at home "
            "sometimes wish for more of your attention.",
            "The last quarter is the softest water of all. You may sense, "
            "imagine and forgive with ease, and benefit from a friend who is "
            "good with dates and bills.",
        ),
    ),
}
