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

- [x] `prototype` and `design-codebase-architecture` carry the bakeoff mode,
      with a fixture showing divergent candidates sent back to reframing.
- [x] `handoff` carries the optional decision log, stored only in ignored or
      temporary locations.
- [x] Registry entries match any reference added, and the R7 decisions are
      recorded.
- [x] Each skill stays under the soft line cap, and the repo checks in
      `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, and the new fixtures.

## Hook Support Decision (R7)

Recorded at implementation. No skill, trigger, router gate, route place, or
script step changed, so the core's skill list is untouched.

- **`prototype` and `design-codebase-architecture`: no new gate, notice, or
  closeout item.** Whether to run a bakeoff, whether the rubric stayed out
  of the candidates' briefs, and whether the spread is wild divergence are
  judgments no tool call shows; candidates may also be produced in turn by
  one agent, so a spawn is not a reliable signal. Each skill's new
  `references/bakeoff.md` is declared advisory in `stack/goated-stack.yaml`
  with that reason.
- **`prototype` split.** To keep `prototype/SKILL.md` under the 1,500-word
  threshold with Ticket 133's `measurement-vetting` line, its handoff-note
  template moved to `references/prototype-handoff.md`, advisory: whether the
  user must inspect a prototype later is a judgment no tool call shows.
- **`handoff`: a registry reference signal, no gate.** The new
  `references/decision-log.md` carries `write-under-path` on
  `.local/goated/decision-logs/`, an existing signal kind, so a write of the
  log in its default location asks for the read once `handoff` is loaded.
  The OS temp fallback is outside the project and fails open. The audit
  before handback is a judgment over the log and the run, so it gets no
  closeout item. The enforcement contract and conformance scenarios are
  unchanged.
- **Usage log.** Nothing to add: loads are logged from the registry name.

Fixtures: `stack/fixtures/architecture-planning/architecture-bakeoff-divergent-reframe.yaml`
(divergent candidates sent back to reframing),
`stack/fixtures/architecture-planning/prototype-bakeoff-base-and-graft.yaml`
(one agent, base by rubric, graft by hand), and
`stack/fixtures/output-communication/handoff-decision-log.yaml`.

## Blocked By

- Phase B of the parent spec: Tickets 131 and 132.

## Closeout

- Each skill carries its own `references/bakeoff.md`. The Steps section is
  identical in both copies, and a test in
  `tests/test_reference_declarations.py` fails when they drift; only the
  "In This Skill" and "Report" sections differ.
- `prototype/SKILL.md` ends at 1,440 words, leaving room for Ticket 133's
  `measurement-vetting` lines at merge. Its handoff-note template moved to
  `references/prototype-handoff.md`. After review, the rule that work closes
  only when every remaining prototype artifact is explained, and "package
  managers" in the no-new-dependencies guardrail, were restored.
- The decision log's `write-under-path` signal has a conformance scenario in
  `stack/fixtures/enforcement/writes.yaml`, and
  `stack/enforcement-contract.md` lists `.local/goated/decision-logs/` with
  the other enforced paths.
- No CHANGELOG line, as settled for Wave 26.

## Scope Exclusions

- The autonomy playbook references in the tiered-autonomy spec (Ticket 141),
  though both touch `handoff`.
- Syncing installed copies: the lead does that after merging.
