# Ticket 135: Add `adversarial-review`

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R4, R7, R8; AC4,
AC7, AC8, AC9, AC10)

## Type

AFK. Decisions D1 and D9 (the maintainer, 2026-11-29).

## What To Build

A new `engineering` skill, `adversarial-review`, for correctness review in
which every finding must be reproduced.

- State the change's intent from the request, the commits, and any pull
  request description.
- Give one or more independent reviewers one brief: break this, prove each
  finding with a run against the real code, and report only what was run.
- Rerun each finding's command. Keep a finding only when the output shows a
  failure that breaks the intent, and merge findings with one root cause.
- Report verified findings, and for each reviewer how many were dropped
  and why. Do not apply fixes.
- With subagents unavailable or not approved, run one reviewer in
  sequential passes with the same report shape. Use different models only
  when the user has configured them.

Register it with fixtures and catalog entries. Record the R7 enforcement
decision: the spec proposes a reviewer template that `review-intake`
recognizes, so findings route to `receiving-code-review`.

## Recommended First Reads

- The parent spec: R4, R7 and R8.
- `skills/engineering/receiving-code-review/SKILL.md`.
- `skills/engineering/subagent-driven-development/references/reviewer-prompt.md`.
- `stack/enforcement-contract.md`: the `review-intake` gate and Reviewer
  Agents.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/interrogate/SKILL.md` and `skills/arena/SKILL.md` Phase F.
  Recheck the current source.

## Acceptance Criteria

- [ ] `adversarial-review` is implemented, registered, documented and
      listed under `engineering`.
- [ ] Fixtures show an unreproduced finding dropped, and a single-agent run
      producing the same report shape.
- [ ] The R7 decision is recorded; if `review-intake` learns the new
      template, the contract and its scenarios cover it.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded, and
      the repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, the fixtures, any conformance scenarios,
  and the evaluation record.

## Blocked By

- Phase B of the parent spec: Tickets 131 and 132.

## Scope Exclusions

- Configuring per-role models (tiered-autonomy track 2).
- Syncing installed copies: the lead does that after merging.
