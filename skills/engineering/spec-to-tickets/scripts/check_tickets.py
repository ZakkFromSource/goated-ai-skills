"""Read-only check of a project's open delivery tickets, for spec-to-tickets.

An open ticket is a file named `<number>-<title>.md` directly in the tickets
folder; a ticket under its `archive/` folder is done and is not checked. For
each open ticket the script reports:

- a required section of the Delivery Ticket template that is missing;
- a ticket path its Blocked By section names that resolves to no ticket.

A blocker written in prose is left as it is: only paths are resolved. A path
resolves when its file exists, or when a file of the same name is in the
archive folder, since archiving moves a ticket after others name it.

Output is plain text, sorted, with paths relative to the root and LF line
endings. Exit codes: 0 for no findings, 1 for findings, 2 for misuse, such as
a root with no tickets folder.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# The Delivery Ticket template's required sections. The template in
# references/ticket-slicing-templates.md owns this list; keep the two equal.
REQUIRED_SECTIONS = (
    "Parent Spec",
    "Type",
    "What To Build",
    "Recommended First Reads",
    "Acceptance Criteria",
    "Expected Proof",
    "Blocked By",
    "Scope Exclusions",
)
TICKET_NAME_RE = re.compile(r"^\d+-[^/\\]+\.md$")
HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
BACKTICKED_RE = re.compile(r"`([^`]+)`")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check open tickets for the template's required sections "
        "and for blocker paths that resolve to no ticket. Reads only."
    )
    parser.add_argument("--root", type=Path, default=Path("."),
                        help="Project root that ticket paths are relative to. Default: .")
    parser.add_argument("--tickets", default="tickets",
                        help="Tickets folder, relative to the root. Default: tickets")
    args = parser.parse_args()

    root = args.root
    folder = Path(args.tickets).as_posix()
    tickets = root / folder
    if not tickets.is_dir():
        parser.error(f"no tickets folder at {folder}/ under the root")

    open_tickets = sorted(
        path for path in tickets.iterdir()
        if path.is_file() and TICKET_NAME_RE.match(path.name)
    )
    findings: list[str] = []
    for ticket in open_tickets:
        label = f"{folder}/{ticket.name}"
        sections = _sections(ticket.read_text(encoding="utf-8"))
        for name in REQUIRED_SECTIONS:
            if name.lower() not in sections:
                findings.append(f'{label}: missing section "{name}"')
        for blocker in _ticket_paths(sections.get("blocked by", "")):
            if not _resolves(root, tickets, blocker):
                findings.append(f"{label}: blocker `{blocker}` resolves to no ticket")

    lines = [f"Checked {len(open_tickets)} tickets under {folder}/.", *findings, _count(findings)]
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
    return 1 if findings else 0


def _sections(text: str) -> dict[str, str]:
    """Each `## ` section's body, keyed by its lower-cased heading."""

    sections: dict[str, list[str]] = {}
    body: list[str] | None = None
    for line in text.splitlines():
        heading = HEADING_RE.match(line)
        if heading:
            body = sections.setdefault(heading.group(1).lower(), [])
        elif body is not None:
            body.append(line)
    return {name: "\n".join(lines) for name, lines in sections.items()}


def _ticket_paths(text: str) -> list[str]:
    """The backticked paths in `text` whose file name is a ticket's; other
    backticked names, such as `CHANGELOG.md`, are not blockers."""

    return [token for token in BACKTICKED_RE.findall(text)
            if TICKET_NAME_RE.match(token.replace("\\", "/").rsplit("/", 1)[-1])]


def _resolves(root: Path, tickets: Path, path: str) -> bool:
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    return (root / path).is_file() or (tickets / "archive" / name).is_file()


def _count(findings: list[str]) -> str:
    if not findings:
        return "No findings."
    return f"{len(findings)} finding{'' if len(findings) == 1 else 's'}."


if __name__ == "__main__":
    sys.exit(main())
