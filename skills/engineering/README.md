# Engineering

Skills in this category support target-project delivery: intent clarification, PRDs, prototyping, just-in-time implementation plans, TDD, review, security checks, documentation authoring, synchronization and cleanup, commit messages, architecture maps, architecture plans, and refactoring.

They should prefer observable behavior, source-grounded evidence, and clear closeout criteria.
Use `verification-before-completion` as the soft final evidence gate before claiming engineering work is complete, correct, review-ready, documentation-synced, or ready for the next lifecycle step.

## Implemented Skills

- `grill-with-docs` - pressure-tests important work against available docs and project facts.
- `write-a-spec` - turns unclear intent into a compact or full target-project spec.
- `spec-to-tickets` - breaks approved specs into local dependency-aware tickets and order files for multi-ticket sets.
- `writing-plans` - turns approved issues or scoped tasks into just-in-time executable implementation plans.
- `subagent-driven-development` - coordinates fresh implementer and reviewer agents while preserving main-agent ownership.
- `prototype` - creates local throwaway artifacts to answer one focused question.
- `diagnose` - investigates bugs, flakes, failures, and performance regressions through repro, hypotheses, instrumentation, and root-cause proof before fixes.
- `measurement-vetting` - vets a measured number before it is reported or acted on: names the limiter, checks tuning, physical limits, errors, alternating repeat runs, end-to-end relevance, and whether the work happened, then gives a verdict with its run count and spread; an optional loop keeps or reverts one change per measurement.
- `tdd` - guides behavior-first red, green, refactor work.
- `code-migrations` - moves code to a new API, library, or pattern, or applies a codemod, with scripts that count the sites a recipe matches, apply it as a dry run first, and confirm no old usage remains before the contract step.
- `code-refinement` - refines recently changed code after an explicit cleanup request or concrete refinement-debt finding while preserving behavior and avoiding unrelated churn.
- `software-design-principles` - supplies design rules, checklists, and a red-flag table for designing, changing, and reviewing code; defaults yield to project standards.
- `adversarial-review` - has reviewers try to break a change and keeps only findings the main agent reproduces by rerunning their commands; an in-flight mode doubts decisions before there is code.
- `receiving-code-review` - handles review feedback by classifying, verifying, routing, and fixing accepted items one at a time.
- `resolving-merge-conflicts` - resolves active Git conflicts from two-sided primary intent evidence while keeping semantic decisions and lifecycle actions under user control.
- `release-versioning` - cuts versioned releases: semantic versions with a recorded breaking definition, annotated tags never moved once pushed, a Keep a Changelog file filled with each change, and a stop before any push or hosted release.
- `quality-gates` - decides a project's bar, places each check by cost, writes checkers, check scripts, and CI config after one yes, counts a gate as enforced only after it fails on a known violation, holds measured values with ratchets, and speeds up slow test suites without losing what they catch.
- `source-grounded-research` - investigates current external questions through question-specific source hierarchies, cited findings, and optional convention-owned capture.
- `standards-and-spec-review` - reviews changes against project standards and originating specs.
- `code-security-review` - performs focused static security review of risky changes.
- `change-impact-review` - finds what a change can break outside its diff, such as stored data, wire formats, flags, and pinned libraries, and reports the one fact it is safe because of as proven or unproven.
- `app-verification-harness` - creates and maintains a project-local skill that launches the real app, checks its health, drives mapped features, captures evidence, and cleans up, counting it as a harness only after one full run.
- `documentation-writer` - creates or substantially revises source-grounded durable manuals, guides, runbooks, product docs, and AI-facing guide docs.
- `documentation-cleanup` - audits, tidies, consolidates, and optimizes docs trees and agent-facing docs through an audit-first, gated cleanup workflow.
- `doc-sync` - identifies and handles documentation drift.
- `verification-before-completion` - gates completion, correctness, readiness, and success claims on fresh evidence.
- `commit-message` - drafts concise commit commands from local diffs and evidence.
- `pr-description` - drafts a pull request description with summary, evidence, and merge risk.
- `architecture-design-map` - produces source-grounded architecture maps.
- `design-codebase-architecture` - prescribes source-grounded architecture before implementation.
- `review-codebase-architecture` - reviews source-grounded architecture improvement opportunities without redesigning or implementing them.
