"""Settings that come from environment variables or the private .env file.

VAMA_ENV           "development" on your own computer. Anything else, also
                   nothing, means "production": a public site.
SECRET_KEY         a long random text that signs the form tokens.
PAYMENT_MODE       how payments are taken (see payments.py):
                   "test": pretend payments, only on your own computer;
                   "razorpay_link": a Razorpay Payment Link for each order,
                   with RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET (Razorpay
                   Dashboard, API Keys) and RAZORPAY_WEBHOOK_SECRET (the
                   secret of the webhook to SITE_URL/payment-notice);
                   "manual_link": one fixed payment link VAMA_PAYMENT_LINK
                   (https:// or upi://), and the owner marks orders paid
                   on /owner/payments, so VAMA_OWNER_KEY is needed too;
                   "payu": PayU's hosted checkout, with PAYU_KEY and
                   PAYU_SALT (PayU Dashboard, Developer, API Keys) and
                   PAYU_ENV, "test" or "live". A public site needs "live"
                   and SITE_URL. VAMA_TRIAL_RUPEES (a whole number, such
                   as 1) makes PayU take only that much for every order,
                   for the owner's own trial purchases; pages still show
                   the real prices. A public site also needs
                   VAMA_TRIAL_UNTIL, the last day of the trial, such as
                   2027-01-15. Without it, or after that day, the site
                   takes the real prices.
                   Anything else, also nothing: nothing is on sale.
PAYU_SHOWN_NAME    the seller name that PayU's payment page shows, when it is
                   not the name of the site (PayU takes it from the account).
                   The step before PayU's page then tells the buyer.
AI_WRITING         "on" lets Claude write the reports, and
ANTHROPIC_API_KEY  is the key for that (both are read in vama/writer.py).
VAMA_LEGAL_NAME, VAMA_ADDRESS and more
                   who sells here (see business.py). A public site needs
                   these two for real payments.
VAMA_CONTACT       email address or phone number shown to visitors.
SITE_URL           the public address, such as https://example.com.
SOURCE_URL         where the source code of this site is published. Every page
                   links to it, because the AGPL licence asks for that.
PROXY_COUNT        how many of your own proxies stand in front of the site.
MAIL_HOST, MAIL_PORT, MAIL_USER, MAIL_PASSWORD, MAIL_FROM
                   the account that sends order links (see mailer.py).
VAMA_OWNER_KEY     a long random key that switches on the owner's page
                   /owner/stats?key=... (see owner_page.py). Not set: off.
"""

import logging
import os
import re
import secrets
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .payments import (
    PAYU_HOSTS, ManualLink, PaymentProvider, PayUCheckout, RazorpayLinks,
    TestPayments,
)

log = logging.getLogger(__name__)

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
TEST_MODE = "test"
RAZORPAY_LINK_MODE = "razorpay_link"
MANUAL_LINK_MODE = "manual_link"
PAYU_MODE = "payu"
# A PayU merchant key is a short code of letters and digits, such as "gtKFFx".
PAYU_KEY_SHAPE = re.compile(r"[A-Za-z0-9]{4,64}")
# The salt is a longer secret. A pipe or a space in it would break the hash.
PAYU_SALT_SHAPE = re.compile(r"[^|\s]{8,512}")
# A name as PayU prints it: letters, digits and a few signs, 40 at most.
SHOWN_NAME_SHAPE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .&'-]{0,39}")
# Razorpay's key ids start with one of these.
RAZORPAY_KEY_STARTS = ("rzp_test_", "rzp_live_")
# A payment page, or a UPI link such as upi://pay?pa=name@bank&pn=Name.
PAYMENT_LINK_SHAPE = re.compile(r"(https://[^/?#\s]+\S*|upi://pay\?\S+)")
INDIA = timezone(timedelta(hours=5, minutes=30))
DEVELOPMENT = "development"
PRODUCTION = "production"

SHORTEST_KEY = 32
# A random key of 32 characters or more has far more different ones than this.
FEWEST_DIFFERENT_CHARACTERS = 8
# Words from example files. They are looked for without hyphens and spaces.
PLACEHOLDERS = (
    "changeme", "changethis", "replaceme", "replacethis", "placeholder",
    "yoursecret", "yourkey", "secretkey", "example", "insecure",
)
# Stands in the footer until the real address is set. It leads nowhere.
SOURCE_PLACEHOLDER = "https://github.com/YOUR-NAME/unnay"
HOW_TO_MAKE_A_KEY = (
    "Make one with:  "
    "python -c \"import secrets; print(secrets.token_hex(32))\""
)


def load_env_file(path: Path = ENV_FILE) -> None:
    """Takes a file of NAME=value lines and sets them as environment variables.

    Gives nothing back. A variable that is already set keeps its value. Only
    the commands for your own computer call this, so a server never picks up
    test mode from a file by accident.
    """
    if not path.exists():
        return
    # Notepad may put an invisible mark at the start. utf-8-sig removes it.
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip().strip("\"'")
        if name and value and name not in os.environ:
            os.environ[name] = value


def read_setting(name: str) -> str:
    """Takes a variable name. Gives its text, or "" if it is not set."""
    return os.environ.get(name, "").strip()


def proxy_count() -> int:
    """Gives the PROXY_COUNT setting, or 0 if it is not set."""
    text = read_setting("PROXY_COUNT")
    if not text:
        return 0
    if not text.isdigit():
        raise RuntimeError("PROXY_COUNT must be a whole number, such as 1.")
    return int(text)


def source_url() -> str:
    """Gives the SOURCE_URL setting, or the placeholder if it is not set."""
    return read_setting("SOURCE_URL") or SOURCE_PLACEHOLDER


def is_placeholder(address: str) -> bool:
    """Takes a source address. Tells whether YOUR-NAME is still in it."""
    return "your-name" in address.lower()


def payment_mode() -> str:
    """Gives the PAYMENT_MODE setting in lower case, or "" if it is not set."""
    return read_setting("PAYMENT_MODE").lower()


def razorpay_from_environment() -> RazorpayLinks:
    """Gives Razorpay Payment Links with the keys from the settings.

    Stops the site with a clear message if a key is missing or is not a
    Razorpay key. The message names the settings, never their values.
    """
    names = ("RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET",
             "RAZORPAY_WEBHOOK_SECRET")
    values = {
        "RAZORPAY_KEY_ID": read_setting("RAZORPAY_KEY_ID"),
        "RAZORPAY_KEY_SECRET": read_setting("RAZORPAY_KEY_SECRET"),
        "RAZORPAY_WEBHOOK_SECRET": read_setting("RAZORPAY_WEBHOOK_SECRET"),
    }
    missing = [name for name in names if not values[name]]
    if missing:
        raise RuntimeError(
            f"PAYMENT_MODE={RAZORPAY_LINK_MODE} needs {', '.join(missing)}. "
            "The key id and secret are in the Razorpay Dashboard under "
            "Account & Settings, API Keys. The webhook secret is the one you "
            "chose for the webhook to /payment-notice. See README.md, "
            "\"Taking real payments\"."
        )
    if not values["RAZORPAY_KEY_ID"].startswith(RAZORPAY_KEY_STARTS):
        raise RuntimeError(
            "RAZORPAY_KEY_ID must start with rzp_test_ or rzp_live_. Copy it "
            "again from the Razorpay Dashboard."
        )
    return RazorpayLinks(
        values["RAZORPAY_KEY_ID"], values["RAZORPAY_KEY_SECRET"],
        values["RAZORPAY_WEBHOOK_SECRET"],
    )


def manual_link_from_environment() -> ManualLink:
    """Gives the owner's fixed payment link from VAMA_PAYMENT_LINK.

    Stops the site with a clear message if it is missing or is not an
    https:// or upi:// link.
    """
    link = read_setting("VAMA_PAYMENT_LINK")
    if not link:
        raise RuntimeError(
            f"PAYMENT_MODE={MANUAL_LINK_MODE} needs VAMA_PAYMENT_LINK: your "
            "payment page (https://...) or UPI link (upi://pay?pa=...)."
        )
    if not PAYMENT_LINK_SHAPE.fullmatch(link):
        raise RuntimeError(
            "VAMA_PAYMENT_LINK must start with https:// and a domain, or with "
            "upi://pay?, and hold no spaces."
        )
    return ManualLink(link)


def payu_from_environment() -> PayUCheckout:
    """Gives PayU's hosted checkout with PAYU_KEY, PAYU_SALT and PAYU_ENV.

    Stops the site with a clear message if one is missing or looks wrong.
    The message names the settings, never their values.
    """
    names = ("PAYU_KEY", "PAYU_SALT", "PAYU_ENV")
    values = {name: read_setting(name) for name in names}
    missing = [name for name in names if not values[name]]
    if missing:
        raise RuntimeError(
            f"PAYMENT_MODE={PAYU_MODE} needs {', '.join(missing)}. The key "
            "and salt are in the PayU Dashboard under Developer, API Keys. "
            "PAYU_ENV is test or live. See README.md, \"Taking real "
            "payments\"."
        )
    if not PAYU_KEY_SHAPE.fullmatch(values["PAYU_KEY"]):
        raise RuntimeError(
            "PAYU_KEY must be the merchant key from the PayU Dashboard: "
            "letters and digits only. Copy it again."
        )
    if not PAYU_SALT_SHAPE.fullmatch(values["PAYU_SALT"]):
        raise RuntimeError(
            "PAYU_SALT must be the salt from the PayU Dashboard, without "
            "spaces. Copy it again."
        )
    env = values["PAYU_ENV"].lower()
    if env not in PAYU_HOSTS:
        raise RuntimeError("PAYU_ENV must be test or live.")
    return PayUCheckout(
        values["PAYU_KEY"], values["PAYU_SALT"], env,
        trial_paise=trial_paise_from_environment(),
    )


def payu_shown_name() -> str:
    """Gives the seller name that PayU's page shows (PAYU_SHOWN_NAME), or ""
    when it is not set or is not a plain name of 40 letters at most."""
    name = " ".join(read_setting("PAYU_SHOWN_NAME").split())
    return name if SHOWN_NAME_SHAPE.fullmatch(name) else ""


def trial_paise_from_environment() -> int | None:
    """Gives VAMA_TRIAL_RUPEES in paise, or None when it is not set.

    For the owner's own trial purchases: PayU then takes this amount for
    every order, while every page still shows the real price. A public site
    ends the trial by itself (see trial_is_over), so a forgotten line cannot
    sell every report for a rupee.
    """
    text = read_setting("VAMA_TRIAL_RUPEES")
    if not text:
        return None
    if not text.isdigit() or int(text) < 1:
        raise RuntimeError(
            "VAMA_TRIAL_RUPEES must be a whole number of rupees, such as 1."
        )
    if environment_name() == PRODUCTION and trial_is_over():
        log.error(
            "VAMA_TRIAL_RUPEES is ignored, and buyers pay the real prices. "
            "On a public site a trial needs VAMA_TRIAL_UNTIL with today or a "
            "later day. scripts/setup_server.py --payments sets both."
        )
        return None
    log.warning(
        "VAMA_TRIAL_RUPEES is set: PayU takes only Rs %s for every order. "
        "Remove it from the settings before the site opens to buyers.", text,
    )
    return int(text) * 100


def trial_is_over() -> bool:
    """Tells whether VAMA_TRIAL_UNTIL is missing, wrong or before today in
    India."""
    try:
        last_day = date.fromisoformat(read_setting("VAMA_TRIAL_UNTIL"))
    except ValueError:
        return True
    return datetime.now(INDIA).date() > last_day


def payments_for_mode(mode: str) -> PaymentProvider | None:
    """Takes the payment mode. Gives the payment service, or None for no sales.

    Stops the site if the mode needs a setting that is missing.
    """
    if mode == TEST_MODE:
        return TestPayments()
    if mode == RAZORPAY_LINK_MODE:
        return razorpay_from_environment()
    if mode == MANUAL_LINK_MODE:
        return manual_link_from_environment()
    if mode == PAYU_MODE:
        return payu_from_environment()
    return None


# --- Your own computer, or a public site -----------------------------------

def environment_name() -> str:
    """Gives "development" if VAMA_ENV says so, otherwise "production".

    A forgotten or misspelled setting must never make a public site unsafe.
    """
    if read_setting("VAMA_ENV").lower() == DEVELOPMENT:
        return DEVELOPMENT
    return PRODUCTION


def key_problem(key: str) -> str:
    """Takes the SECRET_KEY. Gives what is wrong with it, or ""."""
    if not key:
        return "SECRET_KEY is missing."
    if len(key) < SHORTEST_KEY:
        return f"SECRET_KEY is shorter than {SHORTEST_KEY} characters."
    plain = re.sub("[^a-z0-9]", "", key.lower())
    for word in PLACEHOLDERS:
        if word in plain:
            return "SECRET_KEY is a text from an example, not a random one."
    if len(set(key)) < FEWEST_DIFFERENT_CHARACTERS:
        return "SECRET_KEY is not random."
    return ""


def check_environment(config: dict) -> None:
    """Takes the filled app.config. Stops a public site that is not safe.

    On your own computer a missing SECRET_KEY becomes a random one, which is
    new after every start.
    """
    if config["ENV_NAME"] == DEVELOPMENT:
        if not config["SECRET_KEY"]:
            config["SECRET_KEY"] = secrets.token_hex(32)
        return
    config["ENV_NAME"] = PRODUCTION

    if config["DEBUG"]:
        raise RuntimeError(
            "FLASK_DEBUG is only for your own computer. On a public site it "
            "would show the code to visitors."
        )
    payments = config["PAYMENTS"]
    mode = str(config["PAYMENT_MODE"]).strip().lower()
    pretend = isinstance(payments, TestPayments)
    if mode == TEST_MODE or pretend or (payments and payments.is_test):
        raise RuntimeError(
            "PAYMENT_MODE=test is only for your own computer. On a public "
            "site everyone would get reports for free. Remove it, or set "
            "VAMA_ENV=development if this is your own computer."
        )
    if isinstance(payments, RazorpayLinks) and payments.uses_test_keys:
        raise RuntimeError(
            "RAZORPAY_KEY_ID is a test key (rzp_test_). On a public site "
            "everyone could get reports with Razorpay's test cards. Use the "
            "live keys here, and the test keys with VAMA_ENV=development on "
            "your own computer."
        )
    if isinstance(payments, PayUCheckout) and payments.uses_test_host:
        raise RuntimeError(
            "PAYU_ENV=test sends buyers to PayU's test system. On a public "
            "site everyone could get reports with PayU's test cards. Set "
            "PAYU_ENV=live with the live key and salt here, and use test "
            "with VAMA_ENV=development on your own computer."
        )
    if isinstance(payments, PayUCheckout) and not config["SITE_URL"]:
        # Otherwise the address PayU sends buyers back to would be built
        # from the request, and the sender of a request can write anything.
        raise RuntimeError(
            "PAYMENT_MODE=payu needs SITE_URL, because PayU sends the buyer "
            "back to it."
        )
    if payments and not config["BUSINESS"].is_named:
        raise RuntimeError(
            "Real payments are on but VAMA_LEGAL_NAME or VAMA_ADDRESS is "
            "missing. Buyers must see who they buy from and where (Consumer "
            "Protection (E-Commerce) Rules, 2020). Set both, see business.py."
        )
    problem = key_problem(config["SECRET_KEY"])
    if problem:
        raise RuntimeError(
            f"{problem} A public site needs a random one. {HOW_TO_MAKE_A_KEY}"
        )
    source = config["SOURCE_URL"]
    is_address = re.fullmatch(r"https://[^/?#\s]+\S*", source)
    if is_placeholder(source) or not is_address:
        raise RuntimeError(
            "SOURCE_URL is missing. Visitors of a public site must be able to "
            "get its source code (AGPL licence, section 13). Set it to the "
            "https address where the code of this version is published."
        )
    site_url = config["SITE_URL"]
    if site_url and not re.fullmatch(r"https://[^/?#\s]+[^?#\s]*", site_url):
        raise RuntimeError(
            "SITE_URL must start with https:// and a domain, such as "
            "https://example.com"
        )
    if config["MAILER"] and not site_url:
        # Without it the link would be built from the address in the request,
        # and the sender of the request can write anything there.
        raise RuntimeError(
            "The MAIL settings need SITE_URL, because it is in the link that "
            "is sent."
        )
