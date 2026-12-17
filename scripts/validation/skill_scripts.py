"""Check each skill's kind and script entries against its folder (spec R1).

The registry owns a skill's `kind` and the entry for each script under its
`scripts/` folder (ADR 0006). The schema owns an entry's shape. This module
owns what the schema cannot see: that the listed scripts and the files on
disk are one set, that the kind agrees with the list, that each script has
golden cases in the format `golden.py` reads, that a writing script has a
dry-run case, and that a `goated`-tier script imports only Python's
standard library and modules beside it.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

from .golden import CaseError, load_cases
from .shared import Finding, imported_modules, read_text, relative, support_files

REGISTRY_LABEL = "stack/goated-stack.yaml"


def validate_skill_scripts(repo: Path, skill_entries: list[dict]) -> list[Finding]:
    """Findings for each skill whose kind or scripts disagree with its folder
    and golden fixtures. Expects schema-valid entries; a skill whose
    `SKILL.md` is missing is skipped, because the registry check reports it."""

    errors: list[Finding] = []
    for skill in skill_entries:
        skill_path = repo / str(skill["path"])
        if not skill_path.exists():
            continue
        name, kind = skill["name"], skill["kind"]
        entries = skill.get("scripts", [])
        folder = relative(skill_path.parent, repo)

        if kind == "judgment" and entries:
            errors.append(Finding(REGISTRY_LABEL, f"{name} is a judgment skill but lists scripts"))
        elif kind != "judgment" and not entries:
            errors.append(Finding(REGISTRY_LABEL, f"{name} is a {kind} skill but lists no scripts"))

        listed: set[str] = set()
        for entry in entries:
            path = str(entry["path"])
            if path in listed:
                errors.append(Finding(REGISTRY_LABEL, f"duplicate script entry: {folder}/{path}"))
            listed.add(path)
            errors.extend(_check_script(repo, skill_path.parent, f"{folder}/{path}", entry))

        on_disk = {f"scripts/{file}" for file in support_files(skill_path.parent / "scripts")}
        for path in sorted(on_disk - listed):
            errors.append(
                Finding(REGISTRY_LABEL, f"script file is not listed in the registry: {folder}/{path}")
            )
    return errors


def _check_script(repo: Path, skill_dir: Path, label: str, entry: dict) -> list[Finding]:
    script = skill_dir / str(entry["path"])
    if not script.is_file():
        return [Finding(REGISTRY_LABEL, f"listed script does not exist: {label}")]

    errors: list[Finding] = []
    golden = str(entry["golden"])
    try:
        cases = load_cases(repo / golden)
    except CaseError as exc:
        errors.append(Finding(REGISTRY_LABEL, f"{label} has no golden fixture at {golden}: {exc}"))
    else:
        if entry["writes"] and not any(case.dry_run for case in cases):
            errors.append(
                Finding(
                    REGISTRY_LABEL,
                    f"{label} writes, but {golden} has no dry-run case showing "
                    "that its default run changes nothing",
                )
            )

    if entry["tier"] == "goated" and script.suffix == ".py":
        errors.extend(_non_stdlib_imports(script, repo))
    return errors


def _non_stdlib_imports(script: Path, repo: Path) -> list[Finding]:
    label = relative(script, repo)
    try:
        tree = ast.parse(read_text(script), filename=str(script))
    except SyntaxError as exc:
        return [Finding(label, f"script does not parse: {exc.msg}")]
    # A script may import a module beside it, which ships in the same folder.
    beside = {path.stem for path in script.parent.glob("*.py")} | {
        path.name for path in script.parent.iterdir() if (path / "__init__.py").is_file()
    }
    return [
        Finding(
            label,
            f"goated-tier scripts use only Python's standard library; {top!r} is not",
            line=line,
        )
        for top, line in imported_modules(tree)
        if top not in sys.stdlib_module_names and top not in beside
    ]
