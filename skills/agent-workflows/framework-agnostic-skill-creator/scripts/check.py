"""Read-only check of skill folders against GOATED's lean skill schema.

Run it on a SKILL.md, a skill folder, or a folder holding skills:

    python scripts/check.py <path> [<path> ...] [--json]

It reports, for each SKILL.md it finds:

- frontmatter: present, closed, a mapping; only `name`, `description` and
  `metadata`, plus `license` and `compatibility`, which it notes for review;
  `name` and `description` non-empty strings; `metadata` holding only
  `goated-category`, one of the public categories, and matching the folder
  above the skill when that folder is named for a category;
- body sections: `## Dependencies` and `## Output Contract`;
- links: every relative Markdown link points at a file or folder that exists.

These rules are a subset of the GOATED source repo's skill validator, with
the same messages, so a project without that repo can check its skills. It
reads frontmatter with a small YAML reader for the forms skills use (plain
and quoted scalars, also over several lines; `|` and `>` blocks; nested
mappings; lists of scalars) and reports any other form, such as a flow
collection or a `>` block with more-indented lines, as a parse error. It
never writes a file.

Output is stable on every machine: paths relative to the working directory
(absolute when there is no relative form, as across Windows drives), sorted,
UTF-8 with LF line endings. Exit codes: 0 with no findings (notes allowed),
1 with findings, 2 for misuse, such as a path that does not exist or holds
no SKILL.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

PUBLIC_CATEGORIES = {"agent-workflows", "engineering", "productivity"}
REQUIRED_SECTIONS = ("## Dependencies", "## Output Contract")
REQUIRED_KEYS = {"name", "description", "metadata"}
REVIEW_KEYS = {"license", "compatibility"}
BANNED_KEYS = {"category", "classification", "status", "triggers", "outputs", "depends_on", "adapters"}
VSCODE_ONLY_KEYS = {"argument-hint", "user-invocable", "disable-model-invocation", "context"}
EXPERIMENTAL_KEYS = {"allowed-tools"}
SKIPPED_DIRS = {".git", ".hg", ".svn", "node_modules", ".venv", "venv", "__pycache__"}

HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
LINK_RE = re.compile(r"!?\[[^\]]+\]\(([^)]+)\)")
KEY_RE = re.compile(r"^([^\s#'\"\[\]{},&*!|>%@`-][^:#]*?|-[^\s:#][^:#]*?)\s*:(?:\s+(.*))?$")
# YAML 1.1 scalars that PyYAML, which the repo validator uses, turns into
# other types; a skill must quote them to keep them strings.
NULL_RE = re.compile(r"^(?:~|null|Null|NULL)?$")
BOOL_RE = re.compile(r"^(?:yes|Yes|YES|no|No|NO|true|True|TRUE|false|False|FALSE|on|On|ON|off|Off|OFF)$")
INT_RE = re.compile(r"^[-+]?(?:0|[1-9][0-9_]*)$")
FLOAT_RE = re.compile(r"^[-+]?(?:[0-9][0-9_]*)?\.[0-9_]*(?:[eE][-+][0-9]+)?$")
TRUE_WORDS = {"yes", "true", "on"}


class FrontmatterError(ValueError):
    """Frontmatter text this check's YAML reader cannot read."""


def parse_frontmatter_yaml(text: str) -> object:
    """Read frontmatter `text` as YAML would, for the forms skills use.

    Plain and quoted scalars may run onto later lines, folded with spaces as
    YAML folds them. Raises `FrontmatterError` for any other form, such as a
    flow collection, an anchor, or a `>` block with more-indented lines."""

    raw = text.split("\n")
    lines = [
        (len(line) - len(line.lstrip(" ")), line.strip(), number)
        for number, line in enumerate(raw, start=1)
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if not lines:
        return None
    if "\t" in text:
        raise FrontmatterError("tabs are not allowed for indentation")
    if _is_entry(lines[0][1]):
        value, rest = _block(lines, lines[0][0], raw)
    else:
        # A document that is one scalar: YAML reads it, and the caller
        # reports that frontmatter must be a mapping.
        value, rest = _flow_scalar(lines[0][1], lines[0][2], lines[1:], lines[0][0] - 1, raw)
    if rest:
        raise FrontmatterError(f"line {rest[0][2]}: unexpected indentation")
    return value


def _is_entry(content: str) -> bool:
    """Whether a line starts a mapping entry or a list item."""

    return bool(KEY_RE.match(content)) or content.startswith("- ") or content == "-"


def _block(lines, indent, raw):
    """Read a mapping or list at `indent`; return it and the lines after it."""

    if lines[0][1].startswith("- ") or lines[0][1] == "-":
        items = []
        while lines and lines[0][0] == indent and (lines[0][1].startswith("- ") or lines[0][1] == "-"):
            item, lines = _flow_scalar(lines[0][1][1:].strip(), lines[0][2], lines[1:], indent, raw)
            items.append(item)
        return items, lines
    mapping: dict[str, object] = {}
    while lines and lines[0][0] == indent:
        _, content, number = lines[0]
        match = KEY_RE.match(content)
        if not match:
            raise FrontmatterError(f"line {number}: expected a 'key: value' line")
        key, value = match.group(1).strip(), (match.group(2) or "").strip()
        lines = lines[1:]
        if value[:1] in {"|", ">"}:
            mapping[key], lines = _block_scalar(value, number, lines, indent, raw)
        elif value:
            mapping[key], lines = _flow_scalar(value, number, lines, indent, raw)
        elif lines and lines[0][0] > indent and not _is_entry(lines[0][1]):
            # A plain scalar that starts on the line after its key.
            mapping[key], lines = _flow_scalar("", number, lines, indent, raw)
        elif lines and lines[0][0] > indent:
            mapping[key], lines = _block(lines, lines[0][0], raw)
        elif lines and lines[0][0] == indent and lines[0][1].startswith("- "):
            mapping[key], lines = _block(lines, indent, raw)
        else:
            mapping[key] = None
    return mapping, lines


def _block_scalar(header, number, lines, indent, raw):
    """Read a `|` or `>` block scalar with optional `-` or `+` chomping."""

    if header not in {"|", ">", "|-", ">-", "|+", ">+"}:
        raise FrontmatterError(f"line {number}: unsupported block scalar header {header!r}")
    body = []
    while lines and lines[0][0] > indent:
        body.append(lines[0])
        lines = lines[1:]
    # YAML keeps a final line break only when one follows the block's text.
    broken = bool(body) and body[-1][2] < len(raw)
    if not body:
        text = ""
    else:
        first, last = body[0][2], body[-1][2]
        width = body[0][0]
        chunk = [line[width:] for line in raw[first - 1:last]]
        if header[0] == "|":
            text = "\n".join(chunk)
        elif any(line[0] > width for line in body):
            # YAML keeps more-indented lines of a folded block unfolded;
            # skills do not need that, so this reader does not copy it.
            raise FrontmatterError(f"line {number}: unsupported '>' block with more-indented lines")
        else:
            text = _fold([line.strip() for line in chunk])
    chomp = header[1:]
    if chomp == "-":
        return text, lines
    return (text + "\n") if broken else text, lines


def _flow_scalar(first, number, lines, indent, raw):
    """Read a plain or quoted scalar that starts with `first` on line `number`
    and may continue on later lines; return it and the lines after it."""

    quote = first[:1] if first[:1] in {"'", '"'} else None
    parts, last = [first.rstrip()], number
    if quote:
        while _quote_end(_fold(parts), quote) is None:
            if last >= len(raw):
                kind = "single" if quote == "'" else "double"
                raise FrontmatterError(f"line {number}: unterminated {kind}-quoted string")
            parts.append(raw[last].strip())
            last += 1
    else:
        # Plain continuation: blank lines, or lines indented past the key.
        # A comment ends the scalar, so a line indented after one is an error.
        taken = []
        for line in raw[number:] if not re.search(r"\s#", first) else []:
            stripped = line.strip()
            if stripped and (len(line) - len(line.lstrip(" ")) <= indent or stripped.startswith("#")):
                break
            taken.append(stripped)
        while taken and not taken[-1]:
            taken.pop()
        parts += taken
        last += len(taken)
        if not parts[0]:
            parts = parts[1:]
    rest = [line for line in lines if line[2] > last]
    text = _fold(parts)
    if not quote:
        return _scalar(text, number), rest
    end = _quote_end(text, quote)
    if text[end + 1:].strip() and not re.match(r"\s+#", text[end + 1:]):
        raise FrontmatterError(f"line {number}: text after a quoted string")
    quoted = text[:end + 1]
    if quote == "'":
        return quoted[1:-1].replace("''", "'"), rest
    try:
        return json.loads(quoted.replace("\n", "\\n")), rest
    except ValueError as exc:
        raise FrontmatterError(f"line {number}: unsupported escape in a double-quoted string") from exc


def _fold(parts: list[str]) -> str:
    """Join scalar lines as YAML folds them: a space between lines, and one
    line break for each blank line."""

    text, blanks = parts[0], 0
    for part in parts[1:]:
        if not part:
            blanks += 1
            continue
        text += ("\n" * blanks if blanks else " ") + part
        blanks = 0
    return text


def _quote_end(text: str, quote: str) -> int | None:
    """The index of the quote closing the string `text` opens, or None."""

    index = 1
    while index < len(text):
        char = text[index]
        if quote == '"' and char == "\\":
            index += 2
            continue
        if char == quote:
            if quote == "'" and text[index + 1:index + 2] == "'":
                index += 2
                continue
            return index
        index += 1
    return None


def _scalar(value: str, number: int) -> object:
    """Resolve a plain scalar to the type YAML 1.1 gives it."""

    if value[:1] in {"[", "{", "&", "*", "!", "@", "`", "%"}:
        raise FrontmatterError(f"line {number}: unsupported YAML form {value[:1]!r}")
    value = re.split(r"\s+#", value, maxsplit=1)[0].rstrip()
    if ": " in value or value.endswith(":"):
        raise FrontmatterError(f"line {number}: mapping values are not allowed here")
    if NULL_RE.match(value):
        return None
    if BOOL_RE.match(value):
        return value.lower() in TRUE_WORDS
    if INT_RE.match(value):
        return int(value.replace("_", ""))
    if FLOAT_RE.match(value) and value not in {".", "-.", "+."}:
        return float(value.replace("_", ""))
    return value


class Report:
    """Findings and review notes, each a (path, line, message) triple."""

    def __init__(self) -> None:
        self.findings: list[tuple[str, int | None, str]] = []
        self.notes: list[tuple[str, int | None, str]] = []


def check_skill(path: Path, label: str, report: Report) -> None:
    """Add the findings for one SKILL.md at `path`, shown as `label`."""

    text = path.read_text(encoding="utf-8", errors="replace")
    frontmatter, body = _split(text, label, report)
    if frontmatter is not None:
        _check_frontmatter(path, label, frontmatter, report)
    headings = {f"## {match.group(1).strip()}" for match in HEADING_RE.finditer(body)}
    for section in REQUIRED_SECTIONS:
        if section not in headings:
            report.findings.append((label, None, f"missing required body section: {section}"))
    _check_links(path, label, text, report)


def _split(text: str, label: str, report: Report) -> tuple[dict | None, str]:
    lines = text.splitlines()
    if not lines or lines[0].lstrip("﻿").strip() != "---":
        report.findings.append((label, None, "missing YAML frontmatter"))
        return None, text
    end = next((index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"), None)
    if end is None:
        report.findings.append((label, None, "unterminated YAML frontmatter"))
        return None, text
    body = "\n".join(lines[end + 1:])
    try:
        loaded = parse_frontmatter_yaml("\n".join(lines[1:end]))
    except FrontmatterError as exc:
        report.findings.append((label, None, f"frontmatter YAML parse error: {exc}"))
        return None, body
    if not isinstance(loaded, dict):
        report.findings.append((label, None, "frontmatter must be a mapping"))
        return None, body
    return loaded, body


def _check_frontmatter(path: Path, label: str, frontmatter: dict, report: Report) -> None:
    add = lambda message: report.findings.append((label, None, message))
    keys = set(frontmatter)
    for key in sorted(keys & BANNED_KEYS):
        add(f"banned GOATED legacy frontmatter key: {key}")
    for key in sorted(keys & VSCODE_ONLY_KEYS):
        add(f"VS Code-only frontmatter key is not allowed: {key}")
    for key in sorted(keys & EXPERIMENTAL_KEYS):
        add(f"experimental frontmatter key is not allowed: {key}")
    allowed = REQUIRED_KEYS | REVIEW_KEYS | BANNED_KEYS | VSCODE_ONLY_KEYS | EXPERIMENTAL_KEYS
    for key in sorted(keys - allowed):
        add(f"unexpected frontmatter key: {key}")
    for key in sorted(keys & REVIEW_KEYS):
        report.notes.append((label, None, f"optional frontmatter key requires human review: {key}"))
    for key in ("name", "description"):
        value = frontmatter.get(key)
        if not isinstance(value, str) or not value.strip():
            add(f"frontmatter {key!r} must be a non-empty string")

    metadata = frontmatter.get("metadata")
    if not isinstance(metadata, dict):
        add("frontmatter 'metadata' must be a mapping")
        return
    for key in sorted(set(metadata) - {"goated-category"}):
        add(f"metadata contains unexpected key: {key}")
    category = metadata.get("goated-category")
    folder = path.parent.parent.name
    if not isinstance(category, str) or not category.strip():
        add("metadata.goated-category must be a non-empty string")
    elif category not in PUBLIC_CATEGORIES:
        add(f"metadata.goated-category {category!r} is not one of {sorted(PUBLIC_CATEGORIES)}")
    elif folder in PUBLIC_CATEGORIES and category != folder:
        # Only a category-named parent is checked: frameworks lay skills out
        # in many ways, and the repo validator always uses category folders.
        add(f"metadata.goated-category {category!r} must match category folder {folder!r}")


def _check_links(path: Path, label: str, text: str, report: Report) -> None:
    for match in LINK_RE.finditer(text):
        target = match.group(1).strip()
        if target.startswith("<") and ">" in target:
            target = target[1:target.find(">")]
        else:
            target = target.split()[0] if target.split() else ""
        target = unquote(target.strip())
        if not target or target.startswith(("#", "//")) or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
            continue
        local = target.split("#", 1)[0].split("?", 1)[0]
        if not local or Path(local).is_absolute():
            continue
        if not (path.parent / local).resolve().exists():
            line = text.count("\n", 0, match.start()) + 1
            report.findings.append((label, line, f"relative Markdown link target does not exist: {target}"))


def find_skill_files(target: Path) -> list[Path]:
    """The SKILL.md files a path names: itself, its own, or those below it."""

    if target.is_file():
        return [target]
    if (target / "SKILL.md").is_file():
        return [target / "SKILL.md"]
    found = []
    for dirpath, dirnames, filenames in os.walk(target):
        dirnames[:] = sorted(name for name in dirnames if name not in SKIPPED_DIRS)
        if "SKILL.md" in filenames:
            found.append(Path(dirpath) / "SKILL.md")
    return found


def display_path(path: Path) -> str:
    """`path` relative to the working directory, or absolute when it has no
    relative form, such as a path on another Windows drive."""

    resolved = path.resolve()
    try:
        return Path(os.path.relpath(resolved, Path.cwd().resolve())).as_posix()
    except ValueError:
        return resolved.as_posix()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check skills' frontmatter, required sections and relative links. Read-only."
    )
    parser.add_argument("paths", nargs="+", help="A SKILL.md, a skill folder, or a folder holding skills.")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of plain text.")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")

    skill_files: set[Path] = set()
    for raw in args.paths:
        target = Path(raw)
        if not target.exists():
            print(f"path does not exist: {raw}", file=sys.stderr)
            return 2
        found = find_skill_files(target)
        if not found:
            print(f"no SKILL.md found under: {raw}", file=sys.stderr)
            return 2
        skill_files.update(found)

    report = Report()
    for path in sorted(skill_files, key=display_path):
        check_skill(path, display_path(path), report)

    if args.json:
        shape = lambda items: [{"path": p, "line": n, "message": m} for p, n, m in items]
        print(json.dumps(
            {"skills": len(skill_files), "findings": shape(report.findings), "notes": shape(report.notes)},
            indent=2,
        ))
    else:
        for path, line, message in report.findings:
            print(f"{path if line is None else f'{path}:{line}'}: {message}")
        for path, _, message in report.notes:
            print(f"note: {path}: {message}")
        count = lambda n, word: f"{n} {word}" + ("" if n == 1 else "s")
        summary = count(len(report.findings), "finding") if report.findings else "no findings"
        notes = f", {count(len(report.notes), 'note')}" if report.notes else ""
        print(f"Checked {count(len(skill_files), 'skill')}: {summary}{notes}.")
    return 1 if report.findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
