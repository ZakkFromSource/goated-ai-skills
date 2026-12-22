# Ticket 174: The Validator Reports A Finding It Cannot Print

## Parent Spec

None. A follow-up from the review of Ticket 149, accepted by the maintainer
on 2026-12-22.

## Type

AFK.

## What To Build

The validator prints findings that quote the file at fault. When the output
encoding can't hold a quoted character, it stops with a traceback instead of
its report. Reproduced on `main` at `5d3b3eb`: with
`stack/fixtures/routing/trigger-prompts/prompts.yaml` holding a YAML syntax
error next to an arrow character, and the output encoding set to `cp1252`,
`scripts/validate_skills.py` ends in `UnicodeEncodeError` from
`print_findings`. With UTF-8 the same file is reported properly. Windows
often uses `cp1252` for piped output, so the person who needs the message
most may not get it.

Make every finding print under any output encoding, with a character the
encoding can't hold shown as an escape. Fix it once, where the command sets
up its output, not in each message. Output that prints today doesn't change.

## Recommended First Reads

- `scripts/validate_skills.py`, its entry point.
- `scripts/validation/reporting.py`, `print_findings`.
- `tests/test_validator_compatibility.py`, which pins the output.

## Acceptance Criteria

- [ ] With the file above and `cp1252` output, the validator prints the
      finding and the rest of the report, with the exit code it has under
      UTF-8.
- [ ] Output under UTF-8 is byte-for-byte what it was.
- [ ] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- A test that runs the validator with `cp1252` output and fails before the
  change.

## Blocked By

- None

## Scope Exclusions

- Other scripts, unless they share the same entry point.
- Changing which findings block.
