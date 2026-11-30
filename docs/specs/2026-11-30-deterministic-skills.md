# Deterministic Skills

## Status

Approved by the maintainer on 2026-11-30, after a quality-control pass, and
sliced into Tickets 150 to 158
([order](../../tickets/deterministic-skills-order.md)), with amendments to
Tickets 131, 133 to 135, 137, 142, 143 and 146 to 149. It delivers
[ADR 0006](../adr/0006-deterministic-hybrid-and-judgment-skills.md) and the
installed-copy sync that [ADR 0005](../adr/0005-local-software-factory.md)
allows. It amends Tickets 143, 146, 148 and 149 of the
[agent-skills adoption spec](2026-11-30-agent-skills-selective-adoption.md)
before they start, and otherwise leaves the Pstack, tiered-autonomy and
agent-skills decisions as they are. The Pocock comparison's own tickets
(items 4 to 9) are numbered after this spec's; its items 1 to 3 ride on
Tickets 128 and 132 and must be written into them before those start.

## Mode

Full.

## Problem

Many skill steps are mechanical, yet the model re-reasons them on every call:
computing a ticket frontier, writing a changelog entry, inventorying a
project's commands, or applying the same code transform across a codebase.
That costs tokens and time, and gives different outputs across projects and
tickets.

GOATED has no way to say which steps are mechanical. `skills/README.md`
allows a `scripts/` folder, but only `documentation-cleanup` ships a script,
the registry records nothing about scripts, nothing tests their output, and
the usage log cannot tell whether one ran. Four planned skills and checks
(Tickets 143, 146, 148, 149) are largely mechanical and would be built as
prose unless amended first.

## Goals

- Make every skill's kind (deterministic, hybrid or judgment) and its scripts
  visible in the registry and checked by the validator.
- Give every GOATED script pinned, tested output, so it behaves the same on
  every project.
- Build the planned mechanical skills with their scripts from the start.
- Deliver a first round of scripts where they save the most reasoning,
  including a new `code-migrations` skill.
- Measure whether agents run script steps, so a later hold can rest on
  evidence.

## Non-Goals

- No factory work: the wave lead, task contracts and runners wait for the
  factory spec after Tickets 128 to 149 (ADR 0005).
- No retrofit of existing skills beyond the pilots in R6. The foundation
  assigns every skill its kind; adding scripts to further skills is a
  follow-up spec.
- No adapter hold for skipped script steps (ADR 0006: advisory first).
- No router change. ADR 0006 lets the router treat a script step as cheap;
  using `kind` in routing waits until usage data shows it would help.
- No scripts for judgment-heavy skills: the grill skills, `write-a-spec`,
  `design-codebase-architecture`, `goated-prompt`, `commit-message`,
  `pr-description` and `handoff`.
- No installable GOATED command, and no tool a user must install to use a
  skill. Toolchain tools are examples, never requirements.

## Requirements

### R1: Registry, schema and validator

- **`kind`** on every skill in `stack/goated-stack.yaml`: `deterministic`,
  `hybrid` or `judgment`. The foundation assigns all existing skills; with
  one script today, all are `judgment` except `documentation-cleanup`
  (`hybrid`).
- **`scripts`** on a skill with script steps: one entry per script, giving
  its `path` (relative to the skill folder), `tier` (`goated` or
  `toolchain`), `writes` (true or false), and `golden` (the repo path of its
  golden fixtures).
- **The schema change is additive.** The registry schema gains the two
  fields, and its `schema_version` (pinned to `1.0.0` today) takes a minor
  bump. The enforcement core's registry reader skips keys it does not use,
  so an adapter built before this change still reads the new registry; a
  test proves it. The new fields stay inside the YAML subset that reader
  parses, which the validator already checks against `yaml.safe_load`.
- **The validator fails** when:
  - a listed script is missing, or a file under a skill's `scripts/` is not
    listed;
  - a listed script has no golden fixture;
  - a `judgment` skill lists scripts, or a `deterministic` or `hybrid` skill
    lists none;
  - a `goated`-tier script imports a module outside Python's standard library;
  - a script that writes has no golden case, marked as its dry-run case,
    showing that its default run changes nothing.
- The existing `inventory_docs.py` is registered and gets golden fixtures in
  the foundation.

### R2: Golden fixtures

- Golden fixtures live in this repo, outside skill folders, so installed
  skills stay lean. Each case is an input and an expected output.
- The unit tests run every case. A changed output fails until the expected
  output is updated by a deliberate command, never automatically in CI.
- Scripts produce stable output: sorted where order is not meaningful,
  relative paths, no timestamps or machine-specific values, and LF line
  endings, so cases pass on Windows and Unix.
- `toolchain`-tier recipes are tested against fixture inputs with the tool
  pinned as a maintainer dev dependency. When a tool cannot run in CI, the
  recipe's entry records that, and its cases run where the tool is present.

### R3: Authoring rules

- `skills/README.md` gains rules for script steps:
  - mark each script step in the `SKILL.md` workflow, with its written
    fallback, and say in the result when the fallback was used and why;
  - give each script a help text, plain-text or JSON output, and exit codes:
    0 for success, 1 for a finding, 2 for misuse;
  - make writing scripts dry-run by default, writing only with an explicit
    flag, only inside the repo, under the project's covering consent, and
    safe to rerun on their own output. Existing approval rules for
    destructive or external actions still apply;
  - keep `goated`-tier scripts to Python's standard library, on the Python
    version the tooling already requires.
- **Same-change rule.** `AGENTS.md` gains a rule: adding or changing a
  script updates its registry entry and golden fixtures in the same change.
- **Wording.** The `AGENTS.md` line "runtime automation remains out of scope"
  becomes a pointer to the opt-in layers that ADRs 0003, 0005 and 0006
  allow. The other docs-first lines wait for the tickets in R6 and the
  factory spec that change what they describe.
- **Skill creator.** `framework-agnostic-skill-creator`'s evaluation gains a
  check for a script a skill does not need, and for a mechanical step left as
  prose.

### R4: Usage data for script steps

- The usage log gains a `script` entry with the skill, the script's name and
  its exit status; never its arguments, output or paths. The log version
  becomes 3, and the readers (the mod and `goated_usage_report.py`) accept
  versions 1 to 3.
- The enforcement core records the entry when a shell call runs a script
  listed in the installed registry. An adapter that cannot see shell calls
  records none and says so.
- The usage report shows, per skill, how often its script steps ran when the
  skill loaded.
- R4 lands after Ticket 144, so its changelog line goes under `Unreleased`.
  The release that ships it decides whether the log change counts as a
  major version under the agent-skills spec's D3, and its changelog says how
  to migrate.

### R5: Amendments to planned tickets

Each amended ticket's skill ships its scripts, registry entries and golden
fixtures under R1 to R3. Kinds and scripts:

| Ticket | Skill or check | Kind | Scripts |
| --- | --- | --- | --- |
| 143 | `release-versioning` | hybrid | Read the `Unreleased` section and propose the bump its entries imply; finalize the section under a version and date; check the version fields the project lists against the tag (writes, dry-run first). The model still judges whether a change is breaking. |
| 146 | `quality-gates` | hybrid | Record a ratchet baseline and compare a new value against it, reporting any regression. Choosing the bar and proving each gate stay judgment. |
| 148 | `doc-sync` | hybrid | Report each doc as current, stale or "can't tell" from the git ancestry of its last commit and its code's (read-only). |
| 149 | Trigger-collision check | n/a: maintainer tooling | Its scoring is deterministic, and the same prompts give the same ranking in its tests. |

The amendments are written into each ticket when this spec is sliced, and
the agent-skills order file's Coverage notes them.

Once the foundation merges, every other planned new skill registers a
`kind`: `deslop` (Ticket 131), `measurement-vetting` (133),
`change-impact-review` (134), `adversarial-review` (135),
`app-verification-harness` (137), `automate-me` (142) and `idea-refine`
(147). Each ticket chooses its kind against R3, defaulting to `judgment`,
and any script it adds follows R1 to R3.

### R6: First deterministic round

| Area | Owner | Kind | Scripts | Writes |
| --- | --- | --- | --- | --- |
| Order-file tools | `spec-to-tickets` | hybrid | Validate tickets (required sections, named blockers exist); compute the ready frontier from an order file and the archive; report dependency cycles | No |
| Migrations | new `code-migrations` | hybrid | Count the call sites a recipe matches; apply a recipe through the target's toolchain or a language-agnostic syntax-tree tool; confirm no old usage remains before the contract step | Apply: yes, dry-run first |
| Onboarding inventories | `project-standards-calibration`, `context-matrix-map` | hybrid | Detect candidate commands from manifests, task runners and CI files; inventory source roots, entry points, tests, docs and config | No |
| Security scans | `code-security-review` | hybrid | Run whichever secret scanner and dependency auditor the project has, and report findings in one format; name tools that are missing, and never install them | No |
| Skill scaffold | `framework-agnostic-skill-creator` | hybrid | Scaffold a skill folder in the lean schema; check a skill's frontmatter, sections and links. Its rules are a subset of `validate_skills.py`, and a test keeps them in agreement | Scaffold: yes, dry-run first |
| Conflict inventory | `resolving-merge-conflicts` | hybrid | List each conflicted file and hunk with the commits and subjects on both sides | No |
| Installed-copy sync | `tools/` | n/a: opt-in tool | Copy skills, stack files and the shared policy from this repo to the install targets a user config names; show a diff first | Yes, to configured targets only |

- **`code-migrations`** is a new `engineering` skill. The model plans expand,
  migrate and contract; `spec-to-tickets` slices wide migrations;
  `software-design-principles` keeps the expand/contract rule (Pstack D11).
  Its trigger covers migrating an API, library or pattern, renaming across a
  codebase, and applying a codemod. Stored-data and schema migrations are
  out of its scope: they stay with the expand/contract rule and
  `code-security-review`'s persistence surface. It is registered with
  routing fixtures, a router-table entry and catalog lines.
- **Order files.** `spec-to-tickets`' Multi-Ticket Order template already
  gives each ticket a path and a `Blocked by` line, but active order files
  drift from it: blockers written as prose ("Tickets 131 and 132"), and
  blockers in another spec's order file. The template is tightened so every
  blocker is a ticket path, including across order files. The frontier
  script reads that form, treats a ticket under `tickets/archive/` as done,
  and computes the frontier across every active order file. Active order
  files are brought into the form in the same ticket; archived ones are left
  as they are.
- **`tools/`** is the opt-in runnable layer from ADR 0005. A `tools/README.md`
  states its rules: opt-in, a dry run first, never required by a skill, and
  tested here. ADR 0006's repo-only write rule binds skill scripts; a `tools/`
  script writes only to targets the user configured. Sync never deletes an
  installed file without a separate flag, and lists what it would delete. The
  install docs gain the sync path, and `README.md`'s "no installer script"
  line changes with it.

### R7: Enforcement

Each ticket records its enforcement decision. Under ADR 0006 that is
advisory: the skill text plus R4's usage data. Only R4 changes the core,
which logs and does not hold, so no gate, closeout item or contract text
changes, unless an amended ticket already brings one (Ticket 143's changelog
closeout item stays as written).

### R8: Existing boundaries hold

New and changed skills follow the lean schema, stay under the soft 300-line
cap, keep a standalone fallback for every script step, and state each
dependency as hard, soft or fallback. Script steps work without the adapter
and in any framework that can run a shell command. Tool names (scanners,
syntax-tree tools, package managers) appear only as examples. No tracked file
carries private paths or context.

Tickets that run outside tools or write code (the security scan wrappers,
`code-migrations`' apply step, installed-copy sync) load
`code-security-review`. A maintainer dev dependency added for `toolchain`
recipe tests gets the same review. From Ticket 144 on, each ticket adds its
`Unreleased` changelog line.

## Acceptance Criteria

- [ ] AC1: Every skill in the registry has a `kind`; every script has an
      entry; the validator fails each R1 violation on a fixture and passes
      the real registry.
- [ ] AC2: An adapter built before the schema change reads the new registry,
      shown by a test.
- [ ] AC3: Every listed script has golden cases run by the unit tests, and
      every writing script has a case showing that its default run changes
      nothing.
- [ ] AC4: `skills/README.md`, `AGENTS.md` and the skill creator carry R3's
      rules, and the `AGENTS.md` scope line is reworded.
- [ ] AC5: A shell call running a registered script yields one `script`
      usage entry without arguments or output; log version 3 is read by the
      mod and the report; the report shows script runs per skill; the mod's
      tests pass.
- [ ] AC6: Tickets 143, 146, 148 and 149 carry R5's amendments before they
      start, and each skill ships the scripts named there; every other new
      skill R5 names registers a `kind`.
- [ ] AC7: Each R6 area is delivered with its registry entries, golden
      fixtures and fallbacks; `code-migrations` is registered with routing
      fixtures (including negative ones for schema and data migrations), a
      router entry and catalog lines; the frontier script gives the right
      frontier across every active order file, including cross-order
      blockers.
- [ ] AC8: `tools/README.md` exists; sync shows a diff by default, writes only
      to configured targets, deletes nothing without its flag, and the
      install docs describe it.
- [ ] AC9: Each ticket records its enforcement decision.
- [ ] AC10: Skill evaluation per `framework-agnostic-skill-creator` runs for
      `code-migrations`, or its plan and residual risk are recorded.
- [ ] AC11: No tracked file names a host-specific tool as a requirement or
      carries private context.
- [ ] AC12: `uv run python scripts/validate_skills.py`,
      `uv run python -m unittest discover -s tests -v`, and
      `uv run python scripts/compare_v1_v2_context.py` pass after each ticket.

## Proof Surface

The validator, golden fixtures and unit tests; the usage log and its report
for R4; and, for each script, its own command line run on fixture inputs.

## Constraints

- Installed skills must not depend on this repo's root files, its tests, or
  `tools/`.
- A skill copied alone keeps every script it lists and works without Python
  through its written fallbacks.
- `goated`-tier scripts run on the Python version the tooling requires
  today.
- Every route stays at or above the 10% context-reduction floor; script
  steps should lower context, not add to it.

## Architecture

- **One owner per fact.** A skill's kind and scripts live in the registry;
  `SKILL.md` names its script steps for standalone use. The validator checks
  that the two agree.
- **Scripts belong to skills.** Each script sits in the one skill that uses
  it. Two skills needing the same mechanics get scripts scoped to their own
  jobs, not a shared library, so each folder stays installable alone.
- **`tools/` is not a skill folder.** It serves people installing and
  running GOATED, and no skill may call it.

## Rollout

1. **Phase A, Wave 23: the foundation** (R1 to R3), beside Tickets 128, 129,
   130 and 138. It shares only `stack/goated-stack.yaml` with Ticket 128.
2. **Amendments** (R5) are written into Tickets 143, 146, 148 and 149 when
   this spec is sliced; each runs in its existing wave once the foundation
   has merged. The Pocock items that ride on Tickets 128 and 132 are written
   in before those start, which for Ticket 128 means before Wave 23 begins.
3. **Phase B, Wave 24:** order-file tools, the skill scaffold and the
   conflict inventory. Usage data (R4) follows Ticket 145, since both change
   the shared core, and Ticket 144, which creates `CHANGELOG.md`, so it lands
   in Wave 26.
4. **Phase C, Wave 26:** `code-migrations`, the onboarding inventories, the
   security scan wrappers, and installed-copy sync.
5. **Then** the Pocock comparison's own tickets, and the factory spec once
   Tickets 128 to 149 have merged.

New skills and registry edits merge one at a time, keeping each entry's
fixtures and catalog lines.

## Risks

- **Order files are prose today.** A frontier script that parses prose
  would be brittle. Mitigation: a stated convention, existing active files
  converted, and golden cases for each.
- **Target projects may lack Python.** Mitigation: every script step has a
  written fallback, and the skill names the fallback when it uses it.
- **Toolchain tools vary across projects.** Mitigation: recipes for one
  language-agnostic syntax-tree tool plus the target's own tools; missing
  tools are reported, never installed.
- **Golden churn.** Expected outputs updated carelessly would hide
  regressions. Mitigation: updates only by a deliberate command, and reviews
  read golden diffs.
- **The log version bump may be a major release.** Mitigation: Ticket 144's
  audit decides it, and the changelog says how to migrate.
- **Skill count grows by one.** Mitigation: routing fixtures for
  `code-migrations`, and Ticket 149's collision check.
- **"Migration" is ambiguous.** Requests about database or data migrations
  could route to `code-migrations`. Mitigation: its description names code
  migrations, and negative routing fixtures cover schema and data
  migrations.

## Open Questions

None.

## Decisions

| Decision | Outcome | Source |
| --- | --- | --- |
| D1 | Steps are script or judgment; skills are deterministic, hybrid or judgment | ADR 0006 |
| D2 | Two tool tiers, each script step with a written fallback | ADR 0006 |
| D3 | Registry `kind` and `scripts`, checked by the validator | ADR 0006 |
| D4 | Golden fixtures pin every script's output | ADR 0006 |
| D5 | Writing scripts dry-run by default | ADR 0006 |
| D6 | Enforcement advisory first | ADR 0006 |
| D7 | Amend Tickets 143, 146, 148 and 149 before they start | ADR 0006 |
| D8 | The first round covers the R6 areas | ADR 0006, maintainer grill 2026-11-30 |
| D9 | Migrations get a new `code-migrations` skill | Maintainer, 2026-11-30 |
| D10 | `tools/` is the opt-in runnable layer, starting with installed-copy sync | Maintainer, 2026-11-30 |
| D11 | A `script` usage-log entry now, at log version 3 | Maintainer, 2026-11-30 |
| D12 | The foundation runs in Wave 23 | Maintainer, 2026-11-30 |
| D13 | ADR 0006's repo-only write rule binds skill scripts; `tools/` writes only to configured targets | Agent, from ADR 0005's sync allowance; flagged for review |
| D14 | `code-migrations` excludes stored-data and schema migrations | Agent, from Pstack D11 and the existing persistence surface; flagged for review |

## Sources

- [ADR 0005](../adr/0005-local-software-factory.md) and
  [ADR 0006](../adr/0006-deterministic-hybrid-and-judgment-skills.md): the
  decisions this spec delivers.
- [Agent-skills spec](2026-11-30-agent-skills-selective-adoption.md): R1, R2,
  R4, R5 and D3, and Tickets 143, 146, 148 and 149.
- `stack/schemas/stack-registry.schema.json`: skill entries allow no extra
  fields today, so R1 changes the schema.
- `stack/schemas/usage-log.schema.json`: entry types and log versions 1 and
  2; readers refuse other versions.
- `skills/engineering/documentation-cleanup/scripts/inventory_docs.py`: the
  one existing script.
- `skills/README.md`, `AGENTS.md`, `CONTEXT.md`: authoring rules, the
  maintainer contract, and the determinism terms.
