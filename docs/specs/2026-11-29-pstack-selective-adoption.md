# Selective Pstack Skill Adoption

## Status

Approved, 2026-11-29, and sliced into Tickets 128 to 137
([order](../../tickets/pstack-selective-adoption-order.md)). The maintainer reviewed a
comparison of Pstack against GOATED on 2026-11-29 and accepted its adoption
list, with the changes in [Decisions](#decisions). The model-tiered autonomy
ideas from the same review have their own spec,
[Model-Tiered Autonomy, Track 1](2026-11-29-model-tiered-autonomy.md).

## Mode

Full.

## Problem

[Pstack](https://github.com/cursor/plugins/tree/main/pstack) is an MIT
licensed Cursor plugin of 62 skills, 22 playbooks, and 2 agents, read at
commit `4d5593e` (version 0.15.49). Its strongest ideas are about proof: a
claim counts only when a run backs it. GOATED already has the stronger
structure, so it gains most by taking those proof habits, not Pstack's shape.

The comparison found five gaps no GOATED skill covers:

1. No way to build a harness that drives the real app and captures evidence,
   although `verification-before-completion` and `tdd` demand that evidence.
2. No review that asks what a change breaks outside its diff.
3. No method for trusting a measured number, such as a speedup, a latency, or
   an eval result.
4. No correctness review whose findings must each be reproduced by a run.
5. No shared check for AI writing tells across the six skills that write
   prose.

It also found smaller ideas that would make existing skills more concrete.
Without a contract, these could arrive as a pile of thin skills, a second
router, Cursor-specific paths, or model names in portable skills.

## Goals

- Close the five gaps with five new skills, each portable and each with a
  standalone fallback.
- Sharpen existing skills where Pstack shows a concrete, missing technique.
- Decide, for every new skill and upgrade, how the enforcement adapter
  supports it, and ship that support in the same change.
- Keep one router, one owner per fact, and proportional routing.

## Non-Goals

- Do not create a skill named `poteto-mode` or any other second router. Its
  design choices are absorbed into existing GOATED skills and, for autonomy,
  into the tiered-autonomy spec.
- Do not adopt the 24 `principle-*` skills as separate skills.
- Do not add model names, model routing, Cursor paths, `cursor-team-kit`
  references, or Pstack's persona voice.
- Do not adopt these Pstack skills: `setup-pstack`, `poteto-help`, `how`, `architect`, `bro`,
  `in-your-own-words`, `ketchup`, `ketchup-video`, `recall`, `reflect`,
  `tdd`, `typescript-best-practices`, `make-bot-ui`, or the Benny pack.
- Do not adopt formal verification or `teach` in this spec. Both are deferred.
- `automate-me` and the four autonomy playbooks belong to the tiered-autonomy
  spec, because they depend on its trust config.

## Requirements

### R1: `app-verification-harness`

A new skill generates a project-local skill that launches the target
project's app, checks that it is healthy, drives features the way a user
does, captures evidence, and cleans up. A feature map lists each user-facing
feature, how to reach it, how to drive it, and what end state proves it. A
second mode audits the map against source and one live pass, and ships only
proven corrections.

It keeps Pstack's proof rules: the generated skill is run end to end once
before handover; cleanup never deletes evidence; a journey is never weakened
to make it pass; and a run stops only what it started. It writes to the
framework's skill location, not `.cursor/skills/`, and asks before installing
a driver dependency.

Source: `create-verification-skill` and `maintain-verification-skill`.

### R2: `change-impact-review`

A new skill finds what a change can break outside its diff, such as wire
formats, stored data, flags, other readers of the same bytes, pinned library
internals, and timing. It names the one fact the change is safe because of
and reports how far that fact got on an evidence ladder: stated, pointed at a
line, reasoned through, run, reproduced in the app. A fact it could not run
is reported as unproven.

Source: `blast-radius`.

### R3: `measurement-vetting`

A new skill vets a measured number before it is reported or acted on. The
claim is written first, then checked against seven questions: what limits
it, whether every side was tuned, whether it breaks a physical limit,
whether runs errored, whether it reproduces over alternating runs, whether it
matters end to end, and whether the timed work happened. The verdict is
faster, slower, no measurable difference, or inconclusive. An optional loop
mode improves one metric: freeze a harness, make one change per measurement,
keep or revert it, and log each attempt.

Tool names are examples, not requirements, and cover Windows as well as
Linux. The skill also covers eval results.

Source: `benchmark-checklist`, `principle-explain-the-number`, and the
hillclimb playbook.

### R4: `adversarial-review`

A new skill states a change's intent, then gives one or more independent
reviewers one brief: break this, prove each finding with a run, and report
only what was run. Each finding's command is rerun, and only findings whose
output shows a failure that breaks the intent survive. The report lists
verified findings and, per reviewer, how many were dropped and why. It runs
with one reviewer in sequential passes when subagents are unavailable or not
approved, and uses different models only when the user has configured them.

Source: `interrogate`.

### R5: `deslop`

A new skill removes AI writing tells from prose, such as stock vocabulary,
"not just X but Y", forced threes, filler, stacked hedges, generic endings,
figurative verbs, and one thing under several names. Rules have stable ids
that other skills can cite. House-style rules, such as no dashes and no colon
connectors, form a profile the user can turn off, because they are taste
rather than clarity.

`documentation-writer`, `pr-description`, `commit-message`, `handoff`,
`retrospective`, and `goated-prompt` take it as a soft dependency, each with a
fallback when it is not installed.

Source: `unslop`.

### R6: Upgrades to existing skills

Each upgrade adds a technique to one skill without adding a route.

| Skill | Upgrade | Pstack source |
| --- | --- | --- |
| `retrospective` | Fix a mistake class at the highest level that works: architecture, then types, then a lint whose error names the fix, then a test, docs last. A class counts once it has happened twice. Prove each new check fails on a real past mistake. Keep a table pairing each rule with what enforces it | `correct` |
| `tdd` | Stop tautological tests reaching the suite. Move the tautology check from the advisory `testing-anti-patterns.md` into the workflow. Every new or changed test that has no RED evidence, such as a regression or coverage test written after the code, must be shown to fail: break the code it guards, run it, then restore. Widen the tautology list to tests that assert a mock returns what it was set up to return, tests that check only that no error was raised or a result exists, and tests that rebuild the expected value with the code's own logic | `correct`, `create-formal-verification-skill` ("a check you have never seen fail proves nothing"), maintainer request |
| `knowledge-retrieval` | Commit history and pull request discussion as a source family for questions about why something is built a certain way. Cite what authors wrote and mark inference | `why` |
| `diagnose` | When two or more fixes that share one premise fail the same check, write the premise down and test it before the next fix. Point performance symptoms to `measurement-vetting` | `principle-attack-the-premise` |
| `verification-before-completion` | Report how far each key claim got on R2's evidence ladder. Verdicts are verified, not verified, or inconclusive, and inconclusive is not a pass. A check that passes too easily is suspected first | `blast-radius`, `figure-it-out` |
| `software-design-principles` | Make operations idempotent, with the key derived from the intent, claimed atomically, checked against its payload, and kept past every redelivery path. Migrate callers and delete the old interface in one change when they ship together; when the old shape lives in stored data, a wire format or code the project does not deploy, migrate in expand/contract phases instead (D11). Make illegal states unrepresentable and parse outside data once at the boundary. Encode domain state as a state machine or table, not scattered conditionals | Architecture principles; agent-skills `deprecation-and-migration` and `api-and-interface-design` (D11) |
| `writing-plans` | For non-trivial bulk work, plan a rerunnable script or codemod, prove it on the first unit, then apply it. Every unit ends in a check before the next starts | `principle-build-the-lever`, `principle-sequence-verifiable-units` |
| `subagent-driven-development` | Declare a race's selection rule before spawning. A result missing the commits or method its brief named is respawned once, then recorded as a gap, and a gap never counts as a pass. A worker lists every issue it can prove. The brief's bar is the whole bar | `swarm`, `poteto-mode` worker brief |
| `prototype`, `design-codebase-architecture` | A bakeoff mode: a rubric of three to six points, written before fan-out and hidden from candidates; pick a base by rubric, then graft the best parts of the others by hand; wild divergence means the frame was under-specified | `arena` |
| `goated-prompt` | Before rewriting, ask what a top professional would add, what raw material they would start from, which methods they would use, and what outside check would show the result is right | `sharpen` |
| `grill-me`, `grill-with-docs`, `write-a-spec` | When a description could name more than one problem, list the two or three candidates with the sign that tells each apart | `reframe` |
| `documentation-writer` | One Diátaxis mode per document (tutorial, how-to, reference, explanation). Sentence limits from Simplified Technical English. Global English rules for unambiguous pronouns and modifiers | `technical-writing` |
| `pr-description`, `commit-message` | A pull request body is a briefing a reviewer reads in under a minute, so link logs and tables instead of pasting them | `technical-writing` |
| `handoff` | An optional append-only decision log for long or unattended work: one row per decision with an evidence pointer, a start row per run, and an audit of the log against what happened before handback | `show-me-your-work` |
| `code-refinement` | When a comment states a constraint, such as "do not remove" or "keep in sync with X", offer a type, test, or lint that enforces it, then remove the comment | `no-comments` |
| `framework-agnostic-skill-creator` | In skill evaluation: keep evaluation words out of anything candidates see; use an organic user prompt; never ask candidates which skills they applied; the judge sees sanitized labels; grade skill-following from what was read and done, not self-report | Eval playbook |
| Shared policy (`stack/AGENTS.md`) | Under Communication: a recommendation is a judgment, so decline scope that does not earn its place | `poteto-mode` autonomy section |

### R7: Enforcement for every new skill and upgrade

Each new skill, and each upgrade that changes when a skill should load, gets
an enforcement decision recorded in its ticket: a new gate, a change to an
existing gate or closeout item, a notice, a registry reference signal, or
none with a reason. Candidates to evaluate:

- `measurement-vetting`: a signal on a pull request body or reply that states
  a measured speedup or regression.
- `change-impact-review`: a signal on changes to shared data shapes, public
  interfaces, or wire formats.
- `adversarial-review`: a reviewer template that `review-intake` recognizes,
  so its findings route to `receiving-code-review`.
- `deslop`: part of the `pull-request` and `commit` content checks.
- `diagnose`: the premise step named in the `repeated-failure` hold text.
- `tdd`: a registry signal that sends a test-file write without RED evidence
  to the tautology check, in place of today's advisory-only entry for
  `testing-anti-patterns.md`.
- `app-verification-harness`: a notice when a project has no harness and the
  `Proof` item asks for behavior proof.

A ticket that adds or changes an enforced rule updates
`stack/enforcement-contract.md` and adds conformance scenarios under
`stack/fixtures/enforcement/` for holding, each way it clears, and a near
miss, as `AGENTS.md` requires. Every rule change is made once, in the shared
core.

### R8: Existing boundaries hold

New skills follow the lean schema and body sections in `skills/README.md`,
stay under the soft 300-line cap, and state each dependency as hard, soft, or
graceful fallback. Each is registered in `stack/goated-stack.yaml` with its
`references` entries and signals, with fixtures under `stack/fixtures/` and
catalog entries in `README.md` and the category READMEs, in the same change.
Ideas are rewritten in GOATED's own words; copying a substantial Pstack
passage carries its MIT notice.

## Acceptance Criteria

- [ ] AC1: `app-verification-harness` is implemented, registered, documented,
      and covered by fixtures. A maintainer-approved trial on one real target
      project generates a harness skill that launches, drives one mapped
      feature, keeps its evidence after cleanup, and passes its own audit
      mode.
- [ ] AC2: `change-impact-review` is implemented, registered, documented, and
      covered by fixtures that show a safety fact reported as unproven when no
      run backs it.
- [ ] AC3: `measurement-vetting` is implemented, registered, documented, and
      covered by fixtures that show a single untuned run reported as
      inconclusive.
- [ ] AC4: `adversarial-review` is implemented, registered, documented, and
      covered by fixtures that show an unreproduced finding dropped and a
      single-agent run producing the same report shape.
- [ ] AC5: `deslop` is implemented, registered, and documented, and each
      of the six writing skills names it as a soft dependency with a
      fallback.
- [ ] AC6: Each upgrade in R6 is present in its skill or reference and keeps
      the skill under the soft line cap.
- [ ] AC6a: `tdd` fixtures show a test added without RED evidence asked to
      fail on broken code before it counts, and a tautological assertion
      flagged with an independent expected value proposed.
- [ ] AC7: Each ticket records its R7 enforcement decision. Every new or
      changed rule appears in `stack/enforcement-contract.md` with conformance
      scenarios for holding, each clear way, and a near miss.
- [ ] AC8: No tracked file added by this work names `poteto-mode` as a skill to
      create, contains a model name, a `.cursor/` path, or private context.
- [ ] AC9: Skill evaluation per `framework-agnostic-skill-creator` runs for
      each new skill, or its plan and residual risk are recorded.
- [ ] AC10: `uv run python scripts/validate_skills.py`,
      `uv run python -m unittest discover -s tests -v`, and
      `uv run python scripts/compare_v1_v2_context.py` pass after each
      ticket.

## Proof Surface

The validator, the unit tests and conformance fixtures, the context
comparison script, and skill evaluation runs. AC1 also needs a live trial on
a target project.

## Constraints

- Installed skills must not depend on this repository's root files.
- New skills must work in any framework and stay usable without the adapter.
- Subagent use follows the user's instructions; the skills never require it.
- Recheck the Pstack source at ticket time, since it releases often.

## Decisions

| Decision | Outcome | Source |
| --- | --- | --- |
| D1 | Adopt the five new skills in R1 to R5 | Maintainer review, 2026-11-29 |
| D2 | `poteto-mode` is not created as a skill; its design choices are absorbed | Maintainer, 2026-11-29 |
| D3 | The 24 principles are absorbed into existing skills, not added as skills | Maintainer review, 2026-11-29 |
| D4 | Formal verification and `teach` are deferred | Maintainer review, 2026-11-29 |
| D5 | Every new skill or upgrade ships with its enforcement support (R7) | Maintainer, 2026-11-29 |
| D6 | Two specs: this one, and tiered autonomy | Maintainer, 2026-11-29 |
| D7 | R3 is named `measurement-vetting`, not `benchmark-checklist` | Maintainer, 2026-11-29 |
| D8 | R5 is named `deslop` | Maintainer, 2026-11-29 |
| D9 | `deslop` joins `productivity`; the other four new skills join `engineering` | Maintainer, 2026-11-29 |
| D10 | `tdd` is upgraded to stop tautological tests (R6) | Maintainer, 2026-11-29 |
| D11 | R6's one-change migration rule is scoped to code that ships together; stored data, wire formats and outside consumers use expand/contract, and the idempotency rule gains agent-skills' key-handling detail | Maintainer, 2026-11-30, after a review of addyosmani/agent-skills |

## Rollout

Each phase can start once the one before it is accepted. Tickets within a
phase can run in parallel when their write scopes do not overlap.

1. **Phase A: upgrades with no new dependency.** `retrospective`, `diagnose`,
   `verification-before-completion`, `tdd`, `software-design-principles`,
   `writing-plans`, `subagent-driven-development`, `knowledge-retrieval`,
   `code-refinement`, the skill-evaluation reference, and the shared policy
   line.
2. **Phase B: `deslop`**, then the writing-skill upgrades that depend on
   it: `documentation-writer`, `pr-description`, `commit-message`,
   `goated-prompt`, the grill skills, and `write-a-spec`.
3. **Phase C: `measurement-vetting`, `change-impact-review`, and
   `adversarial-review`**, plus the `prototype` and architecture bakeoff
   mode and the `handoff` decision log.
4. **Phase D: `app-verification-harness`**, proven on a real target project.

## Risks

- **Skill count grows by five.** More skills compete for triggers. Mitigation:
  each new skill gets a router gate and trigger fixtures, and thin ideas go
  into existing skills instead.
- **New gates add friction.** Recent rounds worked to cut hold friction.
  Mitigation: R7 allows "none, with a reason", and any new gate starts as
  justified-skip.
- **Style rules read as taste.** Mitigation: `deslop` separates clarity
  rules from a house-style profile.
- **The name `deslop` is also used by Cursor's `cursor-team-kit` plugin.** A
  user who installs both may see two skills with one name. Mitigation: the
  install docs note the clash, and the skill's description says what it
  covers.
- **Pstack drifts.** Mitigation: pin the commit read, and recheck at ticket
  time.

## Open Questions

None.

## Sources

- [Pstack](https://github.com/cursor/plugins/tree/main/pstack), commit
  `4d5593e`, read 2026-11-29. The skills named in each requirement.
- [agent-skills](https://github.com/addyosmani/agent-skills), MIT, commit
  `e997ac5`, read 2026-11-30: the expand/contract and idempotency-key
  sections behind D11.
- [Selective Upstream Skill Adoption](2026-07-26-selective-upstream-skill-adoption.md):
  the shape of the previous adoption round.
- `AGENTS.md`: registry, fixture, catalog, and enforcement update rules.
- `stack/enforcement-contract.md`: the gates and closeout items R7 extends.
- `skills/README.md`: the lean schema, body sections, and reference
  declarations.
