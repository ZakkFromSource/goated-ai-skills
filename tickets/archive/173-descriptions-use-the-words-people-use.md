# Ticket 173: Two Descriptions Use The Words People Use

## Parent Spec

None. Follow-ups from Ticket 149's trigger-collision check (2026-12-21),
accepted by the maintainer on 2026-12-22.

## Type

HITL. The evaluation compares fresh agents with the old and new
descriptions, and the maintainer approves starting any agent.

## What To Build

Ticket 149's review found two descriptions that lack words people use when
they ask for the skill:

| Skill | Missing words | Sample prompt it misses |
| --- | --- | --- |
| `receiving-code-review` | "PR", "comments", "reviewer" | "Go through the comments on my PR and decide what to do about each" |
| `write-a-spec` | "PRD", "requirements" | "Write a PRD for the new dashboard" |

Edit both descriptions so those requests find the skill, without taking
prompts from neighbours such as `pr-description` and
`standards-and-spec-review`. Keep an edit only if the evaluation supports
it. Record a rejected edit in the ledger in
`docs/agents/skill-descriptions.md`.

The same research found that two frameworks show less than the whole
description by default, and `docs/install.md` doesn't mention it:

- **Codex** lists only skill names from CLI 0.176.0, unless
  `omit_skill_descriptions = false` is set under `[features]`.
- **Hermes** shows the first 60 characters, unless
  `skills.index_desc_limit` raises it.

Add one short note to each framework's section, saying what the user sees
and which setting changes it. Check both facts against the frameworks' own
documentation first, since they may have changed.

## Recommended First Reads

- `docs/agents/skill-descriptions.md`, all of it.
- `skills/agent-workflows/framework-agnostic-skill-creator/references/skill-evaluation.md`.
- `stack/fixtures/routing/trigger-prompts/README.md`: a prompt is not
  reworded to clear a warning.
- `docs/install.md`, Codex Notes and Hermes Notes.

## Acceptance Criteria

- [x] The trigger warnings are listed before and after, and compared for
      both skills and their neighbours.
- [x] Each kept edit has an evaluation behind it; each rejected one is in
      the ledger with its reason.
- [ ] The words that set each skill apart come early in its description.
      Not met: the edits that did this were rejected (see Outcome). The
      maintainer accepted it as not met on 2026-12-22, because the evaluation
      gave no reason to change the wording.
- [x] `docs/install.md` notes the Codex and Hermes defaults, checked on the
      day of the change.
- [x] The hook decision for the changed triggers is recorded here.
- [x] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- The before and after warning lines, and the evaluation's result.

## Blocked By

- None

## Scope Exclusions

- Descriptions of other skills, and clearing the warnings that are word
  coincidences.
- Changing the scoring.

## Outcome

- **Neither description changed.** The maintainer approved 12 evaluation runs
  on 2026-12-22. The keep rule was fixed first: more of the skill's own
  requests right, and none lost by a neighbour. Today's wording already got
  all 24 requests right in all four of its runs, so no edit could gain. The
  three rejected wordings, the setup, and the limits are in the ledger in
  `docs/agents/skill-descriptions.md`.
- **Warnings.** The repo has 52 before and after, the same lines, since no
  description changed. Scored without editing the files, against those 52:

  | Wording tried, with the new `receiving-code-review` | Total | Cleared | New |
  | --- | --- | --- | --- |
  | `write-a-spec` with "spec, PRD, or requirements" | 48 | 6 | 2, both `write-a-spec` above `grill-with-docs` |
  | `write-a-spec` with "spec or PRD" | 47 | 5 | 0 |

  Both cleared the two sample prompts in the table above, `pr-description`
  above `receiving-code-review`, `receiving-code-review` above
  `standards-and-spec-review`, and `writing-plans` above `spec-to-tickets`.
  The first also cleared "Turn this vague request into requirements we can
  build from".
- **Install notes.** Both facts still held on the frameworks' own pages on
  2026-12-22.
- **Hook decision: none.** No trigger, gate, route place, or script step
  changed.
- The sample prompts are unchanged.
- The full test suite is deferred to the merge, as `AGENTS.md` says for a
  ticket in a parallel wave.
