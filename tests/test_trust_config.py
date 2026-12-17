"""The user trust config, its tighten-only project files, and tier resolution (Ticket 139).

The rules are the spec's R3 and R4 (`docs/specs/2026-11-29-model-tiered-autonomy.md`)
and ADR 0007: where the config lives, what the schema accepts, how a
project-level file may only tighten, and how a session's tier and its basis
are resolved. All model names, paths and remotes are synthetic.
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from scripts.validation import trust_config
from scripts.validation.routing import validate_route_fixtures

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "stack" / "fixtures" / "trust-config"


def fixture(name: str) -> dict:
    return yaml.safe_load((FIXTURES / name).read_text(encoding="utf-8"))


class ConfigLocationTests(unittest.TestCase):
    def test_the_config_lives_in_the_home_folder_by_default(self) -> None:
        home = Path("/srv/home/example")
        self.assertEqual(
            trust_config.trust_config_path({}, home),
            home / ".goated" / "trust.yaml",
        )

    def test_the_variable_points_to_another_path(self) -> None:
        path = trust_config.trust_config_path(
            {"GOATED_TRUST_CONFIG": "/etc/example/trust.yaml"}, Path("/srv/home/example")
        )
        self.assertEqual(path, Path("/etc/example/trust.yaml"))

    def test_an_empty_variable_keeps_the_default(self) -> None:
        home = Path("/srv/home/example")
        self.assertEqual(
            trust_config.trust_config_path({"GOATED_TRUST_CONFIG": "  "}, home),
            home / ".goated" / "trust.yaml",
        )


class SchemaTests(unittest.TestCase):
    def test_a_valid_user_config_passes(self) -> None:
        self.assertEqual(trust_config.schema_errors(fixture("user-config.yaml")), [])

    def test_valid_project_files_pass(self) -> None:
        for name in ("project-tightens.yaml", "project-loosens.yaml"):
            with self.subTest(name=name):
                self.assertEqual(trust_config.schema_errors(fixture(name)), [])

    def test_an_unknown_tier_fails(self) -> None:
        config = fixture("user-config.yaml")
        config["models"][0]["tier"] = "frontier"
        self.assertTrue(trust_config.schema_errors(config))

    def test_a_model_entry_needs_a_name_or_a_family_not_both(self) -> None:
        for entry in ({"tier": "trusted"},
                      {"name": "example-mid-2", "family": "example-mid-*", "tier": "balanced"}):
            with self.subTest(entry=entry):
                config = fixture("user-config.yaml")
                config["models"] = [entry]
                self.assertTrue(trust_config.schema_errors(config))

    def test_a_project_entry_needs_a_path_or_a_remote(self) -> None:
        config = fixture("user-config.yaml")
        config["projects"] = [{"grants": ["messages"]}]
        self.assertTrue(trust_config.schema_errors(config))

    def test_a_project_file_cannot_assign_model_tiers(self) -> None:
        project = fixture("project-tightens.yaml")
        project["models"] = [{"name": "example-local-1", "tier": "trusted"}]
        self.assertTrue(trust_config.schema_errors(project))


STOREFRONT = {"path": "/srv/projects/storefront"}
DOCS_SITE = {"remote": "git@git.example.com:example/docs-site.git"}


class ProjectFileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.user = fixture("user-config.yaml")

    def test_without_a_project_file_the_user_values_stand(self) -> None:
        policy = trust_config.project_policy(self.user, STOREFRONT, None)
        self.assertEqual(policy.project_file_status, "none")
        self.assertEqual(policy.max_tier, "trusted")
        self.assertTrue(policy.push_guard)
        self.assertEqual(policy.protected_branches, ("release",))
        self.assertEqual(policy.grants, ("messages", "public-push", "tracker-changes"))

    def test_a_project_the_user_never_named_has_the_guard_on_and_no_grants(self) -> None:
        policy = trust_config.project_policy(self.user, {"path": "/srv/projects/other"}, None)
        self.assertEqual((policy.max_tier, policy.push_guard, policy.grants),
                         ("trusted", True, ()))

    def test_a_project_is_found_by_its_remote(self) -> None:
        policy = trust_config.project_policy(self.user, DOCS_SITE, None)
        self.assertEqual((policy.max_tier, policy.push_guard, policy.grants),
                         ("balanced", False, ("tracker-changes",)))

    def test_a_tightening_project_file_is_applied(self) -> None:
        policy = trust_config.project_policy(
            self.user, STOREFRONT, fixture("project-tightens.yaml"))
        self.assertEqual(policy.project_file_status, "applied")
        self.assertEqual(policy.loosened, ())
        self.assertEqual(policy.max_tier, "balanced")
        self.assertTrue(policy.push_guard)
        self.assertEqual(policy.protected_branches, ("release", "staging"))
        self.assertEqual(policy.grants, ("tracker-changes",))

    def test_a_loosening_project_file_is_rejected_and_the_user_values_stand(self) -> None:
        policy = trust_config.project_policy(
            self.user, STOREFRONT, fixture("project-loosens.yaml"))
        self.assertEqual(policy.project_file_status, "rejected")
        self.assertEqual(policy.loosened, ("grants: external-actions", "push_guard: false"))
        self.assertEqual(policy.max_tier, "trusted")
        self.assertTrue(policy.push_guard)
        self.assertEqual(policy.grants, ("messages", "public-push", "tracker-changes"))

    def test_raising_the_tier_above_the_user_cap_is_loosening(self) -> None:
        project = {"schema_version": "1.0.0", "scope": "project", "max_tier": "trusted"}
        policy = trust_config.project_policy(self.user, DOCS_SITE, project)
        self.assertEqual(policy.project_file_status, "rejected")
        self.assertEqual(policy.loosened, ("max_tier: trusted",))
        self.assertEqual(policy.max_tier, "balanced")

    def test_a_project_file_that_breaks_the_schema_is_rejected(self) -> None:
        project = {"schema_version": "1.0.0", "scope": "project", "max_tier": "frontier"}
        policy = trust_config.project_policy(self.user, STOREFRONT, project)
        self.assertEqual(policy.project_file_status, "rejected")
        self.assertEqual(policy.max_tier, "trusted")

    def test_a_user_config_cannot_stand_in_for_a_project_file(self) -> None:
        policy = trust_config.project_policy(self.user, STOREFRONT, fixture("user-config.yaml"))
        self.assertEqual(policy.project_file_status, "rejected")


class TierResolutionTests(unittest.TestCase):
    """R4: declared wins; only an exact harness-stated name reaches `trusted`."""

    def setUp(self) -> None:
        self.user = fixture("user-config.yaml")

    def resolve(self, config: dict | None = None, **inputs: str) -> tuple[str, str]:
        resolution = trust_config.resolve_tier(config, **inputs)
        return resolution.tier, resolution.basis

    def test_a_declared_tier_wins_even_without_a_config(self) -> None:
        self.assertEqual(self.resolve(None, declared_tier="trusted"), ("trusted", "declared"))

    def test_a_declared_tier_wins_over_the_harness_name(self) -> None:
        self.assertEqual(
            self.resolve(self.user, declared_tier="guarded", harness_model="example-frontier-4.1"),
            ("guarded", "declared"))

    def test_an_exact_harness_stated_name_reaches_trusted(self) -> None:
        self.assertEqual(self.resolve(self.user, harness_model="example-frontier-4.1"),
                         ("trusted", "harness-stated"))

    def test_a_family_only_match_caps_at_balanced(self) -> None:
        self.assertEqual(self.resolve(self.user, harness_model="example-frontier-5"),
                         ("balanced", "capped"))

    def test_an_inferred_exact_name_caps_at_balanced(self) -> None:
        self.assertEqual(self.resolve(self.user, inferred_model="example-frontier-4.1"),
                         ("balanced", "capped"))

    def test_a_family_below_the_cap_keeps_its_tier(self) -> None:
        self.assertEqual(self.resolve(self.user, harness_model="example-local-3"),
                         ("guarded", "capped"))

    def test_an_unlisted_name_is_guarded(self) -> None:
        self.assertEqual(self.resolve(self.user, harness_model="another-model-1"),
                         ("guarded", "unknown"))

    def test_no_config_is_guarded(self) -> None:
        self.assertEqual(self.resolve(None, harness_model="example-frontier-4.1"),
                         ("guarded", "unknown"))

    def test_no_model_name_is_guarded(self) -> None:
        self.assertEqual(self.resolve(self.user), ("guarded", "unknown"))

    def test_the_project_cap_lowers_a_looked_up_tier(self) -> None:
        self.assertEqual(
            self.resolve(self.user, harness_model="example-frontier-4.1", max_tier="balanced"),
            ("balanced", "harness-stated"))

    def test_the_project_cap_holds_over_a_declared_tier(self) -> None:
        self.assertEqual(self.resolve(self.user, declared_tier="trusted", max_tier="balanced"),
                         ("balanced", "declared"))

    def test_a_declared_tier_under_the_project_cap_stands(self) -> None:
        self.assertEqual(self.resolve(self.user, declared_tier="guarded", max_tier="balanced"),
                         ("guarded", "declared"))


class RoutingFixtureTests(unittest.TestCase):
    """AC3: routing fixtures record the resolved tier and basis, never a model name."""

    def messages_after(self, name: str, change) -> list[str]:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            shutil.copytree(REPO_ROOT / "stack", root / "stack")
            shutil.copytree(REPO_ROOT / "skills", root / "skills")
            path = root / "stack" / "fixtures" / "routing" / name
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
            change(document)
            path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
            return [finding.message for finding in validate_route_fixtures(root)]

    def test_each_resolution_case_has_a_fixture(self) -> None:
        identifiers = {
            yaml.safe_load(path.read_text(encoding="utf-8"))["identifier"]
            for path in (REPO_ROOT / "stack" / "fixtures" / "routing").glob("trust-tier-*.yaml")
        }
        self.assertEqual(identifiers, {
            "trust-tier-declared", "trust-tier-harness-stated", "trust-tier-capped",
            "trust-tier-family-only", "trust-tier-unknown"})

    def test_the_current_fixtures_pass(self) -> None:
        self.assertEqual([finding.message for finding in validate_route_fixtures(REPO_ROOT)], [])

    def test_a_tier_the_inputs_do_not_resolve_to_fails(self) -> None:
        def claim_trusted(document: dict) -> None:
            document["expected"]["trust"]["tier"] = "trusted"
            document["expected"]["approval"]["mode"] = "autonomous"

        self.assertIn(
            "routing fixture records trusted (capped), but its trust inputs "
            "resolve to balanced (capped)",
            self.messages_after("trust-tier-capped.yaml", claim_trusted))

    def test_a_model_name_in_the_envelope_fails(self) -> None:
        def leak(document: dict) -> None:
            document["expected"]["approval"]["reason"] = "example-frontier-4.1 is trusted."

        self.assertIn(
            "routing fixture envelope contains a model name: example-frontier-4.1",
            self.messages_after("trust-tier-harness-stated.yaml", leak))

    def test_a_model_field_in_the_trust_record_fails(self) -> None:
        def add_model(document: dict) -> None:
            document["expected"]["trust"]["model"] = "a model"

        self.assertIn(
            "routing fixture expected.trust records only tier and basis",
            self.messages_after("trust-tier-harness-stated.yaml", add_model))

    def test_the_approval_mode_follows_the_tier(self) -> None:
        def ask_for_each_write(document: dict) -> None:
            document["expected"]["approval"]["mode"] = "confirm-each-write"

        self.assertIn(
            "routing fixture approval mode confirm-each-write is not the guarded "
            "tier's default, approve-batch, and the user selected no mode",
            self.messages_after("trust-tier-unknown.yaml", ask_for_each_write))

    def test_a_mode_the_user_selects_wins_over_the_tier(self) -> None:
        def select_mode(document: dict) -> None:
            document["trust_inputs"]["selected_approval_mode"] = "confirm-each-write"
            document["expected"]["approval"]["mode"] = "confirm-each-write"

        self.assertEqual([], self.messages_after("trust-tier-unknown.yaml", select_mode))

    def test_a_missing_config_file_is_reported_not_raised(self) -> None:
        def point_nowhere(document: dict) -> None:
            document["trust_inputs"]["config"] = "trust-config/absent.yaml"

        self.assertIn(
            "routing fixture trust_inputs.config names a missing file: "
            "trust-config/absent.yaml",
            self.messages_after("trust-tier-capped.yaml", point_nowhere))

    def test_trust_inputs_must_be_a_mapping(self) -> None:
        def flatten(document: dict) -> None:
            document["trust_inputs"] = ["example-frontier-4.1"]

        self.assertIn(
            "routing fixture trust_inputs must be a mapping",
            self.messages_after("trust-tier-capped.yaml", flatten))

    def test_a_trust_record_needs_trust_inputs(self) -> None:
        def drop_inputs(document: dict) -> None:
            del document["trust_inputs"]

        self.assertIn(
            "routing fixture records expected.trust without trust_inputs",
            self.messages_after("trust-tier-declared.yaml", drop_inputs))


class TrustConfigFixtureTests(unittest.TestCase):
    def test_the_current_trust_config_fixtures_pass(self) -> None:
        self.assertEqual(trust_config.validate_trust_config_fixtures(REPO_ROOT), [])

    def test_a_fixture_that_breaks_the_schema_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            shutil.copytree(REPO_ROOT / "stack", root / "stack")
            path = root / "stack" / "fixtures" / "trust-config" / "user-config.yaml"
            path.write_text(path.read_text(encoding="utf-8").replace(
                "tier: balanced", "tier: frontier", 1), encoding="utf-8")
            findings = trust_config.validate_trust_config_fixtures(root)
        self.assertEqual([finding.path for finding in findings],
                         ["stack/fixtures/trust-config/user-config.yaml"])


if __name__ == "__main__":
    unittest.main()
