# Ticket 140: A Hold On Pushes Past The Hard Limits

## Parent Spec

`docs/specs/2026-11-29-model-tiered-autonomy.md` (R6; AC5, AC10)

## Type

AFK. Decisions D9, D15 and D16 (the maintainer, 2026-11-29).

## What To Build

A new strict gate in the shared core (`adapters/core/goated_core/`) that
holds, at every tier:

- a force-push to a shared branch;
- a push to a protected branch.

Protected branches are the repository's default branch plus any the trust
config or the project names. A branch is shared when it had a
remote-tracking ref before this session first pushed it. The core reads
local refs only, never the network, and saves the branches the session
pushed first with its other session facts. A branch an earlier session
pushed counts as shared.

A person's prompt clears the hold for its turn with a phrase naming the
branch, in either form: `push to <branch>` or `allow push to <branch>`,
and `force-push to <branch>` or `allow force-push to <branch>`.
`push main` names the default branch. A negated phrase does not count, as
with the existing overrides.

The gate needs no tier and no new event-model field. State it in
`stack/enforcement-contract.md` (Gates, Overrides, and its detection
detail), with conformance scenarios under `stack/fixtures/enforcement/` for
holding, each clear way, and the near misses: a push to an unprotected
branch, a force-push to a branch the session created, and a dry run.

## Recommended First Reads

- The parent spec: R6, D15 and D16.
- The policy text from Ticket 138.
- `stack/enforcement-contract.md`: Gates, Overrides, Branch Size (how the
  core already runs git), and Commits And Pull Requests.
- `docs/adr/0004-portable-enforcement-core.md`: session facts and what the
  event model carries.
- `adapters/core/goated_core/` and `tests/core_scenarios.py`.

## Acceptance Criteria

- [ ] The gate is in the shared core, stated in the enforcement contract,
      and its override phrases are in Overrides.
- [ ] Conformance scenarios cover holding, each clear way, and the three
      named near misses, plus a negated phrase that does not clear.
- [ ] The adapter's text fixture is regenerated, and the skill-usage mod's
      tests pass.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The conformance scenarios, the unit tests, and the repo checks in
  `AGENTS.md`.

## Hook Support

Decision: a gate, `hard-limit`, strict, in the shared core
(`adapters/core/goated_core/pushes.py`), written over the event model: it
reads a `shell_command`'s `git push` and the checkout's local refs, and
names no harness, tool or file layout. It needs no new event-model field and
no tier. No skill is added, renamed or retriggered, and no route, ticket
order or script step changes, so there is no notice, closeout item, registry
reference signal or usage-log entry beyond the hold itself, which the usage
log records as it does every hold. A harness that sends pushes as calls
other than shell commands gives the core no push to judge, so its adapter
fails open there and documents it, as the contract's What An Adapter May
Leave Out says; the Claude Code adapter's README notes that a push by an MCP
tool reaches it as a commit tool. The skill-usage mod names the new hold
(`meaning.ts`) and its adapter text fixture carries it.

The gate protects the remote's default branch only. Ticket 139's trust
config has a `protected_branches` field, but the gate does not read it yet:
the core reads no file and takes no event-model field for it. Branches the
trust config or the project names stay advisory until a follow-up ticket
gives the core a way to read them.

Review changes (the maintainer's phased review): the matching refspec (`:`,
`+:`) and pushes whose refspecs come from settings (`push.default`,
`remote.<r>.push`, `remote.<r>.mirror`, from the checkout or the command
line's `-c`) are judged; a push to a configured remote's URL is judged as
that remote; and a push phrase counts only as a plain request, not in shown
text, a question, after a negation in its sentence, or after a condition
word in its clause.

## Blocked By

- `tickets/138-trust-tiers-in-the-shared-policy.md`.

## Scope Exclusions

- Enforcing anything above the hard limits, such as a push at the
  `balanced` tier (advisory in version 1).
- The push guard's scan (deferred).
- Syncing installed copies: the lead does that after merging.
