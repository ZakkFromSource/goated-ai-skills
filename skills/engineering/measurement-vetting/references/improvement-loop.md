# Improvement Loop

Read this before the first change of a loop that improves one metric over
repeated attempts. A one-off fix or a single before-and-after comparison does
not need it; vet that number with the main workflow.

The loop's rule: one change, one measurement, keep or revert. Never stack
untested changes, and never keep a change on the strength of reading the code.

## 1. Fix The Target

- Name the workload that shows the problem: the data size, history, state, and
  concurrency that move the result. Pick a case that reproduces the user's
  complaint. If no case reproduces it, fix the reproduction before looping.
- Fix one metric, the direction that counts as better, and a stop rule that
  pairs a target with a minimum number of attempts, such as "at least 50%
  better than baseline and at least 10 attempts", so one lucky early win
  cannot end the loop. Use the user's numbers when given; otherwise agree
  them before starting.
- Name the regression gate: the tests that must stay green.

## 2. Build, Vet, And Freeze The Harness

- Run contrasting realistic workloads and confirm the target case shows the
  problem while easier cases separate as expected. A harness that cannot tell
  them apart needs a different workload or metric.
- Vet the harness with the main workflow's seven questions before freezing
  it. Make it print its error count and a count of the work done, so every
  later measurement checks questions 4 and 7 for free.
- Freeze it: one repeatable command that prints the metric as the median of
  several runs, never a single run. Changing the harness after this point
  starts a new baseline.
- Record the baseline metric and a green run of the regression gate before
  any change.

## 3. Keep An Attempt Log

Keep one row per attempt, kept or reverted: id, hypothesis, change, before,
after, delta, gate result, verdict, and a note. Read it before each attempt,
so an idea already reverted is not tried again. Reverted work leaves no trace
in version control, which is why the log must hold it. Keep the log out of
the tracked tree unless the user asks otherwise, for example under an ignored
local folder; a long or unattended loop can use `handoff` for continuity.

## 4. Loop, One Hypothesis Per Attempt

- Ground each hypothesis in a named mechanism from the workload trace, such as
  "move X off the startup path because it blocks the first response", not
  "try caching something".
- Make one change. Measure with the frozen harness and run the regression
  gate.
- Decide strictly:

  | Result against baseline | Action |
  | --- | --- |
  | Better past the noise, gate green | Keep. Commit it alone, with before and after in the message. |
  | Inside the noise | Revert. A neutral result is a revert, not a keep. |
  | Worse | Revert. |
  | Better, but a test turned red | Revert. It is a regression that looks like a win. |
  | Better by dropping work the product needs | Revert. Skipping a validation, caching what must be fresh, or not awaiting needed work is a regression. |

- Revert in full; a tweak that "might help" is not kept. Log the row either
  way, then start the next attempt only after this one's check is done.
- Correctness and simplicity outrank the number. Keep a simplification that
  holds the metric.

## 5. Push Past The First Plateau, Then Stop

- After several reverts in a row, change category: combine near misses,
  reread the source, or try a bolder idea before calling the hill climbed.
- Stop when the stop rule is met, or when the ideas left are marginal and not
  worth their cost. Never relax the stop rule to meet it, and do not stop
  while cheap untried ideas remain. If stuck, say so instead of spinning.

## Report

The metric and target; baseline to final with the percent change; attempts
run, kept, and reverted; each kept change on one line; where the attempt log
lives; and the next idea worth trying.

## Source

Adapted from Pstack's hillclimb playbook (`cursor/plugins`, MIT, commit
`4d5593e`) and agent-skills' `performance-optimization` skill, Step 4 (MIT,
commit `e997ac5`), restated in GOATED's words.
