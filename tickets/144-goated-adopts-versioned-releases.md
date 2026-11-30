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

- [ ] The audit result is recorded, naming each format checked.
- [ ] `CHANGELOG.md`, the standards entry and the `AGENTS.md` rule exist.
- [ ] The two tags exist locally at the stated commits; the maintainer has
      been asked before any push.
- [ ] Merged branches are deleted only as the maintainer approved.
- [ ] The three repo checks in `AGENTS.md` pass.

## Expected Proof

- `git tag -l` and `git show` on each tag, the repo checks, and the
  Closeout's audit table.

## Blocked By

- Ticket 143.

## Scope Exclusions

- Publishing a hosted release, unless the maintainer asks.
- Changing the skill-usage plugin's own version.
