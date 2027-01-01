# Unnay Astro

A Vedic astrology website in English, made for India: a free kundli without sign-up, and twelve
long reports. Python calculates every position with Swiss Ephemeris, fixed rules with
named sources read the chart, and every result shows how it was reached.

Licence: **AGPL-3.0-or-later**

| Home | Kundli | Report |
|---|---|---|
| ![Home page on a phone](docs/home.png) | ![Kundli of a made-up person](docs/kundli.png) | ![Marriage Timing Report of a made-up person](docs/report.png) |

The person in all pictures, samples and tests is made up.

## What it does

**Free kundli**
- D1, D9 and D10 charts in North and South Indian style
- Birth panchang, planets, ashtakavarga, and Vimshottari dashas down to the third level
- Sade Sati dates for the whole life, Manglik and Kala Sarpa checks, strongest planet
- "Ask your chart": seven common questions on marriage, work, money and the year ahead, each with a
  free answer, its reason and the report that goes further
- How exact the birth time has to be: from when to when the lagna, the Moon sign, the birth star and
  the D9 lagna stay the same
- A PDF, and a picture to share without birth date or place

**Free tools and learning pages,** none of which saves anything. A free answer is real but short, and
under it stand a few true lines on what the paid report holds for the same chart (`vama_web/in_report.py`):
- `/guna-milan`: the 36-guna score of two people, counted like the Kundli Matching Report
- `/love-or-arranged`: the lean of the Love or Arranged Marriage Report, with its strongest reason
- `/star-match`: the 36-guna total and ten poruthams from two birth stars, without birth dates,
  with a WhatsApp button
- `/nadi-dosha` and `/bhakoot-dosha`: the two kootas families ask about most, from two birth stars,
  with the old exceptions
- `/star-match/rohini` and 26 more: one birth star with the 36 gunas it gets with every other star
- `/rashi-match`: the 36 gunas for each of the 78 pairs of rashis, with a total for every birth star
- `/compare-matches`: up to five marriage proposals side by side, by birth star
- `/wedding-dates`: this year's and next year's wedding days for 20 cities, with hours, and
  `/wedding-dates/for-two` for how many dates suit two birth stars, and the next two of them
- `/when-will-i-marry`: the age your chart favours most for marriage, and why
- `/future-spouse`: what the first voice of a chart says of a husband or wife, and which planet is
  the Darakaraka
- `/marriage-in-sade-sati`: when the Sade Sati of a chart runs, whether its strongest months for
  marriage lie in it, and what 16,000 charts show
- `/marriage-delay`: how many signs in a chart ask for patience in marriage and how many help, with
  one of them explained
- `/upapada-lagna`: the Upapada of a chart, counted step by step, and how a marriage may look by its sign
- `/when-will-i-find-love`: when a chart favours meeting someone, by yourself or by an introduction,
  and the place to which most of four planets point
- `/will-my-parents-agree`: how many of four signs of a love match that the family welcomes a chart
  holds, with one of them explained
- `/mangal-dosha`: the Mangal dosha check with three exceptions
- `/when-will-i-get-a-job`: the half-year in which the next window for a new job opens, the one with
  the most support in five years, and which of three signs come together then
- `/exam-timing`: the half-years a chart favours for an exam or interview and for study, and a way of
  learning that suits it
- `/job-or-business`: which way a chart leans, with its strongest reason
- `/which-career`: the first kind of work a chart speaks for, and why
- `/mahadasha`: the dasha that runs now, what it tends to bring in a chart, and all periods with dates
- `/government-job`: how many of seven signs of a government job a chart holds, how common that is,
  and one of them explained
- `/gochar`: when Saturn, Jupiter, Rahu and Ketu change signs, and what it means for each rashi
- `/festivals`: 27 Hindu festivals with their hours for 20 cities, with a calendar file
- `/ekadashi`, `/pradosh`, `/sankashti`, `/purnima`, `/amavasya`: the days of the year for 20 cities, with a calendar file
- `/grahan`: every eclipse until the end of next year, with its hours and sutak in 20 cities
- `/love-compatibility`: where two charts agree most, and the name of their likeliest friction point
- `/papasamyam`: what Papasamyam and Dasa Sandhi are, two checks of Kerala and Tamil Nadu (the
  result for two charts is in the Kundli Matching Report)
- `/kundli-not-matching`: which of the four usual reasons stands behind these words for two charts,
  what a rule sets aside, and what the same pair gets in other counts
- `/free-tools`: all free tools by question, each with what it asks for
- `/numerology`: birth and destiny number, with every sum shown
- `/money-style`: how a chart tends to earn, and whether it has a Dhana yoga
- `/life-abroad`: which of the five signs for life abroad a chart has
- `/raj-yoga`: whether a chart has a Raja yoga, in which form, and which planets form it
- `/kaal-sarp`: the Kaal Sarp check in calm words, with the twelve names of custom
- `/pitra-dosh`: six signs that websites call Pitra dosh, how common each is, and what the old book says
- `/horoscope-by-date-of-birth`: how many of the next twelve months are stronger for love, work and
  money in one's own chart, and where Jupiter and Saturn go in it
- `/varshphal`: the planet that rules the running year of life, and the moment the next one begins
- `/guna-milan/by-name`: the 36-guna total from the first sounds of two names, for families without
  birth details, and what such a total cannot say
- `/guna-milan/meaning`: what a score from any app means, compared with all pairs of birth stars
- `/guna-milan/check-your-app`: four made-up couples to type into any matching app, what it should
  show, and seven questions to ask before trusting or paying one
- `/sade-sati`: the Sade Sati and Dhaiya dates of all 12 Moon signs
- `/muhurat`: the good dates of a year for moving home, a vehicle, a shop, a property or joining a new job, in 20
  cities
- `/kharmas`: when Kharmas begins and ends, what waits, and the first good dates after it
- `/chaturmas`: every time of the year in which weddings wait, from Chaturmas to Jupiter in Leo,
  with a calendar file and the number of good wedding dates in each month
- `/baby-name-letters`: the first letters for a baby's name from its birth, without saving anything
- `/rashi-nakshatra`: the rashi, nakshatra and lagna of a birth, for which hours they hold, and the
  running dasha and Sade Sati
- `/kundli-without-birth-time`: the rashis and birth stars that a birth date allows, hour by hour,
  what works without the time and where families find it
- `/rashi-by-name`: the rashi and birth star that belong to a name, and how they differ from the
  birth rashi
- `/rashifal/today`: aaj ka rashifal for each of the 12 rashis, from the place of the Moon, with
  tomorrow and the week ahead
- `/rashifal`: the year of each of the 12 rashis, from the transits of Jupiter, Saturn, Rahu and Ketu
- `/panchang`: the panchang of any day in 20 cities, with Rahu Kaal and Choghadiya, and how the
  day suits a birth star
- `/biodata`: a marriage biodata as a one-page PDF, filled in from a kundli if you like
- `/learn`: 408 pages from the meaning tables (planets in houses and signs, house lords, the 27
  nakshatras, the 12 rashis and the nine mahadashas), each with its rule and source, and two
  pages on the checks Papasamyam and Dasa Sandhi

**Thirteen reports,** each as a page and a PDF, and each for ₹199
(₹99 in the New Year offer until 15 January 2027). Each starts with a clear answer,
then shows the reasons. Each has a plain name that says what it is:

| Group | Reports |
|---|---|
| Love & Marriage | Marriage Timing Report, Kundli Matching Report, Love or Arranged Marriage Report, Couple Compatibility Report |
| Career & Money | Career Report (5 Years), Business or Job Report, Money and Wealth Report |
| Timing | Year Ahead Report (Varshphal), Muhurat Report (Good Dates) |
| Self & Destiny | Kundli Yogas Report, Will I Settle Abroad? Report, Rahu Ketu Report, Numerology Report |

"All 13 Reports" cost ₹1,999 together (₹999 in the offer). The pages work out the saving from
the real prices (₹2,587 one by one, so ₹588 less; ₹288 less in the offer). An order keeps the price it was made with; if an unpaid order
is dearer than today's price, its page says so and offers a new order at today's price.

Four of the reports stand with their covers and buttons right after the birth form of the first
page, and right after the first free answer of a kundli page (`_shelf.html`; `SHELF` in
`vama_web/catalogue.py`). All of them stand further down on both pages.

The Year Ahead Report shows the next twelve months of love, work and money on one map, and the
varshphal, which is the chart of the person's own year with its ruler, its Muntha and its short
periods (`vama/varshphal.py`).

The Will I Settle Abroad? Report (`places`) reads the signs and the dates from the Vedic chart. Its
city map is astrocartography, a modern Western technique. Numerology is a tradition of its own.
The pages say so. There are no reports about health, death, children, loyalty or investments.

**A price offer for some days** is one entry in `OFFERS` in `vama/price_offers.py`: its name, its
first and last day, the price of a report and of all 13. Everybody gets it without a code. On the
day after the last one the normal prices come back by themselves, ten minutes after midnight in
India, on every page, in new orders and in what PayU is asked for. The pages show the lowest price
of the 30 days before the offer, which the E-Commerce Rules ask for since 1 January 2027, the last
day and the price after it. After a change run `python -m pytest tests/test_price_offers.py`: it
refuses an offer that is not lower than that earlier price, such as the same one again a week later.

**Other ways to buy,** with every price in `vama_web/offers.py`:

| Offer | Page | Price |
|---|---|---|
| Any 3 Reports | `/kundli/<token>/any-3`, from a card on the kundli page | not on offer now: three single reports cost ₹597 (₹297 in the offer), less than its price of ₹999 (`AnyThree.is_offered`) |
| One more report | an optional box on the order page of one report | what it costs alone, in the same payment |
| The rest of all 13 | the finished order page and the order email | the price of all 13 on that day minus what was paid for that order |
| A gift | `/gift`: the receiver enters their own birth details | the same prices as for yourself |
| Report packs for astrologers and marriage bureaus | `/packs`, linked from the footer | 25 reports ₹999, 100 reports ₹2,999, 50 Kundli Matching reports ₹2,499; at most 2 reports about the same person per pack |

Reports can be given and packs can be bought only while reports are on sale. A gift that was
paid can still be opened after that: `/gift` then has only the form for the gift code. After the
payment, the giver can also make a gift card (`vama_web/gift_card.py`), a one-page PDF with a
greeting, the gift code and a square code for a phone camera. Nothing typed for it is saved.

A buyer of the Kundli Matching Report can also make **one page for both families**
(`vama_web/family_page.py`): the 36 points, the eight kootas, the old checks and the good months on
one A4 page, without any birth details. Its numbers are read from the finished report, never
counted again. The sample report has such a page too.

**The shop around them:** orders with private links, all reports in one order, "Find my
report", and a pretend payment page for your own computer. Payment through PayU, a Razorpay
Payment Link or your own UPI or payment link is built (see "Taking real payments"), but a real
payment company is **not** connected until you set the keys. Referral codes and
privacy-friendly daily counts are on the owner's pages, see below.

**AI writing is optional and off.** If you switch it on, Claude may only rewrite finished text.
It never gets the name, birth date, time or place, and a program compares every fact with the
calculated ones. Without it, no AI is involved at all.

## Run it

You need Python 3.13 or 3.12. On Windows, in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\python app.py
```

Once that has run, a double click on `Start Unnay Astro.bat` starts the site
on Windows and opens it in the browser. Close its window to stop the site.

On Linux or macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
.venv/bin/python app.py
```

The browser opens http://127.0.0.1:5000. Press Ctrl+C to stop. To try the reports, write
`PAYMENT_MODE=test` in `.env` and start again. No money moves.

When the files of the site change, it starts again by itself after a few seconds, and the
window says so. After a change of `.env`, stop it and start it again.

This way of running is for your own computer only. A public site runs with `python serve.py`
(the waitress server) behind Caddy or nginx. [DEPLOY.md](DEPLOY.md) is the guide for that. It
starts with `scripts/setup_server.py`, which sets up a new Linux server by itself, and explains
the settings of serve.py, HTTPS, Cloudflare, backups and what one process can do.

## Settings

Settings are lines in the private file `.env`. A public server does not read that file, so set
the same names there as environment variables.

| Name | What it does |
|---|---|
| `VAMA_ENV` | `development` on your own computer, which `app.py` sets by itself. Anything else means a public site. |
| `SECRET_KEY` | A long random text. A public site does not start without it. |
| `SOURCE_URL` | Where the source code of **your** version is published. A public site does not start without it, see "Licence". |
| `SITE_URL` | The public address, for search engines, shared links and emails. |
| `PAYMENT_MODE` | `test` gives pretend payments. A public site refuses to start with it. `payu`, `razorpay_link` and `manual_link` take real payments, see "Taking real payments". Anything else: nothing is on sale. |
| `PAYU_KEY`, `PAYU_SALT`, `PAYU_ENV` | For `PAYMENT_MODE=payu`: the merchant key and salt from the PayU Dashboard, and `test` or `live`. The site does not start in that mode without all three, and a public site needs `live` and `SITE_URL`. |
| `PAYU_SHOWN_NAME` | The seller name that PayU's payment page shows, when it is not the name of your site (PayU takes it from your account). The step before PayU's page then tells the buyer. Letters, digits, spaces and `. & ' -`, 40 at most. |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | For `PAYMENT_MODE=razorpay_link`. The site does not start in that mode without all three. |
| `VAMA_PAYMENT_LINK` | For `PAYMENT_MODE=manual_link`: your payment page (`https://...`) or UPI link (`upi://pay?...`). |
| `VAMA_CONTACT` | Support address on the contact page. Needed for real payments. |
| `VAMA_LEGAL_NAME`, `VAMA_ADDRESS` | Who sells, and the postal address. Everybody can read them. A public site does not take real payments without them. |
| `VAMA_PHONE`, `VAMA_GRIEVANCE_OFFICER`, `VAMA_GRIEVANCE_CONTACT`, `VAMA_GSTIN` | Customer phone, the person for complaints (otherwise the seller) and the GST number, if there is one. |
| `VAMA_AUDIT_DATE` | The day of the yearly dark-pattern check. `/fair-selling` then shows the certificate for a year. |
| `VAMA_TRIAL_RUPEES`, `VAMA_TRIAL_UNTIL` | A small amount for the owner's own trial purchase with PayU, and its last day. A public site ignores the amount without the day. |
| `VAMA_ALERT_EMAIL` | Where `scripts/watch_site.py` writes when something on the server is wrong. |
| `AI_WRITING`, `ANTHROPIC_API_KEY`, `VAMA_MODEL` | `AI_WRITING=on` together with a key switches AI writing on. |
| `MAIL_HOST`, `MAIL_PORT`, `MAIL_USER`, `MAIL_PASSWORD`, `MAIL_FROM` | The mail account that sends order links: when a buyer asks on the order page, and by itself after a payment through PayU. |
| `PROXY_COUNT` | `1` if the site runs behind one proxy. |
| `VAMA_OWNER_KEY` | A long random key that switches on the owner's pages `/owner/stats`, `/owner/orders`, `/owner/reviews` and, with `PAYMENT_MODE=manual_link`, `/owner/payments`. Not set means the pages do not exist, and buyers cannot send a review. |

serve.py has a few settings of its own (`VAMA_PORT`, `VAMA_THREADS`, `VAMA_WRITERS` and more),
explained in DEPLOY.md, section 2.

Before you run a public site with your own name on it, change the About page, the policies and
the contact address. The connection to a payment company is one class with three functions,
described in `vama_web/payments.py`.

### Taking real payments

There are three ways. All keep test mode as it is, and none changes an order, price or report.
Try everything on your own computer first, then on the public site. PayU comes first, because
Unnay Astro goes live with it. Razorpay Payment Links and your own payment link stay as options.

**PayU Hosted Checkout** (`PAYMENT_MODE=payu`, `PayUCheckout` in `vama_web/payments.py` and
`vama_web/payu_page.py`). For a PayU India account with finished KYC. The buyer presses Pay,
types an email address and a mobile number on our page (PayU needs both for the payment and its
receipt; with a mail account set up, the site keeps the email address until it has sent the link of the
paid order there, and never the phone number), and pays on PayU's page with UPI, a card or net banking.
PayU sends the buyer back to `https://your-site/payu/back`. That answer counts only if it is
sealed with your salt, and even then the order page asks PayU's Verify Payment API from the
server before it marks the order paid. A webhook makes sure a payment counts even if the buyer
closes the browser. The step before PayU and the way back to the order page work only in the
browser where Pay was pressed, for 3 hours: Pay gives that browser a cookie for the txnid
(`vama_payu_<txnid>`, path `/payu`). So someone who knows only a txnid, for example from a PayU
receipt, cannot reach the order page with the birth details. A buyer who comes back in another
browser sees where to find the order instead.

1. Log in to the PayU Dashboard (https://onboarding.payu.in), open **Developer**, **API Keys**,
   and copy the **key** and the **salt**. To try it first on your own computer, use the test key
   and salt with `PAYU_ENV=test` in `.env`, and pay with PayU's test details (UPI
   `anything@payu`, or the test cards on PayU's "Test Integration" page). A public site refuses
   `PAYU_ENV=test`, so that nobody can pay with test cards there.
2. On the server (never in the code or in git), set `PAYMENT_MODE=payu`, `PAYU_KEY` and
   `PAYU_SALT` (the **live** ones), `PAYU_ENV=live`, `SITE_URL=https://your-domain` and
   `VAMA_CONTACT`. The site does not start in this mode without them. A public site also needs
   `VAMA_LEGAL_NAME` and `VAMA_ADDRESS`.
3. PayU checks the website of an account. If the Dashboard asks for your website or domain, or
   PayU support asks you to, give `https://your-domain`. The terms, privacy, refund and contact
   pages must be online by then.
4. Add a webhook: Dashboard, **Developers**, **Webhooks**, **Create Webhook**, type **Payments**,
   the events **Successful** and **Failed**, URL `https://your-domain/payment-notice`. Its hash
   is checked with your salt, and only the txnid is used: the site then asks PayU itself.
5. Buy the cheapest report yourself with real money. Check that the order page shows "Payment
   received" and that the payment is in the Dashboard under **Transactions**. Then refund it
   there.

Each payment attempt gets its own txnid, the order number with 12 random letters, such as
`VA-7K3M-9QX2-4F7HQ2XK9MPA`, so you find every payment in the Dashboard by its order number.
"Pending" payments stay open until PayU says success or failure. If the buyer presses Pay again
meanwhile, the site makes a new txnid, because PayU refuses a txnid it has seen before. If both
attempts are paid, the log says "was paid 2 times. Refund all but one of: ...": refund the
second one in the Dashboard. Keep **convenience fees** and **PayU offers** turned off. The site
counts PayU's `amt` (the amount it asked for). If PayU charged another amount, the log names both
amounts; if `amt` itself differs from the order, the order is not marked paid and the log says
"has the wrong amount": check that payment in the Dashboard and refund it. The site talks to
PayU with a 30-second limit, and the key and salt are never written to the log. Refunds are
made in the PayU Dashboard. If PayU shows "incorrectly calculated hash", the key and salt are
not a pair, or a test key is used with `PAYU_ENV=live` (or the other way round).

**Deploying with PayU.** The site must run on HTTPS, because PayU sends the buyer's browser back
with a form to `https://your-domain/payu/back`. PayU's docs allow 50 characters for that address,
so keep `SITE_URL` at 40 characters or fewer (`https://unnayai.in` is 18). The server must be able
to open `https://info.payu.in` (live) or `https://test.payu.in` (test). If a firewall or
Cloudflare sits in front of the site, let POST requests to `/payu/back` and `/payment-notice`
through without a bot check, and set `PROXY_COUNT`. Pages allow forms to go only to PayU's
checkout address (`secure.payu.in`) and PayU's payment page (`api.payu.in`). If after the first
real payment the browser stays on "Continue to PayU" and its console names the
Content-Security-Policy, PayU has moved its page: add the new address to `PAYU_HOSTS` in
`vama_web/payments.py`.

**Razorpay Payment Links** (`PAYMENT_MODE=razorpay_link`, `RazorpayLinks` in
`vama_web/payments.py`). Each order gets its own Razorpay Payment Link for its exact amount, with
the order number as its reference. The buyer pays on Razorpay's page (UPI, card, net banking) and
comes back to the order page, which asks Razorpay whether the link is paid. A webhook makes sure a
payment counts even if the buyer closes the browser.

1. Open a Razorpay account and finish its KYC (PAN, bank account, business details and the
   website with its terms, privacy and refund pages). Live payments only work after that.
2. In the Razorpay Dashboard, in **test mode**, make API keys (Account & Settings, API Keys). On
   your own computer, put them in `.env` with `PAYMENT_MODE=razorpay_link`, `VAMA_CONTACT` and
   a `RAZORPAY_WEBHOOK_SECRET` of your choice. Buy a report with Razorpay's test UPI or card
   details and check that the order page shows "Payment received". A public site refuses keys
   that start with `rzp_test_`, so that nobody can pay with test cards there.
3. Make the **live** keys and set the three settings on the server (never in the code or in
   git). `SITE_URL` must be set, because Razorpay sends the buyer back to it.
4. Add a webhook in the Dashboard (Account & Settings, Webhooks): URL
   `https://your-site/payment-notice`, the event `payment_link.paid`, and the same secret as
   `RAZORPAY_WEBHOOK_SECRET`. A message with a wrong signature is ignored and logged.
5. Buy one cheap report yourself with real money, check the order page and the Dashboard, and
   refund it from the Dashboard.

The site talks to `https://api.razorpay.com` with a 30-second limit, and the keys are never
written to the log. Refunds are made in the Razorpay Dashboard.

**Your own payment link, checked by hand** (`PAYMENT_MODE=manual_link`, `ManualLink` and
`vama_web/manual_pay_page.py`). One fixed link for every order, such as a UPI link or a payment
page. Nothing is connected to the site, so it needs no keys, but you check every payment.

1. Set `VAMA_PAYMENT_LINK` to the link, for example
   `upi://pay?pa=you@bank&pn=Your%20Name`, and `VAMA_OWNER_KEY` (see the owner's page below).
   The site does not start in this mode without both, nor without `VAMA_CONTACT`.
2. When a buyer presses Pay, the order page shows the amount, the order number to write in the
   payment note and your link, with the words "We check payments by hand, usually within a few
   hours". If the site can send email (the `MAIL_` settings), the buyer can leave an address for
   the link. It is kept only until that email is sent, and never longer than 30 days.
3. Open `https://your-site/owner/payments?key=THE-KEY`. It lists the orders that wait, with their
   number and amount, never birth details. When you find a payment in your account with that
   amount and order number, tick its box and press "Mark ... paid". This cannot be undone. The
   buyer's page then shows the reports, and a waiting email is sent.

### Refunding an unopened gift

A gift (`/gift`, see `vama_web/gifts.py`) can be refunded while nobody has opened it. Close it
first, so it can no longer be opened, and then refund the payment with the payment company:

```
.venv\Scripts\python -m vama_web.gifts refund GIFT-XXXX-XXXX-XXXX
```

It refuses a gift that is unknown, unpaid, already opened or already closed.

### Closing a report pack

Astrologers and marriage bureaus buy packs of report credits on `/packs` (see
`vama_web/packs.py`). A pack with no credit used can be refunded, and a pack whose rules were
broken can be closed. Either way, close it first, so its code stops working; reports it already
paid for stay. The command prints the refund due: the credits not yet used, each at the price
paid divided by the pack's credits (all of it for a pack with no credit used). The packs page,
the terms and the refund policy promise this. Refund it with the payment company:

```
.venv\Scripts\python -m vama_web.packs close PACK-XXXX-XXXX-XXXX
```

It refuses a pack that is unknown, unpaid or already closed. The pack's own order page shows how
many credits were used.

### Counts, sales and referral codes: the owner's page

The site counts, per day in India, how often the first page was opened, how many kundlis and
order pages were made, and how many payments were started and finished, per product and per
referral code (`vama_web/counts.py`). It also counts how often each free page was opened, how
many free checks showed an answer and how many order pages were opened from there. Only these numbers are saved, in the table `daily_counts`:
no birth details, no internet address and no visitor id.

The page `/owner/stats` shows them with the sales per product and per referral code. It is off
until you set `VAMA_OWNER_KEY` to a long random key (the same rules as `SECRET_KEY`, and not the
same key). Make one with:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

Then open `https://your-site/owner/stats?key=THE-KEY`. A wrong key gives the normal "not found"
page, and tries are rate limited. The key is part of the address, so browser history and server
access logs can keep it: open the page only on your own devices, and make a new key if a log was
shared.

**Helping a buyer.** `https://your-site/owner/orders?key=THE-KEY` takes an order number and shows what
was bought, whether it is paid and what is missing. Its buttons ask the payment company again, write a
missing report, write down a refund (the refund itself is made in the PayU Dashboard) and delete a
person's details on request. It also lists what waits for you: second payments that have to go back and
paid reports that could not be written. The server mails you about these too (DEPLOY.md, "What looks after
the server").

Buyers can review a finished report on the page of their order. New reviews wait on
`https://your-site/owner/reviews?key=THE-KEY`, and `/owner/stats` says how many there are. Nothing
appears on the site before you choose "Show it on the site" there. Show weak reviews too: `/reviews`
promises that few stars are never a reason to leave one out. Never write one yourself.

Referral codes (`vama_web/referrals.py`) tell you which post, ad or partner sent a buyer. Make one code
for each under "Your links" on `/owner/stats`, and close it there when it ends. The same page shows how
many visits come from Google, Instagram and other places (`vama_web/arrivals.py`). The commands for the
codes still work:

```
.venv\Scripts\python -m vama_web.referrals add PRIYA Priya, Instagram
.venv\Scripts\python -m vama_web.referrals close PRIYA
.venv\Scripts\python -m vama_web.referrals list
```

The partner shares a link such as `https://your-site/?ref=PRIYA` (any page with a form works,
such as `/gift` or `/packs`). When the visitor sends a form, a first-party cookie keeps the code
for 30 days, and orders made in that time save it (column `ref_code`). A code never changes a
price. Payouts are not automated: pay partners by hand from the owner's page, after the refund
window, and ask them to label their posts as an ad or affiliate link.

### A month of posts for Instagram and WhatsApp

This makes about 20 square pictures, the file `captions.txt`, `daily-rashifal.txt` with one message for each day
(for a WhatsApp channel) and a short `before-you-post.txt` in `tmp/posts/2027-02/`:

```
.venv\Scripts\python -m vama_web.posts 2027-02 --city delhi --site https://your-site --ref INSTA
```

The posts are about the festivals, Ekadashis, good dates and planet changes of that month in the
chosen city, about the free tools, and about which rashis and birth stars match. Of six tool
posts three are about marriage and two about work. One post a month shows the complete sample of a paid report.
Evening is the best time to post. A post about one day is meant for two days before it. All
dates come from the same functions as the free pages, and every caption leads to one of them. With
`--ref` the owner's page counts the orders that came from the posts. The command sends nothing: look
at the pictures and post them yourself.

## Run the tests

```powershell
.venv\Scripts\python -m pip install playwright
.venv\Scripts\python -m pytest
```

This can take over ten minutes. The browser tests use Microsoft Edge and are skipped without
Playwright. On Linux and macOS write `.venv/bin/python`.

### Compare with PyJHora

PyJHora is other astrology software that follows the method of Jagannatha Hora. It is only a
test tool here, and the website never loads it. Its answers for six made-up charts are saved,
so this works without it and prints every difference with the reason
(`tests/test_many_charts.py` compares 400 random charts):

```powershell
.venv\Scripts\python tests/test_against_pyjhora.py
```

To work the answers out again:

```powershell
python -m venv .venv-pyjhora
.venv-pyjhora\Scripts\python -m pip install -r tests/pyjhora/requirements.txt
.venv-pyjhora\Scripts\python -m pip install --no-deps PyJHora==5.0.6
$env:PYTHONIOENCODING = "utf-8"
.venv-pyjhora\Scripts\python tests/pyjhora/make_reference.py
```

The other `make_...py` files in that folder do the same for the parts of single reports.

## Add a report

1. Read `vama/reports/career.py` and `vama/reports/topics/career.py`. Together they are one
   complete report.
2. Make the same two files for the new one:
   - `calculate(chart, now)` works out the facts and gives a dictionary. If the report needs
     more than the birth details, it gets them as a third argument (see `needs` in
     `vama/reports/base.py`).
   - `build_text(facts)` gives a dictionary with `highlight` (the yellow box at the top),
     `graphic` (the main drawing), `more_graphics`, `key_points` (4 to 6 lines), `focus` (the
     planets to mark) and `sections` (the text, grouped with `chapter(...)`).
   - The chapters that all reports share come from `vama/reports/book.py`, with the meanings in
     `vama/meanings/`. The drawings come from `vama/reports/scenes.py`.
3. Fill in `REPORT = ReportType(...)` at the end of the file: id, icon, a plain title such as
   "Marriage Timing Report", subtitle, price (one of the prices such as `MAIN_PRICE`
   from `vama/reports/base.py`), group, details, the short `inside` lines, and the number of
   pages and graphics of its sample. The icons are in `vama_web/templates/_zodiac.svg` as `i-...`.
4. Add it to the list in `vama/reports/__init__.py` and run `scripts/build_images.py`.

The card, order page, payment, sample page, PDF and bundle then work by themselves.

`tests/book_checks.py` says what every report must have, and `tests/test_books.py` checks it
for 200 random charts: at least 5,000 words, 12 graphics and 30 PDF pages, the chapters "WHEN"
and "FITS BEST WITH" with real dates, the next twelve months, no sentence more than twice, and no
advice, promises or frightening words.

## Where things are

| Folder or file | What it holds |
|---|---|
| `vama/` | Chart, dasha, panchang, D9, D10, yogas and the free answers |
| `vama/reports/` | The thirteen paid reports |
| `vama/meanings/` | The tables of meanings that all reports share |
| `vama_web/` | Pages, forms, orders and payments |
| `vama_web/exports/` | The PDF files and the chart picture |
| `scripts/` | Make the list of places and the pictures again; the load test and the database backup |
| `serve.py` | Runs the public site with waitress, see [DEPLOY.md](DEPLOY.md) |
| `tests/` | All tests |
| `instance/orders.db` | Kundlis, orders and reports. Made at the first start, private, never in git |
| [RULES.md](RULES.md) | Every astrology rule with its source |

## Licence, and what it means for you

Unnay Astro is free software under the
[GNU Affero General Public License](LICENSE), version 3 or later. In short:

- You may use, change and share it, also to earn money.
- If you pass it on, you pass it on under the same licence, with the source code.
- **If you change it and let others use it over the internet, you have to offer those visitors
  the source code of your version** (section 13). The "Source code" link in the footer does
  that. Set `SOURCE_URL` to your own repository.
- There is no warranty.

This is a summary. The licence text decides. The AGPL also comes from Swiss Ephemeris: a closed
version would need its paid licence and the permission of the authors of this project.

## About astrology

Astrology is a tradition, and there is no scientific proof that it can tell what will happen.
The results are for reflection and entertainment. Please do not base decisions about health,
money, law or marriage on them.

## Credits

- [Swiss Ephemeris](https://www.astro.com/swisseph/), for all positions
- [GeoNames](https://www.geonames.org/), for places and time zones,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- [PyJHora](https://pypi.org/project/PyJHora/) by Sundar Sundaresan, as the reference in the
  tests
- [Natural Earth](https://www.naturalearthdata.com/), for the outline of the world map, public
  domain
- The fonts Eczar by Rosetta and Mukta by Ek Type, SIL Open Font License

[NOTICE.md](NOTICE.md) lists every part with its licence. To help, read
[CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem, read
[SECURITY.md](SECURITY.md).
