# Ticket 144: GOATED Adopts Versioned Releases

## Parent Spec

`docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R6; AC7, AC11)

## Type

HITL. The maintainer approves the merged-branch deletions and any tag push.
Decisions D2 to D8 and D11.

## What To Build

Apply `release-versioning` to this repository:

- Audit the formats adapters or user configs read for an incompatible change
  since `ce43225`, as R6 lists, and record the result in the ticket's
  Closeout.
- Tag `ce43225` as `v2.0.0` and `fcba194` as `v2.1.0`, or `v3.0.0` if the
  audit finds a break. Tags are created locally; pushing them waits on the
  maintainer.
- Add `CHANGELOG.md` with entries for those versions and an `Unreleased`
  section holding what merged after `fcba194`.
- Record D3 as GOATED's breaking definition in
  `docs/agents/project-standards.md`, with `skills/`, `stack/` and
  `adapters/` as user-facing paths.
- Add the changelog rule to `AGENTS.md`'s Editing Rules.
- Offer the one-off cleanup of merged branches, listing them and keeping
  `archive/` and unmerged branches; delete only after the maintainer's yes.

## Recommended First Reads

- The parent spec: R6, D3, D8 and D11.
- The installed `release-versioning` skill from Ticket 143.
- `docs/agents/project-standards.md` and `AGENTS.md`.
- `docs/specs/2026-07-25-goated-ai-skills-v2.md` and
  `docs/v2-acceptance-report.md`, for the V2 baseline.

## Acceptance Criteria

- [x] The audit result is recorded, naming each format checked.
- [x] `CHANGELOG.md`, the standards entry and the `AGENTS.md` rule exist.
- [ ] The two tags exist locally at the stated commits; the maintainer has
      been asked before any push.
- [ ] Merged branches are deleted only as the maintainer approved.
- [x] The three repo checks in `AGENTS.md` pass.

## Expected Proof

- `git tag -l` and `git show` on each tag, the repo checks, and the
  Closeout's audit table.

## Blocked By

- Ticket 143.

## Scope Exclusions

- Publishing a hosted release, unless the maintainer asks.
- Changing the skill-usage plugin's own version.

## Closeout

### Format-Compatibility Audit

Range `ce43225..fcba194` (453 commits), for the `v2.1.0` tag. The question
for each format: does a file, config, or reader valid at `ce43225` stop
working at `fcba194` (D3)?

| Format | State at `ce43225` | Change by `fcba194` | Breaking? |
| --- | --- | --- | --- |
| Registry schema `stack/schemas/stack-registry.schema.json` | Present | Optional `reference_patterns` and per-skill `references` added; no new required field, no removed property, `schema_version` const still `1.0.0` | No |
| Registry `stack/goated-stack.yaml` as installed | 34 skills | Six skills added (40); no skill, alias, path, route signal or top-level key removed; one router `accepts_signals` list gained `reproducibility-impact`; `schema_version` 1.0.0, `stack_version` 2.0.0 unchanged | No |
| Enforcement contract `stack/enforcement-contract.md` | Absent | Added | No (new) |
| Event model `stack/schemas/enforcement-event-model.schema.json` | Absent | Added | No (new) |
| Usage-log schema `stack/schemas/usage-log.schema.json` | Absent | Added | No (new) |
| Route and skip lines (`goated-route:`, `goated-skip:`) | Absent; the router's output contract was a work-envelope update | Added (Ticket 029) | No (new) |
| Adapter configuration: `adapters/claude-code/settings.snippet.json`, the skill-usage plugin's `plugin.json`, `marketplace.json`, `hooks/hooks.json` | Absent (no `adapters/`) | Added; plugin at 0.2.0 | No (new) |
| Work envelope template `stack/templates/work-envelope.md` | `schema_version: 1.0.0` | Wording only; `profile` marked optional; same fields and version | No |
| Shared policy `stack/AGENTS.md` | Present | Rewritten policy text, a behavior shift | No (minor) |

Result: no break. `fcba194` is tagged `v2.1.0`.

Checked past `fcba194` for the `Unreleased` section, not for the tags:
registry `schema_version` moves to 1.1.0 and requires a per-skill `kind`
(Ticket 150, planned as a minor bump with a test that the core's reader
still reads the new registry); the event model gains optional fields and a
`remote_branch` step; `stack/schemas/trust-config.schema.json` is new;
`settings.snippet.json` is unchanged. The `kind` requirement is recorded
under `Changed` with its migration for a self-maintained registry. Whether
it counts as breaking under D3 is the maintainer's call at the next release.

### Tags

Created locally as annotated tags, not pushed:

- `v2.0.0` at `ce43225` (Complete and accept V2 migration).
- `v2.1.0` at `fcba194` (Merge the Ticket 129 expand/contract amendment).

Pushing them waits on the maintainer: `git push origin v2.0.0 v2.1.0`.

### Merged-Branch Cleanup (Offered, Not Run)

Local branches merged into `main`, tips before `a197290`, whose worktrees
are clean. Each goes with `git worktree remove <path>` then `git branch -d`:

- `claude/cranky-nobel-584f13`
- `claude/exciting-merkle-43f064`
- `claude/festive-sanderson-87c7bf`
- `claude/focused-lalande-b7bd7b`
- `claude/lucid-tereshkova-7f92c6`
- `claude/sharp-booth-b60198`
- `claude/sharp-sanderson-6badf8`
- `claude/suspicious-meninsky-672c69`
- `claude/sweet-nobel-cfc73d`
- `claude/ticket-128-proof-that-can-fail`
- `claude/ticket-150-script-foundation`
- `claude/youthful-booth-f9250e`

Remote branch merged into `main`, a separate ask: `origin/update/v2`.

Kept:

- `claude/clever-austin-029d0b` and `claude/kind-germain-70a38a`: at
  `a197290`, live Wave 25 branches.
- `claude/ticket-110-shell-orient-841900`: merged, but its worktree has
  uncommitted changes.
- Every unmerged branch: `claude/determined-mclaren-8c3b85`,
  `claude/friendly-payne-e210ea`, `claude/suspicious-albattani-aedf48`,
  the 21 `integration/*` branches, `review-132-scratch`, and
  `review/scratch-141-142`.
- No `archive/` branch exists locally or on `origin`.
