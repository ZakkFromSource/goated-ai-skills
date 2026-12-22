"""The checks a project lists for itself (Ticket 167): the commands in the
Commands And Checks table of its standards profile, which count as checks
beside the ones `shell` knows by name.

The profile is a file the session can edit, so what it lists is read once,
as the session starts, and kept in the session's state
(`SessionState.listed_checks`): a session cannot make a command a check by
listing it. Checks are held as `shell.listed_check` keys them, never as text.
"""

from __future__ import annotations

import os
import re

from . import shell
from .actions import STANDARDS_PROFILE, Project
from .events import POSIX, POWERSHELL

HEADING = "commands and checks"
COLUMN = "command"
HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^\s*(?:```|~~~)")
# A cell boundary; a pipe inside a cell is written `\|`, in a code span too.
CELL_RE = re.compile(r"(?<!\\)\|")
# A cell that is one code span and nothing else.
COMMAND_RE = re.compile(r"`([^`]+)`")


def of_project(context_docs: list[str], project: Project | None) -> list[str]:
    """The checks `project`'s standards profile lists now. None without a
    profile among `context_docs`, the context documents the adapter found,
    or with one that cannot be read, so only the built-in checks count."""

    if project is None or "/".join(STANDARDS_PROFILE) not in context_docs:
        return []
    for root in project.roots:
        path = os.path.join(root, *STANDARDS_PROFILE)
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as profile:
                    return listed_in(profile.read())
            except (OSError, UnicodeDecodeError):
                return []
    return []


def listed_in(profile: str) -> list[str]:
    """The checks a standards profile's text lists, in order: each cell of
    the section's first table, in its Command column, that is one code span
    naming a command that can be a check (`shell.listed_check`). A profile
    names no shell, so each command is held as either shell reads it, and
    only when it can be a check in both."""

    commands = (COMMAND_RE.fullmatch(cell) for cell in _command_cells(profile))
    readings = ([shell.listed_check(found[1].replace("\\|", "|"), kind)
                 for kind in (POSIX, POWERSHELL)] for found in commands if found)
    return list(dict.fromkeys(key for keys in readings if all(keys) for key in keys))


def _command_cells(profile: str) -> list[str]:
    """The Command column's cells of the first table under the section's
    heading, its header and rule left out; fenced text holds no table."""

    in_section = fenced = False
    rows: list[list[str]] = []
    for line in profile.splitlines():
        if FENCE_RE.match(line):
            fenced = not fenced
            continue
        if fenced:
            continue
        heading = HEADING_RE.match(line)
        if in_section and (heading or rows and not line.lstrip().startswith("|")):
            break
        if heading:
            in_section = heading[1].lower() == HEADING
        elif in_section and line.lstrip().startswith("|"):
            rows.append([cell.strip() for cell in CELL_RE.split(line.strip().strip("|"))])
    header = [cell.lower() for cell in rows[0]] if rows else []
    if COLUMN not in header:
        return []
    column = header.index(COLUMN)
    return [row[column] for row in rows[2:] if len(row) > column]
