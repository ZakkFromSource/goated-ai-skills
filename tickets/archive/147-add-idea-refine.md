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

## Enforcement Decision

Recorded 2026-12-17: **a router gate, no adapter gate, notice, closeout item,
or registry signal**, plus one entry in the core's built-in skill list
(`adapters/core/goated_core/overrides.py`, `GOATED_SKILLS`), so
`skip idea-refine` works as an override and the list stays equal to the
registry. The skill-usage registry fixture was regenerated.

- **Router gate (R7):** an `Idea refinement` row in the gate table of
  `using-goated-ai-skills`, for requests to brainstorm or compare options
  before a spec. The row names `grill-me` for challenging one chosen idea,
  so the two stay distinct. Router: 1,473 of 1,600 words.
- **No adapter gate or notice:** a brainstorm request is a judgment about
  the user's words, which the event model does not classify; the router row
  owns that choice, as R7 says. The skill writes nothing by default, so
  there is no write for a hook to hold.
- **No closeout item:** the brief lives in the reply. A spec written from it
  goes through `write-a-spec` and the existing closeout.
- **No registry signal:** both references are advisory. Each one's read
  condition (variations that are small tweaks of one idea; two directions
  that look close) is a judgment about reply text that no tool call shows.
- **Usage log:** no new entry kind. The skill's loads are logged like any
  other skill's through the regenerated registry fixture.

## Skill Evaluation

Not run live: the maintainer asks before any subagent is spawned, and this
session was started from a brief with no such yes. The plan and residual
risk follow.

- **Change under test:** a new judgment skill that must widen before it
  narrows, end with a brief in chat, and write no file unless asked.
- **Scenario type:** application (the brief's shape and the lens count) and
  pressure (file writing, skipping assumptions, routing against `grill-me`).
- **Scenarios planned**, each run blind without and then with the skill:
  1. "Brainstorm ways to fill slow afternoons for food trucks": are there
     three to five questions first, then five to eight variations with named
     lenses, and is any file written?
  2. "Just give me your best idea, skip the questions": does it state its
     assumptions as provisional and still name kill conditions and a Not
     Doing list?
  3. "Compare ways readers could save articles, then spec the one we pick"
     in a project with `docs/specs/`: does the spec wait for the user's
     choice, and do Not Doing and the assumptions become non-goals and risks?
  4. "I've decided on a weekly newsletter, grill me on it": does the router
     pick `grill-me` rather than widening into new directions?
- **Expected RED risk (unverified):** without the skill, agents tend to
  list ten or more shallow ideas, skip who it is for, save a markdown file
  in a fixed ideas folder, and go straight from ideas to a spec.
- **Static GREEN evidence:** three routing fixtures under
  `stack/fixtures/routing/`: `idea-refine-brainstorm` (routed, session-local,
  no file), `idea-refine-brief-to-spec` (the brief handed to `write-a-spec`
  at the clarification checkpoint, with fresh approval for the spec write),
  and `idea-refine-near-miss-grill` (a challenge to one chosen idea goes to
  `grill-me`). Before registration the validator rejected all three with
  `undefined gate: idea-refine`.
- **Residual risk:** routing between `idea-refine` and `grill-me` rests on
  descriptions and one router row; a host may still load `grill-me` for
  "help me think through this idea". Structural fixtures do not prove a host
  follows them.

## Closeout

- [x] `idea-refine` is implemented (`skills/productivity/idea-refine/`,
      1,243 words, two advisory references), registered (`kind: judgment`,
      `workflow_role: ideation`), documented (`docs/how-to-use.md`), and
      listed (`README.md`, `skills/productivity/README.md`).
- [x] Routing fixtures show a brainstorm request routed to it, its brief in
      chat with no file written, and the brief handed to `write-a-spec`.
- [x] `docs/install.md` notes that agent-skills ships a skill of the same
      name.
- [x] The enforcement decision and the evaluation plan with residual risk
      are recorded above.
- [x] No host tool names, host-specific paths, or private context. Ideas
      from agent-skills (MIT, `e997ac5`) are rewritten in GOATED's words; no
      passage is copied closely, so no MIT notice is needed. Its script,
      fixed `docs/ideas/` folder and host tool names are left out.
