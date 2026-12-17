"""Read-only conflict inventory for resolving-merge-conflicts.

During a merge, rebase, cherry-pick or revert that stopped on conflicts,
the script names the operation and lists each conflicted file: how each side
changed it, each conflict hunk's lines in the working tree, and the commits
with their subjects that touched the file on each side. It resolves nothing,
stages nothing and never continues or aborts the operation; tracing intent
and resolving stay with the agent.

Sides are named by role, not by Git's `ours` and `theirs`, which swap
meaning during a rebase: `current` is the history being built on (HEAD),
`incoming` is what the operation applies to it.

It only reads: every Git call is a read, run with `--no-optional-locks` so
not even the index's cached file data is refreshed. Output is UTF-8 with LF
line endings and paths relative to the work tree, so the same repository
gives the same output on every machine.

Exit codes: 0 for an operation in progress, 1 when no supported operation
is in progress (a finding: there is nothing for the skill to resolve), 2 for
misuse, such as a folder outside any repository or no `git` on PATH.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

HASH_LENGTH = 12
SIDES_NOTE = (
    "current is the history being built on (HEAD); incoming is what the "
    "operation applies. Git's ours and theirs swap meaning during a rebase."
)
# Index stages present for a path -> how the two sides changed it. Stage 1
# is the common base, 2 the current side, 3 the incoming side.
STATUS_BY_STAGES = {
    frozenset({1, 2, 3}): "both modified",
    frozenset({2, 3}): "both added",
    frozenset({1, 2}): "deleted by incoming",
    frozenset({1, 3}): "deleted by current",
    frozenset({2}): "added by current",
    frozenset({3}): "added by incoming",
    frozenset({1}): "deleted by both",
}
# Settings that would change what read-only Git commands print or write.
GIT_SETTINGS = (
    "color.ui=false", "core.quotepath=false", "core.fsmonitor=false",
    "log.follow=false", "log.showSignature=false",
)


class Misuse(Exception):
    """The script cannot read a repository where it was pointed."""


@dataclass
class Commit:
    hash: str
    subject: str


@dataclass
class Hunk:
    start: int
    end: int | None  # None when the hunk has no closing marker
    current_lines: int
    incoming_lines: int


@dataclass
class ConflictedFile:
    path: str
    status: str
    hunks: list[Hunk]
    in_work_tree: bool
    current_commits: list[Commit] | None  # None when the sides are unknown
    incoming_commits: list[Commit] | None


@dataclass
class Inventory:
    operation: str
    rebasing: str | None
    current: str | None
    incoming: str | None
    files: list[ConflictedFile] = field(default_factory=list)


class Git:
    """Read-only Git commands against one repository."""

    def __init__(self, root: Path, git_dir: Path | None) -> None:
        self.location = ["--git-dir", str(git_dir), "--work-tree", str(root)] if git_dir else []
        self.cwd = root
        self.top = Path(self.read("rev-parse", "--show-toplevel"))
        self.cwd = self.top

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

    def commit(self, ref: str) -> str | None:
        """The full hash `ref` names, or None when it names no commit."""

        run = self.run("rev-parse", "-q", "--verify", f"{ref}^{{commit}}")
        if run.returncode != 0:
            return None
        return run.stdout.decode().strip()

    def state_exists(self, name: str) -> bool:
        return (self.top / self.read("rev-parse", "--git-path", name)).exists()

    def state_text(self, name: str) -> str | None:
        path = self.top / self.read("rev-parse", "--git-path", name)
        return path.read_text(encoding="utf-8").strip() if path.is_file() else None

    def describe(self, full_hash: str) -> str:
        return f"{full_hash[:HASH_LENGTH]} {self.read('log', '-1', '--format=%s', full_hash)}"

    def log(self, tip: str, exclude: list[str], path: str) -> list[Commit]:
        output = self.read("log", "--format=%H%x00%s", tip, *(f"^{ref}" for ref in exclude),
                           "--", f":(literal){path}")
        return [Commit(line.split("\0")[0][:HASH_LENGTH], line.split("\0", 1)[1])
                for line in output.split("\n") if line]


@dataclass
class Sides:
    """Which history each side's commits come from: a tip and the commits
    to leave out, as in `git log <tip> ^<exclude>...`."""

    current_tip: str
    current_exclude: list[str]
    incoming_tip: str
    incoming_exclude: list[str]


def detect(git: Git) -> tuple[Inventory, Sides | None]:
    """Name the operation in progress and where each side's commits are."""

    head = git.commit("HEAD")
    branch = git.run("symbolic-ref", "-q", "--short", "HEAD").stdout.decode().strip()
    current = None
    if head:
        current = f"HEAD {git.describe(head)}" + (f" (branch {branch})" if branch else " (detached)")

    def applied(ref: str, operation: str, rebasing: str | None = None) -> tuple[Inventory, Sides | None]:
        # A replayed commit's changes are relative to its parent.
        picked = git.commit(ref)
        if picked is None:
            return Inventory(operation, rebasing, current, None), None
        parent = git.commit(f"{picked}^")
        base = [parent] if parent else []
        sides = Sides("HEAD", base, picked, base)
        return Inventory(operation, rebasing, current, f"{ref} {git.describe(picked)}"), sides

    if git.state_exists("rebase-merge") or git.state_exists("rebase-apply"):
        if git.state_exists("rebase-apply/applying"):
            return Inventory("none", None, current, None), None  # `git am`, not a rebase
        head_name = git.state_text("rebase-merge/head-name") or git.state_text("rebase-apply/head-name")
        rebasing = head_name.removeprefix("refs/heads/") if head_name else None
        return applied("REBASE_HEAD", "rebase", rebasing)
    merge_head = git.commit("MERGE_HEAD")
    if merge_head:
        sides = Sides("HEAD", [merge_head], merge_head, ["HEAD"])
        return Inventory("merge", None, current, f"MERGE_HEAD {git.describe(merge_head)}"), sides
    if git.commit("CHERRY_PICK_HEAD"):
        return applied("CHERRY_PICK_HEAD", "cherry-pick")
    reverted = git.commit("REVERT_HEAD")
    if reverted:
        # A revert applies the reverted commit backwards, so the base is the
        # commit itself and the incoming change is the commit.
        parent = git.commit(f"{reverted}^")
        sides = Sides("HEAD", [reverted], reverted, [parent] if parent else [])
        return Inventory("revert", None, current, f"revert of REVERT_HEAD {git.describe(reverted)}"), sides
    return Inventory("none", None, current, None), None


def conflicted_paths(git: Git) -> dict[str, set[int]]:
    """Each unmerged path in the index with the stages it has."""

    stages: dict[str, set[int]] = {}
    for entry in git.read("ls-files", "-u", "-z").split("\0"):
        if entry:
            info, path = entry.split("\t", 1)
            stages.setdefault(path, set()).add(int(info.split()[2]))
    return stages


def find_hunks(text: str) -> list[Hunk]:
    """The conflict hunks in a working-tree file, by their marker lines.
    Base lines of a diff3-style hunk count on neither side."""

    hunks: list[Hunk] = []
    section = None
    for number, line in enumerate(text.split("\n"), start=1):
        line = line.rstrip("\r")
        marker = line[:7] if len(line) == 7 or line[7:8] == " " else ""
        if marker == "<<<<<<<" and section is None:
            hunks.append(Hunk(number, None, 0, 0))
            section = "current"
        elif section is None:
            continue
        elif marker == "|||||||":
            section = "base"
        elif marker == "=======":
            section = "incoming"
        elif marker == ">>>>>>>":
            hunks[-1].end = number
            section = None
        elif section == "current":
            hunks[-1].current_lines += 1
        elif section == "incoming":
            hunks[-1].incoming_lines += 1
    return hunks


def take_inventory(git: Git) -> Inventory:
    inventory, sides = detect(git)
    for path, stages in sorted(conflicted_paths(git).items()):
        file = git.top / path
        hunks = find_hunks(file.read_bytes().decode("utf-8", "replace")) if file.is_file() else []
        current = incoming = None
        if sides:
            current = git.log(sides.current_tip, sides.current_exclude, path)
            incoming = git.log(sides.incoming_tip, sides.incoming_exclude, path)
        status = STATUS_BY_STAGES[frozenset(stages)]  # every non-empty stage set is listed
        inventory.files.append(ConflictedFile(path, status, hunks, file.is_file(), current, incoming))
    return inventory


def render_text(inventory: Inventory) -> str:
    lines = [f"operation: {inventory.operation}"]
    if inventory.rebasing:
        lines.append(f"rebasing: {inventory.rebasing}")
    lines.append(f"current: {inventory.current or 'none'}")
    if inventory.operation != "none":
        lines.append(f"incoming: {inventory.incoming or 'unknown'}")
        lines.append(f"sides: {SIDES_NOTE}")
    lines.append(f"conflicted files: {len(inventory.files)}")
    for file in inventory.files:
        count = len(file.hunks)
        lines += ["", f"{file.path}: {file.status}, {count} hunk{'' if count == 1 else 's'}"]
        if not file.in_work_tree:
            lines.append("  not in the work tree")
        for index, hunk in enumerate(file.hunks, start=1):
            end = hunk.end if hunk.end is not None else "end of file, no closing marker"
            lines.append(f"  hunk {index}: lines {hunk.start}-{end}"
                         f" (current {hunk.current_lines}, incoming {hunk.incoming_lines})")
        for side, commits in (("current", file.current_commits), ("incoming", file.incoming_commits)):
            lines.append(f"  {side} commits:" + ("" if commits else " unknown" if commits is None else " none"))
            lines += [f"    {commit.hash} {commit.subject}" for commit in commits or []]
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="List each conflicted file and hunk of the merge, rebase, cherry-pick "
                    "or revert in progress, with the commits on both sides. Read-only.",
    )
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
        inventory = take_inventory(Git(root.resolve(), git_dir))
    except Misuse as exc:
        print(f"cannot read a repository: {exc}", file=sys.stderr)
        return 2
    if args.json:
        sys.stdout.write(json.dumps(asdict(inventory), indent=2) + "\n")
    else:
        sys.stdout.write(render_text(inventory))
    return 1 if inventory.operation == "none" else 0


if __name__ == "__main__":
    raise SystemExit(main())
