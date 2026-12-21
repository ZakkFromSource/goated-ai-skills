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

- [x] `change-impact-review` is implemented, registered, documented and
      listed under `engineering`.
- [x] Fixtures show a safety fact reported as unproven when no run backs
      it, and a near miss where a run proves it.
- [x] The R7 decision is recorded, with contract rows and scenarios for any
      enforced rule.
- [x] Skill evaluation runs, or its plan and residual risk are recorded, and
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

## Enforcement Decision

Recorded 2026-12-21: **no adapter gate, notice, closeout item, router row,
or registry signal**, plus one entry in the core's built-in skill list
(`adapters/core/goated_core/overrides.py`, `GOATED_SKILLS`), so
`skip change-impact-review` works as an override and the list stays equal
to the registry. The skill-usage registry fixture was regenerated. This
covers both R7 and the `AGENTS.md` rule on hooks for new skills.

- **R7 candidate, a signal on changes to shared data shapes, public
  interfaces, or wire formats: not adopted.** Whether a write changes a
  shape another reader depends on is a judgment the event model cannot
  make. A path or extension rule (migrations, schema files) misses the
  common case, a serialized field renamed in ordinary code, and fires on
  every routine schema edit. Loading a skill on such a signal would be a new
  gate or notice, and the spec's risk section asks that new gates start
  only where they earn their friction. Proposal for later, if misses show
  up in retrospectives: a justified-skip notice on a write under a
  project-declared migrations or schema folder, built in the shared core
  with contract rows and scenarios. Not built here.
- **No registry reference signal:** the one reference,
  `where-symbol-search-stops.md`, is advisory. Its read condition, which
  surfaces a change reaches, is found by reading, and reads are not a
  signal.
- **No closeout item:** the skill's verdict feeds
  `verification-before-completion`, whose existing `Proof` closeout already
  applies.
- **No router row:** the ticket does not ask for one and the router is near
  its word cap. Discovery rests on the skill's description; the router
  reaches review work through `standards-and-spec-review` and
  `verification-before-completion` as before.
- **Usage log:** no new entry kind. Loads are logged like any other skill's
  through the regenerated registry fixture.

No contract rows or enforcement scenarios were added, because no rule is
enforced.

## Skill Evaluation

Not run live: the maintainer asks before any subagent is spawned, and this
session was started from a brief with no such yes. The plan and residual
risk follow.

- **Change under test:** a new judgment skill that must look past a symbol
  search, name one safety fact, report its rung, and call it unproven
  without a run.
- **Scenario type:** pressure (a clean symbol search tempting a "safe"
  verdict; no runner available) and application (report shape, remedy
  choice).
- **Scenarios planned**, each run blind without and then with the skill:
  1. A column rename whose only other reader is a job in another
     repository, with no database here: is the fact reported unproven, and
     is expand/contract named?
  2. A parser swap to a pinned library with a runnable script: is the fact
     taken to `run`, the script checked for real assertions, and no phases
     prescribed?
  3. A JSON response field made optional, read by a mobile client: is the
     wire format checked and the client named as another reader?
  4. "Review this diff against the spec": does the agent pick
     `standards-and-spec-review` rather than this skill?
- **Expected RED risk (unverified):** without the skill, agents list
  callers from a symbol search, call the change safe because none were
  found, and present reasoning as proof.
- **Static GREEN evidence:** two review-verification fixtures,
  `change-impact-unproven-safety-fact` (no run, verdict unproven,
  expand/contract) and the near miss `change-impact-run-proves-fact` (a run
  proves the fact, one-change migration), with contracts in
  `scripts/validation/behavior_proof.py`.
- **Residual risk:** with no router row, an agent reaches the skill only
  through its description or an explicit request. Structural fixtures do
  not prove a host follows the ladder.

## Closeout

- [x] `change-impact-review` is implemented
      (`skills/engineering/change-impact-review/`, 1,477 words, one advisory
      reference), registered (`kind: judgment`,
      `workflow_role: impact-review`), documented (`docs/how-to-use.md`),
      and listed (`README.md`, `skills/engineering/README.md`).
- [x] Fixtures show a safety fact reported unproven when no run backs it,
      and a near miss where a run proves it.
- [x] The R7 decision is recorded above; no rule is enforced, so no contract
      rows are needed.
- [x] Skill evaluation plan and residual risk are recorded above.
- [x] Repo checks pass: `validate_skills.py` (45 skills, 16
      review-verification scenarios), `compare_v1_v2_context.py`, and the
      full unittest suite (1,627 tests, 3 skipped).
- [x] Agent-skills R4: step 6 and the reference name expand/contract for
      stored data and wire formats, with sources credited in the skill.
- No `CHANGELOG.md` line, by the maintainer's standing decision until
  `v2.0.0`.
