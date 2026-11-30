# Ticket 156: Onboarding Inventories

## Parent Spec

`docs/specs/2026-11-30-deterministic-skills.md` (R6, the onboarding row, R7;
AC7, AC9, AC11, AC12)

## Type

AFK. Decision D8 (the maintainer, 2026-11-30).

## What To Build

Two onboarding skills become `hybrid`, each with its own read-only
`goated`-tier script, so onboarding gives the same inventory on every
project:

- **`project-standards-calibration`:** detect candidate commands from
  manifests, task runners and CI files, as a table of where each command was
  found. Which commands are the project's real checks stays judgment.
- **`context-matrix-map`:** inventory source roots, entry points, tests,
  docs and config. Which files to read first stays judgment.

Each script is scoped to its own skill's job, not shared, so each folder
installs alone. Each workflow names the script step and its fallback. Add the
`Unreleased` changelog line.

Record the enforcement decision: advisory (R7).

## Recommended First Reads

- The parent spec: R6 and the Architecture section ("Scripts belong to
  skills").
- `skills/agent-workflows/project-standards-calibration/SKILL.md`, as Ticket
  145 left it.
- `skills/agent-workflows/context-matrix-map/SKILL.md`.
- `skills/engineering/documentation-cleanup/scripts/inventory_docs.py`, the
  existing inventory, for conventions.

## Acceptance Criteria

- [ ] Both scripts are registered with golden cases from fixture projects in
      at least two ecosystems.
- [ ] Neither script writes anything.
- [ ] The enforcement decision is recorded; both skills stay under the soft
      line cap; the changelog line is added; the three repo checks pass.

## Expected Proof

- Golden cases and the repo checks.

## Blocked By

- `tickets/150-script-foundation.md`
- `tickets/145-guard-the-bar.md`, which edits
  `project-standards-calibration` first.
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Scope Exclusions

- Running the detected commands.
- Changes to `documentation-cleanup`'s inventory.
