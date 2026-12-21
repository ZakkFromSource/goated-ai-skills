"""Linked folders and the two onboarding inventories (Ticket 156).

`detect_commands.py` (project-standards-calibration) and
`inventory_sources.py` (context-matrix-map) promise to follow no links, so
a folder linked in from outside the repo never shows up in the inventory.
A golden case cannot hold a link, so this test builds one: a Windows
junction on Windows, else a symlink, skipped when the platform refuses to
make it.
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


if __name__ == "__main__":
    unittest.main()
