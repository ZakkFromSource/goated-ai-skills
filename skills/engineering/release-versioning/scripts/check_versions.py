"""Check the version fields a project lists against a release tag.

For the release-versioning skill: before tagging (or after, to confirm),
each file the project lists as carrying the release's version must name the
version the tag names. The tag is given as an argument, so the check reads
no Git state and gives the same answer on every machine.

A file's version is read by its kind:

- `.json`: the top-level `version` string (package or plugin manifests);
- `.toml`: `version` under `[project]`, `[package]` or `[tool.poetry]`, or at
  the top level;
- any other text file: the first `version: x`, `version = "x"` or
  `__version__ = "x"` line.

A component that ships on its own keeps its own version and is not listed.
Output lists each file in the order given, as `match`, `mismatch` or
`missing`, in UTF-8 with LF line endings. Exit codes: 0 when every field
matches, 1 when one does not or cannot be read, 2 for misuse, such as a tag
that names no MAJOR.MINOR.PATCH version.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
TEXT_VERSION_RE = re.compile(
    r"""^\s*(?:__version__|["']?version["']?)\s*[:=]\s*["']?([^"'\s,]+)""", re.MULTILINE)
TOML_TABLES = (("project",), ("package",), ("tool", "poetry"), ())


def tag_version(tag: str) -> str | None:
    """The version a tag names: the tag itself, or after a leading `v`."""

    version = tag[1:] if tag[:1] in ("v", "V") else tag
    return version if VERSION_RE.match(version) else None


def read_version(path: Path) -> tuple[str | None, str]:
    """The version a file declares, or None with the reason it has none."""

    if not path.is_file():
        return None, "no such file"
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None, "not UTF-8 text"
    try:
        if path.suffix == ".json":
            data = json.loads(text)
            found = data.get("version") if isinstance(data, dict) else None
        elif path.suffix == ".toml":
            found = _toml_version(tomllib.loads(text))
        else:
            m = TEXT_VERSION_RE.search(text)
            found = m.group(1) if m else None
    except (json.JSONDecodeError, tomllib.TOMLDecodeError):
        return None, f"not valid {path.suffix[1:].upper()}"
    if isinstance(found, str):
        return found, ""
    return None, "no version field"


def _toml_version(data: dict) -> object:
    for table in TOML_TABLES:
        node: object = data
        for key in table:
            node = node.get(key) if isinstance(node, dict) else None
        if isinstance(node, dict) and "version" in node:
            return node["version"]
    return None


def check(tag: str, files: list[str]) -> tuple[list[str], int]:
    """The report lines and exit code for `files` against `tag`."""

    version = tag_version(tag)
    out = [f"Tag {tag} names version {version}."]
    failures = 0
    for name in files:
        found, why = read_version(Path(name))
        if found is None:
            out.append(f"{'missing':<9} {name}: {why}")
        elif found == version:
            out.append(f"{'match':<9} {name}: {found}")
        else:
            out.append(f"{'mismatch':<9} {name}: {found}")
        failures += found != version
    if failures:
        out.append(f"{failures} of {len(files)} version fields do not match the tag.")
    else:
        out.append(f"All {len(files)} version fields match the tag.")
    return out, 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(
        description="Check that each listed file's version field matches a release tag.")
    parser.add_argument("--tag", required=True, help="the release tag, such as v1.2.0")
    parser.add_argument("files", nargs="+", help="files whose version field the release sets")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    if tag_version(args.tag) is None:
        print(f"error: tag {args.tag!r} names no MAJOR.MINOR.PATCH version", file=sys.stderr)
        return 2
    out, code = check(args.tag, args.files)
    print("\n".join(out))
    return code


if __name__ == "__main__":
    sys.exit(main())
