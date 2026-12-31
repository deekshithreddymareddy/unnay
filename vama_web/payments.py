"""Taking payments. Every payment company sits behind PaymentProvider.

PAYMENT_MODE chooses one (see settings.py):
- "test": TestPayments, pretend payments on your own computer.
- "razorpay_link": RazorpayLinks, a Razorpay Payment Link for each order.
- "manual_link": ManualLink, one fixed payment link of the owner's. The owner
  checks the payments by hand and marks orders paid on the page
  /owner/payments (manual_pay_page.py).
- "payu": PayUCheckout, PayU's hosted checkout page. The pages around it are
  in payu_page.py.
"""

import base64
import hashlib
import hmac
import http.client
import json
import logging
import re
import secrets
import unicodedata
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Literal, Protocol
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from flask import Request

from vama.brand import SITE_NAME

from .order_code import ALPHABET, PAYMENT_LETTERS

log = logging.getLogger(__name__)


class PaymentError(Exception):
    """The payment company could not be reached or gave an odd answer."""


@dataclass(frozen=True)
class Checkout:
    payment_id: str
    url: str  # where the customer pays
    # What this attempt takes, in paise. It is kept with the attempt, because
    # the trial amount (VAMA_TRIAL_RUPEES) may be set or end before it is
    # checked. None for an attempt from before the amount was kept.
    amount: int | None = None
    # True once our page sent the buyer on to the payment company (PayU).
    sent: bool = False


@dataclass(frozen=True)
class Payment:
    id: str
    amount: int  # in paise
    # "failed" must be final. A UPI payment that may still go through is
    # "open", otherwise the customer is invited to pay a second time.
    status: Literal["open", "paid", "failed"] = "open"
    # False for an open payment the company will not take a second time,
    # such as a PayU txnid that reached PayU but is not finished. The next
    # Pay then starts a new payment instead of sending the buyer back to it.
    reusable: bool = True
    # Why a failed payment failed, in the company's words, or "".
    reason: str = ""


class PaymentProvider(Protocol):
    """What the site needs from a payment company.

    The result always comes from fetch(), a direct question to the company.
    Nothing in the customer's browser can mark an order as paid. Both calls
    must answer or raise PaymentError within 30 seconds.
    """

    is_test: bool
    # Where the customer is sent to pay, such as "https://pay.example.com".
    # Browsers block the redirect unless this is listed. Empty for this site.
    checkout_origin: str

    def start(
        self, order_code: str, amount: int, description: str, return_url: str
    ) -> Checkout:
        """Open a payment. The customer comes back to return_url afterwards,
        by GET or POST. order_code is the order number that people see."""

    def fetch(self, payment_id: str) -> Payment:
        """The payment as the company sees it now."""

    def read_notice(self, request: Request) -> str | None:
        """The payment id in a message the company sent to /payment-notice.

        Only the id is used, and fetch() then gives the result, so a forged
        message does no harm.
        """


class TestPayments:
    """Pretend payments for trying the site. No money moves.

    Payments are kept in memory, so restarting the site forgets open ones.
    """

    __test__ = False  # not a pytest class
    is_test = True
    checkout_origin = ""

    def __init__(self):
        """Starts without any payments."""
        self._payments: dict[str, Payment] = {}
        self.return_urls: dict[str, str] = {}

    def start(
        self, order_code: str, amount: int, description: str, return_url: str
    ) -> Checkout:
        """Opens a pretend payment. Gives its id and the page to pay on."""
        payment_id = f"test_{secrets.token_urlsafe(12)}"
        self._payments[payment_id] = Payment(payment_id, amount)
        self.return_urls[payment_id] = return_url
        return Checkout(payment_id, f"/test-payment/{payment_id}")

    def fetch(self, payment_id: str) -> Payment:
        """Takes a payment id. Gives the payment. Forgotten ones failed."""
        try:
            return self._payments[payment_id]
        except KeyError:
            return Payment(payment_id, 0, "failed")

    def read_notice(self, request: Request) -> str | None:
        """Takes a pretend notice. Gives the payment id in it."""
        return request.form.get("payment_id")

    def finish(self, payment_id: str, paid: bool) -> None:
        """Takes the button that was pressed. Only the first one counts."""
        payment = self._payments[payment_id]
        if payment.status == "open":
            self._payments[payment_id] = replace(
                payment, status="paid" if paid else "failed"
            )


# --- Razorpay Payment Links -------------------------------------------------

RAZORPAY_API = "https://api.razorpay.com/v1"
# Every answer of Razorpay must come within this many seconds.
RAZORPAY_TIMEOUT = 30
# The short addresses of Payment Links start with this.
RAZORPAY_SHORT_ORIGIN = "https://rzp.io"
# The short address leads on to Razorpay's own payment page. Browsers check
# every step of that way against the form-action rule of our pages.
RAZORPAY_PAGE_ORIGINS = ("https://razorpay.com", "https://*.razorpay.com")
LINK_ID = re.compile(r"plink_[A-Za-z0-9]{6,40}")
# Razorpay allows 2048 characters. Ours are much shorter.
LONGEST_DESCRIPTION = 2048
# Razorpay's answer to a request it refuses, such as a reference_id that an
# earlier link of the same order already has.
BAD_REQUEST = 400
# Razorpay keeps a reference_id for one link only. These are added to the
# order number for the next link of the same order.
REFERENCE_SUFFIX_BYTES = 2
# What Razorpay says about a link, and what that means for the order.
LINK_STATES = {
    "paid": "paid",
    "cancelled": "failed",
    "expired": "failed",
}

# Takes the method, the address, the headers and the body (or None). Gives
# the HTTP status and the body of the answer. Tests give a fake one.
Sender = Callable[[str, str, dict, bytes | None], tuple[int, bytes]]


def send_https(
    method: str, url: str, headers: dict, body: bytes | None
) -> tuple[int, bytes]:
    """Takes a request for Razorpay or PayU. Gives the status and the answer.

    An answer with an error status is given back too, so the caller can
    read it. Raises PaymentError if the company cannot be reached within
    30 seconds or sends a broken answer.
    """
    request = urllib.request.Request(
        url, data=body, headers=headers, method=method
    )
    try:
        with urllib.request.urlopen(
            request, timeout=RAZORPAY_TIMEOUT
        ) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        try:
            body = error.read()
        except (OSError, http.client.HTTPException):
            body = b""
        finally:
            error.close()
        return error.code, body
    except (
        urllib.error.URLError, OSError, ValueError,
        # A broken answer, such as one cut off half way (IncompleteRead),
        # a bad status line or a line that is too long.
        http.client.HTTPException,
    ) as error:
        # The message names the problem, never the keys. PayU uses this too.
        raise PaymentError(
            "The payment company (Razorpay or PayU) could not be reached: "
            f"{type(error).__name__}"
        ) from None


def read_json(body: bytes) -> dict:
    """Takes the body of an answer of Razorpay or PayU. Gives it as a dict,
    or raises PaymentError if it is not a JSON object."""
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        raise PaymentError(
            "The payment company did not answer with JSON"
        ) from None
    if not isinstance(data, dict):
        raise PaymentError("The payment company did not answer with an object")
    return data


def whole_number(data: dict, name: str) -> int:
    """Takes an answer and a field name. Gives the field as a whole number
    of 0 or more, or raises PaymentError."""
    value = data.get(name)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise PaymentError(f"Razorpay gave no proper {name}")
    return value


def error_text(data: dict) -> str:
    """Takes an error answer of Razorpay. Gives its short description."""
    error = data.get("error")
    if isinstance(error, dict):
        return str(error.get("description", ""))[:200]
    return ""


def read_json_or_empty(body: bytes) -> dict:
    """Takes the body of an error answer. Gives it as a dict, or {}."""
    try:
        return read_json(body)
    except PaymentError:
        return {}


class RazorpayRefusal(PaymentError):
    """Razorpay answered, but with an error status such as 400 or 401."""

    def __init__(self, status: int, reason: str):
        """Takes the HTTP status and Razorpay's short description."""
        super().__init__(f"Razorpay answered {status}: {reason}")
        self.status = status


class RazorpayLinks:
    """A Razorpay Payment Link for each payment (PAYMENT_MODE=razorpay_link).

    The buyer pays on Razorpay's page with UPI, a card or net banking and
    comes back to the order page, which asks Razorpay about the link. The
    keys are only sent to Razorpay, and never written to the log or into an
    error message.
    """

    # Real money moves, or with keys starting "rzp_test_" Razorpay's own
    # test money. Either way the result comes from Razorpay.
    is_test = False
    checkout_origin = RAZORPAY_SHORT_ORIGIN
    # More places the browser may be sent on to (see app.py).
    redirect_origins = RAZORPAY_PAGE_ORIGINS

    def __init__(
        self, key_id: str, key_secret: str, webhook_secret: str,
        send: Sender = send_https,
    ):
        """Takes the API key id and secret, the secret of the webhook, and
        the function that sends requests (tests give a fake one)."""
        login = base64.b64encode(f"{key_id}:{key_secret}".encode()).decode()
        self._headers = {
            "Authorization": f"Basic {login}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self._webhook_secret = webhook_secret.encode()
        self._send = send
        # Keys from Razorpay's test mode start like this. No money moves.
        self.uses_test_keys = key_id.startswith("rzp_test_")

    def __repr__(self) -> str:
        """Gives a name for the log that holds no key."""
        return "RazorpayLinks()"

    def _ask(self, method: str, path: str, body: dict | None) -> dict:
        """Takes the method, the path after /v1 and the body. Gives the
        answer, or raises PaymentError for anything but status 200."""
        data = None
        if body is not None:
            data = json.dumps(body).encode()
        status, answer = self._send(
            method, RAZORPAY_API + path, dict(self._headers), data
        )
        if status != 200:
            reason = error_text(read_json_or_empty(answer))
            raise RazorpayRefusal(status, reason)
        return read_json(answer)

    def _create(
        self, reference: str, order_code: str, amount: int,
        description: str, return_url: str,
    ) -> dict:
        """Asks Razorpay for a new Payment Link. Gives its answer."""
        return self._ask("POST", "/payment_links", {
            "amount": amount,
            "currency": "INR",
            "accept_partial": False,
            "reference_id": reference,
            "description": description[:LONGEST_DESCRIPTION],
            # No customer details: the buyer types them on Razorpay's page.
            "notify": {"sms": False, "email": False},
            "reminder_enable": False,
            "notes": {"order": order_code},
            "callback_url": return_url,
            "callback_method": "get",
        })

    def start(
        self, order_code: str, amount: int, description: str, return_url: str
    ) -> Checkout:
        """Makes a Payment Link for the order. Gives its id and short address.

        The reference_id is the order number. Razorpay keeps one for one link
        only, so if it refuses (an expired link of the same order may have
        it), the next link gets the order number with a few letters added.
        """
        try:
            link = self._create(
                order_code, order_code, amount, description, return_url
            )
        except RazorpayRefusal as refusal:
            if refusal.status != BAD_REQUEST:
                raise
            suffix = secrets.token_hex(REFERENCE_SUFFIX_BYTES).upper()
            link = self._create(
                f"{order_code}-{suffix}", order_code, amount, description,
                return_url,
            )
        link_id = link.get("id")
        url = link.get("short_url")
        if not isinstance(link_id, str) or not LINK_ID.fullmatch(link_id):
            raise PaymentError("Razorpay gave no proper link id")
        if not isinstance(url, str) or not url.startswith(
            RAZORPAY_SHORT_ORIGIN + "/"
        ):
            # The browser would not be allowed to go there (see app.py).
            raise PaymentError("Razorpay gave an unexpected short_url")
        if whole_number(link, "amount") != amount:
            raise PaymentError("Razorpay made a link for another amount")
        if link.get("currency") != "INR":
            raise PaymentError("Razorpay made a link in another currency")
        return Checkout(link_id, url)

    def fetch(self, payment_id: str) -> Payment:
        """Asks Razorpay about a link. Gives it as a Payment.

        "paid" is paid, "cancelled" and "expired" are failed, and every other
        state (such as "created") is still open. A paid link gives the amount
        that was paid, which the shop compares with the order.
        """
        if not LINK_ID.fullmatch(payment_id):
            raise PaymentError("Not the id of a Razorpay Payment Link")
        link = self._ask(
            "GET", f"/payment_links/{quote(payment_id, safe='')}", None
        )
        if link.get("id") != payment_id:
            raise PaymentError("Razorpay answered about another link")
        state = link.get("status")
        if not isinstance(state, str) or not state:
            raise PaymentError("Razorpay gave no status")
        if link.get("currency") != "INR":
            raise PaymentError("The link is in another currency")
        amount = whole_number(link, "amount")
        paid = whole_number(link, "amount_paid")
        status = LINK_STATES.get(state, "open")
        if status == "paid":
            if paid != amount:
                raise PaymentError("The paid amount is not the link's amount")
            return Payment(payment_id, paid, "paid")
        return Payment(payment_id, amount, status)

    def read_notice(self, request: Request) -> str | None:
        """Takes a webhook message of Razorpay. Gives the link id in it.

        Only a message with the right X-Razorpay-Signature (HMAC-SHA256 of
        the body with RAZORPAY_WEBHOOK_SECRET) counts. Only the link id is
        taken from it, and fetch() then asks Razorpay for the result.
        """
        body = request.get_data(cache=True)
        given = request.headers.get("X-Razorpay-Signature", "")
        right = hmac.new(self._webhook_secret, body, hashlib.sha256)
        if not given or not secrets.compare_digest(
            given.encode(), right.hexdigest().encode()
        ):
            return None
        try:
            message = json.loads(body)
            link_id = message["payload"]["payment_link"]["entity"]["id"]
        except (ValueError, UnicodeDecodeError, KeyError, TypeError):
            return None
        if isinstance(link_id, str) and LINK_ID.fullmatch(link_id):
            return link_id
        return None


# --- One fixed payment link, checked by hand --------------------------------

MANUAL_PREFIX = "manual_"
# A UPI ID, such as name@okbank: the part a payer types in a UPI app.
UPI_ID_SHAPE = re.compile(r"[A-Za-z0-9._-]{2,256}@[A-Za-z0-9]{2,64}")
LONGEST_UPI_NAME = 60


def upi_payee(link: str) -> tuple[str, str]:
    """Takes the owner's payment link. Gives its UPI ID and payee name, such
    as ("unnay@okbank", "Unnay Astro"), or ("", "") for a link that is not a
    UPI link or has no proper UPI ID.

    A computer cannot open a upi:// link, so the order page also shows the
    UPI ID to type into a UPI app on a phone. The name may be "".
    """
    if not link.startswith("upi://pay?"):
        return "", ""
    fields = parse_qs(urlsplit(link).query)
    upi_id = (fields.get("pa") or [""])[0].strip()
    if not UPI_ID_SHAPE.fullmatch(upi_id):
        return "", ""
    name = " ".join((fields.get("pn") or [""])[0].split())
    return upi_id, name[:LONGEST_UPI_NAME]


class ManualLink:
    """One payment link of the owner's (PAYMENT_MODE=manual_link).

    VAMA_PAYMENT_LINK is a UPI link or a payment page. The order page shows
    it with the amount and the order number to write in the payment note.
    Nobody tells the site about the payment: the owner checks the account
    and marks the order paid on /owner/payments (manual_pay_page.py). Until
    then every payment of this kind is "open".
    """

    is_test = False
    checkout_origin = ""

    def __init__(self, link: str):
        """Takes the owner's payment link."""
        self.link = link
        # For a UPI link: what to type into a UPI app, for buyers on a
        # computer, which cannot open the link.
        self.upi_id, self.upi_name = upi_payee(link)

    def start(
        self, order_code: str, amount: int, description: str, return_url: str
    ) -> Checkout:
        """Notes that the buyer wants to pay. Gives the way back to the order
        page, where the link and the order number are shown."""
        payment_id = f"{MANUAL_PREFIX}{secrets.token_urlsafe(12)}"
        return Checkout(payment_id, f"{return_url}#pay-by-link")

    def fetch(self, payment_id: str) -> Payment:
        """Gives the payment as open: only the owner can mark it paid."""
        return Payment(payment_id, 0, "open")

    def read_notice(self, request: Request) -> str | None:
        """Gives None: no payment company sends notices in this mode."""
        return None


# --- PayU Hosted Checkout ---------------------------------------------------
# The rules below are from PayU's developer docs, read in December 2026:
# docs.payu.in/docs/payu-hosted-checkout-build-integration (fields, hashes),
# docs.payu.in/reference/addl_info-payment-apis (lengths),
# docs.payu.in/reference/verify_payment_api (the check from our server) and
# docs.payu.in/reference/payment-state-explanations (what a status means).

PAYU_TEST = "test"
PAYU_LIVE = "live"


@dataclass(frozen=True)
class PayUHosts:
    """The addresses of PayU for test or live payments."""

    checkout: str  # the payment form is sent to checkout + "/_payment"
    page: str  # PayU's own payment page, where /_payment may lead on to
    verify: str  # the Verify Payment API


PAYU_HOSTS = {
    PAYU_TEST: PayUHosts(
        "https://test.payu.in", "https://apitest.payu.in",
        "https://test.payu.in",
    ),
    PAYU_LIVE: PayUHosts(
        "https://secure.payu.in", "https://api.payu.in",
        "https://info.payu.in",
    ),
}
PAYU_PAYMENT_PATH = "/_payment"
PAYU_VERIFY_PATH = "/merchant/postservice.php?form=2"
PAYU_VERIFY_COMMAND = "verify_payment"
# Our own page with the form that leads to PayU (payu_page.py).
PAYU_PAGE_PATH = "/payu/pay"
# PayU takes 25 characters at most: the order number, a hyphen and 12
# random letters, such as VA-7K3M-9QX2-4F7HQ2XK9MPA.
TXNID_LONGEST = 25
TXNID_RANDOM_LETTERS = PAYMENT_LETTERS
TXNID_SHAPE = re.compile(r"[A-Za-z0-9-]{1,25}")
# PayU's limits: productinfo 100 characters, firstname 60 (20 in the test
# system), email 50.
LONGEST_PRODUCT_INFO = 100
LONGEST_FIRST_NAME = 20
LONGEST_PAYU_EMAIL = 50
# PayU needs a first name. This one is sent when the order has no name.
NEUTRAL_FIRST_NAME = "Guest"
PRODUCT_INFO_FALLBACK = f"{SITE_NAME} report"
# The fields of the request hash, in PayU's order. Five empty ones and the
# salt follow.
REQUEST_HASH_FIELDS = (
    "key", "txnid", "amount", "productinfo", "firstname", "email",
    "udf1", "udf2", "udf3", "udf4", "udf5",
)
# The fields of the answer's hash after the salt, the status and five empty
# ones: the request's fields the other way round.
ANSWER_HASH_FIELDS = (
    "udf5", "udf4", "udf3", "udf2", "udf1", "email", "firstname",
    "productinfo", "amount", "txnid", "key",
)
EMPTY_HASH_FIELDS = 5
# PayU's status of a payment, and what it means for the order. Everything
# else, such as "pending", "initiated" or "in progress", is still open, but
# its txnid cannot be sent to PayU again: PayU refuses a txnid that was tried
# before ("Duplicate Transaction ID", docs.payu.in/docs/error-handling).
PAYU_STATES = {"success": "paid", "failure": "failed"}
# A "success" whose money is taken. "auth" (money held, not yet taken) waits.
CAPTURED = "captured"
# What the Verify Payment API says about a txnid that never reached PayU.
NOT_FOUND = "not found"
# An amount as PayU writes it, such as "299.00".
MONEY = re.compile(r"\d{1,9}(\.\d{1,2})?")


# What PayU writes where nothing went wrong.
NO_REASON = re.compile(r"\bno error\b|\bsuccess(ful)?\b", re.IGNORECASE)
LONGEST_REASON = 160


def failure_reason(entry: dict) -> str:
    """Takes PayU's details of a failed payment. Gives why it failed, in the
    words PayU has for buyers (field9) or its own (error_Message), or "".

    Codes say nothing to a buyer, and an address or a long number could
    belong to a person, so such texts are left out.
    """
    for name in ("field9", "error_Message"):
        text = entry.get(name)
        if not isinstance(text, str):
            continue
        text = " ".join(text.split())
        if (
            " " in text and len(text) <= LONGEST_REASON and text.isprintable()
            and not re.search(r"[@|<>]|\d{6}", text)
            and not NO_REASON.search(text)
        ):
            return text
    return ""


def payu_hash(text: str) -> str:
    """Takes the text to seal. Gives its SHA-512 in small hex letters, as
    PayU makes it."""
    return hashlib.sha512(text.encode("utf-8")).hexdigest()


def payment_hash_text(fields: Mapping[str, str], salt: str) -> str:
    """Takes the fields of a payment request and the salt. Gives the text
    whose hash PayU expects:
    key|txnid|amount|productinfo|firstname|email|udf1|...|udf5||||||SALT."""
    parts = [fields.get(name, "") for name in REQUEST_HASH_FIELDS]
    return "|".join(parts + [""] * EMPTY_HASH_FIELDS + [salt])


def answer_hash_text(fields: Mapping[str, str], salt: str) -> str:
    """Takes the fields of PayU's answer and the salt. Gives the text whose
    hash PayU sent along: SALT|status||||||udf5|...|udf1|email|firstname|
    productinfo|amount|txnid|key, with additional_charges| in front if PayU
    added charges. Older PayU accounts call this field additionalCharges."""
    parts = [salt, fields.get("status", "")] + [""] * EMPTY_HASH_FIELDS
    parts += [fields.get(name, "") for name in ANSWER_HASH_FIELDS]
    charges = (fields.get("additional_charges", "")
               or fields.get("additionalCharges", ""))
    if charges:
        parts.insert(0, charges)
    return "|".join(parts)


def rupees_text(paise: int) -> str:
    """Takes an amount in paise. Gives it as PayU writes it: 29900 is
    "299.00"."""
    return f"{paise // 100}.{paise % 100:02d}"


def paise_from(value: object) -> int:
    """Takes an amount from PayU, such as "299.00". Gives it in paise, or
    raises PaymentError if it is not a proper amount."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise PaymentError("PayU gave no proper amount")
    text = str(value).strip()
    if not MONEY.fullmatch(text):
        raise PaymentError("PayU gave no proper amount")
    return int(Decimal(text) * 100)


def plain_letters(text: str) -> str:
    """Takes text. Gives it without accents, so "José" is "Jose"."""
    loose = unicodedata.normalize("NFKD", text)
    return "".join(sign for sign in loose if not unicodedata.combining(sign))


def product_info(description: str) -> str:
    """Takes the description of the order. Gives PayU's productinfo: letters,
    digits, spaces, dots, commas and hyphens, 100 characters at most. A pipe
    would break the hash, so other signs become spaces."""
    text = re.sub(r"[^A-Za-z0-9.,-]+", " ", plain_letters(description))
    text = " ".join(text.split())[:LONGEST_PRODUCT_INFO].strip()
    return text or PRODUCT_INFO_FALLBACK


def first_name(name: str) -> str:
    """Takes the name for the report, or "". Gives PayU's firstname: English
    letters and spaces, 20 characters at most, or "Guest"."""
    text = re.sub(r"[^A-Za-z]+", " ", plain_letters(name))
    text = " ".join(text.split())[:LONGEST_FIRST_NAME].strip()
    return text or NEUTRAL_FIRST_NAME


def new_txnid(order_code: str) -> str:
    """Takes the order number. Gives a new txnid for one payment attempt:
    the order number, a hyphen and 12 random letters, which nobody can
    guess. PayU wants a new one for every attempt."""
    letters = "".join(
        secrets.choice(ALPHABET) for _ in range(TXNID_RANDOM_LETTERS)
    )
    room = TXNID_LONGEST - TXNID_RANDOM_LETTERS - 1
    prefix = re.sub(r"[^A-Za-z0-9-]", "", order_code)[:room]
    if not prefix:
        return letters
    return f"{prefix}-{letters}"


class PayUCheckout:
    """PayU's hosted checkout page (PAYMENT_MODE=payu).

    start() only makes a txnid and gives our own page /payu/pay/<txnid>
    (payu_page.py). There the buyer types an email address and a phone
    number, which PayU needs, and the next page sends them with the order's
    amount and the hash to PayU. Neither is stored. PayU sends the buyer
    back to /payu/back with a sealed answer, but only fetch(), a question
    from our server to the Verify Payment API, decides whether the order is
    paid. The key and the salt are never written to the log or into an
    error message.
    """

    # Real money moves, or with PAYU_ENV=test PayU's test money. Either way
    # the result comes from PayU.
    is_test = False
    # PayU sends a webhook again unless it gets 200 (see shop.py).
    notice_status = 200

    def __init__(
        self, key: str, salt: str, env: str, send: Sender = send_https,
        trial_paise: int | None = None,
    ):
        """Takes the merchant key and salt, "test" or "live", the function
        that sends requests (tests give a fake one) and, for the owner's
        trial purchases, the amount in paise PayU takes for every order
        (VAMA_TRIAL_RUPEES; None: the order's own price)."""
        if env not in PAYU_HOSTS:
            raise ValueError("PAYU_ENV must be test or live")
        hosts = PAYU_HOSTS[env]
        self.trial_paise = trial_paise
        self._key = key
        self._salt = salt
        self._send = send
        self.env = env
        self.uses_test_host = env == PAYU_TEST
        # The browser may send the payment form here, and follow PayU on to
        # its payment page (see app.py).
        self.checkout_origin = hosts.checkout
        self.redirect_origins = (hosts.page,)
        self.payment_url = hosts.checkout + PAYU_PAYMENT_PATH
        self._verify_url = hosts.verify + PAYU_VERIFY_PATH

    def __repr__(self) -> str:
        """Gives a name for the log that holds no key."""
        return f"PayUCheckout({self.env})"

    def charged(self, amount: int) -> int:
        """Takes an order's price in paise. Gives what PayU takes for it:
        the price itself, or the trial amount when VAMA_TRIAL_RUPEES is set."""
        return self.trial_paise or amount

    def start(
        self, order_code: str, amount: int, description: str, return_url: str
    ) -> Checkout:
        """Makes a txnid for one payment attempt. Gives it with our own page
        that leads to PayU. The shop stores the txnid with the order before
        the buyer is sent on. PayU sends the buyer back to /payu/back, not to
        return_url, because PayU allows short addresses only."""
        txnid = new_txnid(order_code)
        return Checkout(txnid, f"{PAYU_PAGE_PATH}/{txnid}")

    def form_fields(
        self, payment_id: str, amount: int, description: str, name: str,
        email: str, phone: str, back_url: str, taken: int | None = None,
    ) -> dict[str, str]:
        """Takes the txnid, the order's amount in paise and description, the
        name for the report (or ""), the buyer's checked email and phone,
        the address PayU sends the buyer back to, and what this attempt
        takes in paise (None: what PayU takes now, see charged). Gives the
        fields of the form for PayU, with the hash."""
        if taken is None:
            taken = self.charged(amount)
        fields = {
            "key": self._key,
            "txnid": payment_id,
            "amount": rupees_text(taken),
            "productinfo": product_info(description),
            "firstname": first_name(name),
            "email": email,
            "phone": phone,
            "surl": back_url,
            "furl": back_url,
        }
        for value in fields.values():
            if "|" in value:
                # The hash is the fields joined with "|".
                raise ValueError("A field for PayU holds a pipe sign")
        fields["hash"] = payu_hash(payment_hash_text(fields, self._salt))
        return fields

    def read_answer(self, fields: Mapping[str, str]) -> str | None:
        """Takes the fields that PayU sent to /payu/back or as a webhook.
        Gives their txnid if the hash is PayU's, otherwise None.

        The status in it is not used: fetch() asks PayU itself.
        """
        txnid = fields.get("txnid", "")
        given = fields.get("hash", "")
        if not TXNID_SHAPE.fullmatch(txnid) or not given:
            return None
        if fields.get("key", "") != self._key:
            return None
        right = payu_hash(answer_hash_text(fields, self._salt))
        if not secrets.compare_digest(given.lower().encode(), right.encode()):
            return None
        return txnid

    def read_notice(self, request: Request) -> str | None:
        """Takes a webhook of PayU (a form, like the answer to /payu/back).
        Gives its txnid if its hash is right, and fetch() then asks PayU."""
        return self.read_answer(request.form)

    def fetch(self, payment_id: str) -> Payment:
        """Asks PayU's Verify Payment API about a txnid. Gives the payment.

        "success" with the money taken is paid, and "failure" is failed, as
        PayU's failures (failed, cancelled, bounced, dropped) are final.
        "Not Found", "pending" and every other status are still open. Only a
        "Not Found" txnid may be sent to PayU again; for the others the next
        Pay makes a new one.

        The amount is "amt", the amount of our request, which the shop
        compares with the order. If PayU's "transaction_amount" differs (a
        convenience fee or a PayU offer), the log says so for the owner.
        """
        if not TXNID_SHAPE.fullmatch(payment_id):
            raise PaymentError("Not the id of a PayU payment")
        seal = payu_hash(
            f"{self._key}|{PAYU_VERIFY_COMMAND}|{payment_id}|{self._salt}"
        )
        body = urlencode({
            "key": self._key, "command": PAYU_VERIFY_COMMAND,
            "var1": payment_id, "hash": seal,
        }).encode()
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }
        status, answer = self._send("POST", self._verify_url, headers, body)
        if status != 200:
            raise PaymentError(f"PayU answered {status}")
        details = read_json(answer).get("transaction_details")
        if not isinstance(details, dict):
            raise PaymentError("PayU gave no transaction_details")
        entry = details.get(payment_id)
        if not isinstance(entry, dict):
            raise PaymentError("PayU answered about another payment")
        state = entry.get("status")
        if not isinstance(state, str) or not state.strip():
            raise PaymentError("PayU gave no status")
        state = state.strip().lower()
        if state == NOT_FOUND:
            # The buyer has not reached PayU with this txnid yet, so it may
            # still be sent.
            return Payment(payment_id, 0, "open")
        if entry.get("txnid") != payment_id:
            raise PaymentError("PayU answered about another payment")
        result = PAYU_STATES.get(state, "open")
        try:
            amount = paise_from(entry.get("amt"))
        except PaymentError:
            if result == "paid":
                raise
            # No money came, so the amount does not matter. An error here
            # would keep the buyer from trying again.
            amount = 0
        if result == "paid":
            taken = str(entry.get("unmappedstatus", "")).strip().lower()
            if taken != CAPTURED:
                return Payment(payment_id, amount, "open", reusable=False)
            self._note_other_amount(payment_id, amount, entry)
        if result == "open":
            return Payment(payment_id, amount, "open", reusable=False)
        reason = failure_reason(entry) if result == "failed" else ""
        return Payment(payment_id, amount, result, reason=reason)

    def _note_other_amount(
        self, payment_id: str, amount: int, entry: dict
    ) -> None:
        """Takes a paid txnid, its amt in paise and PayU's details. Writes a
        warning for the owner if PayU's transaction_amount is another
        amount. That happens with a convenience fee or a PayU offer. Only
        amt counts for the order, so the payment is not held up."""
        charged = entry.get("transaction_amount")
        try:
            if charged is None or paise_from(charged) == amount:
                return
        except PaymentError:
            # Only this note needs it. The paid order must still count.
            log.warning("PayU txnid %s: transaction_amount could not be "
                        "read. The order counts amt.", payment_id)
            return
        log.warning(
            "PayU txnid %s: amt is %s but transaction_amount is %s. A "
            "convenience fee or a PayU offer changed what the buyer paid. "
            "The order counts amt. Turn both off in the PayU Dashboard "
            "(README, Taking real payments).",
            payment_id, rupees_text(amount), rupees_text(paise_from(charged)),
        )
