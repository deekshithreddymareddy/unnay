"""Tests for app.py, which starts the website on the owner's computer."""

import socket

import pytest

import app


def test_a_free_port_is_not_running():
    with socket.socket() as free:
        free.bind((app.HOST, 0))
        port = free.getsockname()[1]
    assert not app.is_running(port=port)


def test_a_program_that_answers_is_found():
    with socket.socket() as busy:
        busy.bind((app.HOST, 0))
        busy.listen()
        assert app.is_running(port=busy.getsockname()[1])


def test_a_second_start_stops_with_a_plain_message(monkeypatch):
    monkeypatch.setattr(app.sys, "argv", ["app.py"])
    monkeypatch.setattr(app, "is_running", lambda: True)
    with pytest.raises(SystemExit) as stopped:
        app.main()
    assert "already running" in str(stopped.value)


def test_a_change_is_noticed_once_saving_is_over(monkeypatch):
    """Files are often saved one after the other. The new version starts only
    when all of them are there."""
    looks = iter([{1}, {1}, {2}, {3}, {3}, {4}])
    monkeypatch.setattr(app, "files_now", lambda: next(looks))
    app.wait_for_change({1}, pause=0)
    assert next(looks) == {4}


def test_the_site_starts_again_after_a_change(monkeypatch):
    """The browser opens only once, and Ctrl+C or an error ends the site."""
    codes = iter([app.CHANGED, app.CHANGED, 0])
    ways = []

    def run(command):
        ways.append(command[-1])
        return next(codes)

    monkeypatch.setattr(app.subprocess, "call", run)
    monkeypatch.setattr(app, "files_now", set)
    with pytest.raises(SystemExit) as stopped:
        app.keep_site_running()
    assert ways == ["first", "again", "again"] and stopped.value.code == 0


def test_a_new_version_with_an_error_waits_for_the_next_change(monkeypatch):
    codes = iter([app.CHANGED, 1, 0])
    waits = []
    monkeypatch.setattr(app.subprocess, "call", lambda command: next(codes))
    monkeypatch.setattr(app, "files_now", set)
    monkeypatch.setattr(app, "wait_for_change", waits.append)
    with pytest.raises(SystemExit) as stopped:
        app.keep_site_running()
    assert len(waits) == 1 and stopped.value.code == 0


def test_an_error_at_the_first_start_ends_it(monkeypatch):
    monkeypatch.setattr(app.subprocess, "call", lambda command: 1)
    monkeypatch.setattr(app, "files_now", set)
    with pytest.raises(SystemExit) as stopped:
        app.keep_site_running()
    assert stopped.value.code == 1


def test_the_watched_files_are_code_pages_and_styles():
    names = {name for name, _time, _size in app.files_now()}
    for part in ("app.py", "templates/home.html", "static/style.css"):
        assert str(app.ROOT / "vama_web" / part) in names
    assert not any("__pycache__" in name for name in names)
