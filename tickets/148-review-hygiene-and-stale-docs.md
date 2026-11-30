# Ticket 148: Review Hygiene And Stale Docs

## Parent Spec

`docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4 rows three
and four, R7; AC4, AC8, AC11)

Also `docs/specs/2026-11-30-deterministic-skills.md` (R5; AC6).

## Type

AFK. Decision D12 (the maintainer, 2026-11-30).

## What To Build

- **`standards-and-spec-review`, and the reviewer prompt in
  `subagent-driven-development`:** name the restructuring, not just the
  problem; check a finding against callers, guards and tests before
  reporting it; label base defects apart from regressions; zero findings is
  valid; confirm the checkout is clean and on the reviewed ref before
  probing, and name that ref in the review.
- **`doc-sync`:** call a doc current, stale or "can't tell" from the git
  ancestry of its last commit and its code's; unordered history is "can't
  tell"; append dated change-log entries rather than rewriting them.

Record the R7 decision for each.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** `doc-sync` becomes a
`hybrid` skill. A read-only `goated`-tier script reports each doc as current,
stale or "can't tell" from the git ancestry of its last commit and its
code's; unordered history is "can't tell". Register it with golden cases
under Ticket 150's rules, and name the script step and its fallback in the
workflow.

## Recommended First Reads

- The parent spec: R4's third and fourth rows and Rollout item 3.
- `skills/engineering/standards-and-spec-review/SKILL.md`, as changed by
  Ticket 145.
- `skills/engineering/subagent-driven-development/` and its reviewer prompt,
  as changed by Pstack Ticket 130.
- `skills/engineering/doc-sync/SKILL.md`.
- In agent-skills (MIT, commit `e997ac5`): `code-review-and-quality`
  (Structural Remedies, Steps 4 and 5) and `documentation-and-adrs`
  (Documentation Drift).

## Acceptance Criteria

- [ ] Each upgrade is present; touched skills stay under the soft line cap.
- [ ] Fixtures show a doc marked "can't tell" on unordered history.
- [ ] The R7 decisions are recorded.
- [ ] The three repo checks pass.
- [ ] The staleness script is registered with golden cases for current, stale
      and "can't tell" (deterministic-skills R5).

## Expected Proof

- The repo checks and fixtures.

## Blocked By

- `tickets/150-script-foundation.md` (deterministic-skills spec R5).
- Pstack Ticket 130 and Ticket 145, which edit the same files.

## Scope Exclusions

- The bar guard (Ticket 145).
