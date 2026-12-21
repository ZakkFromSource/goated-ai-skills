"""Read-only candidate-command detector for project-standards-calibration.

The script lists the commands a project declares, each with where it was
found, so a standards profile starts from the same inventory on every
project. It reads package manifests (`package.json` scripts, `pyproject.toml`
poe and pdm tasks), task runners (Makefile targets, justfile recipes, tox
environments), CI files (GitHub Actions `run` steps, GitLab CI `script`
lines), and manifests that imply their toolchain's own commands (`go.mod`,
`Cargo.toml`). It runs none of them: which commands are the project's real
checks stays the agent's judgment. A manifest it cannot parse, or whose
`tool` key is not a table, is listed as `unreadable`, not skipped.

Known limit: CI files are read line by line, not as YAML. Each line of a
`run:` block scalar is listed as its own command, which is right for a
literal block (`|`) but not for a folded one (`>`), where YAML joins the
lines into a single command.

It never writes files, follows no symlinks or junctions, and skips
dependency, build and private folders. Output is stable across machines:
paths relative to the repo, sorted by source and line, UTF-8 with LF line
endings. Exit codes: 0 for an inventory, even an empty one; 2 for misuse,
such as a repo path that is not a folder.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

SKIPPED_DIR_NAMES = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "vendor",
    "build", "dist", "target", ".dart_tool", ".pytest_cache", ".ruff_cache",
    ".mypy_cache", ".tox", ".local", ".scratch", "tmp", "temp", "__pycache__",
}
# Lockfile beside a package.json -> the package manager that runs its scripts.
LOCKFILE_RUNNERS = (
    ("pnpm-lock.yaml", "pnpm"),
    ("yarn.lock", "yarn"),
    ("bun.lock", "bun"),
    ("bun.lockb", "bun"),
)
# Manifest -> the commands its toolchain implies without the project declaring them.
IMPLIED_COMMANDS = {
    "go.mod": ("go build ./...", "go test ./..."),
    "Cargo.toml": ("cargo build", "cargo test"),
}
MAKEFILE_NAMES = {"Makefile", "makefile", "GNUmakefile"}
JUSTFILE_NAMES = {"justfile", "Justfile", ".justfile"}
MAKE_TARGET_RE = re.compile(r"^([A-Za-z0-9_][A-Za-z0-9_.\-/]*)\s*:(?!=)(.*)$")
JUST_RECIPE_RE = re.compile(r"^@?([A-Za-z0-9_][A-Za-z0-9_\-]*)[^:=]*:(?!=)")
JUST_KEYWORDS = {"set", "alias", "export", "import", "mod"}
GITHUB_RUN_RE = re.compile(r"^(\s*)(?:-\s+)?run:\s*(.*)$")
GITLAB_SCRIPT_RE = re.compile(r"^(\s*)(?:before_script|script|after_script):\s*(.*)$")
BLOCK_SCALAR_RE = re.compile(r"^[|>][-+]?\d*$")


@dataclass(frozen=True)
class Candidate:
    """One command as found. `runs` is what it runs when the source says so,
    else None; `source` is `<repo-relative path>:<1-based line>`."""

    command: str
    kind: str
    runs: str | None
    source: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only list of the commands a project declares in manifests, "
            "task runners and CI files, with where each was found. Runs none."
        )
    )
    parser.add_argument("--repo", required=True, help="Target project root to inspect.")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of a Markdown table.")
    return parser.parse_args()


def is_link(path: Path) -> bool:
    """True for a symlink, or a Windows junction or other reparse point,
    which `Path.is_symlink` does not report."""

    info = os.lstat(path)
    reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    return stat.S_ISLNK(info.st_mode) or bool(reparse)


def iter_files(repo: Path) -> list[Path]:
    paths: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = sorted(
            name for name in dirnames
            if name not in SKIPPED_DIR_NAMES and not is_link(Path(dirpath) / name)
        )
        for filename in sorted(filenames):
            path = Path(dirpath) / filename
            if not is_link(path):
                paths.append(path)
    return paths


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def line_of(lines: list[str], pattern: str, start: int = 0) -> int:
    """The 1-based number of the first line at or after index `start` that
    matches `pattern`, else `start + 1`, so a source always names a line."""

    regex = re.compile(pattern)
    for index in range(start, len(lines)):
        if regex.search(lines[index]):
            return index + 1
    return start + 1


def unreadable(rel: str, error: Exception | str) -> list[Candidate]:
    return [Candidate("-", "unreadable", str(error).splitlines()[0], f"{rel}:1")]


def table_at(data: dict, keys: tuple[str, ...]) -> tuple[dict, str | None]:
    """The TOML table at the dotted `keys`, empty when a key is missing. When
    a value on the way is not a table, also a problem naming it, such as
    "`tool.poe` is not a table", for the caller to report."""

    table = data
    for depth, key in enumerate(keys):
        table = table.get(key, {})
        if not isinstance(table, dict):
            return {}, "`" + ".".join(keys[: depth + 1]) + "` is not a table"
    return table, None


def package_scripts(path: Path, rel: str) -> list[Candidate]:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError as error:
        return unreadable(rel, error)
    scripts = data.get("scripts") if isinstance(data, dict) else None
    if not isinstance(scripts, dict):
        return []
    runner = next(
        (tool for lockfile, tool in LOCKFILE_RUNNERS if (path.parent / lockfile).exists()),
        "npm",
    )
    lines = read_lines(path)
    start = line_of(lines, r'"scripts"\s*:') - 1
    found = []
    for name, body in scripts.items():
        line = line_of(lines, r"^\s*" + re.escape(json.dumps(name)) + r"\s*:", start)
        found.append(Candidate(f"{runner} run {name}", "package script", str(body), f"{rel}:{line}"))
    return found


def pyproject_tasks(path: Path, rel: str) -> list[Candidate]:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8", errors="replace"))
    except tomllib.TOMLDecodeError as error:
        return unreadable(rel, error)
    lines = read_lines(path)
    found: list[Candidate] = []
    problems: list[str] = []
    # (tool table, its task table, the command prefix, the kind reported)
    for tool, table_name, prefix, kind in (
        ("poe", "tasks", "poe", "poe task"),
        ("pdm", "scripts", "pdm run", "pdm script"),
    ):
        table, problem = table_at(data, ("tool", tool, table_name))
        # A non-table `tool` is one problem for both tools: report it once.
        if problem and problem not in problems:
            problems.append(problem)
            found += unreadable(rel, problem)
        start = line_of(lines, rf"^\s*\[tool\.{tool}\.{table_name}\]") - 1
        for name, body in table.items():
            if isinstance(body, dict):
                body = body.get("cmd") or body.get("shell") or body.get("call")
            runs = body if isinstance(body, str) else None
            line = line_of(lines, r"^\s*" + re.escape(name) + r"\s*=", start)
            found.append(Candidate(f"{prefix} {name}", kind, runs, f"{rel}:{line}"))
    return found


def make_targets(path: Path, rel: str) -> list[Candidate]:
    lines = read_lines(path)
    found: list[Candidate] = []
    for index, line in enumerate(lines):
        match = MAKE_TARGET_RE.match(line)
        # Special targets such as .PHONY and pattern rules are not commands.
        if not match or match.group(1).startswith(".") or "%" in match.group(1):
            continue
        recipe = lines[index + 1] if index + 1 < len(lines) else ""
        prerequisites = match.group(2).strip()
        if recipe.startswith("\t") and recipe.strip():
            runs = recipe.strip()
        elif prerequisites:
            runs = f"prerequisites: {prerequisites}"
        else:
            runs = None
        found.append(Candidate(f"make {match.group(1)}", "make target", runs, f"{rel}:{index + 1}"))
    return found


def just_recipes(path: Path, rel: str) -> list[Candidate]:
    lines = read_lines(path)
    found: list[Candidate] = []
    for index, line in enumerate(lines):
        match = JUST_RECIPE_RE.match(line)
        if not match or match.group(1) in JUST_KEYWORDS:
            continue
        body = lines[index + 1] if index + 1 < len(lines) else ""
        runs = body.strip() if body[:1].isspace() and body.strip() else None
        found.append(Candidate(f"just {match.group(1)}", "just recipe", runs, f"{rel}:{index + 1}"))
    return found


def tox_envs(path: Path, rel: str) -> list[Candidate]:
    lines = read_lines(path)
    found: list[Candidate] = []
    seen: set[str] = set()

    def add(name: str, line: int) -> None:
        if name and name not in seen:
            seen.add(name)
            found.append(Candidate(f"tox -e {name}", "tox env", None, f"{rel}:{line}"))

    section = ""
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1].strip()
            if section.startswith("testenv:"):
                add(section.split(":", 1)[1].strip(), index + 1)
            continue
        if section == "tox" and re.match(r"^env_?list\s*=", stripped):
            names = stripped.split("=", 1)[1]
            # A multi-line envlist continues on the indented lines after it.
            for follow in lines[index + 1:]:
                if not follow[:1].isspace() or not follow.strip():
                    break
                names += "," + follow.strip()
            for name in re.split(r"[,\s]+", names):
                add(name, index + 1)
    return found


def block_lines(lines: list[str], index: int, indent: int, list_items: bool) -> list[tuple[int, str]]:
    """The (1-based line, stripped text) pairs under the YAML key on line
    `index`: lines indented past `indent`, and with `list_items`, `- ` items
    at the same indent, which YAML also allows under a key."""

    block: list[tuple[int, str]] = []
    for follow in range(index + 1, len(lines)):
        text = lines[follow]
        if not text.strip():
            continue
        depth = len(text) - len(text.lstrip())
        if depth > indent or (list_items and depth == indent and text.lstrip().startswith("- ")):
            block.append((follow + 1, text.strip()))
        else:
            break
    return block


def unquote(text: str) -> str:
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text[1:-1]
    return text


def github_steps(path: Path, rel: str) -> list[Candidate]:
    lines = read_lines(path)
    found: list[Candidate] = []
    for index, line in enumerate(lines):
        match = GITHUB_RUN_RE.match(line)
        if not match:
            continue
        value = match.group(2).strip()
        if BLOCK_SCALAR_RE.match(value):
            # A block scalar: each non-comment line of the block is a command.
            for number, text in block_lines(lines, index, len(match.group(1)), False):
                if not text.startswith("#"):
                    found.append(Candidate(text, "ci step", None, f"{rel}:{number}"))
        elif value:
            found.append(Candidate(unquote(value), "ci step", None, f"{rel}:{index + 1}"))
    return found


def gitlab_steps(path: Path, rel: str) -> list[Candidate]:
    lines = read_lines(path)
    found: list[Candidate] = []
    for index, line in enumerate(lines):
        match = GITLAB_SCRIPT_RE.match(line)
        if not match:
            continue
        value = match.group(2).strip()
        if value and not value.startswith("["):
            found.append(Candidate(unquote(value), "ci step", None, f"{rel}:{index + 1}"))
            continue
        for number, text in block_lines(lines, index, len(match.group(1)), True):
            if text.startswith("- "):
                found.append(Candidate(unquote(text[2:].strip()), "ci step", None, f"{rel}:{number}"))
    return found


def detect(repo: Path) -> list[Candidate]:
    """Every candidate command under `repo`, sorted by source path (case
    ignored) and line; candidates on one line keep the order they appear."""

    found: list[Candidate] = []
    for path in iter_files(repo):
        rel = path.relative_to(repo).as_posix()
        name = path.name
        if name == "package.json":
            found += package_scripts(path, rel)
        elif name == "pyproject.toml":
            found += pyproject_tasks(path, rel)
        elif name in MAKEFILE_NAMES:
            found += make_targets(path, rel)
        elif name in JUSTFILE_NAMES:
            found += just_recipes(path, rel)
        elif name == "tox.ini":
            found += tox_envs(path, rel)
        elif rel.startswith(".github/workflows/") and path.suffix in {".yml", ".yaml"}:
            found += github_steps(path, rel)
        elif rel == ".gitlab-ci.yml":
            found += gitlab_steps(path, rel)
        found += [Candidate(command, "implied", None, f"{rel}:1") for command in IMPLIED_COMMANDS.get(name, ())]

    def order(candidate: Candidate) -> tuple[str, int]:
        source, _, line = candidate.source.rpartition(":")
        return source.lower(), int(line)

    return sorted(found, key=order)


def cell(text: str | None) -> str:
    return "-" if text is None else text.replace("|", "\\|")


def emit_markdown(candidates: list[Candidate], repo_argument: str) -> None:
    # The repo as the caller named it: an absolute path would differ per machine.
    print(f"# Candidate Commands\n\nRepo: `{repo_argument}`\n")
    print("Each command as found, with where. None was run; which are the real checks is a judgment.\n")
    print("| Command | Kind | Runs | Source |")
    print("| --- | --- | --- | --- |")
    for candidate in candidates:
        print(f"| {cell(candidate.command)} | {candidate.kind} | {cell(candidate.runs)} | {candidate.source} |")


def main() -> int:
    args = parse_args()
    # The same bytes on every platform: UTF-8, LF line endings.
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    repo = Path(args.repo).expanduser().resolve()
    if not repo.is_dir():
        print(f"Repo path does not exist or is not a directory: {args.repo}", file=sys.stderr)
        return 2
    candidates = detect(repo)
    if args.json:
        print(json.dumps([asdict(candidate) for candidate in candidates], indent=2))
    else:
        emit_markdown(candidates, args.repo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
