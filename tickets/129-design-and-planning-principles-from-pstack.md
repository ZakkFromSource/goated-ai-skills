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
  - The one-change migration applies when every reader and writer of the old
    interface ships together. When the old shape lives in stored data, a
    wire format, or code the project does not deploy, migrate in phases
    instead (expand/contract): add the new shape beside the old, write both,
    backfill, switch reads, then drop the old shape in a later, separate
    release. Destructive steps come last and alone, and each phase has a
    tested way back.
  - Idempotency detail: derive the key from the intent, not the attempt;
    claim it atomically, since a check followed by an act is a race; reject
    a reused key whose payload differs; treat an unknown outcome, such as a
    timeout, as its own state, recorded before the call; and keep keys
    longer than the longest path that can redeliver the same intent.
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
- In [agent-skills](https://github.com/addyosmani/agent-skills) (MIT, at
  commit `e997ac5`): the Database Schema Migrations (Expand/Contract)
  section of `skills/deprecation-and-migration/SKILL.md`, and the Honouring
  an Idempotency Key section of `skills/api-and-interface-design/SKILL.md`.
  Rewrite in GOATED's words; a closely copied passage carries the MIT
  notice.

## Acceptance Criteria

- [ ] `software-design-principles` carries the four rules, each pointing to
      where its detail lives. The migration rule states when the one-change
      form applies and when expand/contract applies instead, and the
      idempotency rule covers the key's origin, atomic claim, payload
      mismatch, unknown outcomes and retention.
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

## Hook Support Decision (R7)

Recorded at implementation. No reference file was added or renamed: the new
detail extends existing references, so the registry is unchanged.

- **`software-design-principles`: none.** The four rules' detail lives in
  `errors.md` (`#illegal-states`, `#idempotency`), `decoupling.md`
  (`#migration`) and `complexity-and-modules.md` (`#domain-state`). Those
  references already carry `design-reads` signals: a new code file or public
  definition selects `complexity-and-modules.md`, error-handling words select
  `errors.md`, and the third code file a turn edits selects `decoupling.md`.
  The widened Read-now conditions (code that may run twice, outside data to
  parse, domain state, an interface or stored shape to replace) are design
  judgments that word matches cannot see reliably; tokens such as `retry` or
  `status` would fire on far more edits than they serve. The core's signals
  stay as they are, and the skill's own Read-now lists cover the gap. No gate,
  closeout item or contract text changes, so no conformance scenario is due.
- **`writing-plans`: none.** The rerunnable-tool and check-per-unit rules
  change what a plan contains, not when the skill loads, and a plan's content
  is not a tool event the core can judge.
- **`code-refinement`: none.** The constraint-comment rule is a move inside
  an existing refinement; triggers, route place and loading are unchanged.

## Blocked By

- None.

## Scope Exclusions

- Pstack principles already covered or not chosen, such as experience first
  and never block on the human.
- Syncing installed copies: the lead does that after merging.
