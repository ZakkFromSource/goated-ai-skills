"""Linked folders and the two onboarding inventories (Ticket 156).

`detect_commands.py` (project-standards-calibration) and
`inventory_sources.py` (context-matrix-map) promise to follow no links, so
a folder linked in from outside the repo never shows up in the inventory.
A golden case cannot hold a link, so this test builds one: a Windows
junction on Windows, else a symlink, skipped when the platform refuses to
make it.

`inventory_sources.py` also promises an `unreadable` entry, not a crash, for
a manifest it cannot parse. The manifests that break a parser in ways a
syntax error does not are too large to keep as golden cases, so they are
generated here.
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


class HostileManifestTests(unittest.TestCase):
    NESTED = "[" * 100_000 + "]" * 100_000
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
