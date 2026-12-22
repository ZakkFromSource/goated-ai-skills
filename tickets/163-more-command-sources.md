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

## Enforcement And Hook Support Decision (R7)

Recorded at implementation (2026-12-22), unchanged from Ticket 156.

- **Enforcement: advisory.** Nothing holds an agent that reads the files by
  hand instead. No gate, closeout item, hold text or enforcement-contract
  line changes.
- **Hook system: none beyond the existing usage data.** Which commands
  matter is a judgment no tool call shows. The script keeps its path, tier
  and `kind`, so the registry entry is unchanged.
- **Changelog:** no `Unreleased` line until `v2.0.0` is cut, per
  `AGENTS.md`.

## Implementation Notes

- One pair of implied commands is listed per manifest, as for `go.mod` and
  `Cargo.toml`, so a multi-module project repeats them with different
  sources. Each is written to run from its manifest's folder: a Gradle
  module below the wrapper gets `../gradlew build`, and a folder with
  several .NET projects or solutions gets the file named, since a bare
  `dotnet build` refuses to choose there.
- `composer.json`, `deno.json` and `package.json` share one JSON reader. For
  `package.json` this changes unusual files only: a manifest or `scripts`
  value that is not an object is now `unreadable` instead of silently
  skipped, and a script's line is found by JSON structure, not by the first
  matching text. No golden case from before this ticket changed.

### Added At Review (2026-12-22)

- **Added scope: GitHub Actions.** The older reader listed the keys after a
  `- run: |` block, such as `env:`, as commands. The maintainer agreed to
  fix it here. GitHub steps now go through the same reader as Azure and
  CircleCI steps, so a `run:` inside a script is no longer a step, and a
  comment after a one-line command is dropped. A new `github` golden case
  covers it; the existing `node` case keeps its output.
- Block scalar headers may give the indent digit first (`|2-`). The
  `other-ci` golden case gained one.
- A Taskfile item that is a mapping shows its `cmd` wherever it sits, or
  `task: <name>` for a call. A `defer:` item is passed over: Task runs it
  when the task finishes, so it is never the first command. The `taskfile`
  golden case gained these.
- One hostile manifest no longer ends the run. JSON or TOML nested too
  deeply is `unreadable`; so is TOML with a number too long to convert. JSON
  numbers stay text, so a long one is harmless. A lone surrogate prints as
  its escape. `tests/test_onboarding_inventories.py` builds these inputs.
- Unclosed comments and strings in `deno.json`, and long YAML lines, are
  read in linear time, with tests in the same file.

## Known Limits

- YAML sources are read line by line. A broken YAML file, Gradle build file
  or `*.sln` is never `unreadable`; that row covers JSON, `pom.xml` and
  `*.csproj`.
- Each line of a block scalar is its own command, which is wrong for a
  folded block (`>`) or a line continued with a backslash. A wrapped plain
  value shows its first line; flow collections are shown as written; aliases
  are not followed.
- Azure Pipelines: `script`, `bash`, `pwsh` and `powershell` steps in files
  named `azure-pipelines.yml`; not `task:` steps or other template names.
- GitLab CI, unchanged from Ticket 156: a block scalar, as a script's value
  or as a list item (`- |`), is listed by its header, not its commands, and
  a comment after a command is kept.
- Taskfile: only the two file names above. `runs` is the first command or
  `task:` call, never a `defer:`. `internal` tasks are left out because
  nobody can call them.
- Maven commands use `mvn`, not a Maven wrapper. `*.slnx`, `*.fsproj` and
  `*.vbproj` are not listed.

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

- [x] The script lists candidate commands from every source named in What
      To Build, each with a kind and a `path:line` source.
- [x] New golden cases cover at least a JVM project (Gradle or Maven), a
      .NET project, and one more ecosystem from the list; a source that
      does not parse still gives an `unreadable` row and exit 0.
- [x] Existing golden cases are unchanged, or each change is explained in
      this ticket; expected outputs change only through
      `uv run python scripts/update_golden.py`.
- [x] The script still writes nothing, runs nothing, uses only the
      standard library, and parses on Python 3.11.
- [x] Any reading limits are recorded in the script's docstring and in
      this ticket.
- [x] `project-standards-calibration/SKILL.md` stays under 1,500 words
      (it was at 1,496 after Ticket 156), so any wording change there moves
      text to a reference rather than adding to it.
- [x] The enforcement decision is recorded; the changelog line follows the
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
