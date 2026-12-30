# SPDX-License-Identifier: AGPL-3.0-or-later
"""Make the copy of the code that may be published.

    python scripts/make_public_copy.py "C:\\path\\to\\the\\public\\folder"

The licence (AGPL) asks for the code that visitors of the live site really
use, so run this after every change of the live site.

Only the files and folders named below are copied. The plans and reports for
the owner, .env, the orders and the old git history stay out. Before anything
is written, every text file is searched for the secret values of .env and for
the words in instance/private-words.txt, one on each line, if you make that
file (for example your birth date in the ways you write it). One hit stops the
script. It names the file, never the word.

The folder has to be new or empty, or a git repository made by this script
before. There, files that are no longer part of the site are deleted. Nothing
is committed and nothing is uploaded.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
FOLDERS = ("docs", "scripts", "tests", "vama", "vama_web")
FILES = (
    ".env.example", ".gitattributes", ".gitignore", "CHANGELOG.md",
    "CONTRIBUTING.md", "DEPLOY.md", "LICENSE", "NOTICE.md", "README.md",
    "RULES.md", "SECURITY.md", "Start Unnay Astro.bat", "app.py",
    "requirements.txt", "serve.py",
)
PRIVATE_WORDS = "instance/private-words.txt"
# The settings of .env whose values nobody may see.
SECRET_SETTING = re.compile(r"KEY|SALT|SECRET|PASSWORD|TOKEN|CONTACT|MAIL")
SHORTEST_WORD = 4


def git_files(folder: Path, *options: str) -> list[str]:
    """Takes a folder and options of "git ls-files". Gives the file names."""
    answer = subprocess.run(
        ["git", "ls-files", "-z", *options], cwd=folder, check=True,
        capture_output=True, text=True, encoding="utf-8",
    )
    return [name for name in answer.stdout.split("\0") if name]


def public_files(project: Path) -> list[str]:
    """Takes the project. Gives the names of the files to copy, in order.

    New files that are not committed yet are part of the site too.
    """
    if not (project / ".git").exists():
        raise SystemExit("Run this in the private project, which uses git.")
    names = git_files(
        project, "--cached", "--others", "--exclude-standard", "--",
        *FOLDERS, *FILES,
    )
    return sorted({name for name in names if (project / name).is_file()})


def private_words(project: Path) -> dict[str, str]:
    """Takes the project. Gives each private word with what it is called in a
    message, such as {"abc...": "the setting PAYU_SALT"}."""
    words = {}
    settings = project / ".env"
    if settings.is_file():
        for line in settings.read_text("utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            value = value.split(" #")[0].strip().strip("\"'")
            if SECRET_SETTING.search(name) and not name.startswith("#"):
                words[value] = f"the setting {name.strip()}"
    listed = project / PRIVATE_WORDS
    if listed.is_file():
        lines = listed.read_text("utf-8-sig").splitlines()
        for number, line in enumerate(lines, 1):
            words[line.strip()] = f"line {number} of {PRIVATE_WORDS}"
    return {word: name for word, name in words.items()
            if len(word) >= SHORTEST_WORD}


def find_private(
    project: Path, names: list[str], words: dict[str, str]
) -> list[str]:
    """Takes the project, the file names and the private words. Gives one
    line for each file that has such a word, without the word itself."""
    found = []
    for name in names:
        text = (project / name).read_bytes().decode("utf-8", "ignore").lower()
        for word, called in words.items():
            if word.lower() in text:
                found.append(f"{name} has {called}")
    return found


def check_target(project: Path, target: Path) -> None:
    """Takes the project and the folder for the copy. Stops the script if the
    copy could damage something there."""
    if target == project or project in target.parents \
            or target in project.parents:
        raise SystemExit("Choose a folder outside the project.")
    if not target.exists():
        return
    if not target.is_dir():
        raise SystemExit("This is a file, not a folder.")
    has_files = any(target.iterdir())
    if has_files and not (target / ".git").exists():
        raise SystemExit("The folder has other files. Choose an empty one.")
    if (target / "BUSINESS_PLAN.md").exists() or (target / ".env").exists():
        raise SystemExit("This looks like a private copy. Choose another.")


def make_copy(project: Path, target: Path) -> tuple[int, int]:
    """Takes the project and the folder. Copies the files. Gives how many
    were copied and how many old ones were deleted."""
    check_target(project, target)
    names = public_files(project)
    found = find_private(project, names, private_words(project))
    if found:
        raise SystemExit("Nothing was copied.\n" + "\n".join(found))
    gone = []
    if (target / ".git").exists():
        gone = sorted(set(git_files(target)) - set(names))
        for name in gone:
            (target / name).unlink(missing_ok=True)
    for name in names:
        place = target / name
        place.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(project / name, place)
    return len(names), len(gone)


def main(argv: list[str]) -> None:
    """Takes the command line. Makes the copy and says what comes next."""
    if len(argv) != 1:
        raise SystemExit(__doc__)
    target = Path(argv[0]).resolve()
    copied, deleted = make_copy(PROJECT, target)
    print(f"{copied} files are in {target}. {deleted} old files were deleted.")
    print("Nothing was committed or uploaded. See PUBLISH_CHECKLIST.md.")


if __name__ == "__main__":
    main(sys.argv[1:])
