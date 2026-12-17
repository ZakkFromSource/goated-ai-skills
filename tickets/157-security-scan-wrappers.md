# Ticket 157: Security Scan Wrappers

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R6, the security-scans row,
R7, R8; AC7, AC9, AC11, AC12)

## Type

AFK. Decision D8 (the maintainer, 2026-11-30).

## What To Build

`code-security-review` becomes a `hybrid` skill with a `toolchain`-tier
script that runs whichever secret scanner and dependency auditor the project
already has, and reports their findings in one format. It names any tool
that is missing and never installs one. It writes nothing. Judging findings
stays with the skill. The workflow names the script step and its fallback.
Add the `Unreleased` changelog line. The golden harness
(`scripts/validation/golden.py`) runs only Python scripts; a script in
another form extends it, with a harness test, in the same change (a Ticket
150 follow-up).

This ticket runs outside tools, so it loads `code-security-review` itself
for its own change (R8).

Record the enforcement decision: advisory (R7).

## Recommended First Reads

- The parent spec: R6 and R8.
- `skills/engineering/code-security-review/SKILL.md` and its references.
- `skills/README.md`'s script-step rules from Ticket 150.

## Acceptance Criteria

- [ ] The script is registered with golden cases built from recorded scanner
      output, including a missing tool. Live scanners do not run in CI, and
      its registry entry records that, as R2 requires.
- [ ] The script installs nothing and writes nothing.
- [ ] No scanner is named as a requirement.
- [ ] The enforcement decision is recorded; the skill stays under the soft
      line cap; the changelog line is added; the three repo checks pass.

## Expected Proof

- Golden cases and the repo checks.

## Blocked By

- `tickets/150-script-foundation.md`
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Scope Exclusions

- Installing scanners or adding them to CI: `quality-gates` (Ticket 146).
- Fixing findings.
