"""The user trust config: where it lives, its schema, and how a session reads it.

This module is the executable statement of the spec's R3 and R4
(`docs/specs/2026-11-29-model-tiered-autonomy.md`) and ADR 0007. In version 1
the agent applies these rules itself, as the router describes; the validator
uses this module to check the trust-config fixtures and the tier each
routing fixture records.
"""

from __future__ import annotations

import fnmatch
import json
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from .shared import Finding, load_mapping, relative

CONFIG_VARIABLE = "GOATED_TRUST_CONFIG"
SCHEMA_RELATIVE = Path("stack") / "schemas" / "trust-config.schema.json"
SCHEMA_PATH = Path(__file__).resolve().parents[2] / SCHEMA_RELATIVE


TIERS = ("guarded", "balanced", "trusted")  # lowest first


def lower_tier(first: str, second: str) -> str:
    """Return the lower of two tiers."""

    return min(first, second, key=TIERS.index)


@dataclass(frozen=True)
class ProjectPolicy:
    """What one project allows, after any project-level file is weighed.

    `project_file_status` is `none`, `applied`, or `rejected`; a rejected file changes
    nothing, and `loosened` names each value that made it loosen.
    """

    max_tier: str
    push_guard: bool
    protected_branches: tuple[str, ...]
    grants: tuple[str, ...]
    project_file_status: str
    loosened: tuple[str, ...] = ()


def project_policy(
    user_config: Mapping[str, object],
    project: Mapping[str, str],
    project_file: Mapping[str, object] | None,
) -> ProjectPolicy:
    """Return the policy for `project`, given by its `path` and/or `remote`.

    The user config's entries for the project set the values; when more than
    one matches, the tightest value of each wins. A project-level file may only
    tighten: lower `max_tier`, turn the push guard on, add protected branches,
    or keep fewer grants. One that loosens anything, or breaks the schema, is
    rejected whole and the user values stand.
    """

    entries = [
        entry
        for entry in user_config.get("projects", [])
        if any(key in entry and entry[key] == project.get(key) for key in ("path", "remote"))
    ]
    max_tier = "trusted"
    for entry in entries:
        max_tier = lower_tier(max_tier, entry.get("max_tier", "trusted"))
    push_guard = not entries or any(entry.get("push_guard", True) for entry in entries)
    protected = {branch for entry in entries for branch in entry.get("protected_branches", [])}
    grants = set.intersection(*(set(entry.get("grants", [])) for entry in entries)) if entries else set()
    user_policy = ProjectPolicy(
        max_tier, push_guard, tuple(sorted(protected)), tuple(sorted(grants)), "none"
    )
    if project_file is None:
        return user_policy

    if project_file.get("scope") != "project" or schema_errors(project_file):
        return replace(user_policy, project_file_status="rejected")

    loosened = []
    file_tier = project_file.get("max_tier", max_tier)
    if lower_tier(file_tier, max_tier) != file_tier:
        loosened.append(f"max_tier: {file_tier}")
    file_guard = project_file.get("push_guard", push_guard)
    if push_guard and not file_guard:
        loosened.append("push_guard: false")
    file_grants = set(project_file.get("grants", grants))
    loosened.extend(f"grants: {grant}" for grant in sorted(file_grants - grants))
    if loosened:
        return replace(
            user_policy, project_file_status="rejected", loosened=tuple(sorted(loosened))
        )

    return ProjectPolicy(
        max_tier=file_tier,
        push_guard=file_guard,
        protected_branches=tuple(sorted(protected | set(project_file.get("protected_branches", [])))),
        grants=tuple(sorted(file_grants)),
        project_file_status="applied",
    )


@dataclass(frozen=True)
class TierResolution:
    """A session's tier and its basis, which is all the envelope records.

    `basis` is `declared` (the user named the tier), `harness-stated` (an
    exact name the harness stated), `capped` (an inferred name or a
    family-only match, which cannot reach `trusted`), or `unknown` (no config,
    no name, or no match, so `guarded`).
    """

    tier: str
    basis: str


def resolve_tier(
    user_config: Mapping[str, object] | None,
    *,
    declared_tier: str | None = None,
    harness_model: str | None = None,
    inferred_model: str | None = None,
    max_tier: str = "trusted",
) -> TierResolution:
    """Resolve a session's trust tier by R4 of the tiered-autonomy spec.

    `declared_tier` must come from the user's own prompt or the user-level
    config, never from a project file or tool output. It wins over the
    lookup, but like a looked-up tier it is lowered to the project's
    `max_tier`, so nothing a project holds can raise its own trust. When
    several entries match, an exact name beats a family, and among families
    the lowest tier wins.
    """

    if declared_tier is not None:
        return TierResolution(lower_tier(declared_tier, max_tier), "declared")
    name = harness_model or inferred_model
    if user_config is None or name is None:
        return TierResolution("guarded", "unknown")

    models = user_config.get("models", [])
    exact = [entry["tier"] for entry in models if entry.get("name") == name]
    families = [
        entry["tier"]
        for entry in models
        if "family" in entry and fnmatch.fnmatchcase(name, entry["family"])
    ]
    if exact and harness_model is not None:
        tier, basis = exact[0], "harness-stated"
    elif exact or families:
        tier = exact[0] if exact else min(families, key=TIERS.index)
        tier, basis = lower_tier(tier, "balanced"), "capped"
    else:
        return TierResolution("guarded", "unknown")
    return TierResolution(lower_tier(tier, max_tier), basis)


TIER_DEFAULT_MODES = {
    "trusted": "autonomous",
    "balanced": "risk-adaptive-default",
    "guarded": "approve-batch",
}


def validate_trust_route(
    fixture: Mapping[str, object], fixture_label: str, fixtures_root: Path
) -> list[Finding]:
    """Check a routing fixture's recorded tier against its `trust_inputs`.

    `trust_inputs` holds what the session saw: `config` and `project_file`
    (paths under `stack/fixtures/`, or null), `project`, `declared_tier`,
    `harness_model`, `inferred_model` and `selected_approval_mode`. The
    envelope (`expected`) must record the tier and basis they resolve to, use
    the tier's default approval mode unless the user selected one, and name
    no model.
    """

    inputs = fixture.get("trust_inputs")
    expected = fixture.get("expected", {})
    recorded = expected.get("trust") if isinstance(expected, dict) else None
    if inputs is None and recorded is None:
        return []
    if inputs is None:
        return [Finding(fixture_label, "routing fixture records expected.trust without trust_inputs")]
    if not isinstance(inputs, dict):
        return [Finding(fixture_label, "routing fixture trust_inputs must be a mapping")]
    if not isinstance(recorded, dict) or set(recorded) != {"tier", "basis"}:
        return [Finding(fixture_label, "routing fixture expected.trust records only tier and basis")]

    documents: dict[str, dict | None] = {}
    for key in ("config", "project_file"):
        relative_path = inputs.get(key)
        documents[key] = None
        if relative_path is None:
            continue
        if not (fixtures_root / relative_path).is_file():
            return [Finding(
                fixture_label,
                f"routing fixture trust_inputs.{key} names a missing file: {relative_path}",
            )]
        documents[key], load_errors = load_mapping(fixtures_root / relative_path, relative_path)
        if load_errors:
            return load_errors

    config = documents["config"]
    max_tier = "trusted"
    if config is not None and inputs.get("project"):
        max_tier = project_policy(config, inputs["project"], documents["project_file"]).max_tier
    resolution = resolve_tier(
        config,
        declared_tier=inputs.get("declared_tier"),
        harness_model=inputs.get("harness_model"),
        inferred_model=inputs.get("inferred_model"),
        max_tier=max_tier,
    )

    errors = []
    if (recorded["tier"], recorded["basis"]) != (resolution.tier, resolution.basis):
        errors.append(Finding(
            fixture_label,
            f"routing fixture records {recorded['tier']} ({recorded['basis']}), but its "
            f"trust inputs resolve to {resolution.tier} ({resolution.basis})",
        ))
    selected = inputs.get("selected_approval_mode")
    approval = expected.get("approval")
    mode = approval.get("mode") if isinstance(approval, dict) else None
    default = TIER_DEFAULT_MODES.get(recorded["tier"])
    if selected is None and mode != default:
        errors.append(Finding(
            fixture_label,
            f"routing fixture approval mode {mode} is not the {recorded['tier']} tier's "
            f"default, {default}, and the user selected no mode",
        ))
    elif selected is not None and mode != selected:
        errors.append(Finding(
            fixture_label,
            f"routing fixture approval mode {mode} is not the mode the user selected, {selected}",
        ))

    names = {inputs.get("harness_model"), inputs.get("inferred_model")}
    for entry in (config or {}).get("models", []):
        names.add(entry.get("name"))
        names.add(entry.get("family", "").rstrip("*-") or None)
    envelope = yaml.safe_dump(expected).lower()
    errors.extend(
        Finding(fixture_label, f"routing fixture envelope contains a model name: {name}")
        for name in sorted(name for name in names if name and name.lower() in envelope)
    )
    return errors


def validate_trust_config_fixtures(repo: Path) -> list[Finding]:
    """Check every trust-config fixture against the schema."""

    errors = []
    for path in sorted((repo / "stack" / "fixtures" / "trust-config").glob("*.yaml")):
        label = relative(path, repo)
        document, load_errors = load_mapping(path, label)
        errors.extend(load_errors)
        if document is not None:
            errors.extend(Finding(label, f"trust config schema violation at {message}")
                          for message in schema_errors(document, repo / SCHEMA_RELATIVE))
    return errors


def trust_config_path(environ: Mapping[str, str], home: Path) -> Path:
    """Return the user config's path: `GOATED_TRUST_CONFIG` when set, else `~/.goated/trust.yaml`."""

    override = environ.get(CONFIG_VARIABLE, "").strip()
    if override:
        return Path(override)
    return home / ".goated" / "trust.yaml"


def schema_errors(document: object, schema_path: Path = SCHEMA_PATH) -> list[str]:
    """Return one message per schema violation in a user config or project file."""

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    return [
        f"{'.'.join(str(part) for part in error.absolute_path) or '<root>'}: {error.message}"
        for error in sorted(validator.iter_errors(document), key=lambda e: list(map(str, e.absolute_path)))
    ]
