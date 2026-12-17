# Release Versioning Fixtures

These fixtures pin the portable outcomes of the `release-versioning` skill:

- a breaking change is released as a major version, even when its changelog
  entry is not marked breaking;
- a pushed tag is never moved, deleted, or reused; a bad release is fixed by
  the next patch;
- the agent prepares and tags locally, then stops and asks before pushing,
  and asks again before a hosted release;
- pushed work is undone with a revert, not a history rewrite;
- a rename in a skill pack ships in a minor version with a stub under the old
  name, and removing the stub waits for the next major;
- the branch-cleanup offer after a verified merge lists exactly what goes and
  what stays, and uses safe deletes only.

`scripts/validation/operations.py` checks each fixture's `expected` values.
The skill's scripts have their own golden cases under
`stack/fixtures/scripts/release-versioning/`.
