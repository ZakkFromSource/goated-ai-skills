"""Read-only source inventory for context-matrix-map.

The script lists where a project keeps its source roots, entry points, tests,
docs and config, each with the evidence that placed it, so a context matrix
starts from the same inventory on every project. It finds them by file and
folder names and by manifest fields (`package.json` `main` and `bin`,
`pyproject.toml` `project.scripts`, `Cargo.toml` `[[bin]]`); it reads no
source code. Which sources future agents read first stays the agent's
judgment.

- source root: a top-level folder, or `.`, holding code files that are not
  tests or config, with their count.
- entry point: a file named like one (`main.*`, `__main__.py`, a top-level
  `index.*`, `src/main.rs`), a target a manifest declares, or one placed by
  its toolchain's folder layout: Cargo's `src/bin/`, or Go's `cmd/<name>/`,
  listed as the folder when it holds no `main.go`. A declared target that
  does not exist says so.
- tests: a test folder (`tests`, `__tests__`, `spec`...), or the folder of a
  test file outside one, with its test-file count.
- docs: top-level doc files and doc folders, with their doc-file count.
- config: manifests, lockfiles, task runners, CI, lint, build, test and
  container config, each with its role.

Reading limits, all from placing files by name alone:

- Only manifests at the repo root are read, so `[[bin]]`, `src/bin/` and
  `cmd/` inside a workspace member or nested module are not looked for.
- Every folder directly under `cmd/` with a non-test Go file counts as a
  command, except `internal`, though it may hold a library package.
- `src/bin/` files are listed unless `autobins = false`. The 2015 edition,
  which stops finding them once a `[[bin]]` is declared, is not told apart.
- A language is its file extension: a script with only a shebang line is not
  counted, a `.m` file counts whether it is Objective-C or MATLAB, and a
  build file written in its own language, such as `build.zig`, counts as
  code.
- An agent's folder is known by its name, so one missing from
  `AGENT_DIR_NAMES` counts as the project's. `.github/` counts in full, with
  any agent files in it.
- A second working copy is known by the link `git worktree add` leaves in it.
  A separate clone counts, and so does a worktree of a submodule or a folder
  whose `.git` file cannot be read.

When it leaves out second working copies that are not in an agent's folder,
it says how many: in a line after the table, or in JSON as a last item,
`{"linked_worktrees_left_out": <count>}`.

It never writes files, follows no symlinks or junctions, and skips
dependency, build and private folders, agents' folders and second working
copies of the project. Output is stable across machines:
paths relative to the repo, sorted, UTF-8 with LF line endings. Exit codes:
0 for an inventory, even an empty one; 2 for misuse, such as a repo path
that is not a folder.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import stat
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import NamedTuple

SKIPPED_DIR_NAMES = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "vendor",
    "build", "dist", "target", ".dart_tool", ".pytest_cache", ".ruff_cache",
    ".mypy_cache", ".tox", ".local", ".scratch", "tmp", "temp", "__pycache__",
}
# Where coding agents keep their own skills, settings and working copies.
AGENT_DIR_NAMES = {
    ".agents", ".amazonq", ".claude", ".cline", ".clinerules", ".codex", ".continue", ".cursor",
    ".devin", ".gemini", ".grok", ".junie", ".kiro", ".opencode", ".roo", ".windsurf",
}
# The text of the `.git` file in a linked worktree. A submodule has such a
# file too, but its path, relative unless it crosses drives, leads through
# the `modules` folder of the project's Git folder.
WORKTREE_LINK_RE = re.compile(
    r"gitdir: (?!\.\./.*/modules/|.*\.git/(?:worktrees/[^/]+/)?modules/).*/worktrees/[^/]+"
)
CODE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".go", ".rs", ".java",
    ".kt", ".rb", ".php", ".cs", ".c", ".cc", ".cpp", ".h", ".hpp", ".swift",
    ".scala", ".ex", ".exs", ".dart", ".lua", ".sh", ".bash", ".zsh", ".ksh",
    ".fish", ".ps1", ".psm1", ".r", ".R", ".jl", ".hs", ".lhs", ".fs", ".fsi",
    ".fsx", ".ml", ".mli", ".zig", ".clj", ".cljs", ".cljc", ".pl", ".pm",
    ".groovy", ".m", ".mm", ".vue", ".svelte",
}
DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".adoc"}
DOC_DIR_NAMES = {"docs", "doc", "documentation"}
TEST_DIR_NAMES = {"test", "tests", "__tests__", "spec", "specs"}
TEST_FILE_PATTERNS = (
    "test_*.py", "*_test.py", "*_test.go", "*.test.*", "*.spec.*", "*_spec.rb", "*_test.exs",
    "*Test.java", "*Tests.java", "*Test.kt", "*Tests.kt", "*Test.cs", "*Tests.cs", "*Tests.fs",
    "*Test.php", "*Tests.swift", "*.Tests.ps1",
)
# File-name pattern -> its config role. The first match wins.
CONFIG_ROLES = (
    ("package.json", "manifest"), ("pyproject.toml", "manifest"), ("setup.py", "manifest"),
    ("setup.cfg", "manifest"), ("Cargo.toml", "manifest"), ("go.mod", "manifest"),
    ("pom.xml", "manifest"), ("build.gradle*", "manifest"), ("settings.gradle*", "manifest"),
    ("Gemfile", "manifest"), ("composer.json", "manifest"), ("pubspec.yaml", "manifest"),
    ("*.csproj", "manifest"), ("*.sln", "manifest"), ("requirements*.txt", "manifest"),
    ("Pipfile", "manifest"),
    ("package-lock.json", "lockfile"), ("pnpm-lock.yaml", "lockfile"), ("yarn.lock", "lockfile"),
    ("bun.lock*", "lockfile"), ("poetry.lock", "lockfile"), ("uv.lock", "lockfile"),
    ("Pipfile.lock", "lockfile"), ("Cargo.lock", "lockfile"), ("go.sum", "lockfile"),
    ("Gemfile.lock", "lockfile"), ("composer.lock", "lockfile"),
    ("Makefile", "task runner"), ("makefile", "task runner"), ("GNUmakefile", "task runner"),
    ("justfile", "task runner"), ("Justfile", "task runner"), ("Taskfile.y*ml", "task runner"),
    ("noxfile.py", "task runner"),
    (".gitlab-ci.yml", "ci"), ("Jenkinsfile", "ci"), ("azure-pipelines.yml", "ci"),
    (".pre-commit-config.yaml", "hooks"),
    ("tsconfig*.json", "build"), ("jsconfig.json", "build"), ("vite.config.*", "build"),
    ("webpack.config.*", "build"), ("babel.config.*", "build"), ("rollup.config.*", "build"),
    ("eslint.config.*", "lint or format"), (".eslintrc*", "lint or format"),
    (".prettierrc*", "lint or format"), ("prettier.config.*", "lint or format"),
    ("ruff.toml", "lint or format"), (".ruff.toml", "lint or format"), (".flake8", "lint or format"),
    ("mypy.ini", "lint or format"), (".editorconfig", "lint or format"),
    (".golangci.y*ml", "lint or format"), ("rustfmt.toml", "lint or format"),
    ("tox.ini", "test"), ("pytest.ini", "test"), ("jest.config.*", "test"),
    ("vitest.config.*", "test"), ("playwright.config.*", "test"),
    ("Dockerfile*", "container"), ("docker-compose.y*ml", "container"), ("compose.y*ml", "container"),
    (".env.example", "environment"), (".tool-versions", "environment"), (".nvmrc", "environment"),
    (".python-version", "environment"),
)
# Kinds in the order the inventory lists them.
KIND_ORDER = ("source root", "entry point", "tests", "docs", "config")
INDEX_RE = re.compile(r"^index\.(js|jsx|mjs|cjs|ts|tsx)$")
# The files Cargo builds as binaries without a `[[bin]]` entry, besides src/main.rs.
CARGO_BIN_RE = re.compile(r"^src/bin/([^/]+\.rs|[^/]+/main\.rs)$")
# A Go file directly in a command's folder; group 1 is the folder, group 2 its name.
GO_CMD_RE = re.compile(r"^(cmd/([^/]+))/[^/]+\.go$")
# What the JSON and TOML parsers raise on a manifest they cannot read:
# ValueError for a syntax error or an integer past Python's digit limit,
# RecursionError for nesting too deep to follow.
UNPARSABLE = (ValueError, RecursionError)


@dataclass(frozen=True)
class Entry:
    """One inventory row: a kind from KIND_ORDER, a repo-relative path (or a
    declared target that is not a path), and the evidence that placed it."""

    kind: str
    path: str
    evidence: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only inventory of a project's source roots, entry points, "
            "tests, docs and config, with the evidence for each."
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


def is_linked_worktree(folder: Path) -> bool:
    """True for a second working copy that `git worktree add` made; False for
    a submodule, which is part of the project, and for a folder whose `.git`
    is a symlink or cannot be read."""

    link = folder / ".git"
    try:
        if link.is_symlink() or not link.is_file():
            return False
        text = link.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return WORKTREE_LINK_RE.fullmatch(text.strip()) is not None


class ProjectFiles(NamedTuple):
    """The files that belong to the project, relative to the repo, and how
    many linked worktrees outside agents' folders were left out."""

    paths: list[PurePosixPath]
    worktrees_left_out: int


def find_files(repo: Path) -> ProjectFiles:
    paths: list[PurePosixPath] = []
    worktrees_left_out = 0
    for dirpath, dirnames, filenames in os.walk(repo):
        kept = []
        for name in sorted(dirnames):
            folder = Path(dirpath) / name
            if name in SKIPPED_DIR_NAMES | AGENT_DIR_NAMES or is_link(folder):
                continue
            if is_linked_worktree(folder):
                worktrees_left_out += 1
            else:
                kept.append(name)
        dirnames[:] = kept
        for filename in sorted(filenames):
            path = Path(dirpath) / filename
            if not is_link(path):
                paths.append(PurePosixPath(path.relative_to(repo).as_posix()))
    return ProjectFiles(paths, worktrees_left_out)


def config_role(path: PurePosixPath) -> str | None:
    if len(path.parts) > 2 and path.parts[:2] == (".github", "workflows") and path.suffix in {".yml", ".yaml"}:
        return "ci"
    return next((role for pattern, role in CONFIG_ROLES if fnmatch.fnmatchcase(path.name, pattern)), None)


def test_root(path: PurePosixPath) -> PurePosixPath | None:
    """The folder a test file is counted under, or None for a non-test file:
    the outermost test folder on its path, else its own folder when its name
    marks it a test."""

    for depth, part in enumerate(path.parts[:-1]):
        if part in TEST_DIR_NAMES:
            return PurePosixPath(*path.parts[: depth + 1])
    if any(fnmatch.fnmatchcase(path.name, pattern) for pattern in TEST_FILE_PATTERNS):
        return path.parent
    return None


def plural(count: int, noun: str) -> str:
    return f"{count} {noun}" + ("" if count == 1 else "s")


def is_named_entry(path: PurePosixPath) -> bool:
    name = path.name
    if (path.suffix in CODE_EXTENSIONS and path.stem == "main") or name == "__main__.py":
        return True
    if INDEX_RE.match(name) and len(path.parts) <= 2:
        return True
    return str(path) in {"src/lib.rs", "manage.py", "app.py"}


def read_toml(path: Path) -> dict | None:
    """The TOML file's top-level table, or None when it does not parse."""

    try:
        return tomllib.loads(path.read_text(encoding="utf-8", errors="replace"))
    except UNPARSABLE:
        return None


def cargo_entries(repo: Path, files: set[str]) -> list[tuple[str, str]]:
    """(target, evidence) pairs for the binaries the root `Cargo.toml`
    declares, then those Cargo finds under `src/bin/`."""

    if "Cargo.toml" not in files:
        return []
    declared: list[tuple[str, str]] = []
    data = read_toml(repo / "Cargo.toml")
    if data is None:
        data = {}
        declared.append(("Cargo.toml", "Cargo.toml: unreadable, entry fields not read"))
    package = data.get("package", {})
    if not isinstance(package, dict):
        package = {}
        declared.append(("Cargo.toml", "Cargo.toml: unreadable, `package` is not a table, entry fields not read"))
    bins = data.get("bin", [])
    if not isinstance(bins, list) or not all(
        isinstance(target, dict) and isinstance(target.get("name"), str) for target in bins
    ):
        bins = []
        declared.append(("Cargo.toml", "Cargo.toml: unreadable, `bin` is not an array of named tables, entry fields not read"))
    for target in bins:
        name, path = target["name"], target.get("path")
        if not isinstance(path, str):
            # Cargo's own places for a binary with no `path`; the first stands
            # in when none exists.
            candidates = [f"src/bin/{name}.rs", f"src/bin/{name}/main.rs"]
            if name == package.get("name"):
                candidates.append("src/main.rs")
            path = next((candidate for candidate in candidates if candidate in files), candidates[0])
        declared.append((path, f"Cargo.toml: bin.{name}"))
    if package.get("autobins") is not False:
        declared += [(path, "Cargo layout: src/bin/") for path in sorted(files) if CARGO_BIN_RE.match(path)]
    return declared


def go_command_entries(files: set[str]) -> list[tuple[str, str]]:
    """(path, evidence) pairs for the commands a Go module keeps under
    `cmd/<name>/`. The path is the folder's `main.go`, else the folder, since
    any of its files may hold the main function."""

    if "go.mod" not in files:
        return []
    matches = [GO_CMD_RE.match(path) for path in files if not path.endswith("_test.go")]
    # `internal` holds packages shared between the commands.
    folders = sorted({match[1] for match in matches if match and match[2] != "internal"})
    return [
        (f"{folder}/main.go" if f"{folder}/main.go" in files else folder, f"Go layout: {folder}/")
        for folder in folders
    ]


def declared_entries(repo: Path, files: set[str]) -> list[tuple[str, str]]:
    """(target, evidence) pairs that manifests at the repo root declare. A
    manifest that does not parse is its own pair, so the gap shows."""

    declared: list[tuple[str, str]] = []
    package = repo / "package.json"
    if package.is_file():
        try:
            data = json.loads(package.read_text(encoding="utf-8", errors="replace"))
        except UNPARSABLE:
            data = {}
            declared.append(("package.json", "package.json: unreadable, entry fields not read"))
        if isinstance(data, dict):
            if isinstance(data.get("main"), str):
                declared.append((data["main"], "package.json: main"))
            bins = data.get("bin")
            if isinstance(bins, str):
                declared.append((bins, "package.json: bin"))
            elif isinstance(bins, dict):
                declared += [(target, f"package.json: bin.{name}") for name, target in bins.items() if isinstance(target, str)]
    pyproject = repo / "pyproject.toml"
    if pyproject.is_file():
        data = read_toml(pyproject)
        if data is None:
            data = {}
            declared.append(("pyproject.toml", "pyproject.toml: unreadable, entry fields not read"))
        project = data.get("project", {})
        if not isinstance(project, dict):
            project = {}
            declared.append(("pyproject.toml", "pyproject.toml: unreadable, `project` is not a table, entry fields not read"))
        scripts = project.get("scripts", {})
        for name, target in scripts.items() if isinstance(scripts, dict) else ():
            # "pkg.module:function" -> the module's file, under the root or src/.
            module = str(target).split(":", 1)[0].replace(".", "/")
            candidates = (f"{module}.py", f"src/{module}.py", f"{module}/__init__.py", f"src/{module}/__init__.py")
            found = next((candidate for candidate in candidates if candidate in files), str(target))
            declared.append((found, f"pyproject.toml: project.scripts.{name}"))
    declared += cargo_entries(repo, files)
    return [(str(PurePosixPath(target)), evidence) for target, evidence in declared]


def inventory(repo: Path, files: list[PurePosixPath]) -> list[Entry]:
    """Every inventory row for the project `files` of `repo`, in KIND_ORDER,
    then by path with case ignored."""

    names = {str(path) for path in files}
    rows: list[Entry] = []
    code_counts: dict[str, int] = {}
    test_counts: dict[str, int] = {}
    doc_counts: dict[str, int] = {}
    entries: dict[str, list[str]] = {}

    for path in files:
        role = config_role(path)
        if role:
            rows.append(Entry("config", str(path), role))
            continue
        top = path.parts[0] if len(path.parts) > 1 else "."
        if path.suffix in DOC_EXTENSIONS:
            if top == ".":
                rows.append(Entry("docs", str(path), "top-level doc"))
            elif top in DOC_DIR_NAMES:
                doc_counts[top] = doc_counts.get(top, 0) + 1
            continue
        if path.suffix not in CODE_EXTENSIONS:
            continue
        root = test_root(path)
        if root is not None:
            test_counts[str(root)] = test_counts.get(str(root), 0) + 1
            continue
        if top not in DOC_DIR_NAMES:
            code_counts[top] = code_counts.get(top, 0) + 1
        if is_named_entry(path):
            entries.setdefault(str(path), []).append("file name")

    for target, evidence in declared_entries(repo, names):
        entries.setdefault(target, []).append(evidence if target in names else f"{evidence} (not found)")
    for target, evidence in go_command_entries(names):
        entries.setdefault(target, []).append(evidence)

    rows += [Entry("source root", top, plural(count, "code file")) for top, count in code_counts.items()]
    rows += [Entry("entry point", path, "; ".join(evidence)) for path, evidence in entries.items()]
    rows += [Entry("tests", root, plural(count, "test file")) for root, count in test_counts.items()]
    rows += [Entry("docs", top, plural(count, "doc file")) for top, count in doc_counts.items()]
    return sorted(rows, key=lambda row: (KIND_ORDER.index(row.kind), row.path.lower()))


def emit_markdown(rows: list[Entry], repo_argument: str) -> None:
    # The repo as the caller named it: an absolute path would differ per machine.
    print(f"# Source Inventory\n\nRepo: `{repo_argument}`\n")
    print("Paths found by name and manifest fields. Which to read first is a judgment.\n")
    print("| Kind | Path | Evidence |")
    print("| --- | --- | --- |")
    for row in rows:
        path = row.path.replace("|", "\\|")
        print(f"| {row.kind} | {path} | {row.evidence} |")


def main() -> int:
    args = parse_args()
    # The same bytes on every platform: UTF-8, LF line endings.
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    repo = Path(args.repo).expanduser().resolve()
    if not repo.is_dir():
        print(f"Repo path does not exist or is not a directory: {args.repo}", file=sys.stderr)
        return 2
    files = find_files(repo)
    rows = inventory(repo, files.paths)
    left_out = files.worktrees_left_out
    if args.json:
        note = [{"linked_worktrees_left_out": left_out}] if left_out else []
        print(json.dumps([asdict(row) for row in rows] + note, indent=2))
    else:
        emit_markdown(rows, args.repo)
        if left_out:
            print(f"\nLeft out {plural(left_out, 'linked worktree')}. To read one, name it as the repo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
