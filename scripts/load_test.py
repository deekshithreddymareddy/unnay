# SPDX-License-Identifier: AGPL-3.0-or-later
"""Drive a running copy of the site with many visitors at once.

    python scripts/load_test.py --site http://127.0.0.1:5097 --visitors 200

Several --site addresses spread the visitors over several processes of the
same site, as Caddy or nginx would; each visitor stays with one of them.

Only the standard library: threads and urllib. Every visitor is a thread
with its own cookies that walks one of four ways through the site:

  browse  the first page, the learn pages, a sample report, the method page
          and the style sheet;
  free    the panchang, a rashifal, wedding dates, good dates and a match
          (not in the usual mix: --mix free=100);
  kundli  the first page, the birth form, the kundli page and, for one in
          three, the kundli PDF;
  buy     a kundli, an order, a pretend payment, the writing of the report,
          the order page and the report PDF twice.

"buy" needs a site with PAYMENT_MODE=test, so only ever run it against a
throw-away copy on your own computer, never against the public site. Start
that copy with PROXY_COUNT=1: each visitor then sends its own made-up address
in X-Forwarded-For, as a proxy would, so that the rate limits count each
visitor on its own, as they would for real visitors.

At the end it prints the requests per second, the median and 95th-percentile
times and the errors, in all and for each kind of request.

When many PDF files are being drawn, the site answers a download with a
short page that tries again by itself (503 with Retry-After; see
vama_web/file_cache.py, DrawingBusy). A visitor here does the same, like a
browser: it waits and asks again. Those quick answers are counted as
"<kind> (busy)", and "<kind> (whole wait)" is the time from the first ask
to the file.
"""

import argparse
import http.cookiejar
import json
import random
import re
import statistics
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date

TOKEN_FIELD = re.compile(r'name="csrf_token" value="([^"]+)"')
LEARN_LINK = re.compile(r'href="(/learn/[a-z0-9-]+)"')
SAMPLE_IDS = ("spouse", "career", "love", "wealth", "yogas")
# A city in the site's list of places (Hyderabad).
PLACE_ID = "1269843"
WAYS = ("browse", "free", "kundli", "buy")
# For the free pages. The site shows this year and the next one.
CITIES = ("delhi", "mumbai", "hyderabad", "bengaluru", "chennai", "kolkata")
OCCASIONS = ("griha-pravesh", "vehicle-purchase", "shop-opening",
             "property-registration")
RASHIS = ("mesha", "simha", "tula", "meena")
YEARS = (date.today().year, date.today().year + 1)
# The longest wait for one answer. A report PDF can take a while on a busy
# server without the file cache.
TIMEOUT = 300
# The longest wait for a report to be written in the background.
WRITING_WAIT = 120
# How often a visitor asks again for a file while the site is busy.
BUSY_TRIES = 30
# The end of the label of the time from the first ask to the file. Not a
# request of its own, so it is left out of the totals.
WHOLE_WAIT = " (whole wait)"


@dataclass
class Result:
    """One request: its label, status, time in seconds and size."""

    label: str
    status: int
    seconds: float
    size: int
    error: str = ""


@dataclass
class Tally:
    """All results of a run, shared by the visitor threads."""

    results: list[Result] = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def add(self, result: Result) -> None:
        """Takes one result and keeps it."""
        with self.lock:
            self.results.append(result)


class KeepRedirects(urllib.request.HTTPRedirectHandler):
    """Gives a redirect back as it is, so that each step is timed alone."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Follows no redirect."""
        return None


@dataclass
class Answer:
    """What one request gave: status, headers and body."""

    status: int
    headers: dict
    body: bytes

    @property
    def location(self) -> str:
        """Gives the Location header, or ""."""
        return self.headers.get("Location", "")

    @property
    def text(self) -> str:
        """Gives the body as text."""
        return self.body.decode("utf-8", "replace")


class Visitor:
    """One simulated visitor with its own cookies and internet address."""

    def __init__(self, site: str, tally: Tally, number: int):
        """Takes the site's address, the shared tally and a number."""
        self.site = site.rstrip("/")
        self.tally = tally
        self.address = f"10.{number // 65536 % 256}.{number // 256 % 256}." \
                       f"{number % 256}"
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
            KeepRedirects(),
        )
        self.token = ""

    def request(
        self, label: str, path: str, form: dict | None = None,
        expected: tuple[int, ...] = (200,), busy_label: str = "",
    ) -> Answer | None:
        """Takes a label, a path or address, an optional form, the expected
        statuses and the label for a busy answer (503), if one may come.

        Sends it, records the time, and gives the answer, or None after an
        error. A form gets the CSRF token of the last page.
        """
        address = path if path.startswith("http") else self.site + path
        data = None
        if form is not None:
            form = dict(form)
            form["csrf_token"] = self.token
            data = urllib.parse.urlencode(form).encode()
        sent = urllib.request.Request(
            address, data=data, headers={"X-Forwarded-For": self.address},
        )
        start = time.perf_counter()
        try:
            try:
                with self.opener.open(sent, timeout=TIMEOUT) as reply:
                    answer = Answer(reply.status, dict(reply.headers),
                                    reply.read())
            except urllib.error.HTTPError as reply:
                answer = Answer(reply.code, dict(reply.headers), reply.read())
        except Exception as error:  # a refused or cut connection, a timeout
            seconds = time.perf_counter() - start
            self.tally.add(Result(label, 0, seconds, 0, error_name(error)))
            return None
        seconds = time.perf_counter() - start
        problem = ""
        if busy_label and answer.status == 503:
            label = busy_label
        elif answer.status not in expected:
            problem = f"status {answer.status}"
        self.tally.add(
            Result(label, answer.status, seconds, len(answer.body), problem)
        )
        found = TOKEN_FIELD.search(answer.text) if answer.body else None
        if found:
            self.token = found.group(1)
        return None if problem else answer

    def download(self, label: str, path: str) -> Answer | None:
        """Takes a label and a file's path. Asks for the file like a
        browser on the site's busy page: after a busy answer it waits the
        Retry-After time and asks again. Gives the last answer, or None."""
        start = time.perf_counter()
        for _ in range(BUSY_TRIES):
            answer = self.request(
                label, path, busy_label=f"{label} (busy)"
            )
            if answer is None or answer.status != 503:
                break
            time.sleep(int(answer.headers.get("Retry-After", "5")))
        else:
            self.tally.add(Result(
                f"{label}{WHOLE_WAIT}", 503, time.perf_counter() - start, 0,
                "still busy",
            ))
            return None
        if answer is not None:
            self.tally.add(Result(
                f"{label}{WHOLE_WAIT}", answer.status,
                time.perf_counter() - start, len(answer.body),
            ))
        return answer

    def birth_form(self) -> dict:
        """Gives a random birth form, so that each visitor has a new chart."""
        return {
            "day": str(random.randint(1, 28)),
            "month": str(random.randint(1, 12)),
            "year": str(random.randint(1970, 2004)),
            "hour": str(random.randint(1, 12)),
            "minute": str(random.randint(0, 59)),
            "ampm": random.choice(("AM", "PM")),
            "place": PLACE_ID,
        }

    def browse(self) -> None:
        """The first page, learn pages, a sample, the method, the style."""
        home = self.request("home", "/")
        learn = self.request("learn", "/learn")
        if learn:
            links = LEARN_LINK.findall(learn.text)
            if links:
                self.request("learn page", random.choice(links))
        kind = random.choice(SAMPLE_IDS)
        # The spouse report is the sample at /sample-report itself.
        sample = "/sample-report"
        if kind != "spouse":
            sample = f"/sample-report/{kind}"
        self.download("sample page", sample)
        self.request("method", "/method")
        if home:
            self.request("static", "/static/style.css")

    def free(self) -> None:
        """The free pages that search engines and WhatsApp bring people to."""
        city = random.choice(CITIES)
        year = random.choice(YEARS)
        occasion = random.choice(OCCASIONS)
        rashi = random.choice(RASHIS)
        self.request("panchang", f"/panchang/{city}")
        self.request("rashifal", f"/rashifal/{year}/{rashi}")
        self.request("wedding dates", f"/wedding-dates/{year}/{city}")
        self.request("good dates", f"/muhurat/{occasion}/{year}/{city}")
        self.request(
            "star match", "/star-match?groom=rohini-2&bride=hasta-1"
        )

    def make_kundli(self) -> str:
        """The first page and the birth form. Gives the kundli's path."""
        if not self.request("home", "/"):
            return ""
        saved = self.request(
            "save kundli", "/kundli", self.birth_form(), expected=(303,)
        )
        if not saved:
            return ""
        path = urllib.parse.urlsplit(saved.location).path
        self.request("kundli page", path)
        return path

    def kundli(self) -> None:
        """A kundli, and for one visitor in three its PDF."""
        path = self.make_kundli()
        if path and random.random() < 1 / 3:
            self.download("kundli pdf", f"{path}/kundli.pdf")

    def buy(self) -> None:
        """A kundli, an order, a pretend payment, the report and its PDF."""
        path = self.make_kundli()
        if not path:
            return
        token = path.rsplit("/", 1)[1]
        made = self.request(
            "new order", "/order", {"kundli": token, "report": "career"},
            expected=(303,),
        )
        if not made:
            return
        order = urllib.parse.urlsplit(made.location).path
        if not self.request("order page", order):
            return
        started = self.request("pay", f"{order}/pay", {}, expected=(303,))
        if not started:
            return
        payment = urllib.parse.urlsplit(started.location).path
        self.request("test payment page", payment)
        self.request(
            "test payment", payment, {"result": "paid"}, expected=(303,)
        )
        self.request("order page", order)
        self.request("write report", f"{order}/report", {}, expected=(303,))
        give_up = time.monotonic() + WRITING_WAIT
        while time.monotonic() < give_up:
            page = self.request("order page", order)
            if page is None or "data-writing" not in page.text:
                break
            time.sleep(1)
        self.download("report pdf", f"{order}/report.pdf")
        # People often download again, for example on a second device.
        self.download("report pdf again", f"{order}/report.pdf")

    def walk(self, way: str) -> None:
        """Takes one of WAYS and walks that way once."""
        try:
            getattr(self, way)()
        except Exception as error:  # a fault in this script, not the site
            self.tally.add(Result(way, 0, 0.0, 0, repr(error)))


def error_name(error: Exception) -> str:
    """Takes an error of urllib. Gives its kind, such as
    "ConnectionRefusedError" or "TimeoutError"."""
    reason = getattr(error, "reason", None)
    if isinstance(reason, Exception):
        return type(reason).__name__
    return type(error).__name__


def percentile(times: list[float], share: float) -> float:
    """Takes times and a share such as 0.95. Gives that percentile."""
    ordered = sorted(times)
    if not ordered:
        return 0.0
    place = min(len(ordered) - 1, int(round(share * (len(ordered) - 1))))
    return ordered[place]


def summary(results: list[Result], seconds: float) -> dict:
    """Takes all results and the run's length. Gives the figures.

    The totals count requests; the "whole wait" rows are only in by_label,
    except that a file that never came counts as an error.
    """
    errors = [result for result in results if result.error]
    results_of_requests = [
        result for result in results if not result.label.endswith(WHOLE_WAIT)
    ]
    times = [result.seconds for result in results_of_requests]
    by_label = {}
    for label in sorted({result.label for result in results}):
        own = [result for result in results if result.label == label]
        own_times = [result.seconds for result in own]
        by_label[label] = {
            "requests": len(own),
            "median_ms": round(statistics.median(own_times) * 1000),
            "p95_ms": round(percentile(own_times, 0.95) * 1000),
            "errors": sum(1 for result in own if result.error),
        }
    error_kinds = {}
    for result in errors:
        key = f"{result.label}: {result.error}"
        error_kinds[key] = error_kinds.get(key, 0) + 1
    return {
        "requests": len(results_of_requests),
        "seconds": round(seconds, 1),
        "requests_per_second": round(len(results_of_requests) / seconds, 1),
        "median_ms": round(statistics.median(times) * 1000) if times else 0,
        "p95_ms": round(percentile(times, 0.95) * 1000),
        "errors": len(errors),
        "error_kinds": error_kinds,
        "by_label": by_label,
    }


def read_mix(text: str) -> list[tuple[str, int]]:
    """Takes "browse=60,kundli=30,buy=10". Gives the ways and their weights."""
    mix = []
    for part in text.split(","):
        way, _, weight = part.partition("=")
        if way not in WAYS or not weight.isdigit():
            raise SystemExit(f"Unknown part of --mix: {part}")
        mix.append((way, int(weight)))
    return mix


def run(sites: list[str], visitors: int, mix: list[tuple[str, int]],
        ramp: float) -> dict:
    """Takes the site's addresses, the number of visitors, the mix and the
    ramp-up time.

    Starts all visitors within the ramp-up time, waits for all, and gives
    the summary.
    """
    tally = Tally()
    ways = [way for way, _ in mix]
    weights = [weight for _, weight in mix]
    threads = []
    start = time.perf_counter()
    for number in range(visitors):
        way = random.choices(ways, weights)[0]
        site = sites[number % len(sites)]
        visitor = Visitor(site, tally, number + 1)
        thread = threading.Thread(target=visitor.walk, args=(way,))
        thread.start()
        threads.append(thread)
        if visitors > 1:
            time.sleep(ramp / visitors)
    for thread in threads:
        thread.join()
    return summary(tally.results, time.perf_counter() - start)


def print_summary(visitors: int, figures: dict) -> None:
    """Takes the number of visitors and the summary, and prints a table."""
    print(
        f"\n{visitors} visitors: {figures['requests']} requests in "
        f"{figures['seconds']} s = {figures['requests_per_second']} per "
        f"second; median {figures['median_ms']} ms, 95% under "
        f"{figures['p95_ms']} ms; {figures['errors']} errors"
    )
    print(f"  {'request':30s} {'count':>6s} {'median':>8s} {'95%':>8s} "
          f"{'errors':>6s}")
    for label, row in figures["by_label"].items():
        print(f"  {label:30s} {row['requests']:6d} {row['median_ms']:6d} ms "
              f"{row['p95_ms']:6d} ms {row['errors']:6d}")
    for kind, number in figures["error_kinds"].items():
        print(f"  error {kind}: {number}")


def main(argv: list[str] | None = None) -> None:
    """Reads the command line, runs the test and prints the figures."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--site", nargs="+", default=["http://127.0.0.1:5097"])
    parser.add_argument("--visitors", type=int, nargs="+", default=[50])
    parser.add_argument("--mix", default="browse=60,kundli=30,buy=10")
    parser.add_argument("--ramp", type=float, default=5.0,
                        help="seconds over which the visitors arrive")
    parser.add_argument("--json", help="also write the figures to this file")
    parser.add_argument("--seed", type=int, default=1)
    arguments = parser.parse_args(argv)
    random.seed(arguments.seed)
    mix = read_mix(arguments.mix)
    every = {}
    for visitors in arguments.visitors:
        figures = run(arguments.site, visitors, mix, arguments.ramp)
        print_summary(visitors, figures)
        every[str(visitors)] = figures
    if arguments.json:
        with open(arguments.json, "w", encoding="utf-8") as file:
            json.dump(every, file, indent=2)


if __name__ == "__main__":
    sys.exit(main())
