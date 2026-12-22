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
- **Found, not fixed in that commit:** an input redirect from a quoted name
  with a space is misread. [Redirect Target Fix](#redirect-target-fix) fixes
  it.

## Redirect Target Fix

The maintainer approved this on 2026-12-22 as well, as a commit of its own.

- **Fault:** `cat < 'a b'; git push --force origin main` met no gate. An input
  redirect's file was skipped by hand, without reading quotes, so its second
  quote opened a string that took in the rest of the command.
- **The class:** 3,344 generated commands put a push after or behind a
  redirect, here-string or heredoc, and ran in real Bash and Windows
  PowerShell with `git` replaced by a stub. The core missed 594 of the 2,490
  pushes Bash ran, and 154 of the 616 PowerShell ran. Besides input files, it
  misread `$'a\'b'`, a target with a `$( )` or braces in it, a heredoc's
  quoted or unusual delimiter (`<<\EOF`, `<<'A B'`), and, since both shells
  shared one set of quote rules, any PowerShell path ending in a backslash
  (`> C:\out\; git push`).
- **Fix:** one reading of a quoted or escaped piece, per shell
  (`_quoted_piece` in `shell.py`), and one state in `_segments` for what the
  next word is: a file written or read, a here-string, or a delimiter. An
  expansion inside a target is followed to its own end (`_expansion_end`).
  The quote rules apply to every word, so `echo a\; git push` in PowerShell
  is now read rightly too.
- **Proof:** the core now misses none of the 2,912 pushes Bash ran of 3,120
  commands, nor of PowerShell's 616. `tests/test_core_redirect_targets.py`
  puts a push, a commit and a delete after each form, and failed on
  `2281e09`. A scenario step holds a commit behind each shell's form. Of
  7,767 real commands, 3 read differently: PowerShell paths that had lost a
  backslash now keep it.
- **Kept:** a PowerShell here-string in a Bash command, as commit messages
  often have, is still read as one, but only where Bash's own quotes end at
  the same place.
- **Enforcement decision:** no gate, notice or closeout item is added. The
  contract says a target is one whole word, and the scenario covers it.
- **Security review:** `code-security-review`, 2026-12-22, on this fix against
  `2281e09`; a static review gate, not a full audit. No scanner ran: no
  dependency or secret is touched. The trust path is the one above. No
  high-evidence finding was reported, which was wrong: the later review
  found that this fix, against `7d9566a`, stopped seeing a push, commit or
  write that a quoted or `${ }` target runs (`cat < "$(git push)"`).
  [Review Fixes](#review-fixes) puts that right. A push in a heredoc fed to a
  shell through an unusual delimiter (`bash <<\EOF`) is also no longer seen.
  It is data, as it already was for `bash <<EOF`, and was seen before only by
  misreading. The maintainer accepts that one.
- **Residual risk:** many unclosed expansions in one command were read in
  quadratic time. [Review Fixes](#review-fixes) bounds it.
- **Found, not fixed here:** these run a push the core doesn't see, and did
  before. Inside a redirect's target the Bash expansions among them are now
  seen ([Review Fixes](#review-fixes)); elsewhere they are not:
  - Bash: `echo "$(git push)"`, a push in backticks,
    `echo "$(echo "it's")"; git push`, `echo ${x:-'a}'}; git push`, and
    `bash <<EOF` with the push in its body.
  - PowerShell: `echo "$(git push)"`, `<# it's #> git push`,
    `echo --% '; x` with the push on the next line, and a here-string whose
    opening `@'` has spaces after it.

## Review Fixes

The review of the three commits asked for five fixes, all approved by the
maintainer on 2026-12-22. Each was a regression against `7d9566a`, and each
reproduced.

1. **Commands inside a redirect's target.** `cat < "$(git push)"` and
   `cat < ${x:-$(git push)}` were read as plain text. The commands a target
   runs are now read as commands of their own (`target_commands`,
   `_segments`), with those inside them, so
   `> "$(echo "$(git push)")"` and backticks in a target are seen too. Their
   `cd` moves nothing else, and a `git diff` in one is no change read.
2. **Checks that certainly ran.** Each stop now has a scope (`STOPS`,
   `STOP_ENDS`), a condition is read as part of the list around it, and
   PowerShell's blocks are told apart by the word before them (`_block`).
   A check after `&&` in an `if` or `while` condition does not count, since
   the condition hides a failed left side.
   All the review's examples count, the `try` body and the literal `foreach`
   included.
3. **Each shell's own quote rules.** `analyze`, `_segments`, `listed_check`
   and `scripts_run` now need the shell, so no caller can forget it. A listed
   check is held as each shell reads it.
4. **Real runs taken for "tests nothing".** Each command in a chain of
   runners is judged by its own options (`_layers`), up to `--`, and a value
   option before a subcommand is skipped.
5. **The crash.** `_layers` is a loop that stops at ten commands, so
   `python -m ` or `npx ` repeated thousands of times raises nothing. The
   `npx` case raised at `7d9566a` too.

A second review, the same day, found the five hold and asked for two more
PowerShell fixes, both in how fix 2 reads what certainly ran:

6. **A `foreach` over a command's output.** `foreach ($f in Get-ChildItem
   tests) { pytest $f }` counted, though PowerShell skips the block and
   succeeds when the command finds nothing. The loop now counts only over
   quoted strings, numbers and ranges (`_goes_over_values`), bare or in
   `@( )`. An empty `@()`, a dot-sourced script and an operator after the
   values (`'a','b'-match'z'`) counted too and no longer do.
7. **A block whose `{` is on its own line.** Its keyword was forgotten, so a
   `catch` there didn't refuse the `try`'s later commands, and a `try`,
   `finally` or `do` was refused. The keyword now waits for its block, as a
   statement's `( )` already did (`heading`).

- **Enforcement decision:** no gate, notice or closeout item is added. What
  counts as a check changed, so the contract's list is corrected, and
  scenarios hold a commit inside a target and clear Proof with a check after
  a loop's `break` and in an `if`'s condition.
- **Security review:** `code-security-review`, 2026-12-22, on this fix against
  `b5e36fe` and `7d9566a`; a static review gate, not a full audit. No scanner
  ran: no dependency or secret is touched. The trust path is a session's own
  command (entry point), which the core reads to decide whether a gate holds
  it (the guard).
  - The first version of fix 1 still missed `> "$(echo "$(git push)")"`,
    which `7d9566a` held, and took 30 seconds on 4,000 nested targets, where
    a hook that times out lets the call through. Both are fixed, with tests.
    Nested or unclosed targets are now read in linear time.
  - No high-evidence finding remains.
- **Old against new:** 120,800 generated commands, half per shell, read by
  `7d9566a` and by this fix for pushes, commits, deletes and other writes.
  Every Bash command that lost one was run in real Bash with only stub
  programs on its path, and none ran the lost action: it was quoted or
  escaped text. Windows PowerShell's own parser found none in the commands
  that lost one there and parse. Of 7,767 real commands, none lost an action.
  26 are no longer checks: a function, a background job, or a loop over words
  the command doesn't show, as the contract lists.
- **"Certain to have run" against real shells:** 2,200 generated Bash
  commands and 250 PowerShell ones read as checks ran with a stub `pytest`.
  13 of the Bash ones passed without it. Ten are the contract's `&&` limit.
  Three showed two new faults, both fixed with tests: an `&&` in an `if`'s
  condition hides that its left side failed, and a check in a target that
  opens like arithmetic (`"$((pytest); ls)"`) proves nothing.
- **Fixes 6 and 7:** checked as text only, with no generated command run in a
  shell. Of the 7,767 real commands, none reads differently from before them.
  They change only which PowerShell checks count, not what is held as a push,
  commit or write.
- **Residual risk:** the contract's limits, and the forms listed under
  [Redirect Target Fix](#redirect-target-fix) outside a redirect's target.
  An `if` counts its condition's check whatever its branches do with a
  failure. A `for ((…))` loop's body is not counted, nor is a `foreach`
  over values that go on over several lines, in `( )`, or in `$( )`. A
  `catch` whose list of types goes on over several lines is not seen, so a
  check in its `try` counts.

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
