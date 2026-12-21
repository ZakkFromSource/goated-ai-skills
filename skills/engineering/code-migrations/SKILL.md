---
name: code-migrations
description: Use when moving a codebase from one API, library, or pattern to another, renaming something across a codebase, or applying a codemod. Not for database, schema, or stored-data migrations.
metadata:
  goated-category: engineering
---

# Code Migrations

## Purpose

Move code from an old form to a new one, such as a replaced API, a library
swap, a new call pattern, or a codebase-wide rename, without leaving callers
behind or both forms drifting apart.

A script does the mechanical parts: it counts the sites a recipe matches,
applies the recipe as a dry run first, and confirms no old usage remains
before the old form is removed. The agent does the judgment: whether the
migration ships in one change or in expand, migrate, and contract phases, how
large each batch is, and whether each rewrite is right.

Scope against neighbors:

- Stored-data, schema, and database migrations are out of scope. They follow
  the expand/contract rule in `software-design-principles` and the
  persistence surface of `code-security-review`.
- `software-design-principles` owns the rule for when a replacement needs
  phases. This skill applies it to code and does not restate or change it.
- `spec-to-tickets` slices a migration too wide for one safe ticket, with its
  Wide-Refactor Sequence. This skill supplies the counts that size its
  batches.

## Inputs

- The old form and the new one, and why the old one is going.
- Where the old form's readers and callers live: code that ships with this
  project, or code it does not deploy, such as other services, published
  packages, or another team's code.
- The project's checks, such as tests, type checks, and builds, and any
  codemod or refactoring tool the project already uses.
- The approval that covers changing the project's files.

## Dependencies

Hard: None.

Soft:
- software-design-principles for the one-change-or-phases decision and the
  expand/contract rule
- spec-to-tickets when the migration is too wide for one safe ticket
- tdd when the behavior the migration must keep is not yet covered by tests
- code-security-review when the old or new form sits on a trust boundary,
  such as an auth, crypto, or input-parsing library
- Python 3.11 or later and a language-agnostic syntax-tree tool, such as
  ast-grep, for the script steps

Fallback: Without Python or the syntax-tree tool, use the written fallback of
each script step and say in the result which one was used and why. Never
install a tool to run a step: report it missing and use the fallback. The
script deliberately ignores a copy of the tool inside the project, such as
one in the project's own virtual environment, because the project may be
untrusted; that copy counts as missing.

## Workflow

1. **Confirm it is a code migration.**
   - If the old form lives in stored data, a schema, or a database, stop and
     route to the expand/contract rule; this skill does not apply.
   - Name the old form, the new form, and where each reader and caller of the
     old form lives.

2. **Choose a recipe.**
   - A recipe is a rule for the syntax-tree tool: a pattern for the old usage
     and, to apply, a fix that rewrites it. The skill ships example recipes
     under `recipes/`; list them with `python scripts/migrate.py recipes`.
     Copy one as a starting point and keep the project's recipe with the
     project's own files, not in the skill.
   - Rewrite the smallest node that changes, such as a method name rather
     than the whole call, so the tool keeps the surrounding layout.
   - When the project has its own codemod or refactoring tool for this
     language, apply with it, and still count and check with a recipe.

3. **Count the sites.**
   - **Script step** (read-only): from the project root, run
     `python <skill-folder>/scripts/migrate.py count --recipe <name or path> [paths]`,
     or `--json`. It lists each site with its place and source line.
     Fallback: search the code for the old name with word boundaries, then
     read each hit and drop comments, strings, and unrelated names; say the
     fallback was used and why.
   - Search separately for uses a syntax tree cannot see: names built at
     run time, string lookups, reflection, configuration, templates, and
     docs. Record them beside the count.
   - Check the recipe against a plain text search. Fewer matches than the
     search suggests means the recipe is too narrow or the gap is comments
     and strings; find out which before trusting the count.

4. **Plan the shape.**
   - **One change** when every reader and caller ships with this project at
     once: migrate every site and delete the old form in the same change.
   - **Expand, migrate, contract** when the old form is used by code the
     project does not deploy, or the change cannot land green in one step:
     add the new form beside the old, move callers in batches, then remove
     the old form in a separate, last step.
   - **Tickets** when the migration is too wide for one safe ticket: hand it
     to `spec-to-tickets`, with the counts per package or folder as the
     evidence for its batches.
   - Size each batch from evidence: the count per package, folder, or owner,
     the tests that cover it, and its risk. Record the basis. Equal-sized
     batches chosen for neatness are not evidence.

5. **Expand**, when phased: add the new form beside the old and run the
   project's checks. Nothing that uses the old form breaks.

6. **Migrate each batch.**
   - **Script step** (writes only with `--write`): run
     `python <skill-folder>/scripts/migrate.py apply --recipe <name or path> <batch paths>`
     and read every change in the dry run. Then rerun with `--write`, under
     the consent that covers the change. A site nested inside another waits
     for the next run; rerun until it reports nothing to change. Fallback:
     apply with the project's own codemod, or edit by hand from the count
     listing, one batch at a time; say the fallback was used and why.
   - Run the project's checks after each batch and review the batch's diff.
     A batch leaves the project green while the old form still exists.

7. **Confirm no old usage remains.**
   - **Script step** (read-only; exit 1 means old usage remains): run
     `python <skill-folder>/scripts/migrate.py check --recipe <name or path>`
     over the whole project. Fallback: repeat the step 3 text search and read
     every hit; say the fallback was used and why.
   - Repeat the search for run-time names, configuration, and docs from step
     3. The check proves only what the recipe can see.
   - Do not start the contract step until both come back clean.

8. **Contract.** Remove the old form, alone and last, then run the project's
   checks. For a phased migration this is its own change, after every batch.

## Output Contract

Report, as a delta for the main agent:

- **Migration:** the old form, the new form, the recipe, and whether this
  skill applied, or why it routed elsewhere.
- **Count:** sites and files before the migration, and uses found outside
  the recipe's reach.
- **Shape:** one change, expand/migrate/contract, or tickets, with the reason,
  and each batch's basis.
- **Batches:** for each, the dry run reviewed, what was written, and the
  checks run with their results.
- **No old usage:** the check's result and the separate search, before the
  contract step.
- **Fallbacks:** each script step that used its fallback, and why.
- **Residual risk:** uses a recipe or search could miss, and checks not run.

## Delegation

Main owns the plan, the recipe, batch boundaries, and the contract decision.
Delegate only batches over disjoint files, each with its recipe and paths.
Each delegate returns the dry-run output, the files it wrote, the checks it
ran with results, and a status: `DONE`, `DONE_WITH_CONCERNS`,
`NEEDS_CONTEXT`, or `BLOCKED`. Review each batch's diff before the next
step; resolve concerns or narrow a blocked batch. Without delegation, run the
batches in sequence.

## Guardrails

- Never write before reading the dry run of the same recipe over the same
  paths.
- Write only inside the project, under covering consent. A migration that
  reaches published packages, other repositories, or deployed services needs
  its own approval.
- Never remove the old form while the check reports old usage, or before the
  separate search for run-time uses is clean.
- Never narrow a recipe to make the check pass. The check uses a recipe at
  least as broad as the count's.
- Never install the syntax-tree tool or any other tool; report it missing and
  use the fallback.
- Keep stored-data, schema, and database migrations out, even when a code
  change accompanies them.

## References

Script, run at steps 2, 3, 6, and 7: [migrate](scripts/migrate.py). Example
recipes for the syntax-tree tool, read when choosing a recipe at step 2:
[python-assert-equals](recipes/python-assert-equals.yml) and
[js-new-buffer-string](recipes/js-new-buffer-string.yml).
