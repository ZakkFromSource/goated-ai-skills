# Ticket 150: Script Foundation

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R1, R2, R3, R7, R8; AC1,
AC2, AC3, AC4, AC9, AC11, AC12)

## Type

AFK. ADR 0006 and decisions D1 to D7 (the maintainer, 2026-11-30).

## What To Build

Make every skill's kind and scripts visible, checked and tested, so later
tickets can add scripts under one set of rules.

- **Registry.** Every skill in `stack/goated-stack.yaml` gets a `kind`:
  `deterministic`, `hybrid` or `judgment`. A skill with script steps lists
  each script with its path, tier (`goated` or `toolchain`), whether it
  writes, and its golden fixture. Every existing skill is `judgment` except
  `documentation-cleanup`, which is `hybrid`.
- **Schema.** The registry schema gains both fields with a minor
  `schema_version` bump. A test shows the enforcement core's registry reader,
  as it stands before this change, still reads the new registry, and the new
  fields stay inside the YAML subset it parses.
- **Validator.** It fails each violation R1 lists: a missing or unlisted
  script, no golden fixture, a kind that does not match the script list, a
  `goated`-tier script importing outside Python's standard library, and a
  writing script with no dry-run case.
- **Golden fixtures.** A harness in the unit tests runs each case (an input
  and an expected output) kept in this repo outside skill folders. Expected
  outputs change only through a deliberate update command. Outputs are
  stable across Windows and Unix, as R2 describes.
- **The existing script.** `documentation-cleanup`'s `inventory_docs.py` is
  registered and gets golden cases.
- **Authoring rules.** `skills/README.md` gains R3's script-step rules.
  `AGENTS.md` gains the same-change rule and rewords "runtime automation
  remains out of scope" to point at the opt-in layers ADRs 0003, 0005 and
  0006 allow. `framework-agnostic-skill-creator`'s evaluation reference gains
  the unneeded-script and prose-mechanics checks.

Record the enforcement decision: advisory, with no gate change (R7).

## Recommended First Reads

- The parent spec: R1 to R3 and R7, and ADR 0006.
- `stack/schemas/stack-registry.schema.json` and one skill entry in
  `stack/goated-stack.yaml`.
- `scripts/validation/registry.py` and `scripts/validation/skill_packages.py`,
  and `tests/test_validate_skills.py`.
- `adapters/core/goated_core/reference_reads.py`, for the registry reader and
  its YAML subset, and `scripts/validation/adapters.py`, which checks that
  reader against `yaml.safe_load`.
- `skills/engineering/documentation-cleanup/scripts/inventory_docs.py`.
- `skills/README.md` (Support Files) and `AGENTS.md` (Editing Rules).

## Acceptance Criteria

- [ ] Every registry skill has a `kind`; `documentation-cleanup` lists its
      script; the schema accepts both fields under the bumped version.
- [ ] Validator fixtures show each R1 violation failing, and the real
      registry passing.
- [ ] A test shows the core's registry reader reading a registry with the
      new fields.
- [ ] `inventory_docs.py` has golden cases that run in the unit tests, and an
      intentionally changed output fails until updated by the update command.
- [ ] `skills/README.md`, `AGENTS.md` and the skill creator's evaluation
      reference carry R3's rules.
- [ ] The enforcement decision is recorded.
- [ ] The three repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks, the new validator fixtures, and the golden harness run.

## Enforcement Decision

Advisory, with no gate change (spec R7, ADR 0006). The skill text says when
to run each script step, and Ticket 154's usage-log `script` entry will show
whether it ran. Hook support under `AGENTS.md`: none in this ticket. No
skill's triggers, router gate, or route change; `kind` and `scripts` are
registry fields the core's reader skips, and a test shows the reader reads
the new registry unchanged. No gate, notice, closeout item, or reference
signal is added, so `stack/enforcement-contract.md` and the conformance
scenarios are unchanged.

Merge note: `adapters/claude-code/skill-usage/tests/registry-fixture.ts` is
generated from the registry. After resolving a merge in
`stack/goated-stack.yaml`, regenerate it with
`uv run python tests/test_skill_usage_mod.py --write` instead of merging it
by hand. Every skill entry needs a `kind`, including any a parallel ticket
adds.

## Blocked By

- None. Runs in Wave 23 beside Tickets 128, 129, 130 and 138; it shares
  `stack/goated-stack.yaml` with Ticket 128.

## Scope Exclusions

- New scripts for other skills: Tickets 151 to 158 and the amended Tickets
  143, 146, 148 and 149.
- The usage-log `script` entry: Ticket 154.
- Any router change or adapter hold.
