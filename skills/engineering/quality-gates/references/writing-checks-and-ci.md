# Writing Checks And CI

Read at workflow step 6, before the first write. Host and tool names here are
examples; follow the project's existing task runner and CI service.

## One List Of Commands

- Give each check one command, run through the project's task runner: a
  `package.json` script, a Makefile or justfile target, a nox or tox session,
  a PowerShell script, or a Cargo alias.
- List each command once, in the standards profile's Commands And Checks
  table, with its purpose, enforcement, circularity rank, and source.
- CI calls those commands. It never restates a check's flags, so a local run
  and a CI run cannot disagree.
- One aggregate command that runs every check in cost order, such as
  `check` or `verify`, is the command an agent runs at task end.

## Limits For Test Runs

The aggregate command keeps three limits, set in the command or in the test
runner's own configuration:

- **Workers:** it states the most workers it uses, as a number. "One per
  processor core" leaves nothing for other work on the same computer.
- **Time:** every test has a time limit that ends it and names it, so a stuck
  test fails with its name instead of hanging the run.
- **Files:** a passed test's files are deleted, and a failed test's are kept
  for whoever reads the failure.

## Installing Checkers

- Add each checker as a development dependency in the project's manifest,
  with its version pinned through the lockfile, so every machine and CI run
  the same version. A dependency manifest write meets the `security` gate in
  an integrated install: load `code-security-review` first.
- Keep the checker's configuration in the project, in the file the tool
  reads by default.
- When installing a checker adds a setup step, such as a system package or a
  separate tool install, record it with `setup-scribe`.

## Writing CI Configuration

- Write the CI file in the project's existing service and layout, such as a
  workflow file, a pipeline file, or a job definition. If the project has no
  CI yet, propose one service and wait for the yes.
- Install with the lockfile, then run the aggregate command, or one job per
  placement with the cheapest first.
- Pin third-party CI actions or images to a version or digest.
- Give jobs the least permission they need; checks need read access only.
- A CI file is executable configuration: load `code-security-review` before
  writing it.

## Secrets

- Checks run without production secrets. A check that needs a credential
  uses a test credential scoped to CI, or stays a manual step.
- Never write a secret into a CI file, a check script, or the profile; refer
  to the CI service's secret store by name.

## Hosted Settings

Branch protection, required status checks, merge rules, repository secrets,
and environment protection live on the hosting service, not in the project.
Each gets its own ask, after its gates are proven: name the setting, what it
blocks, and how to undo it. Without a yes, leave it unchanged and report it.

## Upkeep

- When a gate fails, read its output and fix the cause. Disabling the check,
  adding a suppression comment, or marking a test skipped needs the user's
  yes and a reason recorded beside it.
- When a test flakes, find the shared state, timing, or order dependence
  behind it. Rerunning until green, or adding a retry, hides the bug.
- When a CI job fails, its output is the next change's input, not a reason to
  rerun the job.
- When a ratchet's value improves, record the better value; a looser value
  needs the user's yes and a stated reason.
