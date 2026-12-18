# Ticket 152: Skill Scaffold And Check

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R6, the skill-scaffold row,
R7; AC7, AC9, AC11, AC12)

## Type

AFK. Decision D8 (the maintainer, 2026-11-30).

## What To Build

`framework-agnostic-skill-creator` becomes a `hybrid` skill with two
`goated`-tier scripts:

- **scaffold**: creates a skill folder in the lean schema, with frontmatter,
  the required sections and empty support folders. It is a dry run by
  default and writes only with its flag.
- **check**: reports a skill's frontmatter, required sections and broken
  links, read-only, so a project without this repo can check its skills.

The check's rules are a subset of `scripts/validate_skills.py`, and a test
keeps the two in agreement on shared fixtures. The skill's workflow names
each script step and its fallback.

Record the enforcement decision: advisory (R7).

## Recommended First Reads

- The parent spec: R3 and R6.
- `skills/agent-workflows/framework-agnostic-skill-creator/SKILL.md`.
- `skills/README.md` (frontmatter schema, required sections, support files).
- `scripts/validation/skill_packages.py` and `tests/test_validate_skills.py`.

## Acceptance Criteria

- [ ] Both scripts are registered with golden cases; the scaffold's dry-run
      case changes nothing.
- [ ] A scaffolded skill passes the repo validator once filled in.
- [ ] A test shows the check and the repo validator agree on shared fixtures.
- [ ] The enforcement decision is recorded; the skill stays under the soft
      line cap; the three repo checks pass.

## Expected Proof

- Golden cases, the agreement test, and the repo checks.

## Enforcement Decision

Advisory, with no gate change (spec R7, ADR 0006).
`framework-agnostic-skill-creator` names its two script steps and their
fallbacks in steps 4 and 6 of its workflow, and Ticket 154's usage-log
`script` entry will show whether they ran. Hook support under `AGENTS.md`:
none. The skill's triggers, router gate, and place in routes are unchanged;
its registry entry gains `kind: hybrid` and `scripts`, fields the core's
reader skips. Its references stay advisory, and the scripts are not
references, so no reference signal is added. No gate, notice, closeout
item, or reference signal is added, so `stack/enforcement-contract.md` and
the conformance scenarios are unchanged.

Agreement: `check.py` repeats the validator's frontmatter, required-section
and link rules with the same messages, and reads frontmatter with a small
standard-library YAML reader for the forms skills use. It checks the
category folder only when the folder above a skill is named for a category,
which is always true under the validator's layout. The validator's location,
`openai.yaml`, path-leak, deprecated-name and registry checks stay out of the
subset. `tests/test_skill_scaffold_and_check.py` holds the two to the same
findings on the check's golden inputs, a skill with every legacy key
(written at test time, since the validator's drift scan reports legacy keys
in tracked files), a fresh scaffold, and this repo's skills. A parse error
counts as the same finding whatever its detail, which each parser words its
own way. The test also holds the check's rule sets equal to the validator's,
and the reader to `yaml.safe_load` on every real frontmatter and on the
multi-line and commented scalar forms. A `>` block with more-indented lines
is valid YAML the reader reports as unsupported.

## Blocked By

- `tickets/150-script-foundation.md`

## Scope Exclusions

- Registering a skill in a project's own registry or catalogs.
- Replacing `scripts/validate_skills.py`, which stays the repo's authority.
