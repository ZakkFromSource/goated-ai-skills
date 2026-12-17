# Ticket 128: Proof That Can Fail And Lessons That Stick

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R6, R7; AC6, AC6a,
AC7, AC10)

Also `docs/specs/2026-11-30-pocock-round-3-adoption.md` (R1 items 1 and 2;
AC1), for the Pocock addition at the end of What To Build.

## Type

AFK. Decisions D1 and D10 (the maintainer, 2026-11-29).

## What To Build

Four upgrades about checks that cannot fail and failures that keep coming
back. They are one ticket because two of them may change enforced rules,
and one session should own those contract and scenario changes.

- **`tdd` stops tautological tests.** The tautology guidance lives in
  `references/testing-anti-patterns.md`, which the registry marks
  advisory-only, so agents rarely read it, and RED evidence does not cover
  tests written after the code. Bring the check into the workflow: a new or
  changed test with no RED evidence, such as a regression or coverage test,
  counts only once it has been seen to fail against broken code it guards,
  with that code restored after. Widen the tautology list to tests that
  assert a mock returns what it was set up to return, tests that check only
  that no error was raised or a result exists, and tests that rebuild the
  expected value with the code's own logic.
- **`verification-before-completion` names evidence strength.** Each key
  claim reports how far it got on a ladder: stated, pointed at a line,
  reasoned through, run, reproduced in the app. Verdicts are verified, not
  verified, or inconclusive, and inconclusive is not a pass. A check that
  passes too easily is suspected before the system.
- **`diagnose` tests the shared premise.** When two or more fixes that share
  one premise fail the same check, write the premise down and test it
  before another fix, instead of going straight to architecture review.
  Performance symptoms point to `measurement-vetting` as a soft dependency
  with a fallback, since that skill arrives in Ticket 133.
- **`retrospective` fixes a lesson at the highest level that works:**
  architecture, then types, then a lint whose error names the fix, then a
  test, docs last. A mistake class counts once it has happened twice. Each
  new check is shown failing on a real past mistake. The project keeps a
  table pairing each rule with what enforces it, and drops a rule once its
  mistake can no longer happen.

Record the R7 enforcement decisions. The spec proposes a registry signal
that sends a test-file write without RED evidence to the tautology check,
replacing today's advisory entry, and naming the premise step in the
`repeated-failure` hold text. Any enforced change is made once in the
shared core, with `stack/enforcement-contract.md` and conformance scenarios
updated.

**Added by the Pocock round-3 spec (R1):** in `tdd` and `diagnose`, when a
red is forced by breaking code or a fixture, show the break landed (a diff,
or a failure that names the broken line) before trusting the red, and show
the restore landed after. In `tdd`, when choosing a test boundary, state in
one line what it catches and what it misses. Source: `mattpocock/skills`
(MIT, commit `adadb05`), `diagnosing-bugs` and `tdd`.

## Recommended First Reads

- The parent spec: R6's four rows, R7 and D10.
- `skills/engineering/tdd/SKILL.md` and `references/testing-anti-patterns.md`.
- `skills/engineering/verification-before-completion/SKILL.md` and
  `references/evidence-map.md`.
- `skills/engineering/diagnose/SKILL.md` and `references/root-cause-tracing.md`.
- `skills/agent-workflows/retrospective/SKILL.md`.
- `stack/goated-stack.yaml`: the `tdd` references and their signals.
- `stack/enforcement-contract.md`: the `repeated-failure` gate and Hold
  Text.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/blast-radius/SKILL.md` ("How sure are you"),
  `skills/figure-it-out/SKILL.md` (Phase C),
  `skills/create-formal-verification-skill/SKILL.md` ("Able to fail"),
  `skills/principle-attack-the-premise/SKILL.md` and
  `skills/correct/SKILL.md`.

## Acceptance Criteria

- [ ] `tdd`'s workflow asks for a failing-variant check on any new or
      changed test without RED evidence, and its tautology list includes
      the three new patterns.
- [ ] `tdd` fixtures show a test added without RED evidence asked to fail on
      broken code before it counts, and a tautological assertion flagged
      with an independent expected value proposed, each with a near miss.
- [ ] `verification-before-completion` carries the ladder and the three
      verdicts, with a fixture showing an inconclusive result not reported
      as a pass.
- [ ] `diagnose` carries the premise step, with a fixture showing two failed
      fixes on one premise leading to a premise test, and a near miss of two
      unrelated failures.
- [ ] `retrospective` carries the ladder, the two-occurrence rule, the proof
      that a new check fails, and the rule table.
- [ ] `tdd` and `diagnose` carry the forced-red proof, and `tdd` the
      one-line catches-and-misses note, each with a fixture or a recorded
      reason for none (Pocock round-3 R1).
- [ ] The R7 decisions are recorded, with contract rows and conformance
      scenarios for any enforced change.
- [ ] Each skill stays under the soft line cap, and the repo checks in
      `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, including the context comparison.
- The new fixtures, and conformance scenarios if a rule changed.

## Enforcement Decisions (R7)

Recorded 2026-12-17 with the implementation. No skill's triggers or place in
a route change; each upgrade's hook support:

- **`tdd`: a new registry signal.** `testing-anti-patterns.md` moves from
  advisory to a `test-passes-first-run` signal: once the first check run
  after the turn's latest test-file write passes, that test was never seen
  failing, so the `reference-reads` gate asks for the reference before the
  next write. The rule lives once in the shared core
  (`_test_never_failed` in `actions.py`, judged in `reference_reads.py`),
  needs no harness-specific event, and is a new signal kind in the registry
  schema. Contract: the Registry Reference Signals table and the
  `reference-reads` Gates row. Scenarios: `writes.yaml` holds and clears by
  a read, with a near miss where the first run failed; the gate's existing
  skip-line, lasting-skip and override scenarios cover the other clear ways.
- **`diagnose`: a hold-text change.** The `repeated-failure` hold names the
  premise step: fixes resting on one assumption test that premise before
  another fix. What the gate holds and clears is unchanged. Contract: the
  Gates row and Hold Text. Hold text is never compared by scenarios, so the
  adapter test pins the wording. `measurement-vetting` gets no signal here;
  Ticket 133 decides its own.
- **`verification-before-completion`: none.** The ladder and verdicts are
  report content no tool call shows; the closeout's Proof item is unchanged.
- **`retrospective`: none.** It only proposes, and its suggestion rule after
  declined holds is unchanged.

The Pocock round-3 rider (forced-red proof, boundary note) is skill text
with fixtures (`test-without-red-must-fail`, `diagnose-forced-red`,
`boundary-catches-and-misses`); no tool call shows a boundary choice or
whether a break landed, so it adds no hook.

## Blocked By

- None.

## Scope Exclusions

- `measurement-vetting` itself (Ticket 133).
- Syncing installed copies: the lead does that after merging.
