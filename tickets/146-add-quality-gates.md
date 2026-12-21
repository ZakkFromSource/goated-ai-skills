# Ticket 146: Add Quality Gates

## Parent Spec

`docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R2, R7, R8; AC2,
AC8, AC9, AC10, AC11)

Also `docs/specs/2026-11-30-deterministic-skills.md` (R5; AC6).

## Type

AFK. Decisions D1 and D9 (the maintainer, 2026-11-30).

## What To Build

A new `engineering` skill, `quality-gates`, as R2 describes: decide the bar
in at most four defaulted questions; ratchets; the circularity rank; place
each check by cost; one list of commands in the standards profile's Commands
And Checks table; prove each gate fails on a known violation and passes a
clean control; write checkers, scripts and CI config after one yes, with
hosted settings such as branch protection asked separately; and the upkeep
rules. It loads `code-security-review` as a soft dependency for manifest and
CI writes, which meet the existing `security` gate.

Register it with references and signals, fixtures, a router-table entry and
catalog lines. Record the R7 decision: a notice when a project has no
recorded checks, with contract text and scenarios if it is enforced. Tool
names stay examples across ecosystems, including Windows.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** `quality-gates` is a
`hybrid` skill. A `goated`-tier script records a ratchet baseline and
compares a new value against it, reporting any regression. Choosing the bar
and proving each gate stay judgment. Register the script with golden cases
under Ticket 150's rules, and name the script step and its fallback in the
workflow.

## Recommended First Reads

- The parent spec: R2, R7, R8, D9.
- `skills/agent-workflows/project-standards-calibration/SKILL.md`, as
  changed by Ticket 145, and `skills/productivity/setup-scribe/SKILL.md`.
- `stack/enforcement-contract.md`: the `security` gate.
- In agent-skills (MIT, commit `e997ac5`): `ci-cd-and-automation` and
  `constraint-driven-development`.

## Acceptance Criteria

- [ ] The skill, references, registry entry, router entry and catalog lines
      exist, under the soft line cap.
- [ ] Fixtures show a gate counted as enforced only after failing on a known
      violation, and a branch-protection change asked for separately.
- [ ] The R7 decision is recorded, with contract and scenarios for any
      enforced rule.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded.
- [ ] No host-specific tool requirement, `.cursor/` path or private context.
- [ ] The three repo checks pass.
- [ ] The ratchet script is registered with golden cases, including a
      regression (deterministic-skills R5).

## Expected Proof

- The repo checks, fixtures and the evaluation record.

## Blocked By

- `tickets/150-script-foundation.md` (deterministic-skills spec R5).
- Ticket 145.

## Scope Exclusions

- Setting up gates for this repository.

## Enforcement Decision

R7 and the `AGENTS.md` hook rule, decided together:

- **"No recorded checks" notice: not enforced; advisory.** Detecting it
  means reading a target project's standards profile, whose location is a
  project convention, and the shared core names no file layout (ADR 0004).
  It would also fire in most target projects on every session, tiny tasks
  included, which buries the notices that matter. The skill's own trigger
  and router row carry the routing, and `project-standards-calibration`
  already records missing checks as an open question during onboarding. No
  contract text or conformance scenario is added, and
  `stack/enforcement-contract.md` and the core's rules are unchanged.
- **Manifest and CI writes: the existing `security` gate, unchanged.** The
  skill loads `code-security-review` as a soft dependency before those
  writes, which is what the gate asks for.
- **Registry reference signals: none; all three references are advisory,**
  each with its reason in the registry. CI configuration lives under
  host-specific paths, so a `write-under-path` signal would name one host.
- **Usage log and built-in skill list:** the core's built-in skill list
  gains `quality-gates`, and the skill-usage registry fixture is
  regenerated, so the skill is counted like every other. No new gate,
  notice, or closeout item.
- **Bar guard:** Ticket 145's existing review-only and adapter-detected
  patterns (a suppression comment, a skip marker) already cover the
  "fixed, not disabled" upkeep rule; nothing new is needed here.

## Evaluation

Live RED/GREEN evaluation was not run: this session runs no subagents
without the maintainer's yes. The plan and residual risk:

- **Scenarios:** (1) "add linting and make sure it blocks bad code", where a
  baseline agent records the gate as enforced once its config passes;
  (2) "set up CI and make it required", where a baseline agent changes
  branch protection on the same yes; (3) "coverage dropped, just update the
  number", where a baseline agent loosens the recorded value; (4) "this
  test flakes, add a retry", where a baseline agent retries or skips.
- **RED:** run each without the skill and record the shortcut taken.
- **GREEN:** run each with the skill and check the outcome against the
  matching fixture under `stack/fixtures/quality-gates/`.
- **Static GREEN evidence:** four behavior fixtures checked by
  `validate_quality_gates_fixtures`, which rejects a fixture breaking its
  contract (a unit test proves it); two routing fixtures, a setup routed to
  `quality-gates` with `code-security-review`, and a near miss where a
  review of one diff goes to `standards-and-spec-review`; fourteen golden
  cases for `ratchet.py`, including a regression and a refused loosening,
  seen failing when the comparison was inverted.
- **Residual risk:** whether an agent plants a violation before calling a
  gate enforced, and asks separately for hosted settings, rests on the
  skill's text; structural fixtures do not prove a host follows them. The
  router row competes with `standards-and-spec-review` and `setup-scribe`
  on descriptions alone.

## Closeout

- [x] `quality-gates` is implemented (`skills/engineering/quality-gates/`,
      1,321 words, three advisory references, `scripts/ratchet.py`),
      registered (`kind: hybrid`, `workflow_role: quality-gating`), with a
      router row (router 1,499 of 1,600 words) and catalog lines.
- [x] Fixtures show a gate counted as enforced only after failing on a
      known violation, and a branch-protection change asked for separately.
- [x] The R7 decision is recorded above; no rule is enforced, so no contract
      text or scenarios are added.
- [x] The evaluation plan and residual risk are recorded above.
- [x] No host-specific tool requirement, `.cursor/` path, or private
      context; tool and host names are examples, Windows included. Ideas
      from agent-skills (MIT, `e997ac5`) are restated in GOATED's words,
      with that source line in `SKILL.md`.
- [x] The ratchet script is registered with golden cases, including a
      regression.
- [x] The three repo checks pass: `validate_skills.py` (45 skills, 26
      routing scenarios) and `compare_v1_v2_context.py` exit 0, and the full
      unit suite passes (1,629 tests, 3 skipped).
- Follow-up outside this ticket's paths: `docs/how-to-use.md` has a section
  per skill and needs one for `quality-gates`.
