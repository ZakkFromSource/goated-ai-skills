"""Read-only candidate-command detector for project-standards-calibration.

The script lists the commands a project declares, each with where it was
found, so a standards profile starts from the same inventory on every
project. It reads package manifests (`package.json` and `composer.json`
scripts, `deno.json` and `deno.jsonc` tasks, `pyproject.toml` poe and pdm
tasks), task runners (Makefile targets, justfile recipes, tox environments,
Taskfile tasks), CI files (GitHub Actions and CircleCI `run` steps, GitLab CI
`script` lines, Azure Pipelines script steps), and manifests that imply their
toolchain's own commands (`go.mod`, `Cargo.toml`, `pom.xml`, Gradle build
files, `*.sln`, `*.csproj`, `pubspec.yaml`). It runs none of them: which
commands are the project's real checks stays the agent's judgment. A script or
task manifest or XML file it cannot parse, or whose command table is not a
table, is listed as `unreadable`, not skipped.

An implied command is written to run from the folder of the file it names.

Known limits:

- YAML files are read line by line, not as YAML, so a broken one is never
  `unreadable`. Each line of a block scalar is listed as its own command,
  which is right for a literal block (`|`) but not for a folded one (`>`) or
  a line continued with a backslash. A plain value that wraps shows its
  first line only. Flow collections (`[a, b]`, `{a: b}`) are shown as
  written, not taken apart, and an alias (`*name`) is not followed.
- GitLab CI: a block scalar, as a script's value or as a list item (`- |`),
  is listed by its header, not its commands, and a comment after a command
  is kept.
- Azure Pipelines: only the `script`, `bash`, `pwsh` and `powershell` steps
  of files named `azure-pipelines.yml`, not `task:` steps or templates under
  other names.
- Taskfile: only `Taskfile.yml` and `Taskfile.yaml`; `runs` is the first
  command or `task:` call, never a `defer:`, which runs last. `internal`
  tasks, which nobody can call, are left out.
- Gradle build files are code: tasks declared in one are not read.
- Maven: `mvn` is named even when the project has a Maven wrapper.
- .NET: `*.slnx`, `*.fsproj` and `*.vbproj` files are not listed.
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
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import NamedTuple
from xml.parsers import expat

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
    "pom.xml": ("mvn package", "mvn test"),
}
GRADLE_BUILD_NAMES = {"build.gradle", "build.gradle.kts"}
# What a bare `dotnet build` picks from in its folder; it refuses to choose between two.
DOTNET_PROJECT_RE = re.compile(r"\.(?:slnx?|\w+proj)$", re.IGNORECASE)
FLUTTER_SDK_RE = re.compile(r"^[^#]*\bsdk:\s*[\"']?flutter\b")
MAKEFILE_NAMES = {"Makefile", "makefile", "GNUmakefile"}
JUSTFILE_NAMES = {"justfile", "Justfile", ".justfile"}
TASKFILE_NAMES = {"Taskfile.yml", "Taskfile.yaml"}
MAKE_TARGET_RE = re.compile(r"^([A-Za-z0-9_][A-Za-z0-9_.\-/]*)\s*:(?!=)(.*)$")
JUST_RECIPE_RE = re.compile(r"^@?([A-Za-z0-9_][A-Za-z0-9_\-]*)[^:=]*:(?!=)")
JUST_KEYWORDS = {"set", "alias", "export", "import", "mod"}
GITLAB_SCRIPT_RE = re.compile(r"^(\s*)(?:before_script|script|after_script):\s*(.*)$")
GITHUB_STEP_RE = re.compile(r"^\s*(?:-\s+)?(?P<key>run):(?:\s+(?P<value>.*))?$")
# The keyword must open its list item, so a task's `script` input is not a step.
AZURE_STEP_RE = re.compile(r"^\s*-\s+(?P<key>script|bash|pwsh|powershell):(?:\s+(?P<value>.*))?$")
CIRCLECI_STEP_RE = re.compile(r"^\s*-\s+(?P<key>run):(?:\s+(?P<value>.*))?$")
# The indent digit and the chomping sign of a block scalar come in either order.
BLOCK_SCALAR_RE = re.compile(r"^[|>](?:[-+]?[1-9]?|[1-9][-+])$")
# A mapping entry, or one that opens a list item (`- cmd: x`). A plain key may
# hold colons (`test:unit`): it ends at the first one followed by a space or
# the end of the line. The patterns here take a hostile line in linear time.
YAML_ENTRY_RE = re.compile(
    r"""^(?P<lead>\s*(?:-\s+)?)"""
    r"""(?P<key>"[^"]*"\s*|'[^']*'\s*|(?![-?]\s|[\s"'#\[{])(?:[^:\s]|:(?=\S)|\s(?!\#))+)"""
    r""":(?:\s+(?P<value>.*))?$"""
)
YAML_QUOTED_RE = re.compile(r"""^(?:"((?:\\.|[^"\\])*)"|'((?:''|[^'])*)')""")
JSON_STRING = r'"(?:\\.|[^"\\])*"'
# Python's own message for this differs by version, so the output names it itself.
TOO_DEEP = "nested too deeply"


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
    """The files that belong to the project, and how many linked worktrees
    outside agents' folders were left out."""

    paths: list[Path]
    worktrees_left_out: int


def find_files(repo: Path) -> ProjectFiles:
    paths: list[Path] = []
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
                paths.append(path)
    return ProjectFiles(paths, worktrees_left_out)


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


def json_key_lines(text: str, table: str) -> dict[str, int]:
    """The 1-based line of each key directly inside the top-level object
    `table` of `text`, which must be valid JSON."""

    lines: dict[str, int] = {}
    depth = 0
    section = None
    for token in re.finditer(rf"({JSON_STRING})\s*:|{JSON_STRING}|[{{}}\[\]]", text):
        if token[0] in ("{", "["):
            depth += 1
        elif token[0] in ("}", "]"):
            depth -= 1
        elif token[1] and depth == 1:
            section = json.loads(token[1])
        elif token[1] and depth == 2 and section == table:
            lines[json.loads(token[1])] = text.count("\n", 0, token.start()) + 1
    return lines


def json_commands(text: str, rel: str, table: str, prefix: str, kind: str) -> list[Candidate]:
    """One `<prefix> <name>` candidate for each entry of the top-level object
    `table` in the JSON `text`; none when the manifest has no such table."""

    try:
        # Python refuses to convert a number of thousands of digits, and no
        # number is wanted here, so each stays text.
        data = json.loads(text, parse_int=str)
    except json.JSONDecodeError as error:
        return unreadable(rel, error)
    except RecursionError:
        return unreadable(rel, TOO_DEEP)
    if not isinstance(data, dict):
        return unreadable(rel, "the manifest is not an object")
    entries = data.get(table)
    if entries is None:
        return []
    if not isinstance(entries, dict):
        return unreadable(rel, f"`{table}` is not an object")
    lines = json_key_lines(text, table)
    return [
        Candidate(f"{prefix} {name}", kind, json_body(body), f"{rel}:{lines[name]}")
        for name, body in entries.items()
    ]


def json_body(body: object) -> str | None:
    """What a JSON script or task runs: its command, a Composer list of
    commands run in order, or a Deno task's `command` or `dependencies`."""

    if isinstance(body, list):
        return " && ".join(map(str, body)) or None
    if isinstance(body, dict):
        dependencies = body.get("dependencies")
        if body.get("command"):
            return str(body["command"])
        if isinstance(dependencies, list) and dependencies:
            return "dependencies: " + " ".join(map(str, dependencies))
        return None
    return str(body)


def package_scripts(path: Path, rel: str) -> list[Candidate]:
    runner = next(
        (tool for lockfile, tool in LOCKFILE_RUNNERS if (path.parent / lockfile).exists()),
        "npm",
    )
    text = path.read_text(encoding="utf-8", errors="replace")
    return json_commands(text, rel, "scripts", f"{runner} run", "package script")


def composer_scripts(path: Path, rel: str) -> list[Candidate]:
    text = path.read_text(encoding="utf-8", errors="replace")
    return json_commands(text, rel, "scripts", "composer run", "composer script")


def deno_tasks(path: Path, rel: str) -> list[Candidate]:
    """Deno reads comments and trailing commas in `deno.json` and
    `deno.jsonc` alike. Both are blanked out, so every line keeps its number."""

    def blank(match: re.Match[str]) -> str:
        return re.sub(r"[^\n]", " ", match[0]) if match["drop"] else match[0]

    # A string or comment that never closes is matched to the end of the text
    # and kept, for the parser to reject. Left unmatched, each later opening
    # would scan to the end again.
    string = rf"{JSON_STRING}|\".*"
    text = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(rf"(?P<drop>//[^\n]*|/\*.*?\*/)|{string}|/\*.*", blank, text, flags=re.DOTALL)
    text = re.sub(rf"(?P<drop>,(?=\s*[}}\]]))|{string}", blank, text, flags=re.DOTALL)
    return json_commands(text, rel, "tasks", "deno task", "deno task")


def pyproject_tasks(path: Path, rel: str) -> list[Candidate]:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8", errors="replace"))
    except ValueError as error:
        # Not only a TOMLDecodeError: also a number too long to convert.
        return unreadable(rel, error)
    except RecursionError:
        return unreadable(rel, TOO_DEEP)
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


class YamlEntry(NamedTuple):
    """A `key: value` line of a YAML mapping: its 0-based line, the column of
    its key, and its value as `yaml_scalar` reads it."""

    index: int
    indent: int
    key: str
    value: str


def yaml_scalar(text: str) -> str:
    """The value a line holds after its `key:` or `- `, without quotes, anchor
    or trailing comment. Empty for an alias, or when the value is a nested
    block; a block scalar's header, such as `|`, is returned as it is."""

    text = re.sub(r"^&\S+\s*", "", text.strip())
    quoted = YAML_QUOTED_RE.match(text)
    if quoted and quoted[1] is not None:
        return re.sub(r'\\(["\\/])', r"\1", quoted[1])
    if quoted:
        return quoted[2].replace("''", "'")
    if text.startswith(("*", "#")):
        return ""
    return re.sub(r"\s#.*$", "", text).rstrip()


def yaml_content(lines: list[str], start: int) -> Iterator[tuple[int, int, str]]:
    """The (0-based line, column, text) of each line from index `start` on
    that is not blank or a comment."""

    for index in range(start, len(lines)):
        text = lines[index].lstrip()
        if text and not text.startswith("#"):
            yield index, len(lines[index]) - len(text), text


def yaml_entry(lines: list[str], index: int) -> YamlEntry | None:
    """The `key: value` on line `index`, alone or opening a list item."""

    match = YAML_ENTRY_RE.match(lines[index])
    if not match:
        return None
    return YamlEntry(index, match.end("lead"), yaml_scalar(match["key"]), yaml_scalar(match["value"] or ""))


def yaml_entries(
    lines: list[str], index: int, indent: int, column: int | None = None
) -> list[YamlEntry]:
    """The entries of the mapping nested under line `index`, whose own column
    is `indent`; not the entries nested deeper in them. They start at
    `column`, by default that of the first line nested there."""

    entries: list[YamlEntry] = []
    for follow, depth, _ in yaml_content(lines, index + 1):
        if depth <= indent:
            break
        column = depth if column is None else column
        entry = yaml_entry(lines, follow) if depth == column else None
        # An entry that opens a list item starts past its dash.
        if entry and entry.indent == depth:
            entries.append(entry)
    return entries


def yaml_items(lines: list[str], entry: YamlEntry) -> Iterator[tuple[int, int, str]]:
    """The (0-based line, column of the dash, text after it) of each item of
    the list under `entry`, whose items may share its column."""

    column = entry.indent
    is_first = True
    for index, depth, text in yaml_content(lines, entry.index + 1):
        if is_first:
            column = max(column, depth)
            is_first = False
        if depth < column or (depth == column and not text.startswith("- ")):
            break
        if depth == column:
            yield index, depth, text[2:].lstrip()


def yaml_commands(lines: list[str], entry: YamlEntry) -> list[tuple[int, str]]:
    """The (1-based line, command) pairs `entry` holds as a string: each
    non-comment line of a block scalar, or the value itself."""

    if BLOCK_SCALAR_RE.match(entry.value):
        block = block_lines(lines, entry.index, entry.indent, False)
        return [(number, text) for number, text in block if not text.startswith("#")]
    return [(entry.index + 1, entry.value)] if entry.value else []


def first_task_command(lines: list[str], task: YamlEntry, settings: list[YamlEntry]) -> str | None:
    """The first thing a Taskfile task runs: a command, or `task: <name>` for
    a call to another task. `settings` holds the task's own entries, empty
    when the task is only a string or a list. None when it runs nothing."""

    commands = task
    if settings:
        found = [entry for entry in settings if entry.key in {"cmd", "cmds"}]
        if not found:
            return None
        commands = found[0]
    if commands.value:
        return next((text for _, text in yaml_commands(lines, commands)), None)
    for index, column, text in yaml_items(lines, commands):
        step = YamlEntry(index, column, "", yaml_scalar(text))
        first = yaml_entry(lines, index)
        if first:
            # The item is a mapping. One with neither key is a `defer`, which
            # runs when the task finishes, so it is never the first command.
            item = {entry.key: entry for entry in [first, *yaml_entries(lines, index, column, first.indent)]}
            if "cmd" not in item:
                if "task" in item:
                    return f"task: {item['task'].value}"
                continue
            step = item["cmd"]
        for _, command in yaml_commands(lines, step):
            return command
    return None


def taskfile_tasks(path: Path, rel: str) -> list[Candidate]:
    lines = read_lines(path)
    top = next((index for index, line in enumerate(lines) if re.match(r"tasks:(?:\s|$)", line)), None)
    if top is None:
        return []
    found: list[Candidate] = []
    for task in yaml_entries(lines, top, 0):
        settings = yaml_entries(lines, task.index, task.indent)
        if any(entry.key == "internal" and entry.value == "true" for entry in settings):
            continue
        runs = first_task_command(lines, task, settings)
        found.append(Candidate(f"task {task.key}", "taskfile task", runs, f"{rel}:{task.index + 1}"))
    return found


def keyword_steps(path: Path, rel: str, step_re: re.Pattern[str]) -> list[Candidate]:
    """The commands of each CI step `step_re` matches: the keyword's own
    value, or the `command` entry nested under it."""

    lines = read_lines(path)
    found: list[Candidate] = []
    # Lines before this index belong to a script already read, not to a step.
    script_end = 0
    for index, line in enumerate(lines):
        match = step_re.match(line)
        if index < script_end or not match:
            continue
        step = YamlEntry(index, match.start("key"), match["key"], yaml_scalar(match["value"] or ""))
        if not step.value:
            nested = yaml_entries(lines, index, step.indent)
            step = next((entry for entry in nested if entry.key == "command"), step)
        for number, command in yaml_commands(lines, step):
            found.append(Candidate(command, "ci step", None, f"{rel}:{number}"))
            script_end = number
    return found


def xml_problem(path: Path) -> str | None:
    """Why the XML file at `path` does not parse, or None when it does."""

    try:
        expat.ParserCreate().Parse(path.read_bytes(), True)
    except (expat.ExpatError, LookupError, ValueError) as error:
        # The last two: an encoding the file declares that Python cannot read.
        return str(error)
    return None


def gradle_command(folder: Path, repo: Path) -> str:
    """How to call Gradle from `folder`: through the nearest wrapper in it or
    above it, up to `repo`, else the installed `gradle`."""

    up = "./"
    while not (folder / "gradlew").is_file():
        if folder == repo:
            return "gradle"
        folder = folder.parent
        up = "../" if up == "./" else up + "../"
    return f"{up}gradlew"


def dotnet_target(path: Path) -> str:
    """The argument that points `dotnet` at `path` from its folder: empty when
    it is the only project or solution there."""

    if sum(1 for sibling in path.parent.iterdir() if DOTNET_PROJECT_RE.search(sibling.name)) == 1:
        return ""
    return f' "{path.name}"' if " " in path.name else f" {path.name}"


def implied_commands(path: Path, rel: str, repo: Path) -> list[Candidate]:
    """The build and test commands the toolchain of the manifest at `path`
    implies; none when it is not such a manifest."""

    name, suffix = path.name, path.suffix.lower()
    if name == "pom.xml" or suffix == ".csproj":
        problem = xml_problem(path)
        if problem:
            return unreadable(rel, problem)
    commands = IMPLIED_COMMANDS.get(name, ())
    if name in GRADLE_BUILD_NAMES:
        gradle = gradle_command(path.parent, repo)
        commands = (f"{gradle} build", f"{gradle} test")
    elif suffix in {".sln", ".csproj"}:
        target = dotnet_target(path)
        commands = (f"dotnet build{target}", f"dotnet test{target}")
    elif name == "pubspec.yaml":
        uses_flutter = any(FLUTTER_SDK_RE.match(line) for line in read_lines(path))
        commands = ("flutter test" if uses_flutter else "dart test",)
    return [Candidate(command, "implied", None, f"{rel}:1") for command in commands]


def detect(repo: Path, files: list[Path]) -> list[Candidate]:
    """Every candidate command in the project `files` of `repo`, sorted by
    source path (case ignored) and line; candidates on one line keep the order
    they appear."""

    found: list[Candidate] = []
    for path in files:
        rel = path.relative_to(repo).as_posix()
        name = path.name
        if name == "package.json":
            found += package_scripts(path, rel)
        elif name == "composer.json":
            found += composer_scripts(path, rel)
        elif name in {"deno.json", "deno.jsonc"}:
            found += deno_tasks(path, rel)
        elif name == "pyproject.toml":
            found += pyproject_tasks(path, rel)
        elif name in MAKEFILE_NAMES:
            found += make_targets(path, rel)
        elif name in JUSTFILE_NAMES:
            found += just_recipes(path, rel)
        elif name == "tox.ini":
            found += tox_envs(path, rel)
        elif name in TASKFILE_NAMES:
            found += taskfile_tasks(path, rel)
        elif rel.startswith(".github/workflows/") and path.suffix in {".yml", ".yaml"}:
            found += keyword_steps(path, rel, GITHUB_STEP_RE)
        elif rel == ".gitlab-ci.yml":
            found += gitlab_steps(path, rel)
        elif name == "azure-pipelines.yml":
            found += keyword_steps(path, rel, AZURE_STEP_RE)
        elif rel == ".circleci/config.yml":
            found += keyword_steps(path, rel, CIRCLECI_STEP_RE)
        found += implied_commands(path, rel, repo)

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
    # The same bytes on every platform: UTF-8, LF line endings. JSON can hold
    # half a surrogate pair, which UTF-8 cannot; it is printed as its escape.
    sys.stdout.reconfigure(encoding="utf-8", newline="\n", errors="backslashreplace")
    repo = Path(args.repo).expanduser().resolve()
    if not repo.is_dir():
        print(f"Repo path does not exist or is not a directory: {args.repo}", file=sys.stderr)
        return 2
    files = find_files(repo)
    candidates = detect(repo, files.paths)
    left_out = files.worktrees_left_out
    if args.json:
        note = [{"linked_worktrees_left_out": left_out}] if left_out else []
        print(json.dumps([asdict(candidate) for candidate in candidates] + note, indent=2))
    else:
        emit_markdown(candidates, args.repo)
        if left_out:
            worktrees = "linked worktree" if left_out == 1 else "linked worktrees"
            print(f"\nLeft out {left_out} {worktrees}. To read one, name it as the repo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
