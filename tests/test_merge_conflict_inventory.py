"""The conflict inventory of `resolving-merge-conflicts` (Ticket 153).

Each test builds a real repository stopped in a conflict and runs the
script as an agent would, from the command line. The golden cases pin the
exact output; these tests pin what the skill relies on: both sides' commits
for each conflicted file, and a repository left exactly as it was found.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from merge_conflict_repos import GOLDEN, GOLDEN_INPUTS, OPERATIONS, build_repo


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (REPO_ROOT / "skills" / "engineering" / "resolving-merge-conflicts"
          / "scripts" / "inventory_conflicts.py")


def inventory(folder: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(folder), *args],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )


def snapshot(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def section(output: str, heading: str) -> str:
    """The lines of one file's block, from its heading to the next blank line."""

    lines = output.split("\n")
    start = next(index for index, line in enumerate(lines) if line.startswith(heading))
    end = next((index for index in range(start, len(lines)) if not lines[index]), len(lines))
    return "\n".join(lines[start:end])


class ConflictInventoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def built(self, operation: str) -> Path:
        folder = self.root / operation
        build_repo(folder, operation)
        return folder

    def test_a_merge_lists_each_conflicted_file_with_both_sides_commits(self) -> None:
        run = inventory(self.built("merge"))

        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("operation: merge\n", run.stdout)
        self.assertIn("conflicted files: 3\n", run.stdout)
        settings = section(run.stdout, "src/settings.py")
        self.assertIn("both modified, 2 hunks", settings)
        self.assertIn("Raise the timeout for large uploads", settings.split("incoming commits")[0])
        self.assertIn("Fail fast on stalled uploads", settings.split("incoming commits")[1])
        notes = section(run.stdout, "docs/notes.md")
        self.assertIn("deleted by incoming", notes)
        self.assertIn("Add notes for release 1.1", notes.split("incoming commits")[0])
        self.assertIn("Remove old release notes", notes.split("incoming commits")[1])

    def test_a_rebase_names_the_commit_being_replayed_as_incoming(self) -> None:
        run = inventory(self.built("rebase"))

        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("operation: rebase\n", run.stdout)
        self.assertIn("rebasing: feature\n", run.stdout)
        self.assertIn("conflicted files: 1\n", run.stdout)
        settings = section(run.stdout, "src/settings.py")
        current, incoming = settings.split("incoming commits")
        self.assertIn("Raise the timeout for large uploads", current)
        self.assertIn("Fail fast on stalled uploads", incoming)
        # Only the replayed commit is incoming, not the feature commits after it.
        self.assertNotIn("Remove old release notes", run.stdout)

    def test_the_inventory_changes_nothing_in_the_repository_it_reads(self) -> None:
        for operation in OPERATIONS:
            with self.subTest(operation=operation):
                folder = self.built(operation)
                before = snapshot(folder)

                inventory(folder)
                inventory(folder, "--json")

                self.assertEqual(snapshot(folder), before)

    def test_a_repository_with_nothing_in_progress_is_a_finding(self) -> None:
        run = inventory(self.built("clean"))

        self.assertEqual(run.returncode, 1)
        self.assertIn("operation: none\n", run.stdout)

    def test_a_folder_outside_any_repository_is_misuse(self) -> None:
        folder = self.root / "plain"
        folder.mkdir()
        # A parent repository would be found instead, so use a git-dir that
        # does not exist.
        run = inventory(folder, "--git-dir", "missing")

        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")

    def test_a_git_directory_under_another_name_reads_the_same(self) -> None:
        # The golden cases keep each repository's `.git` as `git-dir`.
        folder = self.built("merge")
        expected = inventory(folder).stdout
        (folder / ".git").rename(folder / "git-dir")

        run = inventory(folder, "--git-dir", "git-dir")

        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout, expected)

    def test_a_fresh_build_matches_the_stored_golden_repositories(self) -> None:
        # Fixed dates and authors make the builder's hashes repeatable, so
        # the stored golden inputs are what the builder makes today.
        for case, operation in GOLDEN_INPUTS.items():
            if case.endswith("-json"):
                continue
            with self.subTest(case=case):
                expected = (GOLDEN / case / "expected.txt").read_text(encoding="utf-8")

                self.assertEqual(inventory(self.built(operation)).stdout, expected)


if __name__ == "__main__":
    unittest.main()
