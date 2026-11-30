# Ticket 146: Add Quality Gates

## Parent Spec

`docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R2, R7, R8; AC2,
AC8, AC9, AC10, AC11)

Also `docs/specs/2026-11-30-deterministic-skills.md` (R5; AC6).

## Type

AFK. Decisions D1 and D9 (the maintainer, 2026-11-30).

## What To Build

A new `engineering` skill, `quality-gates`, as R2 describes: decide the bar
in at most four defaulted questions; ratchets; the circularity rank; place
each check by cost; one list of commands in the standards profile's Commands
And Checks table; prove each gate fails on a known violation and passes a
clean control; write checkers, scripts and CI config after one yes, with
hosted settings such as branch protection asked separately; and the upkeep
rules. It loads `code-security-review` as a soft dependency for manifest and
CI writes, which meet the existing `security` gate.

Register it with references and signals, fixtures, a router-table entry and
catalog lines. Record the R7 decision: a notice when a project has no
recorded checks, with contract text and scenarios if it is enforced. Tool
names stay examples across ecosystems, including Windows.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** `quality-gates` is a
`hybrid` skill. A `goated`-tier script records a ratchet baseline and
compares a new value against it, reporting any regression. Choosing the bar
and proving each gate stay judgment. Register the script with golden cases
under Ticket 150's rules, and name the script step and its fallback in the
workflow.

## Recommended First Reads

- The parent spec: R2, R7, R8, D9.
- `skills/agent-workflows/project-standards-calibration/SKILL.md`, as
  changed by Ticket 145, and `skills/productivity/setup-scribe/SKILL.md`.
- `stack/enforcement-contract.md`: the `security` gate.
- In agent-skills (MIT, commit `e997ac5`): `ci-cd-and-automation` and
  `constraint-driven-development`.

## Acceptance Criteria

- [ ] The skill, references, registry entry, router entry and catalog lines
      exist, under the soft line cap.
- [ ] Fixtures show a gate counted as enforced only after failing on a known
      violation, and a branch-protection change asked for separately.
- [ ] The R7 decision is recorded, with contract and scenarios for any
      enforced rule.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded.
- [ ] No host-specific tool requirement, `.cursor/` path or private context.
- [ ] The three repo checks pass.
- [ ] The ratchet script is registered with golden cases, including a
      regression (deterministic-skills R5).

## Expected Proof

- The repo checks, fixtures and the evaluation record.

## Blocked By

- `tickets/150-script-foundation.md` (deterministic-skills spec R5).
- Ticket 145.

## Scope Exclusions

- Setting up gates for this repository.
