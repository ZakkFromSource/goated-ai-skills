"""Count, apply and check a code migration recipe for code-migrations.

A recipe is a rule file for a language-agnostic syntax-tree tool, here
ast-grep (an example, never a requirement): a pattern for the old usage and,
for `apply`, a `fix` that rewrites it. Give a recipe by the name of one this
skill ships under `recipes/`, or by a path to your own rule file.

Subcommands:

- `count`: list every site the recipe matches, so a migration is sized from
  evidence. Read-only.
- `apply`: show each change the recipe's fix would make. A dry run by
  default; `--write` changes the files. A site nested inside another site
  waits for the next run, so rerun until nothing is left to change.
- `check`: confirm no old usage remains before the contract step. Exit 1 when
  any site remains.
- `recipes`: list the recipes this skill ships.

Every path must lie inside the current directory, the project root; the
script writes nothing outside it and never writes through a symlink. It runs
the tool with no shell and installs nothing: when the tool is not on PATH it
says so and exits 2, and the skill's written fallback applies. Output is
UTF-8 with LF line endings, sorted by path and position, with paths relative
to the project root.

Exit codes: 0 for success, 1 for a finding (`check` found old usage), 2 for
misuse, such as an unknown recipe, a path outside the project, a recipe
without a fix given to `apply`, or no tool on PATH.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

TOOL = "ast-grep"
RECIPES = Path(__file__).resolve().parent.parent / "recipes"
RECIPE_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MESSAGE_LINE = re.compile(r"^message:\s*(.+?)\s*$", re.MULTILINE)


class Misuse(Exception):
    """The script cannot do what it was asked; nothing was written."""


@dataclass(frozen=True)
class Site:
    """One place the recipe matched. `line` and `column` count from 1;
    `start` and `end` are byte offsets into the file, the span the fix
    replaces; `source` is the first source line the match is on;
    `replacement` is None when the recipe has no fix."""

    path: str
    line: int
    column: int
    start: int
    end: int
    text: str
    source: str
    replacement: str | None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    args = parse_args()
    try:
        if args.command == "recipes":
            return list_recipes()
        root = Path.cwd().resolve()
        recipe = find_recipe(args.recipe)
        sites = scan(root, recipe, inside_project(root, args.paths))
        if args.command == "count":
            return count(args, sites)
        if args.command == "check":
            return check(args, sites)
        return apply(args, root, sites)
    except Misuse as exc:
        sys.stderr.write(f"migrate.py: {exc}\n")
        return 2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Count, apply (a dry run unless --write) and check a code migration recipe.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (
        ("count", "List every site the recipe matches."),
        ("apply", "Show the recipe's changes; write them only with --write."),
        ("check", "Exit 1 when any site the recipe matches remains."),
    ):
        command = commands.add_parser(name, help=text, description=text)
        command.add_argument("--recipe", required=True,
                             help="A shipped recipe's name, or a path to a rule file.")
        command.add_argument("--json", action="store_true", help="Print JSON instead of text.")
        command.add_argument("paths", nargs="*", default=["."],
                             help="Files or folders inside the project to scan (default: .).")
        if name == "apply":
            command.add_argument("--write", action="store_true",
                                 help="Change the files; without it nothing is written.")
    commands.add_parser("recipes", help="List the recipes this skill ships.")
    return parser.parse_args()


def list_recipes() -> int:
    for recipe in sorted(RECIPES.glob("*.yml")):
        message = MESSAGE_LINE.search(recipe.read_text(encoding="utf-8"))
        sys.stdout.write(f"{recipe.stem}: {message.group(1) if message else ''}".rstrip() + "\n")
    return 0


def find_recipe(recipe: str) -> Path:
    """A shipped recipe by name, else a rule file by path."""

    shipped = RECIPES / f"{recipe}.yml"
    if RECIPE_NAME.match(recipe) and shipped.is_file():
        return shipped
    if Path(recipe).is_file():
        return Path(recipe).resolve()
    raise Misuse(f"no recipe {recipe!r}: give a shipped recipe's name (see `recipes`) or a rule file's path")


def inside_project(root: Path, paths: list[str]) -> list[str]:
    """The paths to scan, relative to `root`; each must exist inside it."""

    checked = []
    for path in paths:
        resolved = (root / path).resolve()
        if not resolved.is_relative_to(root):
            raise Misuse(f"{path!r} is outside the project root, the current directory")
        if not resolved.exists():
            raise Misuse(f"{path!r} does not exist")
        checked.append(resolved.relative_to(root).as_posix())
    return checked


def scan(root: Path, recipe: Path, paths: list[str]) -> list[Site]:
    """Every site the recipe matches under `paths`, sorted by path, then
    position, an outer site before one nested inside it."""

    tool = find_tool(root)
    if tool is None:
        raise Misuse(f"{TOOL} is not on PATH and nothing was installed; use the skill's written fallback")
    # Native custom-language libraries a project config names are not loaded:
    # a recipe run should execute no code from the project.
    run = subprocess.run(
        [tool, "scan", "--rule", str(recipe), "--json=stream", "--color", "never",
         "--custom-languages", "ignore", "--", *paths],
        cwd=root, capture_output=True, check=False,
    )
    if run.returncode != 0:
        lines = run.stderr.decode("utf-8", "replace").strip().splitlines()
        raise Misuse(f"{TOOL} could not run the recipe: {lines[-1] if lines else f'exit {run.returncode}'}")
    sites = set()
    for line in run.stdout.decode("utf-8").splitlines():
        if not line.strip():
            continue
        match = json.loads(line)
        span = match.get("replacementOffsets") or match["range"]["byteOffset"]
        sites.add(Site(
            path=Path(match["file"]).as_posix(),
            line=match["range"]["start"]["line"] + 1,
            column=match["range"]["start"]["column"] + 1,
            start=span["start"],
            end=span["end"],
            text=match["text"],
            source=(match.get("lines") or match["text"]).splitlines()[0].strip(),
            replacement=match.get("replacement"),
        ))
    return sorted(sites, key=lambda site: (site.path, site.start, -site.end))


def find_tool(root: Path) -> str | None:
    """The tool's path from an absolute PATH folder outside the project, or
    None. The project may be untrusted, so no tool planted in it may run:
    not in its root, which Windows searches before PATH and a relative PATH
    entry reaches anywhere, and not in a folder inside it that PATH names,
    as an activated in-project venv or node_modules/.bin does."""

    untrusted = root.resolve()
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        folder = Path(entry)
        if not entry or not folder.is_absolute() or folder.resolve().is_relative_to(untrusted):
            continue
        found = shutil.which(TOOL, path=entry)
        # Windows puts the current folder before `path`; keep only a match in `entry`.
        if found is not None and Path(found).resolve().parent == folder.resolve():
            return found
    return None


def count(args: argparse.Namespace, sites: list[Site]) -> int:
    if args.json:
        write_json({"recipe": args.recipe, "sites": [located(site) for site in sites]})
    else:
        sys.stdout.write(f"Recipe {args.recipe}: {sized(sites)}.\n{listing(sites)}")
    return 0


def check(args: argparse.Namespace, sites: list[Site]) -> int:
    if args.json:
        write_json({"recipe": args.recipe, "remaining": [located(site) for site in sites]})
    elif sites:
        sys.stdout.write(f"Old usage remains for recipe {args.recipe}: {sized(sites)}. "
                         f"Migrate them before the contract step.\n{listing(sites)}")
    else:
        sys.stdout.write(f"No old usage remains for recipe {args.recipe}.\n")
    return 1 if sites else 0


def apply(args: argparse.Namespace, root: Path, sites: list[Site]) -> int:
    if any(site.replacement is None for site in sites):
        raise Misuse(f"recipe {args.recipe} has no fix, so apply has nothing to write; use count or check")
    changes, waiting = outermost(sites)
    if args.write:
        write_changes(root, changes)
    if args.json:
        write_json({
            "recipe": args.recipe,
            "written": bool(args.write and changes),
            "changes": [{**located(site), "new": site.replacement} for site in changes],
            "waiting": len(waiting),
        })
        return 0
    if not changes:
        sys.stdout.write(f"Recipe {args.recipe}: nothing to change.\n")
        return 0
    if args.write:
        sys.stdout.write(f"Recipe {args.recipe}: changed {sized(changes)}.\n")
    else:
        sys.stdout.write("Dry run: nothing was written. Rerun with --write to apply.\n"
                         f"Recipe {args.recipe}: would change {sized(changes)}.\n")
    for site in changes:
        sys.stdout.write(listing([site]))
        sys.stdout.writelines(f"  - {line}\n" for line in site.text.splitlines())
        sys.stdout.writelines(f"  + {line}\n" for line in str(site.replacement).splitlines())
    if waiting:
        verb = "waits" if len(waiting) == 1 else "wait"
        sys.stdout.write(f"{len(waiting)} nested {plural(len(waiting), 'site')} {verb} for the next run; "
                         "rerun apply until nothing is left to change.\n")
    return 0


def outermost(sites: list[Site]) -> tuple[list[Site], list[Site]]:
    """Split sorted sites into those to change now and those nested inside
    one of them, which the next run reaches once the outer change is written."""

    changes: list[Site] = []
    waiting: list[Site] = []
    for site in sites:
        previous = changes[-1] if changes else None
        if previous and previous.path == site.path and site.start < previous.end:
            waiting.append(site)
        else:
            changes.append(site)
    return changes, waiting


def write_changes(root: Path, changes: list[Site]) -> None:
    """Write every change, or none: each file is checked and its new content
    built before the first write."""

    by_file: dict[str, list[Site]] = {}
    for site in changes:
        by_file.setdefault(site.path, []).append(site)
    planned: dict[Path, bytes] = {}
    for path, file_sites in by_file.items():
        target = root / path
        if target.is_symlink() or not target.resolve().is_relative_to(root):
            raise Misuse(f"{path} is a link or lies outside the project; nothing was written")
        content = target.read_bytes()
        # From the end of the file back, so earlier offsets stay valid.
        for site in sorted(file_sites, key=lambda site: site.start, reverse=True):
            if content[site.start:site.end] != site.text.encode("utf-8"):
                raise Misuse(f"{path} changed while the recipe ran; nothing was written")
            content = content[:site.start] + str(site.replacement).encode("utf-8") + content[site.end:]
        planned[target] = content
    for target, content in planned.items():
        target.write_bytes(content)


def located(site: Site) -> dict[str, object]:
    return {"path": site.path, "line": site.line, "column": site.column, "old": site.text}


def listing(sites: list[Site]) -> str:
    """One line per site: its place and the source line it starts on."""

    return "".join(f"{site.path}:{site.line}:{site.column}: {site.source}\n" for site in sites)


def sized(sites: list[Site]) -> str:
    if not sites:
        return "0 sites"
    files = len({site.path for site in sites})
    return f"{len(sites)} {plural(len(sites), 'site')} in {files} {plural(files, 'file')}"


def plural(number: int, word: str) -> str:
    return word if number == 1 else f"{word}s"


def write_json(data: dict[str, object]) -> None:
    sys.stdout.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    sys.exit(main())
