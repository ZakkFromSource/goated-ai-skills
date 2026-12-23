# Ticket 187: Point The Policy And Briefs To Taking Turns

## Parent Spec

`docs/specs/2026-12-23-fast-tests-and-heavy-run-turns.md` (R11, R12; AC12,
AC13)

## Type

AFK.

## What To Build

One short rule reaches every agent that may start a heavy run:

- **`stack/AGENTS.md`:** sessions that share a computer run heavy checks one
  at a time, through the turn command the user's instructions name, if there
  is one. Delegated agents run only the tests for their own change, and the
  main agent makes the one full run.
- **The implementer brief in `subagent-driven-development`:** the same limit
  on what a delegated agent runs.
- **`AGENTS.md`, Validation:** in this repo, the full check command goes
  through `tools/check_turn.py` when other sessions may be running heavy work.
  CI runs without it. Only heavy checks go through it, never a commit, a push
  or other work: the hooks cannot see what a wrapped command does. Showing the
  queue is not a check, though the hooks count it as one.
- **Docs that list the tools:** `README.md` and
  `docs/agents/context-matrix.md` name the helper beside installed-copy sync,
  and `tools/README.md` gains the "heavy checks only" rule.

`test_check_turn` is now one of the slowest test files, so it joins
`SLOWEST_FIRST` in `scripts/run_checks.py`, as Test Speed asks.

The policy and the skill do not name the tool, because both are installed
without it. The wording stays short, since every session loads the policy.

Hook decision: none. No gate, trigger or route changes.

## Recommended First Reads

- `stack/AGENTS.md`: Ownership And Delegation, and Readability And Proof.
- `skills/agent-workflows/subagent-driven-development/`: the implementer
  prompt.
- `AGENTS.md`, Validation.
- `tools/README.md`: the helper, as Ticket 186 left it.

## Acceptance Criteria

- [ ] The policy holds the rule once, without naming the tool, and every test
      or fixture that quotes the policy agrees.
- [ ] The implementer brief limits a delegated agent to the tests for its own
      change.
- [ ] `AGENTS.md` says when to take a turn, with a command that works as
      written.
- [ ] `AGENTS.md` and `tools/README.md` limit the helper to heavy checks, and
      say that commits and pushes never go through it.
- [ ] `README.md` and `docs/agents/context-matrix.md` name the helper, and
      `SLOWEST_FIRST` lists its test file in its place by time.
- [ ] The policy, the brief, `AGENTS.md`, `tools/README.md` and Test Speed in
      `docs/agents/project-standards.md` do not contradict each other.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The validator, context comparison, and the tests that quote policy or skill
  text.
- The command in `AGENTS.md`, run as written.
- Manual markdown review.

## Blocked By

- `tickets/186-take-turns-with-heavy-runs.md`

## Scope Exclusions

- Changing the helper, or having any check call it.
- Test-writing guidance (Ticket 185).
- Any user's own instruction files or installed copies.
