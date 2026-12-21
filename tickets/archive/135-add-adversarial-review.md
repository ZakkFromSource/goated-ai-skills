# Ticket 135: Add `adversarial-review`

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R4, R7, R8; AC4,
AC7, AC8, AC9, AC10)

Also `docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4; AC4), for the agent-skills addition at the end of What To Build.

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

**Added by the agent-skills spec (R4):** an in-flight mode for decisions made before there is code to run: the reviewer gets the artifact and its contract but never the author's claim; reasoning is stripped but contradicting evidence kept; findings are classified, first match wins, as contract misread, valid and actionable, valid trade-off, or noise; the loop stops after three cycles and escalates; two or more cycles with real findings and none acted on are flagged; a RED test counts as the doubt step for claims about behavior; a second model is used only with the user's consent each time. `receiving-code-review` classifies reviewer findings in the same order. Source: agent-skills (MIT, commit `e997ac5`), `doubt-driven-development`.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** Register the new
skill with a `kind` (Ticket 150 merges first): `judgment` unless it adds
script steps, which then follow that spec's R1 to R3.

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

- [x] `adversarial-review` is implemented, registered, documented and
      listed under `engineering`.
- [x] Fixtures show an unreproduced finding dropped, and a single-agent run
      producing the same report shape.
- [x] The R7 decision is recorded; if `review-intake` learns the new
      template, the contract and its scenarios cover it.
- [x] Skill evaluation runs, or its plan and residual risk are recorded, and
      the repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, the fixtures, any conformance scenarios,
  and the evaluation record.

## Blocked By

- Phase B of the parent spec: Tickets 131 and 132.
- `tickets/150-script-foundation.md`, for the registry `kind`
  (deterministic-skills spec R5).

## Scope Exclusions

- Configuring per-role models (tiered-autonomy track 2).
- Syncing installed copies: the lead does that after merging.

## Implementation Record

### R7 Enforcement Decision

`review-intake` learns the new reviewer template. `adversarial-review` ships
`references/reviewer-brief.md`, and the shared core recognizes a brief that
follows it (headings `Adversarial Mode`, `Contract`, `Artifact`,
`Break This`, and `Required Report Format` with its `Status` line):

- **`spawn` gate:** the brief joins the spawn templates, so a spawn briefed
  from it passes once `adversarial-review` counts as loaded and the brief was
  read whole. Without this, every adversarial reviewer would be held unless
  `handoff` or `subagent-driven-development` was loaded, and its brief would
  have to follow another skill's template.
- **`review-intake` gate:** once an adversarial reviewer started now reports
  in the turn, a code edit waits for `receiving-code-review`, as after the
  reviewer prompt. This is the spec's R7 candidate: the findings route to
  the skill that classifies them before anything is fixed.
- **Review closeout item:** unchanged. An adversarial reviewer does not meet
  it, because it reviews correctness only, not spec fit or standards.
- How the reviewer prompt's briefs hold and clear is unchanged; the change
  only adds a template (`contracts.INTAKE_TEMPLATES`).

Contract: the `spawn` and `review-intake` rows, the Spawn brief content
check, and Reviewer Agents in `stack/enforcement-contract.md`. Scenarios in
`stack/fixtures/enforcement/writes.yaml`: the hold and its clear by proof,
by skip line, and by a person's skip after an adversarial reviewer; a near
miss (a single-agent review in sequential passes starts no reviewer); and a
`spawn` hold for an adversarial brief that drops a heading.

### Hook Decision (AGENTS.md)

- Gate: the template recognition above; no new gate.
- Registry reference signals: `reviewer-brief.md` is `existing-rule` on the
  `spawn` gate; `in-flight-mode.md` is advisory, since whether code exists
  to run yet is a judgment no tool call shows.
- Notice, closeout item, usage-log entry: none. The skill adds no closeout
  claim of its own, and the usage log already records every skill load.
- Router: no row. The skill is reached by name or by its description, and
  the router stays at its current word count.
- The core's built-in skill list (`overrides.py`) and the regenerated
  skill-usage registry fixture include the skill.

### receiving-code-review

Step 4 tests a reviewer's finding in the in-flight order first, first match
wins, and maps each class onto the existing four statuses: contract misread
is `unclear`, valid and actionable is `accepted`, a valid trade-off is a
`user decision` or a documented rejection, and noise is a rejection naming
the missing context. That `SKILL.md` was already over the 1,500-word
threshold (1,660 words) before this ticket, so, at the maintainer's request,
the detail of steps 5 to 8 moved into two advisory references,
`references/acting-on-feedback.md` (routes, one item at a time, design
discipline) and `references/responding.md` (replies), with no rule removed.
The skill is now 1,448 words and leaves the over-threshold list.

### Skill Evaluation

Live evaluation was not run: this session had no approval to start
candidate agents. Plan, following `framework-agnostic-skill-creator`:

1. RED baseline without the skill, from an organic prompt such as "try to
   break the retry change on this branch": record whether the agent reports
   unrun findings, keeps a reviewer's claim without rerunning it, or fixes
   code during the review.
2. GREEN with the skill on the same prompt and repo: grade from what was run
   and reported, not self-report: every kept finding has a rerun command, the
   Dropped table counts per reviewer, and no fix landed.
3. Fallback run with subagents not approved: the same report shape, with the
   independence line.
4. In-flight run on a plan with no code: the claim withheld from the
   reviewer, the four classes in order, and a stop by the third cycle.

Residual risk: the skill's behavior is checked by fixtures and desk review
only; an agent may still keep a plausible finding without rerunning it, or
pass the author's claim to the reviewer.

### Notes

- No `CHANGELOG.md` line, by the maintainer's standing decision until
  `v2.0.0`.
- `docs/how-to-use.md` has an `adversarial-review` entry (review fix).

### Review Fixes

- Only a person's skip of `handoff` or `subagent-driven-development` stands
  down the `spawn` gate (`contracts.SPAWN_SKIP_SKILLS`). Adding the
  adversarial template had let `skip adversarial-review` turn off the brief
  check for every spawn. A `handing-on.yaml` scenario shows that skip leaves
  an ordinary brief held, and the contract's `spawn` row says so.
- The no-skill `spawn` hold text names `adversarial-review`'s reviewer brief.
- A `closeout.yaml` scenario shows an adversarial reviewer meets no Review
  item.
- The skill's Purpose names `change-impact-review` as a neighbour, and the
  Claude Code adapter README lists the brief among the spawn templates.
