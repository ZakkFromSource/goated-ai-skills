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

- [ ] `measurement-vetting` is implemented, registered, documented and
      listed under `engineering`.
- [ ] Fixtures show a single untuned run reported as inconclusive, and a
      near miss where a vetted result is reported with its spread and
      limiter.
- [ ] `prototype` and `pr-description` name it as a soft dependency with a
      fallback.
- [ ] The R7 decision is recorded, with contract rows and scenarios for any
      enforced rule.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded, and
      the repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, the fixtures, and the evaluation record.

## Blocked By

- Phase B of the parent spec: Tickets 131 and 132.
- `tickets/150-script-foundation.md`, for the registry `kind`
  (deterministic-skills spec R5).

## Scope Exclusions

- The tier evidence loop in the tiered-autonomy spec (deferred).
- Syncing installed copies: the lead does that after merging.
