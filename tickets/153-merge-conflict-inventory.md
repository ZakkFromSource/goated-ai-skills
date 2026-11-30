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

## Blocked By

- `tickets/150-script-foundation.md`

## Scope Exclusions

- Choosing or applying resolutions, staging, or continuing the Git
  operation.
