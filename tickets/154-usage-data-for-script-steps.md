# Ticket 154: Usage Data For Script Steps

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R4, R7; AC5, AC9, AC11,
AC12)

## Type

AFK. Decision D11 (the maintainer, 2026-11-30).

## What To Build

Let the usage log show whether agents run script steps, so a later hold can
rest on evidence.

- The usage log gains a `script` entry: the skill, the script's name and its
  exit status, and never its arguments, output or paths. The log version
  becomes 3, and the skill-usage mod and `goated_usage_report.py` read
  versions 1 to 3.
- The enforcement core records the entry when a shell call runs a script
  listed in the installed registry, matched by skill folder and script path.
  An adapter that cannot see shell calls records none, and its documentation
  says so.
- The usage report shows, per skill, how often its script steps ran in
  sessions that loaded the skill.
- Add the `Unreleased` changelog line, noting that the log version changed
  and how a reader of an older log migrates.
- When the core's registry reader learns to read each skill's `scripts`,
  give it a public way to do so, and point the compatibility test in
  `tests/test_skill_scripts.py` at it instead of the reader's private
  `_parse_yaml` (a Ticket 150 follow-up).

Record the enforcement decision: logging only, no gate or closeout change
(R7).

## Recommended First Reads

- The parent spec: R4 and Risks.
- `stack/schemas/usage-log.schema.json` and
  `adapters/core/goated_core/usage_log.py`.
- `adapters/core/goated_usage_report.py`.
- `tests/test_usage_log.py` and `tests/test_skill_usage_mod.py`.
- Ticket 145, merged before this one, for its shared-core changes.

## Acceptance Criteria

- [ ] A shell call running a registered script yields one `script` entry,
      with no arguments, output or paths; a call running anything else
      yields none.
- [ ] The schema accepts version 3; readers take versions 1 to 3 and still
      refuse other versions.
- [ ] The report shows script runs per skill.
- [ ] The skill-usage mod's tests pass; the adapter's text fixture is
      regenerated if it changes.
- [ ] The changelog line is added; the three repo checks pass.

## Expected Proof

- Unit tests for the entry, the readers and the report; the mod's tests; the
  repo checks.

## Blocked By

- `tickets/150-script-foundation.md`
- `tickets/145-guard-the-bar.md`, since both change the shared core.
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Scope Exclusions

- Any hold or notice for skipped script steps.
- Deciding the release's version: the release that ships this does.
