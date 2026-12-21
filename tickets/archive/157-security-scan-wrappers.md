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

- [x] The script is registered with golden cases built from recorded scanner
      output, including a missing tool. Live scanners do not run in CI, and
      its registry entry records that, as R2 requires.
- [x] The script installs nothing and writes nothing.
- [x] No scanner is named as a requirement.
- [ ] The enforcement decision is recorded; the skill stays under the soft
      line cap; the changelog line is added; the three repo checks pass.
      All but the changelog line: no `CHANGELOG.md` lines until `v2.0.0`
      is cut (Wave 26 brief).

## Expected Proof

- Golden cases and the repo checks.

## Implementation Notes

- **Script.** `skills/engineering/code-security-review/scripts/run_scanners.py`,
  `toolchain` tier, read-only. It knows gitleaks and detect-secrets for
  secrets, and osv-scanner and `npm audit` for dependencies, all as
  examples. It runs the ones on PATH, names the rest `missing`, and lists a
  gap for a category where none ran. The workflow marks it in step 2 with
  its fallback, and `references/scanner-step.md` holds the detail, so
  `SKILL.md` stays at 1,536 words (1,537 before) and 152 lines.
- **Recorded output.** `--recorded DIR` reads saved scanner reports instead
  of running scanners. The golden cases use it, so they need only Python.
  No scanner was installed here: the recorded reports follow each tool's
  documented JSON format with fixture values, not live captures.
- **Registry: `tool` and `ci`.** The schema requires `tool` on a
  `toolchain` script, as "the command its cases need on PATH". The cases
  replay recorded output and need only Python, so the entry names
  `tool: python` and leaves `ci` at its default, so the cases run in CI.
  Live scanners never run in CI because no case runs one. The registry
  shows this through `tool: python`, not through a scanner's name. Naming
  a scanner with `ci: false` would have skipped every case wherever that
  scanner is missing, CI included, and made it read as a requirement.
- **Harness.** The script is Python, so `scripts/validation/golden.py` is
  unchanged.

## Enforcement Decision

Advisory, with no gate change (spec R7, ADR 0006). `code-security-review`
names its script step and fallback in step 2 of its workflow, and Ticket
154's usage-log `script` entry will show whether it ran. Hook support under
`AGENTS.md`: none beyond that entry. The skill's triggers, router gate, and
place in routes are unchanged; its registry entry gains `kind: hybrid` and
`scripts`, fields the core's reader skips. The script only reads, so no
write gate or closeout item applies. The new reference,
`scanner-step.md`, is advisory: whether secrets or dependencies are in a
review's scope is a judgment no tool call shows. No gate, notice, closeout
item, or reference signal is added, so `stack/enforcement-contract.md` and
the conformance scenarios are unchanged.

## Security Review (R8)

`code-security-review` was loaded for this change; static review gate, not
a full audit.

- Scope: from `5e696bc`, the new script, its reference, the `SKILL.md`
  script step, the registry entry, and the golden fixtures.
- Trust path: the agent runs the script on a project under review, which
  may be untrusted. The script resolves scanner names to programs and runs
  them with fixed arguments in the project root (app to shell), and prints
  their reports (secrets to stdout).
- Finding, fixed in this change (MEDIUM, untrusted program execution): on
  Windows, `shutil.which` searches the current folder before PATH unless
  `NoDefaultCurrentDirectoryInExePath` is set, and a relative PATH entry
  resolves against the current folder. Run from a project's root, the
  first draft ran a `gitleaks.bat` the project shipped. Reproduced, then
  fixed: `find_executable` looks only in absolute PATH folders outside the
  scanned folder and drops the current-folder match. Rechecked: the
  planted program no longer runs, and a scanner on PATH still does.
- Controls checked: no shell, and arguments are constants, so no
  injection through paths or names. Standard input is closed. gitleaks
  runs with `--redact`, and the report prints file, line, and rule, never
  `Secret`, `Match`, or `hashed_secret`; the `findings` case pins this
  with an unredacted fixture value that must not appear. The script
  installs nothing and writes nothing. Every golden case checks its input
  folder is unchanged, and a live run with fake scanners left the scanned
  folder empty.
- Residual risk: `npm audit` and osv-scanner send package names and
  versions to an advisory service, and a project's `.npmrc` can redirect
  `npm audit` to another registry. The reference says both. A scanner
  reads its own config from the project, such as `.gitleaks.toml`, which
  can narrow what it reports; treat a clean result as the scanner's view
  only. The live path (finding programs, exit codes) is proved by manual
  runs with fake scanners on Windows, not by golden cases, which replay
  output.

## Blocked By

- `tickets/150-script-foundation.md`
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Scope Exclusions

- Installing scanners or adding them to CI: `quality-gates` (Ticket 146).
- Fixing findings.
