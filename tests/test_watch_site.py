"""The program that looks after the server every 10 minutes."""

import os
import time

import pytest

from scripts import watch_site as watch


def test_backups_must_be_there_and_new(tmp_path):
    now = time.time()
    assert "no backup" in watch.backup_problem(tmp_path, now)
    copy = tmp_path / "orders-2026-12-26-0315.db"
    copy.write_text("x")
    assert watch.backup_problem(tmp_path, now) == ""
    os.utime(copy, (now - 40 * 3600,) * 2)
    assert "40 hours" in watch.backup_problem(tmp_path, now)


def test_a_full_disk_is_named(tmp_path, monkeypatch):
    class Disk:
        total, free = 100 << 20, 5 << 20

    monkeypatch.setattr(watch.shutil, "disk_usage", lambda folder: Disk)
    assert "5 MB" in watch.room_problem(tmp_path)


@pytest.mark.parametrize("problems, old, mailed", [
    ([], {}, ""), ([], {"kinds": []}, ""),
    ([], {"kinds": ["a"], "sent": 0}, "Unnay: all is well again"),
    (["a"], {}, "Unnay: please look at the server"),
    (["a"], {"kinds": ["a"], "sent": 1000}, ""),
    (["a", "b"], {"kinds": ["a"], "sent": 1000},
     "Unnay: please look at the server"),
    # One problem went away and another one came: that is news too.
    (["b"], {"kinds": ["a"], "sent": 1000},
     "Unnay: please look at the server"),
    (["a"], {"kinds": ["a"], "sent": 1000 - watch.REMIND_AFTER},
     "Unnay: please look at the server"),
])
def test_one_mail_for_each_change(problems, old, mailed):
    assert watch.message_for(problems, old, 1000) == mailed


def test_a_mail_that_failed_is_tried_again(tmp_path, monkeypatch):
    class Broken:
        def send(self, *_):
            raise watch.MailError("ConnectionRefusedError")

    state = tmp_path / "state.json"
    monkeypatch.setattr(watch, "STATE_FILE", state)
    monkeypatch.setattr(watch, "find_problems", lambda site, now: ["Down."])
    monkeypatch.setattr(watch, "mailer_from_environment", lambda: Broken())
    monkeypatch.setenv("SITE_URL", "https://vama.example")
    monkeypatch.setenv("VAMA_ALERT_EMAIL", "me@example.org")
    assert watch.main([]) == 1 and not state.exists()
    sent = []
    Broken.send = lambda self, *words: sent.append(words)
    assert watch.main([]) == 1 and watch.main([]) == 1
    assert len(sent) == 1 and "Down." in sent[0][2]
    monkeypatch.setattr(watch, "find_problems", lambda site, now: [])
    assert watch.main([]) == 0 and watch.main([]) == 0
    assert len(sent) == 2


def test_the_same_problem_with_another_number_is_no_news():
    """The days, the free room and the error change with every look."""
    first = ["The https certificate ends in 9 days.",
             "The disk is nearly full: 512 MB are free.",
             "The site does not open (timed out)."]
    later = ["The https certificate ends in 8 days.",
             "The disk is nearly full: 498 MB are free.",
             "The site does not open (<urlopen error [Errno 111]>)."]
    old = {"kinds": watch.kinds(first), "sent": 1000}
    assert watch.message_for(later, old, 1001) == ""


def test_another_order_is_news():
    """Two buyers are two problems, though only the numbers differ."""
    one, two = (f"Order VA-{n} was paid twice. Refund the payment {n}."
                for n in (111, 222))
    old = {"kinds": watch.kinds([one]), "sent": 1000}
    assert watch.message_for([two], old, 1001)


def test_the_test_mail(monkeypatch, capsys):
    """--test-mail shows a wrong password at once."""
    class Account:
        def send(self, address, subject, text, now):
            sent.append((address, text))

    sent = []
    monkeypatch.setenv("SITE_URL", "https://unnay.example")
    monkeypatch.setenv("VAMA_ALERT_EMAIL", "me@example.org")
    monkeypatch.setattr(watch, "mailer_from_environment", lambda: None)
    assert watch.main(["--test-mail"]) == 1
    monkeypatch.setattr(watch, "mailer_from_environment", Account)
    assert watch.main(["--test-mail"]) == 0
    assert sent[0][0] == "me@example.org" and "This is a test" in sent[0][1]

    def refuse(self, *_):
        raise watch.MailError("SMTPAuthenticationError")

    monkeypatch.setattr(Account, "send", refuse)
    assert watch.main(["--test-mail"]) == 1
    assert "SMTPAuthenticationError" in capsys.readouterr().out
