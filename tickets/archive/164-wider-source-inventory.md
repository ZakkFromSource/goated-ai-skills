# Ticket 164: Wider Language Coverage For The Source Inventory

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R6, the onboarding row, R7;
AC3, AC7, AC9, AC11, AC12)

## Type

AFK.

## What To Build

Ticket 156 gave `context-matrix-map` a read-only script that inventories a
project's source roots, entry points, tests, docs and config, each with the
evidence that placed it. Its golden cases cover Node, Python and Go. On
projects in other languages the inventory is thinner than it should be, in
three ways:

- **Source files it does not count.** Shell, PowerShell, R, Julia, Haskell,
  F#, OCaml, Zig, Clojure, Perl, Groovy and Objective-C files, and Vue and
  Svelte components, are not recognised as code, so a project written in
  them gets no source root.
- **Test files it does not recognise.** Test folders are found by name in
  any language, but a test file outside one is only recognised by Python,
  Go, JS/TS, Java and Ruby naming. Common forms such as `*Tests.cs`,
  `*Test.php`, `*Test.kt`, `*Tests.swift` and `*_test.exs` are missed.
- **Entry points it does not find.** Beyond files named like an entry point
  (`main.*`, `__main__.py`, `index.*` and a few others), only `package.json`
  and `pyproject.toml` declarations are read. Entry points that Cargo
  (`[[bin]]` paths, and `src/bin/*.rs`) or the Go `cmd/<name>/` layout
  declare are found only when the file happens to be named `main`.

Extend the same script to close these gaps. Each new row keeps the evidence
form the script already uses, saying which file name or manifest field
placed it, and a declared entry point that does not exist still says
`(not found)`. Any reading limit is recorded in the script's docstring and
in this ticket. Output stays stable and sorted, so existing golden cases do
not change unless this ticket says why.

The script stays standard library only, read-only, and inside its own skill
folder; it still reads no source code beyond file names and manifest
fields.

Record the enforcement decision: advisory (R7), as Ticket 156 recorded it.

## Recommended First Reads

- `tickets/archive/156-onboarding-inventories.md`: the enforcement decision and the
  known limits this ticket inherits.
- `skills/agent-workflows/context-matrix-map/scripts/inventory_sources.py`:
  the script to extend, with its kinds, evidence wording and `unreadable`
  convention.
- The golden cases under
  `stack/fixtures/scripts/context-matrix-map/inventory-sources/`.
- `skills/README.md`, the Script Steps section: output, exit codes and
  golden-case rules.

## Acceptance Criteria

- [x] Files in each language named in What To Build count toward a source
      root.
- [x] Test files named in each listed form are counted as tests, in or out
      of a test folder.
- [x] Entry points declared by Cargo and the Go `cmd/` layout are listed
      with the field or layout that placed them, and a declared one that
      does not exist says so.
- [x] New golden cases cover at least a Rust project with a `[[bin]]`, a
      Go project with a `cmd/` layout, a .NET or JVM project for the new
      test names, and a project in one of the newly counted languages; a
      manifest that does not parse still gives an `unreadable` entry and
      exit 0.
- [x] Existing golden cases are unchanged, or each change is explained in
      this ticket; expected outputs change only through
      `uv run python scripts/update_golden.py`.
- [x] The script still writes nothing, uses only the standard library, and
      parses on Python 3.11.
- [x] Any reading limits are recorded in the script's docstring and in
      this ticket.
- [x] `context-matrix-map/SKILL.md` stays under 1,500 words.
- [x] The enforcement decision is recorded; the changelog line follows the
      `AGENTS.md` rule in force when this ticket lands; the three repo
      checks pass.

## Implementation Record

Recorded at implementation (2026-12-22).

- **Enforcement: advisory (R7),** as Ticket 156 recorded it: no gate,
  notice, closeout item, hold text, or enforcement-contract line. The
  skill's registry entry is unchanged, since the script's path, tier and
  golden folder are the same.
- **Changelog:** no line, since no version exists before `v2.0.0`.
- **One existing golden case changed.** In `json`, the evidence for
  `cmd/demo/main.go` went from `file name` to
  `file name; Go layout: cmd/demo/`, because the criteria ask for the layout
  that placed an entry point. Two sources of evidence are joined the way the
  `python` case already joins them.
- **Go commands without a `main.go`** are listed as their folder, such as
  `cmd/serve`: which file holds the main function shows only in the code.
- **A `[[bin]]` with no `path`** resolves to the places Cargo looks:
  `src/bin/<name>.rs`, `src/bin/<name>/main.rs`, or `src/main.rs` when the
  name is the package's. Files Cargo finds under `src/bin/` are listed too,
  unless `autobins = false`.
- **Test names** also cover close siblings of the listed forms:
  `*Test.cs`, `*Tests.kt`, `*Tests.java`, `*Tests.fs` and `*.Tests.ps1`.
- **Full test suite:** deferred to the merge, as `AGENTS.md` asks of a
  ticket in a parallel wave.

## Known Limits

The script's docstring records the same limits.

- Only manifests at the repo root are read, so `[[bin]]`, `src/bin/` and
  `cmd/` inside a Cargo workspace member or nested Go module are not looked
  for.
- Every folder directly under `cmd/` with a non-test Go file counts as a
  command, except `internal`, though it may hold a library package.
- The 2015 Cargo edition, which stops finding `src/bin/` files once a
  `[[bin]]` is declared, is not told apart.
- A language is its file extension: a script with only a shebang line is not
  counted, a `.m` file counts whether it is Objective-C or MATLAB, and a
  build file written in its own language, such as `build.zig`, counts as
  code.

## Expected Proof

- Golden cases for the new languages, test names and entry points, written
  before the code and seen failing first.
- The three repo checks.

## Blocked By

- `tickets/156-onboarding-inventories.md`

## Scope Exclusions

- `project-standards-calibration`'s command detector, which Ticket 163
  extends.
- Entry points declared by Maven or Gradle (a main class) or by a .NET
  executable project. Reading them needs approximate parsing of build
  files or XML project properties; they are deferred until a user asks,
  as a small addition with its own golden case.
- Reading source code to find entry points or tests, such as Rust inline
  `#[cfg(test)]` modules or a Java `main` method in a file not named by a
  manifest.
- Third-party parsers or any non-standard-library dependency.
- Deciding which sources future agents read first; that stays judgment.
