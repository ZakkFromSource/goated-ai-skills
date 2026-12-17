# Autonomous Run

Read this when the `autonomous` approval mode is active and the work should
run unattended to a finish line. It applies only in that mode; any other mode
keeps its own approval stops.

The agent owns the finish line: define done, then drive to it without
stopping to ask.

## Contents

- [Run Loop](#run-loop)
- [Waking Later](#waking-later)
- [What Still Stops The Run](#what-still-stops-the-run)
- [Related References](#related-references)
- [Report](#report)

## Run Loop

1. **State the exit condition first.** Write it as a check that passes or
   fails, such as "the named tests pass", "the reproduction no longer
   fails", or "every listed branch has a passing verdict". Record it in the
   work envelope before the first change.
2. **Make the smallest change the evidence justifies.** Check it against the
   exit condition. Keep a change that moved the run forward, committing it
   locally on the run's own branch; revert one that did not. A change that
   only "might help" is reverted, not left in.
3. **Verify each unit before starting the next.** Do not batch the checks
   at the end of the run.
4. **Own the discoveries that serve the goal.** A broken check, a related
   bug, a flaky test, or tooling drift met on the way is the run's to fix,
   when the fix is reversible and inside the agreed scope. Put a fix outside
   the change's own purpose in its own commit or branch, then return to the
   exit condition. A fix that widens scope or reach is a checkpoint, not a
   side task.
5. **Keep a short trail.** After each iteration, note what changed and
   whether the exit condition moved, in the envelope or the handoff file.
6. **Stop only when the exit condition passes.** A plateau is not a stop:
   change the approach. A real dead end is reported, not spun on. Never
   loosen the exit condition to declare success.

## Waking Later

Some work waits on an outside event, such as a check run, a review, or a
branch advancing. Wake on a schedule only where the harness offers a
scheduler, a watcher, or a background task that can resume the session:

- With an event to watch, prefer a watcher that wakes the session on the
  event, with a long timed check as a fallback.
- With no event, use a timed check spaced to when the result is worth
  reading again, not a tight polling loop.
- With no way to wake later, finish everything that does not wait, then
  pause safely and name the event the next session waits on.

## What Still Stops The Run

The `autonomous` mode removes approval stops for reversible project writes,
local commits on unprotected branches, pushes of the run's own unprotected
branches after the push guard, and pull requests. It removes nothing else.
Stop and ask, or report and pause, for:

- a hard limit: a merge, a force-push to a shared branch, a push to or
  rewrite of a protected branch, a deploy, credentials, a destructive
  operation, or a message to people outside the run, such as a reply on a
  review thread. No project grant covers one; draft the message in the
  report and post it only with the user's yes;
- an external action with no project grant, such as a tracker change;
- a product or preference decision that no experiment can settle;
- a material change of scope or action reach;
- a dead end the evidence cannot get past.

Harness and platform approval rules still apply.

## Related References

When the `autonomous` mode is active, these references own the jobs a long
run meets. Each lives with its skill:

| Job | Skill | Reference |
| --- | --- | --- |
| Stop at a safe boundary and leave a resume note | `handoff` | Pause Safely |
| Drive a pull request to merge-ready without merging it | `receiving-code-review` | Babysit |
| Verify a green set of branches independently before they land | `verification-before-completion` | Shipping |

## Report

End the run with the exit condition, the iterations run, what was kept and
what was reverted, the exit condition's final state, and any stop the run
hit, with the decision or approval it needs.
