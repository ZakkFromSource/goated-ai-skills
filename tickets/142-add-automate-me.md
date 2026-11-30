# Ticket 142: Add `automate-me`

## Parent Spec

`docs/specs/2026-11-29-model-tiered-autonomy.md` (R8; AC7, AC10)

## Type

AFK. Decisions D13 and D18 (the maintainer, 2026-11-29).

## What To Build

A new skill, `automate-me`, reshaped from Pstack's skill of that name, that
drafts the user's trust config and memory notes from how they work.

- It runs only when the user asks.
- It reads history only for the current project, from a location the
  adapter or the user supplies.
- It proposes a habit only when it appears in at least two separate slices
  of history.
- It asks a few structured questions for what history cannot show.
- Rules such as tiers and grants go into a drafted `~/.goated/trust.yaml`
  that the schema validates. Softer habits go into memory notes. Nothing is
  saved without the user's approval.
- Unlike Pstack's original, it never writes a mode skill or a router.

Choose its category, register it with fixtures, and list it in the
catalogs. Record its enforcement decision: a gate, a notice, a registry
signal, or none with a reason.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** Register the new
skill with a `kind` (Ticket 150 merges first): `judgment` unless it adds
script steps, which then follow that spec's R1 to R3.

## Recommended First Reads

- The parent spec: R8, D13 and D18.
- The schema from Ticket 139.
- `skills/agent-workflows/project-standards-calibration/SKILL.md` and
  `skills/productivity/learning-capture/SKILL.md`, the nearest skills in
  shape.
- `skills/README.md` and the skill-evaluation reference of
  `framework-agnostic-skill-creator`.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/automate-me/SKILL.md`. Recheck the current source.

## Acceptance Criteria

- [ ] `automate-me` is implemented, registered, documented and listed.
- [ ] Fixtures show a single-slice habit dropped, and no write before
      approval.
- [ ] A drafted config validates against the schema.
- [ ] Its enforcement decision is recorded, with contract rows and
      scenarios for any enforced rule.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded, and
      the repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, the fixtures, and the evaluation record.

## Blocked By

- `tickets/139-the-trust-config-and-tier-resolution.md`.
- `tickets/150-script-foundation.md`, for the registry `kind`
  (deterministic-skills spec R5).

## Scope Exclusions

- Reading history from other projects.
- Syncing installed copies: the lead does that after merging.
