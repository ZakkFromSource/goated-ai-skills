# Recovery

Read before undoing a commit, fixing a bad release, rewriting history, or
recovering lost work.

## First, Was It Pushed?

Check whether the work reached a shared remote: `git branch -r --contains
<commit>`, or compare with `git log <remote>/<branch>`. The answer decides
the tool.

## Pushed Work: Revert

Undo pushed work with a new commit that reverses it, so everyone who already
has the history keeps it:

- One commit: `git revert <commit>`.
- A merge commit: `git revert -m 1 <merge>`, where `-m 1` keeps the branch
  the merge landed on and undoes what the merge brought in. Reverting a
  merge means a later re-merge of the same branch brings nothing back until
  the revert itself is reverted; say so in the commit message.
- A range: revert newest first, or `git revert --no-commit <a>^..<b>` and
  commit once.

Add a changelog line when the reverted change had one: remove its
`Unreleased` line, or, once it was released, add a `Fixed` or `Removed` line.

A bad release is fixed by the next patch release, never by moving or
deleting its pushed tag.

## Unpushed Work: Amend Or Reset

Work that never left this machine can be rewritten:

- `git commit --amend` to fix the last commit.
- `git reset --soft <commit>` to redo commits while keeping their changes
  staged; `git reset --mixed` keeps them unstaged.
- `git reset --hard` discards work: name exactly what is lost and ask first.

## Ask Before Rewriting

Ask before any history rewrite, even of unpushed work the user did not ask
you to change: amend, reset, rebase, or filter. Show what will change and
what will be lost.

Never force-push the default branch. Force-pushing any shared branch needs
the user's explicit yes for that push, after saying who else may have pulled
it; prefer `--force-with-lease` so a push that would drop someone else's
commits fails instead.

## Lost Work: Reflog

Commits dropped by a reset, rebase, or deleted branch stay reachable for a
while. `git reflog` lists where `HEAD` and each branch pointed; recover with
`git branch rescue/<name> <reflog-entry>` and inspect before merging it back.

## Finding A Breaking Commit: Bisect

When a release broke something and the cause is unclear, let Git search:

1. `git bisect start <bad> <good>`, with the broken commit and the last known
   good tag.
2. Run the failing check at each step and mark it `git bisect good` or
   `git bisect bad`, or automate with `git bisect run <check command>`.
3. `git bisect reset` when done, then revert or fix the commit it names.
