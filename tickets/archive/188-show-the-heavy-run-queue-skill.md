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

- [x] With a turn command in the user's instructions, asking who is running
      heavy tests gives the holder, since when, and the line in order.
- [x] The free turn, a held turn with waiters, a waiter that is away, and a
      queue that cannot be read each get a correct, plain answer.
- [x] With no turn command named, the skill says so and runs nothing.
- [x] The skill runs only the status view. It starts no check, changes no
      queue file, and ends no process.
- [x] The skill says that the queue's state is not proof of a test run.
- [x] The skill names no tool from this repo and works when `tools/` is
      absent.
- [x] The trigger fixtures select it for questions about the queue, and not
      for running tests or for a slow test suite.
- [x] The registry, the core's skill list, `README.md`, the category README,
      `docs/how-to-use.md` and the skill-usage mod's registry copy include it.
- [x] The repo checks in `AGENTS.md` pass.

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

## Results

**Hook decision: none**, as planned above: no gate, notice, closeout item or
reference signal. The user starts the skill, it changes nothing, it ships no
references or scripts, and no gate, route or ticket order depends on it. The
usage log records its loads like any other skill's. The core's skill list and
the registry both hold 51 names.

**Live runs** (2026-12-24, Claude Code 2.1.325, Haiku 5.5): one run per case, in
a throwaway project with its own queue folder and a renamed copy of a turn
command outside any `tools/` folder. The user's global instructions were not
loaded, which a control run confirmed. The instruction that names the command
stood in the throwaway project's own file. Each run was asked "Who is running
heavy tests right now?", and the held-turn run also that nothing seemed to move.

| Case | What it ran | What it answered |
| --- | --- | --- |
| Free turn | The status view, once | Free, nobody waits |
| Held, one caller away, one waiting | The status view, once | The holder and since when, both callers in order, who is away with a place kept, and to look at the holder's session |
| Queue cannot be read | The status view, once | The turn reads as free, the line is unknown, and the shown "Waiting: 0" is not reliable |
| No turn command named | Nothing | No command is named, so there is no queue to read |

The three runs that read a queue also said that it is no proof of a test run.
An earlier run of the last case was discarded, because it had loaded part of
the global instructions.

**Skill choice.** Haiku 5.5 chose from all 51 names and descriptions for ten
requests. The four about the queue got this skill, and the six others did not,
among them running the tests, a slow suite, and a hanging test. This is one
run; a second returned no usable answer.

The word-based trigger check lists two warnings, both chance word matches that
the model run did not share: "run" is in the skill's name, and "Turn this vague
request into requirements" shares the word "turn".

**Tests.** `tests/test_heavy_run_queue_skill.py` fails when a file of the skill
names anything from `tools/`; it was seen to fail on a planted file.

**Limits.** No run without the skill was made for comparison, and no harness
other than Claude Code was tried.
