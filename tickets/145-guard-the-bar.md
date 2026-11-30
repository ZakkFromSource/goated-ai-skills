# Ticket 145: Guard The Bar

## Parent Spec

`docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4 rows one and
two, R7; AC4, AC5, AC8, AC11)

## Type

AFK. Decision D12 (the maintainer, 2026-11-30).

## What To Build

- **`standards-and-spec-review`** checks a diff for the five patterns of a
  weakened bar that R4 lists exactly: a lowered threshold or a check moved
  out of a stage; a test skipped, deleted or stripped of assertions; a new
  suppression comment; unfinished work; an unagreed exception.
- **`project-standards-calibration`** records ratchets (today's value, held)
  and each check's circularity rank (external, project, suite).
- **The adapter** gives a notice, or a justified-skip gate, when a write adds
  a suppression comment or a skip marker in a test file. The other three
  patterns stay review-only. Make the change once in the shared core, with
  contract text and conformance scenarios.

## Recommended First Reads

- The parent spec: R4's first two rows, R7 and the Risks section.
- `skills/engineering/standards-and-spec-review/SKILL.md` and
  `skills/agent-workflows/project-standards-calibration/SKILL.md`.
- `stack/enforcement-contract.md` and the shared core under `adapters/core/`.
- Tickets 128 and 140, merged before this one, for their core changes.
- In agent-skills (MIT, commit `e997ac5`): `constraint-driven-development`,
  Steps 6 and 7, and `references/floor-guard.md`.

## Acceptance Criteria

- [ ] Review fixtures cover all five patterns and a near miss.
- [ ] Conformance scenarios cover the suppression and skip signals holding,
      clearing each way, and near misses.
- [ ] The standards profile's output shape carries ratchets and the
      circularity rank.
- [ ] Touched skills stay under the soft line cap; the three repo checks
      pass; the adapter's text fixture is regenerated and the skill-usage
      mod's tests run.

## Expected Proof

- The repo checks, fixtures and conformance scenarios.

## Blocked By

- Pstack Ticket 128 and tiered Ticket 140. Overlaps Pstack Ticket 131 if
  `deslop` changes the shared core.

## Scope Exclusions

- Installing or wiring checks: Ticket 146.
- A `CONSTRAINTS.md`.
