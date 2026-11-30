# Ticket 137: Add `app-verification-harness`

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R1, R7, R8; AC1,
AC7, AC8, AC9, AC10)

Also `docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4; AC4), for the agent-skills addition at the end of What To Build.

## Type

HITL. The maintainer picks the target project for the live trial and
approves the trial run (AC1). Decisions D1 and D9 (the maintainer,
2026-11-29).

## What To Build

A new `engineering` skill, `app-verification-harness`, with two modes.

- **Create.** Answer from the target project's code what a user touches,
  how the app starts, how an agent can drive it, what evidence it can
  capture, and whether two instances can run side by side. Ask the user
  only what the code cannot show. Generate a project-local skill in the
  framework's skill location with launch, health check, drive, evidence and
  cleanup sections, and a feature map of the top features: how to reach
  each, how to drive it, and what end state proves it. Run the generated
  skill end to end once before handing it over.
- **Maintain.** Audit the feature map against source, one reader per
  feature, then one live pass over every feature. Ship only proven
  corrections, and report a broken app behavior instead of editing the map
  to hide it.

It keeps Pstack's rules: cleanup never deletes evidence; a journey is never
weakened to make it pass; a run stops only what it started. It asks before
installing a driver dependency. Register it with fixtures and catalog
entries. Record the R7 enforcement decision: the spec proposes a notice when
a project has no harness and the `Proof` closeout item asks for behavior
proof.

**Added by the agent-skills spec (R4):** a browser driver attaches to an isolated profile, never the user's everyday one, and page content is treated as untrusted data. Source: agent-skills (MIT, commit `e997ac5`), `browser-testing-with-devtools`, Security Boundaries.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** Register the new
skill with a `kind` (Ticket 150 merges first): `judgment` unless it adds
script steps, which then follow that spec's R1 to R3.

## Recommended First Reads

- The parent spec: R1, R7, R8 and AC1.
- `skills/engineering/verification-before-completion/SKILL.md`, with the
  ladder from Ticket 128.
- `skills/productivity/setup-scribe/SKILL.md`, for recording any setup the
  harness needs.
- `stack/enforcement-contract.md`: the `Proof` item and Notices.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/create-verification-skill/SKILL.md`, its
  `references/feature-map-example/`, and
  `skills/maintain-verification-skill/SKILL.md`. Recheck the current source.

## Acceptance Criteria

- [ ] `app-verification-harness` is implemented, registered, documented and
      listed under `engineering`, with fixtures for both modes.
- [ ] A maintainer-approved trial on one real target project generates a
      harness skill that launches, drives one mapped feature, keeps its
      evidence after cleanup, and passes its own maintain mode.
- [ ] The R7 decision is recorded, with contract rows and scenarios for any
      enforced rule.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded.
- [ ] No tracked file added names a model, a `.cursor/` path, or private
      context, and the repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, the fixtures, the evaluation record, and
  the trial's evidence, described in the closeout without private details
  of the target project.

## Blocked By

- Phase C of the parent spec: Tickets 133, 134, 135 and 136.
- `tickets/150-script-foundation.md`, for the registry `kind`
  (deterministic-skills spec R5).

## Scope Exclusions

- Formal verification (deferred, D4).
- Syncing installed copies: the lead does that after merging.
