"""What a planet's change of house tends to bring for work and money, in the
words of the month cards.

The shared table (vama/meanings/transits.py, PASSING) speaks about work,
money, love and home alike, and a book on work keeps only its lines on work
and money (sentence_tags.fits). For eight places of the Sun, Mercury, Venus
and Mars a card said only "its work turns to home and property", and for
Jupiter and Saturn it said so in every house. These lines say what that
house means for work, and they give Jupiter and Saturn a line for each
house.

They are our own words, after the usual meaning of the house and the nature
of the planet. Jupiter aspects the 5th, 7th and 9th house from its own, and
Saturn the 3rd, 7th and 10th (Brihat Parashara Hora Shastra, chapter 26), so
the lines name the houses from which each of them looks at the 10th. The
career book gives half a point for that look. Nothing here promises a job, a
raise or a gain.
"""

TENTH = "and it looks at your 10th house of work from here"

WORK_PASSING = {
    "Sun": {
        4: (
            "the base behind your work comes into view: your desk, your "
            "team and the hours at home"
        ),
        5: (
            "pride in ideas and in what you have learned, a good moment "
            "to show a piece of your own work"
        ),
    },
    "Mercury": {
        4: (
            "paperwork, records and plans made at your desk, with talks "
            "about where you work from"
        ),
    },
    "Venus": {
        4: (
            "a pleasant place to work counts for more, and small comforts "
            "at your desk lift the mood"
        ),
        5: (
            "ideas come with a light touch, which suits a pitch, a design "
            "or learning for pleasure"
        ),
        7: (
            "goodwill with clients and partners, a kind season for talks "
            "in which both sides gain"
        ),
        12: (
            "pleasant contacts at a distance, and some spending on comfort "
            "that is worth watching"
        ),
    },
    "Mars": {
        4: (
            "energy for clearing your base: the desk, the files and what "
            "has been put off at home"
        ),
    },
    "Jupiter": {
        1: (
            "more confidence in how you present yourself, and people may "
            "trust your judgement more"
        ),
        2: f"income and the weight of your word are its themes, {TENTH}",
        3: (
            "effort, courses and new skills are its themes here, and "
            "messages may find a kinder ear"
        ),
        4: (
            "a steadier base for work, such as a better desk, team or home "
            f"office, {TENTH}"
        ),
        5: (
            "study, advice and ideas are its themes here, and what you "
            "learn now may count later"
        ),
        6: (
            "more daily work and more help with it, as routines and "
            f"colleagues gain, {TENTH}"
        ),
        7: (
            "clients, partners and agreements are its themes here, and "
            "good work may come through other people"
        ),
        8: (
            "shared money, reviews and research come up, and work done "
            "quietly builds trust"
        ),
        9: "teachers, seniors and higher learning stand behind your plans",
        10: (
            "it passes through your house of career itself, where growth "
            "in role and name is the classical theme"
        ),
        11: (
            "gains, networks and the fruit of earlier effort are the "
            "classical themes here"
        ),
        12: (
            "work far from home or behind the scenes grows, and more goes "
            "out for learning and travel"
        ),
    },
    "Saturn": {
        1: (
            "a serious season of taking responsibility for your own path, "
            f"{TENTH}"
        ),
        2: (
            "income asks for order: plain accounts, steady saving and "
            "careful words"
        ),
        3: (
            "steady effort and practice count, and skills built slowly now "
            "tend to last"
        ),
        4: (
            "duties around your base grow, and a settled place to work "
            f"from matters, {TENTH}"
        ),
        5: (
            "ideas and study are tested for staying power, so one course "
            "finished counts for more than three begun"
        ),
        6: (
            "long, steady work on routines and backlog, where patience "
            "tends to be rewarded"
        ),
        7: (
            "agreements and clients ask for patience, clear terms and "
            "promises kept"
        ),
        8: (
            "slow changes in shared money and in how work is organised, "
            f"{TENTH}"
        ),
        9: (
            "advice from elders comes with duties, and long study or "
            "training moves in steady steps"
        ),
        10: (
            "it passes through your house of career itself: more duty and "
            "more weight, with results that come slowly and tend to last"
        ),
        11: (
            "gains come through patience, older contacts and work in "
            "large groups"
        ),
        12: (
            "work behind the scenes or far away asks for patience, and "
            "costs are worth watching"
        ),
    },
}
