# Ticket 167: Checks The Project Lists Count As Checks

## Parent Spec

None. The Wave 26 retrospective (2026-12-21), proposal 4, accepted by the
maintainer.

## Type

AFK. It changes the shared core, the enforcement contract and its
conformance scenarios.

## What To Build

The closeout's Proof item clears when a check runs after the last code
change. The core decides what a check is from fixed tables in
`adapters/core/goated_core/shell.py`: test runners, linters, `make` targets
and so on. A project's own check commands outside those tables earn no
credit:

- In Wave 26, Ticket 154's session ran the skill-usage mod's tests
  (`claude plugin test .`), which passed, and still had to commit with a
  `goated-skip` line.
- An earlier round noted the same for this repo's conformance runner.

Let the core also count the commands a project lists in its standards
profile's Commands And Checks table, when that profile is among the
project's context documents (`project.context_docs` in the event model).
That keeps the rule harness-neutral (ADR 0004): no harness or tool name
enters the core, and each project says what its checks are.

Guard the bar: a command added to the profile during the current session
doesn't count, so an agent can't clear its own Proof item by listing
`echo ok` as a check. Load `code-security-review` for this change.

Record the enforcement decision, and update `stack/enforcement-contract.md`
and its conformance scenarios:
- holding: an unlisted command leaves Proof open;
- clearing: a profile-listed command clears it;
- near miss: a command listed only during this session does not clear it.

## Recommended First Reads

- `adapters/core/goated_core/shell.py` (`_is_check` and its tables).
- The event model's `project.context_docs`, and where the core reads it
  (`gates.py`).
- `stack/enforcement-contract.md`, the Proof item.
- `docs/agents/project-standards.md`, Commands And Checks, the table this
  would read.
- `AGENTS.md`, the hook-decision and harness-neutral rules.

## Enforcement Decision

Recorded 2026-12-21: **the Proof item's evidence widens; no gate, notice, or
closeout item is added.**

- The core reads the profile once, at a new or cleared session's start, and
  keeps digests of the listed commands in the session's state
  (`listed_checks.py`). Only that list counts, so a row the session adds
  never does. With no start seen, or with lost state, none counts.
- "Is this a check" stays one definition. A listed check also counts for
  Unfinished, Red, and the `repeated-failure` gate, whose rules are
  unchanged. Otherwise a listed check that failed would clear Proof and
  nothing would report the failure.
- **Narrower than the ticket's words:** a listed plain read, `git`, `gh` or
  `glab` command, text tool, write, or install does not count. This repo's
  own table lists `git status --short` and `rg --files`, which would have
  cleared Proof after any change. After review, this covers a package
  manager's install, restore, or update that names no package (`npm install`,
  `uv sync`), and what a runner runs (`uv run git status`). A write counts
  against a command only when the core can see it.
- After review, the profile's `tools/sync_installed_copies.py` row says "(dry
  run, not a check)", so the core lists nothing for it.
- The core needed neither the event-model schema nor the Claude Code
  translation: it already gets `project.context_docs` and the project's
  folder at the session's start. The example adapter now sends
  `context_docs`, which the clearing scenario needs.

## Security Review

`code-security-review`, 2026-12-21, on this ticket's working-tree change
against `44e89f1`. A static review gate, not a full audit. No scanner ran:
the change touches no dependency and holds no secret; the diff was read
instead.

- **Trust path:** a session can edit the profile (entry point), which decides
  what clears the closeout's Proof item (the guard). The boundary is the
  session's start: the list is frozen there, before the session makes a call.
- **Result:** no high-evidence finding. Tested: a row added mid-session, then
  a resume, compaction, clear, or second start; a profile first written
  mid-session; lost state; a start never seen; a `<placeholder>` row; extra
  words such as `--help`; a background run; a failed run.
- **Residual risk, accepted by the ticket's rule:**
  - A row one session adds counts in the next one, even uncommitted. The
    diff that added it is where a person sees it.
  - A listed command is trusted by its words. A row such as
    `bash -c 'exit 0'`, or a listed script edited to do nothing, counts, as
    a script named `check.sh` already did. So does a listed formatter
    (`black .`), whose writes the core cannot see; the contract says so.
- **After the ticket's review (2026-12-21):** the reviewer could not get past
  the session-start freeze, but found that listed bare installs, `git` inside
  a runner, and this repo's sync tool row cleared Proof, against this
  ticket's own rule. All three are closed, the first two with tests seen
  failing first. The fix only narrows what counts; a static reread of it
  found nothing new.

## Acceptance Criteria

- [x] A command matching a row of the profile's Commands And Checks table
      counts as a check, but for those that can check nothing (see the
      Enforcement Decision); any other command behaves as before.
- [x] A row added to the profile in the current session does not count.
- [x] Without a profile, or with an unreadable one, behaviour is unchanged
      (fails open as the contract describes).
- [x] The contract states the rule, with scenarios for holding, clearing
      and the near miss; the conformance runner passes.
- [x] `code-security-review`'s result is recorded in the ticket.
- [x] The three repo checks and the mod tests pass.

## Expected Proof

- Core unit tests, conformance scenarios, a probe replaying 154's commit
  after `claude plugin test .` (it clears Proof, given the row), and the
  repo checks.

## Blocked By

- None

## Scope Exclusions

- Adding rows to this repo's profile. Proposal 1, the mod tests in the
  checks lists, was not accepted.
- Any other closeout item.
