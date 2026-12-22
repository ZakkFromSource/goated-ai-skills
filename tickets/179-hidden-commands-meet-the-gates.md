# Ticket 179: Commands A Shell Runs From Inside Text Meet The Gates

## Parent Spec

None. Found by Ticket 170's reviews and tests, and accepted as a follow-up by
the maintainer on 2026-12-22.

## Type

AFK. The maintainer settled the one open choice on 2026-12-22 (see When The
Core Crashes).

## What To Build

Once the router has loaded, a push or commit that a shell runs from inside
quotes, or from text handed to another shell, meets no gate. `git push --force
origin main` is held and `echo "$(git push --force origin main)"` is not. The
core should see every command below as it sees the plain one.

Each row was read by the core on 2026-12-22, after Ticket 170 merged. `PUSH`
stands for `git push --force origin main`, and `⏎` for a newline. The core
missed the push in all of them.

| Kind | Bash | PowerShell |
| --- | --- | --- |
| Substitution inside a word | `echo "$(PUSH)"`, `X="$(PUSH)"`, `` echo `PUSH` ``, ``echo "`PUSH`"``, `echo ${x:-$(PUSH)}`, an unquoted heredoc's body (`cat <<EOF⏎$(PUSH)⏎EOF`) | `echo "$(PUSH)"` |
| Text that hides what follows it | `echo "$(echo "it's")"; PUSH`, `echo ${x:-'a}'}; PUSH`, `echo ${x:-"a}"}; PUSH` | `<# it's #> PUSH`; `echo --% '; x⏎PUSH`; a here-string whose opening `@'` has a space after it |
| Text handed to a shell | `bash -c 'PUSH'`, `eval 'PUSH'`, `bash <<EOF⏎PUSH⏎EOF` (quoted delimiter too), `bash <<< 'PUSH'`, `echo 'PUSH' \| bash` | `iex 'PUSH'` |

`bash -c 'git commit -m x'` and `echo "$(git commit -m x)"` get past the
commit hold in the same way.

Ticket 170 already reads the commands inside a redirect's target, at any depth
and in linear time. Extend that one reading to every word where you can,
instead of adding a second.

**Data must stay data.** This is the main risk: a false hold on ordinary work
costs more than a rare miss. None of these runs a push, and none may be held
as one:

- a commit or pull request message that mentions one, above all
  `git commit -m "$(cat <<'EOF'⏎Explain git push --force⏎EOF⏎)"`;
- `echo 'git push'`, `grep "git push" file`, and escaped forms
  (`echo "\$(git push)"`, a backquote in PowerShell);
- a heredoc written to a file, unless its unquoted body runs a substitution.

Text the core can't read for certain, such as `bash -c "$CMD"`, stays a known
gap that the contract names.

## When The Core Crashes

When the core hits an internal error, it lets the call through with a warning.
That is a recorded rule (ADR 0003 point 4, ADR 0004, and the contract's
Failing Open), and it is how `> out.txt; git push --force origin main` got
past every gate until Ticket 170.

**Decided by the maintainer on 2026-12-22: hold commits and pushes.** When the
reading of a shell command crashes, and its raw text holds what looks like a
commit or push command, hold the call, say that the core failed, and let the
user's typed override clear it. Every other call, and every other failure the
contract lists, still fails open with its warning.

The check of the raw text must be simple enough not to fail in turn. It may
hold text that only mentions a push: after a crash, that is accepted.

Turned down: keeping the rule as it is, which can let a push slip out, and
holding every call after a crash, since one fault could then stop all work.

This changes accepted ADRs, so write a new ADR that supersedes those points
and leave the accepted ones as they are.

## Recommended First Reads

- `tickets/170-a-check-counts-only-when-it-checks.md`: Redirect Target Fix and
  Review Fixes.
- `adapters/core/goated_core/shell.py`: `_segments`, `_TargetCommands`,
  `_expansion_end`, and `INLINE_CODE`, whose shells are already read for
  checks.
- `stack/enforcement-contract.md`: Shell Reading, Failing Open, and the push
  gate's known gaps, which list `bash -c`.
- `tests/test_core_redirect_targets.py`.

## Enforcement Decision

Recorded 2026-12-22: **no gate, notice, or closeout item is added.**

- `hard-limit` and `commit` hold in one new case each: a command the core
  failed to read that looks like a push or a commit (ADR 0009).
- Every gate that judges a shell command now sees the commands inside text,
  since they share one reading (`shell.analyze`). A hidden write meets
  `router-first`, `route-line` and the closeout as the plain one does.
- What counts as a check is unchanged: a hidden check proves nothing, but for
  the `bash -c` family Ticket 170 settled.
- The usage log now counts a skill's script run inside a quoted substitution
  (`X="$(python …/scripts/x.py)"`), as it did an unquoted one.

## Results

- **One reading.** A segment now holds the commands inside its text, read by
  the same reader that reads the command itself. Ticket 170's
  `_TargetCommands` is gone; a redirect's target is one of the places text
  can stand.
- **The table.** All its forms meet their gate, through the core and the
  adapter. On the core at `8c17b19` the same tests fail.
- **Left out, with reasons.** Text known only when it runs (`bash -c "$CMD"`),
  text changed on its way or printed by a group, and text handed on by a
  program the core doesn't read (`ssh`, `cmd /c "…"`). The contract's Commands
  Inside Text lists each. None is a form in the table.
- **Real commands.** 116,636 commands from local history, read by the old and
  the new core. No push, commit, commit message or plain read changed. 161
  read differently:

  | Commands | Why |
  | --- | --- |
  | 116 | A file print or `git diff` inside `"$( )"` is now seen |
  | 9 | A redirect to `/dev/null`, or `curl -o /dev/null`, in one is now seen |
  | 19 | A write is now seen, nearly all of them in text handed to a shell (`bash -c`, `xargs … sh -c`, `powershell -c`) |
  | 12 | The same file, printed or written, named more exactly (`"$(cygpath -u "$TEMP")/x"`) |
  | 5 | One each or two: a `[ -f x.test.ts ]` misread as a check no longer is; a hold's note names another part; a line count is now unknown |

- **Generated commands.** 60,000 odd ones, in both shells: 857 read
  differently and none raised. Each push the new reading drops stands in text
  its shell doesn't run, such as a `<# #>` comment, a here-string, or an
  unclosed quote or backquote. Six valid Bash forms name the same push or target
  with other words, all in mangled backquotes.
- **Against the shells.** PowerShell's own parser, on 4,309 valid generated
  commands: the old reading missed 3 pushes, the new one none. Bash with a
  stub `git`, bounded, on 988 commands: one miss, in arithmetic Bash itself
  rejects (`$((echo '$(git push)' … ))`), and three false finds, in text that
  may be arithmetic or a group.
- **Reading time.** Linear on 5,000-deep and unclosed forms; the slowest real
  command took 0.1 s while other checks ran.

**To know when it is in use:**

- A command the core can't read stays in the turns it reads, so later commits
  and pushes meet the hold too, until a compaction. An override typed for
  such a turn clears it for that turn (see Review Fixes).
- The Claude Code adapter's warning for other calls names `CommandUnread`,
  followed by the fault itself.

**Checks,** 2026-12-22, on Windows: `validate_skills.py`,
`compare_v1_v2_context.py`, and the core, contract, scenario, conformance,
adapter, usage-log and skill-usage mod test modules on Python 3.14; the core,
contract, scenario, conformance and main adapter modules on 3.11 too. The full
suite is deferred to the merge. Linux was not run. No hold text the
skill-usage mod keeps a copy of changed, so its copy was not regenerated.

## Security Review

`code-security-review`, 2026-12-22, on this ticket's change against
`8c17b19`. A static review gate, not a full audit. No scanner ran: the change
touches no dependency and holds no secret; the diff was read instead.

- **Trust path:** a session's own shell command (entry point) is read, and
  the reading decides whether the push and commit gates hold it (the guard).
- **Result:** no high-evidence finding. The change reads text and runs
  nothing. It widens the guard and narrows one way past it, a core failure.
  Only a person's typed words clear the new hold; nothing the agent writes
  does, and no override applies to a subagent.
- **Residual risk:** the known gaps above, and a failure on a command whose
  text hides the words themselves (`g=git; $g push`). The gates guard against
  skipped steps, not an agent working to defeat them.

## Review Fixes

An independent review of `7084059`, on 2026-12-22, found one important fault
and three small ones. All four are fixed, item 2 by a slightly wider rule than
the one proposed. The review also ran 15 test modules on Linux, on Python 3.11
and 3.14, and they passed.

1. **An override typed in a later turn didn't clear the hold (important).**
   `record_prompt` took in the earlier turns before it recorded the prompt's
   overrides, so a command it couldn't read lost them. It now records them
   either way. When the reading fails, it goes back to the state as saved, so
   no open hold is settled and no fact is taken in, and a warning says so. The
   tests keep the fault on one command's text across turns. They cover a push,
   a force-push and a commit, requests that don't match, and an override that
   must end with its turn. The clearing cases failed before the fix.
2. **A heredoc in a plain `( … )` could end too early.** Its body now ends
   only at the delimiter alone on its line, as in Bash. The proposed rule was
   to allow the early end (`EOF)`) only when the innermost group is a `$(`.
   Bash 5.3 also ends it early in a plain group inside a `$( )`, and in a
   `<( )`. That rule would have hidden a push the core sees, as in
   `diff <(cat <<E⏎x⏎E) b; git push`, so the early end holds anywhere inside
   either. Backquotes don't end it early in Bash, but the core can't tell
   their text from a `$( )`'s, so a plain group in backquotes keeps the fault.
3. **The crash hold's text misdirected.** A subagent is now told to hand the
   command back to the main agent. The text no longer says that the command
   that failed was in this turn.
4. **The known gaps read as complete.** The contract now names the review's
   seven forms and says that the forms are examples of each kind. The reading
   was not widened for them.

**Compared again** with `7084059`: all 116,636 real commands read the same. Of
the 60,000 generated ones, 3 differ, each an invalid command with a heredoc in
a group.

**Checks after the fixes,** on Windows: the validator,
`compare_v1_v2_context.py`, and 48 affected test modules on Python 3.11 and
3.14. The skill-usage mod's copy of the hold texts still matches. The fixes
themselves were not run on Linux, and the full suite stays deferred to the
merge.

**Left for a later ticket:** `$r = git push` in PowerShell reads as no push, as
it did before this ticket.

## Acceptance Criteria

- [x] Every form in the table meets the push gate, and the same form with a
      commit meets the commit hold, through the core and the Claude Code
      adapter.
- [x] A form that can't be read safely is left out only with its reason, here
      and in the contract's known gaps.
- [x] Every "data must stay data" example reads as it does today.
- [x] No push, commit or write that the core sees today is lost, shown by
      comparing old and new readings of generated commands and of real ones.
      Every real command that reads differently is explained.
- [x] Reading time stays linear in the length of the command, with nested and
      unclosed forms included, and nothing raises.
- [x] The contract's Shell Reading and known gaps match the new reading, with
      scenarios for a hold, each way it clears, and a near miss.
- [x] When the reading of a shell command raises, one that looks like a commit
      or push is held, the hold says the core failed, and a typed override
      clears it. Any other call goes through with the warning. Tests make the
      core raise to show each.
- [x] A new ADR, indexed in `docs/adr/README.md`, and the contract's Failing
      Open state that rule. The scenario format can't express a crash, so
      `tests/test_core_unread_commands.py` proves it.
- [x] The enforcement decision is recorded here, and `code-security-review`
      ran on the change.
- [x] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- Core tests over the table and the data examples, the first set failing
  before the change.
- The old-against-new comparison. The core judges text for this; no generated
  command runs in a real shell without a stub `git`, a bounded loop, and a
  limit that also ends child processes. Ticket 170's unbounded comparison
  overloaded the machine it ran on.

## Blocked By

- `tickets/170-a-check-counts-only-when-it-checks.md`

## Scope Exclusions

- A push or commit inside a script file, a git alias, or a variable's value.
- Stopping an agent that works to defeat the gates: they guard against skipped
  steps.
- What counts as a check, which Ticket 170 settled.
- A new gate for deletes.
