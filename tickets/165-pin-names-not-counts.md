# Ticket 165: Pin Names, Not Counts

## Parent Spec

None. The Wave 26 retrospective (2026-12-21), proposal 2, accepted by the
maintainer. It finishes what Ticket 161 started.

## Type

AFK. Test tooling only: no skill, `stack/`, or `adapters/core/` change.

## What To Build

`tests/test_validator_compatibility.py` pins the repository's sizes as bare
numbers: `SKILL_COUNT`, `CATALOG_ENTRY_COUNT` and `FIXTURE_SCENARIO_COUNTS`.
Ticket 161 put each on a line of its own, meaning tickets that move the same
count would conflict. They don't when both make the same edit. In Wave 26,
Tickets 146 and 155 each added one skill, both moved `SKILL_COUNT` from 47 to
48, and git merged the identical lines silently to 48 when the answer was 49.
The handoff had already listed this "silent-count trap" from earlier waves,
and every merge needed a hand recount.

Pin the names instead of the numbers. Each pinned count becomes a sorted
collection of names, one per line: the implemented skills, the catalog
entries, and the fixture scenarios of each family. The numbers the
validator prints are then checked against the length of each collection.
Two tickets that each add a skill add two different lines, which git merges
correctly. A lost skill or fixture fails by name, not by an off-by-one count.

Keep `SHARED_POLICY_WORDS` and the over-threshold list as they are. A word
count can't be split into names, and two tickets moving it should conflict.
The over-threshold list is already a list.

## Recommended First Reads

- `tests/test_validator_compatibility.py`: the pins and the comment above
  them.
- `tickets/archive/161-quiet-fixture-writer-and-merge-friendly-lists.md`,
  for why the pins look as they do.
- `scripts/validation/reporting.py` and the validator modules, for where
  the printed counts come from.

## Acceptance Criteria

- [ ] Skills, catalog entries and each fixture family's scenarios are pinned
      as sorted names, one per line, and the asserted counts derive from them.
- [ ] Replaying Wave 26's case passes and is recorded in the ticket: two
      branches from one base, each adding a different skill to the pins,
      merge with no conflict to pins that pass. The old pins merged to a
      count of 48 where the validator printed 49.
- [ ] Removing one skill, or one fixture from a family, fails with that
      name in the message.
- [ ] The comment above the pins says how to update them, and the merge
      routine's "recompute every count" step is no longer needed.
- [ ] The three repo checks pass.

## Expected Proof

- The replayed merge (scratch worktree), the name-failure probes, and the
  repo checks.

## Blocked By

- None

## Scope Exclusions

- `SHARED_POLICY_WORDS` and the over-threshold list.
- Changing what the validator prints.
