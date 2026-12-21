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

- [ ] The test discovers toolchain scripts from the registry and covers
      both current scripts.
- [ ] It fails on `migrate.py` as committed at `4ebc25b` (the planted
      program runs), and passes on current `main`. Both results are
      recorded in the ticket.
- [ ] A registry entry with `tier: toolchain` whose script the test cannot
      exercise fails loudly, not silently.
- [ ] The Script Steps rule is written; touched files stay under their caps.
- [ ] The three repo checks pass.

## Expected Proof

- The red run against `4ebc25b`'s lookup, the green run on `main`, and the
  repo checks.

## Blocked By

- None

## Scope Exclusions

- Sharing the lookup code between skills.
- Goated-tier scripts, which run no external tool.
