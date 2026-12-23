# Ticket 188: Show The Heavy-Run Queue On Request

## Parent Spec

`docs/specs/2026-12-23-fast-tests-and-heavy-run-turns.md` (R13; AC13, AC14)

## Type

AFK.

## What To Build

A small skill, `heavy-run-queue`, in `skills/agent-workflows/`. The user asks
who is running heavy tests, or types the skill's name, instead of remembering
a command with a long path.

The skill:

- finds the turn command that the user's instructions name, and runs its
  status view: the same command without the part that runs a check;
- answers in plain words: who holds the turn and since when, who waits and in
  what order, who is away with a place kept, or that the turn is free;
- says what the user can do next when something looks stuck, such as looking
  at the session that holds the turn. It never ends a process, edits the
  queue, or takes a turn itself;
- says so when the instructions name no turn command, and explains in a line
  or two that one is needed. It does not search the computer for one.

**It never names or depends on `tools/check_turn.py`.** ADR 0005 keeps every
skill independent of the tools, and the shared policy already refers to "the
turn command the user's instructions name". The skill uses the same words, so
it works with any command that has a status view, and it ships no copy of the
helper.

The status view proves nothing about the user's work, though the hooks count
any use of the helper as a check. The skill must say that its result is not
proof of a test run.

It loads only when the user asks about the queue or a stuck turn. An agent
told "not your turn" runs its command again, as its instructions say, and does
not need this skill.

Hook decision: none. The user starts the skill, it changes nothing, and no
gate, route or ticket order depends on it. Keep the core's built-in skill list
equal to the registry.

## Recommended First Reads

- `tools/README.md`, Turns For Heavy Runs: what the status view prints.
- `skills/README.md`: frontmatter, required sections, and the registry entry.
- `skills/productivity/caveman/SKILL.md`: a small skill the user starts.
- `stack/AGENTS.md`, Ownership And Delegation: the policy's wording.
- `docs/adr/0005-local-software-factory.md`: skills stay independent of tools.
- `stack/goated-stack.yaml` and the trigger prompt fixtures.

## Acceptance Criteria

- [ ] With a turn command in the user's instructions, asking who is running
      heavy tests gives the holder, since when, and the line in order.
- [ ] The free turn, a held turn with waiters, a waiter that is away, and a
      queue that cannot be read each get a correct, plain answer.
- [ ] With no turn command named, the skill says so and runs nothing.
- [ ] The skill runs only the status view. It starts no check, changes no
      queue file, and ends no process.
- [ ] The skill says that the queue's state is not proof of a test run.
- [ ] The skill names no tool from this repo and works when `tools/` is
      absent.
- [ ] The trigger fixtures select it for questions about the queue, and not
      for running tests or for a slow test suite.
- [ ] The registry, the core's skill list, `README.md`, the category README,
      `docs/how-to-use.md` and the skill-usage mod's registry copy include it.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The validator, trigger prompt, registry and skill-list tests.
- A live run in a fresh session against a throwaway queue folder: one with a
  free turn, one with a held turn and a waiter, and one with no turn command
  in its instructions.
- The repo checks in `AGENTS.md`, through the turn helper.

## Blocked By

- `tickets/187-point-policy-and-briefs-to-taking-turns.md`

## Scope Exclusions

- Changing the helper, its queue, or what the hooks count as a check.
- Clearing a stuck turn, or asking another session to stop.
- Installing the skill on the maintainer's computer. The sync after the merge
  does that, with a new junction.
