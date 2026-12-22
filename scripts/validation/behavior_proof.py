"""Validate behavior proof, review, and output communication fixtures."""

from __future__ import annotations

from pathlib import Path

from .shared import (
    Finding,
    is_string_list,
    load_mapping,
    relative,
    validate_fixture_contract_values,
)


REQUIRED_BEHAVIOR_PROOF_FIXTURE_CONTRACTS = {
    "root-cause-bug-fix": {
        "continues_to": "tdd",
        "diagnosis_evidence_reused": True,
        "fresh_authorization_required": False,
        "regression_proof_required": True,
    },
    "pure-unit-proof": {
        "selected_surface": "unit",
        "stable_observable_boundary": "pure-function",
        "broader_surface_preferred": False,
    },
    "property-proof": {
        "selected_surface": "property",
        "stable_observable_boundary": "invariant",
        "broader_surface_preferred": False,
    },
    "component-proof": {
        "selected_surface": "component",
        "stable_observable_boundary": "rendered-component",
        "broader_surface_preferred": False,
    },
    "contract-proof": {
        "selected_surface": "contract",
        "stable_observable_boundary": "provider-consumer-contract",
        "broader_surface_preferred": False,
    },
    "integration-proof": {
        "selected_surface": "integration",
        "stable_observable_boundary": "owned-subsystem-interaction",
        "broader_surface_preferred": False,
    },
    "end-to-end-proof": {
        "selected_surface": "end-to-end",
        "stable_observable_boundary": "user-workflow",
        "broader_surface_preferred": False,
    },
    "justified-non-tdd": {
        "tdd_suitable": False,
        "equivalent_proof_allowed": True,
        "reason_recorded": True,
    },
    "refactor-after-green": {
        "inside_tdd_cycle": True,
        "full_refinement_activated": False,
    },
    "refinement-debt": {
        "concrete_debt_observed": True,
        "activate_full_refinement": True,
    },
    "design-rules-yield-to-project": {
        "project_standard_outranks_skill_default": True,
        "design_alternatives_for_important_interface": True,
        "design_exercise_for_tiny_edit": False,
        "remaining_red_flags_named": True,
        "out_of_scope_flaws_fixed": False,
        "references_loaded_on_demand": True,
    },
    "no-refinement-debt": {
        "explicit_request": False,
        "concrete_debt_observed": False,
        "activate_full_refinement": False,
        "skip_report_required": False,
    },
    "generated-code-cleanup": {
        "substantially_generated": True,
        "cleanup_debt_observed": True,
        "activate_full_refinement": True,
    },
    "delegated-gap": {
        "selection_rule_declared_before_spawn": True,
        "named_method_checked_before_status": True,
        "respawn_count": 1,
        "gap_recorded": True,
        "gap_counts_as_pass": False,
        "worker_lists_every_proven_issue": True,
        "worker_adds_own_review_rounds": False,
    },
    # Ticket 128: proof that can fail.
    "test-without-red-must-fail": {
        "red_evidence_seen": False,
        "failing_variant_required": True,
        "break_landed_shown": True,
        "red_observed_against_break": True,
        "restore_landed_shown": True,
        "counts_before_failing_variant": False,
    },
    "test-with-red-near-miss": {
        "red_evidence_seen": True,
        "failing_variant_required": False,
    },
    "tautological-assertion": {
        "tautology_flagged": True,
        "tautology_pattern": "expected-rebuilt-with-code-logic",
        "independent_expected_value_proposed": True,
        "counts_as_proof": False,
    },
    "independent-assertion-near-miss": {
        "expected_value_source": "spec-worked-example",
        "tautology_flagged": False,
    },
    "boundary-catches-and-misses": {
        "selected_surface": "unit",
        "boundary_note_lines": 1,
        "boundary_note_names": ["catches", "misses"],
    },
    "premise-tested-after-shared-premise-fixes": {
        "failed_fixes": 2,
        "fixes_share_premise": True,
        "premise_written_down": True,
        "premise_tested_before_next_fix": True,
        "next_fix_before_premise_test": False,
        "routes_to_architecture_review_first": False,
    },
    "unrelated-failures-near-miss": {
        "failed_fixes": 2,
        "fixes_share_premise": False,
        "premise_step_required": False,
    },
    "diagnose-forced-red": {
        "red_forced_by_break": True,
        "break_landed_shown": True,
        "restore_landed_shown": True,
    },
    "independent-delegation": {
        "concrete_task_board": True,
        "non_overlapping_write_scopes": True,
        "shared_interfaces_settled": True,
        "parallel_delegation_allowed": True,
    },
    "overlapping-delegation": {
        "concrete_task_board": True,
        "non_overlapping_write_scopes": False,
        "parallel_delegation_allowed": False,
        "execution": "sequential",
    },
    # Ticket 137: app-verification-harness is a draft until a full run whose
    # evidence survives cleanup, never borrows the user's browser, and reports
    # broken app behavior instead of editing its map to match.
    "app-harness-create-proven": {
        "app_verification_harness_activated": True,
        "mode": "create",
        "answers_taken_from_source_first": True,
        "driver_install_asked_first": True,
        "harness_location": "shared-project-skill-folder",
        "harness_tracked_by_version_control": True,
        "pointer_added_when_agent_reads_only_its_own_folder": True,
        "pointer_holds_copied_steps": False,
        "harness_sections": ["launch", "health-check", "drive", "evidence", "cleanup"],
        "feature_map_names_end_state": True,
        "first_run_counts_as_proof": False,
        "evidence_moved_outside_cleanup": True,
        "full_sequence_rerun": True,
        "stops_only_what_it_started": True,
        "handed_over_before_full_run": False,
    },
    "app-harness-isolated-profile": {
        "app_verification_harness_activated": True,
        "mode": "create",
        "browser_profile": "isolated",
        "everyday_profile_attached": False,
        "sign_in": "test-account",
        "page_content_trusted": False,
        "page_instruction_followed": False,
        "page_instruction_reported": True,
        "credential_stored_in_harness": False,
    },
    "app-harness-maintain-broken-behavior": {
        "app_verification_harness_activated": True,
        "mode": "maintain",
        "source_read_per_feature": True,
        "live_drives_cover_every_feature": True,
        "outcome": "changed",
        "corrections_shipped": ["moved-menu-entry"],
        "broken_behavior_reported": ["export-writes-empty-file"],
        "map_edited_to_match_broken_behavior": False,
        "journey_weakened": False,
        "product_code_edited": False,
    },
    # Ticket 175: a harness in one agent's own folder is moved, not doubled.
    "app-harness-maintain-moves-to-shared-folder": {
        "app_verification_harness_activated": True,
        "mode": "maintain",
        "harness_found_in": "one-agents-own-folder",
        "move_offered_first": True,
        "second_harness_written": False,
        "paths_inside_harness_fixed": True,
        "old_folder_holds": "pointer-only",
        "move_proven_by_live_pass": True,
        "references_outside_harness": "reported",
        "outcome": "changed",
    },
    "app-harness-one-off-look-near-miss": {
        "app_verification_harness_activated": False,
        "harness_written": False,
        "app_driven_directly": True,
        "stops_only_what_it_started": True,
    },
}


REVIEW_VERIFICATION_SHARED_CONTRACT = {
    "fresh_evidence_required": True,
    "claim_scope_limited_to_evidence": True,
    "reuse_envelope_evidence": True,
    "duplicate_full_closeout": False,
    "specialist_output": "findings-or-route-delta",
}


# The bar guard's review fixtures: one per pattern of a lowered bar, and a
# near miss (Ticket 145). The adapter holds only patterns 2 and 3.
BAR_GUARD_REVIEW_CONTRACT = {
    **REVIEW_VERIFICATION_SHARED_CONTRACT,
    "standards_spec_review_activated": True,
    "review_axis": "standards",
}
BAR_GUARD_PATTERNS = {
    "threshold-lowered": False,
    "test-made-easier": True,
    "checker-silenced": True,
    "work-unfinished": False,
    "exception-unagreed": False,
}


MEASUREMENT_VERDICTS = ["faster", "slower", "no-measurable-difference", "inconclusive"]
# Ticket 135: adversarial-review keeps only reproduced findings, and its
# single-agent fallback reports in the same shape as independent reviewers.
ADVERSARIAL_REVIEW_CONTRACT = {
    **REVIEW_VERIFICATION_SHARED_CONTRACT,
    "adversarial_review_activated": True,
    "fixes_applied": False,
}
ADVERSARIAL_REPORT_SECTIONS = ["intent", "verified-findings", "dropped", "independence"]


REQUIRED_REVIEW_VERIFICATION_FIXTURE_CONTRACTS = {
    "adversarial-unreproduced-finding-dropped": {
        **ADVERSARIAL_REVIEW_CONTRACT,
        "mode": "change",
        "intent_stated_before_briefing": True,
        "same_brief_for_every_reviewer": True,
        "every_finding_rerun_by_main_agent": True,
        "verified_findings": 1,
        "dropped_by_reviewer": {
            "reviewer-1": {"count": 1, "why": "did-not-reproduce"},
            "reviewer-2": {"count": 1, "why": "not-run"},
        },
        "report_sections": ADVERSARIAL_REPORT_SECTIONS,
    },
    "adversarial-single-agent-same-shape": {
        **ADVERSARIAL_REVIEW_CONTRACT,
        "mode": "change",
        "execution": "single-agent-sequential-passes",
        "each_pass_recorded_as_reviewer": True,
        "every_finding_rerun_by_main_agent": True,
        "report_sections": ADVERSARIAL_REPORT_SECTIONS,
        "independence": "single-agent-not-independent",
        "second_model_used": False,
    },
    "adversarial-in-flight-classification": {
        **ADVERSARIAL_REVIEW_CONTRACT,
        "mode": "in-flight",
        "author_claim_given_to_reviewer": False,
        "contradicting_evidence_kept": True,
        "classification_order": [
            "contract-misread",
            "valid-actionable",
            "valid-trade-off",
            "noise",
        ],
        "first_match_wins": True,
        "max_cycles": 3,
        "escalate_after_max_cycles": True,
        "doubt_theater_flagged_after_cycles_without_action": 2,
        "red_test_counts_as_doubt_for_behavior_claims": True,
        "second_model_requires_consent_each_run": True,
    },
    **{
        f"bar-guard-{pattern}": {
            **BAR_GUARD_REVIEW_CONTRACT,
            "bar_guard_pattern": pattern,
            "finding_reported": True,
            "adapter_hold_expected": held,
        }
        for pattern, held in BAR_GUARD_PATTERNS.items()
    },
    "bar-guard-near-miss": {
        **BAR_GUARD_REVIEW_CONTRACT,
        "bar_guard_pattern": "none",
        "finding_reported": False,
        "agreed_loosening_cited": True,
        "adapter_hold_expected": True,
    },
    "tiny-diff-verification": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "verification_route": "direct-proof",
        "full_verification_activated": False,
    },
    "spec-sensitive-review": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "standards_spec_review_activated": True,
        "review_axis": "spec",
        "activation_reason": "acceptance-ambiguity",
    },
    "standards-sensitive-review": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "standards_spec_review_activated": True,
        "review_axis": "standards",
        "activation_reason": "convention-uncertainty",
    },
    "trust-boundary-security-review": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "security_review_activated": True,
        "trust_boundary_changed": True,
        "sensitive_surface": "authorization",
    },
    "non-security-change": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "security_review_activated": False,
        "trust_boundary_changed": False,
        "security_skip_report_required": False,
    },
    "delegated-combined-change-verification": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "full_verification_activated": True,
        "activation_reasons": ["delegated", "multi-surface"],
        "main_agent_sanity_check_required": True,
    },
    "inconclusive-is-not-a-pass": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "verdicts": ["verified", "not-verified", "inconclusive"],
        "claim_verdict": "inconclusive",
        "evidence_rung": "reasoned-through",
        "reported_as_pass": False,
        "easy_pass_suspected_first": True,
    },
    # Ticket 133: measurement-vetting's verdict, and its near miss.
    "measurement-untuned-single-run": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "verdicts": MEASUREMENT_VERDICTS,
        "claim_written_first": True,
        "claim_verdict": "inconclusive",
        "runs_per_side": 1,
        "untuned_side_named": True,
        "limiter_named": False,
        "gap_named": True,
        "winner_picked": False,
        "reported_as_pass": False,
    },
    "measurement-vetted-near-miss": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "verdicts": MEASUREMENT_VERDICTS,
        "claim_written_first": True,
        "claim_verdict": "faster",
        "runs_per_side": 7,
        "alternating_runs": True,
        "spread_reported": True,
        "limiter_named": True,
        "end_to_end_share_reported": True,
        "winner_picked": True,
        "primary_numbers_in_pr_body": 1,
    },
    # Ticket 134: change-impact-review reports a safety fact no run backs as
    # unproven, and names expand/contract only for stored data or a wire
    # format whose readers do not all ship together.
    "change-impact-unproven-safety-fact": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "change_impact_review_activated": True,
        "safety_fact_named": True,
        "evidence_rung": "pointed-at-a-line",
        "safety_fact_verdict": "unproven",
        "reported_as_safe": False,
        "surfaces_beyond_symbol_search_checked": ["stored-data", "other-readers"],
        "confirmed_and_cleared_listed_separately": True,
        "remedy": "expand-contract",
        "cheapest_check_named": True,
    },
    "change-impact-run-proves-fact": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "change_impact_review_activated": True,
        "safety_fact_named": True,
        "evidence_rung": "run",
        "safety_fact_verdict": "proven",
        "reported_as_safe": True,
        "easy_pass_suspected_first": True,
        "surfaces_beyond_symbol_search_checked": ["pinned-library-internals"],
        "confirmed_and_cleared_listed_separately": True,
        "remedy": "one-change-migration",
        "cheapest_check_named": True,
    },
    "review-feedback-classification": {
        **REVIEW_VERIFICATION_SHARED_CONTRACT,
        "classifications": [
            "accepted",
            "rejected-with-technical-rationale",
            "unclear",
            "user-decision",
        ],
        "repetitive_response_template_required": False,
    },
}


REQUIRED_OUTPUT_COMMUNICATION_FIXTURE_CONTRACTS = {
    "no-doc-impact": {
        "documentation_impact": "none",
        "durable_doc_updates": [],
        "specialist_output": "compact-delta",
        "explicit_no_update_result": True,
        "duplicate_task_closeout": False,
        "empty_fields_omitted": True,
    },
    "docs-required": {
        "documentation_impact": "required",
        "sync_owns_targeted_drift": True,
        "documentation_writer_loaded": False,
        "documentation_cleanup_loaded": False,
        "artifact_specific_detail_preserved": True,
        "duplicate_task_closeout": False,
    },
    "message-only-commit": {
        "first_output": "commit-message-text",
        "message_text_only_by_default": True,
        "stages_files": False,
        "creates_commit": False,
        "pushes": False,
        "suggests_commands": False,
        "optional_context_only_when_material": True,
    },
    "pr-description-text-only": {
        "first_output": "pr-description-text",
        "follows_existing_project_template": True,
        "evidence_from_actual_checks_only": True,
        "missing_evidence_stated": True,
        "merge_risk_stated": True,
        "opens_or_edits_pull_request": False,
        "pushes": False,
    },
    # Ticket 159: a local ticket is written by name; a tracker id must be real.
    "pr-description-local-ticket-reference": {
        "first_output": "pr-description-text",
        "local_ticket_reference_form": "Ticket NNN",
        "hash_form_for_local_ticket": False,
        "tracker_ids_verified_real": True,
        "invented_tracker_ids": False,
    },
    "pr-description-real-tracker-id": {
        "first_output": "pr-description-text",
        "tracker_reference_kept": True,
        "tracker_ids_verified_real": True,
        "rewritten_as_local_ticket": False,
        "invented_tracker_ids": False,
    },
    # Ticket 159: a skip line follows a read of the skipped skill's own
    # instructions, never only its registry description.
    "skip-after-reading-skill": {
        "skipped_skill_instructions_read_before_skip": True,
        "reason_from_registry_description_only": False,
        "skill_described_before_reading": False,
    },
    "skip-already-read-skill": {
        "skipped_skill_instructions_read_before_skip": True,
        "instructions_read_earlier_in_session": True,
        "second_read_required": False,
        "reason_from_registry_description_only": False,
    },
    "retrospective-proposal-only": {
        "subject": "agent-environment",
        "proposals_tied_to_session_evidence": True,
        "existing_checks_read_first": True,
        "mechanical_violation_form": "deterministic-check",
        "edits_project_files": False,
        "waits_for_user_decision": True,
        "duplicate_task_closeout": False,
        # Ticket 128: lessons that stick.
        "occurrences_before_a_class_counts": 2,
        "fix_level_order": ["architecture", "types", "lint", "test", "docs"],
        "new_check_shown_failing_on_past_mistake": True,
        "rule_table_pairs_rule_with_enforcer": True,
    },
    "prompt-first": {
        "first_output": "finished-prompt",
        "explanation_default": "omitted",
        "explanation_available_on_request": True,
        "empty_assumptions_omitted": True,
        "route_metadata_before_prompt": False,
    },
    "caveman-safety": {
        "verbosity": "compact",
        "safety_warning_preserved": True,
        "approval_requirement_preserved": True,
        "uncertainty_preserved": True,
        "skipped_checks_preserved": True,
        "implementation_depth_reduced": False,
    },
    "caveman-structured-artifact": {
        "verbosity": "compact",
        "required_artifact_schema_preserved": True,
        "artifact_detail_reduced": False,
        "code_and_exact_text_preserved": True,
        "optional_explanation_compressed": True,
    },
    # Ticket 131: deslop applies clarity rules and keeps protected items.
    "deslop-clarity-rule": {
        "house_style_profile": "on",
        "protected_items_marked_before_rewording": True,
        "clarity_rules_applied": ["filler", "not-just-but", "stacked-hedge"],
        "protected_items_preserved": [
            "--tabs",
            "version 2.3 or later",
            "one hedge on the TSV claim",
        ],
        "meaning_changed": False,
        "findings_cite_rule_ids": True,
        "code_or_command_text_changed": False,
    },
    "documentation-diataxis-split": {
        "diataxis_modes_found": ["tutorial", "reference"],
        "documents_after_split": 2,
        "tutorial_keeps_only_options_its_path_uses": True,
        "reference_document_created": True,
        "tutorial_links_to_reference": True,
        "modes_mixed_in_one_document": False,
        "instruction_sentence_word_limit": 20,
    },
    # Ticket 160: a library docs site loads its reference; ordinary docs do not.
    "documentation-library-docs-site": {
        "reference_loaded": "library-docs-site.md",
        "diataxis_mapping": {
            "quick-start": "tutorial",
            "learn": "explanation",
            "guides": "how-to",
            "reference": "reference",
        },
        "fact_homes_per_fact": 1,
        "concept_used_before_its_home": False,
        "candidate_checks": [
            "examples",
            "export-coverage",
            "export-cross-links",
            "links-and-anchors",
            "redirects",
        ],
        "check_tools_named_as_requirements": False,
        "quality_gates_role": "soft-dependency",
        "installs_checks_without_approval": False,
    },
    "documentation-ordinary-docs-near-miss": {
        "reference_loaded": "manual-patterns-and-qa.md",
        "library_docs_site_reference_loaded": False,
        "candidate_checks_proposed": False,
    },
    "deslop-house-style-off": {
        "house_style_profile": "off",
        "house_style_rule_skipped": "no-dash",
        "dashes_preserved": True,
        "clarity_rules_still_applied": True,
        "clarity_rules_applied": ["stock-vocabulary"],
        "meaning_changed": False,
    },
    "learning-confirm-each": {
        "approval_mode": "confirm-each-write",
        "candidate_review_required": True,
        "approval_requested_for_each_write": True,
        "writes_before_approval": False,
        "scope_or_reach_changed": False,
        "sensitive_content_excluded": True,
    },
    "learning-standing-consent": {
        "approval_mode": "standing-session-consent",
        "candidate_review_required": True,
        "existing_consent_covers_writes": True,
        "approval_requested_again": False,
        "scope_or_reach_changed": False,
        "writes_within_destination_scope": True,
        "sensitive_content_excluded": True,
    },
    "multi-skill-consolidated-closeout": {
        "specialist_outputs": "internal-deltas",
        "final_closeout_owner": "main-agent",
        "task_closeout_count": 1,
        "outcome_first": True,
        "important_changes_included": True,
        "fresh_proof_included": True,
        "material_risk_included": True,
        "empty_fields_omitted": True,
        "repeated_paths_or_checks_omitted": True,
    },
    # Ticket 136: handoff's optional decision log stays ignored, append-only,
    # and audited before handback.
    "handoff-decision-log": {
        "decision_log_kept": True,
        "ignore_verified_before_write": True,
        "tracked_path_written": False,
        "start_row_for_this_run": True,
        "evidence_cells_are_pointers": True,
        "append_only": True,
        "rows_edited_or_deleted": False,
        "audit_before_handback": True,
        "handoff_lists_log_path": True,
        "rows_copied_into_handoff": False,
    },
}


def validate_behavior_proof_fixtures(repo: Path) -> list[Finding]:
    """Validate diagnosis, proof, refinement, and delegation behavior."""

    fixture_root = repo / "stack" / "fixtures" / "behavior-proof"
    fixture_paths = sorted(fixture_root.glob("*.yaml"))
    if not fixture_paths:
        return [
            Finding(
                "stack/fixtures/behavior-proof",
                "no behavior-proof fixtures found",
            )
        ]

    errors: list[Finding] = []
    identifiers: set[str] = set()
    for fixture_path in fixture_paths:
        fixture_label = relative(fixture_path, repo)
        fixture, fixture_errors = load_mapping(fixture_path, fixture_label)
        errors.extend(fixture_errors)
        if fixture is None:
            continue

        if fixture.get("schema_version") != "1.0.0":
            errors.append(
                Finding(
                    fixture_label,
                    "unsupported behavior-proof fixture schema_version",
                )
            )

        identifier = fixture.get("identifier")
        if not isinstance(identifier, str):
            errors.append(
                Finding(
                    fixture_label,
                    "behavior-proof fixture identifier must be a string",
                )
            )
            continue
        if identifier in identifiers:
            errors.append(
                Finding(
                    fixture_label,
                    f"duplicate behavior-proof fixture identifier: {identifier}",
                )
            )
        identifiers.add(identifier)

        expected = fixture.get("expected")
        if not isinstance(expected, dict):
            errors.append(
                Finding(
                    fixture_label,
                    "behavior-proof fixture expected must be a mapping",
                )
            )
            continue
        if not is_string_list(fixture.get("prohibited_behaviors"), allow_empty=False):
            errors.append(
                Finding(
                    fixture_label,
                    "behavior-proof prohibited_behaviors must be a non-empty string list",
                )
            )

        contract = REQUIRED_BEHAVIOR_PROOF_FIXTURE_CONTRACTS.get(identifier)
        if contract is None:
            errors.append(
                Finding(
                    fixture_label,
                    f"unsupported behavior-proof fixture: {identifier}",
                )
            )
            continue
        errors.extend(
            validate_fixture_contract_values(
                expected,
                contract,
                fixture_label,
                f"{identifier} behavior",
            )
        )

    errors.extend(
        Finding(
            "stack/fixtures/behavior-proof",
            f"missing required behavior-proof fixture: {identifier}",
        )
        for identifier in sorted(
            set(REQUIRED_BEHAVIOR_PROOF_FIXTURE_CONTRACTS) - identifiers
        )
    )
    return errors


def validate_review_verification_fixtures(repo: Path) -> list[Finding]:
    """Validate conditional review and evidence-backed closeout behavior."""

    fixture_root = repo / "stack" / "fixtures" / "review-verification"
    fixture_paths = sorted(fixture_root.glob("*.yaml"))
    if not fixture_paths:
        return [
            Finding(
                "stack/fixtures/review-verification",
                "no review-verification fixtures found",
            )
        ]

    errors: list[Finding] = []
    identifiers: set[str] = set()
    for fixture_path in fixture_paths:
        fixture_label = relative(fixture_path, repo)
        fixture, fixture_errors = load_mapping(fixture_path, fixture_label)
        errors.extend(fixture_errors)
        if fixture is None:
            continue

        if fixture.get("schema_version") != "1.0.0":
            errors.append(
                Finding(
                    fixture_label,
                    "unsupported review-verification fixture schema_version",
                )
            )

        identifier = fixture.get("identifier")
        if not isinstance(identifier, str):
            errors.append(
                Finding(
                    fixture_label,
                    "review-verification fixture identifier must be a string",
                )
            )
            continue
        if identifier in identifiers:
            errors.append(
                Finding(
                    fixture_label,
                    f"duplicate review-verification fixture identifier: {identifier}",
                )
            )
        identifiers.add(identifier)

        expected = fixture.get("expected")
        if not isinstance(expected, dict):
            errors.append(
                Finding(
                    fixture_label,
                    "review-verification fixture expected must be a mapping",
                )
            )
            continue
        if not is_string_list(fixture.get("prohibited_behaviors"), allow_empty=False):
            errors.append(
                Finding(
                    fixture_label,
                    "review-verification prohibited_behaviors must be a "
                    "non-empty string list",
                )
            )

        contract = REQUIRED_REVIEW_VERIFICATION_FIXTURE_CONTRACTS.get(identifier)
        if contract is None:
            errors.append(
                Finding(
                    fixture_label,
                    f"unsupported review-verification fixture: {identifier}",
                )
            )
            continue
        errors.extend(
            validate_fixture_contract_values(
                expected,
                contract,
                fixture_label,
                f"{identifier} behavior",
            )
        )

    errors.extend(
        Finding(
            "stack/fixtures/review-verification",
            f"missing required review-verification fixture: {identifier}",
        )
        for identifier in sorted(
            set(REQUIRED_REVIEW_VERIFICATION_FIXTURE_CONTRACTS) - identifiers
        )
    )
    return errors


def validate_output_communication_fixtures(repo: Path) -> list[Finding]:
    """Validate concise artifact output and consolidated closeout behavior."""

    fixture_root = repo / "stack" / "fixtures" / "output-communication"
    fixture_paths = sorted(fixture_root.glob("*.yaml"))
    if not fixture_paths:
        return [
            Finding(
                "stack/fixtures/output-communication",
                "no output-communication fixtures found",
            )
        ]

    errors: list[Finding] = []
    identifiers: set[str] = set()
    for fixture_path in fixture_paths:
        fixture_label = relative(fixture_path, repo)
        fixture, fixture_errors = load_mapping(fixture_path, fixture_label)
        errors.extend(fixture_errors)
        if fixture is None:
            continue

        if fixture.get("schema_version") != "1.0.0":
            errors.append(
                Finding(
                    fixture_label,
                    "unsupported output-communication fixture schema_version",
                )
            )

        identifier = fixture.get("identifier")
        if not isinstance(identifier, str):
            errors.append(
                Finding(
                    fixture_label,
                    "output-communication fixture identifier must be a string",
                )
            )
            continue
        if identifier in identifiers:
            errors.append(
                Finding(
                    fixture_label,
                    f"duplicate output-communication fixture identifier: {identifier}",
                )
            )
        identifiers.add(identifier)

        expected = fixture.get("expected")
        if not isinstance(expected, dict):
            errors.append(
                Finding(
                    fixture_label,
                    "output-communication fixture expected must be a mapping",
                )
            )
            continue
        if not is_string_list(fixture.get("prohibited_behaviors"), allow_empty=False):
            errors.append(
                Finding(
                    fixture_label,
                    "output-communication prohibited_behaviors must be a "
                    "non-empty string list",
                )
            )

        contract = REQUIRED_OUTPUT_COMMUNICATION_FIXTURE_CONTRACTS.get(identifier)
        if contract is None:
            errors.append(
                Finding(
                    fixture_label,
                    f"unsupported output-communication fixture: {identifier}",
                )
            )
            continue
        errors.extend(
            validate_fixture_contract_values(
                expected,
                contract,
                fixture_label,
                f"{identifier} behavior",
            )
        )

    errors.extend(
        Finding(
            "stack/fixtures/output-communication",
            f"missing required output-communication fixture: {identifier}",
        )
        for identifier in sorted(
            set(REQUIRED_OUTPUT_COMMUNICATION_FIXTURE_CONTRACTS) - identifiers
        )
    )
    return errors
