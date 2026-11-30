# ADR 0006: Deterministic, Hybrid And Judgment Skills

## Status

Accepted on 2026-11-30, after a grill-with-docs session with the maintainer.

This ADR refines, rather than reverses, the 2026-07-27 NO-GO on
invocation-topology registry metadata recorded in
`docs/specs/2026-07-26-selective-upstream-skill-adoption.md` (R6). That
decision rejected registry fields with no consumer. The fields added here
have consumers from the first day: the validator and the golden tests. The
router and, later, the software factory read them too.

## Context

Many skill steps are mechanical: computing a ticket frontier, writing a
changelog entry, inventorying docs, or transforming code in a migration
through codemods, syntax-tree work, lints or type checks. Today the model
re-reasons them on every call. That costs tokens and time, and it gives
different outputs across projects and tickets.

The maintainer wants a clear split between deterministic and
non-deterministic work, for three reasons: consistent outputs across
projects and tickets, less model time spent redesigning the same steps, and
a basis for the software factory in
[ADR 0005](0005-local-software-factory.md), which needs to tell what can run
unattended.

`skills/README.md` already allows a `scripts/` folder, but only one skill
ships a script (`documentation-cleanup/scripts/inventory_docs.py`), and the
registry records nothing about scripts.

## Decision

- **Steps are classified.** Each step is a **script step**, where a tool does
  the work and the model runs it and reads the result, or a **judgment
  step**. A skill's **kind** follows from its steps: **deterministic** (all
  script steps), **hybrid** (a script core with judgment around it), or
  **judgment** (no script steps).
- **Two tool tiers.** GOATED-owned helpers use only Python's standard
  library. Code transforms (codemods, syntax-tree work, migrations, lint
  autofixes) drive the target project's own toolchain, or a language-agnostic
  syntax-tree tool, from recipes the skill ships. Every script step has a
  written fallback procedure that the skill follows, and names, when the tool
  is missing.
- **The registry records it.** Each skill in `stack/goated-stack.yaml` gets a
  `kind`, and each script an entry with its path, tier, whether it writes,
  and its golden fixture. The validator fails a listed script that is
  missing or has no golden fixture, and a `judgment` skill that lists
  scripts. The router may treat a script step as cheap to run, and the
  factory reads whether a script writes. `SKILL.md` still names its script
  steps, so a skill copied alone keeps working.
- **Golden tests pin outputs.** Every GOATED script has fixture inputs and
  expected outputs, run by this repo's unit tests and CI. A change in output
  fails until the expected output is updated on purpose.
- **Writing scripts are safe by default.** They run as a dry run that prints
  a diff. They write only with an explicit flag, only inside the repo, under
  the project's covering consent, and are safe to rerun on their own output.
  Existing approval rules for destructive or external actions still apply.
- **Enforcement is advisory first.** The skill text says when to run each
  script, and the skill-usage mod's data shows whether it ran. An adapter
  hold is added only for script steps the data shows being skipped, with the
  contract and conformance scenarios updated as `AGENTS.md` requires. This
  is the enforcement decision each new skill and upgrade must record.
- **Order of work.** The model is settled first. Then the unstarted planned
  tickets are amended so their skills ship with scripts. Existing skills are
  retrofitted afterwards. All of this comes before the factory.
- **New terms for `CONTEXT.md`:** script step, judgment step, skill kind,
  tool tier, and golden fixture.

## Considered Options

- **Classifying whole skills into two kinds**, perhaps in separate folders.
  Rejected because most skills mix script and judgment steps and would have
  to be cut in two.
- **A separate tools layer beneath skills.** Rejected because skills would
  not say which of their steps are mechanical.
- **Recording kind in `SKILL.md` text only, or in a separate tools
  manifest.** Rejected: text only leaves nothing checked or readable by the
  factory, and a separate manifest splits one fact across two files.
- **One installable GOATED command for all helpers.** Rejected because every
  skill would then need an install step, which ends the copy-one-folder
  model.
- **Using only each target project's own tools.** Rejected as the least
  consistent across projects.
- **Pausing Tickets 128 to 149 to restructure the whole catalogue, or
  finishing them first and retrofitting after.** Rejected: the first delays
  everything, and the second builds several new skills twice.
- **Smoke tests only, or a proof level chosen per script.** Rejected because
  neither guarantees the same output on every project.
- **Writing scripts that edit first and rely on review, or read-only scripts
  only.** Rejected: the first leans on version control to undo mistakes, and
  the second leaves migrations and codemods to the model.
- **An adapter hold from day one.** Rejected until usage data shows script
  steps being skipped.

## Consequences

- The unstarted planned tickets are amended so their skills ship with
  scripts and golden tests: `release-versioning` (Ticket 143),
  `quality-gates` (Ticket 146), the doc staleness check (Ticket 148), and the
  trigger-collision check (Ticket 149).
- The first deterministic round covers:
  - migrations and codemods, a hybrid skill where the model plans expand,
    migrate and contract and recipes do the transforms, building on
    `spec-to-tickets`' wide-refactor slicing and Ticket 129's expand/contract
    rule;
  - ticket and order-file tools that validate tickets, compute the ready
    frontier and check dependencies;
  - onboarding inventories of a project's commands, manifests, docs and entry
    points, for `project-standards-calibration`, `context-matrix-map` and
    `documentation-cleanup`;
  - security scan wrappers for `code-security-review` with one output format;
  - a skill scaffold with portable validation in
    `framework-agnostic-skill-creator`;
  - a merge-conflict inventory for `resolving-merge-conflicts`;
  - installed-copy sync, which ADR 0005 allows.
- Existing skills are retrofitted afterwards, most mechanical first.
  Judgment-heavy skills get no scripts: the grill skills, `write-a-spec`,
  `design-codebase-architecture`, `goated-prompt`, `commit-message`,
  `pr-description`, and `handoff`.
- `skills/README.md` gains authoring rules for script steps, tiers,
  fallbacks, and golden fixtures. The skill creator's evaluation gains a
  check for scripts a skill does not need.
- A deterministic-skills spec carries this work. It comes before the factory
  spec.
