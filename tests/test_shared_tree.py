"""The shared copy of `stack/` and `skills/` is whole again after each use."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import shared_tree

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY = Path("stack") / "goated-stack.yaml"
SKILL = Path("skills") / "engineering" / "tdd" / "SKILL.md"
ROUTING = Path("stack") / "fixtures" / "routing"


def paths(root: Path) -> set[str]:
    """Every file and folder under `root`, folders ending in `/`."""

    found = set()
    for folder, folders, files in os.walk(root):
        inside = Path(folder).relative_to(root).as_posix()
        found.update(f"{inside}/{name}/" for name in folders)
        found.update(f"{inside}/{name}" for name in files)
    return found


class BorrowedTreeTests(unittest.TestCase):
    def assertSameAsRepository(self, root: Path, *files: Path) -> None:
        for file in files:
            with self.subTest(file.as_posix()):
                self.assertEqual((root / file).read_bytes(), (REPO_ROOT / file).read_bytes())

    def test_a_borrowed_tree_holds_what_the_repository_holds(self) -> None:
        with shared_tree.borrowed_tree() as root:
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["skills", "stack"])
            for name in ("skills", "stack"):
                self.assertEqual(paths(root / name), paths(REPO_ROOT / name))
            self.assertSameAsRepository(root, REGISTRY, SKILL)

    def test_the_next_borrower_sees_none_of_the_last_ones_changes(self) -> None:
        with shared_tree.borrowed_tree() as root:
            before = paths(root)
            original = (root / REGISTRY).read_bytes()
            (root / REGISTRY).write_bytes(original[::-1])  # The same size.
            shutil.rmtree(root / ROUTING)
            (root / "skills" / "new" / "deep").mkdir(parents=True)
            (root / "skills" / "new" / "deep" / "file.md").write_text("x", encoding="utf-8")
            (root / "beside.md").write_text("x", encoding="utf-8")
            # A folder where a file was.
            (root / SKILL).unlink()
            (root / SKILL).mkdir()
        removed = [path.relative_to(REPO_ROOT) for path in (REPO_ROOT / ROUTING).glob("*.yaml")]
        self.assertTrue(removed)
        with shared_tree.borrowed_tree() as root:
            self.assertEqual(paths(root), before)
            self.assertSameAsRepository(root, REGISTRY, SKILL, *removed)

    def test_a_change_is_undone_when_the_borrower_fails(self) -> None:
        with self.assertRaises(ZeroDivisionError):
            with shared_tree.borrowed_tree() as root:
                (root / SKILL).write_text("broken", encoding="utf-8")
                raise ZeroDivisionError
        with shared_tree.borrowed_tree() as root:
            self.assertSameAsRepository(root, SKILL)

    def test_a_second_borrower_at_the_same_time_is_refused(self) -> None:
        with shared_tree.borrowed_tree():
            with self.assertRaisesRegex(RuntimeError, "already borrowed"):
                with shared_tree.borrowed_tree():
                    pass

    def test_a_tree_that_cannot_be_put_back_fails_its_borrower_and_is_not_lent_again(self) -> None:
        # The repository's own file changes after the copy was made, as when
        # someone edits it during a run, so the restore brings back another.
        with tempfile.TemporaryDirectory() as folder:
            edited = Path(folder) / SKILL
            edited.parent.mkdir(parents=True)
            edited.write_text("edited during the run", encoding="utf-8")
            with mock.patch.object(shared_tree, "REPO_ROOT", REPO_ROOT):
                with self.assertRaisesRegex(RuntimeError, "could not be restored: .*tdd/SKILL.md"):
                    with shared_tree.borrowed_tree() as root:
                        (root / SKILL).unlink()
                        shared_tree.REPO_ROOT = Path(folder)
        with shared_tree.borrowed_tree() as root:
            self.assertSameAsRepository(root, SKILL)


if __name__ == "__main__":
    unittest.main()
