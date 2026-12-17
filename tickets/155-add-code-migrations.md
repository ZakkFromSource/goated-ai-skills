# Ticket 155: Add Code Migrations

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R6, the migrations row and
the `code-migrations` paragraph, R7, R8; AC7, AC9, AC10, AC11, AC12)

## Type

AFK. Decisions D8 and D9 (the maintainer, 2026-11-30), and D14 (an agent
decision flagged for review, covered by the maintainer's approval of the
spec).

## What To Build

A new `engineering` skill, `code-migrations`, of kind `hybrid`, for moving a
codebase from one API, library or pattern to another, renaming across a
codebase, or applying a codemod.

- **Judgment:** plan expand, migrate and contract; size batches from
  evidence; hand wide migrations to `spec-to-tickets` for slicing.
- **Scripts:** count the call sites a recipe matches; apply a recipe through
  the target project's toolchain or a language-agnostic syntax-tree tool, as
  a dry run by default; confirm no old usage remains before the contract
  step.
- **Recipes** ship with the skill as examples for that syntax-tree tool. Tool
  names stay examples; a missing tool is reported and the written fallback
  used, never installed.
- **Scope:** stored-data and schema migrations stay out (D14); they belong
  to the expand/contract rule and `code-security-review`'s persistence
  surface.

Register it with routing fixtures (including negative ones for schema and
data migrations), behavior fixtures, a router-table entry, and catalog lines
in `README.md` and the engineering README. `toolchain`-tier recipes are tested
with the tool pinned as a maintainer dev dependency, reviewed with
`code-security-review`; if it cannot run in CI, the registry entry records
that. Add the `Unreleased` changelog line.

The golden harness (`scripts/validation/golden.py`) runs only Python
scripts, and fails any other script loudly. A recipe in another form, such as
a syntax-tree tool's rule file, extends the harness with how to run that form,
with a harness test, in the same change (a Ticket 150 follow-up).

Load `code-security-review` for this change: the apply step runs outside
tools and writes code (R8). Record the enforcement decision: advisory (R7).

## Recommended First Reads

- The parent spec: R6, R8, Risks and D14.
- `skills/README.md` and one recent new skill with its registry entry and
  fixtures.
- `skills/engineering/spec-to-tickets/references/ticket-slicing-templates.md`
  (Wide-Refactor Sequence).
- `skills/engineering/software-design-principles/` for the expand/contract
  rule (Pstack D11).
- `stack/fixtures/routing/`.

## Acceptance Criteria

- [ ] The skill, its scripts, recipes, registry entry, router entry and
      catalog lines exist, under the soft line cap.
- [ ] Golden cases cover the count, a dry-run apply that changes nothing, an
      apply, and the no-old-usage check.
- [ ] Routing fixtures send code migration requests here, and schema or data
      migration requests elsewhere.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded.
- [ ] No tool is named as a requirement; no private context.
- [ ] `code-security-review` ran on the apply step and the dev dependency,
      and its result is recorded.
- [ ] The enforcement decision is recorded; the changelog line is added; the
      three repo checks pass.

## Expected Proof

- Golden cases, routing and behavior fixtures, the evaluation record, and
  the repo checks.

## Blocked By

- `tickets/150-script-foundation.md`
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Scope Exclusions

- Database, schema or stored-data migrations.
- Changes to `spec-to-tickets` slicing rules or the expand/contract rule.
