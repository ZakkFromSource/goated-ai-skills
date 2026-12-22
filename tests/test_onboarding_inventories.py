"""What golden cases cannot hold for the two onboarding inventories: linked
folders (Ticket 156), and manifests built to break either script (Tickets 163
and 164), which are too large to keep as fixtures.

`detect_commands.py` (project-standards-calibration) and
`inventory_sources.py` (context-matrix-map) promise to follow no links, so
a folder linked in from outside the repo never shows up in the inventory.
A golden case cannot hold a link, so this test builds one: a Windows
junction on Windows, else a symlink, skipped when the platform refuses to
make it.

Both also promise an `unreadable` entry, not a crash, for a manifest they
cannot parse. The tests here generate the manifests that break a parser in
ways a syntax error does not.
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


if __name__ == "__main__":
    unittest.main()
