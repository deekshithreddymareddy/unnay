"""The word tables of the yogas report.

What a yoga is and what the old texts say about it stands in YOGA_TYPES in
vama/yogas.py, with the verse. The tables here add what a reader can use: an
ordinary scene, the cost of the gift, what helps, and the roles that fit.

These texts are our own. They carry the meaning of the verse into daily life and
claim nothing beyond it. Each entry is used at most once in a report, so that a
chart with many yogas does not repeat itself.
"""

from typing import NamedTuple

from ..meanings import Meaning


class YogaWords(NamedTuple):
    """What the report says about one kind of yoga."""
    daily: str  # how it may look on an ordinary day
    cost: str  # the other side of the gift
    helps: tuple[str, str]
    role: str  # goes on after "Roles:"
    setting: str  # goes on after "Setting:"
    drains: str  # goes on after "Less at home in"


YOGA_WORDS = {
    "gajakesari": YogaWords(
        daily="Picture two people who argue until both turn to you. A short "
              "remark of yours may be quoted weeks later by someone you "
              "hardly know.",
        cost="A trusted opinion is asked for at all hours. Your own plans can "
             "be left without an adviser while you advise everyone else.",
        helps=("Answer one important question a week in writing. A considered "
               "page tends to travel further than ten quick replies.",
               "Keep one hour in the week in which nobody may ask you "
               "anything."),
        role="adviser, mentor, mediator or the voice of a group",
        setting="a circle that listens first and decides afterwards",
        drains="places where the loudest person wins",
    ),
    "ruchaka": YogaWords(
        daily="When the lift is stuck or the server is down, you may be the "
              "one already holding a tool. Waiting for instructions tends to "
              "cost you more energy than the repair itself.",
        cost="The same heat can burn a quiet colleague. What feels to you like "
             "a plain word may land as an order.",
        helps=("Give the energy a fixed outlet, such as a sport, a workshop or "
               "a goal with a date.",
               "Before a sharp reply, ask one question. It often turns a fight "
               "into a plan."),
        role="team captain, engineer, site lead, trainer or first responder",
        setting="practical work with a visible result by the evening",
        drains="long committees and tasks without an end",
    ),
    "bhadra": YogaWords(
        daily="You may catch the wrong figure in a long list, or find the one "
              "word that a whole table was searching for. People can come to "
              "you with a muddle and leave with three clear points.",
        cost="A quick mind gets bored quickly. Half-read books and half-built "
             "ideas may pile up behind the good ones.",
        helps=("Explain what you have just learned to someone who knows "
               "nothing about it.",
               "Finish one small thing before opening the next. Your speed "
               "makes this cheaper for you than for others."),
        role="writer, analyst, teacher, negotiator or editor",
        setting="a lively exchange of questions, texts and numbers",
        drains="silent routine in which nothing may be questioned",
    ),
    "hamsa": YogaWords(
        daily="A younger person may ask you for directions and stay for an "
              "hour. You tend to be told things in confidence, because people "
              "expect a fair hearing from you.",
        cost="High standards can make you slow to act, and a kind lecture is "
             "still a lecture.",
        helps=("Take on one learner, formally or not. Guiding someone tends to "
               "sharpen your own thinking.",
               "Say what you would do yourself, not only what would be right "
               "in general."),
        role="teacher, judge of quality, counsellor or head of a trust",
        setting="an institution or family with principles it really keeps",
        drains="deals in which the truth has to be bent a little",
    ),
    "malavya": YogaWords(
        daily="A plain room may look better after you have moved two things. "
              "Guests tend to stay longer with you than they had planned.",
        cost="Comfort can become a soft trap. Spending for the sake of beauty, "
             "or staying silent for the sake of peace, may add up.",
        helps=("Put your taste to use for others once a month: a table, a "
               "page, a gathering.",
               "Choose one fine thing over five pretty ones."),
        role="designer, host, artist, stylist or keeper of good relations",
        setting="pleasant surroundings where care for detail is noticed",
        drains="rough tones and work that nobody is meant to enjoy",
    ),
    "sasa": YogaWords(
        daily="You may be the person who still has the list from two years "
              "ago, and it turns out to matter. Others lean on your calm when "
              "a long job loses its shine.",
        cost="Duty can crowd out delight. People may thank the one who "
             "impressed them and forget the one who carried the weight.",
        helps=("Mark finished stages in some small way. Slow work needs its "
               "own milestones.",
               "Hand one task to someone less careful than you, and let it be "
               "good enough."),
        role="manager of long projects, administrator, builder or organiser",
        setting="a steady organisation with clear duties and a long horizon",
        drains="constant restarts and bosses who change their mind daily",
    ),
    "raja": YogaWords(
        daily="It often looks less royal than it sounds. A chance turns up at "
              "the very moment you happen to be ready, and somebody says: "
              "let them do it.",
        cost="More standing means more eyes. What you could once do badly and "
             "quietly may now be done in front of people.",
        helps=("Keep one piece of work finished and ready to show. This yoga "
               "tends to reward the prepared.",
               "When a responsibility is offered, ask what you may decide "
               "yourself. That is where the standing grows."),
        role="leader of a team, a project or a community",
        setting="a place where effort and chance can meet in the open",
        drains="posts with a title and nothing to decide",
    ),
    "raja_weaker": YogaWords(
        daily="You may get the post after someone else has left it in a mess, "
              "or be noticed for rescuing a plan and not for drawing it.",
        cost="The climb can include a step that looks like a step back. "
             "Judged too early, this yoga may seem not to be there at all.",
        helps=("Keep a record of detours and of what each one taught you. "
               "They tend to become your strongest argument.",
               "Say yes to the difficult task that has a clear end."),
        role="turnaround lead, troubleshooter or the second person who becomes "
             "the first",
        setting="an unfinished place that needs repair before it can shine",
        drains="polished houses where every post is already taken",
    ),
    "yogakaraka": YogaWords(
        daily="Whatever this planet stands for may act like a master switch. "
              "On days when you use it, other things tend to fall into place "
              "as well.",
        cost="One planet with two good jobs is easily overworked. If its side "
             "of life is neglected, both of its houses may feel it.",
        helps=("Give the subject of this planet a fixed place in your week, "
               "even in busy times.",
               "When you feel stuck, start with the thing this planet likes "
               "to do."),
        role="work that leans on the gift of this one planet",
        setting="a post in which you can combine doing and learning",
        drains="roles that leave this planet's gift unused",
    ),
    "dhana": YogaWords(
        daily="A talent may start to pay in a small way before you have "
              "thought of it as work. Friends ask for the thing you do well, "
              "and one of them insists on paying.",
        cost="Good chances can hide untidy habits. Income that comes easily is "
             "easily spent without a plan.",
        helps=("Write down for three months which of your skills people pay "
               "for, and which they only praise.",
               "Put a little aside on the day money arrives, not on the day it "
               "is left over."),
        role="maker, seller or organiser of something you are truly good at",
        setting="work in which your income follows your own skill",
        drains="fixed roles where a better result changes nothing for you",
    ),
    "dhana_special": YogaWords(
        daily="One ability may stand out so clearly that people introduce you "
              "by it. It can open doors that a certificate would not.",
        cost="A single strong source tempts you to neglect the others. The "
             "gift may also feel so natural that you ask too little for it.",
        helps=("Treat the ability like a craft, with hours, a standard and a "
               "fair price.",
               "Learn one supporting skill, so that the gift is not carried "
               "by itself."),
        role="specialist who is sought out by name",
        setting="a field small enough for one clear talent to be known",
        drains="general posts in which everyone does a bit of everything",
    ),
    "harsha": YogaWords(
        daily="Criticism that keeps others awake may leave you oddly cheerful "
              "by breakfast. In a contest, you often get better as it gets "
              "longer.",
        cost="Someone who does well in a struggle may keep one going after it "
             "has ended.",
        helps=("Choose your contests. Two a year that matter are better than "
               "twenty that do not.",
               "Use the calm you have in an argument to protect somebody who "
               "has less of it."),
        role="negotiator, competitor, auditor or defender of a cause",
        setting="work with real opposition and fair rules",
        drains="sleepy places without a challenge",
    ),
    "sarala": YogaWords(
        daily="The plan collapses at noon, and by one o'clock you may already "
              "have a second one. Others tend to remember how steady your "
              "voice was.",
        cost="If you are known for handling surprises, people bring you their "
             "surprises. Quiet weeks can feel strangely empty.",
        helps=("Write down your method for a bad day. What is instinct for you "
               "may be a lesson for others.",
               "Learn one subject so deeply that a sudden question cannot "
               "shake you."),
        role="researcher, crisis planner, fact finder or project rescuer",
        setting="changing conditions where a cool head is worth a lot",
        drains="jobs in which nothing unexpected may ever happen",
    ),
    "vimala": YogaWords(
        daily="You may be happy with less than people assume, and that gives "
              "you an unusual freedom to say no. A quiet day alone can refill "
              "you better than a feast.",
        cost="Independence can look like distance. People may stop offering "
             "help to someone who never seems to want it.",
        helps=("Keep your fixed costs low on purpose. For you, that tends to "
               "buy freedom, not boredom.",
               "Let somebody do you a favour once a month."),
        role="independent worker, field worker or quiet expert",
        setting="work you can do in your own way, far from the main stage",
        drains="crowded offices that run on appearance",
    ),
    "neecha_bhanga": YogaWords(
        daily="A subject you were teased for at school may be the one people "
              "now ask you about. You tend to know every step of it, because "
              "none came for free.",
        cost="The memory of the weak start can outlive the weakness. You may "
             "still apologise for something you do better than most.",
        helps=("Teach the beginner's version of the thing that was hard for "
               "you. Few people can explain it as well.",
               "Once a year, compare yourself with who you were five years "
               "ago, not with the gifted."),
        role="teacher of beginners, coach or patient craftsperson",
        setting="places that value progress more than early brilliance",
        drains="contests that are decided in the first minute",
    ),
    "budhaditya": YogaWords(
        daily="You may draw the plan on the back of a receipt while the others "
              "are still describing the problem. Your name and your ideas tend "
              "to be mentioned together.",
        cost="It can be hard to hear that an idea is wrong when it feels like "
             "a part of you.",
        helps=("Put your name under what you write. This yoga likes thinking "
               "that is signed.",
               "Ask for a critic before you ask for an audience."),
        role="planner, presenter, author or head of an office",
        setting="a desk with responsibility and a chance to explain",
        drains="work where others present what you have thought out",
    ),
    "chandra_mangal": YogaWords(
        daily="You may feel a good bargain in your stomach before you have "
              "done the sums. When something matters to you, sleep and lunch "
              "can become optional.",
        cost="Feeling and speed together make strong starts and hasty "
             "messages. A mood can end up on a price tag.",
        helps=("Let a night pass between a strong feeling and a big answer.",
               "Do physical work when you are upset. The energy is real and "
               "wants to go somewhere."),
        role="trader, founder of something small, cook or organiser of events",
        setting="hands-on work that you care about personally",
        drains="distant tasks without people or pulse",
    ),
    "sunapha": YogaWords(
        daily="You may have earned your first own money earlier than your "
              "friends, or with an idea nobody gave you. Being paid by your "
              "own effort tends to taste better than a gift.",
        cost="Self-reliance can turn into carrying everything alone, long "
             "after it is needed.",
        helps=("Keep a small account or box that only your own side work "
               "fills.",
               "Ask for help early once, just to learn how it feels."),
        role="self-made earner, freelancer or owner of a small stall or studio",
        setting="work in which your own hands decide the result",
        drains="arrangements that make you wait for someone's permission",
    ),
    "anapha": YogaWords(
        daily="People may take you for calmer and better prepared than you "
              "feel. You tend to have the right clothes, the right words and a "
              "way of leaving before it gets late.",
        cost="Good form can hide what you really want. Others may not notice "
             "when you need something.",
        helps=("Tell one trusted person what you want, in plain words and "
               "without good manners.",
               "Keep some time without any audience. It tends to renew the "
               "poise that people see."),
        role="host, representative, receptionist of ideas or public face",
        setting="contact with guests, clients or visitors in a cared-for place",
        drains="chaos in which nobody has time to be polite",
    ),
    "durudhara": YogaWords(
        daily="When one door closes, somebody may already be holding another. "
              "Help tends to come from two sides that do not know each other.",
        cost="Support from all sides brings wishes from all sides. You may "
             "have to choose whom to thank first.",
        helps=("Introduce the people who support you to one another.",
               "Pass on one favour for each one that you receive. The circle "
               "stays alive that way."),
        role="connector, patron, coordinator or family anchor",
        setting="a network in which giving and taking are both normal",
        drains="lone posts without people on either side",
    ),
    "adhi": YogaWords(
        daily="You may be handed the key, the money box or the microphone "
              "without having asked for it. Groups tend to settle down when "
              "you sit at the head of the table.",
        cost="Being everybody's safe pair of hands can leave little room for "
             "mistakes of your own.",
        helps=("Take charge of one thing and leave the next one to somebody "
               "else.",
               "Ask quiet members of a group first. A trusted head is mostly "
               "a good listener."),
        role="head of a department, trustee, chairperson or minister",
        setting="a group that wants a gentle hand and not a loud one",
        drains="posts where you are blamed but not trusted",
    ),
    "amala": YogaWords(
        daily="Someone may name you to a stranger with the words: you can "
              "rely on them. Your name often travels further than you do.",
        cost="A clean name can make you careful to the point of hiding a "
             "mistake. People forgive an error sooner than a cover.",
        helps=("Do one piece of work each month from which only others gain.",
               "Correct your own mistakes first and openly. It tends to add to "
               "your name."),
        role="public servant, caregiver, reviewer or trusted professional",
        setting="work that visibly does some good for other people",
        drains="places where success needs a dirty trick",
    ),
}

# What two planets tend to do together in a yoga. The keys are in the order
# from the Sun to Saturn. The nature of each planet is that of Brihat Parashara
# Hora Shastra chapter 3; joining two of them is our own wording.
PAIR_WORDS = {
    ("Sun", "Moon"): Meaning(
        "The Sun knows what it wants, and the Moon knows how the room feels. "
        "Together they may give authority with a human face. When they pull "
        "apart, your head and your mood want different things on the same "
        "day.",
        "Decide in the morning, and check the decision with your feelings in "
        "the evening.",
    ),
    ("Sun", "Mars"): Meaning(
        "Two fires share one hearth. Will and energy can move a stuck matter "
        "within a day, and people may follow you because you have already "
        "started walking. The same heat makes it hard to come second.",
        "Pick an aim that is larger than a victory over one person.",
    ),
    ("Sun", "Mercury"): Meaning(
        "Here the one who decides also finds the words. You may be able to "
        "explain a goal so well that others take it for their own. Listening "
        "can get lost between two clever sentences.",
        "Leave three seconds of silence after somebody's last word.",
    ),
    ("Sun", "Jupiter"): Meaning(
        "Purpose meets wisdom in this pair. It often shows as a natural "
        "dignity, and as elders or officials who take you seriously. You may "
        "be sure of being right a little before you are.",
        "Learn from one person who openly disagrees with you.",
    ),
    ("Sun", "Venus"): Meaning(
        "Pride and charm have to share a stage here. It may give a warm style "
        "that people like to look at, in work or in company. A compliment can "
        "weigh too much, and so can its absence.",
        "Do something beautiful that nobody will see.",
    ),
    ("Sun", "Saturn"): Meaning(
        "The king and the servant sit at one table. This can give authority "
        "that is earned by hard work and therefore lasts. Before that, you may "
        "spend years proving something to a person in charge.",
        "Ask yourself whose approval you are still waiting for.",
    ),
    ("Moon", "Mars"): Meaning(
        "Feeling and action are wired together. You tend to protect what you "
        "love without a long discussion, and to work hardest when it is "
        "personal. A hurt may turn into a sharp word before it has been felt.",
        "Walk around the block first, and then talk.",
    ),
    ("Moon", "Mercury"): Meaning(
        "Mood and mind talk to each other all day. It may give a good memory, "
        "easy conversation and a feeling for what people want to hear. At "
        "night the same talk can go on too long.",
        "Write the last thought of the day on paper and leave it there.",
    ),
    ("Moon", "Jupiter"): Meaning(
        "A soft heart finds a wide roof here. People may feel better after an "
        "hour with you and not know why. You can give so freely that your own "
        "cup is the last one to be filled.",
        "Count yourself among the people you look after.",
    ),
    ("Moon", "Venus"): Meaning(
        "Tenderness and taste sit close together. Food, music, fabric or the "
        "tone of a room may be your language. The wish for harmony can make "
        "you agree to things you do not like.",
        "Practise one friendly no each week.",
    ),
    ("Moon", "Saturn"): Meaning(
        "Feelings learn patience in this pair. You may seem older than your "
        "years and be very steady, the one who still calls after the others "
        "have forgotten. Cheerfulness sometimes needs an invitation.",
        "Plan something light with people who make you laugh.",
    ),
    ("Mars", "Mercury"): Meaning(
        "The hand and the brain are fast, and they like to race each other. "
        "It often shows as technical skill, quick answers and a love of "
        "debate. A won argument can cost a good evening.",
        "Use the sharp mind on the problem and the soft voice on the person.",
    ),
    ("Mars", "Jupiter"): Meaning(
        "Courage gets a good cause here. You may stand up for a rule or a "
        "person when others look away, and you tend to have the energy to see "
        "it through. Zeal can outrun the facts.",
        "Check one source more before you go into battle for something.",
    ),
    ("Mars", "Venus"): Meaning(
        "Drive and charm meet, and the result is rarely dull. It may give "
        "creative force, strong attraction and a talent for winning people "
        "over. Wanting something now can make you blind to its price.",
        "Wait one week with anything that you want very much.",
    ),
    ("Mars", "Saturn"): Meaning(
        "One planet presses the pedal while the other presses the brake. Once "
        "they agree on a pace, few pairs can do heavier work. Until then, "
        "effort may come in bursts, followed by frustration.",
        "Work in fixed blocks with real breaks between them.",
    ),
    ("Mercury", "Jupiter"): Meaning(
        "Detail and big picture are held by the same person. You may be able "
        "to take a difficult subject and make it both correct and "
        "understandable. The risk is to know a lot and to decide little.",
        "End every study session with one thing that you are going to do.",
    ),
    ("Mercury", "Venus"): Meaning(
        "Clear thinking comes in good packaging. Writing, design, humour or "
        "polite bargaining may come easily, and people like to work with you. "
        "Pleasant talk can replace the unpleasant point.",
        "Say the difficult sentence first and the friendly one after it.",
    ),
    ("Mercury", "Saturn"): Meaning(
        "A quick mind agrees to be patient. It tends to give solid knowledge, "
        "careful records and an eye for the mistake on page forty. Doubt may "
        "keep good work in the drawer.",
        "Set a date on which the work leaves your desk, finished or not.",
    ),
    ("Jupiter", "Venus"): Meaning(
        "The two great teachers of the old stories meet, one for wisdom and "
        "one for the art of living. It may bring generosity, good company and "
        "fine judgement. Too much of a good thing is the usual cost.",
        "Let one pleasure wait until the work of the day is done.",
    ),
    ("Jupiter", "Saturn"): Meaning(
        "Hope and realism sign the same paper. You may build slowly towards "
        "something large, and people tend to trust plans that come from you. "
        "Between yes and no, you can lose a lot of time.",
        "Give every big plan one small step for this month.",
    ),
    ("Venus", "Saturn"): Meaning(
        "Beauty learns to last. It often shows as patience, good craft and a "
        "taste that does not follow fashion. Affection may be shown by "
        "repairing things more than by saying things.",
        "Say aloud the kind thing that you are only thinking.",
    ),
}

# Where a yoga tends to be seen: the house in which its strongest planet sits.
# The sentence before it names the planet and the house.
STAGE_WORDS = {
    1: "So this gift walks in with you, and people may sense it before you "
       "have done anything.",
    2: "The gift tends to show in how you speak, what you keep and what you "
       "bring to the family table.",
    3: "That is where gifts are trained. It may show in messages, in short "
       "trips, and in the nerve to try once more.",
    4: "It may be best known at home, and strangers hear of it later.",
    5: "It tends to show when you play, study or make something, and less "
       "when you are told to perform.",
    6: "It often appears as problem solving: other people's trouble brings it "
       "out.",
    7: "You may see it most clearly in the eyes of a partner, a client or a "
       "friendly rival.",
    8: "It can stay under the surface for long and come up when plans change.",
    9: "Teachers, journeys and beliefs tend to be its stage, and a mentor may "
       "be the first to notice it.",
    10: "That is the most public place of all, so what it gives may become "
        "what you are known for.",
    11: "Friends and large groups tend to carry it further than you could "
        "carry it alone.",
    12: "It may work best in quiet rooms, far from home or behind the scenes.",
}

# What the lord of an angle and the lord of a trine bring into a Raja yoga.
RAJA_SIDES = {
    1: "you yourself, with your will to begin",
    4: "a settled base and peace of mind",
    5: "ideas, learning and delight",
    7: "partners, clients and the public",
    9: "teachers, trust and good timing",
    10: "work that is seen",
}
DHANA_SIDES = {
    2: "what you keep and how you speak",
    5: "what you create and understand",
    9: "good fortune and wise helpers",
    11: "what comes in through friends and large circles",
}

# How a planet tends to work for its yogas, by its strength. Used for the
# planets that carry the chart.
CARRIER_WORDS = {
    "Sun": {
        "strong": "You may not need to announce who is in charge. Plans that "
                  "bear your name tend to hold.",
        "medium": "Confidence comes to you with the task. Give it a clear duty "
                  "and it usually stands up straight.",
        "weak": "Your light may burn lower in public than in private. Small "
                "responsibilities, one after another, tend to let it grow.",
    },
    "Moon": {
        "strong": "A calm mind is a talent of its own, and it makes all the "
                  "others easier to use.",
        "medium": "Your inner weather changes, as it does for most people. "
                  "Sleep and regular meals do a lot for your gifts.",
        "weak": "Impressions may go deep and stay long. A few people who know "
                "you well can do what a large circle cannot.",
    },
    "Mars": {
        "strong": "There is fuel in the tank. Started things tend to get "
                  "finished, if you picked them yourself.",
        "medium": "Your energy answers to interest. The right goal may wake "
                  "you early, and the wrong one hardly at all.",
        "weak": "Force is not your first tool. Good timing and one brave step "
                "at the right moment may serve you better.",
    },
    "Mercury": {
        "strong": "Learning and explaining tend to be quick and pleasant for "
                  "you. Most other gifts profit when you put them into words.",
        "medium": "Your mind works well with a pencil in the hand. What you "
                  "write down, you tend to keep.",
        "weak": "Words may come later than thoughts. A draft, a list or a "
                "friend who asks good questions can close the gap.",
    },
    "Jupiter": {
        "strong": "Good advice seems to find you, and you often pass it on. "
                  "This widens whatever else the chart gives.",
        "medium": "Your judgement grows with every honest review of what went "
                  "well and what did not.",
        "weak": "Trust in life may have to be learned from experience and not "
                "from speeches. A good teacher is worth a long search.",
    },
    "Venus": {
        "strong": "Grace is close at hand. What you offer tends to be liked "
                  "before it is examined.",
        "medium": "Your taste is sound when you give it time. Hurry is the "
                  "main thing that spoils it.",
        "weak": "Charm may not be your entrance ticket. Sincerity and good "
                "craft usually win the same people a little later.",
    },
    "Saturn": {
        "strong": "You can wait, and that is rarer than cleverness. Long work "
                  "tends to repay you.",
        "medium": "Discipline comes when the reason is good. A clear why makes "
                  "a hard how bearable.",
        "weak": "Routine may slip through your fingers. Short fixed hours and "
                "a patient partner can stand in for iron will.",
    },
}

# What a house with many points offers to a talent.
GROUND_WORDS = {
    1: Meaning("You can lean on your own presence. A new room, a new city or a "
               "first day may cost you less than it costs others.",
               "Go in person where others only send a message."),
    2: Meaning("Building up a store comes naturally, whether it holds savings, "
               "words or recipes. What you collect tends to keep its value.",
               "Choose one collection and look after it well."),
    3: Meaning("Trying again is cheap for you. Skills that need many small "
               "repetitions may grow here faster than you expect.",
               "Take up the skill that rewards daily practice."),
    4: Meaning("Home ground is good ground. A quiet base can give your gifts "
               "the rest they need between two efforts.",
               "Bring the important work to the place where you feel at home."),
    5: Meaning("Ideas take root easily. Study, play and creative work may give "
               "back more than you put in.",
               "Keep a place in the week for work without a purpose."),
    6: Meaning("Daily duties and opponents wear you down less than most. Skill "
               "can grow out of ordinary problems here.",
               "Say yes to the messy task that others step around."),
    7: Meaning("Other people bring out your best. A deal, a duet or a team of "
               "two may go further than solo work.",
               "Find the one partner whose strengths begin where yours end."),
    8: Meaning("You have more footing than most in times of change. Research "
               "and matters that others avoid may open up to you.",
               "Be the one who reads the long document to the end."),
    9: Meaning("Teachers, journeys and chance meetings have room to work. A "
               "step towards higher learning may be met halfway.",
               "Accept the invitation that comes from far away."),
    10: Meaning("The public side of life carries weight well. What you do in "
                "the open may be noticed sooner and remembered longer.",
                "Put finished work where people can see it."),
    11: Meaning("Friends and groups are rich soil. One introduction may do the "
                "work of a hundred applications.",
                "Stay in touch with people when you need nothing from them."),
    12: Meaning("Distance and silence are on your side. Work far from home, or "
                "alone with the door closed, may go remarkably well.",
                "Plan retreats as seriously as you plan meetings."),
}


class FitWords(NamedTuple):
    """Which roles and settings suit one planet."""
    role: str
    setting: str
    drains: str


# For the planets with the most points, after the roles of the yogas.
PLANET_FITS = {
    "Sun": FitWords(
        "the person who signs, opens the meeting and answers for the result",
        "an organisation where your part has a name",
        "tasks in which nobody knows who did what",
    ),
    "Moon": FitWords(
        "the one who welcomes, cooks for, calms or remembers people",
        "a small circle that meets again and again",
        "cold offices with changing faces",
    ),
    "Mars": FitWords(
        "the starter, the fixer or the one who goes in first",
        "a workshop, a field or a project with a finish line",
        "waiting rooms of every kind",
    ),
    "Mercury": FitWords(
        "the one who explains, translates, counts or connects",
        "busy places full of news, texts and questions",
        "work in which talking counts as a disturbance",
    ),
    "Jupiter": FitWords(
        "the guide who gives an honest opinion and the long view",
        "schools, courts, trusts and teams that like to learn",
        "quick deals without a second meeting",
    ),
    "Venus": FitWords(
        "the one who makes a thing, a room or a meeting pleasant",
        "studios, good tables and teams with a kind tone",
        "ugly tools and harsh company",
    ),
    "Saturn": FitWords(
        "the keeper of order, records and promises",
        "long projects where reliability is worth more than charm",
        "places that celebrate only beginnings",
    ),
}

# A combination that is nearly there: what the half of it tends to give.
NEAR_WORDS = {
    "ruchaka": Meaning(
        "Mars has the right sign for Ruchaka, so courage and energy are real. "
        "They may simply show away from the main stage.",
        "Use that energy where you are, without waiting for a bigger role.",
    ),
    "bhadra": Meaning(
        "Mercury has the right sign for Bhadra, so the sharp mind is there. "
        "It may be known to a few people and not to the whole street.",
        "Let your thinking be seen once a month, in print or aloud.",
    ),
    "hamsa": Meaning(
        "Jupiter has the right sign for Hamsa. The fair judgement is yours, "
        "even if people find it only when they come close.",
        "Offer your view before you are asked, at least now and then.",
    ),
    "malavya": Meaning(
        "Venus has the right sign for Malavya. Taste and warmth are real gifts "
        "here, though they may bloom in private.",
        "Open your home or your sketchbook to a few more people.",
    ),
    "sasa": Meaning(
        "Saturn has the right sign for Sasa. Patience and order are yours, "
        "and they may serve one corner of life instead of all of it.",
        "Carry one habit that works well into another part of life.",
    ),
    "gajakesari": Meaning(
        "Jupiter holds the right place, and one of the other conditions is "
        "open. Good counsel may come from you in the right company, and less "
        "by itself.",
        "Seek out kind, well-read people. They tend to lend what is missing.",
    ),
    "adhi": Meaning(
        "Two of the three kind planets stand where Adhi wants them. People may "
        "trust you with part of a task and keep the last key themselves.",
        "Ask for the whole responsibility once you have carried the half.",
    ),
    "amala": Meaning(
        "Kind planets hold the 10th place, and one harsh planet sits with "
        "them. The good name is possible, though it may have to be explained "
        "now and then.",
        "Answer criticism of your work with the facts and a calm voice.",
    ),
    "durudhara": Meaning(
        "One side of the Moon is guarded and the other is open. Support may "
        "come reliably from one direction, and you fill the other yourself.",
        "Build the missing side on purpose, with one new dependable contact.",
    ),
    "raja_house": Meaning(
        "The two right planets have met, in a house that the verse does not "
        "count. Effort and chance know each other, though they may meet "
        "away from public view.",
        "Finish something with this pair in mind, and then carry it outside.",
    ),
    "raja_look": Meaning(
        "One lord looks at the other, and the look is not returned. It may "
        "feel like a chance you can see clearly and have to walk up to.",
        "Take the first step yourself. Here it tends to count double.",
    ),
    "dhana": Meaning(
        "The right two lords face each other across the chart instead of "
        "sharing a sign. Talent and income may know of each other and still "
        "need an introduction.",
        "Name a fair price once for something you usually do for free.",
    ),
    "dhana_special": Meaning(
        "The main planet is at home in the right house, and all but one of its "
        "helpers are in place. The talent may be plain to see while its way "
        "to an income still has a gap.",
        "Look for a partner who brings the one skill that you lack.",
    ),
    "budhaditya": Meaning(
        "Mercury stands close to the Sun, on the other side of a sign border. "
        "Thinking and will are neighbours here, not one household, so you may "
        "judge your own ideas more coolly than others do.",
        "Give a new idea a day to cool, and then stand behind it fully.",
    ),
    "chandra_mangal": Meaning(
        "The Moon and Mars face each other instead of sharing a sign. Some "
        "modern authors already count this. Feeling and drive may take turns "
        "in you and not act at once.",
        "Plan with the cool head and start with the warm one.",
    ),
}

# The gift of each planet in a word or two, for the drawing in "Fits best
# with". Mars is "taking action", because "acting" read as a career on stage.
GIFTS = {
    "Sun": "leading", "Moon": "caring", "Mars": "taking action",
    "Mercury": "explaining", "Jupiter": "guiding", "Venus": "designing",
    "Saturn": "organising",
}

# The gift of each kind of yoga in a few plain words. It begins a sentence
# such as "Taste and a gift for making people welcome shows first in your
# 10th house", and it stands in the table "Your yogas at a glance". The words
# carry the "shows" text of YOGA_TYPES in vama/yogas.py in short form.
THEMES = {
    "gajakesari": "trusted counsel that others come back for",
    "ruchaka": "courage and practical energy",
    "bhadra": "a quick and exact mind",
    "hamsa": "fair judgement and a teacher's patience",
    "malavya": "taste and a gift for making people welcome",
    "sasa": "patience and staying power",
    "raja": "a chance to rise where effort meets opportunity",
    "raja_weaker": "a rise that comes by a less direct road",
    "yogakaraka": "the double work of one helpful planet",
    "dhana": "a link between your skills and your income",
    "dhana_special": "one clear ability that can earn",
    "harsha": "calm in contests and a habit of outlasting rivals",
    "sarala": "a steady head when plans change",
    "vimala": "simple living and freedom to choose your own work",
    "neecha_bhanga": "a slow start that becomes a strength",
    "budhaditya": "skill in planning and explaining",
    "chandra_mangal": "a drive to sell or build that has feeling behind it",
    "sunapha": "self-reliance and income from your own effort",
    "anapha": "poise and care in how you present yourself",
    "durudhara": "support that comes from more than one side",
    "adhi": "being trusted with the charge of a group",
    "amala": "a clean name that people trust",
}

# For a reader under 26: one way to use each kind of yoga while studying. It
# stands on the cards of "Fits best with", under "In your studies".
STUDY_LINES = {
    "gajakesari": "Be the classmate who settles a question, and write the "
                  "answer down",
    "ruchaka": "Lead the practical part of a group project or a team",
    "bhadra": "Edit the class notes or the college magazine",
    "hamsa": "Tutor a junior in the subject you know best",
    "malavya": "Design the posters, the stage or the look of a college event",
    "sasa": "Carry the long project that others drop after a week",
    "raja": "Take charge of a club or a college event",
    "raja_weaker": "Take over a club or a project that needs repair",
    "yogakaraka": "Give the subject of this planet a fixed hour each week",
    "dhana": "Try one skill as small paid work, such as tutoring",
    "dhana_special": "Practise your best subject to a standard others can see",
    "harsha": "Join a debate, a moot court or a contest with fair rules",
    "sarala": "Research one hard topic to the end, for a paper or a contest",
    "vimala": "Choose a project that you can do in your own way",
    "neecha_bhanga": "Help beginners in the subject that was once hard for you",
    "budhaditya": "Present the group's work, and put your name on it",
    "chandra_mangal": "Organise a stall, a college fest or a small venture",
    "sunapha": "Earn a first small fee with a skill of your own",
    "anapha": "Represent your class or club to visitors",
    "durudhara": "Connect two clubs or groups that could help each other",
    "adhi": "Accept the post of class representative or club head",
    "amala": "Give time to a service club or a cause that helps others",
}
PLANET_STUDY_LINES = {
    "Sun": "Lead a club or a project and sign the result",
    "Moon": "Look after newcomers in a club or a hostel",
    "Mars": "Start the project that nobody else starts",
    "Mercury": "Explain, translate or keep the notes for your group",
    "Jupiter": "Guide juniors, and ask seniors for their view",
    "Venus": "Make an event or a room pleasant for everyone",
    "Saturn": "Keep the schedule and the records of a group",
}

# What a running dasha period gives a yoga that it wakes. It goes on after
# "In your Jupiter antardasha this gift has". Our own wording of the planet
# roles in topics/yogas.py (ROLES); the dasha rule is that of vama/yogas.py.
DASHA_STAGES = {
    "Sun": "a stage where it is seen",
    "Moon": "a stage among people who need it",
    "Mars": "a stage of contests and quick starts",
    "Mercury": "a stage of practice and exchange",
    "Jupiter": "a teacher's stage",
    "Venus": "a pleasant stage with goodwill around it",
    "Saturn": "a slow stage on which it becomes a craft",
    "Rahu": "an unusual and larger stage",
    "Ketu": "a quiet stage where depth counts more than show",
}

# The points of the house where a yoga shows first (sarvashtakavarga), by the
# levels of vama/ashtakavarga.py (Phaladeepika 24.37). They go on after "has
# N points on the old count of helpful points, ".
GROUND_LEVELS = {
    "strong": "above the average of 28, so effort there tends to be repaid "
              "readily",
    "average": "close to the average of 28, so effort and result there tend "
               "to match",
    "needs more effort": "below the average of 28, so this gift may need "
                         "more patience there",
}

# For a planet that a Neecha Bhanga yoga lifts: the first sentence of its
# sign text in the shared planet chapter (vama/meanings/planet_in_sign.py)
# says "debilitated". In this report that sentence is replaced by one of
# these, so that the planet section does not contradict the Neecha Bhanga
# section. The rest of the sign text stays.
LIFTED_OPENINGS = {
    "Sun": "Confidence here is built with care and grows with use.",
    "Moon": "Feelings run deep here and take time to settle.",
    "Mars": "Effort here often finds its way around moods.",
    "Mercury": "Facts and figures reward a second look here.",
    "Jupiter": "Hope here tends to be careful and is earned by effort.",
    "Venus": "Ease in enjoyment tends to grow with practice here.",
    "Saturn": "Saturn's slow pace meets a sign that wants everything now.",
}

# For a reader under 26 (YOUNG_AGE in yogas.py): phrases of the shared
# meaning tables that speak only to a working adult, and the words that
# also fit a student. They are swapped in the shared chapters of this
# report, in this order. Our own wording, no rule of astrology.
YOUNG_SWAPS = (
    ("Your position may come under review, sometimes simply because the "
     "work around you is being rearranged.",
     "Your place in a course or a team may be rearranged, sometimes simply "
     "because the work around you is changing."),
    ("people who knew you before your career",
     "people who knew you before your studies and work"),
    ("A slow month in your career", "A slow month in your studies or work"),
    ("Colleagues tend to lean on you",
     "Classmates or colleagues tend to lean on you"),
    ("a new position or a wider circle", "a new role or a wider circle"),
    ("a friendly office matters almost as much as the salary",
     "a friendly place to study or work matters a great deal"),
    ("whatever hours the job leaves over",
     "whatever hours studies or work leave over"),
    ("doing your job with style", "doing your work with style"),
    ("refusing a nice colleague", "refusing a nice classmate or colleague"),
    ("colleagues can end up as opponents",
     "classmates or colleagues can end up as opponents"),
    ("a patient colleague to finish it", "a patient partner to finish it"),
    ("a boss with a title but no skill",
     "a senior with a title but no skill"),
    (" your career", " your studies or work"),
)

# The person who brings what the chart has least of. A modern method of ours.
PARTNER_WORDS = {
    "Sun": Meaning(
        "Look for someone who likes to stand in front and take the decision. "
        "You may be relieved to let them open the meeting, and they may be "
        "relieved that somebody else has prepared it.",
        "Agree at the start who speaks for both of you.",
    ),
    "Moon": Meaning(
        "Look for someone who notices how people feel before they say it. They "
        "can tell you why a good plan was received coolly, and you can give "
        "their kindness a plan.",
        "Ask them after each meeting what they felt in the room.",
    ),
    "Mars": Meaning(
        "Look for someone who starts. Their push may feel rough for a week and "
        "useful for a year, because your ideas get out of the door.",
        "Let them set the first date, and set the second one yourself.",
    ),
    "Mercury": Meaning(
        "Look for someone with a quick pen and a quick calculator. They may "
        "put into three lines what you have carried around for months.",
        "Tell them your thought aloud and let them write it down.",
    ),
    "Jupiter": Meaning(
        "Look for someone with the long view, perhaps older, perhaps only "
        "calmer. They may ask the question about meaning that the daily work "
        "leaves no time for.",
        "Meet them four times a year, with one honest question each time.",
    ),
    "Venus": Meaning(
        "Look for someone who makes things pleasant: the words, the look, the "
        "welcome. Your substance and their polish can belong to one piece of "
        "work.",
        "Show them the draft early, while there is time to make it beautiful.",
    ),
    "Saturn": Meaning(
        "Look for someone who keeps lists and promises. They may seem slow at "
        "first, and later you find that everything you began together is "
        "finished.",
        "Give them the calendar and keep your word about the dates.",
    ),
}
