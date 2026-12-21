"""The staleness check of `doc-sync` (Ticket 148).

Each test builds a real repository with a fixed history and runs the script
as an agent would, from the command line. The golden cases pin the exact
output; these tests pin what the skill relies on: each doc called current,
stale or "can't tell" from the ancestry of its last commit and its code's,
and a repository left exactly as it was found.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from doc_staleness_repos import GOLDEN, GOLDEN_INPUTS, build_repo


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "skills" / "engineering" / "doc-sync" / "scripts" / "check_staleness.py"


def check(folder: Path, *args: str) -> subprocess.CompletedProcess:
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


class DocStalenessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls._tmp.name) / "repo"
        build_repo(cls.repo)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def verdict(self, pair: str) -> str:
        run = check(self.repo, "--json", pair)
        self.assertIn(run.returncode, (0, 1), run.stderr)
        (doc,) = json.loads(run.stdout)["docs"]
        return doc["status"]

    def test_code_changed_after_its_doc_marks_the_doc_stale(self) -> None:
        run = check(self.repo, "docs/upload.md=src/upload.py")

        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertIn("docs/upload.md: stale\n", run.stdout)
        self.assertIn("Upload 200 files per batch", run.stdout)

    def test_a_doc_changed_after_its_code_is_current(self) -> None:
        run = check(self.repo, "docs/retry.md=src/retry.py")

        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("docs/retry.md: current\n", run.stdout)
        self.assertIn("Document five retries", run.stdout)

    def test_a_doc_changed_in_the_same_commit_as_its_code_is_current(self) -> None:
        self.assertEqual(self.verdict("docs/cli.md=src/cli.py"), "current")

    def test_doc_and_code_last_changed_on_unordered_branches_is_cant_tell(self) -> None:
        run = check(self.repo, "docs/report.md=src/report.py")

        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertIn("docs/report.md: can't tell\n", run.stdout)
        self.assertIn("neither", run.stdout)

    def test_a_doc_with_no_commit_is_cant_tell(self) -> None:
        self.assertEqual(self.verdict("docs/missing.md=src/upload.py"), "can't tell")

    def test_any_changed_code_path_counts_against_the_doc(self) -> None:
        # src/cli.py alone leaves docs/cli.md current; src/upload.py changed later.
        self.assertEqual(self.verdict("docs/cli.md=src/cli.py,src/upload.py"), "stale")

    def test_a_folder_counts_as_code(self) -> None:
        self.assertEqual(self.verdict("docs/retry.md=src"), "stale")

    def test_docs_are_reported_in_path_order(self) -> None:
        run = check(self.repo, "docs/upload.md=src/upload.py", "docs/cli.md=src/cli.py")

        self.assertLess(run.stdout.index("docs/cli.md"), run.stdout.index("docs/upload.md"))

    def test_a_pair_without_code_is_misuse(self) -> None:
        run = check(self.repo, "docs/upload.md")

        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")

    def test_a_folder_outside_any_repository_is_misuse(self) -> None:
        with tempfile.TemporaryDirectory() as plain:
            # A parent repository would be found instead, so use a git-dir
            # that does not exist.
            run = check(Path(plain), "--git-dir", "missing", "docs/a.md=src")

        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, "")

    def test_the_check_changes_nothing_in_the_repository_it_reads(self) -> None:
        before = snapshot(self.repo)

        check(self.repo, "docs/upload.md=src/upload.py", "docs/report.md=src/report.py")
        check(self.repo, "--json", "docs/retry.md=src")

        self.assertEqual(snapshot(self.repo), before)

    def test_a_fresh_build_matches_the_stored_golden_repositories(self) -> None:
        # Fixed dates and authors make the builder's hashes repeatable, so the
        # stored golden inputs are what the builder makes today.
        for case in GOLDEN_INPUTS:
            with self.subTest(case=case):
                args = yaml.safe_load((GOLDEN / case / "case.yaml").read_text(encoding="utf-8"))["args"]
                self.assertEqual(args[:2], ["--git-dir", "git-dir"])
                expected = (GOLDEN / case / "expected.txt").read_text(encoding="utf-8")

                self.assertEqual(check(self.repo, *args[2:]).stdout, expected)


if __name__ == "__main__":
    unittest.main()
