# Running the public site

## The quick way

A program sets up a new server for you. It was tried on a fresh Ubuntu 24.04 on 24 and 29 December
2026: a few answers, and the site ran after about two minutes. Rent a server with **Ubuntu 24.04** (or
Debian 13), 2 CPUs and 2 GB memory, and set the A record of your domain to its address. Then, on
the server:

```
sudo apt update && sudo apt install -y git
sudo git clone https://github.com/YOUR-NAME/unnay /srv/unnay
sudo python3 /srv/unnay/scripts/setup_server.py
```

It asks for the domain, the support address, and your legal name, postal address and phone number,
which the law asks a shop to show (the owner's file LAUNCH_LEGAL.md has the reasons). It makes the
secret keys, starts the site, gets the
https certificate, closes the firewall and makes a backup every hour. **Nothing is on sale yet**,
so the site can be online while PayU checks it. When PayU has approved the account:

```
sudo python3 /srv/unnay/scripts/setup_server.py --payments
```

This asks for the live key and salt, which do not show on the screen, and for a trial amount. With
a trial of 2, every order costs ₹2: buy one report yourself, look at the order, and run the same
line again with Enter for the real prices. If you forget, the trial ends by itself at midnight in
India. Set up the PayU webhook too (README.md, "Taking real
payments").

Then, and after every change, look at the site from outside. This runs on your own computer too:

```
python scripts/check_site.py https://your-site.in --order
```

It opens the site as a visitor and a buyer do: https, the first page, the picture for WhatsApp, the
contact page, the sitemap with 25 pages picked at random, files that must stay private, a free kundli
and an order up to the Pay button, which it never presses. Each line says OK, LOOK or FIX and what to
do. It leaves one free kundli, which the site deletes after 30 days, and one unpaid order.

After you published new code:

```
cd /srv/unnay && sudo git pull && sudo python3 scripts/setup_server.py
```

This small setup has no Cloudflare in front, so `PROXY_COUNT` is 1. If you add Cloudflare later,
follow section 5 and set `PROXY_COUNT="2"` in `/etc/unnay/env`; the program keeps that setting,
but it writes the Caddyfile again, so make the changes of section 4 after each run. The backups
stay on the same server: copy them to another place too (section 6). The simplest way is from your own
computer, once a week: `scp -r root@SERVER:/srv/unnay/backups .` into a folder that you keep closed,
and delete copies older than 14 days there too.

**Your details.** To change your name, address, phone, grievance officer or GST number, or to write
down the day of the yearly dark-pattern check: `setup_server.py --details`.

**Emails.** `setup_server.py --mail` asks for a mail account (SMTP) and for your own address. For a Gmail address
it needs only an app password (https://myaccount.google.com/apppasswords), which ends when the password
of the Google account changes. The site
can then send buyers their order link, and the server can warn you. At the end a test mail goes to
your own address: if none comes, the password or the server name is wrong, so run it again. So that the mails do not land in
spam, add the SPF, DKIM and DMARC records that your mail company names at your domain company.

**What looks after the server.** Every 10 minutes `scripts/watch_site.py` looks at the first page, the
certificate, the newest backup, the disk, a forgotten trial price, paid reports that could not be written
and payments that have to go back, and writes to you if something is wrong (`journalctl -u
unnay-watch` shows it too). A server that is off cannot write. So let a free service such as UptimeRobot open your first page from outside as well.

**Updates.** Security updates install themselves. If one needs a restart, the server restarts at
3:30 at night in India, and the site is away for about a minute.

**The log.** `sudo journalctl -u caddy` shows the visits. The secret part of private links is left out.
It is kept for 180 days, because the CERT-In directions of 2022 ask for that. The clock follows the
Indian time servers for the same reason.

**Google.** After the launch, add the site in Google Search Console (https://search.google.com/search-console)
with the DNS record it names, and send it `https://your-site.in/sitemap.xml`.

The rest of this page explains each part, and what to do for many more visitors.

## The parts

A short guide for one Linux server with 2 to 4 CPUs, enough for 10,000 to 50,000 customers a
month with launch spikes. `python app.py` stays the way to run the site on your own computer;
everything here is for the public server.

The pieces, from the visitor inwards:

```
visitor -> Cloudflare (free plan) -> Caddy or nginx (HTTPS) -> waitress or gunicorn -> the app
                                                                                  -> instance/orders.db
                                                                                  -> instance/orders-files/
```

## 1. The server

- Ubuntu 24.04 LTS (Python 3.12) or Debian 13 (Python 3.13), 2 to 4 CPUs, 4 GB memory, 40 GB disk.
- A user of its own: `sudo adduser --system --group unnay`.
- The code in `/srv/unnay`, owned by that user:

```
sudo apt install python3-venv caddy
cd /srv/unnay
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Only SSH and the ports 80 and 443 are open, and 80 and 443 only for Cloudflare (section 5):
`sudo ufw allow OpenSSH`, then one `sudo ufw allow from <range> to any port 80,443 proto tcp` for
each of Cloudflare's address ranges, then `sudo ufw enable`. The app itself listens on 127.0.0.1
only.

## 2. The settings

A public server does not read `.env`. Put the settings in `/etc/unnay/env`, readable only by
root and the service (`sudo chmod 600 /etc/unnay/env`):

```
VAMA_ENV=production
SECRET_KEY=...            # python -c "import secrets; print(secrets.token_hex(32))"
SITE_URL=https://your-domain.in
SOURCE_URL=https://github.com/<your-account>/unnay
VAMA_CONTACT=support@example.com    # your own address
VAMA_LEGAL_NAME=...       # who sells; no real payments without these two
VAMA_ADDRESS=...
PAYMENT_MODE=payu
PAYU_KEY=...              # the live key from the PayU Dashboard
PAYU_SALT=...             # the live salt; type both in on the server yourself
PAYU_ENV=live             # "test" is refused on a public site
VAMA_OWNER_KEY=...        # another long random key
# Behind Cloudflare and Caddy: two proxies (see section 5).
PROXY_COUNT=2
# Optional: AI writing, mail (see README.md, "Settings").
# The server itself (serve.py):
VAMA_PORT=8000
VAMA_THREADS=8
VAMA_WRITERS=8
VAMA_DRAWING_SLOTS=3
```

`PAYMENT_MODE=test` is refused on a public site, as before; so is `PAYU_ENV=test`. For Razorpay or your own payment link in place of PayU, see README.md, "Taking real payments".

What the serve.py settings mean:

| Name | Default | What it does |
|---|---|---|
| `VAMA_HOST` | `127.0.0.1` | Listen only on the server itself; Caddy or nginx talks to it. |
| `VAMA_PORT` | `8000` | The port Caddy or nginx sends to. |
| `VAMA_THREADS` | `8` | Requests handled at the same time by one process. |
| `VAMA_CONNECTIONS` | `400` | Open connections one process accepts. |
| `VAMA_WRITERS` | `8` | Paid reports written at the same time in the background by one process. With AI writing, each mostly waits for the model; raise it if the order pages say "being written" for long, keeping the model's own rate limits in mind. A report that waits for a free writer keeps saying "being written"; it never shows the button again. |
| `VAMA_DRAWING_SLOTS` | `3` | Requests of one process that may draw a PDF (or wait for their turn to draw one) at the same time. Keep it well below `VAMA_THREADS`, so pages and kept files always find a free thread. More first downloads at once get a short page that tries again by itself after 5 seconds (section 7). |
| `VAMA_SAMPLES_READY` | `1` | Draws the sample PDFs of the day in the background at the start and just after each midnight in India, so sample pages never wait for them. Then it works out the good dates of this year and the next one for all 20 cities. `0` leaves them to the first visitors. |

## 3. The app server

One Python process uses about one CPU. Run one process per CPU, minus one for Caddy and the
rest: 2 processes on 2 or 3 CPUs, 3 on 4 CPUs.

**waitress** (pure Python, also runs on Windows): one systemd service per process.
`/etc/systemd/system/unnay@.service`:

```
[Unit]
Description=Unnay Astro on port %i
After=network.target

[Service]
User=unnay
WorkingDirectory=/srv/unnay
EnvironmentFile=/etc/unnay/env
Environment=VAMA_PORT=%i
ExecStart=/srv/unnay/.venv/bin/python serve.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```
sudo systemctl enable --now unnay@8001 unnay@8002 unnay@8003
journalctl -u 'unnay@*' -f        # the log
```

**gunicorn** (Linux only) runs the same app in several processes from one service:
`.venv/bin/python -m pip install gunicorn`, and in the service above

```
ExecStart=/srv/unnay/.venv/bin/gunicorn --workers 3 --threads 8 --timeout 120 \
    --bind 127.0.0.1:8001 "serve:make_app()"
```

Either way, a few things are counted per process: the rate limits (so a visitor gets up to three
times the limit with three processes, which is still small) and the samples kept in memory. The
PDF files are shared through `instance/orders-files/`, and the database is shared.

The site deletes free kundlis after 30 days, unpaid orders after 90 days and old kept PDF files by
itself once a day. To run that from a
timer instead: `.venv/bin/python -m vama_web.cleanup`.

## 4. HTTPS with Caddy (or nginx)

With Cloudflare in front, use a Cloudflare Origin Certificate (Cloudflare: SSL/TLS, Origin
Server, Create Certificate) and save it as `/etc/caddy/origin.pem` and `/etc/caddy/origin.key`.
`/etc/caddy/Caddyfile`:

```
your-domain.in {
    tls /etc/caddy/origin.pem /etc/caddy/origin.key
    reverse_proxy 127.0.0.1:8001 127.0.0.1:8002 127.0.0.1:8003 {
        lb_policy least_conn
        # Keep Cloudflare's X-Forwarded-For, so the app sees the visitor.
        trusted_proxies 173.245.48.0/20 103.21.244.0/22 103.22.200.0/22 103.31.4.0/22 141.101.64.0/18 108.162.192.0/18 190.93.240.0/20 188.114.96.0/20 197.234.240.0/22 198.41.128.0/17 162.158.0.0/15 104.16.0.0/13 104.24.0.0/14 172.64.0.0/13 131.0.72.0/22
    }
}
```

(The list is https://www.cloudflare.com/ips-v4; add the IPv6 list too.) Do not add `encode` for
the pages: the app packs them itself, and leaves out the owner's pages on purpose (see
`vama_web/compress.py`).

nginx works the same way: `proxy_pass` to an `upstream` with the three ports, `proxy_set_header
X-Forwarded-For $proxy_add_x_forwarded_for; proxy_set_header X-Forwarded-Proto $scheme;`, and
`proxy_read_timeout 120s;`.

## 5. Cloudflare (free plan)

1. Add the domain, let Cloudflare's name servers take over, and set the DNS record of the domain
   to the server's address with the orange cloud (proxied).
2. SSL/TLS: **Full (strict)**. Edge Certificates: Always Use HTTPS on.
3. `PROXY_COUNT=2`: Cloudflare and Caddy. This is why ports 80 and 443 are open only for
   Cloudflare's addresses (section 1): otherwise someone could reach the server directly and
   write a false address in X-Forwarded-For to get round the rate limits.
4. Caching: Cloudflare keeps static files (`.css`, `.js`, `.png`, fonts) by itself. To let it
   keep the public pages as well, add a Cache Rule: "Hostname equals your-domain.in", then
   **Eligible for cache** with Edge TTL **"Use cache-control header if present, bypass cache if
   not"**. Never use "Ignore cache-control header" or "Cache Everything" with your own TTL: that
   would keep private pages.

What the app allows to be kept (`vama_web/cache_headers.py`):

| What | Cache-Control |
|---|---|
| Learn pages, method, sample reports, about and policy pages | `public, max-age=300` |
| Sample PDFs, sitemap.xml, robots.txt | `public, max-age=3600` |
| style.css and scripts, linked with `?v=` and a hash of their content | `public, max-age=31536000, immutable` |
| Other static files (pictures, fonts) | `public, max-age=3600` |
| Everything with a form, a cookie, a token or birth details: the first page, kundli pages, orders, downloads of kundli and report files, owner pages | `private, no-store` |

The first page has the birth form, and its CSRF token belongs to one visitor, so it is never
kept. A launch spike on the first page is served by the app itself; it takes about 20 ms of CPU
per view.

## 6. Backups

The database `instance/orders.db` holds every order and report. Back it up every hour with
SQLite's own backup, which is safe while the site runs (a plain copy can miss the newest changes,
which wait in `orders.db-wal`):

```
# crontab -e of the unnay user
25 * * * * cd /srv/unnay && .venv/bin/python scripts/backup_database.py instance/orders.db /srv/unnay/backups --keep-days 14
```

A backup must not keep birth details longer than the privacy page promises. So the script
cleans each copy before it keeps it: it runs the site's cleanup on the copy as if it were already
the day the copy is deleted (14 days and one more), leaves out every email address that waits for
an order link, and rebuilds the file so nothing deleted is left inside it. A copy therefore holds
no free kundli and no partner details that the site deletes before the copy itself goes. A
restored copy has the kundlis of the last two weeks or so, which is all the site keeps soon after
anyway.

Copy the backup folder to another place every day, encrypted (for example with `restic` or
`rclone crypt` to cloud storage): it holds birth details. Keep the copies there **no longer than
the same 14 days**, or the cleaning above means nothing. With restic, after each daily
`restic backup /srv/unnay/backups`, run `restic forget --keep-within 14d --prune`. With rclone,
use `rclone sync` (not `copy`), so the copies the script deleted are deleted there too.

Of the days before yesterday only the last copy of each day stays, so the hourly copies do not fill
the disk.

**To restore a copy:** `sudo .venv/bin/python scripts/restore_backup.py` in `/srv/unnay` shows the
copies, and the same line with the path of one puts it back. It checks the copy, stops the site for
some seconds, keeps the database from before in the backup folder, and starts the site again. On a
new server, run `setup_server.py` first. Orders paid after the copy was made are missing then: look
in the PayU Dashboard for them. If you deleted someone's details on
request since that copy was made, delete them again at once (section 6a).

`instance/orders-files/` needs no backup: the files are drawn again when they are missing.

## 6a. Deleting details on request

The privacy page promises that a deleted page cannot be brought back. On `/owner/orders` (README.md,
"Helping a buyer"), find the order by its number and press "Delete the details". That deletes the birth
details, name, answers, reports, review and kept files, the unpaid orders and the free kundli with the same
birth details, and an upgrade together with its first order. The payment record stays. Other paid orders
with the same birth details are named there, because they may be someone else's.

The next backup, within the hour, sees that something was deleted and removes the copies from before.
Off-site, after the next `restic backup`, run `restic forget --keep-last 1
--prune` (or `rclone sync` again).

A free kundli without an order goes by itself after 30 days. To delete one sooner: delete its row in
`charts`, run `.venv/bin/python -m vama_web.cleanup`, and make a new backup with `--after-deletion`:
`.venv/bin/python scripts/backup_database.py instance/orders.db /srv/unnay/backups --after-deletion`.

## 7. What one process can do (measured)

Measured on 10 December 2026 on the owner's Windows computer (16 logical CPUs), with the load
test and the site on the same computer, the built-in report text (no AI) and pretend payments.
The numbers on a Linux server will differ, but the proportions hold.

**One file at a time** (Flask's test client, one request after another):

| File | First download | Next download |
|---|---|---|
| Report PDF, A4 (career, about 45 pages; timed when it had 70) | 2,450 ms | 27 ms |
| Report PDF for phones | 3,110 ms | 21 ms |
| Kundli PDF | 720 ms | 17 ms |
| Chart picture | 330 ms | 21 ms |
| Sample PDF | 2,420 ms | 1 ms |

Before this change every download drew the file again, and the sample page read its 70-page PDF
on every view to count the pages.

**Many visitors at once** (`scripts/load_test.py`): each visitor walks once through the site,
60% only reading (first page, learn pages, a sample, the method page, the style sheet), 30% making
a kundli (one in three also downloads its PDF) and 10% buying a report (kundli, order, pretend
payment, writing, order page, the report PDF twice). All visitors arrive within 5 seconds.
Times are per request.

| Setup | Visitors | Requests a second | Median | 95% within | Errors |
|---|---|---|---|---|---|
| Before, 1 waitress process | 50 | 5.0 | 904 ms | 9.8 s | 0 |
| Before, 1 waitress process | 200 | 8.6 | 2,681 ms | 5.6 s | 0 |
| Before, 1 waitress process | 500 | 14.1 | 3,732 ms | 9.9 s | 487 of 2,441 |
| After, 1 waitress process | 50 | 10.6 | 475 ms | 4.1 s | 0 |
| After, 1 waitress process | 200 | 20.1 | 2,240 ms | 4.7 s | 0 |
| After, 1 waitress process | 500 | 27.6 | 3,358 ms | 6.8 s | 525 of 2,384 |
| After, 3 waitress processes | 50 | 16.3 | 57 ms | 4.6 s | 0 |
| After, 3 waitress processes | 200 | 35.0 | 239 ms | 2.3 s | 0 |
| After, 3 waitress processes | 500 | 38.7 | 1,732 ms | 8.4 s | 0 |

The errors with one process were connections that were refused or cut (urllib's URLError): 500
visitors at the same moment are more than one process accepts. Behind Caddy or nginx the proxy
holds the visitors' connections and passes them on as the processes get free.

**Kept files under load.** In the runs above, a second download of a report PDF still took
seconds under load (a later check: median 3.0 s, 95% within 12 s at 200 visitors): each first
download held one of the 8 threads while it waited for its turn to draw, so kept files and pages
queued behind them. Since then only 3 requests of a process may draw or wait to draw at once
(`VAMA_DRAWING_SLOTS`); a further first download gets, within half a second, a short page "One
moment, please" (status 503, `Retry-After: 5`) that loads itself again after 5 seconds, also
without JavaScript, and then the file. Measured again on 10 December 2026 (1 waitress process,
200 visitors, the same mix; the computer was also busy with other work, about 30% of its CPU):

| Request | Median | 95% within |
|---|---|---|
| All requests (14.4 a second, 0 errors) | 2,192 ms | 4.0 s |
| Report PDF again (kept file) | 69 ms | 0.18 s |
| Report PDF, first download, from the first ask to the file | 34 s | 56 s |
| Kundli PDF, first download, from the first ask to the file | 9.9 s | 39 s |
| "One moment, please" answers | 0.7 s | 2.1 s |

The first downloads wait longer than before (they take turns with new ones), but they no longer
hold up anything else: CPU, not threads, is now the limit.

**After a start, and after each midnight in India.** The sample PDFs (about 50 pages each, 13 reports)
are drawn for each day. serve.py draws them in the background at the start and one minute after
each midnight in India (`VAMA_SAMPLES_READY=1`, the default): about 36 s of one CPU on an idle
computer, 92 s during a 200-visitor test. Until then the site is slower; a 200-visitor test that
started together with the site gave 10.2 requests a second, median 5.6 s, 95% within 10.2 s. So
deploy outside the busy hours, and not just before a launch. With several processes, each draws
the samples in its own order and takes the files the others have finished from disk.
After the samples it works out the good dates of all 20 cities for two years, about 45 s more on
an idle computer. This is done once after a start; later only a new year is added.

**The free pages** (25 December 2026, all 54 of them, 1 waitress process on 2 CPUs): 60 visitors
who open and fill in one free check after the other got 27 requests a second, median 9 ms, 95% within
78 ms, no errors. The process took 162 MB of memory after the start and 178 MB after the test, and was
ready with all samples and dates after 74 s.

**A new kundli page** (29 December 2026, 1 process on a computer with 4 CPUs). The page shows one
line of each paid report, so it works out nine of them. The test of the birth time, new on that day,
had doubled this work without being shown there; now it waits until a report prints it, and the
line about a life abroad no longer measures the way to every city. One page alone: about 470 ms
before, 215 ms after. With 100 visitors at once: kundli page median 14.5 s before, 5.9 s after;
8.5 requests a second before, 11.7 after; no errors in either run.

**Faster PDF files** (29 December 2026). All 13 sample reports in both sizes took 69 s before and
24 s after; the slowest file 8.3 s before, 2.2 s after. A file of 600 KB is now about 500 KB. A
report is laid out twice or more until its last page is not nearly empty. The layouts that are
thrown away now leave out pictures and drawing, each text is broken into lines once and not about
ten times (`exports/lines.py`), pictures are stored as they are, and `rl_accel` does the counting in
C. `tests/test_fast_pdf.py` checks that a trial puts every heading on its real page.

What that means for this site:

- 50,000 customers a month are about 1,700 a day, or some 20,000 requests a day: far below what
  one process can do. The limit is the launch spike.
- 500 visitors arriving within a few seconds: 3 processes answered all of them, half within
  1.7 s. With Cloudflare keeping the public pages and static files, a large part of a spike
  never reaches the server.
- The slowest step is drawing the first PDF of a report: about 1 s of one CPU (2.5 s before
  29 December 2026, see below; the figures that follow are from then), and one process draws one
  PDF at a time. One process draws about 0.4 report PDFs a second, three about 1.2. At
  several orders a second, first downloads wait their turn (half a minute in the middle of the
  200-visitor test above, with "One moment, please" pages meanwhile); the report itself is on
  the order page at once, and every later download comes from the kept file. If that wait
  matters, add a process or a CPU.
- Writing a paid report with the built-in text took 0.6 to 2.8 s (median) per order under load.
  With AI writing it takes longer, but in the background: 8 reports at a time per process
  (`VAMA_WRITERS`), and the page says "being written" until it is ready, also while the report
  waits for a free writer.

To measure again, on your own computer only (never against the public site):

```
VAMA_ENV=development PAYMENT_MODE=test PROXY_COUNT=1 VAMA_PORT=5097 python serve.py
python scripts/load_test.py --site http://127.0.0.1:5097 --visitors 50 200 500
```

(In PowerShell, set the variables first: `$env:VAMA_ENV="development"`, and so on.) Several
`--site` addresses spread the visitors over several processes, each started with its own
`VAMA_PORT`.

Use a copy of the project with an empty `instance/` folder: the test fills its database.

## 8. When to move to PostgreSQL

SQLite with WAL lets any number of visitors read while one writes; each write here takes
about a millisecond and the busiest moment of an order writes a few rows. That is enough for
some thousand orders a day on one server. Move to PostgreSQL when one of these comes true:

- more than about 3,000 orders a day, or more than 20 writes a second for minutes at a time;
- you need a second app server (SQLite is one file on one disk);
- the log shows "database is locked", or pages wait for the database.

What it takes (a few days of work): replace `vama_web/database.py` with a connection pool
(`psycopg`), change the SQL where SQLite and PostgreSQL differ (`?` becomes `%s`, `INSERT OR
IGNORE` becomes `ON CONFLICT DO NOTHING`, `AUTOINCREMENT` becomes an identity column, `BEGIN
IMMEDIATE` becomes a `SELECT ... FOR UPDATE` on the row, the `PRAGMA table_info` upgrade in
`orders.py` becomes `information_schema`), copy the data over with a small script, and run the
whole test suite against it. With more than one server, the rate limits would also have to move
from memory into the database or Redis, and `instance/orders-files/` to shared storage.
