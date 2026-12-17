"""Read and finalize the Unreleased section of a Keep a Changelog file.

Two commands, for the release-versioning skill:

- `propose` reads the Unreleased entries and proposes the version bump they
  imply. An entry marked breaking (`- **Breaking:** ...` or `- BREAKING: ...`)
  or listed under `### Removed` proposes major; any other entry under Added,
  Changed, Deprecated, or a heading the format does not name, proposes minor;
  entries only under Fixed or Security propose patch. Whether a change really
  breaks users stays the agent's judgment: the proposal is an input to it.
- `finalize` moves the Unreleased entries under a new version heading with
  the date it is given, leaves an empty Unreleased heading, and updates the
  compare links at the foot of the file when they follow the
  `.../compare/<from>...HEAD` form. It is a dry run unless `--write` is
  given, and refuses a version the file already has, so rerunning it on its
  own output changes nothing.

Output is plain text in UTF-8 with LF line endings and no timestamps: the
date is an argument. A written file keeps the line endings it had.
Exit codes: 0 for a proposal or a finalized (or planned) section; 1 for a
finding: no Unreleased section or entries, a version not above the latest
release, or a version the file already has; 2 for misuse.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# `## [1.2.0] - 2026-01-01`, `## 1.2.0`, `## [Unreleased]` or `## Unreleased`.
RELEASE_HEADING_RE = re.compile(r"^##\s+\[?([^\]\s]+)\]?(?:\s|$)")
SECTION_RE = re.compile(r"^###\s+(.+?)\s*$")
ENTRY_RE = re.compile(r"^[-*]\s+\S")
BREAKING_RE = re.compile(r"^[-*]\s+(?:\*\*)?breaking\b", re.IGNORECASE)
LINK_RE = re.compile(r"^\[[^\]]+\]:\s")
UNRELEASED_LINK_RE = re.compile(r"^(\[unreleased\]:\s*)(\S*/compare/)(\S+?)\.\.\.HEAD\s*$",
                                re.IGNORECASE)

PATCH_SECTIONS = ("Fixed", "Security")
REASONS = {
    "major": "an entry is marked breaking or sits under Removed.",
    "minor": "an entry adds, changes or deprecates something, and none is breaking.",
    "patch": "every entry is under Fixed or Security.",
}


class Misuse(Exception):
    """A problem with the arguments or the file itself (exit 2), not a finding."""


class Changelog:
    """A changelog file's lines, with its Unreleased section located.

    `unreleased` is the index of the Unreleased heading, or None; its body
    runs to `body_end`, the next release heading or the first link
    definition, so a first release's entries stop above the link block.
    """

    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise Misuse(f"{path.as_posix()} is not a file")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise Misuse(f"{path.as_posix()} is not UTF-8 text") from exc
        self.path = path
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.lines = text.splitlines()
        self.unreleased = next(
            (i for i, line in enumerate(self.lines)
             if (m := RELEASE_HEADING_RE.match(line)) and m.group(1).lower() == "unreleased"),
            None)
        start = len(self.lines) if self.unreleased is None else self.unreleased + 1
        self.body_end = next(
            (i for i in range(start, len(self.lines))
             if self.lines[i].startswith("## ") or LINK_RE.match(self.lines[i])),
            len(self.lines))
        # Released versions, newest first as the format orders them.
        self.releases = [m.group(1) for line in self.lines
                         if (m := RELEASE_HEADING_RE.match(line)) and VERSION_RE.match(m.group(1))]

    @property
    def latest(self) -> str | None:
        return self.releases[0] if self.releases else None

    def entries(self) -> dict[str, list[str]]:
        """The Unreleased entries by section heading, in file order; an entry
        above every section heading is filed under `Other`."""

        sections: dict[str, list[str]] = {}
        if self.unreleased is None:
            return sections
        section = "Other"
        for line in self.lines[self.unreleased + 1:self.body_end]:
            if (m := SECTION_RE.match(line)):
                section = m.group(1)
            elif ENTRY_RE.match(line):
                sections.setdefault(section, []).append(line)
        return sections


def version_key(version: str) -> tuple[int, int, int]:
    """MAJOR, MINOR and PATCH of a version `VERSION_RE` accepts."""

    m = VERSION_RE.match(version)
    if not m:
        raise ValueError(f"not a version: {version!r}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def precedence(version: str) -> tuple:
    """A sort key that orders versions as Semantic Versioning does: a
    pre-release (`1.0.0-rc.1`) comes before its release (`1.0.0`), its dot
    parts compare numerically when numeric (`rc.2` before `rc.10`) and as
    text otherwise, numbers before text, and fewer parts first. Build
    metadata (`+build.5`) does not count."""

    pre_release = VERSION_RE.match(version).group(4)
    if pre_release is None:
        return (*version_key(version), 1, ())
    parts = tuple((0, int(part), "") if part.isdigit() else (1, 0, part)
                  for part in pre_release.split("."))
    return (*version_key(version), 0, parts)


def propose(changelog: Changelog) -> tuple[list[str], int]:
    """The proposal's report lines and exit code."""

    out = [f"Latest release: {changelog.latest or 'none'}"]
    if changelog.unreleased is None:
        return out + [f"{changelog.path.as_posix()} has no Unreleased section."], 1
    entries = changelog.entries()
    if not entries:
        return out + ["Unreleased has no entries, so there is nothing to release."], 1

    breaking = len(entries.get("Removed", [])) + sum(
        1 for name, lines in entries.items() if name != "Removed"
        for line in lines if BREAKING_RE.match(line))
    if breaking:
        bump = "major"
    elif any(name not in PATCH_SECTIONS for name in entries):
        bump = "minor"
    else:
        bump = "patch"

    major, minor, patch = version_key(changelog.latest) if changelog.latest else (0, 0, 0)
    note = None
    if changelog.latest is None:
        note = ("Note: no release yet; choose 1.0.0 instead when the first release declares a "
                "stable interface.")
    if bump == "major" and major == 0:
        # Semantic versioning lets 0.x change anything; the common practice,
        # and the one proposed, is a minor bump until the interface is stable.
        version = f"0.{minor + 1}.0"
        note = note or ("Note: before 1.0.0 a breaking change bumps the minor version; choose "
                        "1.0.0 instead when the project declares its interface stable.")
    elif bump == "major":
        version = f"{major + 1}.0.0"
    elif bump == "minor":
        version = f"{major}.{minor + 1}.0"
    else:
        version = f"{major}.{minor}.{patch + 1}"

    counts = ", ".join(f"{name} {len(lines)}" for name, lines in entries.items())
    out += [
        f"Unreleased entries: {counts}",
        f"Breaking entries: {breaking}",
        f"Proposed bump: {bump}",
        f"Proposed version: {version}",
        f"Reason: {REASONS[bump]}",
    ]
    return out + ([note] if note else []), 0


def finalize(changelog: Changelog, version: str, date: str, write: bool) -> tuple[list[str], int]:
    """Move the Unreleased entries under `version` and `date`, writing the
    file only when `write`; the report lines and exit code."""

    if not VERSION_RE.match(version):
        raise Misuse(f"--version {version!r} is not MAJOR.MINOR.PATCH")
    if not DATE_RE.match(date):
        raise Misuse(f"--date {date!r} is not YYYY-MM-DD")
    name = changelog.path.as_posix()
    if version in changelog.releases:
        return [f"{name} already has a section for {version}; nothing changed."], 1
    if changelog.latest and precedence(version) <= precedence(changelog.latest):
        return [f"{version} is not above the latest release, {changelog.latest}; "
                "nothing changed."], 1
    if changelog.unreleased is None:
        return [f"{name} has no Unreleased section; nothing changed."], 1
    count = sum(len(lines) for lines in changelog.entries().values())
    if not count:
        return [f"Unreleased has no entries in {name}; nothing changed."], 1

    # The Unreleased heading stays, empty; the body moves under the new heading.
    lines = changelog.lines
    body = lines[changelog.unreleased + 1:changelog.body_end]
    while body and not body[0].strip():
        body.pop(0)
    while body and not body[-1].strip():
        body.pop()
    heading = f"## [{version}] - {date}"
    rest = lines[changelog.body_end:]
    new = lines[:changelog.unreleased + 1] + ["", heading, ""] + body + ([""] if rest else []) + rest
    new, links = _update_links(new, version)

    moved = f"{count} {'entry' if count == 1 else 'entries'} out of Unreleased."
    if write:
        changelog.path.write_bytes(
            (changelog.newline.join(new) + changelog.newline).encode("utf-8"))
        out = [f"Updated {name}.", f"Added: {heading}", f"Moved {moved}"]
        out += [f"Updated links: {', '.join(links)}"] if links else []
    else:
        out = [f"Dry run: {name} is unchanged. Rerun with --write to apply.",
               f"Would add: {heading}", f"Would move {moved}"]
        out += [f"Would update links: {', '.join(links)}"] if links else []
    return out, 0


def _update_links(lines: list[str], version: str) -> tuple[list[str], list[str]]:
    """Point the Unreleased compare link at the new tag and add one for the
    new version, keeping the tag prefix (`v` or none) the old link used. The
    labels of the links changed are returned with the lines."""

    for i, line in enumerate(lines):
        m = UNRELEASED_LINK_RE.match(line)
        if not m:
            continue
        label, base, previous = m.groups()
        tag = ("v" if previous.startswith("v") else "") + version
        updated = lines[:i] + [f"{label}{base}{tag}...HEAD",
                               f"[{version}]: {base}{previous}...{tag}"] + lines[i + 1:]
        return updated, ["[Unreleased]", f"[{version}]"]
    return lines, []


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Propose a version bump from a changelog's Unreleased entries, or "
                    "finalize them under a version (a dry run unless --write).")
    commands = parser.add_subparsers(dest="command", required=True)
    for command, text in (("propose", "propose the bump the Unreleased entries imply"),
                          ("finalize", "move the Unreleased entries under a new version")):
        sub = commands.add_parser(command, help=text, description=text)
        sub.add_argument("--changelog", default="CHANGELOG.md",
                         help="the changelog file (default: CHANGELOG.md)")
        if command == "finalize":
            sub.add_argument("--version", required=True, help="the new version, MAJOR.MINOR.PATCH")
            sub.add_argument("--date", required=True, help="the release date, YYYY-MM-DD")
            sub.add_argument("--write", action="store_true",
                             help="change the file; without it, only report the plan")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        changelog = Changelog(Path(args.changelog))
        if args.command == "propose":
            out, code = propose(changelog)
        else:
            out, code = finalize(changelog, args.version, args.date, args.write)
    except Misuse as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print("\n".join(out))
    return code


if __name__ == "__main__":
    sys.exit(main())
