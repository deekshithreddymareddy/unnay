# The rules and where they come from

Every rule in Unnay Astro is fixed code with a source. This page is the short list. The page
`/method` of the website explains the same in plain words, and the point tables stand at the
top of each file in `vama/` and `vama/reports/`.

BPHS is Brihat Parashara Hora Shastra in the edition translated by R. Santhanam. Other
editions number the chapters differently. PD is Phaladeepika by Mantreswara.

**An astrologer has not reviewed these rules yet.** If you find a mistake, please open an
issue with the verse.

## Settings

| Setting | Choice |
|---|---|
| Zodiac | Sidereal, Lahiri ayanamsa |
| Houses | Whole sign |
| Sign lords | Sun to Saturn. Rahu and Ketu rule no sign: Mars rules Scorpio, Saturn rules Aquarius |
| Aspects | 7th for all planets, plus 4th and 8th for Mars, 5th and 9th for Jupiter, 3rd and 10th for Saturn. None for Rahu and Ketu |
| Rahu and Ketu | Mean node |
| Dasha | Vimshottari, year of 365.25 days |

## Free kundli

Six made-up charts are compared with PyJHora. Its answers are in
`tests/pyjhora/reference.json`, and the reason for every known difference is in
`tests/test_against_pyjhora.py`. For 400 random charts from five time zones the positions, D9, D10,
the ashtakavarga points and the mahadasha dates are compared too (`tests/pyjhora/many.json`,
`tests/test_many_charts.py`): no difference.

| Rule | Source | Compared with PyJHora |
|---|---|---|
| **D9 (Navamsa):** nine parts of 3°20' | BPHS 6.12 | Same |
| **D10 (Dashamsa):** ten parts of 3°. Odd signs count from themselves, even signs from the 9th sign | BPHS 6.13-14 | Same |
| **Tithi:** distance from the Sun to the Moon in steps of 12°, at the moment of birth | Surya Siddhanta 2.66 | Same |
| **Nakshatra, lord and pada** of the birth Moon | Surya Siddhanta 2.64 | Same |
| **Yoga of the panchang:** Sun plus Moon in 27 equal parts | Surya Siddhanta 2.65 | Same |
| **Karana:** half a tithi, with four fixed ones around new moon | Surya Siddhanta 2.67-69, names in Brihat Samhita 99 | Same |
| **Weekday:** from sunrise to sunrise | Surya Siddhanta 1.36 | Same |
| **Choghadiya:** eight parts of the daylight and of the night, in a fixed order that starts with the weekday | A custom of Gujarat, Rajasthan and the north. No classical verse was found, and the page says so | Not compared. The tables of drikpanchang.com and jagannathhora.com are the same |
| **Rashifal of a day:** the Moon counted from the Moon sign. Helpful are 1, 3, 6, 7, 10 and 11, quiet are 4, 8 and 12 | PD 26.2-4 and 26.12, Muhurta Chintamani 4.1-4; the kinds of stars from 2.2-2.8. The words are our own, and the hard words of the verse are left out | The Moon's signs are those of the daily panchang |
| **Rashifal of a year:** Jupiter, Saturn, Rahu and Ketu counted from the Moon sign | PD 26.2 and 26.18-24, Brihat Samhita 104. The count of helpful planets for each month is our own | Not compared. The sign changes of 2027 are the same as on panchangbodh.com |
| **Good dates of a year** for a home, a vehicle, a shop and a property | The lists of the Muhurat Report (vama/muhurta.py), without the rules about a person's own star. "First choice" is our own word for a date on all first lists | Partly. For Delhi in 2027, 11 of the 18 griha pravesh dates of another site are ours too; it takes only the bright half of the month |
| **Kharmas:** the Sun in Sagittarius or Pisces | Custom. For weddings also Muhurta Chintamani 6.13 | Yes: the times of 2026 and 2027 are those of panchangbodh.com to the minute |
| **Upapada:** the pada of the 12th house. If the count ends in that house or in the 7th sign from it, the 10th sign from there | BPHS 29.2-5 and 30.1. Read by 30.3, 30.7, 30.14 and 30.15; that it shows how a marriage looks is a modern reading | Yes: the same in all 2,542 of 3,000 random charts whose 12th house has one lord. For Scorpio and Aquarius PyJHora may take Ketu or Rahu as the lord, we take Mars and Saturn |
| **Chaturmas:** no wedding dates from Devshayani to Devutthana Ekadashi | Custom, as on drikpanchang.com and panchangbodh.com. The page says that some regions marry in Shravana | Not compared |
| **Jupiter in Leo:** wedding dates get a mark, "early Leo" for Magha and the first quarter of Purva Phalguni | Muhurta Chintamani 1.49-51 | Not compared. The days of 2027 are the same as on onlinejyotish.com |
| **Job joining dates:** first choice the swift and gentle stars on a Wednesday, Thursday, Friday or Sunday; also Monday and the four fixed stars | Custom, as Hindi almanacs print it for taking up a job. No verse was found for this list. The kinds of stars are from Muhurta Chintamani 2.2-2.8 | Not compared |
| **How a day suits a birth star:** the tara of the day and the Moon counted from the birth Moon sign | Muhurta Chintamani 4.1-4 and 4.11-13, as in the Muhurat Report | Not compared |
| **Sunrise and sunset:** upper edge of the Sun, at sea level | Modern almanac rule | Seconds apart with the same rule. PyJHora normally uses the middle of the Sun |
| **Dashas, down to the third level** | BPHS 46, 51.1-2 and 61.1 | Same, within seconds |
| **Meaning of a dasha:** the houses its lord rules and sits in | BPHS 47 and 48 | Not in PyJHora |
| **Sign strength:** exalted, moolatrikona, own, friendly, debilitated | BPHS 3.51-54 | Same except for three placements, with the reasons in the test. The points are our own |
| **Combust:** a planet too close to the Sun, with a limit for each planet | Surya Siddhanta values | Same except for four placements, with the reasons in the test |
| **Strongest planet:** points for sign, house, direction, D9 sign and combust | The conditions are classical. The points are our own, at the top of `vama/question_strength.py` | The conditions are compared, the points are not in PyJHora |
| **Your chart in brief:** Moon sign, birth star and lagna | The verse is printed under each text and stands in `vama/brief.py` | Not in PyJHora |
| **Ashtakavarga:** the seven tables and their sum, 337 points, without reductions | BPHS 66.43-60 and 72.1-2, levels from PD 24.37 | Same tables and sums |
| **Sade Sati:** Saturn in the sign before the Moon, with it and after it | PD 26.22-23 for the three places. The name is later tradition | Saturn's sign changes are the same, within seconds |
| **Kala Sarpa:** all seven planets on one side of the Rahu-Ketu line, by exact degrees. The twelve names go by the house of Rahu | No classical verse was found, and the page says so. The names are later custom | PyJHora counts whole signs, so a close case can differ |
| **Four signs of a love match that the family welcomes:** the 5th lord with the 2nd or the 9th lord, Venus with Jupiter, the lagna lord with the 2nd lord | Modern. The house meanings are BPHS 11, the count of four is our own | Not compared |
| **Pitra dosh:** six signs of the Sun, Saturn, Rahu, Ketu and the 9th lord, only on its free page | No classical verse was found for them, and the page says so. They are the signs that at least two of six Indian sites name. BPHS 83.20-30 is about something else and is not used | Not compared. The shares were counted in 16,000 random charts |
| **Manglik:** Mars in house 1, 2, 4, 7, 8 or 12 from the lagna, Moon and Venus | Traditions differ, and the page shows each counting | Not compared |

## Yogas

| Yoga | Source |
|---|---|
| Gajakesari | BPHS 36.3-4 |
| Ruchaka, Bhadra, Hamsa, Malavya, Sasa | BPHS 75.1-2 |
| Raja | BPHS 34.11-15 and 39.33-37, weaker form 34.15 |
| Yogakaraka planet | BPHS 34.13 |
| Dhana | BPHS 41.16 and 22.9, special forms 41.2-15 |
| Harsha, Sarala, Vimala (Viparita Raja) | PD 6.57-69 |
| Neecha Bhanga | PD 7.26-30 |
| Budhaditya | PD 18.1 |
| Chandra-Mangal | Modern custom. The old text on this pair is PD 18.2 |
| Sunapha, Anapha, Durudhara | BPHS 37.7-10 |
| Adhi | BPHS 37.5 |
| Amala | BPHS 36.5-6 |
| Kemadruma | BPHS 37.11-13 |

"Found in about X% of charts" is our own count over random births. Raja and Dhana yogas are
not compared with PyJHora, because it has no single yes-or-no rule for them.

**Open question:** for Neecha Bhanga, the lord of the sign may be in an angle from the Moon.
If that lord is the Moon itself, our code says yes. Some astrologers may say no.

Our own choice: a Neecha Bhanga yoga is named after the lifted planet and the planet that lifts
it. That is the lord of its sign, or the lord of its exaltation sign if only that one helps.

## Reports

The old books give conditions, not numbers. **All points are our own weighting.** The rules
are in the code, in `vama/reports/` and the modules it uses, many with their verse beside them.

**Shared by all twelve books:** the best, second and slowest six months come from the links of
the two running dasha lords to the topic (BPHS 11.14-16 and 47), their condition, and Jupiter and
Saturn counted from the birth Moon (PD 26.2 and 26.22-23). Rahu and Ketu in the sky get dates and
words, no points. The theme of each month (the house the Sun passes) is a modern method. Vedha is
left out.

**How many methods agree** (`vama/cross_check.py`, `vama/reports/support.py`): each named stretch of
six months gets seven questions. 1 and 2: are the mahadasha lord and the antardasha lord clearly tied
to the topic, with 3 link points or more (BPHS 47)? 3: is one of them tied to the same house counted
from the Moon? 4: is one tied to the house in D9 (marriage) or D10 (career), or, for the other
topics, do both stand well in D9 (BPHS 6 and 7)? 5 and 6: do Jupiter and Saturn in the sky pass or
aspect the main house or its lord, the modern "double transit"? 7: does Jupiter pass a sign with more
than 28 points of the sarvashtakavarga (PD 23.20)? A yes needs four of the six months. Counting the
seven is our own method. It changes no score and no date. Of random stretches 11 in 100 have five or
more, and the average is about three (2,000 charts, eight topics; `tests/test_support.py`).

**If the birth time is a few minutes off** (`vama/reports/support.py`, `moved_chart` in
`vama/chart.py`): the main answer is worked out again for a birth 5 and 15 minutes earlier and later.
A stretch that begins at most two months away counts as the same. In Kundli Matching both births are
moved by 15 minutes and by one hour. Our own method.

**Shadbala** (`vama/shadbala.py`, `vama/reports/shadbala_part.py`): BPHS 27, counted the way of
B. V. Raman, "Graha and Bhava Balas", with the amounts of BPHS 27.32-33 (Sun 6.5, Moon 6, Mars 5,
Mercury 7, Jupiter 6.5, Venus 5.5, Saturn 5 rupas). All 42 parts of Raman's worked example agree within
0.03 virupas with another program and the totals within 0.08 rupas with the book. On 400 random charts
the strength of place and of aspects agree with PyJHora, except where it takes the whole sign as
moolatrikona. Our choices: the declination is that of the planet's place on the Sun's path, the hours
are clock hours from sunrise, the Sun and the Moon get no strength of movement, and the war of planets
is left out. It gives no points anywhere. The comparison with other births was counted in 8,000 random
births.

**Mangal dosha in the Marriage Timing Report** (`vama/reports/spouse_mars.py`): the same three
countings and three exceptions as on the free page. Of 16,000 random births 50 in 100 have it from the
lagna, 89 in 100 from at least one of the three, and 42 in 100 after the exceptions. It gives no points.

**Traditional remedies** (`vama/remedies.py`, `vama/reports/remedies.py`): one chapter in every paid
report and one or two short cards in the free kundli. Which planets: the lord of the main house of the
report, the lord of the mahadasha that runs now, the planet of the report with the least Shadbala, and
the lord of the antardasha while there is room; up to four planets, never all nine. Two people: the
lord of the 7th house and the running mahadasha of both. The free kundli: the mahadasha and the least
Shadbala of all seven. The planet that troubles a person at a given time can be honoured: BPHS
84.26-27; one that stands badly in a dasha or in the sky: PD 26.49; planets are kind to people who hurt
nobody and keep themselves in check: PD 26.50. Food: the grain of each planet in PD 2.28 and the cooked
rice in BPHS 84.23-24 (for Rahu the verse names meat, so only the grain is used). The numbers 28 and
108: BPHS 84.21-22; 11 is custom. Temples: PD 2.15-16 and the deities of BPHS 33.63-74. Longer texts:
the antardasha chapters BPHS 52 to 59. The mantras are the plain "I bow to" form of each Sanskrit name;
seed mantras are learned from a teacher and are left out. Hanuman for Mars and Saturn is a later
custom, and the text says so. The kind acts are our own, after the people and things of each planet
(PD 2.1-7). Rahu and Ketu get no weekday, because the books give none. It gives no points, changes no
date and is never rewritten by AI.

**What planets add to each other** (`vama/meanings/company.py`): sharing a sign and aspecting are
two of the five links between planets in PD 15.30. What each pair, look, retrograde or combust
planet tends to mean is told in our own calm words, not quoted from a verse.

**Your plan in four steps** and **Questions people ask** (`vama/reports/answers.py`): modern. They
only put facts of the same report side by side: the month scores, the strength points, the house of
Jupiter and the three houses it aspects, and the next antardasha. The steps are ideas, never advice
on money, health or law. The questions and steps of each report are in
`vama/reports/topics/questions.py`.

| Report | Rules |
|---|---|
| Marriage Timing Report (spouse) | Links of each planet to the 7th house, its lord and Venus, the running dashas, and where Jupiter and Saturn pass. Usual Parashari practice. The Darakaraka is from Jaimini Sutras 1.1 and BPHS 32.13-17; its sentences are a modern reading |
| Love or Arranged Marriage Report (love) | **A modern method.** No classical verse compares the two. Single rules lean on BPHS 11.3, BPHS 3.55-58 (compound friendship) and PD 1.14, 1.15, 15.16 and 18.3 |
| Kundli Matching Report (milan) | Ashtakoota, 36 points, from the Moon sign and star of both. Tables and exceptions after Muhurta Chintamani 6 and BPHS; editions differ in Yoni and Vashya, and the report says so. Compared with PyJHora for all 11,664 pada pairs |
| Couple Compatibility Report (harmony) | Gana, Graha Maitri and Bhakoot from the matching engine (Muhurta Chintamani 6.27-33), the elements of the Moon, Venus and Mercury signs (BPHS 4), Mars and firm planets near home (PD 8), and the running dashas of both. The overlays, the weights and joining the two timings by the lower score are a modern method. No 36-point total |
| Career Report (5 Years) (career) | Houses 10, 11, 1, 2 and others (BPHS 11 and 21), dashas (BPHS 47 and 48), transits and fields of work (PD 5, 15 and 26), D10 in words only (BPHS 7.1-8) |
| Business or Job Report (business) | 7th house as trade (BPHS 11.8), Mercury (BPHS 3.21), Saturn as servant (BPHS 3.14-15), Sun as service (PD 2.1), 11th house as gains (BPHS 22.2). The 6th house as employment, the four forms of business and the launch months are modern practice |
| Money and Wealth Report (wealth) | Houses 11, 2, 9 and 5 (BPHS 11 and 34), Dhana yogas (BPHS 41), 17 more wealth rules from BPHS 13, 20 and 22 and PD 16, D2 Hora (BPHS 6.5-6). Money style, leaks and ways to earn are a modern method. No financial advice |
| Muhurat Report (Good Dates) (muhurta) | Panchang (Surya Siddhanta 2), and from Muhurta Chintamani: rikta tithis, Vishti karana, tarabala, chandrabala, eclipse days, the lagna rules and the rules for each kind of beginning. Rahu Kaal is South Indian and modern practice. Dates in Kharmas come after the others for a shop, a home, a vehicle and property; that is a custom, and for these we found no verse. The points are our own. No medical dates |
| Kundli Yogas Report (yogas) | The yoga table above. The power score and its extra points for active times are our own |
| Will I Settle Abroad? Report (places) | Five signs for a life abroad from the lords of houses 1, 9 and 12, Rahu and the dasha, and the periods of the next five years whose lords are linked with house 9 or 12: modern practice, no verse. The city map is **a modern Western method** (astrocartography, Jim Lewis, 1970s): where each planet rose, culminated, set and stood lowest at birth. The travel dates use the Vedic 3rd, 4th, 9th and 12th houses (BPHS 11) |
| Rahu Ketu Report (karmic) | Nodes give the results of their house and companion (BPHS 34.16-17, PD 20.39), Atmakaraka and Karakamsha (BPHS 32-33, Jaimini 1.1.11). "What comes easily, what you are learning" and the nodal returns are modern readings |
| Numerology Report (numerology) | **A separate tradition**, not Vedic astrology: the letter values of Cheiro's Book of Numbers. Destiny number is later Indian practice, personal years and phone numbers are modern methods |
| Year Ahead Report (year) | The month scores of the Marriage Timing, Career and Money reports, unchanged, for the next twelve months. The moment the Sun returns to its birth longitude, and the Muntha (one sign from the lagna for each completed year), are from the annual charts of the Tajika tradition (Hayanaratna, chapter 5). Books differ on some houses of the Muntha and agree that 9, 10 and 11 are good. The chart of that moment, the five planets that can rule the year, which of them see its rising sign and their strength out of 20 points follow the same book (chapters 2.5 and 5.7 to 5.9). It gives several answers for a year in which none of the five sees the rising sign, and for the Moon as ruler; we use the simplest. The friendships behind the points are the natural ones. The Mudda dasha, the Vimshottari order pressed into one year, is the usual practice of today and is not in that book. Joining the three sides on one map, the quarters and the plans are a modern method |

## Free answers and paid reports

A free check answers its question truly and in short: the result and one reason. It says what it
leaves out, and the page with its form says so before anybody types a birth date.

A visitor of a free tool must never think that the answer costs money. So the form says above its
button what is free, and names the paid report only below it. The answer itself names no price and
ends no question with "this is in the report". Where another free tool answers it, the page links
that one. One offer follows after the whole answer, marked "Optional, paid", with the price on its
button (`paid_note` and `go_further` in `_free_tools.html`). The lines in that offer
(`vama_web/in_report.py`) use numbers of the report for the same chart. They name no
month, promise nothing, warn of nothing and set no deadline.

## Never in any text

Predictions about death, illness or accidents, promises, gemstones, paid pujas, fasting, and anything
else to buy. Simple free remedies stand only in their own chapter, are never linked to health, and
always say that nobody can promise a result. Tests read every report of many charts and fail if such
words appear.
