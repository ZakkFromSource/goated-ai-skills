"""Read-only documentation inventory helper for documentation-cleanup.

The script scans likely project documentation files and prints a compact
inventory. It never writes files, follows no symlinks, and ignores common
dependency/build/private folders by default. It also leaves out second
working copies of the project and agents' own folders, such as `.claude/`,
except for the instruction files in them.

Reading limits:

- Agents' folders and instruction files are known by name alone, from
  `AGENTS`. A folder missing there counts as the project's. A file missing
  there, or named as instructions only in a project's agent settings, gets no
  `ai-facing guide` role for it.
- `.github/` counts in full, with any agent files in it.
- A second working copy is known by the link `git worktree add` leaves in it.
  Outside an agent's folder, a separate clone counts, and so does a worktree
  of a submodule or a folder whose `.git` file cannot be read.

When it leaves out second working copies that are not in an agent's folder,
it says how many: in a line after the table, or in JSON as a last item,
`{"linked_worktrees_left_out": <count>}`.

Its output is stable across machines: paths are relative to the repo, sorted,
and printed in UTF-8 with LF line endings. Exit codes: 0 for an inventory,
2 for misuse, such as a repo path that is not a folder.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import NamedTuple


class Agent(NamedTuple):
    """Where one coding agent keeps its files in a project. `folders` are its
    own, never the project's docs. `instructions` are the files it reads as
    instructions: a bare name counts in any folder outside an agent's own, and
    a path starts at the project root or at the agent's folder. `*` also
    crosses folders."""

    folders: tuple[str, ...]
    instructions: tuple[str, ...]


# Adding an agent is one entry here.
AGENTS = (
    # The shared AGENTS.md format and skills folder.
    Agent((".agents",), ("AGENTS.md", "AGENTS.override.md", "AGENTS.local.md", "AGENT.md")),
    Agent((".amazonq",), (".amazonq/rules/*.md",)),
    Agent((".claude",), ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md", ".claude/rules/*.md")),
    Agent((".cline", ".clinerules"), (".cline/rules/*.md", ".clinerules/*.md")),
    Agent((".codex",), ()),
    Agent((".continue",), (".continue/rules/*.md",)),
    # Copilot's files sit in `.github`, which is the project's folder.
    Agent((), (".github/copilot-instructions.md", ".github/instructions/*.instructions.md")),
    Agent((".cursor",), (".cursor/rules/*.mdc", ".cursor/rules/*.md", ".cursorrules")),
    # Devin Desktop, which still reads the files it had as Windsurf.
    Agent(
        (".devin", ".windsurf"),
        (
            ".devin/rules/*.md", ".devin/global_rules.md",
            ".windsurf/rules/*.md", ".windsurf/global_rules.md", ".windsurfrules",
        ),
    ),
    Agent((".gemini",), ("GEMINI.md",)),
    Agent((".grok",), (".grok/rules/*.md",)),
    # Hermes keeps its own folder in the user's home, not in a project.
    Agent((), ("HERMES.md", ".hermes.md")),
    Agent(
        (".junie",),
        (
            ".junie/AGENTS.md", ".junie/playbook.md", ".junie/rules/*.md",
            ".junie/guidelines.md", ".junie/guidelines/*.md",
        ),
    ),
    Agent((".kiro",), (".kiro/steering/*.md",)),
    Agent((".opencode",), ()),
    Agent((".roo",), (".roo/rules/*.md", ".roo/rules-*/*.md", ".roorules", ".roorules-*")),
)
AGENT_DIR_NAMES = {folder for agent in AGENTS for folder in agent.folders}
INSTRUCTION_PATTERNS = tuple(pattern for agent in AGENTS for pattern in agent.instructions)
# The text of the `.git` file in a linked worktree. A submodule has such a
# file too, but its path, relative unless it crosses drives, leads through
# the `modules` folder of the project's Git folder.
WORKTREE_LINK_RE = re.compile(
    r"gitdir: (?!\.\./.*/modules/|.*\.git/(?:worktrees/[^/]+/)?modules/).*/worktrees/[^/]+"
)

DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".txt"}
ROOT_DOC_NAMES = {
    "README.md",
    "README.mdx",
    "CONTEXT.md",
    "project_skills.md",
    "progress.md",
    "progress_current.md",
    "progress_archive.txt",
}
INCLUDED_DIR_NAMES = {
    "docs",
    "documentation",
    "doc",
    "issues",
    "adr",
    "adrs",
    "decisions",
    ".github",
}
SKIPPED_DIR_NAMES = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "vendor",
    "build",
    "dist",
    "target",
    ".dart_tool",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".local",
    ".scratch",
    "tmp",
    "temp",
    "__pycache__",
}

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]+\]\(([^)]+)\)")
LAST_UPDATED_RE = re.compile(
    r"(last updated|updated|date)\s*[:\-]\s*(\d{4}-\d{2}-\d{2})",
    re.IGNORECASE,
)
WINDOWS_ABSOLUTE_RE = re.compile(r"[A-Za-z]:\\[^\s)>\"]+")
POSIX_HOME_RE = re.compile(r"/Users/[^/\s)>\"]+|/home/[^/\s)>\"]+")
SECRET_HINT_RE = re.compile(
    r"(api[_-]?key|secret|token|password|credential|authorization)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DocInventoryItem:
    path: str
    role_hints: list[str]
    line_count: int
    heading_count: int
    headings: list[str]
    link_count: int
    last_updated: list[str]
    risk_hints: list[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only documentation inventory for GOATED documentation-cleanup."
    )
    parser.add_argument("--repo", required=True, help="Target project root to inspect.")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON instead of a Markdown table.",
    )
    return parser.parse_args()


def agent_folder_depth(relative_path: PurePosixPath) -> int | None:
    """How many folders lie above the outermost agent's folder that holds the
    file, or None when no agent's folder does."""

    folders = relative_path.parts[:-1]
    return next((depth for depth, name in enumerate(folders) if name in AGENT_DIR_NAMES), None)


def is_agent_instructions(relative_path: PurePosixPath) -> bool:
    """True for a file an agent reads as this project's instructions; False
    for one in a working copy or a skill inside an agent's folder."""

    depth = agent_folder_depth(relative_path)
    if depth is None:
        candidates = (str(relative_path), relative_path.name)
    else:
        candidates = ("/".join(relative_path.parts[depth:]),)
    return any(
        fnmatch.fnmatchcase(candidate, pattern)
        for candidate in candidates
        for pattern in INSTRUCTION_PATTERNS
    )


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


def should_scan_path(path: Path, repo: Path) -> bool:
    try:
        relative = PurePosixPath(path.relative_to(repo).as_posix())
    except ValueError:
        return False

    if any(part in SKIPPED_DIR_NAMES for part in relative.parts[:-1]):
        return False

    if is_agent_instructions(relative):
        return True

    if agent_folder_depth(relative) is not None:
        return False

    if path.name in ROOT_DOC_NAMES:
        return True

    if path.suffix.lower() not in DOC_EXTENSIONS:
        return False

    first_part = relative.parts[0] if relative.parts else ""
    return first_part in INCLUDED_DIR_NAMES


class ProjectDocs(NamedTuple):
    """The docs to inspect, sorted by path, and how many linked worktrees
    outside agents' folders were left out."""

    paths: list[Path]
    worktrees_left_out: int


def find_docs(repo: Path) -> ProjectDocs:
    paths: list[Path] = []
    worktrees_left_out = 0
    for dirpath, dirnames, filenames in os.walk(repo):
        current_dir = Path(dirpath)
        kept = []
        for dirname in sorted(dirnames):
            folder = current_dir / dirname
            if dirname in SKIPPED_DIR_NAMES or folder.is_symlink():
                continue
            if not is_linked_worktree(folder):
                kept.append(dirname)
            elif AGENT_DIR_NAMES.isdisjoint(folder.relative_to(repo).parts):
                worktrees_left_out += 1
        dirnames[:] = kept

        for filename in sorted(filenames):
            path = current_dir / filename
            if path.is_symlink():
                continue
            if should_scan_path(path, repo):
                paths.append(path)
    paths.sort(key=lambda item: item.relative_to(repo).as_posix().lower())
    return ProjectDocs(paths, worktrees_left_out)


def role_hints(relative_path: str, text_lower: str) -> list[str]:
    hints: list[str] = []
    path_lower = relative_path.lower()

    if path_lower.endswith("readme.md") or "onboarding" in text_lower:
        hints.append("human guide")
    if "docs/agents/" in path_lower or is_agent_instructions(PurePosixPath(relative_path)):
        hints.append("ai-facing guide")
    if path_lower.endswith("context.md") or "project boundaries" in text_lower:
        hints.append("context source")
    if "project-standards" in path_lower or "standards" in path_lower:
        hints.append("standards profile")
    if "context-matrix" in path_lower or "context-map" in path_lower:
        hints.append("routing artifact")
    if "/adr/" in path_lower or "/decisions/" in path_lower or "decision record" in text_lower:
        hints.append("adr or decision")
    if "prd" in path_lower or "requirements" in text_lower:
        hints.append("prd or spec")
    if "external-docs" in path_lower or "lookup" in text_lower:
        hints.append("external-doc note")
    if "progress" in path_lower or "current status" in text_lower:
        hints.append("status or progress")
    if "/issues/" in path_lower or path_lower.startswith("issues/"):
        hints.append("issue workbench")
    if "archive" in path_lower:
        hints.append("archive or history")

    return hints or ["unknown"]


def risk_hints(text: str, relative_path: str) -> list[str]:
    hints: list[str] = []
    lower_text = text.lower()

    if WINDOWS_ABSOLUTE_RE.search(text) or POSIX_HOME_RE.search(text):
        hints.append("absolute-local-path")
    if SECRET_HINT_RE.search(text):
        hints.append("secret-word")
    if "last updated" not in lower_text and "updated by" not in lower_text:
        hints.append("no-last-updated-marker")
    if text.count("\n") > 250:
        hints.append("large-doc")
    if "todo" in lower_text or "tbd" in lower_text:
        hints.append("open-placeholder")
    if relative_path.lower().endswith("readme.md") and "current state" in lower_text:
        hints.append("root-current-state-claim")

    return hints


def inspect_doc(path: Path, repo: Path) -> DocInventoryItem:
    relative_path = path.relative_to(repo).as_posix()
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    headings = []
    for line in lines:
        match = HEADING_RE.match(line)
        if match:
            headings.append(f"{match.group(1)} {match.group(2)}")

    links = MARKDOWN_LINK_RE.findall(text)
    last_updated = [match.group(2) for match in LAST_UPDATED_RE.finditer(text)]

    return DocInventoryItem(
        path=relative_path,
        role_hints=role_hints(relative_path, text.lower()),
        line_count=len(lines),
        heading_count=len(headings),
        headings=headings[:8],
        link_count=len(links),
        last_updated=last_updated,
        risk_hints=risk_hints(text, relative_path),
    )


def emit_markdown(items: list[DocInventoryItem], repo_argument: str) -> None:
    # The repo as the caller named it: an absolute path would differ per machine.
    print(f"# Documentation Inventory\n\nRepo: `{repo_argument}`\n")
    print("| Path | Roles | Lines | Headings | Links | Last updated | Risk hints |")
    print("| --- | --- | ---: | ---: | ---: | --- | --- |")
    for item in items:
        print(
            "| {path} | {roles} | {lines} | {headings} | {links} | {updated} | {risks} |".format(
                path=item.path,
                roles=", ".join(item.role_hints),
                lines=item.line_count,
                headings=item.heading_count,
                links=item.link_count,
                updated=", ".join(item.last_updated) or "-",
                risks=", ".join(item.risk_hints) or "-",
            )
        )


def main() -> int:
    args = parse_args()
    # The same bytes on every platform: UTF-8 headings, LF line endings.
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    repo = Path(args.repo).expanduser().resolve()
    if not repo.exists() or not repo.is_dir():
        print(f"Repo path does not exist or is not a directory: {args.repo}", file=sys.stderr)
        return 2

    docs = find_docs(repo)
    items = [inspect_doc(path, repo) for path in docs.paths]
    left_out = docs.worktrees_left_out
    if args.json:
        note = [{"linked_worktrees_left_out": left_out}] if left_out else []
        print(json.dumps([asdict(item) for item in items] + note, indent=2))
    else:
        emit_markdown(items, args.repo)
        if left_out:
            worktrees = "linked worktree" if left_out == 1 else "linked worktrees"
            print(f"\nLeft out {left_out} {worktrees}. To read one, name it as the repo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
