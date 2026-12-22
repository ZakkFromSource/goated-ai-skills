# Ticket 170: A Command Counts As A Check Only When It Checks Something

## Parent Spec

None. Follow-ups from Wave 27's reviews (2026-12-21), accepted by the
maintainer on 2026-12-22.

## Type

AFK. It changes the shared core, the enforcement contract and its
conformance scenarios.

## What To Build

The closeout's Proof item clears when a check runs after the last code
change. The core reads some commands as checks although they test nothing,
or may never have run. Seen on `main` at `5d3b3eb`:

| Command | Read as a check today | Should be |
| --- | --- | --- |
| `true \|\| pytest`, `make x \|\| pytest` | yes | no: a passing left side skips the tests |
| `if false; then pytest; fi` | yes | no: the branch may not run |
| `exit 0; pytest` | yes | no: nothing after `exit` runs |
| `command -v pytest` | yes | no: it only finds the program |
| `pytest --version`, `pytest --help`, `pytest --collect-only` | yes | no: no test runs |
| `npm ci`, `pnpm ci` | yes | no: they install packages |
| `ruff format .` | yes | no: it rewrites files (`ruff format --check .` stays a check) |
| `npm exec jest`, `pnpm exec jest`, `yarn exec jest`, `pnpm dlx jest`, `yarn dlx jest`, `bun x jest` | no | yes, as `npx jest` is |

Fix both directions in the core's one reading of what a check is, so Proof,
Unfinished, Red and `repeated-failure` keep agreeing. The same reading
applies to a check the project lists (Ticket 167): `true || <listed>` is no
check either.

These must keep counting: `pytest || true`, `pytest 2>&1 | tee log.txt`,
`cd app && pytest`, `CI=1 pytest`, `npm run ci`, `make ci`, and
`bash -c 'npm test'`.

A command that is no check must also not count as a failed one. Where the
core cannot tell whether a check ran, it isn't proof.

## Recommended First Reads

- `adapters/core/goated_core/shell.py`: `_is_check`, `listed_check`, the
  check and runner tables, and `CHECK_ENDS`.
- `stack/enforcement-contract.md`: Checks, "A check the project lists", and
  the paragraph on a check in the same command as the write, which already
  refuses branches and `exit`.
- `stack/fixtures/enforcement/`, the closeout scenarios.
- `tickets/archive/167-profile-listed-checks-count.md`, its Enforcement
  Decision and Security Review.

## Acceptance Criteria

- [ ] Every row of the table reads as its last column says, and every
      command in the keep list still counts.
- [ ] A listed check follows the same rules for `||`, branches and `exit`.
- [ ] The contract states the rules, and conformance scenarios cover a
      clearing check, one that may not have run, and one that tests nothing.
- [ ] The enforcement decision is recorded here: no gate or closeout item is
      added, and the meaning of "check" narrows and widens as listed.
- [ ] `code-security-review` ran on the change, since it decides what clears
      a guard.
- [ ] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- Core tests that fail on `5d3b3eb` for each row, and pass after.
- The conformance scenarios, through the core and the Claude Code adapter.

## Blocked By

- None

## Scope Exclusions

- A listed formatter such as `black .`, or `bash -c 'exit 0'`, which the
  contract records as a known limit.
- Judging whether a test run was thorough.
