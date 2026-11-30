# Ticket 147: Add Idea Refine

## Parent Spec

`docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R3, R7, R8; AC3,
AC4, AC8, AC9, AC10, AC11)

## Type

AFK. Decisions D1 and D10 (the maintainer, 2026-11-30).

## What To Build

A new `productivity` skill, `idea-refine`, as R3 describes: a "how might we"
restatement, three to five sharpening questions, five to eight variations
through named lenses, two or three clustered directions tested for value,
feasibility and difference, named assumptions and kill conditions, and a
one-page brief in chat that feeds `write-a-spec`. A file only on request, in
the project's own location.

Add the R7 router gate: a conditional row in the gate table of
`using-goated-ai-skills` for requests to brainstorm or compare options before
a spec, with routing fixtures, kept distinct from `grill-me`. Register the
skill with fixtures and catalog lines, and note in the install docs that the
name is shared with agent-skills' skill.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** Register the new
skill with a `kind` (Ticket 150 merges first): `judgment` unless it adds
script steps, which then follow that spec's R1 to R3.

## Recommended First Reads

- The parent spec: R3, R7, R8, D10.
- `skills/agent-workflows/using-goated-ai-skills/SKILL.md` (gate table) and
  `stack/fixtures/routing/`.
- `skills/productivity/grill-me/SKILL.md` and
  `skills/engineering/write-a-spec/SKILL.md`.
- In agent-skills (MIT, commit `e997ac5`): `idea-refine` and its
  `refinement-criteria.md` and `frameworks.md`. Leave out host tool names,
  its script and its fixed folder.

## Acceptance Criteria

- [ ] The skill, registry entry, router row and catalog lines exist, under
      the soft line cap.
- [ ] Fixtures show a brainstorm request routed to it, a brief in chat with
      no file written, and the brief handed to `write-a-spec`.
- [ ] The install docs note the shared name.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded.
- [ ] No host-specific tool requirement, `.cursor/` path or private context.
- [ ] The three repo checks pass.

## Expected Proof

- The repo checks, routing fixtures and the evaluation record.

## Blocked By

- `tickets/150-script-foundation.md`, for the registry `kind`
  (deterministic-skills spec R5).
- Merge note, not a blocker: merge after any other ticket that edits the
  router table or the registry in the same wave.

## Scope Exclusions

- Changes to `grill-me` (Pstack Ticket 132 owns those).
