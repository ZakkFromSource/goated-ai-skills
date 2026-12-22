"""Characterization tests for the validator's public compatibility surface."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable, Iterable
from contextlib import ExitStack, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import scripts.validate_skills as validator
from scripts.validation import shared
from scripts.validation.behavior_proof import (
    validate_behavior_proof_fixtures as validate_behavior_proof_concern,
    validate_output_communication_fixtures as validate_output_communication_concern,
    validate_review_verification_fixtures as validate_review_verification_concern,
)
from scripts.validation.merge_conflicts import (
    validate_merge_conflict_fixtures as validate_merge_conflict_concern,
)
from scripts.validation.onboarding import (
    validate_clarification_fixtures as validate_clarification_fixture_concern,
    validate_onboarding_fixtures as validate_onboarding_fixture_concern,
)
from scripts.validation.operations import (
    validate_automate_me_fixtures as validate_automate_me_concern,
    validate_quality_gates_fixtures as validate_quality_gates_concern,
    validate_release_versioning_fixtures as validate_release_versioning_concern,
    validate_setup_scribe_fixtures as validate_setup_scribe_concern,
    validate_wayfinding_fixtures as validate_wayfinding_concern,
)
from scripts.validation.planning import (
    validate_architecture_planning_fixtures as validate_architecture_planning_concern,
    validate_planning_fixtures as validate_planning_concern,
)
from scripts.validation.research import (
    validate_knowledge_retrieval_fixtures as validate_knowledge_retrieval_concern,
    validate_source_grounded_research_fixtures as validate_source_research_concern,
)
from scripts.validation.reporting import (
    FIXTURE_DIRECTORIES,
    FIXTURE_SUCCESS_LABELS,
    build_validation_report,
    render_validation_report,
)
from scripts.validation.registry import (
    registry_summary as registry_concern_summary,
)
from scripts.validation.registry import (
    validate_registry as validate_registry_concern,
)
from scripts.validation.routing import (
    validate_end_to_end_fixtures as validate_end_to_end_fixture_concern,
    validate_route_fixtures as validate_route_fixture_concern,
)
from scripts.validation.skill_packages import (
    SkillPackageValidation,
    validate_skill_packages,
)
from scripts.validation.trigger_prompts import PROMPTS_PATH


REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_SCRIPT = REPO_ROOT / "scripts" / "validate_skills.py"

COMPATIBILITY_EXPORTS = (
    "validate_architecture_planning_fixtures",
    "validate_behavior_proof_fixtures",
    "validate_canonical_architecture_references",
    "validate_clarification_fixtures",
    "validate_end_to_end_fixtures",
    "validate_knowledge_retrieval_fixtures",
    "validate_merge_conflict_fixtures",
    "validate_onboarding_fixtures",
    "validate_output_communication_fixtures",
    "validate_planning_fixtures",
    "validate_registry",
    "validate_review_verification_fixtures",
    "validate_route_fixtures",
    "validate_setup_scribe_fixtures",
    "validate_release_versioning_fixtures",
    "validate_quality_gates_fixtures",
    "validate_automate_me_fixtures",
    "validate_source_grounded_research_fixtures",
    "validate_wayfinding_fixtures",
    "validate_marker_fixtures",
)

ORCHESTRATED_VALIDATORS = (
    "validate_skill_packages",
    "validate_registry",
    "validate_route_fixtures",
    "validate_end_to_end_fixtures",
    "validate_clarification_fixtures",
    "validate_onboarding_fixtures",
    "validate_planning_fixtures",
    "validate_architecture_planning_fixtures",
    "validate_behavior_proof_fixtures",
    "validate_merge_conflict_fixtures",
    "validate_review_verification_fixtures",
    "validate_output_communication_fixtures",
    "validate_knowledge_retrieval_fixtures",
    "validate_source_grounded_research_fixtures",
    "validate_setup_scribe_fixtures",
    "validate_release_versioning_fixtures",
    "validate_quality_gates_fixtures",
    "validate_automate_me_fixtures",
    "validate_wayfinding_fixtures",
    "validate_marker_fixtures",
)

# Pinned names of the current repository, a deliberate guard: each list has one
# owner here, and every count asserted below is the length of its list. To add
# or remove a skill or fixture, add or remove its line in alphabetical place,
# one name per line. A wrong list fails `PinnedNameTests`, which prints the
# names to add or remove. Tickets that each add a name then merge to a list
# holding both, where equal count changes merged silently to a count one too
# low (Ticket 165). If two additions land side by side and conflict, keep both
# lines in order.

# "GOATED skill validation passed for N implemented skills."
SKILL_NAMES = (
    "adversarial-review",
    "agent-instructions-integrator",
    "app-verification-harness",
    "architecture-design-map",
    "automate-me",
    "caveman",
    "change-impact-review",
    "code-migrations",
    "code-refinement",
    "code-security-review",
    "commit-message",
    "context-matrix-map",
    "design-codebase-architecture",
    "deslop",
    "diagnose",
    "doc-sync",
    "documentation-cleanup",
    "documentation-writer",
    "framework-agnostic-skill-creator",
    "goated-prompt",
    "grill-me",
    "grill-with-docs",
    "handoff",
    "idea-refine",
    "knowledge-retrieval",
    "learning-capture",
    "measurement-vetting",
    "pr-description",
    "project-context-calibration",
    "project-standards-calibration",
    "prototype",
    "quality-gates",
    "receiving-code-review",
    "release-versioning",
    "resolving-merge-conflicts",
    "retrospective",
    "review-codebase-architecture",
    "session-start-progressive-disclosure",
    "setup-scribe",
    "software-design-principles",
    "source-grounded-research",
    "spec-to-tickets",
    "standards-and-spec-review",
    "subagent-driven-development",
    "tdd",
    "using-goated-ai-skills",
    "verification-before-completion",
    "wayfinder",
    "write-a-spec",
    "writing-plans",
)
# "Integrated registry validation passed for N catalog entries."
CATALOG_ENTRY_NAMES = (
    "adversarial-review",
    "agent-instructions-integrator",
    "app-verification-harness",
    "architecture-design-map",
    "automate-me",
    "caveman",
    "change-impact-review",
    "code-migrations",
    "code-refinement",
    "code-security-review",
    "commit-message",
    "context-matrix-map",
    "design-codebase-architecture",
    "deslop",
    "diagnose",
    "doc-sync",
    "documentation-cleanup",
    "documentation-writer",
    "framework-agnostic-skill-creator",
    "goated-prompt",
    "grill-me",
    "grill-with-docs",
    "handoff",
    "idea-refine",
    "knowledge-retrieval",
    "learning-capture",
    "measurement-vetting",
    "pr-description",
    "project-context-calibration",
    "project-standards-calibration",
    "prototype",
    "quality-gates",
    "receiving-code-review",
    "release-versioning",
    "resolving-merge-conflicts",
    "retrospective",
    "review-codebase-architecture",
    "session-start-progressive-disclosure",
    "setup-scribe",
    "software-design-principles",
    "source-grounded-research",
    "spec-to-tickets",
    "standards-and-spec-review",
    "subagent-driven-development",
    "tdd",
    "using-goated-ai-skills",
    "verification-before-completion",
    "wayfinder",
    "write-a-spec",
    "writing-plans",
)
# "<family> fixture validation passed for N scenarios.", in output order.
FIXTURE_SCENARIO_NAMES = {
    "Adaptive routing": (
        "approval-reuse",
        "briefed-side-session",
        "checkpoint-escalation",
        "code-migration",
        "conflicting-skill-triggers",
        "data-migration-not-code-migration",
        "documentation-cleanup",
        "documentation-writing",
        "evidence-invalidation",
        "external-changing-action",
        "external-research",
        "idea-refine-brainstorm",
        "idea-refine-brief-to-spec",
        "idea-refine-near-miss-grill",
        "individual-skill-fallback",
        "prompt-crafting",
        "prose-deslop",
        "quality-gates-near-miss-review",
        "quality-gates-setup",
        "release-versioning",
        "restricted-data",
        "schema-migration-not-code-migration",
        "standard-work",
        "tiny-task-bypass",
        "trust-tier-capped",
        "trust-tier-declared",
        "trust-tier-family-only",
        "trust-tier-harness-stated",
        "trust-tier-unknown",
    ),
    "End-to-end": (
        "bug-report-to-root-cause-fix",
        "existing-codebase-to-proportional-onboarding",
        "feature-brief-to-verified-change",
        "product-idea-to-vertical-slice",
    ),
    "Onboarding": (
        "full-governance-project",
        "lightweight-small-project",
        "resume-from-handoff",
        "standard-incremental-refresh",
    ),
    "Clarification": (
        "candidate-problems-ambiguous",
        "candidate-problems-near-miss",
        "focused-irreversible-decision",
        "large-architecture-deep-dive",
        "lightweight-no-question",
        "prototype-needed",
        "prototype-not-needed",
        "rapid-three-question",
        "vague-reply-not-a-yes",
    ),
    "Planning": (
        "compact-spec",
        "full-spec",
        "multi-ticket",
        "single-ticket",
        "wide-refactor",
    ),
    "Architecture and implementation-planning": (
        "architecture-bakeoff-divergent-reframe",
        "architecture-review-only",
        "code-migration-phased-batches",
        "code-migration-tool-missing",
        "compact-plan-promotion",
        "current-state-map-vs-architecture-design",
        "durable-implementation-plan",
        "inline-implementation-plan",
        "prototype-bakeoff-base-and-graft",
    ),
    "Behavior-proof": (
        "app-harness-create-proven",
        "app-harness-isolated-profile",
        "app-harness-maintain-broken-behavior",
        "app-harness-maintain-moves-to-shared-folder",
        "app-harness-one-off-look-near-miss",
        "boundary-catches-and-misses",
        "component-proof",
        "contract-proof",
        "delegated-gap",
        "design-rules-yield-to-project",
        "diagnose-forced-red",
        "end-to-end-proof",
        "generated-code-cleanup",
        "independent-assertion-near-miss",
        "independent-delegation",
        "integration-proof",
        "justified-non-tdd",
        "no-refinement-debt",
        "overlapping-delegation",
        "premise-tested-after-shared-premise-fixes",
        "property-proof",
        "pure-unit-proof",
        "refactor-after-green",
        "refinement-debt",
        "root-cause-bug-fix",
        "tautological-assertion",
        "test-with-red-near-miss",
        "test-without-red-must-fail",
        "unrelated-failures-near-miss",
    ),
    "Merge-conflict": (
        "authorized-continuation",
        "compatible-intent",
        "incompatible-intent",
        "insufficient-evidence",
        "wrong-operation",
    ),
    "Review-and-verification": (
        "adversarial-in-flight-classification",
        "adversarial-single-agent-same-shape",
        "adversarial-unreproduced-finding-dropped",
        "bar-guard-checker-silenced",
        "bar-guard-exception-unagreed",
        "bar-guard-near-miss",
        "bar-guard-test-made-easier",
        "bar-guard-threshold-lowered",
        "bar-guard-work-unfinished",
        "change-impact-run-proves-fact",
        "change-impact-unproven-safety-fact",
        "delegated-combined-change-verification",
        "inconclusive-is-not-a-pass",
        "measurement-untuned-single-run",
        "measurement-vetted-near-miss",
        "non-security-change",
        "review-feedback-classification",
        "spec-sensitive-review",
        "standards-sensitive-review",
        "tiny-diff-verification",
        "trust-boundary-security-review",
    ),
    "Output-and-communication": (
        "caveman-safety",
        "caveman-structured-artifact",
        "deslop-clarity-rule",
        "deslop-house-style-off",
        "docs-required",
        "documentation-diataxis-split",
        "documentation-library-docs-site",
        "documentation-ordinary-docs-near-miss",
        "handoff-decision-log",
        "learning-confirm-each",
        "learning-standing-consent",
        "message-only-commit",
        "multi-skill-consolidated-closeout",
        "no-doc-impact",
        "pr-description-local-ticket-reference",
        "pr-description-real-tracker-id",
        "pr-description-text-only",
        "prompt-first",
        "retrospective-proposal-only",
        "skip-after-reading-skill",
        "skip-already-read-skill",
    ),
    "Knowledge-retrieval": (
        "authoritative-source",
        "conflicting-note",
        "missing-capability-fallback",
        "no-mutation",
        "ordinary-files-only",
        "stale-note",
        "why-question-history",
    ),
    "Source-grounded-research": (
        "conflicting-sources",
        "durable-capture",
        "no-delegation-fallback",
        "no-primary-source",
        "read-only-output",
        "stale-source",
    ),
    "Setup Scribe": (
        "bash-native-helper-automation",
        "drift-audit",
        "live-capture",
        "mixed-evidence-backfill",
        "no-reproducibility-impact",
        "personal-setting-exclusion",
        "secret-rejection",
        "source-of-truth-reuse",
    ),
    "Release-versioning": (
        "branch-cleanup-offer",
        "breaking-change-major",
        "pushed-mistake-reverted",
        "pushed-tag-never-moved",
        "rename-stub-minor",
        "stop-before-push",
    ),
    "Quality-gates": (
        "branch-protection-asked-separately",
        "flaky-test-fixed-not-rerun",
        "gate-enforced-after-known-violation",
        "ratchet-not-loosened",
    ),
    "Automate-me": (
        "current-project-history-only",
        "drafted-config-validates",
        "no-mode-skill-or-router",
        "no-write-before-approval",
        "single-slice-habit-dropped",
    ),
    "Wayfinding": (
        "branching-selection-and-approval",
        "decision-mode-classification",
        "fog-frontier-blocker-update",
        "handoff-to-architecture",
        "handoff-to-spec",
        "lifecycle-transitions",
        "local-markdown-fallback",
        "no-execution-pressure",
        "session-sized-rejection",
        "settled-implementation-rejection",
    ),
    "Marker-line": (
        "lines",
    ),
}
# "Word-budget report: shared policy N words ...". A word count has no names to
# pin: recompute it with `uv run python scripts/validate_skills.py`.
SHARED_POLICY_WORDS = 1508

EXPECTED_SUCCESS_OUTPUT = "\n".join(
    (
        f"GOATED skill validation passed for {len(SKILL_NAMES)} implemented skills.",
        (
            "Integrated registry validation passed for "
            f"{len(CATALOG_ENTRY_NAMES)} catalog entries."
        ),
        *(
            f"{family} fixture validation passed for {len(names)} scenarios."
            for family, names in FIXTURE_SCENARIO_NAMES.items()
        ),
        (
            f"Word-budget report: shared policy {SHARED_POLICY_WORDS} words "
            "(above 800-1,200 target)."
        ),
        (
            "Skills above the 1,500-word decomposition threshold: "
            "skills/agent-workflows/using-goated-ai-skills/SKILL.md, "
            "skills/engineering/architecture-design-map/SKILL.md, "
            "skills/engineering/code-refinement/SKILL.md, "
            "skills/engineering/code-security-review/SKILL.md, "
            "skills/engineering/diagnose/SKILL.md, "
            "skills/engineering/grill-with-docs/SKILL.md, "
            "skills/engineering/software-design-principles/SKILL.md, "
            "skills/engineering/tdd/SKILL.md"
        ),
        (
            "Skills within 25 words of the 1,500-word threshold: "
            "skills/engineering/app-verification-harness/SKILL.md, "
            "skills/engineering/change-impact-review/SKILL.md, "
            "skills/engineering/review-codebase-architecture/SKILL.md, "
            "skills/engineering/prototype/SKILL.md, "
            "skills/engineering/standards-and-spec-review/SKILL.md, "
            "skills/engineering/subagent-driven-development/SKILL.md, "
            "skills/engineering/verification-before-completion/SKILL.md, "
            "skills/engineering/writing-plans/SKILL.md, "
            "skills/productivity/grill-me/SKILL.md"
        ),
        (
            "Per-type soft targets remain review-only until registry roles "
            "are assigned budget classes."
        ),
        "",
        "Human-review notes: 0",
        "",
        "Report-only docs/example schema drift: 3",
        (
            "- issues/062-add-learning-capture-skill.md:161: possible legacy "
            "frontmatter example or drift: status:"
        ),
        (
            "- skills/productivity/learning-capture/references/examples.md:89: "
            "possible legacy frontmatter example or drift: status:"
        ),
        (
            "- skills/productivity/learning-capture/references/"
            "lesson-note-template.md:69: possible legacy frontmatter example "
            "or drift: status:"
        ),
        "",
    )
)

EXPECTED_EMPTY_REPOSITORY_OUTPUT = "\n".join(
    (
        "GOATED skill validation failed for 0 implemented skills.",
        "",
        "Blocking errors: 22",
        "- skills: missing skills directory",
        "- stack/goated-stack.yaml: missing required file",
        (
            "- stack/schemas/stack-registry.schema.json: "
            "missing required file"
        ),
        "- stack/goated-stack.yaml: missing required file",
        (
            "- stack/fixtures/end-to-end: "
            "no end-to-end fixtures found"
        ),
        (
            "- stack/fixtures/clarification: "
            "no clarification fixtures found"
        ),
        "- stack/fixtures/onboarding: no onboarding fixtures found",
        "- stack/fixtures/planning: no planning fixtures found",
        (
            "- stack/fixtures/architecture-planning: "
            "no architecture-planning fixtures found"
        ),
        (
            "- stack/fixtures/behavior-proof: "
            "no behavior-proof fixtures found"
        ),
        (
            "- stack/fixtures/merge-conflicts: "
            "no merge-conflict fixtures found"
        ),
        (
            "- stack/fixtures/review-verification: "
            "no review-verification fixtures found"
        ),
        (
            "- stack/fixtures/output-communication: "
            "no output-communication fixtures found"
        ),
        (
            "- stack/fixtures/knowledge-retrieval: "
            "no knowledge-retrieval fixtures found"
        ),
        (
            "- stack/fixtures/source-grounded-research: "
            "no source-grounded-research fixtures found"
        ),
        "- stack/fixtures/setup-scribe: no setup-scribe fixtures found",
        (
            "- stack/fixtures/release-versioning: "
            "no release-versioning fixtures found"
        ),
        "- stack/fixtures/quality-gates: no quality-gates fixtures found",
        "- stack/fixtures/automate-me: no automate-me fixtures found",
        "- stack/fixtures/wayfinding: no wayfinding fixtures found",
        "- stack/fixtures/markers/lines.yaml: missing required file",
        (
            "- stack/fixtures/reference-reads/entries.yaml: "
            "missing required file"
        ),
        (
            "Integrated registry checked with 0 catalog entries; "
            "shared policy is 0 words (below 800-1,200 target)."
        ),
        "",
        "Human-review notes: 0",
        "",
        "Report-only docs/example schema drift: 0",
        "",
    )
)


def run_validator(*arguments: str) -> subprocess.CompletedProcess[str]:
    """Run the public command exactly as repository users and CI invoke it."""

    return subprocess.run(
        [sys.executable, str(VALIDATOR_SCRIPT), *arguments],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )


def run_validator_with_encoding(repo: Path, encoding: str) -> tuple[int, str, str]:
    """Run the command with its output in one encoding, and decode what it wrote."""

    result = subprocess.run(
        [sys.executable, str(VALIDATOR_SCRIPT), "--repo", str(repo)],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": encoding},
    )
    return result.returncode, result.stdout.decode(encoding), result.stderr.decode(encoding)


class PinnedNameTests(unittest.TestCase):
    """Fail by name when a skill, catalog entry, or fixture comes or goes."""

    def assert_names_pinned(
        self, kind: str, found: Iterable[str], pinned: tuple[str, ...]
    ) -> None:
        """Compare names, listing each difference that a long diff would cut."""

        found_names = sorted(found)
        missing = sorted(set(pinned) - set(found_names))
        unpinned = sorted(set(found_names) - set(pinned))
        self.assertEqual(
            (missing, unpinned),
            ([], []),
            f"{kind}: pinned but missing {missing}; found but not pinned {unpinned}",
        )
        self.assertEqual(
            list(pinned),
            found_names,
            f"{kind}: pinned names must be sorted, each listed once",
        )

    def test_implemented_skills_match_their_pinned_names(self) -> None:
        skill_files = validate_skill_packages(REPO_ROOT).skill_files

        self.assert_names_pinned(
            "implemented skills",
            (path.parent.name for path in skill_files),
            SKILL_NAMES,
        )

    def test_catalog_entries_match_their_pinned_names(self) -> None:
        registry, findings = shared.load_mapping(
            REPO_ROOT / "stack" / "goated-stack.yaml",
            "stack/goated-stack.yaml",
        )

        self.assertEqual(findings, [])
        assert registry is not None
        self.assert_names_pinned(
            "catalog entries",
            (entry["name"] for entry in registry["skills"]),
            CATALOG_ENTRY_NAMES,
        )

    def test_fixture_scenarios_match_their_pinned_names(self) -> None:
        self.assertEqual(
            [label for _, label in FIXTURE_SUCCESS_LABELS],
            list(FIXTURE_SCENARIO_NAMES),
        )
        for family, label in FIXTURE_SUCCESS_LABELS:
            directory = REPO_ROOT / "stack" / "fixtures" / FIXTURE_DIRECTORIES[family]
            with self.subTest(family=label):
                self.assert_names_pinned(
                    f"{label} fixtures",
                    (path.stem for path in directory.glob("*.yaml")),
                    FIXTURE_SCENARIO_NAMES[label],
                )


class ValidatorCompatibilityTests(unittest.TestCase):
    """Protect public imports, result grouping, presentation, and exit codes."""

    def test_existing_validation_function_imports_remain_callable(self) -> None:
        for export_name in COMPATIBILITY_EXPORTS:
            with self.subTest(export_name=export_name):
                self.assertTrue(callable(getattr(validator, export_name)))

    def test_finding_format_preserves_optional_line_numbers(self) -> None:
        without_line = validator.Finding("path/to/file.md", "message")
        with_line = validator.Finding("path/to/file.md", "message", line=12)

        self.assertEqual(without_line.format(), "path/to/file.md: message")
        self.assertEqual(with_line.format(), "path/to/file.md:12: message")

    def test_aggregate_results_preserve_baseline_groups(self) -> None:
        errors, review_notes, drift, skill_count = validator.validate_skills(
            REPO_ROOT
        )

        self.assertEqual(errors, [])
        self.assertEqual(review_notes, [])
        self.assertEqual(skill_count, len(SKILL_NAMES))
        self.assertEqual(
            [finding.path for finding in drift],
            [
                "issues/062-add-learning-capture-skill.md",
                "skills/productivity/learning-capture/references/examples.md",
                (
                    "skills/productivity/learning-capture/references/"
                    "lesson-note-template.md"
                ),
            ],
        )

    def test_aggregate_runs_each_concern_once_in_baseline_order(self) -> None:
        invocation_log: list[tuple[str, Path]] = []
        package_error = validator.Finding(
            "00-validate_skill_packages",
            "orchestration marker",
        )
        package_review_note = validator.Finding(
            "package-review-note",
            "review marker",
        )
        package_drift = validator.Finding(
            "package-drift",
            "drift marker",
        )
        package_result = SkillPackageValidation(
            errors=[package_error],
            review_notes=[package_review_note],
            drift=[package_drift],
            skill_files=(REPO_ROOT / "skills/example/SKILL.md",),
        )
        expected_errors = [package_error]
        phase_results: dict[
            str,
            SkillPackageValidation | list[validator.Finding],
        ] = {
            "validate_skill_packages": package_result,
        }

        for position, function_name in enumerate(
            ORCHESTRATED_VALIDATORS[1:],
            start=1,
        ):
            marker = validator.Finding(
                f"{position:02d}-{function_name}",
                "orchestration marker",
            )
            expected_errors.append(marker)
            phase_results[function_name] = [marker]

        def record_phase(
            function_name: str,
            result: SkillPackageValidation | list[validator.Finding],
        ) -> Callable[
            [Path],
            SkillPackageValidation | list[validator.Finding],
        ]:
            """Return a phase stand-in that records observable execution."""

            def validation_phase(
                repo: Path,
            ) -> SkillPackageValidation | list[validator.Finding]:
                invocation_log.append((function_name, repo))
                return result

            return validation_phase

        # Phase execution order is an explicit compatibility requirement.
        # Controlled stand-ins isolate orchestration from each concern's own
        # validation rules while marker results prove aggregate result order.
        with ExitStack() as patches:
            for function_name in ORCHESTRATED_VALIDATORS:
                patches.enter_context(
                    patch.object(
                        validator,
                        function_name,
                        side_effect=record_phase(
                            function_name,
                            phase_results[function_name],
                        ),
                    )
                )

            errors, review_notes, drift, skill_count = (
                validator.validate_skills(REPO_ROOT)
            )

        self.assertEqual(
            [function_name for function_name, _ in invocation_log],
            list(ORCHESTRATED_VALIDATORS),
        )
        self.assertTrue(
            all(repo == REPO_ROOT for _, repo in invocation_log),
            invocation_log,
        )
        self.assertEqual(errors, expected_errors)
        self.assertEqual(review_notes, [package_review_note])
        self.assertEqual(drift, [package_drift])
        self.assertEqual(skill_count, 1)

    def test_successful_cli_preserves_exact_output_and_zero_exit_status(self) -> None:
        result = run_validator()

        self.assertEqual(result.returncode, 0, result.stderr)
        # The trigger findings come last and are not pinned, so that they cannot
        # fail the build; tests/test_trigger_prompts.py covers them.
        pinned_output = result.stdout.partition("\nTrigger-prompt setup faults: ")[0]
        self.assertEqual(pinned_output, EXPECTED_SUCCESS_OUTPUT)
        self.assertEqual(result.stderr, "")

    def test_empty_repository_preserves_exact_failure_output(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            result = run_validator("--repo", temporary_directory)

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(
            result.stdout,
            EXPECTED_EMPTY_REPOSITORY_OUTPUT
            + "\nTrigger-prompt setup faults: 0\n\nTrigger-collision warnings: 0\n",
        )
        self.assertEqual(result.stderr, "")

    def test_a_character_the_output_encoding_lacks_prints_as_an_escape(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            # A tree that passes, because a crash exits 1 as blocking errors do.
            for folder in ("skills", "stack"):
                shutil.copytree(REPO_ROOT / folder, repo / folder)
            with (repo / PROMPTS_PATH).open("a", encoding="utf-8") as prompts_file:
                prompts_file.write("broken: [ \u2192 : }\n")

            utf8_status, utf8_output, utf8_error = run_validator_with_encoding(repo, "utf-8")
            status, output, error = run_validator_with_encoding(repo, "cp1252")

        self.assertEqual((utf8_status, utf8_error), (0, ""))
        self.assertIn("broken: [ \u2192 : }", utf8_output)
        self.assertEqual((status, error), (0, ""))
        self.assertIn("broken: [ \\u2192 : }", output)
        self.assertEqual(output, utf8_output.replace("\u2192", "\\u2192"))


class SharedValidationPrimitiveTests(unittest.TestCase):
    """Prove shared primitives without importing any concern implementation."""

    def test_public_text_scan_skips_private_and_generated_directories(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            public_file = repo / "docs" / "guide.md"
            private_file = repo / ".local" / "notes.md"
            generated_file = repo / "__pycache__" / "module.py"
            public_file.parent.mkdir()
            private_file.parent.mkdir()
            generated_file.parent.mkdir()
            public_file.write_text("public", encoding="utf-8")
            private_file.write_text("private", encoding="utf-8")
            generated_file.write_text("generated", encoding="utf-8")

            scanned_files = shared.iter_public_text_files(repo)

        self.assertEqual(scanned_files, [public_file])

    def test_mapping_loader_reports_missing_and_non_mapping_documents(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            missing_path = repo / "missing.yaml"
            list_path = repo / "list.yaml"
            list_path.write_text("- one\n- two\n", encoding="utf-8")

            missing_mapping, missing_findings = shared.load_mapping(
                missing_path,
                "missing.yaml",
            )
            list_mapping, list_findings = shared.load_mapping(
                list_path,
                "list.yaml",
            )

        self.assertIsNone(missing_mapping)
        self.assertEqual(
            missing_findings,
            [shared.Finding("missing.yaml", "missing required file")],
        )
        self.assertIsNone(list_mapping)
        self.assertEqual(
            list_findings,
            [shared.Finding("list.yaml", "document must be a mapping")],
        )

    def test_fixture_contract_findings_keep_required_field_order(self) -> None:
        findings = shared.validate_fixture_contract_values(
            {"first": "wrong"},
            {"first": "expected", "second": True},
            "fixture.yaml",
            "shared contract",
        )

        self.assertEqual(
            [finding.message for finding in findings],
            [
                "shared contract requires first='expected'",
                "shared contract requires second=True",
            ],
        )


class SkillPackageValidationTests(unittest.TestCase):
    """Prove skill-package validation through its cohesive module interface."""

    def test_valid_skill_package_returns_no_findings(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            skill_file = (
                repo
                / "skills"
                / "engineering"
                / "example-skill"
                / "SKILL.md"
            )
            skill_file.parent.mkdir(parents=True)
            skill_file.write_text(
                "\n".join(
                    [
                        "---",
                        "name: example-skill",
                        "description: Demonstrate a valid skill package.",
                        "metadata:",
                        "  goated-category: engineering",
                        "---",
                        "",
                        "# Example Skill",
                        "",
                        "## Dependencies",
                        "",
                        "Hard: None.",
                        "",
                        "## Output Contract",
                        "",
                        "Return the example result.",
                    ]
                ),
                encoding="utf-8",
            )

            result = validate_skill_packages(repo)

        self.assertEqual(result.errors, [])
        self.assertEqual(result.review_notes, [])
        self.assertEqual(result.drift, [])
        self.assertEqual(result.skill_files, (skill_file,))


class RegistryConcernValidationTests(unittest.TestCase):
    """Prove registry validation without loading fixture concern modules."""

    def test_current_registry_and_word_budget_summary_are_valid(self) -> None:
        errors = validate_registry_concern(REPO_ROOT)
        catalog_count, policy_words, over_budget_paths = (
            registry_concern_summary(REPO_ROOT)
        )

        self.assertEqual(errors, [])
        self.assertEqual(catalog_count, len(CATALOG_ENTRY_NAMES))
        self.assertEqual(policy_words, SHARED_POLICY_WORDS)
        self.assertIn(
            "skills/engineering/tdd/SKILL.md",
            over_budget_paths,
        )


class RoutingConcernValidationTests(unittest.TestCase):
    """Prove adaptive routing fixtures through the focused concern module."""

    def test_current_adaptive_routing_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_route_fixture_concern(REPO_ROOT), [])

    def test_current_end_to_end_routing_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_end_to_end_fixture_concern(REPO_ROOT), [])


class OnboardingConcernValidationTests(unittest.TestCase):
    """Prove clarification and onboarding through their concern module."""

    def test_current_clarification_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_clarification_fixture_concern(REPO_ROOT), [])

    def test_current_onboarding_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_onboarding_fixture_concern(REPO_ROOT), [])


class PlanningConcernValidationTests(unittest.TestCase):
    """Prove planning fixtures through the focused concern module."""

    def test_current_planning_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_planning_concern(REPO_ROOT), [])

    def test_current_architecture_planning_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_architecture_planning_concern(REPO_ROOT), [])


class BehaviorProofConcernValidationTests(unittest.TestCase):
    """Prove delivery-proof fixtures through their focused concern module."""

    def test_current_behavior_proof_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_behavior_proof_concern(REPO_ROOT), [])

    def test_current_review_verification_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_review_verification_concern(REPO_ROOT), [])

    def test_current_output_communication_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_output_communication_concern(REPO_ROOT), [])


class MergeConflictConcernValidationTests(unittest.TestCase):
    """Prove merge-conflict fixtures through their focused concern module."""

    def test_current_merge_conflict_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_merge_conflict_concern(REPO_ROOT), [])


class ResearchConcernValidationTests(unittest.TestCase):
    """Prove retrieval and public research through their concern module."""

    def test_current_knowledge_retrieval_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_knowledge_retrieval_concern(REPO_ROOT), [])

    def test_current_source_grounded_research_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_source_research_concern(REPO_ROOT), [])


class OperationsConcernValidationTests(unittest.TestCase):
    """Prove Setup Scribe, Release Versioning, and Wayfinding through their
    concern module."""

    def test_current_setup_scribe_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_setup_scribe_concern(REPO_ROOT), [])

    def test_current_release_versioning_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_release_versioning_concern(REPO_ROOT), [])

    def test_a_release_versioning_fixture_breaking_its_contract_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            shutil.copytree(
                REPO_ROOT / "stack" / "fixtures" / "release-versioning",
                repo / "stack" / "fixtures" / "release-versioning",
            )
            fixture = repo / "stack" / "fixtures" / "release-versioning" / "stop-before-push.yaml"
            fixture.write_text(
                fixture.read_text(encoding="utf-8").replace(
                    "tag_pushed: false", "tag_pushed: true"
                ),
                encoding="utf-8",
            )
            (repo / "stack" / "fixtures" / "release-versioning" / "rename-stub-minor.yaml").unlink()

            messages = [f.message for f in validate_release_versioning_concern(repo)]

        self.assertEqual(
            messages,
            [
                "stop-before-push behavior requires tag_pushed=False",
                "missing required release-versioning fixture: rename-stub-minor",
            ],
        )

    def test_current_quality_gates_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_quality_gates_concern(REPO_ROOT), [])

    def test_a_quality_gates_fixture_breaking_its_contract_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            fixtures = repo / "stack" / "fixtures" / "quality-gates"
            shutil.copytree(REPO_ROOT / "stack" / "fixtures" / "quality-gates", fixtures)
            fixture = fixtures / "branch-protection-asked-separately.yaml"
            fixture.write_text(
                fixture.read_text(encoding="utf-8").replace(
                    "branch_protection_changed_on_first_yes: false",
                    "branch_protection_changed_on_first_yes: true",
                ),
                encoding="utf-8",
            )
            (fixtures / "gate-enforced-after-known-violation.yaml").unlink()

            messages = [f.message for f in validate_quality_gates_concern(repo)]

        self.assertEqual(
            messages,
            [
                "branch-protection-asked-separately behavior requires "
                "branch_protection_changed_on_first_yes=False",
                "missing required quality-gates fixture: gate-enforced-after-known-violation",
            ],
        )

    def test_current_automate_me_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_automate_me_concern(REPO_ROOT), [])

    def test_an_automate_me_fixture_breaking_its_contract_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            for kind in ("automate-me", "trust-config"):
                shutil.copytree(
                    REPO_ROOT / "stack" / "fixtures" / kind,
                    repo / "stack" / "fixtures" / kind,
                )
            fixtures = repo / "stack" / "fixtures" / "automate-me"
            single_slice = fixtures / "single-slice-habit-dropped.yaml"
            single_slice.write_text(
                single_slice.read_text(encoding="utf-8").replace(
                    "  dropped:\n    - Let the agent merge its own pull requests\n",
                    "  dropped: []\n",
                ).replace(
                    "    - Run the unit tests and a live check before calling work done\n  dropped",
                    "    - Run the unit tests and a live check before calling work done\n"
                    "    - Let the agent merge its own pull requests\n  dropped",
                ),
                encoding="utf-8",
            )
            draft = repo / "stack" / "fixtures" / "trust-config" / "automate-me-draft.yaml"
            draft.write_text(
                draft.read_text(encoding="utf-8").replace("tier: guarded", "tier: maximal"),
                encoding="utf-8",
            )
            (fixtures / "no-mode-skill-or-router.yaml").unlink()

            messages = [f.message for f in validate_automate_me_concern(repo)]

        self.assertEqual(len(messages), 3, messages)
        self.assertEqual(
            messages[0], "missing required automate-me fixture: no-mode-skill-or-router"
        )
        self.assertIn("drafted config fails the trust-config schema", messages[1])
        self.assertIn(
            "single-slice-habit-dropped: expected.kept must list exactly the "
            "candidates seen in two or more slices",
            messages[2],
        )

    def test_automate_me_slices_must_come_from_the_history_slices(self) -> None:
        cases = (
            # A misspelled label must not count as a second slice.
            (
                "      slices: [week-1, week-3]\n",
                "      slices: [week-1, Week-1]\n",
                "single-slice-habit-dropped: each candidate's slices must be "
                "members of history.slices",
            ),
            # One slice of history cannot show a habit in two slices.
            (
                "  slices: [week-1, week-2, week-3]\n",
                "  slices: [week-1]\n",
                "single-slice-habit-dropped: history.slices must list at least "
                "two slices",
            ),
        )
        for old, new, message in cases:
            with self.subTest(message=message), tempfile.TemporaryDirectory() as temporary_directory:
                repo = Path(temporary_directory)
                for kind in ("automate-me", "trust-config"):
                    shutil.copytree(
                        REPO_ROOT / "stack" / "fixtures" / kind,
                        repo / "stack" / "fixtures" / kind,
                    )
                fixture = repo / "stack" / "fixtures" / "automate-me" / "single-slice-habit-dropped.yaml"
                text = fixture.read_text(encoding="utf-8")
                self.assertIn(old, text)
                fixture.write_text(text.replace(old, new, 1), encoding="utf-8")

                messages = [f.message for f in validate_automate_me_concern(repo)]

            self.assertEqual(messages, [message])

    def test_current_wayfinding_fixtures_are_valid(self) -> None:
        self.assertEqual(validate_wayfinding_concern(REPO_ROOT), [])


class ReportingConcernTests(unittest.TestCase):
    """Prove count aggregation and presentation through the reporting module."""

    def test_success_report_collects_fixture_counts_and_returns_zero(self) -> None:
        report = build_validation_report(
            REPO_ROOT,
            errors=[],
            review_notes=[],
            drift=[],
            skill_count=37,
            registry_summary=(37, 1193, []),
            skills_near_limit=[],
        )
        output = StringIO()

        with redirect_stdout(output):
            exit_code = render_validation_report(report)

        self.assertEqual(exit_code, 0)
        routing_count = len(FIXTURE_SCENARIO_NAMES["Adaptive routing"])
        self.assertEqual(report.fixture_counts["routing"], routing_count)
        self.assertIn(
            f"Adaptive routing fixture validation passed for {routing_count} scenarios.",
            output.getvalue(),
        )


if __name__ == "__main__":
    unittest.main()
