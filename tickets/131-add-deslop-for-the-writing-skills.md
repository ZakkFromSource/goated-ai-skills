# Ticket 131: Add `deslop` For The Writing Skills

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R5, R7, R8; AC5,
AC7, AC8, AC9, AC10)

Also `docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4; AC4), for the agent-skills addition at the end of What To Build.

## Type

AFK. Decisions D1, D8 and D9 (the maintainer, 2026-11-29).

## What To Build

A new `productivity` skill, `deslop`, and its connection to the six skills
that write prose.

- **The skill** removes AI writing tells from prose: stock vocabulary, "not
  just X but Y", forced threes, filler, stacked hedges, generic endings,
  figurative verbs, and one thing under several names. Each rule has a
  stable id that other skills can cite. House-style rules, such as no
  dashes and no colon connectors, form a profile the user can turn off,
  because they are taste rather than clarity.
- **The six users.** `documentation-writer`, `pr-description`,
  `commit-message`, `handoff`, `retrospective` and `goated-prompt` each
  name `deslop` as a soft dependency, with a fallback when it is not
  installed.

The skill is written in GOATED's own words and section shape. Copying a
substantial Pstack passage, such as `unslop`'s rule list, carries Pstack's
MIT notice. Cursor's `cursor-team-kit` plugin also has a skill named
`deslop`, so the description says what this one covers and
`docs/install.md` notes the clash.

Register it in `stack/goated-stack.yaml` with fixtures under
`stack/fixtures/`, and list it in `README.md` and
`skills/productivity/README.md`. Record the R7 enforcement decision: the
spec proposes making it part of the `pull-request` and `commit` content
checks.

**Added by the agent-skills spec (R4):** before rewording, `deslop` marks the names, numbers, commands, conditions and caveats that must survive the edit, then compares the result with the original and restores any lost qualifier. Source: agent-skills (MIT, commit `e997ac5`), `documentation-and-adrs`, Prose Review.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** Register the new
skill with a `kind` (Ticket 150 merges first): `judgment` unless it adds
script steps, which then follow that spec's R1 to R3.

## Recommended First Reads

- The parent spec: R5, R7, R8, D8, D9 and the `deslop` name-clash risk.
- `skills/README.md`: the lean schema, body sections and line cap.
- `skills/agent-workflows/framework-agnostic-skill-creator/SKILL.md` and its
  skill-evaluation reference.
- An existing `productivity` skill, such as
  `skills/productivity/caveman/SKILL.md`.
- The Dependencies sections of the six writing skills.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/unslop/SKILL.md`. Recheck the current source before writing.

## Acceptance Criteria

- [ ] `deslop` is implemented, registered, documented and listed, with
      fixtures showing a clarity rule applied and a house-style rule skipped
      when its profile is off.
- [ ] All six writing skills name it as a soft dependency with a fallback.
- [ ] `docs/install.md` notes the name clash.
- [ ] The R7 decision is recorded, with contract rows and conformance
      scenarios for any enforced rule.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded.
- [ ] No tracked file added names a model, a `.cursor/` path, or private
      context, and the repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, the new fixtures, and the skill
  evaluation record.

## Blocked By

- Phase A of the parent spec: Tickets 128, 129 and 130.
- `tickets/150-script-foundation.md`, for the registry `kind`
  (deterministic-skills spec R5).

## Scope Exclusions

- The writing and clarification rule upgrades in those skills (Ticket 132).
- Syncing installed copies: the lead does that after merging.
