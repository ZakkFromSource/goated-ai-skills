# Slow Test Suites

Read before changing a test suite because it is slow. The goal is to catch the
same faults in less time. When the product is slow rather than its tests, use
`diagnose`.

## Contents

- [Measure First](#measure-first)
- [Look For Repeated Work](#look-for-repeated-work)
- [Share Files Between Workers](#share-files-between-workers)
- [Prove It Still Catches Faults](#prove-it-still-catches-faults)
- [Ask Before Losing A Test](#ask-before-losing-a-test)
- [Tool Quirks](#tool-quirks)

## Measure First

Change nothing until these are recorded from a run of the suite's usual
command:

- the total time, the number of workers, and what else the computer was doing;
- the time of each test file, and of the slowest tests, with set-up apart from
  the test itself where the runner shows it;
- how many tests passed, failed, and were skipped.

Repeat the same run after each change. Before reporting a speedup, vet the
number with `measurement-vetting`.

## Look For Repeated Work

Look here before blaming the number of tests. In the slowest files, count how
often each costly step runs: set-up, processing of a full data set, starts of
separate programs, forced writes, and fixed waits. Start with the step that
costs the most in total and gives the same result every time.

The rules for the repair are in the `tdd` skill, under Fast Tests in its
`test-design.md`. If that skill is not installed, do each costly step once and
give each test only the part it needs.

Only when no repeated work is left is the number of tests worth a look.

## Share Files Between Workers

- Hand whole test files to workers as they become free, so set-up shared
  inside a file still runs once.
- Start the slowest files first. A slow file that starts last keeps the run
  open while the other workers sit idle.
- Split a file that is much slower than the rest, since the run cannot end
  before it does. Check that the split does not build its set-up twice.
- When tests pass alone but fail side by side, find the state they share
  and give each its own.

The worker and time limits are in
[Writing Checks And CI](writing-checks-and-ci.md#limits-for-test-runs).

## Prove It Still Catches Faults

A rewritten suite that passes has only shown that it can pass. Compare it with
the old version:

1. Keep the old version at hand, such as in the last commit.
2. List the behaviors that the rewritten tests cover, and choose a fault in
   the product code for each.
3. Plant one fault at a time, and run the old and the new version against it.
   [Proving A Gate](proving-a-gate.md#the-two-runs) says how to plant and
   remove one.
4. Record which version caught which fault. Repair the new version wherever it
   misses a fault that the old one caught.
5. Remove every fault, and see both versions pass on the clean code.

An unchanged number of tests or coverage figure does not replace this.

## Ask Before Losing A Test

Removing, skipping, or weakening a test for speed needs the user's yes.
Weakening includes checking fewer cases, loosening an assertion, and moving a
test out of the usual run. Name the test, the time it would save, and the
fault that nothing would catch any more. Do the other repairs while you wait.

## Tool Quirks

Checked against each tool's documentation on 2026-12-23. Check again when the
project uses another version.

- **pytest keeps temporary folders, also those of passed tests.** By default
  the `tmp_path` folders of the last three runs stay on the drive. Setting
  `tmp_path_retention_policy` to `failed` keeps only those of failed tests
  ([temporary folders](https://docs.pytest.org/en/stable/how-to/tmp_path.html),
  [the setting](https://docs.pytest.org/en/stable/reference/reference.html#confval-tmp_path_retention_policy)).
- **pytest-timeout can end the whole process, not only the stuck test.** Its
  `thread` method does, and it is the default where the system lacks the
  `signal` method. Teardown does not run, so the test's own clean-up is
  skipped
  ([timeout methods](https://github.com/pytest-dev/pytest-timeout#timeout-methods)).
  With pytest-xdist, a worker that dies this way is started again;
  `--max-worker-restart` limits how often
  ([when tests crash](https://pytest-xdist.readthedocs.io/en/stable/crash.html)).
