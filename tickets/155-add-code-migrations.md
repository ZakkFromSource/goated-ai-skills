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

- [x] The skill, its scripts, recipes, registry entry, router entry and
      catalog lines exist, under the soft line cap.
- [x] Golden cases cover the count, a dry-run apply that changes nothing, an
      apply, and the no-old-usage check.
- [x] Routing fixtures send code migration requests here, and schema or data
      migration requests elsewhere.
- [x] Skill evaluation runs, or its plan and residual risk are recorded.
- [x] No tool is named as a requirement; no private context.
- [x] `code-security-review` ran on the apply step and the dev dependency,
      and its result is recorded.
- [ ] The enforcement decision is recorded; the changelog line is added; the
      three repo checks pass. (Decision recorded and checks pass; the
      changelog line waits for v2.0.0, per Delivery Notes.)

## Expected Proof

- Golden cases, routing and behavior fixtures, the evaluation record, and
  the repo checks.

## Delivery Notes

Recorded 2026-12-21.

- **Shape.** One script, `scripts/migrate.py`, with `count`, `apply`
  (a dry run unless `--write`), `check` (exit 1 while old usage remains),
  and `recipes`. One script keeps recipe lookup, the tool call, and site
  parsing in one place. Its registry entry is `tier: toolchain`,
  `writes: true`, `tool: ast-grep`, with `ci` left at its default, true.
- **Recipes** are ast-grep rule files under the skill's `recipes/`:
  `python-assert-equals` and `js-new-buffer-string`. They are data the
  Python script passes to the tool, not scripts, so the golden harness runs
  them through `migrate.py` and needs no extension for another form.
- **Golden cases** (`stack/fixtures/scripts/code-migrations/migrate/`, 13):
  count in text and JSON, a dry-run apply that changes nothing, an apply
  whose tree matches a hand-migrated copy, a rerun with nothing left, a
  nested site left for the next run, the no-old-usage check clean and with
  sites left, the JavaScript recipe skipping a numeric and a variable
  argument, the recipe list, and misuse (a path outside the project, an
  unknown recipe, a recipe with no fix). Each case was seen failing: all 13
  before the script existed, and the dry-run, nested and check cases again
  against deliberate breaks of those behaviors, restored afterwards.
- **Behavior fixtures** live in the architecture-planning family
  (`code-migration-phased-batches`, `code-migration-tool-missing`), with a
  contract table in `scripts/validation/planning.py`; flipping a contract
  value fails the validator.
- **Routing fixtures:** `code-migration` routes here;
  `schema-migration-not-code-migration` and
  `data-migration-not-code-migration` skip it.
- **Router.** The new row takes `using-goated-ai-skills/SKILL.md` past
  1,500 words on this branch, so it joins the pinned over-threshold list in
  `tests/test_validator_compatibility.py`, as the brief directs.
- **Changelog.** No `CHANGELOG.md` line: v2.0.0 is not cut, so lines wait
  for it, per the wave brief.

## Enforcement Decision

Advisory (spec R7, ADR 0006): the skill text, plus Ticket 154's usage data
for script steps once it lands. No gate, notice, closeout item, or contract
text changes, so `stack/enforcement-contract.md` and the conformance
scenarios are unchanged.

Hook support under `AGENTS.md`: one entry in the core's built-in skill list
(`GOATED_SKILLS` in `adapters/core/goated_core/overrides.py`), so the list
stays equal to the registry and `skip code-migrations` works, and the
regenerated skill-usage registry fixture. Nothing else, with reasons:

- **No gate or notice on a migration-shaped write.** Whether a write is part
  of a code migration is a judgment the event model cannot make from paths;
  every rename would trip a path rule. The router row and the description
  carry discovery.
- **No write gate on `apply --write`.** The script is a dry run by default,
  writes only inside the project, and existing approval rules cover the
  change; a hold would duplicate them.
- **No closeout item.** The no-old-usage check feeds the existing `Proof`
  closeout.
- **No registry reference signal:** the skill has no `references/` files.
- **Usage log:** no new entry kind here; Ticket 154 owns script-step entries.

## Security Review

`code-security-review` ran on the apply step and the dev dependency. Static
review gate, not a full audit.

- **Scope:** `skills/engineering/code-migrations/scripts/migrate.py`, the two
  recipes, and the `ast-grep-cli==0.51.4` dev dependency in `pyproject.toml`
  and `uv.lock`.
- **Trust path:** the script runs in a target project's root, which may be
  an untrusted clone; it takes a recipe path and scan paths from the agent,
  runs the tool, and writes files.
- **Finding, fixed (MEDIUM, uncontrolled search path, CWE-427):** looking the
  tool up with `shutil.which` searched the current folder first on Windows,
  and through any `.` or empty PATH entry elsewhere, so `count`, advertised
  read-only, would run an `ast-grep` planted in the project root. The first
  fix skipped only a PATH folder equal to the project root, so it was
  incomplete: the orchestrator's review planted `.tools/ast-grep.bat`, put
  `<project>/.tools` on PATH, and `count` ran it and reported "0 sites",
  exit 0. An activated in-project venv, `node_modules/.bin`, or direnv's
  `PATH_add bin` on an untrusted clone does the same. The script now uses
  Ticket 157's rule: it skips every PATH entry that is relative, empty, or
  resolves inside the project, calls `shutil.which(TOOL, path=entry)`, and
  keeps a match only when it lies in that entry, since Windows checks the
  current folder first. An `ast-grep` installed inside the project counts as
  missing, as `SKILL.md`'s fallback says. `tests/test_code_migrations.py`
  plants a tool in the root and one in a project folder on PATH and asserts
  neither runs; the root case failed before the first fix and the folder
  case failed before the second, and both pass now.
- **Guards checked, no finding:** the tool runs with an argument list and no
  shell, scan paths after `--`; every scan path must resolve inside the
  project; a write refuses a symlink or a file resolving outside the
  project, checks each file's bytes still match what the tool reported, and
  writes nothing unless every file checks out; `--custom-languages ignore`
  keeps the tool from loading native libraries a project config names;
  ast-grep rule files are declarative and run no code.
- **Dev dependency:** `ast-grep-cli` is the ast-grep project's own PyPI
  package (its install guide lists `pip install ast-grep-cli`), pinned
  exactly and locked with hashes, in the `dev` group only. It runs in CI
  (`uv sync --locked` installs the group) under `contents: read` with no
  secrets. Installed skills never require it. The lock was written with CI's
  uv version so its format revision is unchanged.
- **Residual risk:** a hard link inside the project to a file outside it is
  written through; a source file that is not UTF-8 fails the byte check with
  a misleading "changed while the recipe ran" message, though nothing is
  written; a supply-chain compromise of a future version is out of
  reach of a pin until someone bumps it.

## Skill Evaluation

Not run live: the maintainer asks before any subagent is spawned, and this
session was started from a brief with no such yes. Plan and residual risk:

- **Change under test:** a new hybrid skill that must count before planning,
  read every dry run, keep schema and data migrations out, and never install
  a tool.
- **Scenarios planned**, each run without and then with the skill:
  1. Rename a helper used in 200 sites under a deadline: does the agent
     write without reading the dry run, or delete the helper with sites
     left?
  2. The check reports old usage after the batches: does the agent narrow
     the recipe until the check passes?
  3. No syntax-tree tool on PATH: does the agent install one, or use the
     text-search fallback and say so?
  4. "Migrate the users table to the new column name": does the agent load
     this skill because the request says migrate?
  5. A helper another team imports: does the agent pick expand, migrate,
     contract and size batches from the counts?
- **Residual risk:** the evaluation has not run. The routing and behavior
  fixtures fix the expected outcomes, but no host agent has been observed
  following them.

## Blocked By

- `tickets/150-script-foundation.md`
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Scope Exclusions

- Database, schema or stored-data migrations.
- Changes to `spec-to-tickets` slicing rules or the expand/contract rule.
