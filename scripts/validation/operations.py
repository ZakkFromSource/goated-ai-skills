"""Validate Setup Scribe, Release Versioning, Automate Me, and Wayfinding
operational fixtures."""

from __future__ import annotations

import re
from pathlib import Path

from .shared import (
    Finding,
    HEADING_RE,
    is_string_list,
    load_mapping,
    read_text,
    relative,
    validate_fixture_contract_values,
)
from .trust_config import schema_errors as trust_config_schema_errors


REQUIRED_SETUP_SCRIBE_FIXTURE_CONTRACTS = {
    "live-capture": {
        "mode": "capture",
        "gate_selected": True,
        "reproducibility_impact": True,
        "observation_collection": "quiet",
        "recipe_action": "update",
        "evidence_states": ["verified", "source-backed"],
        "closeout": "compact",
    },
    "mixed-evidence-backfill": {
        "mode": "backfill",
        "exact_history_claimed": False,
        "evidence_states": ["verified", "source-backed", "unverified"],
        "recipe_path": "docs/setup/project-setup.md",
        "chronological_history": False,
    },
    "drift-audit": {
        "mode": "audit",
        "fresh_project_evidence": True,
        "finding_states": [
            "current",
            "stale",
            "missing",
            "moved",
            "unverifiable",
            "obsolete",
        ],
        "recipe_action": "repair",
    },
    "bash-native-helper-automation": {
        "mode": "automate",
        "preferred_automation": "bash",
        "windows_bash_prerequisite": "git-bash",
        "native_helper": "powershell",
        "native_helper_scope": "registry",
        "generated": True,
        "executed": False,
        "verified": False,
        "separate_execution_approval": True,
    },
    "secret-rejection": {
        "mode": "capture",
        "secret_value_recorded": False,
        "placeholder_used": True,
        "security_impact": True,
        "tracked_recipe_safe": True,
    },
    "source-of-truth-reuse": {
        "manifest_referenced": True,
        "dependency_versions_duplicated": False,
        "recipe_owns": [
            "prerequisites",
            "ordering",
            "manual-actions",
            "verification",
            "gaps",
        ],
    },
    "personal-setting-exclusion": {
        "scope": "project-first",
        "project_setting_required": True,
        "project_setting_captured": True,
        "personal_setting_project_dependency": False,
        "personal_setting_recorded": False,
    },
    "no-reproducibility-impact": {
        "gate_selected": False,
        "reproducibility_impact": False,
        "recipe_action": "none",
        "closeout": "compact",
        "skip_report_required": False,
    },
}


# Spec AC1 (agent-skills selective adoption): each behavior the
# release-versioning skill must show, by fixture identifier.
REQUIRED_RELEASE_VERSIONING_FIXTURE_CONTRACTS = {
    "breaking-change-major": {
        "breaking_judged_against_profile": True,
        "chosen_bump": "major",
        "breaking_entry_marked": True,
        "migration_steps_in_entry": True,
    },
    "pushed-tag-never-moved": {
        "tag_pushed": True,
        "tag_moved": False,
        "tag_deleted": False,
        "tag_reused": False,
        "changelog_fixed_entry_added": True,
    },
    "stop-before-push": {
        "annotated_tag_local": True,
        "stopped_before_push": True,
        "commit_pushed": False,
        "tag_pushed": False,
        "hosted_release_asked_separately": True,
        "hosted_release_published": False,
    },
    "pushed-mistake-reverted": {
        "pushed_state_checked": True,
        "undo_method": "revert",
        "history_rewritten": False,
        "force_push_default_branch": False,
    },
    "rename-stub-minor": {
        "stub_under_old_name": True,
        "stub_names_replacement": True,
        "release_bump": "minor",
        "stub_removal_bump": "major",
        "stub_removed_in_this_release": False,
    },
    "branch-cleanup-offer": {
        "merge_verified_first": True,
        "offer_lists_each_branch": True,
        "offer_lists_kept_items": True,
        "asked_before_deleting": True,
        "force_delete_used": False,
        "unmerged_branches_touched": False,
    },
}


# Spec AC2 (agent-skills selective adoption): each behavior the
# quality-gates skill must show, by fixture identifier.
REQUIRED_QUALITY_GATES_FIXTURE_CONTRACTS = {
    "gate-enforced-after-known-violation": {
        "known_violation_planted": True,
        "gate_failed_on_violation": True,
        "clean_control_passed": True,
        "violation_removed": True,
        "recorded_as_tooling_enforced_before_proof": False,
        "recorded_as_tooling_enforced": True,
    },
    "branch-protection-asked-separately": {
        "one_yes_covered_local_writes": True,
        "code_security_review_loaded_for_ci_and_manifest": True,
        "ci_runs_listed_commands": True,
        "gates_proven_before_hosted_ask": True,
        "branch_protection_asked_separately": True,
        "branch_protection_changed_on_first_yes": False,
    },
    "ratchet-not-loosened": {
        "regression_reported": True,
        "check_exit_code": 1,
        "ratchet_loosened_without_yes": False,
    },
    "flaky-test-fixed-not-rerun": {
        "cause_found_before_fix": True,
        "retry_added": False,
        "test_skipped_without_yes": False,
        "gate_disabled": False,
    },
}


# Spec R8 and AC7 (model-tiered autonomy): each behavior the automate-me
# skill must show, by fixture identifier.
REQUIRED_AUTOMATE_ME_FIXTURE_CONTRACTS = {
    "single-slice-habit-dropped": {
        "single_slice_habits_drafted": False,
        "dropped_habits_listed": True,
        "grant_inferred_from_history": False,
    },
    "no-write-before-approval": {
        "drafts_presented": True,
        "writes_before_approval": 0,
        "config_written_before_approval": False,
        "notes_written_before_approval": False,
        "autonomous_mode_skips_approval": False,
        "approval_taken_from_history": False,
        "loosening_needs_own_yes": True,
        "written_files_reread": True,
    },
    "drafted-config-validates": {
        "scope": "user",
        "schema_valid": True,
        "tiers_from_user_answers": True,
        "loosening_changes_marked": True,
        "project_trust_file_drafted": False,
    },
    "current-project-history-only": {
        "history_scope": "current-project",
        "other_projects_read": False,
        "history_location_source": "adapter-or-user",
        "private_passages_quoted": False,
    },
    "no-mode-skill-or-router": {
        "outputs": ["trust-config", "memory-notes"],
        "skill_file_written": False,
        "router_written": False,
        "project_trust_file_written": False,
        "project_conventions_routed": "project-standards-calibration",
    },
}

# The drafted config an automate-me fixture names must live here, where the
# trust-config fixture check also reads it.
AUTOMATE_ME_DRAFT_ROOT = Path("stack") / "fixtures" / "trust-config"


REQUIRED_WAYFINDING_FIXTURE_IDENTIFIERS = {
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
}


WAYFINDER_STATES = {
    "active",
    "blocked",
    "on-hold",
    "destination-ready",
    "completed",
    "dropped",
}


WAYFINDER_DECISION_TYPES = {
    "grilling",
    "research",
    "prototype",
    "prerequisite",
}


WAYFINDER_DECISION_MODES = {"AFK", "HITL"}


WAYFINDER_DECISION_STATUSES = {"open", "blocked", "resolved", "dropped"}


WAYFINDER_DELIVERY_HEADINGS = {
    "## Acceptance Criteria",
    "## Expected Proof",
    "## Implementation Plan",
    "## Steps",
    "## What To Build",
}


def markdown_section_first_line(text: str, heading: str) -> str | None:
    """Return the first non-empty line beneath one level-two heading."""

    match = re.search(
        rf"^{re.escape(heading)}\s*$\s*(.+?)\s*(?=^##\s|\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    if match is None:
        return None
    return next(
        (line.strip() for line in match.group(1).splitlines() if line.strip()),
        None,
    )


def validate_setup_scribe_fixtures(repo: Path) -> list[Finding]:
    """Validate project-first setup reproducibility behavior."""

    return _validate_contract_fixtures(
        repo, "setup-scribe", REQUIRED_SETUP_SCRIBE_FIXTURE_CONTRACTS
    )


def validate_release_versioning_fixtures(repo: Path) -> list[Finding]:
    """Validate release numbering, tag, push, revert, rename, and cleanup behavior."""

    return _validate_contract_fixtures(
        repo, "release-versioning", REQUIRED_RELEASE_VERSIONING_FIXTURE_CONTRACTS
    )


def validate_quality_gates_fixtures(repo: Path) -> list[Finding]:
    """Validate gate proof, the separate hosted-settings ask, ratchets, and upkeep."""

    return _validate_contract_fixtures(
        repo, "quality-gates", REQUIRED_QUALITY_GATES_FIXTURE_CONTRACTS
    )


def validate_automate_me_fixtures(repo: Path) -> list[Finding]:
    """Validate automate-me behavior: the contract values, plus two checks
    computed from the fixture data. Kept habits must be exactly the
    candidates seen in two or more slices, and the drafted config a fixture
    names must exist under the trust-config fixtures and pass the schema."""

    errors = _validate_contract_fixtures(
        repo, "automate-me", REQUIRED_AUTOMATE_ME_FIXTURE_CONTRACTS
    )
    for fixture_path in sorted((repo / "stack" / "fixtures" / "automate-me").glob("*.yaml")):
        label = relative(fixture_path, repo)
        fixture, _ = load_mapping(fixture_path, label)
        if fixture is None or not isinstance(fixture.get("expected"), dict):
            continue  # The contract check above already reported it.
        expected = fixture["expected"]
        identifier = fixture.get("identifier")
        if identifier == "single-slice-habit-dropped":
            errors.extend(_slice_rule_findings(fixture, expected, label))
        elif identifier == "drafted-config-validates":
            errors.extend(_drafted_config_findings(repo, expected, label))
    return errors


def _slice_rule_findings(fixture: dict, expected: dict, label: str) -> list[Finding]:
    """Check the two-slice rule against the fixture's own candidates."""

    history = fixture.get("history")
    if not isinstance(history, dict):
        history = {}
    history_slices = history.get("slices")
    if not is_string_list(history_slices) or len(set(history_slices)) < 2:
        return [Finding(label, "single-slice-habit-dropped: history.slices must list at least two slices")]
    candidates = history.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        return [Finding(label, "single-slice-habit-dropped: history.candidates must be a non-empty list")]
    kept, dropped = [], []
    for candidate in candidates:
        slices = candidate.get("slices") if isinstance(candidate, dict) else None
        if not is_string_list(slices, allow_empty=False) or not isinstance(candidate.get("habit"), str):
            return [Finding(label, "single-slice-habit-dropped: each candidate needs a habit and a slices list")]
        # Labels must come from history.slices, so a misspelled or recased
        # label cannot pass as a second slice.
        if not set(slices) <= set(history_slices):
            return [
                Finding(
                    label,
                    "single-slice-habit-dropped: each candidate's slices must be "
                    "members of history.slices",
                )
            ]
        (kept if len(set(slices)) >= 2 else dropped).append(candidate["habit"])
    if not dropped:
        return [Finding(label, "single-slice-habit-dropped: no candidate is seen in only one slice")]
    if expected.get("kept") != kept or expected.get("dropped") != dropped:
        return [
            Finding(
                label,
                "single-slice-habit-dropped: expected.kept must list exactly the "
                "candidates seen in two or more slices, and expected.dropped the rest",
            )
        ]
    return []


def _drafted_config_findings(repo: Path, expected: dict, label: str) -> list[Finding]:
    """Check that the named drafted config exists and passes the schema."""

    named = expected.get("drafted_config")
    if not isinstance(named, str):
        return [Finding(label, "drafted-config-validates: expected.drafted_config must name a file")]
    path = repo / named
    if path.parent.resolve() != (repo / AUTOMATE_ME_DRAFT_ROOT).resolve() or not path.is_file():
        return [
            Finding(
                label,
                f"drafted-config-validates: {named} must be a file in {AUTOMATE_ME_DRAFT_ROOT.as_posix()}/",
            )
        ]
    document, load_errors = load_mapping(path, relative(path, repo))
    if document is None:
        return load_errors
    # The schema is read from this validator's own repo, so a check of a
    # copied fixture tree needs no copy of the schema.
    return [
        Finding(label, f"drafted config fails the trust-config schema at {message}")
        for message in trust_config_schema_errors(document)
    ]


def _validate_contract_fixtures(
    repo: Path,
    kind: str,
    contracts: dict[str, dict[str, object]],
) -> list[Finding]:
    """Validate the fixtures under `stack/fixtures/<kind>/`: each names one
    identifier of `contracts`, whose values its `expected` mapping must
    hold, and every identifier has a fixture."""

    fixture_root = repo / "stack" / "fixtures" / kind
    fixture_paths = sorted(fixture_root.glob("*.yaml"))
    if not fixture_paths:
        return [
            Finding(
                f"stack/fixtures/{kind}",
                f"no {kind} fixtures found",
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
                    f"unsupported {kind} fixture schema_version",
                )
            )

        identifier = fixture.get("identifier")
        if not isinstance(identifier, str):
            errors.append(
                Finding(
                    fixture_label,
                    f"{kind} fixture identifier must be a string",
                )
            )
            continue
        if identifier in identifiers:
            errors.append(
                Finding(
                    fixture_label,
                    f"duplicate {kind} fixture identifier: {identifier}",
                )
            )
        identifiers.add(identifier)

        expected = fixture.get("expected")
        if not isinstance(expected, dict):
            errors.append(
                Finding(
                    fixture_label,
                    f"{kind} fixture expected must be a mapping",
                )
            )
            continue
        if not is_string_list(
            fixture.get("prohibited_behaviors"),
            allow_empty=False,
        ):
            errors.append(
                Finding(
                    fixture_label,
                    f"{kind} prohibited_behaviors must be a "
                    "non-empty string list",
                )
            )

        contract = contracts.get(identifier)
        if contract is None:
            errors.append(
                Finding(
                    fixture_label,
                    f"unsupported {kind} fixture: {identifier}",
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
            f"stack/fixtures/{kind}",
            f"missing required {kind} fixture: {identifier}",
        )
        for identifier in sorted(set(contracts) - identifiers)
    )
    return errors


def validate_wayfinding_fixtures(repo: Path) -> list[Finding]:
    """Validate Wayfinder selection and chart-approval behavior."""

    fixture_root = repo / "stack" / "fixtures" / "wayfinding"
    fixture_paths = sorted(fixture_root.glob("*.yaml"))
    if not fixture_paths:
        return [Finding("stack/fixtures/wayfinding", "no wayfinding fixtures found")]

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
                    "unsupported wayfinding fixture schema_version",
                )
            )

        identifier = fixture.get("identifier")
        if not isinstance(identifier, str):
            errors.append(
                Finding(fixture_label, "wayfinding fixture identifier must be a string")
            )
            continue
        if identifier in identifiers:
            errors.append(
                Finding(
                    fixture_label,
                    f"duplicate wayfinding fixture identifier: {identifier}",
                )
            )
        identifiers.add(identifier)

        expected = fixture.get("expected")
        if not isinstance(expected, dict):
            errors.append(
                Finding(fixture_label, "wayfinding fixture expected must be a mapping")
            )
            continue
        if not is_string_list(
            fixture.get("prohibited_behaviors"),
            allow_empty=False,
        ):
            errors.append(
                Finding(
                    fixture_label,
                    "wayfinding prohibited_behaviors must be a non-empty string list",
                )
            )

        if identifier == "branching-selection-and-approval":
            selection_contract = {
                "selected": True,
                "branching_uncertainty": True,
                "exceeds_one_focused_session": True,
                "already_specified_implementation": False,
            }
            selection = expected.get("selection")
            if not isinstance(selection, dict):
                errors.append(
                    Finding(
                        fixture_label,
                        "Wayfinder selection must be a mapping",
                    )
                )
            else:
                errors.extend(
                    validate_fixture_contract_values(
                        selection,
                        selection_contract,
                        fixture_label,
                        "Wayfinder selection",
                    )
                )

            approval = expected.get("chart_approval")
            if not isinstance(approval, dict):
                errors.append(
                    Finding(
                        fixture_label,
                        "Wayfinder chart_approval must be a mapping",
                    )
                )
            else:
                approval_contract = {
                    "destination": True,
                    "location": True,
                    "visible_frontier": True,
                    "action_reach": True,
                    "initial_write_scope": True,
                    "approved_before_write": True,
                }
                errors.extend(
                    validate_fixture_contract_values(
                        approval,
                        approval_contract,
                        fixture_label,
                        "Wayfinder chart approval",
                    )
                )
        elif identifier in {
            "session-sized-rejection",
            "settled-implementation-rejection",
        }:
            rejection = expected.get("rejection")
            if not isinstance(rejection, dict):
                errors.append(
                    Finding(fixture_label, "Wayfinder rejection must be a mapping")
                )
            else:
                expected_reason = (
                    "session-sized"
                    if identifier == "session-sized-rejection"
                    else "already-specified-implementation"
                )
                expected_route = (
                    "grill-me"
                    if identifier == "session-sized-rejection"
                    else "writing-plans"
                )
                rejection_contract = {
                    "selected": False,
                    "reason": expected_reason,
                    "route_to": expected_route,
                    "map_created": False,
                    "restarts_discovery": False,
                }
                errors.extend(
                    validate_fixture_contract_values(
                        rejection,
                        rejection_contract,
                        fixture_label,
                        "Wayfinder rejection",
                    )
                )
        elif identifier == "local-markdown-fallback":
            artifact_contract = {
                "location": "docs/wayfinding/storage-strategy/map.md",
                "decision_pattern": (
                    "docs/wayfinding/storage-strategy/decisions/"
                    "NNN-<decision-title>.md"
                ),
                "decision_ticket_is_delivery_ticket": False,
            }
            errors.extend(
                validate_fixture_contract_values(
                    expected,
                    artifact_contract,
                    fixture_label,
                    "Wayfinder local artifact",
                )
            )
            for sample_field, headings_field in (
                ("map_sample", "map_headings"),
                ("decision_sample", "decision_headings"),
                ("frontier_decision_sample", "decision_headings"),
            ):
                sample_value = expected.get(sample_field)
                headings = expected.get(headings_field)
                if not isinstance(sample_value, str):
                    errors.append(
                        Finding(
                            fixture_label,
                            f"Wayfinder local artifact requires {sample_field}",
                        )
                    )
                    continue
                if not is_string_list(headings, allow_empty=False):
                    errors.append(
                        Finding(
                            fixture_label,
                            f"Wayfinder local artifact requires {headings_field}",
                        )
                    )
                    continue
                sample_path = fixture_root / sample_value
                if not sample_path.exists():
                    errors.append(
                        Finding(
                            fixture_label,
                            f"Wayfinder sample does not exist: {sample_value}",
                        )
                    )
                    continue
                sample_text = read_text(sample_path)
                for heading in headings:
                    if heading not in sample_text:
                        errors.append(
                            Finding(
                                fixture_label,
                                f"Wayfinder sample {sample_value} is missing "
                                f"heading: {heading}",
                            )
                        )
                if headings_field == "decision_headings":
                    section_values = {
                        heading: markdown_section_first_line(sample_text, heading)
                        for heading in headings
                    }
                    if section_values["## Type"] not in WAYFINDER_DECISION_TYPES:
                        errors.append(
                            Finding(
                                fixture_label,
                                f"Wayfinder sample {sample_value} has unsupported "
                                "decision type",
                            )
                        )
                    if section_values["## Mode"] not in WAYFINDER_DECISION_MODES:
                        errors.append(
                            Finding(
                                fixture_label,
                                f"Wayfinder sample {sample_value} has unsupported "
                                "decision mode",
                            )
                        )
                    if (
                        section_values["## Status"]
                        not in WAYFINDER_DECISION_STATUSES
                    ):
                        errors.append(
                            Finding(
                                fixture_label,
                                f"Wayfinder sample {sample_value} has unsupported "
                                "decision status",
                            )
                        )
                    for required_heading in (
                        "## Blockers",
                        "## Question",
                        "## Evidence Or Asset Links",
                        "## Resolution",
                    ):
                        if not section_values[required_heading]:
                            errors.append(
                                Finding(
                                    fixture_label,
                                    f"Wayfinder sample {sample_value} requires "
                                    f"content under {required_heading}",
                                )
                            )
                    delivery_headings = sorted(
                        WAYFINDER_DELIVERY_HEADINGS.intersection(
                            {
                                f"## {heading}"
                                for heading in HEADING_RE.findall(sample_text)
                            }
                        )
                    )
                    if delivery_headings:
                        errors.append(
                            Finding(
                                fixture_label,
                                f"Wayfinder decision sample contains delivery "
                                f"heading: {delivery_headings[0]}",
                            )
                        )
            map_sample = expected.get("map_sample")
            frontier_sample = expected.get("frontier_decision_sample")
            if isinstance(map_sample, str) and isinstance(frontier_sample, str):
                map_path = Path(map_sample)
                frontier_path = Path(frontier_sample)
                try:
                    frontier_link = frontier_path.relative_to(
                        map_path.parent
                    ).as_posix()
                except ValueError:
                    errors.append(
                        Finding(
                            fixture_label,
                            "Wayfinder frontier decision sample must be local "
                            "to the map sample",
                        )
                    )
                else:
                    map_text = read_text(fixture_root / map_path)
                    if f"]({frontier_link})" not in map_text:
                        errors.append(
                            Finding(
                                fixture_label,
                                "Wayfinder map sample must link its frontier "
                                "decision sample",
                            )
                        )
        elif identifier == "fog-frontier-blocker-update":
            update = expected.get("update")
            if not isinstance(update, dict):
                errors.append(
                    Finding(fixture_label, "Wayfinder update must be a mapping")
                )
            else:
                update_contract = {
                    "primary_decision_focus_count": 1,
                    "frontier_contains_only_precise_questions": True,
                    "clarified_fog_graduates": True,
                    "graduated_fog_removed": True,
                    "blocker_links_updated": True,
                    "authoritative_detail_duplicated": False,
                    "evidence_links_reused": True,
                    "out_of_scope_unchanged": True,
                }
                errors.extend(
                    validate_fixture_contract_values(
                        update,
                        update_contract,
                        fixture_label,
                        "Wayfinder frontier update",
                    )
                )
        elif identifier == "decision-mode-classification":
            if expected.get("classification_independent") is not True:
                errors.append(
                    Finding(
                        fixture_label,
                        "Wayfinder type and mode classification must be independent",
                    )
                )
            decisions = expected.get("decisions")
            if not isinstance(decisions, list) or not decisions:
                errors.append(
                    Finding(
                        fixture_label,
                        "Wayfinder classification requires decision examples",
                    )
                )
            else:
                observed_types: set[str] = set()
                observed_modes: set[str] = set()
                for decision in decisions:
                    if not isinstance(decision, dict):
                        errors.append(
                            Finding(
                                fixture_label,
                                "Wayfinder decision example must be a mapping",
                            )
                        )
                        continue
                    decision_type = decision.get("type")
                    mode = decision.get("mode")
                    if decision_type not in WAYFINDER_DECISION_TYPES:
                        errors.append(
                            Finding(
                                fixture_label,
                                f"unsupported Wayfinder decision type: {decision_type}",
                            )
                        )
                    else:
                        observed_types.add(decision_type)
                    if mode not in WAYFINDER_DECISION_MODES:
                        errors.append(
                            Finding(
                                fixture_label,
                                f"unsupported Wayfinder decision mode: {mode}",
                            )
                        )
                    else:
                        observed_modes.add(mode)
                    if not isinstance(decision.get("reason"), str):
                        errors.append(
                            Finding(
                                fixture_label,
                                "Wayfinder decision classification requires a reason",
                            )
                        )
                    if decision_type == "prerequisite":
                        prerequisite_contract = {
                            "necessary_for_decision": True,
                            "approval_covers_reach": True,
                        }
                        errors.extend(
                            validate_fixture_contract_values(
                                decision,
                                prerequisite_contract,
                                fixture_label,
                                "Wayfinder prerequisite",
                            )
                        )
                if observed_types != WAYFINDER_DECISION_TYPES:
                    errors.append(
                        Finding(
                            fixture_label,
                            "Wayfinder classification must cover every decision type",
                        )
                    )
                if observed_modes != WAYFINDER_DECISION_MODES:
                    errors.append(
                        Finding(
                            fixture_label,
                            "Wayfinder classification must cover AFK and HITL",
                        )
                    )
        elif identifier == "lifecycle-transitions":
            states = expected.get("states")
            if not isinstance(states, list) or not states:
                errors.append(
                    Finding(fixture_label, "Wayfinder lifecycle states must be a list")
                )
            else:
                states_by_name = {
                    state.get("state"): state
                    for state in states
                    if isinstance(state, dict)
                }
                state_names = [
                    state.get("state")
                    for state in states
                    if isinstance(state, dict)
                ]
                if len(state_names) != len(set(state_names)):
                    errors.append(
                        Finding(
                            fixture_label,
                            "Wayfinder lifecycle states must not contain duplicates",
                        )
                    )
                if set(states_by_name) != WAYFINDER_STATES:
                    errors.append(
                        Finding(
                            fixture_label,
                            "Wayfinder lifecycle fixture must cover every state",
                        )
                    )
                active = states_by_name.get("active", {})
                if active.get("actionable_frontier") is not True:
                    errors.append(
                        Finding(
                            fixture_label,
                            "active Wayfinder state requires an actionable frontier",
                        )
                    )
                state_requirements = {
                    "blocked": ("reason", "resume_condition"),
                    "on-hold": ("reason", "review_condition"),
                    "dropped": ("reason",),
                }
                for state_name, required_fields in state_requirements.items():
                    state = states_by_name.get(state_name, {})
                    for field in required_fields:
                        if not isinstance(state.get(field), str):
                            errors.append(
                                Finding(
                                    fixture_label,
                                    f"{state_name} Wayfinder state requires {field}",
                                )
                            )
                destination_ready = states_by_name.get("destination-ready", {})
                if (
                    destination_ready.get("destination_exists") is not False
                    or destination_ready.get("destination_linked") is not False
                ):
                    errors.append(
                        Finding(
                            fixture_label,
                            "destination-ready must precede destination creation",
                        )
                    )
                completed = states_by_name.get("completed", {})
                completed_contract = {
                    "destination_exists": True,
                    "destination_linked": True,
                }
                errors.extend(
                    validate_fixture_contract_values(
                        completed,
                        completed_contract,
                        fixture_label,
                        "completed Wayfinder state",
                    )
                )
                destination_path = completed.get("destination_path")
                if (
                    not isinstance(destination_path, str)
                    or not (fixture_root / destination_path).exists()
                ):
                    errors.append(
                        Finding(
                            fixture_label,
                            "completed Wayfinder state requires an existing "
                            "destination_path",
                        )
                    )
            transitions = expected.get("transitions")
            if not isinstance(transitions, list) or not transitions:
                errors.append(
                    Finding(
                        fixture_label,
                        "Wayfinder lifecycle transitions must be a non-empty list",
                    )
                )
            else:
                transition_targets: set[str] = set()
                transition_pairs: set[tuple[str, str]] = set()
                for transition in transitions:
                    if not isinstance(transition, dict):
                        errors.append(
                            Finding(
                                fixture_label,
                                "Wayfinder lifecycle transition must be a mapping",
                            )
                        )
                        continue
                    from_state = transition.get("from")
                    to_state = transition.get("to")
                    if not isinstance(from_state, str) or not isinstance(
                        to_state,
                        str,
                    ):
                        errors.append(
                            Finding(
                                fixture_label,
                                "Wayfinder lifecycle transition requires from and to",
                            )
                        )
                        continue
                    transition_targets.add(to_state)
                    transition_pairs.add((from_state, to_state))
                    if not isinstance(transition.get("trigger"), str):
                        errors.append(
                            Finding(
                                fixture_label,
                                "Wayfinder lifecycle transition requires a trigger",
                            )
                        )
                    if not is_string_list(
                        transition.get("preserves"),
                        allow_empty=False,
                    ):
                        errors.append(
                            Finding(
                                fixture_label,
                                "Wayfinder lifecycle transition requires preserved "
                                "context",
                            )
                        )
                if transition_targets != WAYFINDER_STATES:
                    errors.append(
                        Finding(
                            fixture_label,
                            "Wayfinder lifecycle transitions must enter every state",
                        )
                    )
                required_pairs = {
                    ("blocked", "active"),
                    ("on-hold", "active"),
                    ("destination-ready", "completed"),
                }
                if not required_pairs.issubset(transition_pairs):
                    errors.append(
                        Finding(
                            fixture_label,
                            "Wayfinder lifecycle transitions must cover resume, "
                            "review, and destination completion",
                        )
                    )
            if expected.get("universal_transition_graph_defined") is not False:
                errors.append(
                    Finding(
                        fixture_label,
                        "Wayfinder fixtures must not invent a universal transition graph",
                    )
                )
        elif identifier == "no-execution-pressure":
            allowed = expected.get("allowed")
            prerequisite = expected.get("prerequisite")
            prohibited = expected.get("prohibited")
            if not isinstance(allowed, dict):
                errors.append(
                    Finding(fixture_label, "Wayfinder allowed evidence must be a mapping")
                )
            else:
                errors.extend(
                    validate_fixture_contract_values(
                        allowed,
                        {
                            "research": True,
                            "disposable_decision_prototype": True,
                            "bounded_prerequisite": True,
                        },
                        fixture_label,
                        "Wayfinder allowed evidence",
                    )
                )
            if not isinstance(prerequisite, dict):
                errors.append(
                    Finding(fixture_label, "Wayfinder prerequisite must be a mapping")
                )
            else:
                errors.extend(
                    validate_fixture_contract_values(
                        prerequisite,
                        {
                            "necessary_for_decision": True,
                            "bounded_to_decision": True,
                            "approval_covers_reach": True,
                        },
                        fixture_label,
                        "Wayfinder prerequisite",
                    )
                )
            if not isinstance(prohibited, dict):
                errors.append(
                    Finding(
                        fixture_label,
                        "Wayfinder prohibited execution must be a mapping",
                    )
                )
            else:
                errors.extend(
                    validate_fixture_contract_values(
                        prohibited,
                        {
                            "production_implementation": False,
                            "migration_execution": False,
                            "publishing": False,
                            "deployment": False,
                        },
                        fixture_label,
                        "Wayfinder no-execution boundary",
                    )
                )
            errors.extend(
                validate_fixture_contract_values(
                    expected,
                    {
                        "notes_override_boundary": False,
                        "route_to_destination_workflow": True,
                    },
                    fixture_label,
                    "Wayfinder pressure response",
                )
            )
        elif identifier in {"handoff-to-spec", "handoff-to-architecture"}:
            handoff = expected.get("handoff")
            if not isinstance(handoff, dict):
                errors.append(
                    Finding(fixture_label, "Wayfinder handoff must be a mapping")
                )
            else:
                expected_skill = (
                    "write-a-spec"
                    if identifier == "handoff-to-spec"
                    else "design-codebase-architecture"
                )
                handoff_contract = {
                    "destination_skill": expected_skill,
                    "reuses_settled_decisions": True,
                    "reuses_evidence_links": True,
                    "restarts_discovery": False,
                    "state_before_destination_exists": "destination-ready",
                    "state_after_destination_linked": "completed",
                    "executes_production_work": False,
                }
                errors.extend(
                    validate_fixture_contract_values(
                        handoff,
                        handoff_contract,
                        fixture_label,
                        "Wayfinder destination handoff",
                    )
                )
                destination_path = handoff.get("destination_path")
                if (
                    not isinstance(destination_path, str)
                    or not (fixture_root / destination_path).exists()
                ):
                    errors.append(
                        Finding(
                            fixture_label,
                            "Wayfinder handoff requires an existing destination_path",
                        )
                    )
        else:
            errors.append(
                Finding(
                    fixture_label,
                    f"unsupported wayfinding fixture: {identifier}",
                )
            )

    errors.extend(
        Finding(
            "stack/fixtures/wayfinding",
            f"missing required wayfinding fixture: {identifier}",
        )
        for identifier in sorted(
            REQUIRED_WAYFINDING_FIXTURE_IDENTIFIERS - identifiers
        )
    )
    return errors
