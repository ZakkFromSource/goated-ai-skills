"""What golden cases cannot hold for the read-only inventories: linked folders
(Ticket 156), manifests built to break a script (Tickets 163 and 164), which
are too large to keep as fixtures, and Git's own working copies (Ticket 176).

`detect_commands.py` (project-standards-calibration) and
`inventory_sources.py` (context-matrix-map) promise to follow no links, so
a folder linked in from outside the repo never shows up in the inventory.
A golden case cannot hold a link, so this test builds one: a Windows
junction on Windows, else a symlink, skipped when the platform refuses to
make it.

Both also promise an `unreadable` entry, not a crash, for a manifest they
cannot parse. The tests here generate the manifests that break a parser in
ways a syntax error does not.

Those two and `inventory_docs.py` (documentation-cleanup) leave out agents'
folders and second working copies of the project, but not submodules. Git
tracks no `.git` file, so the tests here have Git make both.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = {
    "detect_commands": REPO_ROOT / "skills" / "agent-workflows"
    / "project-standards-calibration" / "scripts" / "detect_commands.py",
    "inventory_sources": REPO_ROOT / "skills" / "agent-workflows"
    / "context-matrix-map" / "scripts" / "inventory_sources.py",
}
INVENTORY_DOCS = (
    REPO_ROOT / "skills" / "engineering" / "documentation-cleanup" / "scripts" / "inventory_docs.py"
)
# Folders the common agents keep in a project. Each script holds its own copy
# of this list, so this one also catches a copy that was not updated.
AGENT_FOLDERS = (
    ".agents", ".amazonq", ".claude", ".cline", ".clinerules", ".codex", ".continue", ".cursor",
    ".devin", ".gemini", ".grok", ".junie", ".kiro", ".opencode", ".roo", ".windsurf",
)
PACKAGE = {"main": "index.js", "scripts": {"outside": "echo outside"}}
# Python 3.14 limits JSON nesting by the stack it has, not by a count, so a
# large stack reads 100,000 levels. This many need far more than any default.
TOO_MANY_LEVELS = 1_000_000


def link_folder(link: Path, target: Path) -> None:
    """Make `link` point at `target`: a junction on Windows, else a symlink.
    Skips the calling test when the platform refuses to make it."""

    try:
        if os.name == "nt":
            import _winapi

            _winapi.CreateJunction(str(target), str(link))
        else:
            link.symlink_to(target, target_is_directory=True)
    except OSError as error:
        raise unittest.SkipTest(f"this platform will not make a folder link here: {error}")


class LinkedFolderTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.outside = root / "outside"
        self.outside.mkdir()
        (self.outside / "package.json").write_text(json.dumps(PACKAGE), encoding="utf-8")
        (self.outside / "index.js").write_text("// outside\n", encoding="utf-8")
        self.repo = root / "repo"
        self.repo.mkdir()
        (self.repo / "package.json").write_text(
            json.dumps({"scripts": {"inside": "echo inside"}}), encoding="utf-8"
        )
        self.link = self.repo / "linked"
        self.addCleanup(self._tmp.cleanup)
        link_folder(self.link, self.outside)
        # Remove the link itself before the folder, so cleanup never walks into its target.
        self.addCleanup(os.unlink if os.name != "nt" else os.rmdir, self.link)

    def run_script(self, name: str) -> str:
        result = subprocess.run(
            [sys.executable, str(SCRIPTS[name]), "--repo", str(self.repo), "--json"],
            capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_neither_inventory_lists_files_behind_a_linked_folder(self) -> None:
        for name in SCRIPTS:
            with self.subTest(script=name):
                output = self.run_script(name)
                # The repo's own manifest is listed, so an empty inventory cannot pass.
                self.assertIn('"package.json', output)
                self.assertNotIn("linked/", output)
                self.assertNotIn("index.js", output)


class HostileDetectorManifestTests(unittest.TestCase):
    """One bad manifest must not cost the rest of the inventory."""

    # Far past what a linear read needs, far short of what a quadratic one does.
    TIMEOUT_SECONDS = 20

    def detect_beside(self, name: str, text: str) -> str:
        """The detector's table for a repo holding `text` as `bad/<name>` and
        a sound manifest, checked to have run cleanly and listed the latter."""

        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            (repo / "bad").mkdir()
            (repo / "bad" / name).write_text(text, encoding="utf-8")
            (repo / "package.json").write_text(
                json.dumps({"scripts": {"sound": "echo sound"}}), encoding="utf-8"
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPTS["detect_commands"]), "--repo", str(repo)],
                capture_output=True, text=True, encoding="utf-8", check=False,
                timeout=self.TIMEOUT_SECONDS,
            )
        self.assertEqual(result.returncode, 0, result.stderr[-500:])
        self.assertIn("| npm run sound | package script | echo sound | package.json:1 |", result.stdout)
        return result.stdout

    def test_a_manifest_nested_too_deeply_is_unreadable(self) -> None:
        for name, start in (("package.json", '{"scripts":'), ("pyproject.toml", "a = ")):
            with self.subTest(manifest=name):
                output = self.detect_beside(name, start + "[" * TOO_MANY_LEVELS)
                self.assertIn(f"| - | unreadable | nested too deeply | bad/{name}:1 |", output)

    def test_a_number_too_long_to_convert_does_not_end_the_run(self) -> None:
        digits = "1" * 5_000
        output = self.detect_beside("package.json", f'{{"build": {digits}, "scripts": {{"a": "x"}}}}')
        self.assertIn("| npm run a | package script | x | bad/package.json:1 |", output)
        output = self.detect_beside("pyproject.toml", f"a = {digits}\n")
        self.assertRegex(output, r"\| - \| unreadable \| .+ \| bad/pyproject\.toml:1 \|")

    def test_a_character_utf8_cannot_hold_is_escaped(self) -> None:
        output = self.detect_beside("package.json", '{"scripts": {"odd": "echo \\ud800"}}')
        self.assertIn("| npm run odd | package script | echo \\ud800 | bad/package.json:1 |", output)

    def test_unclosed_comments_and_strings_are_read_in_linear_time(self) -> None:
        for opening in ("/* ", '\\"'):
            with self.subTest(opening=opening):
                output = self.detect_beside("deno.json", '{"tasks": {}} ' + opening * 200_000)
                self.assertIn("| - | unreadable | Extra data", output)

    def test_a_long_yaml_line_is_read_in_linear_time(self) -> None:
        for line in ("a" + " " * 200_000 + "b", "a: b" + " " * 200_000 + "c"):
            with self.subTest(line=line[:4]):
                output = self.detect_beside("Taskfile.yml", f"tasks:\n  {line}\n  ok: echo ok\n")
                self.assertIn("| task ok | taskfile task | echo ok | bad/Taskfile.yml:3 |", output)


class HostileInventoryManifestTests(unittest.TestCase):
    NESTED = "[" * TOO_MANY_LEVELS + "]" * TOO_MANY_LEVELS
    # Past the digit limit Python sets on turning text into an integer.
    LONG_INTEGER = "9" * 5_000

    def test_a_manifest_the_parser_gives_up_on_is_listed_as_unreadable(self) -> None:
        for manifest, template in (
            ("Cargo.toml", "a = {}\n"),
            ("pyproject.toml", "a = {}\n"),
            ("package.json", '{{"a": {}}}\n'),
        ):
            for problem, value in (("nested", self.NESTED), ("long integer", self.LONG_INTEGER)):
                with self.subTest(manifest=manifest, problem=problem), tempfile.TemporaryDirectory() as tmp:
                    repo = Path(tmp)
                    (repo / manifest).write_text(template.format(value), encoding="utf-8")
                    (repo / "src").mkdir()
                    (repo / "src" / "main.py").write_text("\n", encoding="utf-8")
                    result = subprocess.run(
                        [sys.executable, str(SCRIPTS["inventory_sources"]), "--repo", tmp, "--json"],
                        capture_output=True, text=True, encoding="utf-8", check=False,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr[-300:])
                    self.assertEqual(
                        [(row["kind"], row["path"], row["evidence"]) for row in json.loads(result.stdout)],
                        [
                            ("source root", "src", "1 code file"),
                            ("entry point", manifest, f"{manifest}: unreadable, entry fields not read"),
                            ("entry point", "src/main.py", "file name"),
                            ("config", manifest, "manifest"),
                        ],
                    )


class SecondCopyTests(unittest.TestCase):
    """What belongs to an agent, or to another working copy of the project,
    stays out of all three inventories; a submodule stays in."""

    ONLY_THE_PROJECT = {
        "detect_commands": {"Makefile"},
        "inventory_sources": {".", "Makefile", "README.md", "main.py"},
        "inventory_docs": {"README.md"},
    }

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def git(self, folder: Path, *args: str) -> None:
        settings = (
            "user.name=Test", "user.email=test@example.com", "commit.gpgsign=false",
            "core.hooksPath=", "protocol.file.allow=always",
        )
        options = [part for setting in settings for part in ("-c", setting)]
        result = subprocess.run(
            ["git", *options, *args], cwd=folder, capture_output=True, text=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def add_project_files(self, folder: Path) -> None:
        """Source, a command and a doc, so every inventory has a row to show."""

        folder.mkdir(parents=True, exist_ok=True)
        (folder / "main.py").write_text("\n", encoding="utf-8")
        (folder / "Makefile").write_text("test:\n\tpytest\n", encoding="utf-8")
        (folder / "README.md").write_text("# Demo\n", encoding="utf-8")

    def make_repo(self, name: str) -> Path:
        repo = self.root / name
        self.add_project_files(repo)
        self.git(repo, "init", "--quiet")
        self.git(repo, "add", ".")
        self.git(repo, "commit", "--quiet", "-m", "Add demo")
        return repo

    def run_inventories(self, repo: Path, *flags: str) -> dict[str, str]:
        """Script name -> what its inventory of `repo` prints."""

        printed = {}
        for script in (*SCRIPTS.values(), INVENTORY_DOCS):
            result = subprocess.run(
                [sys.executable, str(script), "--repo", str(repo), *flags],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            printed[script.stem] = result.stdout
        return printed

    def listed_paths(self, repo: Path) -> dict[str, set[str]]:
        """Script name -> every path its inventory of `repo` names, without
        line numbers or the count of worktrees left out."""

        return {
            name: {
                row["path"] if "path" in row else row["source"].rpartition(":")[0]
                for row in json.loads(output) if "linked_worktrees_left_out" not in row
            }
            for name, output in self.run_inventories(repo, "--json").items()
        }

    def assert_left_out_note(self, repo: Path, line: str | None, count: int) -> None:
        """Each script ends its table with `line` and its JSON list with
        `count`, or says nothing about worktrees when `line` is None."""

        for name, output in self.run_inventories(repo).items():
            with self.subTest(script=name, format="table"):
                if line is None:
                    self.assertNotIn("worktree", output)
                else:
                    # The blank line keeps the note out of the table.
                    self.assertTrue(output.endswith(f"|\n\n{line}\n"), output)
        for name, output in self.run_inventories(repo, "--json").items():
            with self.subTest(script=name, format="json"):
                notes = [row for row in json.loads(output) if "linked_worktrees_left_out" in row]
                self.assertEqual(notes, [{"linked_worktrees_left_out": count}] if line else [])

    def assert_folder_counts(self, repo: Path, folder: str) -> None:
        listed = self.listed_paths(repo)
        self.assertIn(f"{folder}/Makefile", listed["detect_commands"])
        self.assertIn(f"{folder}/Makefile", listed["inventory_sources"])
        self.assertIn(f"{folder}/README.md", listed["inventory_docs"])

    def test_no_agent_folder_counts_as_the_project(self) -> None:
        repo = self.root / "repo"
        self.add_project_files(repo)
        for folder in AGENT_FOLDERS:
            # `.clinerules` holds rules alone, so any `.md` file there is one.
            self.add_project_files(repo / folder / "tool")
            if folder == ".clinerules":
                (repo / folder / "tool" / "README.md").unlink()
        self.assertEqual(self.listed_paths(repo), self.ONLY_THE_PROJECT)

    def test_a_linked_working_copy_outside_an_agent_folder_is_left_out(self) -> None:
        repo = self.make_repo("repo")
        self.git(repo, "worktree", "add", "--quiet", "copies/feature")
        self.assertEqual(self.listed_paths(repo), self.ONLY_THE_PROJECT)

    def test_a_working_copy_is_read_when_it_is_the_project_asked_about(self) -> None:
        repo = self.make_repo("repo")
        self.git(repo, "worktree", "add", "--quiet", ".claude/worktrees/feature")
        copy = repo / ".claude" / "worktrees" / "feature"
        self.assertEqual(self.listed_paths(copy), self.ONLY_THE_PROJECT)

    def test_a_submodule_counts_even_in_a_folder_named_worktrees(self) -> None:
        library = self.make_repo("library")
        repo = self.make_repo("repo")
        for path in ("libs/shared", "worktrees/shared"):
            self.git(repo, "submodule", "--quiet", "add", library.as_uri(), path)
        self.git(repo, "commit", "--quiet", "-m", "Add submodules")
        # A submodule's Git folder sits elsewhere when its project is a worktree.
        copy = self.root / "copy"
        self.git(repo, "worktree", "add", "--quiet", str(copy))
        self.git(copy, "submodule", "--quiet", "update", "--init")
        for project in (repo, copy):
            for path in ("libs/shared", "worktrees/shared"):
                with self.subTest(project=project.name, submodule=path):
                    self.assert_folder_counts(project, path)

    def test_a_submodule_counts_when_the_git_folder_is_not_named_dot_git(self) -> None:
        library = self.make_repo("library")
        seed = self.make_repo("seed")
        self.git(self.root, "clone", "--quiet", "--bare", str(seed), "proj.git")
        self.git(self.root / "proj.git", "worktree", "add", "--quiet", str(self.root / "bare-copy"))
        self.git(self.root, "clone", "--quiet", "--separate-git-dir", "store", str(seed), "separate")
        for name in ("bare-copy", "separate"):
            project = self.root / name
            self.git(project, "submodule", "--quiet", "add", library.as_uri(), "worktrees/shared")
            with self.subTest(project=name):
                self.assert_folder_counts(project, "worktrees/shared")

    def test_a_worktree_is_left_out_whatever_folders_hold_the_project(self) -> None:
        repo = self.make_repo("worktrees/a/modules/repo")
        self.git(repo, "worktree", "add", "--quiet", "copies/feature")
        self.assertEqual(self.listed_paths(repo), self.ONLY_THE_PROJECT)

    def test_the_output_counts_the_worktrees_left_out(self) -> None:
        repo = self.make_repo("repo")
        self.git(repo, "worktree", "add", "--quiet", ".claude/worktrees/agent")
        self.assert_left_out_note(repo, None, 0)
        self.git(repo, "worktree", "add", "--quiet", "copies/one")
        self.assert_left_out_note(
            repo, "Left out 1 linked worktree. To read one, name it as the repo.", 1
        )
        self.git(repo, "worktree", "add", "--quiet", "copies/two")
        self.assert_left_out_note(
            repo, "Left out 2 linked worktrees. To read one, name it as the repo.", 2
        )

    def test_a_folder_of_worktrees_alone_says_why_it_is_empty(self) -> None:
        seed = self.make_repo("seed")
        holder = self.root / "holder"
        holder.mkdir()
        self.git(self.root, "clone", "--quiet", "--bare", str(seed), str(holder / ".git"))
        self.git(holder / ".git", "worktree", "add", "--quiet", str(holder / "main"))
        self.assertEqual(set().union(*self.listed_paths(holder).values()), set())
        self.assert_left_out_note(
            holder, "Left out 1 linked worktree. To read one, name it as the repo.", 1
        )

    def test_a_linked_git_file_is_not_followed(self) -> None:
        repo = self.root / "repo"
        self.add_project_files(repo / "part")
        outside = self.root / "outside"
        outside.write_text("gitdir: /elsewhere/.git/worktrees/part\n", encoding="utf-8")
        link = repo / "part" / ".git"
        try:
            link.symlink_to(outside)
        except OSError as error:
            self.skipTest(f"this platform will not make a file link here: {error}")
        # On Windows, Python 3.11 cannot clean up a link whose target went first.
        self.addCleanup(link.unlink)
        self.assert_folder_counts(repo, "part")

    def test_an_unreadable_git_file_does_not_end_the_run(self) -> None:
        repo = self.root / "repo"
        self.add_project_files(repo / "part")
        link = repo / "part" / ".git"
        link.write_text("gitdir: /elsewhere/.git/worktrees/part\n", encoding="utf-8")
        if os.name == "nt":
            import _winapi

            # Held open with no sharing, the file cannot be read by the scripts.
            handle = _winapi.CreateFile(
                str(link), _winapi.GENERIC_READ, 0, _winapi.NULL, _winapi.OPEN_EXISTING, 0, _winapi.NULL
            )
            self.addCleanup(_winapi.CloseHandle, handle)
        else:
            link.chmod(0)
            if os.access(link, os.R_OK):
                self.skipTest("this user, such as root, can read a file with no permissions")
        self.assert_folder_counts(repo, "part")


if __name__ == "__main__":
    unittest.main()
