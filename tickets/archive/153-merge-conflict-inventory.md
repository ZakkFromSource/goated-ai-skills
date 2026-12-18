# Ticket 153: Merge-Conflict Inventory

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R6, the conflict-inventory
row, R7; AC7, AC9, AC11, AC12)

## Type

AFK. Decision D8 (the maintainer, 2026-11-30).

## What To Build

`resolving-merge-conflicts` becomes a `hybrid` skill with a read-only
`goated`-tier script that lists each conflicted file and hunk during a
merge, rebase, cherry-pick or revert, with the commits and subjects on both
sides. The skill's trace-to-intent step starts from that inventory; resolving
stays judgment. The workflow names the script step and its fallback.

Record the enforcement decision: advisory (R7).

## Recommended First Reads

- The parent spec: R6.
- `skills/engineering/resolving-merge-conflicts/SKILL.md` and its
  references.
- `stack/fixtures/merge-conflicts/` and `scripts/validation/merge_conflicts.py`.

## Acceptance Criteria

- [ ] The script is registered with golden cases built from a fixture
      repository in conflict, for at least a merge and a rebase.
- [ ] The script changes nothing in the repository it reads.
- [ ] The enforcement decision is recorded; the skill stays under the soft
      line cap; the three repo checks pass.

## Expected Proof

- Golden cases and the repo checks.

## Enforcement Decision

Advisory, with no gate change (spec R7, ADR 0006). `resolving-merge-conflicts`
names its script step and fallback in step 1 of its workflow, and Ticket
154's usage-log `script` entry will show whether it ran. Hook support under
`AGENTS.md`: none. The skill's triggers, router gate, and place in routes are
unchanged; its registry entry gains `kind: hybrid` and `scripts`, fields the
core's reader skips. The script only reads, so no write gate or closeout item
applies, and its existing reference entry stays advisory. No gate, notice,
closeout item, or reference signal is added, so
`stack/enforcement-contract.md` and the conformance scenarios are unchanged.

## Fixture Repositories

A golden case cannot hold a folder named `.git`, so each case's input keeps
its repository's Git directory as `git-dir/` and passes `--git-dir git-dir`.
`tests/merge_conflict_repos.py` builds those repositories with fixed authors
and dates, so their hashes repeat on every machine; run it to rebuild the
inputs, and `scripts/update_golden.py` to change an expected output.
`tests/test_merge_conflict_inventory.py` checks that a fresh build gives the
stored output, that a `.git` and a `git-dir` read the same, and that the
script leaves every file of the repository it reads unchanged.

## Blocked By

- `tickets/150-script-foundation.md`

## Scope Exclusions

- Choosing or applying resolutions, staging, or continuing the Git
  operation.
