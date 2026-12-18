"""Build small Git repositories stopped in a conflict (Ticket 153).

`build_repo(folder, operation)` makes a repository in `folder` whose merge,
rebase, cherry-pick or revert has stopped on conflicts, or, for `clean`, a
repository with nothing in progress. Every author, committer and date is
fixed, and no user or system Git config is read, so the commit hashes are
the same on every machine.

Run as a script, it rebuilds the inputs of the conflict-inventory golden
cases under `stack/fixtures/scripts/resolving-merge-conflicts/`. A golden
case cannot hold a folder named `.git`, so each input keeps the repository's
Git directory as `git-dir/`, trimmed to the files Git reads, and the case
passes `--git-dir git-dir`. Rebuilding changes inputs only; expected outputs
still change only through `scripts/update_golden.py`.

Expect a rebuild to change binary files even when nothing else changed:
`git-dir/index` stores file times, and object files may compress
differently under another zlib. The fixtures are correct when the script's
output still matches each case's `expected.txt`, which the golden tests and
`tests/test_merge_conflict_inventory.py` check, not when they are
byte-identical to the last build.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

OPERATIONS = ("merge", "rebase", "cherry-pick", "revert", "clean")

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLDEN = REPO_ROOT / "stack" / "fixtures" / "scripts" / "resolving-merge-conflicts" / "inventory-conflicts"
# Golden case folder -> the operation its input repository is stopped in.
GOLDEN_INPUTS = {
    "merge": "merge",
    "merge-json": "merge",
    "rebase": "rebase",
    "cherry-pick": "cherry-pick",
    "revert": "revert",
    "no-operation": "clean",
}
# Only what Git needs to read the repository and its stopped operation.
TRIMMED_FROM_GIT_DIR = ("hooks", "logs", "info", "description", "COMMIT_EDITMSG", "FETCH_HEAD",
                        "fsmonitor--daemon")
FIXED_CONFIG = "[core]\n\trepositoryformatversion = 0\n\tbare = false\n"

SETTINGS = """\
NAME = "uploader"
TIMEOUT_SECONDS = 30
RETRIES = 3
RETRY_DELAY_SECONDS = 2
CHUNK_SIZE = 1024
VERIFY_CHECKSUMS = True
LOG_LEVEL = "info"
BATCH_SIZE = 100
"""
README = """\
# Uploader

Uploads files in batches.
Run it with `python -m uploader`.
"""
NOTES = "Old release notes.\n"


class _Repo:
    """A repository under construction. Its clock ticks a minute per Git
    command, so each commit has its own fixed date."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.minute = 0

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        self.minute += 1
        date = f"2026-01-01T{self.minute // 60:02d}:{self.minute % 60:02d}:00+00:00"
        # Drop the caller's GIT_* variables, such as GIT_DIR, GIT_INDEX_FILE
        # or GIT_DEFAULT_HASH from a hook, so none reaches the build.
        env = {
            **{name: value for name, value in os.environ.items() if not name.startswith("GIT_")},
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Fixture Author",
            "GIT_AUTHOR_EMAIL": "author@example.com",
            "GIT_COMMITTER_NAME": "Fixture Author",
            "GIT_COMMITTER_EMAIL": "author@example.com",
            "GIT_AUTHOR_DATE": date,
            "GIT_COMMITTER_DATE": date,
            "GIT_EDITOR": "true",
            "GIT_SEQUENCE_EDITOR": "true",
        }
        run = subprocess.run(
            ["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false",
             "-c", "merge.conflictStyle=merge", *args],
            cwd=self.folder, env=env, capture_output=True, text=True, check=False,
        )
        if check and run.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)} failed: {run.stderr.strip()}")
        return run

    def commit(self, subject: str, files: dict[str, str | None]) -> None:
        """Commit `files`, a map of path to text; None deletes the path."""

        for path, text in files.items():
            if text is None:
                self.git("rm", "-q", path)
            else:
                target = self.folder / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(text.encode("utf-8"))
                self.git("add", path)
        self.git("commit", "-q", "-m", subject)

    def expect_conflict(self, *args: str) -> None:
        if self.git(*args, check=False).returncode == 0:
            raise RuntimeError(f"git {' '.join(args)} was expected to stop on a conflict")


def _replace(text: str, old: str, new: str) -> str:
    if old not in text:
        raise ValueError(f"{old!r} is not in the fixture text")
    return text.replace(old, new)


def build_repo(folder: Path, operation: str) -> None:
    """Make a repository in `folder`, an empty or missing folder, stopped in
    `operation`, one of `OPERATIONS`."""

    if operation not in OPERATIONS:
        raise ValueError(f"unknown operation {operation!r}; expected one of {OPERATIONS}")
    folder.mkdir(parents=True, exist_ok=True)
    repo = _Repo(folder)
    # A Git that defaults to SHA-256 would give hashes the stored output lacks.
    repo.git("init", "-q", "--initial-branch=main", "--object-format=sha1")
    repo.commit("Add uploader settings and docs",
                {"src/settings.py": SETTINGS, "README.md": README, "docs/notes.md": NOTES})
    if operation == "clean":
        return

    # Both sides change the timeout and the log level: two hunks in one file.
    repo.git("checkout", "-q", "-b", "feature")
    fast = _replace(_replace(SETTINGS, "TIMEOUT_SECONDS = 30", "TIMEOUT_SECONDS = 10"),
                    'LOG_LEVEL = "info"', 'LOG_LEVEL = "warning"')
    repo.commit("Fail fast on stalled uploads", {"src/settings.py": fast})
    repo.commit("Document the upload command", {"README.md": _replace(
        README, "Run it with `python -m uploader`.", "Run it with `uploader upload <path>`.")})
    repo.commit("Remove old release notes", {"docs/notes.md": None})

    repo.git("checkout", "-q", "main")
    slow = _replace(_replace(SETTINGS, "TIMEOUT_SECONDS = 30", "TIMEOUT_SECONDS = 60"),
                    'LOG_LEVEL = "info"', 'LOG_LEVEL = "debug"')
    repo.commit("Raise the timeout for large uploads", {"src/settings.py": slow})
    repo.commit("Explain the batch option", {"README.md": _replace(
        README, "Run it with `python -m uploader`.", "Run it with `python -m uploader --batch 100`.")})
    repo.commit("Add notes for release 1.1", {"docs/notes.md": NOTES + "Release 1.1 notes.\n"})

    if operation == "merge":
        repo.expect_conflict("merge", "--no-edit", "feature")
    elif operation == "rebase":
        repo.git("checkout", "-q", "feature")
        repo.expect_conflict("rebase", "--merge", "main")
    elif operation == "cherry-pick":
        repo.expect_conflict("cherry-pick", "feature~2")
    else:  # revert a settings change that a later commit built on
        later = _replace(slow, "TIMEOUT_SECONDS = 60", "TIMEOUT_SECONDS = 90")
        repo.commit("Raise the timeout again for video uploads", {"src/settings.py": later})
        repo.expect_conflict("revert", "--no-edit", "HEAD~3")


def build_golden_input(case: Path, operation: str) -> None:
    """Rebuild one golden case's `input/` folder, with the Git directory
    kept as `git-dir/`."""

    input_folder = case / "input"
    if input_folder.exists():
        shutil.rmtree(input_folder, onerror=_make_writable)
    build_repo(input_folder, operation)
    git_dir = input_folder / "git-dir"
    (input_folder / ".git").rename(git_dir)
    for name in TRIMMED_FROM_GIT_DIR:
        path = git_dir / name
        if path.is_dir():
            shutil.rmtree(path, onerror=_make_writable)
        elif path.exists():
            path.unlink()
    (git_dir / "config").write_bytes(FIXED_CONFIG.encode("utf-8"))
    # Git keeps no empty folder, so a clone would lose these anyway; Git
    # does not need them to read the repository.
    for folder in sorted(git_dir.rglob("*"), reverse=True):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()


def _make_writable(function, path, _excinfo) -> None:
    # Git makes object files read-only, which stops a delete on Windows.
    os.chmod(path, 0o666)
    function(path)


def main() -> int:
    for case, operation in GOLDEN_INPUTS.items():
        build_golden_input(GOLDEN / case, operation)
        print(f"rebuilt {case}/input ({operation})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
