"""Build a small Git repository whose docs are current, stale or unordered
against their code (Ticket 148).

`build_repo(folder)` makes one repository with a fixed history. Every
author, committer and date is fixed, and no user or system Git config is
read, so the commit hashes are the same on every machine. Its doc and code
pairs:

- `docs/retry.md` and `src/retry.py`: the doc changed after the code
  (current).
- `docs/cli.md` and `src/cli.py`: both changed only in the first commit
  (current, one commit).
- `docs/upload.md` and `src/upload.py`: the code changed after the doc
  (stale).
- `docs/report.md` and `src/report.py`: the doc changed on a branch while
  the code changed on `main`, then the branch merged, so neither last commit
  is an ancestor of the other ("can't tell").

Run as a script, it rebuilds the inputs of the staleness golden cases under
`stack/fixtures/scripts/doc-sync/`. A golden case cannot hold a folder named
`.git`, so each input keeps the Git directory as `git-dir/`, trimmed to the
files Git reads, and the case passes `--git-dir git-dir`. Rebuilding changes
inputs only; expected outputs still change only through
`scripts/update_golden.py`.

Expect a rebuild to change binary files even when nothing else changed:
`git-dir/index` stores file times, and object files may compress differently
under another zlib. The fixtures are correct when the script's output still
matches each case's `expected.txt`, not when they are byte-identical to the
last build.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
GOLDEN = REPO_ROOT / "stack" / "fixtures" / "scripts" / "doc-sync" / "check-staleness"
# Golden case folders whose input is the built repository.
GOLDEN_INPUTS = ("current", "stale", "unordered", "all-pairs-json", "never-committed", "bad-pair")
TRIMMED_FROM_GIT_DIR = ("hooks", "logs", "info", "description", "COMMIT_EDITMSG", "FETCH_HEAD",
                        "ORIG_HEAD", "fsmonitor--daemon")
FIXED_CONFIG = "[core]\n\trepositoryformatversion = 0\n\tbare = false\n"


class _Repo:
    """A repository under construction. Its clock ticks a minute per Git
    command, so each commit has its own fixed date."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.minute = 0

    def git(self, *args: str) -> None:
        self.minute += 1
        date = f"2026-01-01T{self.minute // 60:02d}:{self.minute % 60:02d}:00+00:00"
        # Drop the caller's GIT_* variables, such as GIT_DIR from a hook.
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
        }
        run = subprocess.run(
            ["git", "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false", *args],
            cwd=self.folder, env=env, capture_output=True, text=True, check=False,
        )
        if run.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)} failed: {run.stderr.strip()}")

    def commit(self, subject: str, files: dict[str, str]) -> None:
        for path, text in files.items():
            target = self.folder / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
            self.git("add", path)
        self.git("commit", "-q", "-m", subject)


def build_repo(folder: Path) -> None:
    """Make the repository in `folder`, an empty or missing folder."""

    folder.mkdir(parents=True, exist_ok=True)
    repo = _Repo(folder)
    # A Git that defaults to SHA-256 would give hashes the stored output lacks.
    repo.git("init", "-q", "--initial-branch=main", "--object-format=sha1")
    repo.commit("Add the uploader and its docs", {
        "src/upload.py": "BATCH_SIZE = 100\n",
        "src/retry.py": "RETRIES = 3\n",
        "src/cli.py": "COMMAND = 'upload'\n",
        "src/report.py": "FORMAT = 'text'\n",
        "docs/upload.md": "# Upload\n\nUploads 100 files per batch.\n",
        "docs/retry.md": "# Retry\n\nRetries 3 times.\n",
        "docs/cli.md": "# CLI\n\nRun `uploader upload`.\n",
        "docs/report.md": "# Report\n\nPrints a text report.\n",
    })
    repo.commit("Retry five times", {"src/retry.py": "RETRIES = 5\n"})
    repo.commit("Document five retries", {"docs/retry.md": "# Retry\n\nRetries 5 times.\n"})
    repo.commit("Upload 200 files per batch", {"src/upload.py": "BATCH_SIZE = 200\n"})
    repo.git("checkout", "-q", "-b", "report-docs")
    repo.commit("Describe the report columns",
                {"docs/report.md": "# Report\n\nPrints a text report with one column per file.\n"})
    repo.git("checkout", "-q", "main")
    repo.commit("Print the report as JSON", {"src/report.py": "FORMAT = 'json'\n"})
    repo.git("merge", "-q", "--no-ff", "--no-edit", "report-docs")


def build_golden_input(case: Path) -> None:
    """Rebuild one golden case's `input/` folder, with the Git directory
    kept as `git-dir/`."""

    input_folder = case / "input"
    if input_folder.exists():
        shutil.rmtree(input_folder, onerror=_make_writable)
    build_repo(input_folder)
    git_dir = input_folder / "git-dir"
    (input_folder / ".git").rename(git_dir)
    for name in TRIMMED_FROM_GIT_DIR:
        path = git_dir / name
        if path.is_dir():
            shutil.rmtree(path, onerror=_make_writable)
        elif path.exists():
            path.unlink()
    (git_dir / "config").write_bytes(FIXED_CONFIG.encode("utf-8"))
    # Git keeps no empty folder, and Git does not need them to read the
    # repository.
    for folder in sorted(git_dir.rglob("*"), reverse=True):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()


def _make_writable(function, path, _excinfo) -> None:
    # Git makes object files read-only, which stops a delete on Windows.
    os.chmod(path, 0o666)
    function(path)


def main() -> int:
    for case in GOLDEN_INPUTS:
        build_golden_input(GOLDEN / case)
        print(f"rebuilt {case}/input")
    return 0


if __name__ == "__main__":
    sys.exit(main())
