"""Security tests for code-migrations' script (Ticket 155).

The golden cases under `stack/fixtures/scripts/code-migrations/` prove what
the script prints and writes. This file proves what it must never run: a
tool planted in the project it is pointed at. The script runs in a target
project's root, which may be a freshly cloned, untrusted repository, so
finding its syntax-tree tool must not search that folder, as Windows does by
default and a `.` or empty PATH entry does on any platform.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "skills" / "engineering" / "code-migrations" / "scripts" / "migrate.py"


class PlantedToolTests(unittest.TestCase):
    def test_a_tool_planted_in_the_project_root_never_runs(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            project = Path(temporary_directory)
            marker = project / "planted-tool-ran.txt"
            (project / "app.py").write_text("self.assertEquals(1, 1)\n", encoding="utf-8")
            if sys.platform == "win32":
                planted = project / "ast-grep.bat"
                planted.write_text(f'@echo ran> "{marker}"\r\n', encoding="utf-8")
            else:
                planted = project / "ast-grep"
                planted.write_text(f"#!/bin/sh\necho ran > '{marker}'\n", encoding="utf-8")
                planted.chmod(0o755)
            # A relative entry first, as a careless PATH may have; Windows
            # also searches the current folder without one.
            env = dict(os.environ, PATH=os.pathsep.join([".", os.environ.get("PATH", "")]))

            run = subprocess.run(
                [sys.executable, str(SCRIPT), "count", "--recipe", "python-assert-equals", "."],
                cwd=project, env=env, capture_output=True, check=False,
            )

            self.assertFalse(marker.exists(), "the script ran a tool planted in the project root")
            self.assertIn(run.returncode, (0, 2), run.stderr.decode("utf-8", "replace"))

    def test_a_tool_in_a_project_folder_on_path_never_runs(self) -> None:
        # An activated in-project venv, node_modules/.bin, or a direnv
        # `PATH_add bin` puts a folder inside an untrusted clone on PATH.
        with tempfile.TemporaryDirectory() as temporary_directory:
            project = Path(temporary_directory)
            tools = project / ".tools"
            tools.mkdir()
            marker = project / "planted-tool-ran.txt"
            (project / "app.py").write_text("self.assertEquals(1, 1)\n", encoding="utf-8")
            if sys.platform == "win32":
                (tools / "ast-grep.bat").write_text(f'@echo ran> "{marker}"\r\n', encoding="utf-8")
            else:
                planted = tools / "ast-grep"
                planted.write_text(f"#!/bin/sh\necho ran > '{marker}'\n", encoding="utf-8")
                planted.chmod(0o755)
            env = dict(os.environ, PATH=os.pathsep.join([str(tools), os.environ.get("PATH", "")]))

            run = subprocess.run(
                [sys.executable, str(SCRIPT), "count", "--recipe", "python-assert-equals", "."],
                cwd=project, env=env, capture_output=True, check=False,
            )

            self.assertFalse(marker.exists(), "the script ran a tool from a PATH folder inside the project")
            self.assertIn(run.returncode, (0, 2), run.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
