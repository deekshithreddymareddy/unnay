"""A few threads that write paid reports, so that no page waits for minutes.

The text model can take minutes for a long report. While a request waits,
it holds one of the server's few threads (see serve.py), so a handful of
buyers could make the site slow for everyone. So the button only claims the
order (OrderStore.claim_writing, which lets one caller in) and hands the
writing to this pool. The request waits a moment, which is enough for the
built-in text, and then shows the order page, which says the report is being
written and looks again by itself.

A claim runs out after orders.WRITING_LIMIT, so that an order whose writer
stopped (for example in a restart) can be tried again. A job that waits in
the queue for a free thread has not started writing yet, so its claim could
run out while it waits, and the order page would offer the button again. So
while a job waits, the pool calls its keep_claim function every
keep_alive_seconds, which renews the claim in the database. Every process and
every page then sees that the report is being written. Once the job runs, it
renews the claim itself after each report, as before.

app.config["WRITERS"] says how many reports are written at the same time in
one process, default 8. serve.py sets it from VAMA_WRITERS. The writing mostly
waits for the text model, so more threads are cheap; the model's own limits
count more.
"""

import logging
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as WaitOver
from typing import Callable

log = logging.getLogger(__name__)

DEFAULT_WRITERS = 8
# How long the button's request waits for the writing to finish before it
# shows the page with "being written". The built-in text takes well under a
# second, so the buyer sees the report at once, as before.
DEFAULT_WAIT_SECONDS = 3.0
# How often the claim of a waiting job is renewed. Well below the 10 minutes
# of orders.WRITING_LIMIT, so a claim never runs out while its job waits.
DEFAULT_KEEP_ALIVE_SECONDS = 60.0


class WaitingJob:
    """A job in the queue that has not started, and how to keep its claim."""

    def __init__(self, keep_claim: Callable[[], None]):
        """Takes the function that renews the job's claim."""
        self.keep_claim = keep_claim
        self.started = False
        # Held while the claim is renewed and when the job starts, so the
        # job never starts in the middle of a renewal.
        self.lock = threading.Lock()


class WritingPool:
    def __init__(self, workers: int,
                 keep_alive_seconds: float = DEFAULT_KEEP_ALIVE_SECONDS):
        """Takes how many reports may be written at the same time, and how
        often the claims of waiting jobs are renewed."""
        self.workers = workers
        self.keep_alive_seconds = keep_alive_seconds
        self._pool = ThreadPoolExecutor(
            max_workers=workers, thread_name_prefix="report-writer"
        )
        self._waiting: set[WaitingJob] = set()
        self._waiting_lock = threading.Lock()
        # The thread that renews claims. It runs only while jobs wait.
        self._keeper: threading.Thread | None = None

    def start(self, job: Callable[[], None],
              keep_claim: Callable[[], None] | None = None) -> Future:
        """Takes a job that writes one order, and optionally a function that
        renews the order's claim. Starts the job when a thread is free, and
        until then calls keep_claim every keep_alive_seconds. Gives the
        job's future."""
        waiting = None
        if keep_claim is not None:
            waiting = WaitingJob(keep_claim)
            self._add_waiting(waiting)

        def run() -> None:
            """Marks the job as started, then runs it."""
            if waiting is not None:
                with waiting.lock:
                    waiting.started = True
                self._remove_waiting(waiting)
            job()

        try:
            return self._pool.submit(run)
        except RuntimeError:
            # The pool is stopping; nobody will run the job.
            if waiting is not None:
                self._remove_waiting(waiting)
            raise

    def waiting_count(self) -> int:
        """Gives how many jobs with a claim wait for a free thread."""
        with self._waiting_lock:
            return len(self._waiting)

    def _add_waiting(self, waiting: WaitingJob) -> None:
        """Takes a waiting job. Adds it, and starts the keeper if needed."""
        with self._waiting_lock:
            self._waiting.add(waiting)
            if self._keeper is None:
                self._keeper = threading.Thread(
                    target=self._keep_claims, name="report-claim-keeper",
                    daemon=True,
                )
                self._keeper.start()

    def _remove_waiting(self, waiting: WaitingJob) -> None:
        """Takes a job that started or will never start. Forgets it."""
        with self._waiting_lock:
            self._waiting.discard(waiting)

    def _keep_claims(self) -> None:
        """Renews the claims of the waiting jobs every keep_alive_seconds.

        Runs in its own thread, and ends when no job waits any more.
        """
        while True:
            time.sleep(self.keep_alive_seconds)
            with self._waiting_lock:
                if not self._waiting:
                    self._keeper = None
                    return
                waiting_now = list(self._waiting)
            for waiting in waiting_now:
                with waiting.lock:
                    if waiting.started:
                        continue
                    try:
                        waiting.keep_claim()
                    except Exception:
                        # The job finds out by itself if its claim is lost.
                        log.exception("Renewing a writing claim failed")

    @staticmethod
    def wait(job: Future, seconds: float) -> bool:
        """Takes a started job and a time. Gives True if it finished within
        that time. A job that raised also counts as finished; it logs its own
        faults."""
        try:
            job.result(timeout=seconds)
        except WaitOver:
            return False
        except Exception:  # logged by the job itself
            return True
        return True
