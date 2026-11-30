# Ticket 134: Add `change-impact-review`

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R2, R7, R8; AC2,
AC7, AC8, AC9, AC10)

Also `docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4; AC4), for the agent-skills addition at the end of What To Build.

## Type

AFK. Decisions D1 and D9 (the maintainer, 2026-11-29).

## What To Build

A new `engineering` skill, `change-impact-review`, that finds what a change
can break outside its diff before it lands.

- Look where a symbol search stops: wire formats, stored data, feature
  flags, other readers of the same bytes, pinned library internals, and
  timing.
- Name the one fact the change is safe because of, and report how far that
  fact got on the evidence ladder that `verification-before-completion`
  carries from Ticket 128: stated, pointed at a line, reasoned through,
  run, reproduced in the app. A fact no run backs is reported as unproven.
- Report confirmed risks with their place in the code, likelihood and cost,
  then what was checked and cleared, then the cheapest check to run before
  merging.

Register it with fixtures and catalog entries. Record the R7 enforcement
decision: the spec proposes a signal on changes to shared data shapes,
public interfaces, or wire formats.

**Added by the agent-skills spec (R4):** when the safety fact concerns stored data or a wire format, name expand/contract (Pstack D11) as the remedy. Source: agent-skills (MIT, commit `e997ac5`), `deprecation-and-migration`.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** Register the new
skill with a `kind` (Ticket 150 merges first): `judgment` unless it adds
script steps, which then follow that spec's R1 to R3.

## Recommended First Reads

- The parent spec: R2, R7 and R8.
- `skills/engineering/verification-before-completion/SKILL.md`, with the
  ladder from Ticket 128.
- `skills/engineering/standards-and-spec-review/SKILL.md` and
  `skills/engineering/code-security-review/SKILL.md`, to keep the scopes
  apart.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/blast-radius/SKILL.md`. Recheck the current source.

## Acceptance Criteria

- [ ] `change-impact-review` is implemented, registered, documented and
      listed under `engineering`.
- [ ] Fixtures show a safety fact reported as unproven when no run backs
      it, and a near miss where a run proves it.
- [ ] The R7 decision is recorded, with contract rows and scenarios for any
      enforced rule.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded, and
      the repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, the fixtures, and the evaluation record.

## Blocked By

- Phase B of the parent spec: Tickets 131 and 132.
- `tickets/150-script-foundation.md`, for the registry `kind`
  (deterministic-skills spec R5).

## Scope Exclusions

- Multi-reviewer correctness review, which `adversarial-review` covers
  (Ticket 135).
- Syncing installed copies: the lead does that after merging.
