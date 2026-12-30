"""The script that makes the public copy of the code."""

import subprocess

import pytest

from scripts import make_public_copy as script


@pytest.fixture
def project(tmp_path):
    """Gives a small project with private files, in a git repository."""
    folder = tmp_path / "private"
    texts = {
        "app.py": "print('site')\n", "vama/sky.py": "SUN = 1\n",
        "BUSINESS_PLAN.md": "secret plan\n", "notes.txt": "mine\n",
        "vama_web/new_page.py": "NEW = True\n",
        ".gitignore": ".env\ninstance/\n*.db\n", "vama_web/orders.db": "x",
        ".env": 'PAYU_SALT="s4lt-of-the-shop"\nPAYMENT_MODE=test\n'
                "# OLD_KEY=print\nSMTP_PASSWORD=\n",
        "instance/orders.db": "orders",
    }
    for name, text in texts.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")
    git(folder, "init", "-q")
    git(folder, "add", "app.py", "vama", "BUSINESS_PLAN.md")
    return folder


def git(folder, *words):
    """Runs git in a folder."""
    subprocess.run(["git", *words], cwd=folder, check=True)


def names_in(folder):
    """Gives the names of all files in a folder, without .git."""
    return {
        path.relative_to(folder).as_posix() for path in folder.rglob("*")
        if path.is_file() and ".git" not in path.relative_to(folder).parts
    }


def test_only_the_public_files_are_copied(project, tmp_path):
    target = tmp_path / "public"
    assert script.make_copy(project, target) == (4, 0)
    assert names_in(target) == {
        ".gitignore", "app.py", "vama/sky.py", "vama_web/new_page.py",
    }


def test_an_old_public_repository_is_brought_up_to_date(project, tmp_path):
    target = tmp_path / "public"
    script.make_copy(project, target)
    (target / "old.py").write_text("OLD = 1\n", "utf-8")
    git(target, "init", "-q")
    git(target, "add", "-A")
    (project / "app.py").write_text("print('new')\n", "utf-8")
    assert script.make_copy(project, target) == (4, 1)
    assert "old.py" not in names_in(target)
    assert (target / "app.py").read_text("utf-8") == "print('new')\n"


def test_a_secret_or_a_private_word_stops_the_copy(project, tmp_path):
    target = tmp_path / "public"
    path = project / "vama_web" / "new_page.py"
    path.write_text("KEY = 'S4LT-of-the-shop'\n", "utf-8")
    with pytest.raises(SystemExit) as stop:
        script.make_copy(project, target)
    assert "vama_web/new_page.py has the setting PAYU_SALT" in str(stop.value)
    assert "s4lt" not in str(stop.value).lower()
    assert not target.exists()

    path.write_text("BORN = 'at Smalltown'\n", "utf-8")
    words = project / "instance" / "private-words.txt"
    words.write_text("\n12\nsmalltown\n", "utf-8")
    with pytest.raises(SystemExit, match="line 3 of instance"):
        script.make_copy(project, target)


def test_other_folders_are_left_alone(project, tmp_path):
    full = tmp_path / "full"
    full.mkdir()
    (full / "photo.jpg").write_text("x", "utf-8")
    for target in (project, project / "copy", tmp_path, full):
        with pytest.raises(SystemExit):
            script.make_copy(project, target)
    assert names_in(full) == {"photo.jpg"}


def test_it_needs_the_private_project(project, tmp_path):
    (project / ".git").rename(tmp_path / "away")
    with pytest.raises(SystemExit, match="private project"):
        script.make_copy(project, tmp_path / "public")


def test_the_real_list_has_the_site_and_no_private_paper():
    if not (script.PROJECT / ".git").exists():
        pytest.skip("This folder does not use git")
    names = script.public_files(script.PROJECT)
    assert {
        "app.py", "LICENSE", "vama_web/app.py", "Start Unnay Astro.bat",
    } <= set(names)
    for private in ("BUSINESS_PLAN.md", "DECISIONS.md", "CLAUDE.md", ".env",
                    "PUBLISH_CHECKLIST.md", "KNOWN_ISSUES.md"):
        assert private not in names
    assert not any(name.startswith((".claude", "instance", "tmp"))
                   for name in names)
