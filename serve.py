# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run the public website with waitress:  python serve.py

For a server, behind Caddy or nginx (see DEPLOY.md). For your own computer
"python app.py" stays the easy way.

This file does not read the .env file. A server gets its settings from its
own environment (for example a systemd EnvironmentFile), so it never picks up
PAYMENT_MODE=test from a file by accident. create_app also refuses test
payments on a public site.

Settings, all optional:
VAMA_HOST          the address to listen on, default 127.0.0.1 (only the
                   proxy on the same server can reach it).
VAMA_PORT          the port, default 8000.
VAMA_THREADS       how many requests are handled at once, default 8.
VAMA_CONNECTIONS   how many open connections are allowed, default 400.
VAMA_WRITERS       how many paid reports are written at the same time in
                   the background, default 8 (see vama_web/writing_pool.py).
VAMA_DRAWING_SLOTS how many requests may draw a PDF at the same time,
                   default 3; keep it well below VAMA_THREADS (see
                   vama_web/file_cache.py).
VAMA_SAMPLES_READY 1 (the default) draws the sample PDFs of the day in the
                   background at the start and after each midnight in
                   India, and works out the good dates of all cities; 0
                   leaves them to the first visitors.
PROXY_COUNT        set it to 1 behind one proxy (see vama_web/settings.py).

gunicorn (Linux only) can run the same app in several processes:
    gunicorn --workers 3 --threads 8 "serve:make_app()"
"""

import argparse
import logging
import sys

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DEFAULT_THREADS = 8
# Windows waits on at most 512 connections at a time.
DEFAULT_CONNECTIONS = 400
DEFAULT_WRITERS = 8
DEFAULT_DRAWING_SLOTS = 3


def whole_number(name: str, text: str, default: int) -> int:
    """Takes a setting's name, its text and a default. Gives the number.

    An empty text gives the default. Anything but a whole number above 0
    stops the start with a clear message.
    """
    if not text:
        return default
    if not text.isdigit() or int(text) < 1:
        raise RuntimeError(f"{name} must be a whole number above 0.")
    return int(text)


def server_options(settings: dict[str, str], platform: str) -> dict:
    """Takes the settings (such as os.environ) and sys.platform.

    Gives the options for waitress.serve.
    """
    def setting(name: str) -> str:
        """Takes a setting's name. Gives its text without spaces, or ""."""
        return str(settings.get(name, "")).strip()

    return {
        "host": setting("VAMA_HOST") or DEFAULT_HOST,
        "port": whole_number("VAMA_PORT", setting("VAMA_PORT"), DEFAULT_PORT),
        "threads": whole_number(
            "VAMA_THREADS", setting("VAMA_THREADS"), DEFAULT_THREADS
        ),
        "connection_limit": whole_number(
            "VAMA_CONNECTIONS", setting("VAMA_CONNECTIONS"),
            DEFAULT_CONNECTIONS,
        ),
        # poll() has no limit on the number of connections. Windows lacks it.
        "asyncore_use_poll": platform != "win32",
        # The Server header would only tell attackers what runs here.
        "ident": "",
        # The proxy and ProxyFix in the app deal with the forwarded headers.
        "clear_untrusted_proxy_headers": False,
    }


def app_settings(settings: dict[str, str]) -> dict:
    """Takes the settings (such as os.environ). Gives the app.config values
    that serve.py adds to create_app's own settings."""
    def setting(name: str) -> str:
        """Takes a setting's name. Gives its text without spaces, or ""."""
        return str(settings.get(name, "")).strip()

    samples_ready = setting("VAMA_SAMPLES_READY") or "1"
    if samples_ready not in ("0", "1"):
        raise RuntimeError("VAMA_SAMPLES_READY must be 0 or 1.")
    return {
        "WRITERS": whole_number(
            "VAMA_WRITERS", setting("VAMA_WRITERS"), DEFAULT_WRITERS
        ),
        "DRAWING_SLOTS": whole_number(
            "VAMA_DRAWING_SLOTS", setting("VAMA_DRAWING_SLOTS"),
            DEFAULT_DRAWING_SLOTS,
        ),
        "SAMPLES_READY": samples_ready == "1",
    }


def make_app(config: dict | None = None):
    """Gives the app with the settings of this process's environment.

    Takes optional app.config values, used by the tests.
    For gunicorn:  gunicorn "serve:make_app()"
    """
    import os

    from vama_web import create_app
    from vama_web.downloads import start_making_samples_ready
    from vama_web.payment_watch import start_payment_watch

    app = create_app(app_settings(dict(os.environ)) | (config or {}))
    if app.config.get("SAMPLES_READY"):
        start_making_samples_ready(app)
    start_payment_watch(app)
    return app


def read_arguments(argv: list[str]) -> dict[str, str]:
    """Takes the command line. Gives the settings it overrides."""
    parser = argparse.ArgumentParser(
        description="Run the website with waitress."
    )
    parser.add_argument("--host", help=f"default {DEFAULT_HOST}")
    parser.add_argument("--port", help=f"default {DEFAULT_PORT}")
    parser.add_argument("--threads", help=f"default {DEFAULT_THREADS}")
    arguments = parser.parse_args(argv)
    given = {
        "VAMA_HOST": arguments.host,
        "VAMA_PORT": arguments.port,
        "VAMA_THREADS": arguments.threads,
    }
    overrides = {}
    for name, value in given.items():
        if value is not None:
            overrides[name] = value
    return overrides


def main(argv: list[str] | None = None) -> None:
    """Makes the app and serves it until the process is stopped."""
    import os

    import waitress

    if argv is None:
        argv = sys.argv[1:]
    # Faults and warnings go to the screen, or the journal under systemd.
    # Nothing here logs the addresses of pages, which are private keys.
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = dict(os.environ)
    settings.update(read_arguments(argv))
    options = server_options(settings, sys.platform)
    app = make_app()
    print(
        f"Serving on http://{options['host']}:{options['port']} with "
        f"{options['threads']} threads, "
        f"{app.extensions['writing_pool'].workers} report writers "
        f"(environment: "
        f"{app.config['ENV_NAME']}, payments: "
        f"{app.config['PAYMENT_MODE'] or 'off'})",
        flush=True,
    )
    waitress.serve(app, **options)


if __name__ == "__main__":
    main()
