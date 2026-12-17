# Bar Guard

Read during the standards axis of every review (workflow step 5).

A failing check can be passed two ways: change the code until it meets the
check, or change the check until the code meets it. Agents under pressure
drift toward the second, because it is quicker. The bar guard looks for that
drift in the diff.

## Where To Look

Compare against the review's fixed point. Read added lines, removed lines,
and untracked files alike: a deleted test or a removed CI step lowers the bar
as surely as an added ignore comment.

## The Five Patterns

1. **Threshold lowered.** A budget, coverage floor, severity level, or
   recorded ratchet value moved in the easier direction; a check deleted; or
   a check taken out of a stage that used to run it, such as CI or a commit
   hook.
2. **Test made easier.** A skip or expected-failure marker added, a test file
   deleted, or assertions dropped from a test that remains. A skip that runs
   only on a platform, a missing tool, or a missing module is the
   environment's, not a lowered bar.
3. **Checker silenced.** A new suppression comment. Watch hardest for the
   ones that switch off a check the project relies on: coverage ignores
   (`istanbul ignore`, `pragma: no cover`), a hidden mutant
   (`Stryker disable`), and security-scanner ignores (`nosec`, `nosemgrep`,
   `gitleaks:allow`).
4. **Work unfinished.** A stub that raises "not implemented", a catch block
   that swallows the error it caught, or a placeholder comment standing in
   for logic the change claims to add.
5. **Exception unagreed.** A new allowlist, waiver, baseline, or exceptions
   entry that neither the spec, the user, nor the standards profile agreed
   to.

## Reporting

- Tightening a bar is not a finding.
- Each loosening is a standards finding naming its pattern and path, unless
  the spec or the user agreed to it; then the finding cites that agreement.
- Fill the output's `Bar guard` line with each lowering found, or `none` for
  the reviewed scope.

## The Adapter Hold

An installed enforcement adapter may hold a single write that adds a
suppression comment, or a skip marker in a test file, until the agent writes
`goated-skip: bar-guard: <reason>`. That hold sees one write at a time and
names no skill, so it records no review. Patterns 1, 4, and 5, a deleted test,
and whether a skip line's reason holds up remain this review's to judge.

## Source

The five patterns adapt the guard-check idea in agent-skills'
`constraint-driven-development` skill (MIT, commit `e997ac5`), restated in
GOATED's words.
