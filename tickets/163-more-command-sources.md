# Ticket 163: More Command Sources For The Candidate-Command Detector

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R6, the onboarding row, R7;
AC3, AC7, AC9, AC11, AC12)

## Type

AFK.

## What To Build

Ticket 156 gave `project-standards-calibration` a read-only script that
lists the commands a project declares, with where each was found. Its golden
cases cover Node, Python and Go. Besides those it reads Makefiles,
justfiles, tox, GitHub Actions, GitLab CI and the commands `Cargo.toml`
implies. On a project whose commands live only in its own ecosystem's tool,
such as a Gradle or .NET project with no Makefile and no GitHub or GitLab
CI, the list comes back almost empty, and the agent falls back to reading
files by hand.

Extend the same script so it also lists the commands these sources declare
or imply, each with its kind and its source line, as the existing sources
do:

This ticket covers the sources that are data files, which the standard
library reads reliably:

- **JVM:** Maven (`pom.xml`) and Gradle (`build.gradle`,
  `build.gradle.kts`): the toolchain's implied build and test commands
  only, using the Gradle wrapper when one is present. Tasks declared inside
  a build file are not read.
- **.NET:** a `*.sln` or `*.csproj`: the implied `dotnet build` and
  `dotnet test`.
- **PHP:** `composer.json` scripts.
- **Deno:** `deno.json` / `deno.jsonc` tasks.
- **Dart and Flutter:** `pubspec.yaml`, with the implied test command.
- **Task runners:** `Taskfile.yml` / `Taskfile.yaml` tasks.
- **CI:** `azure-pipelines.yml` script steps and `.circleci/config.yml`
  `run` steps.

The script stays standard library only, read-only, and inside its own skill
folder. It parses rather than runs: a source that does not parse is an
`unreadable` row, as today. The YAML sources are read line by line, like
the existing CI files; any limit that brings is recorded in the script's
docstring and in this ticket, as Ticket 156 did for folded YAML. Output
stays stable and sorted as it is now, so existing golden cases do not
change unless this ticket says why.

Record the enforcement decision: advisory (R7), as Ticket 156 recorded it.

## Recommended First Reads

- `tickets/archive/156-onboarding-inventories.md`: the enforcement decision and the
  known limits this ticket inherits.
- `skills/agent-workflows/project-standards-calibration/scripts/detect_commands.py`:
  the script to extend, its kinds and its `unreadable` convention.
- The golden cases under
  `stack/fixtures/scripts/project-standards-calibration/detect-commands/`.
- `skills/README.md`, the Script Steps section: output, exit codes and
  golden-case rules.

## Acceptance Criteria

- [ ] The script lists candidate commands from every source named in What
      To Build, each with a kind and a `path:line` source.
- [ ] New golden cases cover at least a JVM project (Gradle or Maven), a
      .NET project, and one more ecosystem from the list; a source that
      does not parse still gives an `unreadable` row and exit 0.
- [ ] Existing golden cases are unchanged, or each change is explained in
      this ticket; expected outputs change only through
      `uv run python scripts/update_golden.py`.
- [ ] The script still writes nothing, runs nothing, uses only the
      standard library, and parses on Python 3.11.
- [ ] Any reading limits are recorded in the script's docstring and in
      this ticket.
- [ ] `project-standards-calibration/SKILL.md` stays under 1,500 words
      (it was at 1,496 after Ticket 156), so any wording change there moves
      text to a reference rather than adding to it.
- [ ] The enforcement decision is recorded; the changelog line follows the
      `AGENTS.md` rule in force when this ticket lands; the three repo
      checks pass.

## Expected Proof

- Golden cases for the new sources, written before the code and seen
  failing first.
- The three repo checks.

## Blocked By

- `tickets/156-onboarding-inventories.md`

## Scope Exclusions

- Sources that are code rather than data, which the standard library can
  read only approximately: tasks declared in a Gradle build file, `Rakefile`
  tasks, `mix.exs` aliases, `CMakeLists.txt`, and `Jenkinsfile` `sh` steps.
  They are deferred until a user asks for one; each would be a small,
  self-contained addition with its own golden case and documented limit.
- `context-matrix-map`'s source inventory. Its gaps (file extensions for
  shell, R, Julia, Haskell, F#, Zig and others; test-file names such as
  `*Tests.cs` and `*Test.php`; entry points declared in Cargo, Maven, .NET
  or Go `cmd/` layouts) are a separate ticket if wanted.
- Running any detected command or build tool to list its tasks.
- Third-party parsers or any non-standard-library dependency.
- Deciding which commands are a project's real checks; that stays
  judgment.
