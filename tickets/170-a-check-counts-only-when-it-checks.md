# Ticket 170: A Command Counts As A Check Only When It Checks Something

## Parent Spec

None. Follow-ups from Wave 27's reviews (2026-12-21), accepted by the
maintainer on 2026-12-22.

## Type

AFK. It changes the shared core, the enforcement contract and its
conformance scenarios.

## What To Build

The closeout's Proof item clears when a check runs after the last code
change. The core reads some commands as checks although they test nothing,
or may never have run. Seen on `main` at `5d3b3eb`:

| Command | Read as a check today | Should be |
| --- | --- | --- |
| `true \|\| pytest`, `make x \|\| pytest` | yes | no: a passing left side skips the tests |
| `if false; then pytest; fi` | yes | no: the branch may not run |
| `exit 0; pytest` | yes | no: nothing after `exit` runs |
| `command -v pytest` | yes | no: it only finds the program |
| `pytest --version`, `pytest --help`, `pytest --collect-only` | yes | no: no test runs |
| `npm ci`, `pnpm ci` | yes | no: they install packages |
| `ruff format .` | yes | no: it rewrites files (`ruff format --check .` stays a check) |
| `npm exec jest`, `pnpm exec jest`, `yarn exec jest`, `pnpm dlx jest`, `yarn dlx jest`, `bun x jest` | no | yes, as `npx jest` is |

Fix both directions in the core's one reading of what a check is, so Proof,
Unfinished, Red and `repeated-failure` keep agreeing. The same reading
applies to a check the project lists (Ticket 167): `true || <listed>` is no
check either.

These must keep counting: `pytest || true`, `pytest 2>&1 | tee log.txt`,
`cd app && pytest`, `CI=1 pytest`, `npm run ci`, `make ci`, and
`bash -c 'npm test'`.

A command that is no check must also not count as a failed one. Where the
core cannot tell whether a check ran, it isn't proof.

## Recommended First Reads

- `adapters/core/goated_core/shell.py`: `_is_check`, `listed_check`, the
  check and runner tables, and `CHECK_ENDS`.
- `stack/enforcement-contract.md`: Checks, "A check the project lists", and
  the paragraph on a check in the same command as the write, which already
  refuses branches and `exit`.
- `stack/fixtures/enforcement/`, the closeout scenarios.
- `tickets/archive/167-profile-listed-checks-count.md`, its Enforcement
  Decision and Security Review.

## Enforcement Decision

Recorded 2026-12-22: **no gate, notice, or closeout item is added; the
meaning of "check" narrows and widens as the table lists.**

- `ShellCommand.is_check` stays the one reading, so Proof, Unfinished, Red
  and `repeated-failure` follow it, for built-in and listed checks alike.
- **Certain to have run:** a small reader of command lists (`_RunReader` in
  `shell.py`) refuses a check behind `||`, in a branch, function or loop,
  after an `exit`, negated, or in a background list. Two forms stay checks
  because their bodies always run: a plain group, and a `for` loop over words
  the command shows.
- **Tests something:** tables name the options and subcommands that test
  nothing. They go a little past the ticket's rows, to the same options of
  the other built-in tools (`make -n`, `tsc --init`). They were written from
  general knowledge of those tools, not checked against each one's docs.
- A PowerShell call's check is now read as PowerShell; before, it was read as
  a posix command.
- **Behaviour that changes in practice:** checks run in parallel as
  `( check ) & ... wait` no longer count. The contract already said a check
  sent to the background doesn't.
- **Known limit kept:** `cd app && pytest || true` counts, though a failed
  `cd` would be hidden. The contract lists it with the others.

## Security Review

`code-security-review`, 2026-12-22, on this ticket's change against
`7d9566a`. A static review gate, not a full audit. No scanner ran: the change
touches no dependency and holds no secret; the diff was read instead.

- **Trust path:** a session's own shell command (entry point) is read as a
  check or not, which decides what clears the closeout's Proof item (the
  guard).
- **Result:** no high-evidence finding. The change reads text and runs
  nothing. It widens the guard only for package managers' exec forms, judged
  as `npx` is.
- **Tested beyond the unit tests:** about 4,200 random commands run in real
  bash. None was read as a passing check without its check having run, but for
  the known `&&` limit and one function-body newline case, now fixed with a
  test. About 247,000 random token strings in both shells raised no error in
  the new code.
- **Residual risk:** the limits the contract lists. The adapter guards against
  skipped steps, not an agent working to defeat it.
- **Found on the way:** `analyze` raised `IndexError` on a bare redirect
  (`>x; ls`), as it did before this change. The next section fixes it.

## Bare Redirect Fix

Found by this ticket's random test. The maintainer approved fixing it here on
2026-12-22, so it has no ticket of its own.

- **Fault:** a redirect with no command word (`> out.txt`) raised inside the
  core, which then allowed the whole command without judging it. So
  `> out.txt; git push --force origin main` met no gate, nor did a commit or
  an `rm -rf` after it.
- **Fix:** it is read as a write to each file it names, by the rules a named
  command's redirect follows (`_works_on_files_only` in `shell.py`). In about
  480,000 generated commands, read as both shells, nothing else raised.
- **A second fault with the same effect:** a redirect or here-string still
  waiting for its word took the first word of the next command. So the core
  missed the push in `echo a > $(git push)`, `cat <<< $(git push)`, and
  PowerShell's `>; git push`, all forms the shell runs. It is now settled
  where its command ends (`_segments`).
- **Enforcement decision:** no gate, notice or closeout item is added, and
  failing open on an internal error stays as it was. The contract says how a
  bare redirect is read, and a scenario holds a commit behind one.
- **Security review:** `code-security-review`, 2026-12-22, on this fix
  against `7757db4`; a static review gate, not a full audit. No scanner ran:
  no dependency or secret is touched. The trust path is a session's own
  command (entry point), which the core reads to decide whether a gate holds
  it (the guard). No high-evidence finding: the fix makes the core see more
  writes and commands. A bare redirect into a scratch file alone needs no
  routing, as `: > file` already didn't. None of 7,767 real commands reads
  differently.
- **Residual risk:** any other error inside the core would still let a command
  through, with a notice saying so.
- **Found, not fixed here:** an input redirect from a quoted name with a space
  is misread, so `cat < "a b"; git push` hides the push. It did so before.

## Acceptance Criteria

- [x] Every row of the table reads as its last column says, and every
      command in the keep list still counts.
- [x] A listed check follows the same rules for `||`, branches and `exit`.
- [x] The contract states the rules, and conformance scenarios cover a
      clearing check, one that may not have run, and one that tests nothing.
- [x] The enforcement decision is recorded here: no gate or closeout item is
      added, and the meaning of "check" narrows and widens as listed.
- [x] `code-security-review` ran on the change, since it decides what clears
      a guard.
- [x] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- Core tests that fail on `5d3b3eb` for each row, and pass after.
- The conformance scenarios, through the core and the Claude Code adapter.

## Blocked By

- None

## Scope Exclusions

- A listed formatter such as `black .`, or `bash -c 'exit 0'`, which the
  contract records as a known limit.
- Judging whether a test run was thorough.
