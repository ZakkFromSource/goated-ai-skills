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

- [ ] The trigger warnings are listed before and after, and compared for
      both skills and their neighbours.
- [ ] Each kept edit has an evaluation behind it; each rejected one is in
      the ledger with its reason.
- [ ] The words that set each skill apart come early in its description.
- [ ] `docs/install.md` notes the Codex and Hermes defaults, checked on the
      day of the change.
- [ ] The hook decision for the changed triggers is recorded here.
- [ ] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- The before and after warning lines, and the evaluation's result.

## Blocked By

- None

## Scope Exclusions

- Descriptions of other skills, and clearing the warnings that are word
  coincidences.
- Changing the scoring.
