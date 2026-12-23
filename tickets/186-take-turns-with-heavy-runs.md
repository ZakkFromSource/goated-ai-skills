# Ticket 186: Take Turns With Heavy Runs

## Parent Spec

`docs/specs/2026-12-23-fast-tests-and-heavy-run-turns.md` (R4 to R10; AC5 to
AC11, AC13)

## Type

AFK.

## What To Build

`tools/check_turn.py`, an opt-in command that lets sessions on one computer
run heavy checks one at a time:

```
python tools/check_turn.py -- <command>    run the command when it is your turn
python tools/check_turn.py                 show who holds the turn and who waits
```

The spec's R4 to R10 say what a caller sees. Design points already settled:

- **The lock decides, the queue only orders.** An operating system lock held
  while the command runs is what stops two runs. The command must not inherit
  it, or a leftover child could keep the turn.
- **Returning callers are matched by a hash** of the project folder and the
  command. Two callers in the same folder with the same command must still
  run one at a time, and neither may take the other's place without notice.
- **Exit codes:** 75 for "not your turn", 2 for misuse. A wrapped command can
  return either itself, so the printed message says which case it is.
- **Commands start as a user would expect.** No shell reads the arguments,
  and on Windows a command installed as a `.cmd` file, such as `npm`, still
  runs.
- **Load** comes from the system: `GetSystemTimes` on Windows, `/proc/stat` on
  Linux, and the load average by processor count on macOS. A comment says
  that Windows' readings differ from Task Manager's.
- **The limits are named constants** at the top of the file. The only setting
  is the queue's folder.
- **One file that stands alone.** It imports nothing from this repo, so a
  small copy of the process-ending code in `scripts/run_checks.py` is fine.

`tools/README.md` explains the tool, its limits and its messages, and how to
see and reset the queue. It and the `tools/` entry in `AGENTS.md` state the one
exception to "configured targets only": a tool may keep its own state in a
default folder under the user's home that a setting can move. The tool's status
view stands in for the dry run.

The design has not been tried. If a settled point fails in practice, stop and
report it before replacing it.

Hook decision: none. A gate waits for evidence that sessions skip the helper.
The core already counts a script named `check_turn` as a check; add a test
that keeps this true.

## Recommended First Reads

- `tools/README.md` and `docs/adr/0005-local-software-factory.md`
- `scripts/run_checks.py` and `tests/test_run_checks.py`: ending a process
  tree, and testing a command that runs others.
- `docs/agents/project-standards.md`, Test Speed.
- `stack/enforcement-contract.md`, Checks: what counts as a check.
- `tools/sync_installed_copies.py`: the style of an existing tool.

## Acceptance Criteria

- [ ] Two runs started together do not overlap.
- [ ] Three waiters run in order of arrival.
- [ ] A failing command's exit code comes through, and the next waiter runs.
- [ ] Cancelling ends the command and its child processes before the next
      waiter runs.
- [ ] After the helper is killed, the next waiter runs with nothing to clean
      up by hand.
- [ ] A waiter that left blocks nobody, returns to its place within the time
      limit, and loses it after.
- [ ] With a busy reading passed in, the command does not start.
- [ ] The messages for "not your turn" and "tell the user" say who holds the
      turn, since when, the caller's place, and what to do next.
- [ ] A nested call runs at once.
- [ ] An unreadable queue gives a warning, and the command still runs under
      the lock and the load check.
- [ ] Two callers with the same folder and command run one at a time.
- [ ] The queue's files hold no command text, and the status view changes
      nothing.
- [ ] The core counts a test run wrapped in the helper as a check.
- [ ] The tests use their own queue folder, wait for conditions, finish in
      seconds, and pass on Windows and Linux.
- [ ] `tools/README.md` and `AGENTS.md` describe the tool and the exception.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- A new test module for the tool, with short limits passed in and light
  stand-in commands, run on Windows and on Linux.
- One real use: a test module of this repo run through the helper, with a
  second call waiting behind it.
- The repo checks in `AGENTS.md`.

## Blocked By

- None

## Scope Exclusions

- Having `scripts/run_checks.py`, a hook, a skill or an install step call the
  helper.
- Ending a command whose helper was killed outright; the README states this
  limit.
- The shared policy and the validation rules in `AGENTS.md` (Ticket 187).
- Any user's own instruction files.
