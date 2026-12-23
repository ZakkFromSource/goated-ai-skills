"""Installed-copy sync: dry run by default, configured targets only, no
deletion without its flag (Ticket 158, ADR 0005).

Every test writes to a fresh temporary directory, never to a real install
location. The repo itself is the read-only source.
"""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from tools.sync_installed_copies import main


REPO_ROOT = Path(__file__).resolve().parents[1]
TDD_SKILL_MD = REPO_ROOT / "skills" / "engineering" / "tdd" / "SKILL.md"


def snapshot(root: Path) -> dict[str, bytes]:
    """Every file under root, by relative path, with its bytes."""

    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def make_directory_link(link: Path, folder: Path) -> None:
    """Link to a folder without special rights: a junction on Windows, where
    a symlink can need them, and a symlink elsewhere."""

    if os.name == "nt":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(folder)],
            check=True,
            capture_output=True,
        )
    else:
        os.symlink(folder, link)


def remove_directory_link(link: Path) -> None:
    """Remove a directory symlink or junction itself, never what it points to.

    Python 3.11's rmtree on Windows fails on such a link inside a temporary
    folder, so tests remove it first. On Windows os.rmdir removes only the
    link; elsewhere a symlink is a file entry for os.unlink.
    """

    if os.name == "nt":
        os.rmdir(link)
    else:
        os.unlink(link)


class SyncTestCase(unittest.TestCase):
    def setUp(self) -> None:
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name)
        self.config_path = self.home / "sync.yaml"

    def write_config(self, text: str) -> None:
        self.config_path.write_text(text, encoding="utf-8")

    def run_sync(self, *flags: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--config", str(self.config_path), *flags])
        return code, out.getvalue(), err.getvalue()

    def flat_target(self, name: str = "skills") -> Path:
        target = self.home / name
        self.write_config(
            "targets:\n"
            f"  - name: flat\n    layout: flat-skills\n    path: {target.as_posix()}\n"
            "skills: [tdd]\n"
        )
        return target


class DefaultRunWritesNothing(SyncTestCase):
    def test_default_run_lists_adds_and_writes_nothing(self) -> None:
        target = self.flat_target()
        before = snapshot(self.home)

        code, out, _ = self.run_sync()

        self.assertEqual(0, code)
        self.assertIn("add tdd/SKILL.md", out)
        self.assertIn("dry run", out.lower())
        self.assertEqual(before, snapshot(self.home))
        self.assertFalse(target.exists())

    def test_default_run_shows_a_diff_for_a_changed_file(self) -> None:
        target = self.flat_target()
        installed = target / "tdd" / "SKILL.md"
        installed.parent.mkdir(parents=True)
        installed.write_text("an older copy\n", encoding="utf-8")
        before = snapshot(self.home)

        code, out, _ = self.run_sync()

        self.assertEqual(0, code)
        self.assertIn("update tdd/SKILL.md", out)
        self.assertIn("-an older copy", out)
        self.assertIn("+# Test-Driven Development", out)
        self.assertEqual(before, snapshot(self.home))


class WriteFlag(SyncTestCase):
    def test_write_copies_to_the_configured_target_only(self) -> None:
        target = self.flat_target()
        bystander = self.home / "other"
        bystander.mkdir()
        (bystander / "keep.txt").write_bytes(b"mine\n")

        code, _, _ = self.run_sync("--write")

        self.assertEqual(0, code)
        self.assertEqual(
            TDD_SKILL_MD.read_bytes(), (target / "tdd" / "SKILL.md").read_bytes()
        )
        self.assertEqual({"keep.txt": b"mine\n"}, snapshot(bystander))
        written = {p.name for p in self.home.iterdir()}
        self.assertEqual({"sync.yaml", "other", "skills"}, written)
        # The selected skill only: no other skill folder appears.
        self.assertEqual(["tdd"], sorted(p.name for p in target.iterdir()))

    def test_second_run_after_write_has_nothing_to_do(self) -> None:
        self.flat_target()
        self.run_sync("--write")

        code, out, _ = self.run_sync()

        self.assertEqual(0, code)
        self.assertIn("up to date", out)
        self.assertNotIn("add ", out)

    def test_target_flag_limits_the_run_to_named_targets(self) -> None:
        first, second = self.home / "one", self.home / "two"
        self.write_config(
            "targets:\n"
            f"  - name: one\n    layout: flat-skills\n    path: {first.as_posix()}\n"
            f"  - name: two\n    layout: flat-skills\n    path: {second.as_posix()}\n"
            "skills: [tdd]\n"
        )

        code, _, _ = self.run_sync("--write", "--target", "two")

        self.assertEqual(0, code)
        self.assertFalse(first.exists())
        self.assertTrue((second / "tdd" / "SKILL.md").is_file())


class Layouts(SyncTestCase):
    def test_distribution_layout_keeps_package_paths(self) -> None:
        root = self.home / "goated"
        self.write_config(
            "targets:\n"
            f"  - name: dist\n    layout: distribution\n    path: {root.as_posix()}\n"
            "skills: [tdd]\n"
        )

        code, _, _ = self.run_sync("--write")

        self.assertEqual(0, code)
        self.assertEqual(
            TDD_SKILL_MD.read_bytes(),
            (root / "skills" / "engineering" / "tdd" / "SKILL.md").read_bytes(),
        )
        self.assertEqual(
            (REPO_ROOT / "stack" / "goated-stack.yaml").read_bytes(),
            (root / "stack" / "goated-stack.yaml").read_bytes(),
        )

    def test_stack_and_policy_file_layouts(self) -> None:
        stack_dir = self.home / "stack"
        policy = self.home / "rules" / "goated-stack.md"
        self.write_config(
            "targets:\n"
            f"  - name: stack\n    layout: stack\n    path: {stack_dir.as_posix()}\n"
            f"  - name: policy\n    layout: policy-file\n    path: {policy.as_posix()}\n"
        )

        code, _, _ = self.run_sync("--write")

        self.assertEqual(0, code)
        self.assertEqual(
            (REPO_ROOT / "stack" / "AGENTS.md").read_bytes(), policy.read_bytes()
        )
        self.assertEqual(["goated-stack.md"], os.listdir(policy.parent))
        self.assertEqual(
            (REPO_ROOT / "stack" / "enforcement-contract.md").read_bytes(),
            (stack_dir / "enforcement-contract.md").read_bytes(),
        )


class DistributionReadmes(SyncTestCase):
    """The READMEs beside the skill folders in a distribution (Ticket 171)."""

    ROOT_README = "skills/README.md"
    CATEGORY_README = "skills/engineering/README.md"
    OTHER_CATEGORY_README = "skills/productivity/README.md"

    def distribution_target(self) -> Path:
        root = self.home / "goated"
        self.write_config(
            "targets:\n"
            f"  - name: dist\n    layout: distribution\n    path: {root.as_posix()}\n"
            "skills: [tdd]\n"
        )
        return root

    def put(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def small_source(self) -> Path:
        """Sync from a small repository instead of this one, whose stack
        takes seconds to copy. Like this one, it holds skills in categories
        the config does not select."""

        repo = self.home / "source"
        self.put(repo / "stack" / "AGENTS.md", "policy\n")
        registry = "skills:\n"
        for category, skill in (("engineering", "tdd"), ("productivity", "notes"),
                                ("agent-workflows", "router")):
            registry += f"  - name: {skill}\n    path: skills/{category}/{skill}/SKILL.md\n"
            self.put(repo / "skills" / category / skill / "SKILL.md", f"{skill}\n")
            self.put(repo / "skills" / category / "README.md", f"{category} catalog\n")
        self.put(repo / "stack" / "goated-stack.yaml", registry)
        self.put(repo / self.ROOT_README, "catalog\n")
        source = mock.patch("tools.sync_installed_copies.REPO_ROOT", repo)
        source.start()
        self.addCleanup(source.stop)
        return repo

    def test_missing_and_changed_readmes_are_listed_then_copied(self) -> None:
        repo = self.small_source()
        root = self.distribution_target()
        installed = self.put(root / self.CATEGORY_README, "an older copy\n")

        code, out, _ = self.run_sync()

        self.assertEqual(0, code)
        self.assertIn(f"  add {self.ROOT_README}\n", out)
        self.assertIn(f"  update {self.CATEGORY_README}\n", out)
        self.assertIn("-an older copy", out)
        self.assertEqual("an older copy\n", installed.read_text(encoding="utf-8"))
        self.assertFalse((root / self.ROOT_README).exists())

        self.run_sync("--write")

        for readme in (self.ROOT_README, self.CATEGORY_README):
            self.assertEqual(
                (repo / readme).read_bytes(), (root / readme).read_bytes()
            )

    def test_second_run_after_write_is_up_to_date(self) -> None:
        # From this repository itself, so with every file it really ships.
        root = self.distribution_target()
        self.run_sync("--write")
        self.assertTrue((root / self.CATEGORY_README).is_file())

        code, out, _ = self.run_sync()

        self.assertEqual(0, code)
        self.assertIn("  up to date\n", out)

    def test_category_without_a_selected_skill_is_left_alone(self) -> None:
        self.small_source()
        root = self.distribution_target()
        other = self.put(root / self.OTHER_CATEGORY_README, "an older copy\n")

        code, out, _ = self.run_sync("--write", "--delete")

        self.assertEqual(0, code)
        self.assertNotIn(self.OTHER_CATEGORY_README, out)
        self.assertEqual("an older copy\n", other.read_text(encoding="utf-8"))
        self.assertFalse((root / "skills" / "agent-workflows").exists())

    def test_unknown_files_beside_the_readmes_are_never_listed_or_deleted(self) -> None:
        self.small_source()
        root = self.distribution_target()
        self.run_sync("--write")
        skills = root / "skills"
        mine = [
            self.put(skills / "my-notes.md", "mine\n"),
            self.put(skills / "engineering" / "my-notes.md", "mine\n"),
            self.put(skills / "engineering" / "my-skill" / "README.md", "mine\n"),
        ]

        for flags in ((), ("--write", "--delete")):
            code, out, _ = self.run_sync(*flags)
            self.assertEqual(0, code)
            self.assertIn("  up to date\n", out)
        for path in mine:
            self.assertEqual("mine\n", path.read_text(encoding="utf-8"))

    def test_link_where_a_readme_belongs_is_refused(self) -> None:
        self.small_source()
        root = self.distribution_target()
        outside = self.home / "elsewhere"
        outside.mkdir()
        for readme in (self.ROOT_README, self.CATEGORY_README):
            with self.subTest(readme=readme):
                link = root / readme
                link.parent.mkdir(parents=True, exist_ok=True)
                make_directory_link(link, outside)
                try:
                    code, _, err = self.run_sync("--write")
                finally:
                    remove_directory_link(link)

                self.assertEqual(2, code)
                self.assertIn("target holds a link, which sync refuses", err)
                self.assertIn(str(Path(readme)), err)
                self.assertEqual([], os.listdir(outside))

    def test_source_readme_that_is_missing_or_a_link_is_refused(self) -> None:
        repo = self.small_source()
        (repo / self.CATEGORY_README).unlink()
        root = self.distribution_target()
        outside = self.home / "elsewhere"
        outside.mkdir()

        missing_code, _, missing_err = self.run_sync("--write")
        link = repo / self.CATEGORY_README
        make_directory_link(link, outside)
        try:
            link_code, _, link_err = self.run_sync("--write")
        finally:
            remove_directory_link(link)

        self.assertEqual((2, 2), (missing_code, link_code))
        self.assertIn("source file not found", missing_err)
        self.assertIn("source holds a link", link_err)
        self.assertFalse(root.exists())


class Deletion(SyncTestCase):
    def install_with_extra_file(self) -> tuple[Path, Path]:
        target = self.flat_target()
        self.run_sync("--write")
        extra = target / "tdd" / "references" / "retired.md"
        extra.write_text("left from an older version\n", encoding="utf-8")
        personal = target / "my-own-skill" / "SKILL.md"
        personal.parent.mkdir()
        personal.write_text("not GOATED's\n", encoding="utf-8")
        return extra, personal

    def test_write_without_delete_flag_lists_but_keeps_extra_files(self) -> None:
        extra, personal = self.install_with_extra_file()

        code, out, _ = self.run_sync("--write")

        self.assertEqual(0, code)
        self.assertIn("would delete tdd/references/retired.md", out)
        self.assertIn("--delete", out)
        self.assertTrue(extra.exists())
        self.assertTrue(personal.exists())

    def test_delete_flag_removes_extras_inside_synced_folders_only(self) -> None:
        extra, personal = self.install_with_extra_file()

        code, out, _ = self.run_sync("--write", "--delete")

        self.assertEqual(0, code)
        self.assertIn("delete tdd/references/retired.md", out)
        self.assertFalse(extra.exists())
        # A folder sync does not manage is never listed or touched.
        self.assertTrue(personal.exists())
        self.assertNotIn("my-own-skill", out)

    def test_delete_flag_without_write_is_refused(self) -> None:
        extra, _ = self.install_with_extra_file()

        code, _, err = self.run_sync("--delete")

        self.assertEqual(2, code)
        self.assertIn("--delete", err)
        self.assertTrue(extra.exists())


class ExampleConfig(SyncTestCase):
    def test_documented_example_is_accepted_and_names_no_real_path(self) -> None:
        example = yaml.safe_load(
            (REPO_ROOT / "tools" / "sync.example.yaml").read_text(encoding="utf-8")
        )
        for target in example["targets"]:
            self.assertTrue(target["path"].startswith("~/"), target["path"])
            # Point each target at a temp folder so no real location is read.
            target["path"] = (self.home / target["name"]).as_posix()
        self.write_config(yaml.safe_dump(example))

        code, out, err = self.run_sync()

        self.assertEqual((0, ""), (code, err))
        for target in example["targets"]:
            self.assertIn(f"[{target['name']}] {target['layout']}", out)


class TargetValidation(SyncTestCase):
    def assert_refused(self, message: str, *flags: str, write: bool = True) -> None:
        before = snapshot(self.home)
        code, _, err = self.run_sync(*(["--write"] if write else []), *flags)
        self.assertEqual(2, code)
        self.assertIn(message, err)
        self.assertEqual(before, snapshot(self.home))

    def test_relative_target_path_is_refused(self) -> None:
        self.write_config(
            "targets:\n  - name: rel\n    layout: flat-skills\n    path: some/where\n"
        )
        self.assert_refused("absolute")

    # These two point at real folders, so they run without --write: if the
    # guard ever broke, a write would land in the repo or beside it.
    def test_target_inside_the_source_repo_is_refused(self) -> None:
        inside = REPO_ROOT / "skills"
        self.write_config(
            "targets:\n"
            f"  - name: loop\n    layout: flat-skills\n    path: {inside.as_posix()}\n"
        )
        self.assert_refused("source repo", write=False)

    def test_target_containing_the_source_repo_is_refused(self) -> None:
        self.write_config(
            "targets:\n"
            f"  - name: wide\n    layout: stack\n    path: {REPO_ROOT.parent.as_posix()}\n"
        )
        self.assert_refused("source repo", write=False)

    def test_unknown_layout_skill_and_target_are_refused(self) -> None:
        target = (self.home / "t").as_posix()
        self.write_config(
            f"targets:\n  - name: t\n    layout: everything\n    path: {target}\n"
        )
        self.assert_refused("layout")
        self.write_config(
            f"targets:\n  - name: t\n    layout: flat-skills\n    path: {target}\n"
            "skills: [no-such-skill]\n"
        )
        self.assert_refused("no-such-skill")
        self.write_config(
            f"targets:\n  - name: t\n    layout: flat-skills\n    path: {target}\n"
        )
        self.assert_refused("nope", "--target", "nope")

    def test_overlapping_targets_are_refused(self) -> None:
        # A stack target manages its whole folder, so --delete there would
        # remove a target nested inside it.
        outer, inner = self.home / "goated", self.home / "goated" / "skills"
        self.write_config(
            "targets:\n"
            f"  - name: outer\n    layout: stack\n    path: {outer.as_posix()}\n"
            f"  - name: inner\n    layout: flat-skills\n    path: {inner.as_posix()}\n"
            "skills: [tdd]\n"
        )
        self.assert_refused("overlap", "--delete")

    def test_file_where_a_skill_folder_belongs_is_refused(self) -> None:
        target = self.flat_target()
        target.mkdir()
        (target / "tdd").write_bytes(b"a file, not a folder\n")
        self.assert_refused("in the way")

    def test_missing_config_is_refused(self) -> None:
        code, _, err = self.run_sync()
        self.assertEqual(2, code)
        self.assertIn("sync.yaml", err)

    def test_symlink_inside_a_target_is_refused(self) -> None:
        target = self.flat_target()
        outside = self.home / "elsewhere"
        outside.mkdir()
        target.mkdir()
        try:
            os.symlink(outside, target / "tdd", target_is_directory=True)
        except OSError:
            self.skipTest("this account cannot create symlinks")
        # Runs before the temporary folder's own cleanup.
        self.addCleanup(remove_directory_link, target / "tdd")

        code, _, err = self.run_sync("--write")

        self.assertEqual(2, code)
        self.assertIn("link", err)
        self.assertEqual([], os.listdir(outside))

    def test_policy_file_path_that_is_a_symlink_is_written_through(self) -> None:
        # The configured path is the user's choice, so it may be a link.
        real = self.home / "real" / "goated-stack.md"
        real.parent.mkdir()
        real.write_bytes(b"an older policy\n")
        policy = self.home / "rules" / "goated-stack.md"
        policy.parent.mkdir()
        try:
            os.symlink(real, policy)
        except OSError:
            self.skipTest("this account cannot create symlinks")
        # Windows temp cleanup cannot remove a folder holding a file link.
        self.addCleanup(policy.unlink)
        self.write_config(
            "targets:\n"
            f"  - name: policy\n    layout: policy-file\n    path: {policy.as_posix()}\n"
        )

        code, out, err = self.run_sync("--write")

        self.assertEqual((0, ""), (code, err))
        self.assertIn("update goated-stack.md", out)
        self.assertTrue(policy.is_symlink())
        self.assertEqual(
            (REPO_ROOT / "stack" / "AGENTS.md").read_bytes(), real.read_bytes()
        )

    @unittest.skipUnless(os.name == "nt", "junctions exist only on Windows")
    def test_junction_inside_a_target_is_refused(self) -> None:
        target = self.flat_target()
        outside = self.home / "elsewhere"
        outside.mkdir()
        target.mkdir()
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(target / "tdd"), str(outside)],
            check=True,
            capture_output=True,
        )
        # Runs before the temporary folder's own cleanup.
        self.addCleanup(remove_directory_link, target / "tdd")

        code, _, err = self.run_sync("--write")

        self.assertEqual(2, code)
        self.assertIn("link", err)
        self.assertEqual([], os.listdir(outside))


if __name__ == "__main__":
    unittest.main()
