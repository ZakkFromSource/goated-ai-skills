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

## Enforcement Decision

Recorded 2026-12-21: **logging only** (R7). The core gains a usage-log
`script` entry and a report table; no gate, notice, closeout item, override
or contract text changes, and no skill's triggers, route place or scripts
change. A `script` entry is the hook system's whole support here: a later
hold on skipped script steps can rest on its counts, and that would be its
own ticket.

## Log Version Migration

No `CHANGELOG.md` line yet: v2.0.0 is not cut, so the release that ships
this writes it, with this note.

The usage log's version is now 3: the core writes every entry with
`"log": 3`, and adds one entry type, `script` (`skill`, `script`,
`status`). Version 1 and 2 entries mean the same as before, and the core's
reader, `goated_usage_report.py` and the skill-usage mod read versions 1
to 3 in one log, so an existing log needs no rewrite.

A reader of its own that knows only versions 1 and 2 refuses a log once
the core writes its first version 3 entry. To migrate it:

1. Accept version 3 wherever it checks the version.
2. Accept, or pass over as an unknown type, `script` entries, which need
   `skill`, `script` and `status`.
3. Keep refusing every other version.

A reader that cannot change yet can read the log up to its first version 3
line. Nothing else about an entry changed.
