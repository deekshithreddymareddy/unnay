"""The twelve signs: as lagna, as Moon sign, as D9 and D10 lagna, on a house.

The lagna texts follow the direction of Phaladeepika 9.1-12 and Saravali 48.
The Moon texts follow Saravali 23 and say what calms and what unsettles the
mind. Phaladeepika 9.13 reads a sign in the same way for lagna and Moon.

The old texts have no such list for the lagna of the navamsa (D9) and the
dashamsa (D10). Those lines carry the nature of the sign over to partnership
and to work, as astrologers commonly do today.
"""

from typing import NamedTuple


class Sign(NamedTuple):
    """What one sign tends to mean in five places of a chart."""
    lagna: str  # as the rising sign: how you meet life and come across
    moon: str  # as the Moon sign: what calms and what unsettles the mind
    d9_lagna: str  # as navamsa lagna: in a close partnership, with the years
    d10_lagna: str  # as dashamsa lagna: the working style others see
    style: str  # goes on after "matters here tend to move in a way that is"


SIGN_MEANINGS = {
    "Aries": Sign(
        lagna=(
            "Life finds you on your feet, usually halfway to the door. A plan "
            "is half begun before others have sat down to discuss it, and "
            "waiting in a queue can feel like hard work. People often find "
            "you direct, brisk and honest, now and then a little sharp. Your "
            "gift is courage at the start. The cost shows later, when the "
            "first heat has gone and a newer idea pulls you away. Short goals "
            "with a clear finish usually suit you."
        ),
        moon=(
            "Your mind settles when there is something to do. A worry grows "
            "louder while you sit still, and one finished chore can shrink it "
            "again. Slow answers and being talked down to may upset you most, "
            "because self-respect matters so much to you. Anger often arrives "
            "quickly and leaves just as quickly."
        ),
        d9_lagna=(
            "In a close bond you tend to say what you want and to make the "
            "first move, even after a quarrel. Learning to wait for the other "
            "person's pace may take years. With age, the same boldness often "
            "turns into standing up for your partner."
        ),
        d10_lagna=(
            "At work people may know you as the one who starts. You often do "
            "well with a fresh project, a target and freedom to decide. Long "
            "approval chains can make you curt, so colleagues tend to see "
            "your speed before your kindness."
        ),
        style="quick and bold, with a strong start and less patience later",
    ),
    "Taurus": Sign(
        lagna=(
            "There is something settled about you. You often take your time, "
            "eat well, choose things that last and put a little aside from an "
            "early age. Hardship that would shake others may find you still "
            "standing, doing the next job. The other side is a dislike of "
            "being hurried or moved, and a temper that is slow to come but "
            "heavy when it does. Old texts say this sign enjoys its middle "
            "and later years most."
        ),
        moon=(
            "Familiar comforts can calm you: good food, soft clothes, the "
            "same chair, money kept aside. Sudden changes of plan tend to "
            "disturb you more than hard work does. You forgive a lot, yet a "
            "worry about security may stay for weeks behind a quiet face "
            "until something solid, such as a paid bill, puts it to rest."
        ),
        d9_lagna=(
            "Loyalty here is shown in practical ways, such as cooking, "
            "repairing, saving and staying. You may grow more affectionate as "
            "the years pass and trust becomes habit. The thing to watch is "
            "holding on to an opinion simply because it is yours."
        ),
        d10_lagna=(
            "Colleagues tend to see a steady pair of hands. You may build a "
            "name through quality, reliability and good sense about costs "
            "rather than through noise. New methods often meet your doubt "
            "first, and your full support once they have proved useful."
        ),
        style=(
            "slow and steady, with lasting results once something has settled"
        ),
    ),
    "Gemini": Sign(
        lagna=(
            "Conversation is your front door. You often notice what a person "
            "is thinking before they say it, and a joke or a quick question "
            "breaks the ice. Music, books, news and several hobbies may "
            "compete for the same evening. Even people who disagree with you "
            "can find you pleasant. So wide a range has a cost. A subject may "
            "be dropped just as it becomes difficult, and a small promise can "
            "slip out of sight behind the next one."
        ),
        moon=(
            "Talking is how you find out what you feel. A chat with a friend, "
            "a page of notes or a new topic tends to lighten your mood. "
            "Silence after a quarrel, dull routine and too many open messages "
            "can make your thoughts run in circles, often late in the evening "
            "when the house is quiet."
        ),
        d9_lagna=(
            "A partner who is also good company often suits you best. Shared "
            "jokes and long talks can hold the bond together better than "
            "grand gestures. Over the years you may learn to stay with a "
            "serious subject instead of changing it."
        ),
        d10_lagna=(
            "Your public style is likely to be talkative, well informed and "
            "handy with words, figures or tools. You may hold two roles or "
            "link two teams. People value your quick reply, though some may "
            "wait for the slower follow-up."
        ),
        style=(
            "lively and changeable, with many messages and more than one "
            "option"
        ),
    ),
    "Cancer": Sign(
        lagna=(
            "You usually sense the mood of a room before you have said a "
            "word. Friends often gather around you, and a home that feels "
            "right can matter more than a grand address. Like the crab of "
            "this sign, you may walk around a problem and reach it from the "
            "side. Shyness at first hides a lot of endurance. Once hurt, "
            "though, you can close the shell and hold on stubbornly, while "
            "others wonder what went wrong."
        ),
        moon=(
            "The Moon is at home here, so feelings come and go like a tide. "
            "Your own kitchen, old friends and being near water tend to "
            "soothe you. A cold tone or a forgotten birthday can stay with "
            "you for days. Care given without thanks may tire you, even when "
            "you say it is nothing."
        ),
        d9_lagna=(
            "Closeness means shelter to you. You may remember small dates, "
            "guard private matters and make a shared place feel lived in. As "
            "you mature, it often becomes easier to say that you are hurt "
            "rather than go quiet and hope it is noticed."
        ),
        d10_lagna=(
            "In public work you tend to look after people: clients, guests, "
            "learners or a team that feels like a family. Remembering a name "
            "and the story behind it often wins you trust. Criticism in front "
            "of others may sting longer than it was meant to."
        ),
        style=(
            "protective and personal, rising and falling with the mood at "
            "home"
        ),
    ),
    "Leo": Sign(
        lagna=(
            "People tend to notice when you arrive, even if you speak little. "
            "You like to stand by your word, your family and your few chosen "
            "friends, and you often carry a duty without complaint if it is "
            "respected. Open places, hills and some time alone can restore "
            "you. Small slights are the weak spot. A careless remark may heat "
            "you more than a real problem, and asking for help can feel like "
            "stepping down."
        ),
        moon=(
            "A sincere word of thanks can feed you like a warm meal. When "
            "somebody sees your effort, you grow generous and playful. Being "
            "ignored, compared or corrected before others tends to hurt, "
            "though pride may cover it with a joke or a cool silence. An "
            "afternoon outdoors, or doing something with your own signature "
            "on it, often brings your good humour back."
        ),
        d9_lagna=(
            "Pride and love go together here, and you may defend a partner "
            "before others without a second thought. Praise at home can "
            "matter more to you than praise outside. Maturity often brings a "
            "gentler strength, one that lets the other person be right "
            "without feeling smaller."
        ),
        d10_lagna=(
            "Responsibility tends to suit you, and people may look to you "
            "when nobody else decides. You often do your best work when your "
            "name is on it. The risk is a one-person show. Naming the others "
            "who helped can win you more loyalty than a fine speech."
        ),
        style="proud and visible, with one clear person in the lead",
    ),
    "Virgo": Sign(
        lagna=(
            "Modest at first, you often watch before you speak, and then say "
            "something kind and exact. The missing comma, the loose screw and "
            "the tired face across the table seldom escape you. Others may "
            "trust you with their houses, papers or money, because you treat "
            "them with care. Study and teaching suit this rising sign. Its "
            "burden is the inner examiner, who can mark your own work too "
            "strictly and turn a small flaw into a long evening."
        ),
        moon=(
            "Order calms you. A cleared desk, a list or a useful task for "
            "someone else can quiet a busy head. Vague instructions, mess and "
            "the feeling of having made a mistake tend to keep you awake. "
            "Your mind likes to solve feelings, so it may take a while to "
            "simply have one."
        ),
        d9_lagna=(
            "Affection often looks like help: a form filled in, a lunch "
            "packed, a habit quietly improved. A partner may read advice as "
            "criticism. With time you tend to learn which small faults can be "
            "left alone, and the house grows lighter."
        ),
        d10_lagna=(
            "Careful work is your calling card. You may be the person who "
            "checks, explains, trains or repairs the process that everyone "
            "complains about. Because you rarely advertise it, credit can go "
            "elsewhere unless your results are written down."
        ),
        style="careful and orderly, improved in many small corrections",
    ),
    "Libra": Sign(
        lagna=(
            "You often hear both sides, even when one of them is your own. "
            "Trade, settling arguments and making guests feel welcome tend to "
            "come naturally. You may like to move about, and your income or "
            "plans can swing up and down before they find a level. Fairness "
            "is your strong point, and you can be surprisingly firm about it. "
            "Choosing between two good options, however, may take you longer "
            "than doing the work."
        ),
        moon=(
            "Pleasant surroundings and fair treatment can settle your mind. "
            "You tend to pick up tension between other people and may feel it "
            "is your job to mend it. Loud scenes, rude words and forced "
            "choices can upset you for hours. Company helps, though you "
            "sometimes agree first and discover your real wish later."
        ),
        d9_lagna=(
            "Partnership is the natural setting of this sign. Asking, sharing "
            "and adjusting tend to come easily, and you like a decision to "
            "carry two names. As you grow older, you may dare to disagree "
            "sooner, and the peace that follows is often more real."
        ),
        d10_lagna=(
            "You may be valued as the person who can talk to everybody. "
            "Negotiation, design, client work and advice tend to suit your "
            "manner. The public sees tact, while your team may sometimes wait "
            "for a plain yes or no."
        ),
        style=(
            "polite and fair, settled by talks and agreements between two "
            "sides"
        ),
    ),
    "Scorpio": Sign(
        lagna=(
            "Little shows on your face, while you may notice nearly "
            "everything. Once you decide on something, you often go on after "
            "others have gone home, and a crisis can make you calmer. Friends "
            "know your dry humour, your generosity and a loyalty that is slow "
            "to give. You may have learnt early to rely on yourself. Trust is "
            "the harder lesson: a broken promise can be kept on file for "
            "years, and a quarrel may go on inside you long after it has "
            "ended."
        ),
        moon=(
            "Privacy is your resting place. You tend to calm down by thinking "
            "a matter through alone, or with the one person who keeps "
            "secrets. Half-truths disturb you more than bad news. Feelings "
            "may run strong under a still surface, and suspicion can fill the "
            "gaps that a simple question would have closed."
        ),
        d9_lagna=(
            "Halfway closeness rarely interests you. You may test a person "
            "quietly, then stand by them through difficult seasons. The years "
            "often teach this sign to loosen its grip, to ask openly and to "
            "let an old hurt become an old story."
        ),
        d10_lagna=(
            "Your working style tends to be private, determined and hard to "
            "distract. Research, repair, security or rescue jobs may land on "
            "your desk. People often respect you before they know you, so a "
            "little openness can go a long way."
        ),
        style=(
            "intense and private, with long quiet phases before a thorough "
            "change"
        ),
    ),
    "Sagittarius": Sign(
        lagna=(
            "You like a road, a purpose and an honest talk. Words tend to "
            "come easily to you, and people often turn to you for advice or "
            "encouragement. You usually prefer work that is truly your own, "
            "and you may speak frankly even to powerful people. Pressure "
            "hardly moves you, while kindness can win you in a minute. The "
            "price of so much openness is a blunt sentence now and then, or a "
            "promise larger than the week."
        ),
        moon=(
            "Hope is what keeps you light. A trip, a good teacher, a book "
            "with big ideas or simply an open view tends to lift your "
            "spirits. Narrow rules and petty talk can make you restless. When "
            "sad, you may explain the feeling away with a wise saying, "
            "although a patient listener would often do more."
        ),
        d9_lagna=(
            "You tend to choose a person who holds the same beliefs and still "
            "leaves you room to roam. Learning or travelling together can "
            "keep the bond young. Later in life you may become a generous "
            "guide at home, provided advice waits until it is asked for."
        ),
        d10_lagna=(
            "In your profession you may come across as a teacher, adviser or "
            "cheerful leader with a wide view. Principles matter to you more "
            "than titles. Daily paperwork can lag behind your vision, and a "
            "careful colleague is often worth a lot."
        ),
        style="open and hopeful, guided by a belief and a wide view",
    ),
    "Capricorn": Sign(
        lagna=(
            "You often seem older than your years when young, and younger "
            "when old. A task you have accepted tends to get done, step by "
            "step, with few words about it. You may respect rank, rules and "
            "people who have earned their place. Behind the sober front there "
            "is often a love of music, craft or long walks. Heavy days can "
            "bring a slow, unwilling mood, and you may carry duties that "
            "nobody actually asked you to carry."
        ),
        moon=(
            "Your feelings like a plan. Knowing what comes next, finishing a "
            "duty or speaking with an older friend tends to steady you. "
            "Idleness and open questions about the future can weigh on your "
            "mind. You may look cool while you are only being careful, and "
            "praise is something you rarely ask for but quietly keep."
        ),
        d9_lagna=(
            "Commitment is a serious matter here. You may open up late, yet "
            "what you promise is usually meant for the long run. Warmth tends "
            "to grow with age, especially when free evenings get a fixed "
            "place in your diary, as work does."
        ),
        d10_lagna=(
            "This is a climber's sign in the chart of work. You may start on "
            "a low step, learn how the place really runs and rise by being "
            "dependable. Seniors often trust you early, while juniors can "
            "miss a kind word beside the deadline."
        ),
        style="serious and patient, built step by step with respect for rules",
    ),
    "Aquarius": Sign(
        lagna=(
            "Even inside a group you love, you tend to stand a little apart. "
            "Friends may come from very different worlds, and an unusual idea "
            "often interests you more than a popular one. You can walk a long "
            "road for something you believe in. Money and recognition may "
            "come in waves, with thin and full seasons. Because you keep your "
            "troubles to yourself, people can take your distance for coolness "
            "when you are only thinking."
        ),
        moon=(
            "Space is what your mind asks for. Time with a hobby, a machine, "
            "a cause or a friend who makes no demands tends to soothe you. "
            "Crowded emotions and pressure to fit in can make you withdraw. "
            "You may understand a feeling quite well from outside and need a "
            "day or two before you can be inside it."
        ),
        d9_lagna=(
            "Friendship tends to be the floor on which your partnership "
            "stands. You may want equal rights, separate interests and "
            "freedom from fixed roles. With the years, showing up for small "
            "ordinary moments can mean more to the other person than your "
            "clever solutions."
        ),
        d10_lagna=(
            "Systems, networks and work that serves many people tend to draw "
            "you. Others may see an independent thinker who questions the old "
            "way of doing things. Results often come through a team, though "
            "you like to choose your own method."
        ),
        style=(
            "independent and unusual, with uneven stretches and help from "
            "groups"
        ),
    ),
    "Pisces": Sign(
        lagna=(
            "A gentle manner often goes before you. You tend to remember a "
            "kindness for years, and people may tell you things they tell "
            "nobody else. Poetry, music, study and places near water can feed "
            "you. There is more courage in you than the soft voice suggests. "
            "Limits are the difficult part: your time, money and sympathy may "
            "flow out before you notice, and a hard fact can be left waiting "
            "outside the door."
        ),
        moon=(
            "You soak up the mood around you as cloth takes up water. Music, "
            "a silent hour and a good story tend to rinse it out again. Harsh "
            "voices and crowded days may leave you tired without a clear "
            "reason. It can help you to ask whether a sadness is yours or "
            "somebody else's."
        ),
        d9_lagna=(
            "You tend to forgive early and to see the best version of the "
            "other person, at times a better one than is there. The years "
            "often give you clearer eyes. Saying what you need, instead of "
            "hoping it is guessed, can protect your tender side."
        ),
        d10_lagna=(
            "Your public work may have an artistic, gentle or helpful touch. "
            "You often sense what a client means before it is said. Kindness "
            "can also fill your day with unpaid extras, so fixed hours and "
            "written agreements tend to protect your best work."
        ),
        style="gentle and imaginative, with soft edges and unclear limits",
    ),
}
