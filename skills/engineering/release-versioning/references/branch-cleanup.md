# Branch Cleanup

Read after a merge is verified, before offering to delete branches or
worktrees.

## When To Offer

Offer cleanup only after the merge is verified: the merge commit is on the
target branch, its checks passed there, and any required review is done. An
unverified or pending merge gets no offer.

## The Offer Lists What Goes

Ask once, listing exactly what would be removed:

```text
Merged into main and checked. Clean up?
- delete local branch feature/export-limit (merged)
- delete remote branch origin/feature/export-limit (merged)
- remove worktree ../wt/export-limit (clean, no untracked files)
Kept: archive/2025-export (archive branch), feature/import-retry (not merged)
```

Name each branch and worktree, say why each one qualifies, and list what is
kept and why. Deleting a remote branch is an external change: it needs the
yes for that remote branch, not only for local ones.

## Safe Deletes Only

- Delete a local branch with `git branch -d`, which refuses a branch that is
  not merged. Never reach for `-D` to get past that refusal.
- Remove a worktree with `git worktree remove <path>`, which refuses one with
  changes; then `git worktree prune`.
- Delete a remote branch with `git push <remote> --delete <branch>` only
  after the user's yes for that branch.

## What Stays

- An unmerged branch is never deleted, moved, or rebased without its own
  decision from the user, branch by branch.
- Branches the project keeps on purpose, such as an `archive/` prefix,
  release branches, or the default branch, are listed as kept.
- A worktree with uncommitted or untracked files stays; report what it holds.

## For A Backlog Of Merged Branches

When many old branches are merged, list them with
`git branch --merged <default>` and `git branch -r --merged <default>`,
filter out the kept ones, and offer the list in one ask. Report what was
deleted and what was kept.
