"""No toolchain script runs a tool planted in the project (Ticket 166).

A `toolchain`-tier script runs a tool it finds on PATH, and the project it
works on may be a freshly cloned, untrusted repository. Each skill installs
alone, so each script keeps its own copy of the lookup code; this file is
the one check every copy shares. It finds the scripts in
`stack/goated-stack.yaml`, and fails for one that has no `Exercise` here.

The planted programs do nothing but leave a marker file. Planted in a PATH
folder outside the project, every one must run: that shows the exercise
reaches the script's lookup, so a planted tool that stays silent inside the
project was refused, not merely never looked for.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import NamedTuple

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_SECONDS = 120


class Exercise(NamedTuple):
    """How to make one script look up and run its tools.

    `args` are its arguments, run from the project root; `tools` names every
    program it looks up; `files` maps each project file it needs to that
    file's content."""

    args: list[str]
    tools: set[str]
    files: dict[str, str]


# Keyed by `<skill>/<script path>`, both as the registry gives them.
EXERCISES = {
    "code-migrations/scripts/migrate.py": Exercise(
        args=["count", "--recipe", "python-assert-equals", "."],
        tools={"ast-grep"},
        files={"app.py": "self.assertEquals(1, 1)\n"},
    ),
    "code-security-review/scripts/run_scanners.py": Exercise(
        args=["."],
        tools={"gitleaks", "detect-secrets", "osv-scanner", "npm"},
        files={"package-lock.json": "{}\n"},  # without it npm is never looked up
    ),
}


def toolchain_scripts() -> dict[str, Path]:
    """Every toolchain script the registry lists, by its `EXERCISES` key."""

    registry = yaml.safe_load((REPO_ROOT / "stack" / "goated-stack.yaml").read_text(encoding="utf-8"))
    return {
        f"{skill['name']}/{entry['path']}": (REPO_ROOT / skill["path"]).parent / entry["path"]
        for skill in registry["skills"]
        for entry in skill.get("scripts", [])
        if entry["tier"] == "toolchain"
    }


def plant(folder: Path, tool: str, marker: Path) -> None:
    """Put a program named `tool` in `folder` that only writes `marker`."""

    if sys.platform == "win32":
        (folder / f"{tool}.bat").write_text(f'@echo ran> "{marker}"\n', encoding="utf-8")
    else:
        program = folder / tool
        program.write_text(f"#!/bin/sh\necho ran > '{marker}'\n", encoding="utf-8")
        program.chmod(0o755)


def planted_tools_run(script: Path, exercise: Exercise, planted_in: str, path: list[str]) -> set[str]:
    """Run the exercise with its tools planted in `planted_in`; return the
    names of the planted tools that ran.

    `planted_in` and the entries of `path` name folders beside or under
    `project`, the project root; the entries `.` and `` go on PATH as they
    are. PATH holds only `path`, so no real tool on this machine can run."""

    with tempfile.TemporaryDirectory() as temporary_directory:
        base = Path(temporary_directory)
        project, markers = base / "project", base / "markers"
        for folder in (project, markers, base / planted_in):
            folder.mkdir(parents=True, exist_ok=True)
        for name, content in exercise.files.items():
            (project / name).write_text(content, encoding="utf-8")
        for tool in exercise.tools:
            plant(base / planted_in, tool, markers / tool)
        entries = [entry if entry in ("", ".") else str(base / entry) for entry in path]
        # Agent shells may set this variable, which stops Windows searching
        # the current folder and so would hide a script that relies on it.
        env = {name: value for name, value in os.environ.items()
               if name.lower() != "nodefaultcurrentdirectoryinexepath"}
        env["PATH"] = os.pathsep.join(entries)

        run = subprocess.run(
            [sys.executable, str(script), *exercise.args],
            cwd=project, env=env,
            capture_output=True, timeout=TIMEOUT_SECONDS, check=False,
        )

        stderr = run.stderr.decode("utf-8", "replace")
        if "Traceback" in stderr:
            raise AssertionError(f"{script.name} crashed, so its lookup was not proved:\n{stderr}")
        return {marker.name for marker in markers.iterdir()}


class ToolchainPlantedToolTests(unittest.TestCase):
    def test_every_toolchain_script_has_an_exercise(self) -> None:
        self.assertEqual(
            set(EXERCISES), set(toolchain_scripts()),
            "EXERCISES must name exactly the registry's toolchain scripts; add an "
            "entry for a new script, so this file proves it runs no planted tool",
        )

    def test_every_tool_on_path_outside_the_project_runs(self) -> None:
        for label, script in toolchain_scripts().items():
            with self.subTest(script=label):
                exercise = EXERCISES[label]
                ran = planted_tools_run(script, exercise, "tools", ["tools"])
                self.assertEqual(ran, exercise.tools, "the exercise does not reach every tool, so it proves nothing")

    def test_a_tool_in_a_project_folder_on_path_never_runs(self) -> None:
        # An activated in-project venv, node_modules/.bin, or a direnv
        # `PATH_add bin` puts a folder inside an untrusted clone on PATH.
        for label, script in toolchain_scripts().items():
            with self.subTest(script=label):
                ran = planted_tools_run(script, EXERCISES[label], "project/.tools/bin", ["project/.tools/bin"])
                self.assertEqual(ran, set(), "the script ran a tool from a PATH folder inside the project")

    def test_a_tool_in_the_project_root_never_runs(self) -> None:
        # `.` and an empty entry both mean the current folder. Windows also
        # searches it before any other entry, so PATH holds an absolute one.
        for label, script in toolchain_scripts().items():
            with self.subTest(script=label):
                ran = planted_tools_run(script, EXERCISES[label], "project", [".", "", "elsewhere"])
                self.assertEqual(ran, set(), "the script ran a tool planted in the project root")


if __name__ == "__main__":
    unittest.main()
