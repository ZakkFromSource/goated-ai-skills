"""Read-only staleness check for doc-sync.

For each doc paired with the code it describes, the script compares the
doc's last commit with the code's and calls the doc:

- current: the code's last commit is the doc's, or an ancestor of it, so the
  doc changed at or after its code;
- stale: the doc's last commit is an ancestor of the code's, so the code
  changed after the doc;
- can't tell: neither commit is an ancestor of the other (they were made on
  branches merged later, so history gives no order), or the doc or its code
  has no commit.

Only committed history reachable from HEAD counts: uncommitted edits are not
seen, and renames are not followed. "Stale" means the doc needs a look, not
that it is wrong; deciding that stays with the agent.

It only reads: every Git call is a read, run with `--no-optional-locks`.
Output is UTF-8 with LF line endings, docs sorted by path, so the same
repository gives the same output on every machine.

Exit codes: 0 when every doc is current, 1 when any doc is stale or can't be
told (a finding), 2 for misuse, such as a pair with no code, a folder
outside any repository, or no `git` on PATH.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

HASH_LENGTH = 12
CURRENT, STALE, CANT_TELL = "current", "stale", "can't tell"
# Settings that would change what read-only Git commands print.
GIT_SETTINGS = (
    "color.ui=false", "core.quotepath=false", "core.fsmonitor=false",
    "log.follow=false", "log.showSignature=false",
)


class Misuse(Exception):
    """The script was called in a way it cannot answer."""


@dataclass
class Commit:
    hash: str
    subject: str


@dataclass
class DocReport:
    """One doc's verdict. A commit is None when its paths have none."""

    doc: str
    code: list[str]
    status: str
    reason: str
    doc_commit: Commit | None
    code_commit: Commit | None


class Git:
    """Read-only Git commands against one repository."""

    def __init__(self, root: Path, git_dir: Path | None) -> None:
        self.location = ["--git-dir", str(git_dir), "--work-tree", str(root)] if git_dir else []
        self.cwd = root
        # Pair paths are relative to the top folder, wherever --root points.
        self.cwd = Path(self.read("rev-parse", "--show-toplevel"))

    def run(self, *args: str) -> subprocess.CompletedProcess:
        settings = [part for setting in GIT_SETTINGS for part in ("-c", setting)]
        try:
            return subprocess.run(
                ["git", "--no-optional-locks", *settings, *self.location, *args],
                cwd=self.cwd, capture_output=True, check=False,
            )
        except FileNotFoundError as exc:
            raise Misuse("git is not on PATH") from exc

    def read(self, *args: str) -> str:
        run = self.run(*args)
        if run.returncode != 0:
            message = run.stderr.decode("utf-8", "replace").strip().splitlines()
            raise Misuse(message[-1] if message else f"git {args[0]} failed")
        return run.stdout.decode("utf-8", "replace").rstrip("\n")

    def last_commit(self, paths: list[str]) -> Commit | None:
        """The newest commit reachable from HEAD that touched any of `paths`,
        or None when none did. Folders count for every file under them."""

        output = self.read("log", "-1", "--format=%H%x00%s", "HEAD", "--",
                           *(f":(literal){path}" for path in paths))
        if not output:
            return None
        full_hash, subject = output.split("\0", 1)
        return Commit(full_hash, subject)

    def is_ancestor(self, older: str, newer: str) -> bool:
        """Whether `older` is `newer` or one of its ancestors."""

        run = self.run("merge-base", "--is-ancestor", older, newer)
        if run.returncode not in (0, 1):
            raise Misuse(f"cannot compare {older[:HASH_LENGTH]} and {newer[:HASH_LENGTH]}")
        return run.returncode == 0


def judge(git: Git, doc: str, code: list[str]) -> DocReport:
    """Call `doc` current, stale or can't tell against its `code` paths."""

    doc_commit = git.last_commit([doc])
    code_commit = git.last_commit(code)
    if doc_commit is None or code_commit is None:
        missing = "the doc" if doc_commit is None else "its code"
        status, reason = CANT_TELL, f"{missing} has no commit"
    elif git.is_ancestor(code_commit.hash, doc_commit.hash):
        status = CURRENT
        reason = ("the doc and its code last changed in the same commit"
                  if code_commit.hash == doc_commit.hash else "the doc changed after its code")
    elif git.is_ancestor(doc_commit.hash, code_commit.hash):
        status, reason = STALE, "the code changed after the doc"
    else:
        status = CANT_TELL
        reason = "neither last commit is an ancestor of the other, so history gives no order"
    return DocReport(doc, code, status, reason, _shortened(doc_commit), _shortened(code_commit))


def _shortened(commit: Commit | None) -> Commit | None:
    return commit and Commit(commit.hash[:HASH_LENGTH], commit.subject)


def parse_pairs(pairs: list[str]) -> dict[str, list[str]]:
    """Map each doc to its code paths, from `<doc>=<code>[,<code>...]`
    arguments; a doc named twice gets the code of both."""

    docs: dict[str, list[str]] = {}
    for pair in pairs:
        doc, _, code = pair.partition("=")
        paths = [path.strip() for path in code.split(",") if path.strip()]
        if not doc.strip() or not paths:
            raise Misuse(f"expected <doc>=<code>[,<code>...], got {pair!r}")
        listed = docs.setdefault(doc.strip(), [])
        listed += [path for path in paths if path not in listed]
    return docs


def render_text(reports: list[DocReport]) -> str:
    blocks = []
    for report in reports:
        lines = [f"{report.doc}: {report.status}", f"  code: {', '.join(report.code)}"]
        for label, commit in (("doc", report.doc_commit), ("code", report.code_commit)):
            described = f"{commit.hash} {commit.subject}" if commit else "none"
            lines.append(f"  {label} last changed: {described}")
        lines.append(f"  why: {report.reason}")
        blocks.append("\n".join(lines) + "\n")
    return "\n".join(blocks)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Call each doc current, stale or can't tell from the Git ancestry of its "
                    "last commit and its code's. Read-only; only committed history counts.",
    )
    parser.add_argument("pairs", nargs="+", metavar="DOC=CODE[,CODE...]",
                        help="A doc and the files or folders it describes, relative to the "
                             "repository's top folder.")
    parser.add_argument("--root", default=".", help="A folder in the repository. Default: here.")
    parser.add_argument("--git-dir", help="The repository's Git directory, relative to --root, "
                                          "when it is not the usual .git.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of text.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    root = Path(args.root)
    if not root.is_dir():
        print(f"not a folder: {args.root}", file=sys.stderr)
        return 2
    git_dir = (root / args.git_dir).resolve() if args.git_dir else None
    if git_dir is not None and not git_dir.is_dir():
        print(f"no Git directory at {args.git_dir}", file=sys.stderr)
        return 2
    try:
        pairs = parse_pairs(args.pairs)
        git = Git(root.resolve(), git_dir)
        reports = [judge(git, doc, code) for doc, code in sorted(pairs.items())]
    except Misuse as exc:
        print(f"cannot check staleness: {exc}", file=sys.stderr)
        return 2
    if args.json:
        sys.stdout.write(json.dumps({"docs": [asdict(report) for report in reports]}, indent=2) + "\n")
    else:
        sys.stdout.write(render_text(reports))
    return 0 if all(report.status == CURRENT for report in reports) else 1


if __name__ == "__main__":
    raise SystemExit(main())
