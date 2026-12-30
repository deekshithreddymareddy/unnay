"""What has to be true before the code is published: licence, secrets, emails."""

import hashlib
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
# The official text from https://www.gnu.org/licenses/agpl-3.0.txt
AGPL_SHA256 = (
    "0d96a4ff68ad6d4b6f1f30f713b18d5184912ba8dd389f86aa7710db079abcb0"
)
# Folders with our own files. Downloaded packages and private folders are not
# searched.
OUR_FOLDERS = ("docs", "scripts", "tests", "vama", "vama_web")
TEXT_FILES = {
    ".py", ".html", ".js", ".css", ".svg", ".xml", ".txt", ".md", ".json",
    ".tsv", ".example",
}

SECRETS = re.compile(
    r"sk-ant-[\w-]{12}"                           # Claude
    r"|\b(?:rzp_live|rzp_test|sk_live|sk_test|pk_live)_\w{8}"  # payments
    r"|\bAKIA[0-9A-Z]{16}\b"                      # Amazon
    r"|\bgh[pousr]_\w{30}|\bgithub_pat_\w{20}"    # GitHub
    r"|\bAIza[\w-]{30}"                           # Google
    r"|\bxox[abp]-\w{10}"                         # Slack
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Addresses that can never belong to anybody (RFC 2606).
EXAMPLE_EMAIL = re.compile(
    r"@(?:[\w-]+\.)*(?:example\.(?:com|org|net|co\.in)|example"
    r"|ex-ample\.org)$"
)


def our_text_files() -> list[Path]:
    """Gives every text file of the project, without private folders."""
    files = [path for path in PROJECT.iterdir() if path.is_file()]
    for folder in OUR_FOLDERS:
        files += (PROJECT / folder).rglob("*")
    result = []
    for path in files:
        if path.name == ".env" or "__pycache__" in path.parts:
            continue
        if path.suffix in TEXT_FILES or path.name in (
            "LICENSE", ".gitignore", ".gitattributes",
        ):
            result.append(path)
    return result


def test_the_licence_is_the_complete_official_text():
    text = (PROJECT / "LICENSE").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(text).hexdigest() == AGPL_SHA256


def test_the_readme_names_the_licence():
    assert "AGPL-3.0-or-later" in (PROJECT / "README.md").read_text("utf-8")


def test_notice_lists_every_package_with_its_version():
    notice = (PROJECT / "NOTICE.md").read_text("utf-8")
    requirements = (PROJECT / "requirements.txt").read_text("utf-8")
    packages = re.findall(r"^([\w.-]+)==([\w.]+)", requirements, re.M)
    assert len(packages) >= 8
    for name, version in packages:
        assert re.search(
            rf"\| {re.escape(name)}\b[^|\n]*(?:\| )?{re.escape(version)}", notice
        ), (name, version)


def test_notice_lists_every_package_of_the_pyjhora_environment():
    notice = (PROJECT / "NOTICE.md").read_text("utf-8")
    path = PROJECT / "tests" / "pyjhora" / "requirements.txt"
    for name in re.findall(r"^([\w.-]+)==", path.read_text("utf-8"), re.M):
        assert name in notice, name


def test_every_font_folder_has_both_font_licences():
    for folder in ("static", "exports"):
        fonts = PROJECT / "vama_web" / folder / "fonts"
        for name in ("OFL-Eczar.txt", "OFL-Mukta.txt"):
            text = (fonts / name).read_text("utf-8-sig")
            assert "SIL OPEN FONT LICENSE Version 1.1" in text
        for path in fonts.iterdir():
            assert path.name.lower().startswith(
                ("eczar", "mukta", "ofl-", "readme")
            ), path.name


def test_the_swiss_ephemeris_files_have_their_notice():
    path = PROJECT / "vama" / "ephe" / "LICENSE-SwissEphemeris.txt"
    assert "this notice be preserved on all copies" in path.read_text("utf-8")


def test_no_secrets_and_no_real_email_addresses():
    files = our_text_files()
    assert len(files) > 150
    for path in files:
        text = path.read_text("utf-8")
        found = SECRETS.search(text)
        assert not found, (path.name, found)
        if path.suffix == ".tsv":
            continue
        for address in EMAIL.findall(text):
            assert EXAMPLE_EMAIL.search(address), (path.name, address)


def test_private_files_are_ignored_by_git():
    ignored = (PROJECT / ".gitignore").read_text("utf-8").splitlines()
    for name in (
        ".env", "instance/", "backups/", "tmp/", "*.db", "*.log", ".venv/",
        ".venv-pyjhora/", "premium_screenshots/", "final_screenshots/",
        "debug_screenshots/",
    ):
        assert name in ignored, name


def test_the_live_code_never_loads_pyjhora():
    """It is only a test tool."""
    for folder in ("vama", "vama_web", "scripts"):
        for path in (PROJECT / folder).rglob("*.py"):
            text = path.read_text("utf-8")
            assert not re.search(r"^\s*(?:import|from) jhora", text, re.M), path
