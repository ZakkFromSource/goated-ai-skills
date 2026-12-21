"""Read-only source inventory for context-matrix-map.

The script lists where a project keeps its source roots, entry points, tests,
docs and config, each with the evidence that placed it, so a context matrix
starts from the same inventory on every project. It finds them by file and
folder names and by manifest fields (`package.json` `main` and `bin`,
`pyproject.toml` `project.scripts`); it reads no source code. Which sources
future agents read first stays the agent's judgment.

- source root: a top-level folder, or `.`, holding code files that are not
  tests or config, with their count.
- entry point: a file named like one (`main.*`, `__main__.py`, a top-level
  `index.*`, `src/main.rs`), or a target a manifest declares; a declared
  target that does not exist says so.
- tests: a test folder (`tests`, `__tests__`, `spec`...), or the folder of a
  test file outside one, with its test-file count.
- docs: top-level doc files and doc folders, with their doc-file count.
- config: manifests, lockfiles, task runners, CI, lint, build, test and
  container config, each with its role.

It never writes files, follows no symlinks or junctions, and skips
dependency, build and private folders. Output is stable across machines:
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

SKIPPED_DIR_NAMES = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules", "vendor",
    "build", "dist", "target", ".dart_tool", ".pytest_cache", ".ruff_cache",
    ".mypy_cache", ".tox", ".local", ".scratch", "tmp", "temp", "__pycache__",
}
CODE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".go", ".rs", ".java",
    ".kt", ".rb", ".php", ".cs", ".c", ".cc", ".cpp", ".h", ".hpp", ".swift",
    ".scala", ".ex", ".exs", ".dart", ".lua",
}
DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".adoc"}
DOC_DIR_NAMES = {"docs", "doc", "documentation"}
TEST_DIR_NAMES = {"test", "tests", "__tests__", "spec", "specs"}
TEST_FILE_PATTERNS = ("test_*.py", "*_test.py", "*_test.go", "*.test.*", "*.spec.*", "*Test.java", "*_spec.rb")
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


def iter_files(repo: Path) -> list[PurePosixPath]:
    paths: list[PurePosixPath] = []
    for dirpath, dirnames, filenames in os.walk(repo):
        dirnames[:] = sorted(
            name for name in dirnames
            if name not in SKIPPED_DIR_NAMES and not is_link(Path(dirpath) / name)
        )
        for filename in sorted(filenames):
            path = Path(dirpath) / filename
            if not is_link(path):
                paths.append(PurePosixPath(path.relative_to(repo).as_posix()))
    return paths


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


def declared_entries(repo: Path, files: set[str]) -> list[tuple[str, str]]:
    """(target, evidence) pairs that manifests at the repo root declare. A
    manifest that does not parse is its own pair, so the gap shows."""

    declared: list[tuple[str, str]] = []
    package = repo / "package.json"
    if package.is_file():
        try:
            data = json.loads(package.read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError:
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
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8", errors="replace"))
        except tomllib.TOMLDecodeError:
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
    return [(str(PurePosixPath(target)), evidence) for target, evidence in declared]


def inventory(repo: Path) -> list[Entry]:
    """Every inventory row for `repo`, in KIND_ORDER, then by path with case
    ignored."""

    files = iter_files(repo)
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
    rows = inventory(repo)
    if args.json:
        print(json.dumps([asdict(row) for row in rows], indent=2))
    else:
        emit_markdown(rows, args.repo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
