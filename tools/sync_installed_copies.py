"""Sync installed copies of GOATED from this source repo to configured targets.

The opt-in installed-copy sync from ADR 0005. A run reads a user config that
names install targets, plans what each target needs, and prints the plan with
a diff of every changed file. By default it writes nothing. ``--write``
copies new and changed files to the configured targets and nowhere else.
Files a target holds that the source no longer has are listed and kept;
``--write --delete`` removes them, and only inside folders sync manages.

Every target is validated before anything is written, so a bad target stops
the whole run. See ``tools/README.md`` for the config format and the rules.
"""

from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil
import stat
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = "stack/goated-stack.yaml"
SHARED_POLICY_PATH = "stack/AGENTS.md"
CONFIG_ENV = "GOATED_SYNC_CONFIG"
DEFAULT_CONFIG = "~/.goated/sync.yaml"

# What each layout puts under its target path:
#   distribution  stack/ and skills/<category>/<skill>/, as package paths,
#                 with skills/README.md and each selected category's README.md
#   stack         the contents of stack/
#   flat-skills   one <skill>/ folder per selected skill
#   policy-file   stack/AGENTS.md, written to the target path itself
LAYOUTS = ("distribution", "stack", "flat-skills", "policy-file")

SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
# Build leftovers that are never copied, listed or deleted.
IGNORED_DIRS = frozenset({"__pycache__"})
IGNORED_SUFFIXES = frozenset({".pyc"})


class SyncError(Exception):
    """A config, source or target the tool refuses. Nothing has been written."""


@dataclass(frozen=True)
class Target:
    name: str
    layout: str
    path: Path


@dataclass
class TargetPlan:
    """What one target needs. Relative paths are POSIX, from ``root``."""

    target: Target
    root: Path
    sources: dict[str, Path] = field(default_factory=dict)
    adds: list[str] = field(default_factory=list)
    updates: list[str] = field(default_factory=list)
    extras: list[str] = field(default_factory=list)


def main(argv: list[str] | None = None) -> int:
    """Run sync from command-line arguments; return the exit code.

    0 when the plan was shown (and, with --write, applied); 2 when the config,
    the source or a target was refused, in which case nothing was written.
    """

    parser = argparse.ArgumentParser(
        description="Show, and with --write apply, the changes that bring "
        "configured GOATED install targets up to date with this repo."
    )
    parser.add_argument(
        "--config",
        help=f"sync config file (default: ${CONFIG_ENV}, else {DEFAULT_CONFIG})",
    )
    parser.add_argument(
        "--write", action="store_true", help="copy new and changed files"
    )
    parser.add_argument(
        "--delete",
        action="store_true",
        help="with --write, also delete installed files the source no longer has",
    )
    parser.add_argument(
        "--target",
        action="append",
        default=[],
        metavar="NAME",
        help="sync only this configured target; repeat for more",
    )
    args = parser.parse_args(argv)

    try:
        if args.delete and not args.write:
            raise SyncError("--delete only works together with --write")
        config_path = Path(
            os.path.expanduser(
                args.config or os.environ.get(CONFIG_ENV) or DEFAULT_CONFIG
            )
        )
        targets, skill_names = load_config(config_path)
        targets = select_targets(targets, args.target)
        skills = load_skill_folders(REPO_ROOT, skill_names)
        plans = [plan_target(REPO_ROOT, target, skills) for target in targets]
    except SyncError as error:
        print(f"sync refused: {error}", file=sys.stderr)
        return 2

    if not args.write:
        print("Dry run: nothing is written. Run again with --write to apply.")
    for plan in plans:
        report(plan, write=args.write, delete=args.delete)
        if args.write:
            apply(plan, delete=args.delete)
    return 0


def load_config(path: Path) -> tuple[list[Target], list[str] | None]:
    """Parse the user config into targets and the selected skill names.

    Returns ``None`` for the skills when the config selects every skill.
    """

    if not path.is_file():
        raise SyncError(f"config not found: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise SyncError(f"config {path} is not valid YAML: {error}") from error
    if not isinstance(data, dict):
        raise SyncError(f"config {path} must be a mapping")
    unknown = set(data) - {"targets", "skills"}
    if unknown:
        raise SyncError(f"config has unknown keys: {', '.join(sorted(unknown))}")

    raw_targets = data.get("targets")
    if not isinstance(raw_targets, list) or not raw_targets:
        raise SyncError("config needs a non-empty 'targets' list")
    targets = [parse_target(raw) for raw in raw_targets]
    names = [target.name for target in targets]
    if len(set(names)) != len(names):
        raise SyncError("target names must be unique")
    # A target that holds another could delete or overwrite the other's files.
    for index, first in enumerate(targets):
        for second in targets[index + 1 :]:
            if overlaps(first.path, second.path):
                raise SyncError(
                    f"targets {first.name!r} and {second.name!r} overlap"
                )

    skills = data.get("skills")
    if skills is not None and not (
        isinstance(skills, list) and all(isinstance(s, str) for s in skills)
    ):
        raise SyncError("'skills' must be a list of skill names")
    return targets, skills


def parse_target(raw: object) -> Target:
    if not isinstance(raw, dict) or set(raw) != {"name", "layout", "path"}:
        raise SyncError(
            f"each target needs exactly 'name', 'layout' and 'path': {raw!r}"
        )
    name, layout, raw_path = raw["name"], raw["layout"], raw["path"]
    if not isinstance(name, str) or not name:
        raise SyncError(f"target name must be a non-empty string: {name!r}")
    if layout not in LAYOUTS:
        raise SyncError(
            f"target {name!r} has unknown layout {layout!r}; "
            f"use one of: {', '.join(LAYOUTS)}"
        )
    if not isinstance(raw_path, str):
        raise SyncError(f"target {name!r} path must be a string")
    path = Path(os.path.expanduser(raw_path))
    if not path.is_absolute():
        raise SyncError(
            f"target {name!r} path must be absolute or start with ~: {raw_path}"
        )
    if overlaps(path, REPO_ROOT):
        raise SyncError(f"target {name!r} overlaps the source repo")
    return Target(name=name, layout=layout, path=path)


def select_targets(targets: list[Target], wanted: list[str]) -> list[Target]:
    if not wanted:
        return targets
    known = {target.name for target in targets}
    missing = [name for name in wanted if name not in known]
    if missing:
        raise SyncError(f"no configured target named: {', '.join(missing)}")
    return [target for target in targets if target.name in wanted]


def load_skill_folders(repo: Path, wanted: list[str] | None) -> dict[str, str]:
    """Map each selected skill name to its folder, repo-relative and POSIX."""

    registry = yaml.safe_load((repo / REGISTRY_PATH).read_text(encoding="utf-8"))
    folders: dict[str, str] = {}
    for entry in registry["skills"]:
        name, skill_md = entry["name"], entry["path"]
        folder = Path(skill_md).parent.as_posix()
        if not SKILL_NAME.match(name) or not is_inside(repo / "skills", repo / folder):
            raise SyncError(f"registry entry {name!r} has an unsafe name or path")
        folders[name] = folder
    if wanted is None:
        return folders
    unknown = [name for name in wanted if name not in folders]
    if unknown:
        raise SyncError(f"unknown skills in config: {', '.join(unknown)}")
    return {name: folders[name] for name in wanted}


def plan_target(repo: Path, target: Target, skills: dict[str, str]) -> TargetPlan:
    """Compare the source with one target, refusing links inside it."""

    if target.layout == "policy-file":
        plan = TargetPlan(target=target, root=target.path.parent)
        compare_file(plan, repo / SHARED_POLICY_PATH, target.path.name)
        return plan

    plan = TargetPlan(target=target, root=target.path)
    # Each mirror is a source folder and the folder under root it fills.
    mirrors: list[tuple[str, str]] = []
    if target.layout in ("distribution", "stack"):
        mirrors.append(("stack", "stack" if target.layout == "distribution" else ""))
    if target.layout in ("distribution", "flat-skills"):
        for name, folder in skills.items():
            mirrors.append((folder, folder if target.layout == "distribution" else name))

    for source_folder, dest_folder in mirrors:
        source_files = list_files(repo / source_folder, side="source")
        for relative in source_files:
            compare_file(
                plan, repo / source_folder / relative, join(dest_folder, relative)
            )
        dest_dir = plan.root / dest_folder
        check_target_path(plan, dest_dir)
        if dest_dir.is_dir():
            for relative in list_files(dest_dir, side="target"):
                if relative not in source_files:
                    plan.extras.append(join(dest_folder, relative))

    # Compared one by one, not mirrored: the folders these READMEs sit in may
    # hold the user's own files, which a mirror would list as extras.
    if target.layout == "distribution":
        for relative in catalog_readmes(repo, skills):
            compare_file(plan, repo / relative, relative)
    return plan


def catalog_readmes(repo: Path, skills: dict[str, str]) -> list[str]:
    """The skills README and one per category holding a selected skill.

    Paths are repo-relative and POSIX. A README that is missing from the
    source, or is a link there, is refused.
    """

    categories = {Path(folder).parent.as_posix() for folder in skills.values()}
    readmes = [f"{folder}/README.md" for folder in sorted({"skills", *categories})]
    for relative in readmes:
        if is_link(repo / relative):
            raise SyncError(
                f"source holds a link, which sync refuses: {repo / relative}"
            )
        if not (repo / relative).is_file():
            raise SyncError(f"source file not found: {repo / relative}")
    return readmes


def compare_file(plan: TargetPlan, source: Path, relative: str) -> None:
    dest = plan.root / relative
    check_target_path(plan, dest)
    plan.sources[relative] = source
    if not dest.exists():
        plan.adds.append(relative)
    elif not dest.is_file():
        raise SyncError(f"{dest} is in the way: it is not a file")
    elif dest.read_bytes() != source.read_bytes():
        plan.updates.append(relative)


def list_files(folder: Path, side: str) -> set[str]:
    """Every regular file under folder, relative and POSIX, minus build leftovers.

    A link anywhere under the folder is refused: copying one could read or
    write outside the place the user named.
    """

    found: set[str] = set()
    for current, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        for entry in [*dirs, *files]:
            if is_link(Path(current) / entry):
                raise SyncError(
                    f"{side} holds a link, which sync refuses: {Path(current) / entry}"
                )
        for name in files:
            if Path(name).suffix not in IGNORED_SUFFIXES:
                found.add((Path(current) / name).relative_to(folder).as_posix())
    return found


def check_target_path(plan: TargetPlan, path: Path) -> None:
    """Refuse a link at path or between the plan's root and path, or a file
    in the way.

    A symlink or junction there could send a write outside the target. The
    path the user configured is their choice and may itself be a link: a
    folder target's root, or a policy-file target's file.
    """

    current = plan.root
    parts = path.relative_to(plan.root).parts
    for depth, part in enumerate(parts, start=1):
        current = current / part
        if current != plan.target.path and is_link(current):
            raise SyncError(f"target holds a link, which sync refuses: {current}")
        if depth < len(parts) and current.exists() and not current.is_dir():
            raise SyncError(f"{current} is in the way: it is not a folder")


def is_link(path: Path) -> bool:
    """True for a symlink, or a Windows junction or other reparse point."""

    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return False
    reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    return stat.S_ISLNK(info.st_mode) or bool(reparse)


def report(plan: TargetPlan, write: bool, delete: bool) -> None:
    target = plan.target
    print(f"\n[{target.name}] {target.layout} -> {target.path}")
    if not (plan.adds or plan.updates or plan.extras):
        print("  up to date")
        return
    for relative in plan.adds:
        print(f"  add {relative}")
    for relative in plan.updates:
        print(f"  update {relative}")
        print_diff(plan.root / relative, plan.sources[relative], relative)
    for relative in plan.extras:
        if write and delete:
            print(f"  delete {relative}")
        else:
            print(f"  would delete {relative}")
    if plan.extras and not (write and delete):
        print("  (kept: run with --write --delete to remove these)")


def print_diff(installed: Path, source: Path, relative: str) -> None:
    try:
        old = installed.read_text(encoding="utf-8").splitlines(keepends=True)
        new = source.read_text(encoding="utf-8").splitlines(keepends=True)
    except UnicodeDecodeError:
        print("    (binary file differs)")
        return
    diff = difflib.unified_diff(
        old, new, fromfile=f"installed/{relative}", tofile=f"source/{relative}"
    )
    for line in diff:
        print("    " + line.rstrip("\r\n"))


def apply(plan: TargetPlan, delete: bool) -> None:
    for relative in [*plan.adds, *plan.updates]:
        dest = plan.root / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(plan.sources[relative], dest)
    if delete:
        for relative in plan.extras:
            (plan.root / relative).unlink()


def join(folder: str, relative: str) -> str:
    return f"{folder}/{relative}" if folder else relative


def is_inside(parent: Path, child: Path) -> bool:
    """True when child lies strictly under parent, after resolving links."""

    parent, child = parent.resolve(), child.resolve()
    return child != parent and parent in child.parents


def overlaps(first: Path, second: Path) -> bool:
    """True when the two paths are the same or one holds the other."""

    first, second = first.resolve(), second.resolve()
    return first == second or is_inside(first, second) or is_inside(second, first)


if __name__ == "__main__":
    # Piped output on Windows uses a narrow code page; a diff line it cannot
    # encode should print as a replacement character, not stop the run.
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
