# Ticket 129: Design And Planning Principles From Pstack

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R6, R7; AC6, AC7,
AC10)

## Type

AFK. Decision D3 (the maintainer, 2026-11-29).

## What To Build

Add the Pstack principles GOATED lacks to the skills that own design,
planning and refinement, instead of as separate skills.

- **`software-design-principles`** gains four rules, with reference
  sections where detail is needed: make operations idempotent; migrate
  callers and delete the old interface in one change; make illegal states
  unrepresentable and parse outside data once at the boundary; encode
  domain state as a state machine or table, not scattered conditionals. The
  current references have no coverage of idempotency, legacy-interface
  removal, or type-level state design.
- **`writing-plans`**: for non-trivial bulk work, plan a rerunnable script
  or codemod, prove it on the first unit, then apply it. Every unit ends in
  a check before the next starts.
- **`code-refinement`**: when a comment states a constraint, such as "do
  not remove" or "keep in sync with X", offer a type, test or lint that
  enforces it, then remove the comment. Only this idea is taken from
  Pstack's `no-comments`; comments that explain invariants and surprises
  stay, as rule 12 of `software-design-principles` says.

A new or renamed reference file gets its `references` entry in
`stack/goated-stack.yaml`, with a signal or an advisory reason. Record the
R7 enforcement decision for each skill.

## Recommended First Reads

- The parent spec: R6's three rows, R7 and D3.
- `skills/engineering/software-design-principles/SKILL.md` and the
  references its new rules would extend.
- `skills/engineering/writing-plans/SKILL.md`.
- `skills/engineering/code-refinement/SKILL.md`.
- `skills/README.md`: Reference Declarations.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`): the
  `principle-make-operations-idempotent`,
  `principle-migrate-callers-then-delete-legacy-apis`,
  `principle-type-system-discipline`, `principle-model-the-domain`,
  `principle-build-the-lever` and `principle-sequence-verifiable-units`
  skills, and `skills/no-comments/SKILL.md` step 5.

## Acceptance Criteria

- [ ] `software-design-principles` carries the four rules, each pointing to
      where its detail lives.
- [ ] `writing-plans` carries the rerunnable-tool and check-per-unit rules.
- [ ] `code-refinement` carries the constraint-comment rule without
      weakening the rule that keeps invariant comments.
- [ ] Registry entries match any reference file added or renamed, and the
      R7 decisions are recorded.
- [ ] All three skills stay under the soft line cap, and the repo checks in
      `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, and fixtures where a skill's behavior
  changes.

## Blocked By

- None.

## Scope Exclusions

- Pstack principles already covered or not chosen, such as experience first
  and never block on the human.
- Syncing installed copies: the lead does that after merging.
