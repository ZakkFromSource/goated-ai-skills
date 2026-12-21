# Ticket 166: One Planted-Tool Test For Every Toolchain Script

## Parent Spec

None. The Wave 26 retrospective (2026-12-21), proposal 3, accepted by the
maintainer.

## Type

AFK.

## What To Build

A `toolchain`-tier script runs a tool it finds on PATH. When the project it
works on is untrusted, a program planted inside that project must never run.
In Wave 26 this went wrong twice in the same script:

- `code-migrations`' `migrate.py` first searched the current folder; its own
  security review fixed that by skipping the project root.
- The group review then found that PATH folders *inside* the project
  (`.venv/bin`, `node_modules/.bin`, a direnv `PATH_add bin`) were still
  searched. Fixed in `99ea9c7`.

`code-security-review`'s `run_scanners.py` already had the strict rule, so
the two copies had drifted. Each skill installs alone, so the lookup code
stays duplicated by design. The test can still be shared.

Add one test that finds every `toolchain` script in `stack/goated-stack.yaml`
and checks each one against a tool planted in a project subfolder that is
on PATH. It asserts the planted program never runs, for example by a marker
file it would write. A new toolchain script is then covered without anyone
remembering to add it. State the rule in `skills/README.md`'s Script Steps
section: a toolchain script never runs a tool found in the project or any
folder inside it.

## Recommended First Reads

- `skills/engineering/code-migrations/scripts/migrate.py` (`find_tool`) and
  `skills/engineering/code-security-review/scripts/run_scanners.py` (its
  PATH lookup), the two current toolchain scripts.
- `tests/test_code_migrations.py`, whose planted-subfolder test is the case
  to generalise.
- `skills/README.md`, Script Steps.
- `tickets/archive/155-add-code-migrations.md`, Security Review.

## Acceptance Criteria

- [x] The test discovers toolchain scripts from the registry and covers
      both current scripts.
- [x] It fails on `migrate.py` as committed at `4ebc25b` (the planted
      program runs), and passes on current `main`. Both results are
      recorded in the ticket.
- [x] A registry entry with `tier: toolchain` whose script the test cannot
      exercise fails loudly, not silently.
- [x] The Script Steps rule is written; touched files stay under their caps.
- [x] The three repo checks pass.

## Implementation Notes

- **Test.** `tests/test_toolchain_planted_tools.py` reads the toolchain
  scripts from the registry. How to start a script, and which programs it
  looks up, is not in the registry (`run_scanners.py` lists `python` as its
  tool but runs four scanners), so each script has an entry in `EXERCISES`.
  A script without one fails the test and names itself.
- **Control.** The same planted tools, put on PATH outside the project, must
  all run. An exercise that stops reaching the lookup therefore fails
  instead of passing because nothing ran.
- **Replaced file.** The shared test also covers the project root, so
  `tests/test_code_migrations.py`, which held only the root and subfolder
  cases for `migrate.py`, is removed.
- **Hook support.** None: no skill, trigger, route or script changed.
- **Known limit.** If an existing script starts looking up another tool,
  nothing tells the test; its author must add the name to that entry's
  `tools`.

## Proof

- **Red**, `4ebc25b`'s `migrate.py` in a scratch copy of the repo, on
  Windows (Python 3.14) and Linux (3.12):
  `test_a_tool_in_a_project_folder_on_path_never_runs` fails for
  `code-migrations/scripts/migrate.py` with "'ast-grep' : the script ran a
  tool from a PATH folder inside the project". The other three tests pass;
  that version already skipped the project root.
- **Green**, the scripts at `44e89f1`: 4 tests pass on Windows with Python
  3.14 and 3.11, and on Linux with 3.12.
- **Each case can fail**, in the scratch copy: with both lookups replaced by
  a plain `shutil.which`, the root and subfolder cases fail for both scripts
  and name every planted tool. With a `goated` entry changed to `toolchain`,
  the test fails and names that script.
- **Repo checks**, on Windows with Python 3.14: `validate_skills.py` and
  `compare_v1_v2_context.py` exit 0; the full suite passes, 1,672 tests with
  3 skipped. This full run came before the review fix below.
- **Review fix.** With `NoDefaultCurrentDirectoryInExePath` set, as agent
  shells do, Windows does not search the current folder, so the root case
  passed even with the scripts' "keep only a match in `entry`" guard
  removed. The test now drops that variable, in any letter case, from the
  script's environment. With it set to `1` in the parent shell on Windows:
  - **Red**, the guard removed from both scripts in a scratch copy:
    `test_a_tool_in_the_project_root_never_runs` fails for both and names
    every planted tool. Before the fix, all 4 tests passed there.
  - **Green**, the scripts unchanged: 4 tests pass on Python 3.14 and 3.11.

## Expected Proof

- The red run against `4ebc25b`'s lookup, the green run on `main`, and the
  repo checks.

## Blocked By

- None

## Scope Exclusions

- Sharing the lookup code between skills.
- Goated-tier scripts, which run no external tool.
