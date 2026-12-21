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

## R7 Enforcement Decision

Recorded 2026-12-21, under the agent-skills spec's R7 and the `AGENTS.md`
rule on what the hook system needs for a changed skill.

- **Review hygiene** (`standards-and-spec-review` and the
  `subagent-driven-development` reviewer prompt): **none for the gate,
  notice, closeout, or usage log; a registry reference entry for the new
  file.** Checking a finding against callers, guards and tests, labeling it
  a regression or a base defect, naming the restructuring, and accepting
  zero findings are judgments made by reading; no tool event shows them. A
  clean checkout on the reviewed ref could be seen from a `git status` call,
  but a reviewer may rightly read another ref with `git show` instead, so a
  hold would block correct reviews. The new
  `references/finding-hygiene.md` is declared `advisory` with that reason.
  The reviewer prompt keeps its three headings, so the core's review-brief
  check (`adapters/core/goated_core/contracts.py`) needs no change; the
  existing review gate and its Activation threshold are untouched.
- **`doc-sync` staleness** (now `hybrid`): **none for the gate, notice,
  closeout, or usage log; a registry `scripts` entry.** The script is
  read-only and its verdict only chooses which docs to read, with a written
  fallback, so nothing an adapter could hold on is lost if it is skipped.
  The existing `documentation-impact` signal still routes to `doc-sync`. The
  `scripts` entry (`goated` tier, `writes: false`) is checked by the
  validator and its golden cases run in the unit tests. Appending dated
  change-log entries is a writing rule judged by reading the diff, with no
  event to observe. No skill was added or renamed, so the core's built-in
  skill list is unchanged.

The CHANGELOG line is skipped: `v2.0.0` is not cut, so the `AGENTS.md`
changelog rule does not apply yet.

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

- [x] Each upgrade is present; touched skills stay under the soft line cap.
- [x] Fixtures show a doc marked "can't tell" on unordered history.
- [x] The R7 decisions are recorded.
- [x] The three repo checks pass.
- [x] The staleness script is registered with golden cases for current, stale
      and "can't tell" (deterministic-skills R5).

## Expected Proof

- The repo checks and fixtures.

## Blocked By

- `tickets/150-script-foundation.md` (deterministic-skills spec R5).
- Pstack Ticket 130 and Ticket 145, which edit the same files.

## Scope Exclusions

- The bar guard (Ticket 145).

## Closeout

- [x] Review hygiene is in `standards-and-spec-review` (1,498 words, under
      the 1,500-word threshold; detail in the new advisory
      `references/finding-hygiene.md`) and in the
      `subagent-driven-development` reviewer prompt, whose report asks for
      the reviewed ref, each finding's origin, and a recommended
      restructuring.
- [x] `doc-sync` is `hybrid`: `scripts/check_staleness.py` (`goated` tier,
      `writes: false`) calls each doc current, stale or "can't tell", with
      its fallback named in the workflow; dated change-log entries are
      appended, not rewritten.
- [x] Seven golden cases under
      `stack/fixtures/scripts/doc-sync/check-staleness/` cover current,
      stale, unordered ("can't tell"), a never-committed doc, JSON output,
      and two misuse cases; expected outputs were written only by
      `update_golden.py`. Breaking the unordered branch failed three tests.
- [x] The R7 decisions are recorded above; no rule is enforced, so no
      contract text or scenarios are added.
- [x] Ideas from agent-skills (MIT, commit `e997ac5`) are restated in
      GOATED's words, with that source line in each touched file.
- [x] The three repo checks pass: `validate_skills.py` (47 skills) and
      `compare_v1_v2_context.py` exit 0, and the full unit suite passes
      (1,641 tests, 3 skipped).
- Skipped by decision: no `CHANGELOG.md` line, since lines start at
  `v2.0.0`.
