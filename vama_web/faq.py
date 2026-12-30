"""The questions and answers on the first page.

The same list is used for the page and for the data that search engines read,
so the two can never say different things.
"""

from .cleanup import KEEP_DAYS


def ai_answer(ai_writes: bool) -> str:
    """Takes whether the AI step is on. Gives the answer about AI."""
    if ai_writes:
        return (
            "The chart, the scores and the dates are calculated by a program, "
            "never by AI. In a paid report an AI service then rewrites the "
            "standard text in warmer words. It gets chart facts only, not your "
            "name, birth date, time or place. A program compares the figures, "
            "dates, houses and planets in it with our own text, and the report "
            "says which parts AI wrote. No program catches every mistake, so "
            "the calculated facts are printed below the text."
        )
    return (
        "Not at the moment. A program calculates the chart, the scores and the "
        "dates, and puts them into standard sentences. No AI service is "
        "connected. If that changes, every report will say which parts AI "
        "wrote."
    )


def questions_and_answers(ai_writes: bool, sales_on: bool) -> list[dict]:
    """Takes what is switched on. Gives the questions in the order shown.

    "link" is the name of the page that says more, and "link_text" its label.
    """
    questions = [
        {
            "question": "How accurate is it?",
            "answer": (
                "The planet positions come from Swiss Ephemeris, a precise "
                "astronomy library that many astrology programs use. We also "
                "compared 400 random charts with PyJHora, other software that "
                "follows the method of Jagannatha Hora: the signs, D9, D10, "
                "ashtakavarga points and mahadasha dates were all the same. "
                "What the positions mean is tradition, not measurement. "
                "Astrology is not a science, so read it for reflection."
            ),
            "link": "method", "link_text": "See how we calculate",
        },
        {
            # The birth form links to this one.
            "id": "birth-time",
            "question": "What if I do not know my exact birth time?",
            "answer": (
                "If you are off by less than an hour, the Moon sign, the birth "
                "star and the signs of the planets are usually still right. "
                "The lagna changes about every two hours, and all houses "
                "change with it. Dasha dates can move by months. If you know "
                "only the date, the birth star is not certain either, because "
                "it changes about once a day. Your kundli page shows "
                "how many minutes your time may be wrong before the lagna, the "
                "Moon sign or the birth star changes."
            ),
            "link": "no_birth_time",
            "link_text": "See what your birth date shows without a time",
        },
        {
            "question": "What happens to my birth details?",
            "answer": (
                "They are saved so that your private link keeps working. A "
                f"free kundli is deleted after {KEEP_DAYS} days, unless you "
                "start an order for it. There is no sign-up, no advertising "
                "on the site and no visitor tracking, and we do not sell "
                "details."
            ),
            "link": "privacy", "link_text": "Read the privacy page",
        },
        {
            "question": "May I enter my partner's birth details?",
            "answer": (
                "Only if your partner agrees. Two reports compare two charts, "
                "and both ask you to confirm the permission. The details are "
                "stored only with your order and are never sent to an AI "
                "service. A score is a traditional summary and no reason to "
                "pressure or reject anyone."
            ),
            "link": "terms", "link_text": "Read the terms",
        },
        {
            "question": "What will you not predict?",
            "answer": (
                "We have no reports about loyalty, illness, operations, length "
                "of life or children, and none about shares, crypto or loans. "
                "Those questions belong to the people you trust, to doctors "
                "and to qualified advisers. We also sell no gemstones, no "
                "pujas and no other paid remedy."
            ),
            "link": "terms", "link_text": "See what we do not sell",
        },
        {
            "question": "What does a paid report tell me?",
            "answer": (
                "The answer comes first: a box at the top gives your result, "
                "such as a time, a score or what your chart leans towards. "
                "Then come the reasons: what we found in your chart or "
                "numbers, and the rule behind it. It is a tendency, not a "
                "promise. The samples are complete, so you can see all of it "
                "first."
            ),
            "link": "sample_report", "link_text": "Read a sample",
        },
        {
            "question": "Are there remedies in the reports?",
            "answer": (
                "Yes, simple ones that cost little or nothing. Every paid "
                "report has a short chapter for up to four planets, picked "
                "from your own chart: a mantra, some food to give away, a "
                "temple and a kind act. The free kundli has one or two short "
                "ones. They follow the old books, and nobody can promise a "
                "result. We name no gemstones, no paid pujas and no fasting."
            ),
            "link": "method", "link_text": "See where they come from",
        },
        {
            "question": "Can I get my money back?",
            "answer": (
                "Yes, in full, if we cannot deliver your report, if you paid "
                "twice, or if it was made for other birth details than the "
                "ones on your order page. A report is made for you straight "
                "after you pay, so there is no refund for a change of mind. "
                "That is why you can read a complete sample of every report "
                "first."
            ),
            "link": "refund_policy", "link_text": "Read the refund policy",
        },
        {
            "question": "Does AI write the reports?",
            "answer": ai_answer(ai_writes),
        },
        {
            "question": "Which tradition do you follow?",
            "answer": (
                "Vedic astrology in the Parashari tradition: the sidereal "
                "zodiac with Lahiri ayanamsa, whole-sign houses and the "
                "Vimshottari dasha. Other traditions can give other answers. "
                "Our method page names the main books we use, and says where "
                "a rule is modern or our own choice. Two reports use another "
                "tradition and say so: the world map of planet lines and "
                "numerology."
            ),
            "link": "method", "link_text": "Read the method page",
        },
    ]
    if sales_on:
        questions.append({
            "question": "Will you take money again later?",
            "answer": (
                "No. You pay once for what you order. There is no trial, no "
                "subscription and no UPI autopay, so nothing renews and there "
                "is nothing to cancel. If another app took money from you "
                "this way, look for Autopay or Mandates in your UPI app. You "
                "can stop it there."
            ),
            "link": "refund_policy", "link_text": "Read the refund policy",
        })
        questions.append({
            "question": "I lost the link to my report. What now?",
            "answer": (
                "Open \"Find my report\" and enter your order number and the "
                "birth date of the report."
            ),
            "link": "find_report", "link_text": "Find my report",
        })
    return questions
