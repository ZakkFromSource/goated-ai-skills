# Ticket 143: Add Release Versioning

## Parent Spec

`docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R1, R7, R8; AC1,
AC8, AC9, AC10, AC11)

Also `docs/specs/2026-11-30-deterministic-skills.md` (R5; AC6).

## Type

AFK. Decisions D1 to D8, D13 and D14 (the maintainer, 2026-11-30).

## What To Build

A new `engineering` skill, `release-versioning`, for cutting versioned
releases of any project others consume, as R1 describes: semantic versions
with a breaking definition the project records in its standards profile;
annotated tags as the source of truth, never moved once pushed; a Keep a
Changelog file filled change by change under `Unreleased`; the release steps,
stopping to ask before any push or hosted release; and four references, each
loaded on its own signal: deprecation (with D13's rename stub), recovery,
branch cleanup, and deploying a live service.

Register it in `stack/goated-stack.yaml` with its references and signals, add
routing and behavior fixtures, a router-table entry, and catalog lines in
`README.md` and the engineering README. Record the R7 decision: the
changelog closeout item keyed to the user-facing paths a project lists,
active only when `CHANGELOG.md` exists, with contract text and conformance
scenarios. No new push hold (D14; Ticket 140 covers force-pushes to shared
branches and default-branch pushes).

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** `release-versioning`
is a `hybrid` skill. Its `goated`-tier scripts read the `Unreleased` section
and propose the bump its entries imply; finalize that section under a version
and date; and check the version fields the project lists against the tag. The
finalize step writes, as a dry run by default. Whether a change is breaking
stays judgment. Register the scripts with golden cases under Ticket 150's
rules, and name each script step and its fallback in the workflow.

## Recommended First Reads

- The parent spec: R1, R7, R8 and D1 to D14.
- `.local/guides/git-versioning-for-goated.md` if present (the maintainer's
  private explainer), or the spec alone.
- `skills/README.md` (schema, sections, reference declarations) and one
  recent new skill with its registry entry and fixtures.
- `skills/engineering/commit-message/SKILL.md` and
  `skills/engineering/resolving-merge-conflicts/SKILL.md`, for boundaries.
- `stack/enforcement-contract.md` (closeout items) and
  `tickets/140-a-hold-on-pushes-past-the-hard-limits.md`.
- In agent-skills (MIT, commit `e997ac5`): `git-workflow-and-versioning`,
  `shipping-and-launch` and `deprecation-and-migration`. Rewrite in GOATED's
  words.

## Acceptance Criteria

- [ ] The skill, its four references, registry entry, router entry and
      catalog lines exist, under the soft line cap.
- [ ] Fixtures show a breaking change chosen as major, a pushed tag never
      moved, the agent stopping before a push, a pushed mistake undone by
      revert, a rename shipped with a stub in a minor, and the branch-cleanup
      offer listing what goes.
- [ ] The changelog closeout item is in the contract with scenarios for
      holding, each clear way, and near misses (no `CHANGELOG.md`; no listed
      paths; a change outside them).
- [ ] Skill evaluation runs, or its plan and residual risk are recorded.
- [ ] No host-specific tool requirement, `.cursor/` path or private context.
- [ ] The three repo checks in `AGENTS.md` pass; the adapter's text fixture
      is regenerated and the skill-usage mod's tests run.
- [ ] The scripts are registered with golden cases, including a dry-run case
      for the finalize step (deterministic-skills R5).

## Expected Proof

- The repo checks, the new fixtures and conformance scenarios, and the
  evaluation record.

## Blocked By

- `tickets/150-script-foundation.md` (deterministic-skills spec R5).
- Merge note, not a blocker: merge after Pstack Ticket 131 if both are
  ready together, since both
  add a skill to the registry and catalogs.

## Scope Exclusions

- GOATED's own changelog, tags and standards entry: Ticket 144.
- Any adapter hold on tag pushes (D14).
