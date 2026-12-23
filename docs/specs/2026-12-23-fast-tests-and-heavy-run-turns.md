# Fast Tests And Turns For Heavy Runs

## Status

Approved by the maintainer on 2026-12-23. Ticket ready: Tickets 185 to 188,
in [the order file](../../tickets/fast-tests-and-heavy-run-turns-order.md).
R13 and Ticket 188 were added later that day, at the maintainer's request.
The maintainer chose the scope, the limits and the timing
([Decisions](#decisions)); details settled by the lead are marked as such.

## Mode

Compact.

## Problem

Agents write test suites that are slow and write heavily to the drive, and
sessions that run them at the same time overload the computer they share.

- **The slowness has common causes that GOATED does not teach.** Rebuilding
  several projects' suites showed the same few: expensive setup repeated for
  each test, the same full data processed again, real waits, needless separate
  programs, and forced writes or large generated files. The number of tests
  was rarely the cause. The `tdd` and `quality-gates` skills cover none of
  these, and say nothing of worker limits or a time limit for each test.
- **Nothing makes sessions take turns.** A shared lock folder, used by hand,
  gave unfair turns, covered only the sessions that were told of it, and led
  each session to write its own wrapper. Nobody had tested clearing a lock
  left by a crashed session.

## Goals

- An agent meets the rules for fast tests while it writes tests, and the rules
  for a check command while it sets one up.
- An agent asked to speed up a slow suite has a method that keeps the suite's
  power to catch faults.
- Sessions that share a computer run heavy checks one at a time, in a fair
  order, with nothing to clean up after a crash.

## Non-Goals

- A new skill for fast tests, or a scanner that looks for slow test patterns.
- A hook that requires the helper. It waits for evidence that sessions skip it.
- Changing a target project's tests, or CI.
- One queue across several computers or user accounts.
- Clearing or reading the old, hand-made lock folder.

## Requirements

### Guidance

- **R1. Writing fast tests.** `tdd`'s `test-design.md` owns these rules:
  - make expensive setup once and share it read-only, with a guard that fails
    a test that changes it; a test that must change it gets its own copy;
  - process a full data set once, and share the result or run only the part
    the test is about;
  - fakes answer at once; wait for a condition with a generous limit, not for
    a time, unless the wait is the behavior being proved;
  - start a separate program only when that is what the test proves;
  - no forced writes, unless the test proves that the product asks for one,
    and no large generated files;
  - never use the user's real folders, logs or shortcuts, or a fixed shared
    temporary folder; use one the test owns.
- **R2. A check command with limits.** `quality-gates`'
  `writing-checks-and-ci.md` says that the aggregate command states the most
  workers it uses, that every test has a time limit which ends it and names
  it, and that a passed test's files are deleted while a failed test's are
  kept.
- **R3. Repairing a slow suite.** A new `quality-gates` reference,
  `slow-test-suites.md`, gives the method: measure before changing anything;
  look for repeated work before blaming the number of tests; hand whole files
  to free workers, slowest first, and split a file much slower than the rest;
  prove a rewritten suite by planting faults and comparing what the old and new
  versions catch. It says that removing, skipping or weakening a test for
  speed needs the user's yes. A short list names tool quirks, each confirmed
  against the tool's current documentation.

### The Helper

- **R4. One command.** `tools/check_turn.py -- <command>` waits for a turn,
  runs the command, passes its output through as it appears, and returns its
  exit code. With no command it shows who holds the turn and who waits, and
  changes nothing.
- **R5. One at a time.** No two commands started through the helper by one
  user on one computer run together. An operating system lock holds the turn, so
  it ends with the process that held it, also after a crash.
- **R6. Fair order.** Waiters go in order of arrival. A waiter that has left
  keeps its place for 3 minutes and does not block those who are present.
- **R7. Short waits.** One call waits up to 4 minutes, then says plainly that
  it is not the caller's turn, who holds it, the caller's place, and to run the
  same command again. After 20 minutes in total it also says to tell the user.
  The message, not only the exit code, tells this apart from the command's
  own failure.
- **R8. Load.** The first in line starts only when the processor averages
  below 60% busy over a few seconds. The aim is to keep the computer near 80%
  at most, with four test workers.
- **R9. Clean ends.** Cancelling ends the command and everything it started
  before the turn passes on. A command that calls the helper again runs at
  once. If the queue cannot be read, the helper warns, keeps to the lock and
  the load check, and runs.
- **R10. Little stored.** The queue lives in one folder under the user's
  home, which a setting can move. It holds the project folder's name and
  times, and never the command, which could contain a secret.

### Pointing To It

- **R11. The shared policy** says that sessions sharing a computer run heavy
  checks one at a time, through the turn command the user's instructions name
  if there is one, and that delegated agents run only the tests for their own
  change. It does not name the tool, since the policy is installed without it.
- **R12. The implementer brief** in `subagent-driven-development` and this
  repo's validation rules agree with R11.
- **R13. A skill shows the queue.** When the user asks who is running heavy
  checks, a small skill runs the status view of the turn command their
  instructions name, and answers in plain words. It changes nothing, and says
  so when no turn command is named.

## Acceptance Criteria

- [ ] **AC1.** `test-design.md` holds every rule in R1, and names no project.
- [ ] **AC2.** `writing-checks-and-ci.md` holds R2.
- [ ] **AC3.** `slow-test-suites.md` holds R3, is reached from
      `quality-gates` and its registry entry, and each quirk in it cites the
      documentation that confirms it.
- [ ] **AC4.** A request to speed up a slow test suite routes to
      `quality-gates`, and the existing trigger fixtures still pass.
- [ ] **AC5.** Two runs started together do not overlap, and three waiters run
      in order of arrival.
- [ ] **AC6.** After a failed, cancelled or killed holder, the next waiter
      runs with nothing to clean up by hand; a failed command's exit code comes
      through, and a cancelled one leaves no process behind.
- [ ] **AC7.** A waiter that left blocks nobody, returns to its place within
      3 minutes, and loses it after.
- [ ] **AC8.** The helper does not start on a busy processor, and its
      messages at 4 and 20 minutes say what R7 asks.
- [ ] **AC9.** A nested call runs at once, and an unreadable queue gives a
      warning and still runs.
- [ ] **AC10.** The stored queue holds no command text.
- [ ] **AC11.** The helper's tests pass on Windows and Linux in seconds, with
      a separate queue folder and without loading the computer.
- [ ] **AC12.** The shared policy, the implementer brief, `AGENTS.md` and
      `tools/README.md` agree on heavy runs and on what a tool may write.
- [ ] **AC13.** The repo checks in `AGENTS.md` pass.
- [ ] **AC14.** Asking about the queue gives who holds the turn and who waits,
      without naming a tool from this repo or changing the queue.

## Constraints

- The helper is one Python file on the standard library, readable for a
  beginner to intermediate programmer, that still works when copied elsewhere.
- Its name keeps the whole word `check`, because the hooks count a wrapped
  test run as proof only by the script's name. It works in the foreground,
  because a background run does not count
  ([the contract](../../stack/enforcement-contract.md)).
- No skill, hook or install step calls or names the tool (ADR 0005).
- A `SKILL.md` stays within its word budget. `tdd` gets no new text in it.

## Decisions

- **Scope:** guidance in the existing skills plus the helper, and no hook for
  now. Chosen by the maintainer.
- **Limits:** start below 60% load, and tell the user after 20 minutes.
  Chosen by the maintainer.
- **Timing:** before `v2.0.0`, so the release rule is unchanged and no
  `CHANGELOG.md` line is needed. Chosen by the maintainer.
- **`scripts/run_checks.py` does not take a turn by itself** for now. Sessions
  wrap it, so the repo's checks stay independent of an optional tool. Chosen by
  the maintainer, to revisit once the helper has proven itself.
- **A 4-minute wait per call:** common agent tools stop a foreground command
  after 10 minutes, which must hold the wait and a suite of over 5 minutes.
  Settled by the lead.
- **No new ADR:** ADR 0005's opt-in layer covers a tool that coordinates
  parallel sessions. `tools/README.md` and `AGENTS.md` gain the one exception
  it needs, a queue folder with a default place. Settled by the lead.
- **The queue skill reads the command from the user's instructions** instead
  of naming the helper or carrying a copy, so it stays independent of the tools
  as ADR 0005 asks. Settled by the lead.
- **Hook decision:** none. `test-design.md` already has a registry signal, and
  no portable tool call shows that a suite is slow.

## Known Limits

- If the helper is killed outright, its command may run on after the turn is
  free. The load check is the only backstop.
- Runs started without the helper are seen only through the load.
- The load limit rests on one short comparison on one Windows computer, where
  the system's reading ran low.

## Open Questions

- None.

## Sources

- `docs/agents/project-standards.md`, Test Speed: this repo's own rules.
- `docs/adr/0005-local-software-factory.md`: what the opt-in layer may do.
- `tools/README.md`: the rules every tool follows.
- `scripts/run_checks.py`: worker limit, time limits, ending a process tree.
