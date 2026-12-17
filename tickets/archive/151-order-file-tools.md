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

## Enforcement Decision

Advisory, with no gate change (spec R7, ADR 0006). `spec-to-tickets` names
its two script steps and their fallbacks in step 6 of its workflow, and
Ticket 154's usage-log `script` entry will show whether they ran. Hook
support under `AGENTS.md`: none. The skill's triggers, router gate, and
place in routes are unchanged; its registry entry gains `kind: hybrid` and
`scripts`, fields the core's reader skips. Its existing `write-under-path`
reference signal for `tickets/` still covers the template. No gate, notice,
closeout item, or reference signal is added, so
`stack/enforcement-contract.md` and the conformance scenarios are
unchanged.

Order files: the active ones are the six `tickets/*-order.md` files that
list a ticket not yet archived, the five named above plus the Pocock
round-3 order, written after this ticket. The hook-friction round 2 and 3
`-waves.md` files name Tickets 084 and 085 but are wave plans, not order
files, and are left as they are.

## Blocked By

- `tickets/150-script-foundation.md`

## Scope Exclusions

- A wave-lead skill or anything that starts sessions: the factory spec.
- Changing archived order files or remote trackers.
