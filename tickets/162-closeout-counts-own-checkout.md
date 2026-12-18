# Ticket 162: The Closeout Counts Only The Session's Own Checkout

## Origin

The Wave 25 retrospective (2026-12-18), proposal 2, accepted by the
maintainer to land before Wave 26. No parent spec.

## Type

AFK.

## Goal

The closeout hold's code-changed triggers, its Verification item's "a
subagent changed code" and the Proof, Docs and Design items' "code changed",
fire only for changes in the session's own checkout. They stay as before for
a change the session or a subagent makes there. Every closeout item reads
the same changes, so the Security and Changelog items narrow too, and so
does the closeout judged at a commit, where the `commit` gate calls
`check_closeout`.

## What Was Observed

One orchestrator session met two holds it answered with skip lines:

- After it only started background reviewer subagents, the turn's end asked
  for `verification-before-completion` "since a subagent changed code". The
  reviewers had merged branches in their own scratch worktrees under the
  session's temp folder, outside the repository.
- On a later turn, Docs asked for `doc-sync` "since code changed". The
  turn's only write was a probe of a script in the same scratch folder.

Replaying those transcripts against the core showed the cause. The paths
were not inside the project; the core never placed them. Each write was a
relative path after a folder change the shell reading cannot follow, so
it counted as inside, as the contract's Folder Changes rule says:

- `cd "<scratch>/review" && git merge --no-ff …; git checkout -- <file>`: a
  separator other than `&&` after a followed `cd` makes the folder unknown,
  since the `cd` may have failed.
- `S="<scratch>"; cd "$S" && … > check.py`: a `cd` to a variable is never
  followed.

The brief also named changes in other sessions' worktrees, which sit under
the orchestrator's folder (`.claude/worktrees/<name>/`). The core counted a
write there as inside, since the worktree is under the project folder.

## Decision

The rule lives once in the shared core and changes only the closeout and
its early note. Every other gate reads changes as before.

1. **Own checkout.** A change counts when it is inside the project and, under
   some project folder it lies under, either that folder is in no checkout
   (a workspace folder holding several clones, each the session's own
   work), or no folder between the two is another checkout: a folder
   holding a `.git` folder (a clone) or a `.git` file whose `gitdir:` names
   a folder directly inside a `worktrees` folder (a linked worktree). A
   submodule's `.git` file names one under `modules/`, even inside a
   worktree's git folder, so its files still count; so does a `.git` file
   that cannot be read or names no git folder.
2. **Assumed folder.** The shell reading records, for each relative target
   written from a folder it left unknown, the folder the command would have
   been in had every folder change succeeded (`ShellCommand.assumed_folders`).
   It follows only a `cd` certain to run (the command's first command, or
   one after `;` or a newline) whatever separator follows it, not behind a
   wrapper such as `sudo` or `env`, and a `cd "$W"` to a plain value the
   command assigned earlier in an assignment as certain to run. It loses the
   folder at a `cd` after `&&` or `||` (in `git fetch && cd /scratch; …` a
   failed fetch skips the `cd`, though the folder exists), at one that runs
   apart or in a branch or loop, at `pushd` or `popd`, and at a folder it
   cannot name; it drops a variable at an append (`W+=…`), and all of them
   after anything in a branch, loop or group or a command that may set
   variables otherwise. The closeout places the target there only when that folder
   exists on disk, so the `cd` ran. A missing folder keeps the target
   inside, since the `cd` may have failed and the write landed in the
   project.
3. **Unnamed writes** (`git apply`, a script writing a path built at run
   time) still count wherever they ran, since a script can write anywhere.
4. **Fail toward asking.** With no working folder in the event, no project
   is known, every path is inside, and the closeout counts every change as
   before. No event-model field is added: the shell command and the working
   folder already carry what the rule needs.

Known cases where the closeout asks less than it should, recorded in the
contract too: a folder that exists but cannot be entered (the `cd` fails,
the write lands in the project); a folder created later in the turn, after
a `cd` into it failed; and, by design, a nested clone that is not a
submodule (a vendored repository cloned into the project) or an old-style
submodule with a `.git` folder, which both read as another checkout.

The commit, pull-request and reference-reads gates also build change
records. Narrowing them the same way may be right, but the brief kept other
gates' behavior unchanged, so `_Changes` takes an `own_checkout` option
that only the closeout and the closeout note turn on.

## Hook-System Decision

No new gate, notice, closeout item, registry reference signal or usage-log
entry. The change narrows when the existing `closeout` gate's items fire.
`stack/enforcement-contract.md` states the rule under The Closeout's Own
Checkout, with a pointer from Folder Changes and the Change definition. No
skill, trigger, router gate, route or ticket order changes, so the core's
built-in skill list and the registry are untouched.

## Acceptance Criteria

- [x] A change outside the session's own checkout, by the session or a
      subagent, raises no Verification, Proof, Docs or Design item; one
      inside raises them as before.
- [x] The rule lives in `adapters/core/goated_core/` (`actions.py`,
      `shell.py`), written over the event model, naming no harness.
- [x] `stack/enforcement-contract.md` states the rule and how it fails
      toward asking without a working folder.
- [x] Conformance scenarios in `stack/fixtures/enforcement/closeout.yaml`:
      holds for an in-checkout restore after a folder change, a restore
      after a change to a missing folder or after one that may not run
      (`&&`), an edit in a submodule, in a submodule of a linked worktree,
      below a `.git` file naming no git folder, and in a clone inside a
      workspace folder that is no checkout, and a write naming no file
      after an outside `cd`; near misses for a restore in an outside
      checkout (after `;` and after a variable `cd`), an edit in a worktree
      or a clone nested in the project, and an edit in a sibling folder
      whose name only starts with the project's.
- [x] The three repo checks pass.

## Expected Proof

- `tests/test_claude_code_adapter_review.py`: a subagent's restore in a
  scratch checkout raises no Verification item, and one after a `cd` to a
  missing folder does.
- The new scenarios, against the Claude Code adapter and the shared core.
- `tests/test_core_assumed_folders.py`: which folder changes and variable
  assignments the shell reading follows, and which it must not.
- `uv run python scripts/validate_skills.py`,
  `uv run python scripts/compare_v1_v2_context.py`, and
  `uv run python -m unittest discover -s tests`.

The two scenario test runners now create the `{outside}` folder, as
`scripts/run_conformance.py` already did, so a scenario can name a folder
that exists outside the project.

## Scope Exclusions

- Other gates' change records (`commit`, `pull-request`, `reference-reads`).
- Unnamed writes, whose files a folder does not bound.
- PowerShell variables (`$W = '…'; Set-Location $W`), which stay unknown.
- `CHANGELOG.md`: no line before `v2.0.0`.
