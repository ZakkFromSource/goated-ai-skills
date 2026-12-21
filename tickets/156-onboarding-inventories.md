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

## Enforcement And Hook Support Decision (R7)

Recorded at implementation (2026-12-21).

- **Enforcement: advisory.** Each skill's workflow names its script step and
  its fallback; nothing holds an agent that reads the files by hand instead.
  No gate, closeout item, hold text, or enforcement-contract line changes.
- **Hook system: no gate, notice, or closeout item; usage data only.**
  Whether a project's commands or sources were inventoried, and which ones
  matter, are judgments no tool call shows, and the fallback is a valid
  path, so holding on a missing script run would block correct work. The
  onboarding notices the adapter already gives for a missing
  `docs/agents/context-matrix.md` or `docs/agents/project-standards.md`
  are unchanged. Each script is listed in its skill's registry `scripts`
  entry, the list Ticket 154 plans for its core reader when it counts
  script-step runs, so no change here is needed for that data; the core's built-in
  skill list is unchanged because no skill was added or renamed.
- **Changelog:** no `Unreleased` line until `v2.0.0` is cut, per
  `AGENTS.md`; this ticket's line waits for that rule to apply.

## Recommended First Reads

- The parent spec: R6 and the Architecture section ("Scripts belong to
  skills").
- `skills/agent-workflows/project-standards-calibration/SKILL.md`, as Ticket
  145 left it.
- `skills/agent-workflows/context-matrix-map/SKILL.md`.
- `skills/engineering/documentation-cleanup/scripts/inventory_docs.py`, the
  existing inventory, for conventions.

## Acceptance Criteria

- [x] Both scripts are registered with golden cases from fixture projects in
      at least two ecosystems.
- [x] Neither script writes anything.
- [x] The enforcement decision is recorded; both skills stay under the soft
      line cap; the changelog line is added; the three repo checks pass.
      The changelog line was skipped by decision: no `Unreleased` lines
      until `v2.0.0` is cut (see the decision section above).

## Known Limits

- `detect_commands.py` reads CI files line by line, not as YAML, so each
  line of a folded `run: >` block is listed as its own command, though
  YAML joins them into one. Literal `|` blocks are listed correctly.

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
