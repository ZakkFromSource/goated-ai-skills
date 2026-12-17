# Shipping

Read this when the `autonomous` approval mode is active and a set of green
branches or pull requests should be verified before they land. The agent
owns the verdicts; landing them is a merge, which stays with a person.

## Contents

- [Independent Verdicts](#independent-verdicts)
- [The Verified Run](#the-verified-run)
- [Keeping Verdicts Current](#keeping-verdicts-current)
- [Limits](#limits)
- [Report](#report)

## Independent Verdicts

- Give each branch its own verifier: an agent or person that did not write
  the change. An author checks what it meant to build, so its own check is
  context, not a verdict. Without a second agent, verify sequentially with a
  fresh read of the diff and label the verdict as the author's.
- The verifier runs the change the way a user would, comparing the branch
  with its base, using this skill's evidence rules. Green checks and an
  approving bot review are evidence, not a verdict, since neither runs the
  change as a user would.
- Each verdict is `pass`, `pass with notes`, or `fail`, and names the commit
  it covers and who produced it.

## The Verified Run

For stacked branches, where each builds on the one below:

1. Start at the lowest branch that has not landed and walk up.
2. Stop at the first branch without `pass` or `pass with notes`. The
   branches below it are the verified run, and the top one is its ceiling.
3. A verified branch above an unverified one waits: it cannot land without
   the code below it. A branch that neither holds nor needs that code may
   be verified alone on top of the base, with a fresh verdict.

Unstacked branches are each their own run.

## Keeping Verdicts Current

A verdict covers a patch at a commit. Before relying on an older one:

- Compare the patch at the verdict's commit with the branch's current head,
  for example with `git patch-id`. A rebase can move a branch to a new
  commit without failing any check.
- When only tests, docs, or lint settings differ, the verdict stands if what
  it ran builds the same at both commits apart from noise, and the noise is
  named with its files. Anything else that drifted gets a fresh verdict.

## Limits

- Never merge, enable auto-merge, or queue a branch for merge, and never
  move a branch's base. Shipping ends at a verified run handed to a person.
- Never force-push to a shared branch or push to a protected branch to make
  a verdict fit.
- Extending the run past its ceiling needs new verdicts, starting again at
  the top of this reference.

## Report

Report the verified run and its ceiling, each branch's verdict with the
commit it covers and who produced it, any verdict kept across a rebase and
why, and the landing order a person should use, bottom first.
