# Changelog

All notable changes to GOATED AI Skills are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the library uses
[semantic versioning](https://semver.org/) under the breaking definition in
`docs/agents/project-standards.md`: a removed skill, a renamed skill's stub
being removed, or a changed format that adapters or user configs read is
major; a behavior shift is minor.

The library carries one version across `skills/`, `stack/` and `adapters/`.
The skill-usage plugin under `adapters/claude-code/skill-usage/` keeps its own
version, which each release states.

## [Unreleased]

### Added

- `release-versioning`, an engineering skill for semantic versions, annotated
  tags, a Keep a Changelog file, and an ask before any push, with references
  for deprecation, recovery, branch cleanup, and deploying a live service.
- `deslop`, a productivity skill that removes AI writing tells from prose.
  `documentation-writer`, `pr-description`, `commit-message`, `handoff`,
  `retrospective` and `goated-prompt` name it as a soft dependency.
- Trust tiers (`trusted`, `balanced`, `guarded`) and the `autonomous`
  approval mode in the shared policy, read from a user-level trust config at
  `~/.goated/trust.yaml` (or `GOATED_TRUST_CONFIG`) that a project file may
  only tighten. Its schema is `stack/schemas/trust-config.schema.json`.
- A strict gate in the enforcement core that holds a force-push to a shared
  branch and a push to a protected branch, at every tier.
- Script steps: every registered skill has a `kind`, and skills with scripts
  list them in the registry with golden cases. `spec-to-tickets` gains
  read-only scripts that check tickets, compute the ready frontier across
  order files, and report dependency cycles.

### Changed

- The registry schema moves to `schema_version` 1.1.0 and requires a `kind`
  on each skill. The enforcement core still reads a registry without it. A
  registry you maintain yourself and validate against the schema needs a
  `kind` per skill: `judgment` unless the skill runs scripts.
- `software-design-principles` adds idempotent operations, one-change
  migrations (with expand and contract for stored data and wire formats),
  illegal states made unrepresentable, and state machines over scattered
  conditionals. `writing-plans` and `code-refinement` apply them.
- `tdd` counts a test without RED evidence only once it has failed against
  the broken code it guards. `diagnose`, `verification-before-completion` and
  `retrospective` make proof able to fail and turn repeated failures into
  lasting checks.
- `subagent-driven-development` declares a race's selection rule before
  spawning and records a missing result as a gap, not a pass.
  `knowledge-retrieval` reads commit history and pull request discussion for
  questions about why something is built a certain way.
- The skill-usage pane shows how often skills load without a prompt, hook
  friction per writing turn, and a reordered Session tab. The plugin stays
  at version 0.2.0.

## [2.1.0] - 2026-11-30

The skill-usage plugin ships at version 0.2.0.

### Added

- Skills: `pr-description`, `retrospective`, `software-design-principles`,
  `setup-scribe`, `resolving-merge-conflicts`, and
  `source-grounded-research`, for 40 registered skills.
- The router's one-line `goated-route:` and `goated-skip:` lines, so a route
  and a dropped gate are visible in a call or a reply.
- An opt-in Claude Code adapter under `adapters/claude-code/` with routing,
  action, and closeout gates, and the skill-usage plugin that shows which
  skills load and which holds fire.
- A harness-neutral enforcement core under `adapters/core/`, an example
  adapter, and `adapters/writing-an-adapter.md`.
- `stack/enforcement-contract.md`, the event model schema
  `stack/schemas/enforcement-event-model.schema.json`, and the usage-log
  schema `stack/schemas/usage-log.schema.json`.
- Registry fields `references` and `reference_patterns`, which say when a
  skill's reference must be read, and the `reproducibility-impact` route
  signal.
- A spawn-brief mode in `handoff`, and safe wide-refactor slicing in
  `spec-to-tickets`.

### Changed

- Every skill was pruned to a leaner body, and skill descriptions name the
  moments an agent meets rather than only user phrasing.
- The work envelope's stable core is goal, scope, action reach, and next
  action; other fields are filled only when they change routing, approval,
  proof, or resumability.

## [2.0.0] - 2026-07-25

The first V2 release, accepted in `docs/v2-acceptance-report.md`.

### Added

- The integrated stack: the shared policy `stack/AGENTS.md`, the registry
  `stack/goated-stack.yaml` and its schema, route signals, and the work
  envelope and evidence entry templates.
- 34 registered skills across `agent-workflows`, `engineering`, and
  `productivity`, each with a standalone fallback.
- Focused and end-to-end fixtures for routing, onboarding, clarification,
  planning, architecture, behavior proof, review, and verification.

[Unreleased]: https://github.com/ZakkFromSource/goated-ai-skills/compare/v2.1.0...HEAD
[2.1.0]: https://github.com/ZakkFromSource/goated-ai-skills/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/ZakkFromSource/goated-ai-skills/compare/v1-baseline...v2.0.0
