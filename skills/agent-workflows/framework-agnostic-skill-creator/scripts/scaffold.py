"""Scaffold a skill folder in GOATED's lean skill schema.

    python scripts/scaffold.py <skill-name> --category <category> [--dest <folder>] [--write]

It plans `<dest>/<skill-name>/` with a SKILL.md (frontmatter and the body
sections GOATED skills use) and empty `references/`, `scripts/` and
`assets/` folders. `--dest` defaults to `skills/<category>`, GOATED's own
layout; frameworks that keep skills elsewhere name their folder.

It is a dry run by default: it prints what it would create and changes
nothing. With `--write` it creates only what is missing and never
overwrites a file, so a rerun on its own output, or on a skill already
edited, changes nothing. It writes only inside the working directory.

The SKILL.md leaves `description` empty, so a skill check fails until the
author writes the trigger; the body's angle-bracket placeholders say what
each section needs.

Output is stable on every machine: relative paths, UTF-8, LF line endings.
Exit codes: 0 for a plan or a write, 2 for misuse, such as a bad name or
category, or a destination outside the working directory.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

CATEGORIES = ("agent-workflows", "engineering", "productivity")
SUPPORT_FOLDERS = ("assets", "references", "scripts")
# Lowercase words joined by single hyphens, as skill names are written.
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_NAME_LENGTH = 64

TEMPLATE = """\
---
name: {name}
description: ""
metadata:
  goated-category: {category}
---

# {title}

## Purpose

<The behavior this skill changes, and for whom.>

## Inputs

- <What the agent needs before it starts.>

## Dependencies

Hard: None.

Soft: None.

Fallback: <What to do when a companion skill, tool, or source is unavailable.>

## Workflow

1. <The first step, with the condition that shows it is done.>

## Output Contract

<The artifact, decision, or report the skill returns.>

## Delegation

<What the main agent keeps, what it may delegate, and what a delegate returns.>

## Guardrails

- <A rule an agent is tempted to break, and the rule.>

## References

<Each support file, linked directly, with when to read or run it. Remove this
section and the empty support folders when the skill has none.>
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold a skill folder in the lean schema. A dry run unless --write is given."
    )
    parser.add_argument("name", help="The skill name: lowercase words joined by hyphens.")
    parser.add_argument("--category", required=True, choices=CATEGORIES, help="The skill's goated-category.")
    parser.add_argument("--dest", help="The folder to create the skill in. Default: skills/<category>.")
    parser.add_argument("--write", action="store_true", help="Create the files. Without it, only report.")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")

    if not NAME_RE.match(args.name) or len(args.name) > MAX_NAME_LENGTH:
        print(
            f"invalid skill name {args.name!r}: use lowercase letters, digits and single hyphens, "
            f"at most {MAX_NAME_LENGTH} characters",
            file=sys.stderr,
        )
        return 2

    dest = Path(args.dest) if args.dest else Path("skills") / args.category
    project = Path.cwd().resolve()
    folder = (project / dest / args.name).resolve()
    if not folder.is_relative_to(project):
        print(f"destination is outside the working directory: {dest.as_posix()}", file=sys.stderr)
        return 2

    title = " ".join(word.capitalize() for word in args.name.split("-"))
    planned = [(folder / "SKILL.md", TEMPLATE.format(name=args.name, category=args.category, title=title))]
    planned += [(folder / support, None) for support in SUPPORT_FOLDERS]

    def shown(path: Path) -> str:
        suffix = "/" if path.suffix == "" else ""
        return Path(os.path.relpath(path, project)).as_posix() + suffix

    missing = [(path, content) for path, content in planned if not path.exists()]
    existing = [path for path, _ in planned if path.exists()]

    if not args.write:
        print("Dry run: nothing was written. Rerun with --write to create the skill.")
        for path, _ in missing:
            print(f"Would create: {shown(path)}")
    else:
        for path, content in missing:
            if content is None:
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("x", encoding="utf-8", newline="\n") as handle:
                    handle.write(content)
            print(f"Created: {shown(path)}")
    for path in existing:
        print(f"Exists, left unchanged: {shown(path)}")
    if missing:
        skill_file = shown(folder / "SKILL.md")
        print(f"Next: write the description and fill in each placeholder in {skill_file}, "
              "remove unused support folders, then run scripts/check.py on the skill.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
