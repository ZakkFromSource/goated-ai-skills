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

## Acceptance Criteria

- [ ] Every form in the table meets the push gate, and the same form with a
      commit meets the commit hold, through the core and the Claude Code
      adapter.
- [ ] A form that can't be read safely is left out only with its reason, here
      and in the contract's known gaps.
- [ ] Every "data must stay data" example reads as it does today.
- [ ] No push, commit or write that the core sees today is lost, shown by
      comparing old and new readings of generated commands and of real ones.
      Every real command that reads differently is explained.
- [ ] Reading time stays linear in the length of the command, with nested and
      unclosed forms included, and nothing raises.
- [ ] The contract's Shell Reading and known gaps match the new reading, with
      scenarios for a hold, each way it clears, and a near miss.
- [ ] When the reading of a shell command raises, one that looks like a commit
      or push is held, the hold says the core failed, and a typed override
      clears it. Any other call goes through with the warning. Tests make the
      core raise to show each.
- [ ] A new ADR, indexed in `docs/adr/README.md`, and the contract's Failing
      Open state that rule, with scenarios where the format can express a
      crash.
- [ ] The enforcement decision is recorded here, and `code-security-review`
      ran on the change.
- [ ] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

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
