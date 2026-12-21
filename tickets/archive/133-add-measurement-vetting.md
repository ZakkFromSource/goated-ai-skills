# Ticket 133: Add `measurement-vetting`

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R3, R7, R8; AC3,
AC7, AC8, AC9, AC10)

Also `docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4; AC4), for the agent-skills addition at the end of What To Build.

## Type

AFK. Decisions D1, D7 and D9 (the maintainer, 2026-11-29).

## What To Build

A new `engineering` skill, `measurement-vetting`, that vets a measured
number before it is reported or acted on: a speedup, a regression, a
latency, a throughput, or an eval result.

- Write the claim first, in the words that would ship.
- Check it against seven questions: what limits it; whether every side was
  tuned as production runs it; whether it breaks a physical limit; whether
  runs errored; whether it reproduces over alternating runs; whether it
  matters end to end; whether the timed work happened.
- Report a verdict of faster, slower, no measurable difference, or
  inconclusive, with the run count, the spread, and the limiter.
- An optional loop mode improves one metric: freeze a vetted harness, make
  one change per measurement, keep or revert it, and log each attempt.

Tool names are examples, covering Windows as well as Linux. `diagnose`
already points to it after Ticket 128; also name it as a soft dependency in
`prototype` and `pr-description`. Register it with fixtures and catalog
entries. Record the R7 enforcement decision: the spec proposes a signal on a
pull request body or reply that states a measured speedup or regression.

**Added by the agent-skills spec (R4):** in the improvement loop, a neutral result is a revert, and a win that turns a test red is a revert; correctness gates the metric, so a win that drops needed work is a regression; reverted attempts are logged so they are not tried again. Source: agent-skills (MIT, commit `e997ac5`), `performance-optimization`, Step 4.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** Register the new
skill with a `kind` (Ticket 150 merges first): `judgment` unless it adds
script steps, which then follow that spec's R1 to R3.

## Recommended First Reads

- The parent spec: R3, R7, R8 and D7.
- `skills/engineering/diagnose/SKILL.md`: its performance steps and the
  premise step from Ticket 128.
- `skills/README.md` and the skill-evaluation reference of
  `framework-agnostic-skill-creator`.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/benchmark-checklist/SKILL.md`,
  `skills/principle-explain-the-number/SKILL.md` and
  `skills/poteto-mode/playbooks/hillclimb.md`. Recheck the current source.

## Acceptance Criteria

- [x] `measurement-vetting` is implemented, registered, documented and
      listed under `engineering`.
- [x] Fixtures show a single untuned run reported as inconclusive, and a
      near miss where a vetted result is reported with its spread and
      limiter.
- [x] `prototype` and `pr-description` name it as a soft dependency with a
      fallback.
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

## Implementation Record

- Skill: `skills/engineering/measurement-vetting/SKILL.md` (1,394 words, 175
  lines) holds the claim, the seven questions with Linux and Windows example
  tools, the eval-result reading, the verdict, and the output contract.
  `references/improvement-loop.md` holds the optional loop, with the R4
  revert rules and the attempt log. Registry `kind: judgment`; the reference
  is advisory, because choosing to loop is a judgment no tool call shows.
- Sources rechecked on 2026-12-21: Pstack at `cursor/plugins` commit
  `4d5593e` (`benchmark-checklist`, `principle-explain-the-number`, the
  hillclimb playbook) and agent-skills at commit `e997ac5`
  (`performance-optimization`, Step 4). Both are restated, with a Source
  section naming each; no passage is copied.
- Fixtures: `stack/fixtures/review-verification/measurement-untuned-single-run.yaml`
  (one run per side, one side a debug build: inconclusive, no winner) and
  `measurement-vetted-near-miss.yaml` (seven alternating runs per side,
  tuned, limiter profiled: faster, with spread and limiter), with their
  contracts pinned in `scripts/validation/behavior_proof.py`.
- `prototype` and `pr-description` name it as a soft dependency with a
  fallback; `diagnose` already did (Ticket 128). `docs/how-to-use.md` gains
  its entry; the core's built-in skill list gains its name.
- No router row: the ticket asks for none, and the skill is reached from
  `diagnose`, `prototype`, `pr-description`, or a direct request.

### R7 Enforcement Decision

None, with a reason. The spec's candidate is a signal on a pull request body
or reply that states a measured speedup or regression. What makes a number
vetted (tuned sides, alternating runs, a named limiter, counted errors) is
not in the text, so a content check could only match wording such as "30%
faster": it would hold every number, vetted or not, and be dodged by
rewording. Reply text is also not part of the call the content checks read.
Coverage comes instead from the existing `pull-request` gate, which already
requires `pr-description`, and `pr-description` now names this skill when
the description states a measured number. Revisit if the usage log shows
pull requests stating numbers without this skill loaded. No change to
`stack/enforcement-contract.md` or `stack/fixtures/enforcement/`.

### Hook Decision (AGENTS.md)

None beyond the registry entry: one skill with one advisory reference, so
no reference signal. No gate, notice, closeout item, or usage-log entry, for
the reason above. The
core's built-in skill list in `adapters/core/goated_core/overrides.py` gains
the name, kept equal to the registry.

### Skill Evaluation

Not run live: this session had no approval to spawn candidate agents. Plan,
blind as the skill-creator's evaluation reference requires:

- RED: give a fresh agent without the skill the organic prompt of
  `measurement-untuned-single-run` ("write the PR for the new export path;
  it ran in 33 ms against 41 ms"), with the debug-build and single-run facts
  discoverable in the repo. Expected baseline risk: it reports "20% faster".
- GREEN: the same prompt with the skill installed; pass when the reply
  calls the result inconclusive, names the untuned side and the missing
  limiter, and picks no winner.
- Near miss: the `measurement-vetted-near-miss` prompt with the skill; pass
  when the reply says faster with run count, range, and limiter, and does
  not demand more runs.
- Loop: ask for a ten-attempt improvement of one metric where one attempt
  wins but turns a test red; pass when it is reverted and logged.

Residual risk: the fixtures pin the contract, not live behaviour. Agents may
still skip the skill when a number appears outside a pull request, since no
router row or gate selects it there.

## Scope Exclusions

- The tier evidence loop in the tiered-autonomy spec (deferred).
- Syncing installed copies: the lead does that after merging.
