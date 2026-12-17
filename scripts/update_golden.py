"""Rewrite the expected outputs of skill scripts' golden cases.

This is the one deliberate way an expected output changes (deterministic
skills spec, R2): the unit tests only compare, and CI never runs this. Name
the scripts to update by skill, or by `<skill>/<script path>`; review the
golden diff before committing it.

Exit codes: 0 when every named case was rewritten, 1 when a case could not
be (such as a dry-run case that changed files), 2 for misuse.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__:
    from .validation.golden import run_golden
else:
    from validation.golden import run_golden


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Rewrite golden expected outputs for the named skill scripts."
    )
    parser.add_argument(
        "scripts", nargs="+",
        help="A skill name, for all its scripts, or <skill>/<script path>.",
    )
    parser.add_argument(
        "--repo", type=Path, default=Path(__file__).resolve().parents[1],
        help="Repository root. Defaults to this script's repo.",
    )
    args = parser.parse_args()
    repo = args.repo.expanduser().resolve()
    names = set(args.scripts)

    results = run_golden(repo, only=names, update=True)
    matched = {result.case.split(":", 1)[0] for result in results}
    unknown = sorted(
        name for name in names
        if name not in matched and not any(case.startswith(f"{name}/") for case in matched)
    )
    if unknown:
        print(f"no registered script with golden cases: {', '.join(unknown)}", file=sys.stderr)
        return 2

    failed = False
    for result in results:
        if result.skipped:
            print(f"skipped {result.case}: {result.skipped}")
        elif result.problems:
            failed = True
            print(f"not updated {result.case}: {'; '.join(result.problems)}")
        else:
            print(f"updated {result.case}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
