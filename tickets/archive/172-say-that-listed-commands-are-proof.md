# Ticket 172: Skills Say That A Listed Command Can Count As Proof

## Parent Spec

None. A follow-up from the review of Ticket 167 (2026-12-21), accepted by
the maintainer on 2026-12-22.

## Type

AFK.

## What To Build

Since Ticket 167, an enforcement adapter counts a command in a project's
Commands And Checks table as a check, so running it can clear the
closeout's Proof item. A row counts when its Command cell is one code span
and nothing else.

Two skills write that table, `quality-gates` and
`project-standards-calibration`, and neither says so. An agent following
them can list a setup or preview command that then counts as proof of
testing. This repo's own table had that fault: its sync tool's dry run
counted until words were added to its cell.

- Both skills say it where they tell the agent to write the table: a cell
  holding only a code span marks a check, and a command that checks nothing
  (a setup step, a formatter, a dry run) stays out or gets words beside its
  code span.
- They say it portably. The skills work without an adapter, so this is "an
  enforcement adapter may count it", with no harness, tool or repo path.
- The event-model schema's description of `context_docs` says only the
  orientation hold and the closeout note use it. Add that the core reads the
  standards profile's listed checks through it.

`project-standards-calibration` is at 1,496 words. Make room by moving a
section to a directly linked reference, not by trimming a rule (Ticket 168).

## Recommended First Reads

- `stack/enforcement-contract.md`, "A check the project lists".
- `skills/engineering/quality-gates/SKILL.md`, step 6, and its
  `references/writing-checks-and-ci.md`.
- `skills/agent-workflows/project-standards-calibration/SKILL.md`, the
  Commands And Checks part of its output.
- `docs/agents/project-standards.md`, the split rule, and its Commands And
  Checks table as an example.
- `stack/schemas/enforcement-event-model.schema.json`, `context_docs`.

## Acceptance Criteria

- [x] Both skills state the rule at the step that writes the table, and
      nothing in them needs an adapter or this repo.
- [x] No rule left either skill. If one moved, the ticket names where it
      lives now, and a new reference file is in the registry with its signal
      or advisory reason.
- [x] Both `SKILL.md` files stay at or under 1,500 words.
- [x] The schema description matches what the core does.
- [x] The hook decision is recorded here (expected: none, since the core
      already reads the table).
- [x] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- The validator, with its near-limit line, and the tests for the files
  touched.

## Blocked By

- None

## Scope Exclusions

- Changing what counts as a check, which is Ticket 170.
- Changing the table's columns.

## Outcome

- The rule is in step 6 of `quality-gates` and step 7 of
  `project-standards-calibration`, the steps that write the table.
- Moved, word for word: step 6's code-style rules in
  `project-standards-calibration` (when evidence settles the style, the
  posture question and its choices, how to record the answer or a skipped
  question, and never storing programming level) now live in its
  `references/code-style-posture.md`. Step 6 says to read it before asking
  or recording anything about style. No other rule moved or was removed.
- The new reference is in the registry with an advisory reason: whether a
  project's style is still undecided is a judgment no tool call shows.
- Word counts: `project-standards-calibration` 1,383, `quality-gates` 1,380.
  The first is no longer on the validator's near-limit line, so the pinned
  output in `tests/test_validator_compatibility.py` drops it.
- **Hook decision: none.** The core already reads the table (Ticket 167), and
  neither skill's triggers, gate, route place, or script steps changed. The
  new reference is advisory, so it adds no read hold.
- The full test suite is deferred to the merge, as `AGENTS.md` says for a
  ticket in a parallel wave.
