---
name: measurement-vetting
description: Use before reporting, trusting, or acting on a number you measured, such as a speedup, a regression, a latency, a throughput, a benchmark, or an eval result, and when improving one metric over repeated attempts.
metadata:
  goated-category: engineering
---

# Measurement Vetting

## Purpose

Vet a measured number before anyone reports it or acts on it. A number is a
claim about work: that the work ran, that every side ran as production runs
it, and that the gap is larger than noise. This skill tests the claim against
seven questions and ends with a verdict that carries its run count, spread,
and limiter.

Use it for a pull request's before and after, a regression report, a library
or configuration choice, a harness about to be frozen, and an eval result. An
optional improvement loop raises one metric over many attempts.

## Inputs

- The number, or the measurement about to be taken, and the decision it feeds.
- The measurement command or script, the data it runs on, and the machine.
- Each side's build, flags, environment, settings, versions, and data.
- Any profile, counters, error counts, or logs from the runs.
- For the loop: the metric, its better direction, the target, and the tests
  that must stay green.

## Dependencies

Hard: None.

Soft:
- diagnose when a vetted number shows a regression whose cause is unknown
- tdd when a change kept in the loop needs regression coverage
- verification-before-completion before claiming the result is proven
- handoff when a long or unattended loop needs a log another session can resume

Fallback: Without companion skills, keep the claim, the seven answers, and the
verdict in the reply. Without a profiler or counters, call the limiter unknown
and the verdict inconclusive rather than guessing the limiter from the code.

## Workflow

1. Write the claim first:
   - Write the sentence that would ship, in its words, such as "export is 30%
     faster at p50 on the 60k-row dataset". The questions test that sentence.
   - Write the decision it feeds and the result that would change it.
   - Read the measurement script. Note what it times, what it counts, and what
     it leaves out.
   - Check the machine's load and core count: for example `uptime` and
     `nproc` on Linux, or Task Manager, `Get-Counter`, and
     `[Environment]::ProcessorCount` on Windows. If other work is running and
     cannot be stopped, alternate the sides so both see the same noise, and
     say so in the report.

2. Answer the seven questions, each with evidence from a run, not a reading of
   the code:
   1. **What limits it?** Name the resource or code path that bounds the
      result: one core, I/O wait, a lock, the network, the load generator.
      Find it in a separate run you do not report, since profilers slow the
      work. Example tools: `top`, `pidstat`, `perf`, `py-spy`,
      `node --cpu-prof`, or `strace -c` on Linux; Performance Monitor,
      Windows Performance Recorder, or `dotnet-trace` on Windows. If the load
      generator saturates first, you measured the load generator. A change
      that did not move the number is explained by the limiter, so find it
      before calling the change useless.
   2. **Was every side tuned?** Run each side as production runs it: release
      builds, production flags and environment, batching, pools, caches as
      warm or cold as production sees them, the same versions and data. A
      side on defaults means you compared configurations, not
      implementations. A limiter that is a setting (a debug build, a commit
      per row, a missing index) marks that side untuned: tune it and measure
      again, or pick no winner from that run.
   3. **Does it break a physical limit?** Do the arithmetic against disk and
      network bandwidth, cores times cost per operation, and the share of
      time the changed piece took. Removing a piece that takes 10% of the run
      makes the run at most about 11% faster. A result past a limit measured
      a cache, a no-op, or a bug.
   4. **Did runs error?** Count failures and non-success responses, and check
      that outputs are correct, not just present. Rejections are fast;
      timeouts and retries are slow. If the script does not count errors,
      add the count.
   5. **Does it reproduce?** Run each side at least five times, alternating A,
      B, A, B, so warm-up, caches, and drift favour neither. Report the median
      and range. A gap inside the run-to-run spread is no measurable
      difference. When it is close, use a rank-sum test or the harness's own
      statistics.
   6. **Does it matter end to end?** Beside a micro result, measure the path a
      user waits on, at realistic sizes and concurrency, and give the micro
      result as a share of it. A helper that takes 1% of a request can make
      the request at most 1% faster.
   7. **Did the timed work happen?** Confirm the work ran inside the timed
      region: the request arrived, the rows were written, the result was
      used. Lazy code (an iterator nobody reads, a promise nobody awaits, a
      result the optimizer drops) and timeouts give numbers for work that
      never happened.

3. For an eval result, ask the same questions in eval terms: did every run do
   the task (questions 4 and 7), does the gap hold across trials, seeds, and
   models (question 5), was each configuration given its proper prompt and
   settings (question 2), and does the scenario matter to the decision
   (question 6).

4. Give the verdict:
   - One of **faster**, **slower**, **no measurable difference**, or
     **inconclusive**; for an eval, better or worse in place of faster or
     slower.
   - It is **inconclusive** when a difference is claimed but the limiter is
     unnamed, a side ran untuned, the runs do not reproduce, or questions 4
     and 7 went unchecked. Name the gap and what would close it.
   - A single run is inconclusive for any comparison. A quick ballpark the
     user asked for may rest on one run when questions 4 and 7 are checked
     and the report says it is one run; a choice between options is never a
     ballpark.
   - This step is done when the verdict, the number with its unit, the run
     count, the spread, and the limiter are written together.

5. Improvement loop, optional: to raise one metric over repeated attempts,
   read [Improvement Loop](references/improvement-loop.md) before the first
   change. Vet the harness with steps 1 to 4 before freezing it.

## Output Contract

```markdown
## Measurement Verdict

- Claim: <the sentence that would ship>
- Verdict: <faster | slower | no measurable difference | inconclusive>
- Number: <before -> after, unit, median of N runs per side, range>
- Limiter: <what bounds it, with its evidence, or unknown>
- Checks: <the seven questions, each answered or marked unchecked>
- Gap: <when inconclusive: what is missing and what would close it>
- Evidence: <commands, run log, profile, or a linked artifact>
```

In a pull request body, keep one primary number with its run count, spread,
and limiter, and link the runs and profiles instead of pasting them.

The loop adds the metric and target, baseline to final with the change, the
attempts kept and reverted, and where the attempt log lives.

## Delegation

Main owns the claim, the verdict, and every keep-or-revert decision in the
loop. Delegate only bounded work: one profiling run, one side's tuning check,
or one loop attempt in its own worktree. A delegate returns its commands, raw
numbers, error and work counts, assumptions, and status; recheck its numbers
with the frozen harness before using them. Without delegation, run the same
steps in order.

## Guardrails

- Never report a speedup or regression without its run count, spread, and
  limiter; a bare number is not a result.
- Never pick a winner from a run where one side was untuned.
- Never call a gap real when it is inside the run-to-run spread.
- Never call a change a win from reading the code.
- Correctness gates the metric: a faster result that drops needed work is a
  regression.

## References

- [Improvement Loop](references/improvement-loop.md) - read before the first
  change of a loop that improves one metric over repeated attempts.

## Source

The seven questions and the loop adapt Pstack's `benchmark-checklist` and
`principle-explain-the-number` skills and its hillclimb playbook
(`cursor/plugins`, MIT, commit `4d5593e`). The loop's revert rules adapt
agent-skills' `performance-optimization` skill (MIT, commit `e997ac5`). Both
are restated in GOATED's words.
