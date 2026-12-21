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

- [x] Skills, catalog entries and each fixture family's scenarios are pinned
      as sorted names, one per line, and the asserted counts derive from them.
- [x] Replaying Wave 26's case passes and is recorded in the ticket: two
      branches from one base, each adding a different skill to the pins,
      merge with no conflict to pins that pass. The old pins merged to a
      count of 48 where the validator printed 49.
- [x] Removing one skill, or one fixture from a family, fails with that
      name in the message.
- [x] The comment above the pins says how to update them, and the merge
      routine's "recompute every count" step is no longer needed.
- [x] The three repo checks pass.

## Expected Proof

- The replayed merge (scratch worktree), the name-failure probes, and the
  repo checks.

## Evidence

Recorded on 2026-12-21, in a scratch worktree removed afterwards. Each probe
ran `python -m unittest tests.test_validator_compatibility`.

1. **Pins.** `SKILL_NAMES`, `CATALOG_ENTRY_NAMES` and
   `FIXTURE_SCENARIO_NAMES` hold the names. The expected output and the count
   assertions use the length of each list. Swapping two pinned names fails
   with `pinned names must be sorted, each listed once`.
2. **Wave 26 replay, new pins.** From a base without `quality-gates` and
   `code-migrations` in the pins, branch A added the first to both name lists
   and branch B the second. B merged A with no conflict, the merged file
   equalled this ticket's, and all 36 tests passed.
3. **Wave 26 replay, old pins** (`44e89f1`, base set to 47). Both branches
   moved the two counts to 48. Git merged them cleanly to 48, the validator
   printed 49, and three tests failed with `49 != 48` or the same difference
   in the printed output.
4. **Name failures**, each from the unchanged tree:
   - removed the `caveman` skill folder:
     `implemented skills: pinned but missing ['caveman']`;
   - removed its registry entry:
     `catalog entries: pinned but missing ['caveman']`;
   - removed `routing/prose-deslop.yaml`:
     `Adaptive routing fixtures: pinned but missing ['prose-deslop']`;
   - added `markers/zz-extra.yaml`:
     `Marker-line fixtures: ... found but not pinned ['zz-extra']`.
5. **Merge routine.** Skill, catalog and fixture counts need no recount after
   a merge. Two additions that sort side by side still conflict, and both
   lines are kept. `SHARED_POLICY_WORDS` still needs a check against the
   validator: two tickets that move it to the same number merge silently.
6. **Repo checks.** `scripts/validate_skills.py` and
   `scripts/compare_v1_v2_context.py` exited 0. The full suite ran 1,673
   tests: OK, 3 skipped.

## Hook-System Decision

None. Only a repository test changes: no skill, trigger, gate, route or
script step.

## Blocked By

- None

## Scope Exclusions

- `SHARED_POLICY_WORDS` and the over-threshold list.
- Changing what the validator prints.
