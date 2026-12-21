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

## Acceptance Criteria

- [ ] A command matching a row of the profile's Commands And Checks table
      counts as a check; any other command behaves as before.
- [ ] A row added to the profile in the current session does not count.
- [ ] Without a profile, or with an unreadable one, behaviour is unchanged
      (fails open as the contract describes).
- [ ] The contract states the rule, with scenarios for holding, clearing
      and the near miss; the conformance runner passes.
- [ ] `code-security-review`'s result is recorded in the ticket.
- [ ] The three repo checks and the mod tests pass.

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
