# Ticket 151: Order-File Tools

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R6, the order-file row and
the Order files paragraph, R7; AC7, AC9, AC11, AC12)

## Type

AFK. Decision D8 (the maintainer, 2026-11-30).

## What To Build

`spec-to-tickets` becomes a `hybrid` skill with read-only scripts that:

- check each ticket has the template's required sections and that every
  blocker it names exists;
- compute the ready frontier across every active order file, treating a
  ticket under `tickets/archive/` as done;
- report dependency cycles.

The Multi-Ticket Order template is tightened so every blocker is a ticket
path, including blockers in another spec's order file. An order file is
**active** while it lists at least one ticket not yet under
`tickets/archive/`; on 2026-11-30 that is five files (the Pstack,
tiered-autonomy, agent-skills, deterministic-skills and portable-enforcement
orders). Active order files are brought into the path form; finished ones
are left as they are. Ticket files' own Blocked By sections keep their
wording: the ticket check resolves the paths they name and reports any
blocker it cannot resolve, without rewriting it. The skill's workflow names each script step and its written
fallback. Register the scripts and their golden cases under Ticket 150's
rules.

Record the enforcement decision: advisory (R7).

## Recommended First Reads

- The parent spec: R6 and Risks ("Order files are prose today").
- `skills/engineering/spec-to-tickets/SKILL.md` and
  `references/ticket-slicing-templates.md` (Multi-Ticket Order).
- Two active order files with cross-order blockers:
  `tickets/agent-skills-selective-adoption-order.md` and
  `tickets/deterministic-skills-order.md`.
- `skills/README.md`'s script-step rules from Ticket 150.

## Acceptance Criteria

- [ ] The scripts are registered with golden cases, including a
      cross-order blocker, an archived blocker and a cycle.
- [ ] Run on this repo, the frontier script lists the same ready tickets as
      each active order file's Ready Frontier section, or the ticket corrects
      that section.
- [ ] Every active order file uses the tightened form; the template states
      it and defines an active order file.
- [ ] The enforcement decision is recorded; `spec-to-tickets` stays under
      the soft line cap; the three repo checks pass.

## Expected Proof

- Golden cases, the frontier run on this repo, and the repo checks.

## Blocked By

- `tickets/150-script-foundation.md`

## Scope Exclusions

- A wave-lead skill or anything that starts sessions: the factory spec.
- Changing archived order files or remote trackers.
