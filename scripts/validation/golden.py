"""Golden cases for the scripts skills ship (deterministic-skills spec, R2).

Each script the registry lists names a golden folder outside every skill
folder, `stack/fixtures/scripts/<skill>/<script>/`. Each subfolder of it is
one case:

- `case.yaml`: `args`, the script's arguments as a list of strings; `exit`,
  its expected exit code (default 0); and `dry_run: true` on a case showing
  that a writing script's default run changes nothing.
- `input/` (optional): the files the script runs among. The script runs
  with a copy of this folder as its working directory, so a case passes
  relative paths such as `.`. Git keeps no empty folder, so a folder the
  case needs holds a placeholder file, or a fresh clone runs without it.
- `expected.txt`: the script's standard output, byte for byte, so a script
  that writes CRLF line endings or an absolute path fails on every platform.
- `expected-tree/` (optional): the working directory after a writing run.
  Without it, and always for a read-only script or a dry-run case, the run
  must leave `input/` unchanged.

Scripts run under the interpreter running this module; a script in another
language fails until the harness is taught to run it.

This module owns that format: the validator checks a folder's shape with
`load_cases`, the unit tests run every case with `run_golden`, and
`scripts/update_golden.py` rewrites expected outputs with `run_golden(...,
update=True)`, the only way they change.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

import yaml

REGISTRY_PATH = Path("stack") / "goated-stack.yaml"
CASE_FILE = "case.yaml"
INPUT_DIR = "input"
EXPECTED_OUTPUT = "expected.txt"
EXPECTED_TREE = "expected-tree"
# Long enough for a codemod over a fixture; a hung script fails, not the run.
TIMEOUT_SECONDS = 120


class CaseError(ValueError):
    """A golden folder or case is not in the format this module reads."""


class GoldenCase(NamedTuple):
    """One case of a golden folder, as `load_cases` reads it."""

    name: str
    folder: Path
    args: list[str]
    exit_code: int
    dry_run: bool


class CaseResult(NamedTuple):
    """One case run against its script. `case` names it as
    `<skill>/<script path>:<case>`; `problems` is empty when the run matched;
    `skipped` says why a case did not run, else None."""

    case: str
    problems: list[str]
    skipped: str | None = None


def load_cases(golden: Path) -> list[GoldenCase]:
    """The cases under the golden folder `golden`, sorted by name. Raises
    `CaseError` naming the first problem: a missing or empty folder, or a
    case whose files are not in the module's format."""

    if not golden.is_dir():
        raise CaseError("the folder does not exist")
    cases = [_load_case(folder) for folder in sorted(golden.iterdir()) if folder.is_dir()]
    if not cases:
        raise CaseError("the folder holds no case")
    return cases


def run_golden(repo: Path, only: set[str] | None = None, update: bool = False) -> list[CaseResult]:
    """Run the golden cases of every script the registry in `repo` lists, or
    of those whose skill name, or `<skill>/<script path>`, is in `only`.

    With `update`, each case's expected output and tree are rewritten from
    the run instead of compared, and a case with no problems is reported.
    A registry entry or golden folder that cannot be read gives one result
    with that problem; the validator reports it in full."""

    results: list[CaseResult] = []
    for skill, script, entry in _registered_scripts(repo):
        label = f"{skill}/{entry['path']}"
        if only is not None and skill not in only and label not in only:
            continue
        try:
            cases = load_cases(repo / str(entry["golden"]))
        except CaseError as exc:
            results.append(CaseResult(label, [f"golden cases {entry['golden']}: {exc}"]))
            continue
        if script.suffix != ".py":
            # Only Python scripts run today; a recipe in another form needs
            # this harness taught how to run it, not a silent pass.
            results.append(CaseResult(label, ["the golden harness runs only Python scripts"]))
            continue
        tool = entry.get("tool")
        if tool is not None and shutil.which(str(tool)) is None:
            why = f"its tool {tool!r} is not on PATH"
            for case in cases:
                if entry.get("ci", True):
                    results.append(CaseResult(f"{label}:{case.name}", [f"cannot run: {why}"]))
                else:
                    results.append(CaseResult(f"{label}:{case.name}", [], skipped=why))
            continue
        for case in cases:
            may_write = bool(entry.get("writes")) and not case.dry_run
            results.append(CaseResult(f"{label}:{case.name}", _run_case(script, case, may_write, update)))
    return results


def _registered_scripts(repo: Path):
    """Yield (skill name, script file, registry entry) for each listed script."""

    try:
        registry = yaml.safe_load((repo / REGISTRY_PATH).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return
    skills = registry.get("skills") if isinstance(registry, dict) else None
    for skill in skills if isinstance(skills, list) else []:
        if not isinstance(skill, dict) or not isinstance(skill.get("path"), str):
            continue
        for entry in skill.get("scripts") or []:
            if isinstance(entry, dict) and "path" in entry and "golden" in entry:
                folder = (repo / skill["path"]).parent
                yield str(skill.get("name")), folder / str(entry["path"]), entry


def _load_case(folder: Path) -> GoldenCase:
    case_file = folder / CASE_FILE
    if not case_file.is_file():
        raise CaseError(f"case {folder.name} has no {CASE_FILE}")
    try:
        data = yaml.safe_load(case_file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise CaseError(f"case {folder.name}'s {CASE_FILE} does not parse: {exc}") from exc
    if not isinstance(data, dict) or set(data) - {"args", "exit", "dry_run"}:
        raise CaseError(f"case {folder.name}'s {CASE_FILE} may hold only args, exit and dry_run")
    args = data.get("args", [])
    exit_code = data.get("exit", 0)
    dry_run = data.get("dry_run", False)
    if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
        raise CaseError(f"case {folder.name}'s args must be a list of strings")
    if type(exit_code) is not int or type(dry_run) is not bool:
        raise CaseError(f"case {folder.name}'s exit must be a whole number and dry_run true or false")
    if not (folder / EXPECTED_OUTPUT).is_file():
        raise CaseError(f"case {folder.name} has no {EXPECTED_OUTPUT}")
    if dry_run and (folder / EXPECTED_TREE).exists():
        raise CaseError(f"dry-run case {folder.name} must not change files, so has no {EXPECTED_TREE}/")
    return GoldenCase(folder.name, folder, args, exit_code, dry_run)


def _run_case(script: Path, case: GoldenCase, may_write: bool, update: bool) -> list[str]:
    """Run one case; `may_write` is false for a read-only script's case and a
    dry-run case, whose run must leave its input unchanged."""

    with tempfile.TemporaryDirectory() as temporary_directory:
        work = Path(temporary_directory) / "work"
        if (case.folder / INPUT_DIR).is_dir():
            shutil.copytree(case.folder / INPUT_DIR, work)
        else:
            work.mkdir()
        try:
            run = subprocess.run(
                [sys.executable, str(script), *case.args],
                cwd=work, capture_output=True, timeout=TIMEOUT_SECONDS, check=False,
            )
        except subprocess.TimeoutExpired:
            return [f"the script ran longer than {TIMEOUT_SECONDS} seconds"]
        tree = _snapshot(work)
        if update:
            return _update(case, run.stdout, tree, may_write)
        return _compare(case, run, tree, may_write)


def _compare(case: GoldenCase, run: subprocess.CompletedProcess, tree: dict[str, bytes],
             may_write: bool) -> list[str]:
    problems = []
    if not may_write and (case.folder / EXPECTED_TREE).exists():
        problems.append(f"a run that must change nothing has an {EXPECTED_TREE}/; remove it")
    if run.returncode != case.exit_code:
        stderr = run.stderr.decode("utf-8", "replace").strip().splitlines()
        detail = f": {stderr[-1]}" if stderr else ""
        problems.append(f"exit code {run.returncode}, expected {case.exit_code}{detail}")
    expected = (case.folder / EXPECTED_OUTPUT).read_bytes()
    if run.stdout != expected:
        problems.append(_output_difference(run.stdout, expected))
    expects_changes = may_write and (case.folder / EXPECTED_TREE).is_dir()
    tree_folder = case.folder / (EXPECTED_TREE if expects_changes else INPUT_DIR)
    want = _snapshot(tree_folder) if tree_folder.is_dir() else {}
    changed = sorted(path for path in set(tree) | set(want) if tree.get(path) != want.get(path))
    if changed:
        against = f"{EXPECTED_TREE}/" if tree_folder.name == EXPECTED_TREE else "its input, unchanged"
        problems.append(f"files differ from {against}: {', '.join(changed)}")
    return problems


def _output_difference(actual: bytes, expected: bytes) -> str:
    if b"\r\n" in actual:
        return f"the output has CRLF line endings; {EXPECTED_OUTPUT} and every platform expect LF"
    got, want = actual.decode("utf-8", "replace").split("\n"), expected.decode("utf-8", "replace").split("\n")
    line = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
    shown = got[line] if line < len(got) else "<end of output>"
    wanted = want[line] if line < len(want) else "<end of output>"
    return f"the output differs from {EXPECTED_OUTPUT} at line {line + 1}: {shown!r}, expected {wanted!r}"


def _update(case: GoldenCase, stdout: bytes, tree: dict[str, bytes], may_write: bool) -> list[str]:
    original = _snapshot(case.folder / INPUT_DIR) if (case.folder / INPUT_DIR).is_dir() else {}
    if tree != original and not may_write:
        return ["the run changed files it must leave unchanged; fix the script, not the case"]
    (case.folder / EXPECTED_OUTPUT).write_bytes(stdout)
    expected_tree = case.folder / EXPECTED_TREE
    if expected_tree.is_dir():
        shutil.rmtree(expected_tree)
    if tree != original:
        for path, content in tree.items():
            target = expected_tree / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    return []


def _snapshot(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }
