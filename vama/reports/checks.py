"""Checks on a section that the AI service has rewritten.

Four things are looked for:
1. Subjects this site never writes about, such as death, illness or remedies.
   Remedies have a chapter of their own, which no AI rewrites.
2. Facts that differ from the draft. Every date, number, house and planet must
   be the same, in the same order (see fact_order.py).
3. Dates in a form that nobody calculated, such as "in two years".
4. A change of tone: a "may" that became a promise, or new advice.

Word lists cannot catch everything. They back up the instructions to the AI,
which are what mainly keeps these subjects out.
"""

import re

from ..constants import PLANET_NAMES, RASHIS, SIGNS
from .fact_order import YOGA_NAMES, fact_problem, split_sentences

_FORBIDDEN_WORDS = (
    # Death, illness and accidents
    r"deaths?|dead|deadly|die|dies|died|dying|fatal|pass(?:es|ed|ing)? away"
    r"|kill(?:s|ed|ing)?|suicid\w+|funerals?|bereave\w+|widow\w*|traged\w+"
    r"|tragic|ill|illness\w*|unwell|health|diseases?|sick|sickness|ailments?"
    r"|diagnos\w+|tumou?rs?|surger\w+|hospitals?|hospitali[sz]\w+"
    r"|infertil\w+|miscarriages?|accidents?|crash\w*|injur\w+"
    # Fear
    r"|divorc\w+|doshas?|dosh|man(?:ga)?lik|sade\s*sati|curse\w*|bad luck"
    r"|unlucky|misfortune\w*|evil eye|black magic|disasters?|doom\w*|dangers?"
    r"|dangerous|poverty|bankrupt\w*|prisons?|jail\w*"
    # Promises
    r"|guarante\w+|definitely|certainly|destined|fated|for sure"
    # Remedies and things to buy
    r"|remed\w+|gems?|gemstones?|(?:lucky|precious) stones?|rub(?:y|ies)"
    r"|sapphires?|emeralds?|corals?|pearls?|diamonds?|topaz\w*|pukhraj"
    r"|neelam|moonga|gomed|rudraksha\w*|amulets?|talismans?|yantras?"
    r"|mantras?|chant(?:s|ed|ing)?|recit(?:e|es|ed|ing|ations?)|pujas?|poojas?"
    r"|havans?|homam?|yag[ny]as?|worship\w*|rituals?|fasting"
    r"|fast (?:on|every|each)|(?:keep|keeping|observe|observing) (?:a )?fasts?"
    r"|donat\w+|consult(?:s|ing|ation)?|astrologers?"
)
# "Cancer" is also a sign, so only the lower-case word is caught, and the
# capital one where it starts a sentence. The drafts say "Karka (Cancer)".
FORBIDDEN = re.compile(
    rf"\b(?:(?i:{_FORBIDDEN_WORDS})|cancer)\b|(?:^|(?<=[.!?]\s))Cancer\b"
)

_SHORT_MONTHS = "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec"

# A month without its year. "March" and "May" are also ordinary words, so they
# only count inside a sentence or before a number.
_LONE_MONTH = re.compile(
    r"\b(?:January|February|April|June|July|August|September|October|November"
    rf"|December|{_SHORT_MONTHS})\b"
    r"|(?<=[a-z0-9,][ -])(?:March|May)\b|\b(?:March|May),? \d+"
)

_NUMBER_WORD = (
    r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve"
    r"|a few|a couple of)"
)
# "in two years", "within the next six months", "by age 31".
_RELATIVE_TIME = re.compile(
    r"\b(?i:aged?|turn|turning) (?:of )?\d+|\b\d+ years old|['’]\d\d\b"
    r"|\b(?i:in|within|after) (?:(?:about|around|roughly) )?(?:the next )?"
    rf"(?i:{_NUMBER_WORD}) (?:weeks?|months?|years?)\b"
)

_MONTH_YEAR = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October"
    r"|November|December) \d{4}\b"
)
_NAMES = re.compile(
    rf"\b(?:{'|'.join(PLANET_NAMES + SIGNS + RASHIS + YOGA_NAMES)})\b"
)


def count_words(text: str) -> int:
    """Takes a text. Gives its number of words."""
    return len(text.split())


def without_dates(text: str) -> str:
    """Takes a text. Gives it without dates, so that "May 2030" is no "may"."""
    return _MONTH_YEAR.sub("(date)", text)


def wrong_dates(text: str, allowed: str) -> list[str]:
    """Takes the new text and the draft. Gives dates in a wrong form.

    These are months without a year, and words like "in two years". Complete
    dates are compared in fact_order.py.
    """
    wrong = []
    text = without_dates(text)
    for match in _LONE_MONTH.finditer(text):
        wrong.append(match.group())
    for match in _RELATIVE_TIME.finditer(text):
        if match.group().lower() not in allowed.lower():
            wrong.append(match.group())
    return wrong


# --- The tone --------------------------------------------------------------

# Words in a draft that say "this is only a tendency".
_HEDGE = re.compile(r"\b(?:may|might|can|could|tends? to|suggests?)\b", re.I)
# Words that say the same in a new text.
_ANY_HEDGE = re.compile(
    r"\b(?:may|might|can|could|tend\w*|suggest\w*|likely|likelier|often"
    r"|usually|sometimes|possibl[ey]|perhaps|seems?|appears?|hints?"
    r"|favou?r\w*|points? to(?:wards)?|leans?|inclined)\b", re.I
)
# Half of the careful sentences are enough, because two sentences may have
# become one.
LEAST_HEDGES = 0.5

# Advice and promises. Some are fine in a draft, so only new ones count.
_NEW_CLAIM = re.compile(
    r"\b(?:you(?:['’]ll| will| should| must| need to| have to| ought to)"
    r"|going to|bound to|sure to|surely|certain to|no doubt"
    r"|without (?:a )?doubt|undoubtedly|inevitabl[ey]|promised|always|never"
    r"|perfect|recommend\w*"
    r"|we advise|invest\w*|loans?|quit|resign\w*|beware|warning)\b", re.I
)
_WILL = re.compile(r"\bwill\b|['’]ll\b|\bwon['’]t\b", re.I)
_MARKDOWN = re.compile(r"\*\*|__|`|^\s*(?:#+ |[-*•] |\d+[.)] )", re.M)
# A new text may be longer than the draft, but not twice as long.
MOST_TIMES_LONGER = 2
SHORT_TEXT = 60  # words; below this the length is not checked

_SMALL_WORDS = {
    "about", "also", "because", "been", "chart", "does", "from", "have",
    "here", "into", "more", "most", "same", "some", "such", "than", "that",
    "their", "them", "then", "there", "these", "they", "this", "time", "what",
    "when", "where", "which", "will", "with", "your", "yours", "house",
    "mahadasha", "antardasha",
}


def key_words(sentence: str) -> set[str]:
    """Takes a sentence. Gives the beginnings of its longer words.

    Names and dates are left out: many sentences share them, and they do not
    tell whether two sentences say the same.
    """
    sentence = _ANY_HEDGE.sub("", _NAMES.sub("", sentence))
    words = set()
    for word in re.findall(r"[a-z]+", sentence.lower()):
        if len(word) > 3 and word not in _SMALL_WORDS:
            words.add(word[:6])  # so that "friend" is also "friends"
    return words


def lost_hedges(text: str, draft: str) -> list[str]:
    """Takes the new text and the draft. Gives sentences that lost a "may".

    For each careful sentence of the draft, the new sentences that share the
    most words with it are found. One of them has to be careful too.
    """
    new_sentences = []
    for sentence in split_sentences(without_dates(text)):
        new_sentences.append((sentence, key_words(sentence)))

    lost = []
    for sentence in split_sentences(without_dates(draft)):
        if not _HEDGE.search(sentence):
            continue
        words = key_words(sentence)
        most = 0
        for _, new_words in new_sentences:
            most = max(most, len(words & new_words))
        if most < 2 or most * 3 < len(words):
            continue  # said in other words; the count below still applies
        careful = False
        closest = ""
        for new_sentence, new_words in new_sentences:
            shared = len(words & new_words)
            if shared == most and not closest:
                closest = new_sentence
            if shared * 2 > most and _ANY_HEDGE.search(new_sentence):
                careful = True
        if not careful:
            lost.append(closest)
    return list(dict.fromkeys(lost))


def count_matches(pattern: re.Pattern, sentences: list[str]) -> int:
    """Takes a pattern and sentences. Gives how many sentences have it."""
    total = 0
    for sentence in sentences:
        if pattern.search(sentence):
            total += 1
    return total


def tone_problems(text: str, draft: str) -> list[str]:
    """Takes the new text and the draft. Gives new promises and advice."""
    problems = []
    for sentence in lost_hedges(text, draft)[:2]:
        start = " ".join(sentence.split()[:8])
        problems.append(
            f'"{start} ..." needs a word like "may", as in the draft'
        )

    careful_before = count_matches(_HEDGE, split_sentences(without_dates(draft)))
    careful_now = count_matches(_ANY_HEDGE, split_sentences(without_dates(text)))
    if careful_now < careful_before * LEAST_HEDGES:
        problems.append('too many "may" and "tends to" are gone')

    if len(_WILL.findall(text)) > len(_WILL.findall(draft)):
        problems.append('it says "will" more often than the draft')
    draft_lower = draft.lower()
    for match in _NEW_CLAIM.finditer(text):
        if match.group().lower() not in draft_lower:
            problems.append(f'"{match.group()}" is a promise or advice')
    return problems


def form_problems(text: str, draft: str) -> list[str]:
    """Takes the new text and the draft. Gives problems with its form."""
    problems = []
    if _MARKDOWN.search(text):
        problems.append("it has markdown or a list, and must be plain text")
    seen = set()
    for sentence in split_sentences(text):
        if sentence in seen and sentence not in draft:
            problems.append(f'it says twice: "{sentence}"')
        seen.add(sentence)
    words = count_words(text)
    if words > SHORT_TEXT and words > MOST_TIMES_LONGER * count_words(draft):
        problems.append("it is more than twice as long as the draft")
    return problems


def tidy_text(text: object) -> object:
    """Takes an answer of the AI. Gives it without dashes between words.

    "June 2030 - November 2030" becomes "June 2030 to November 2030". What is
    not text comes back as it is, and find_problems refuses it.
    """
    if not isinstance(text, str):
        return text
    text = re.sub(r"(?<=\d)\s*[–—]\s*(?=[A-Z][a-z]+ \d{4})", " to ", text)
    text = re.sub(r"(?<=\d)–(?=\d)", " to ", text)
    return re.sub(r"[ \t]*[–—][ \t]*", ", ", text)


def find_problems(text: object, request: dict) -> list[str]:
    """Takes a rewritten section and what was asked for.

    request has "draft", "facts", "keep" and "at_least_words", as built in
    base.py. Gives the reasons not to show the text. Empty when it is fine.
    """
    if not isinstance(text, str) or not text.strip():
        return ["it is empty or not text"]
    draft = request["draft"]

    problems = []
    bad_word = FORBIDDEN.search(text)
    if bad_word:
        problems.append(f'it uses the forbidden word "{bad_word.group()}"')
    for date in wrong_dates(text, draft)[:3]:
        problems.append(f'"{date}" is not a date of the draft')
    moved = fact_problem(text, draft)
    if moved:
        problems.append(moved)
    problems.extend(tone_problems(text, draft))
    problems.extend(form_problems(text, draft))
    for needed in request["keep"]:
        if needed not in " ".join(text.split()):
            problems.append(f'it must contain "{needed}"')
    words = count_words(text)
    if words < request["at_least_words"]:
        problems.append(
            f"it has {words} words and needs {request['at_least_words']}"
        )
    return problems
