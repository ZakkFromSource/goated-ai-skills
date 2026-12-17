"""Read-only ready frontier across a project's active order files, for
spec-to-tickets.

An order file is `<tickets>/<spec-slug>-order.md`. Each of its tickets is a
numbered entry, ``N. `<ticket path>` ``, with a ``- Blocked by:`` line that
holds ticket paths in backticks or `None`, the Multi-Ticket Order template's
form. A ticket is done when it is under `<tickets>/archive/`, also when an
order file still names its old path. An order file is active while it lists
a ticket that is not done; a finished order file is skipped, left as it was.

For each active order file the script prints its ready frontier: the entries
not done whose blockers are all done, blockers in other order files
included. An entry whose blockers are written in prose, or that has no
Blocked by line, is never ready, since its blockers are unknown. Findings:

- a blocker written in prose rather than as a ticket path;
- a ticket or blocker path that resolves to no ticket;
- an entry with no Blocked by line;
- a Ready Frontier section that lists other tickets than the computed
  frontier, or no such section;
- a dependency cycle among the tickets of the active order files.

Output is plain text with paths as the order files write them, order files
sorted by path and tickets in entry order, UTF-8 with LF line endings. Exit
codes: 0 for no findings, 1 for findings, 2 for misuse, such as a root with
no tickets folder.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ENTRY_RE = re.compile(r"^\d+\.\s+`([^`]+)`")
BLOCKED_BY_RE = re.compile(r"^\s+-\s+Blocked by:\s*(.*)$", re.IGNORECASE)
HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
FRONTIER_BULLET_RE = re.compile(r"^-\s+`([^`]+)`")
BACKTICKED_RE = re.compile(r"`[^`]*`")
TICKET_NAME_RE = re.compile(r"^\d+-[^/\\]+\.md$")
SEPARATORS_RE = re.compile(r"(?:[\s,.;]|\band\b)+")
EDGE_SEPARATORS_RE = re.compile(r"^(?:[\s,.;]|\band\b)+|(?:[\s,.;]|\band\b)+$")
DONE, OPEN, MISSING = "done", "open", "missing"


@dataclass
class Entry:
    """One numbered ticket of an order file, with its blockers as written.
    `blockers` is None when the entry has no Blocked by line."""

    path: str
    blockers: list[str] | None = None
    prose: str = ""


@dataclass
class OrderFile:
    label: str
    entries: list[Entry] = field(default_factory=list)
    frontier_section: list[str] | None = None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Print the ready frontier of every active order file, and "
        "report prose or unresolved blockers, a stale Ready Frontier section, "
        "and dependency cycles. Reads only."
    )
    parser.add_argument("--root", type=Path, default=Path("."),
                        help="Project root that ticket paths are relative to. Default: .")
    parser.add_argument("--tickets", default="tickets",
                        help="Tickets folder, relative to the root. Default: tickets")
    args = parser.parse_args()

    folder = Path(args.tickets).as_posix()
    tickets = args.root / folder
    if not tickets.is_dir():
        parser.error(f"no tickets folder at {folder}/ under the root")

    def state(path: str) -> str:
        """Whether the ticket at `path` is done, open, or missing."""
        name = _name(path)
        if (tickets / "archive" / name).is_file():
            return DONE
        return OPEN if (args.root / path).is_file() else MISSING

    order_files = [
        _parse(path, f"{folder}/{path.name}")
        for path in sorted(tickets.glob("*-order.md")) if path.is_file()
    ]
    active = [order for order in order_files
              if any(state(entry.path) != DONE for entry in order.entries)]

    lines = [f"Active order files: {len(active)} "
             f"({len(order_files) - len(active)} finished, skipped)"]
    findings: list[str] = []
    for order in active:
        ready = [entry.path for entry in order.entries if _is_ready(entry, state)]
        lines += [order.label, f"  ready: {_list(ready)}"]
        findings += _entry_findings(order, state)
        if order.frontier_section is None:
            findings.append(f"{order.label}: no Ready Frontier section")
        elif sorted(map(_name, order.frontier_section)) != sorted(map(_name, ready)):
            findings.append(f"{order.label}: Ready Frontier lists "
                            f"{_list(order.frontier_section)}; the computed frontier is {_list(ready)}")
    findings += _cycles([entry for order in active for entry in order.entries], state)

    if findings:
        lines += ["Findings:", *findings,
                  f"{len(findings)} finding{'' if len(findings) == 1 else 's'}."]
    else:
        lines.append("No findings.")
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
    return 1 if findings else 0


def _parse(path: Path, label: str) -> OrderFile:
    """Read an order file's entries, their Blocked by lines (with any wrapped
    continuation lines), and the ticket paths its Ready Frontier lists."""

    order = OrderFile(label)
    section = ""
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        heading = HEADING_RE.match(line)
        if heading:
            section = heading.group(1).lower()
            if section == "ready frontier":
                order.frontier_section = []
            continue
        if section == "ready frontier":
            bullet = FRONTIER_BULLET_RE.match(line)
            if bullet:
                order.frontier_section.append(bullet.group(1))
            continue
        entry = ENTRY_RE.match(line)
        if entry:
            order.entries.append(Entry(entry.group(1)))
            continue
        blocked = BLOCKED_BY_RE.match(line)
        if blocked and order.entries:
            text = blocked.group(1)
            for following in lines[index + 1:]:
                if (not following.startswith(" ") or not following.strip()
                        or following.lstrip().startswith("- ")):
                    break
                text += " " + following.strip()
            _set_blockers(order.entries[-1], text)
    return order


def _set_blockers(entry: Entry, text: str) -> None:
    """Split a Blocked by value into ticket paths and any leftover prose."""

    entry.blockers = []
    if text.strip().rstrip(".").lower() == "none":
        return
    leftover = text
    for token in BACKTICKED_RE.findall(text):
        path = token.strip("`")
        if TICKET_NAME_RE.match(_name(path)):
            entry.blockers.append(path)
            leftover = leftover.replace(token, " ", 1)
    if SEPARATORS_RE.sub("", leftover):
        # Show the prose without the separators the removed paths leave.
        entry.prose = EDGE_SEPARATORS_RE.sub("", " ".join(leftover.split()))


def _is_ready(entry: Entry, state) -> bool:
    return (state(entry.path) == OPEN and entry.blockers is not None and not entry.prose
            and all(state(blocker) == DONE for blocker in entry.blockers))


def _entry_findings(order: OrderFile, state) -> list[str]:
    findings = []
    for entry in order.entries:
        where = f"{order.label}: {entry.path}"
        if state(entry.path) == MISSING:
            findings.append(f"{order.label}: `{entry.path}` resolves to no ticket")
            continue
        if entry.blockers is None:
            findings.append(f'{where}: no "Blocked by" line')
            continue
        if entry.prose:
            findings.append(f'{where}: blocker not written as a ticket path: "{entry.prose}"')
        findings += [f"{where}: blocker `{blocker}` resolves to no ticket"
                     for blocker in entry.blockers if state(blocker) == MISSING]
    return findings


def _cycles(entries: list[Entry], state) -> list[str]:
    """One finding per dependency cycle among open tickets, found as the
    strongly connected components of the blocker graph (Tarjan's method)."""

    shown: dict[str, str] = {}
    graph: dict[str, set[str]] = {}
    for entry in entries:
        if state(entry.path) != OPEN:
            continue
        shown.setdefault(_name(entry.path), entry.path)
        edges = graph.setdefault(_name(entry.path), set())
        for blocker in entry.blockers or []:
            if state(blocker) == OPEN:
                shown.setdefault(_name(blocker), blocker)
                edges.add(_name(blocker))

    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    cycles: list[list[str]] = []

    def visit(node: str) -> None:
        index[node] = low[node] = len(index)
        stack.append(node)
        for blocker in sorted(graph.get(node, ())):
            if blocker not in index:
                visit(blocker)
                low[node] = min(low[node], low[blocker])
            elif blocker in stack:
                low[node] = min(low[node], index[blocker])
        if low[node] == index[node]:
            component = []
            while True:
                member = stack.pop()
                component.append(member)
                if member == node:
                    break
            if len(component) > 1 or node in graph.get(node, ()):
                cycles.append(sorted(shown[member] for member in component))

    for node in sorted(graph):
        if node not in index:
            visit(node)
    return [f"dependency cycle: {', '.join(cycle)}" for cycle in sorted(cycles)]


def _name(path: str) -> str:
    return path.replace("\\", "/").rsplit("/", 1)[-1]


def _list(paths: list[str]) -> str:
    return ", ".join(paths) if paths else "none"


if __name__ == "__main__":
    sys.exit(main())
