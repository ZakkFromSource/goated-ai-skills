# Ticket 136: Bakeoffs And Decision Logs

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R6, R7; AC6, AC7,
AC10)

## Type

AFK. Decision D1 (the maintainer, 2026-11-29).

## What To Build

Two methods for work with several attempts or a long, unattended run.

- **A bakeoff mode in `prototype` and `design-codebase-architecture`.**
  Write a rubric of three to six points before fanning out, and hide it
  from the candidates. Pick a base by the rubric, then graft the best parts
  of the other candidates in by hand, so the result stays one design.
  Candidates that converge confirm the shape; candidates that diverge
  wildly mean the frame was under-specified, so reframe instead of
  averaging. It works with one agent producing variants in turn.
- **An optional decision log in `handoff`** for long or unattended work:
  append-only, one row per decision with an evidence pointer, a start row
  per run, and an audit of the log against what happened before handback.
  It lives in the verified-ignored `.local/goated/` area or OS temp, as the
  shared policy says for session state.

Record the R7 enforcement decision for each changed skill. A new reference
file gets its `references` entry in `stack/goated-stack.yaml`.

## Recommended First Reads

- The parent spec: R6's bakeoff and `handoff` rows.
- `skills/engineering/prototype/SKILL.md` and
  `skills/engineering/design-codebase-architecture/SKILL.md`.
- `skills/agent-workflows/handoff/SKILL.md`, with the `deslop` dependency
  from Ticket 131.
- `stack/AGENTS.md`: Work Envelope And Shared Evidence.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/arena/SKILL.md` and `skills/show-me-your-work/SKILL.md`.

## Acceptance Criteria

- [ ] `prototype` and `design-codebase-architecture` carry the bakeoff mode,
      with a fixture showing divergent candidates sent back to reframing.
- [ ] `handoff` carries the optional decision log, stored only in ignored or
      temporary locations.
- [ ] Registry entries match any reference added, and the R7 decisions are
      recorded.
- [ ] Each skill stays under the soft line cap, and the repo checks in
      `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, and the new fixtures.

## Blocked By

- Phase B of the parent spec: Tickets 131 and 132.

## Scope Exclusions

- The autonomy playbook references in the tiered-autonomy spec (Ticket 141),
  though both touch `handoff`.
- Syncing installed copies: the lead does that after merging.
