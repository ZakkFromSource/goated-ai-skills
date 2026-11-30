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

## Blocked By

- `tickets/150-script-foundation.md`

## Scope Exclusions

- Registering a skill in a project's own registry or catalogs.
- Replacing `scripts/validate_skills.py`, which stays the repo's authority.
