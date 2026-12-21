"""Tests for skill kinds and script entries in the registry (Ticket 150).

The deterministic-skills spec (R1) gives every skill a `kind` and every
script an entry, and has the validator fail each way the two can drift from
the skill folders and golden fixtures. Each failure has a near miss beside
it: the smallest change that makes the same registry valid again.
"""

from __future__ import annotations

import importlib.util
import shutil
import sys
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path

import yaml

import usage_log_guard  # noqa: F401  # loads the core's reader, so never the user's log
from scripts.validate_skills import validate_registry


REPO_ROOT = Path(__file__).resolve().parents[1]
CLEANUP_DIR = Path("skills") / "engineering" / "documentation-cleanup"
TDD_DIR = Path("skills") / "engineering" / "tdd"
GOLDEN = "stack/fixtures/scripts/documentation-cleanup/inventory-docs"


def load_registry(root: Path) -> dict:
    return yaml.safe_load(
        (root / "stack" / "goated-stack.yaml").read_text(encoding="utf-8")
    )


def skill_entry(registry: dict, name: str) -> dict:
    return next(entry for entry in registry["skills"] if entry["name"] == name)


def run_with(change: Callable[[Path, dict], None]) -> list[str]:
    """Copy the stack and skills, apply a change, and validate the registry."""

    with tempfile.TemporaryDirectory() as temporary_directory:
        root = Path(temporary_directory)
        shutil.copytree(REPO_ROOT / "stack", root / "stack")
        shutil.copytree(REPO_ROOT / "skills", root / "skills")
        registry = load_registry(root)
        change(root, registry)
        (root / "stack" / "goated-stack.yaml").write_text(
            yaml.safe_dump(registry, sort_keys=False),
            encoding="utf-8",
        )
        return [finding.format() for finding in validate_registry(root)]


def no_change(root: Path, registry: dict) -> None:
    pass


class CurrentRegistryTests(unittest.TestCase):
    def test_every_skill_has_a_kind(self) -> None:
        registry = load_registry(REPO_ROOT)
        kinds = {entry["name"]: entry.get("kind") for entry in registry["skills"]}
        self.assertEqual(
            {name for name, kind in kinds.items() if kind is None}, set()
        )
        # Skills that ship scripts; the validator checks that every kind
        # matches its scripts list. One skill per line, in alphabetical order,
        # so tickets that each add a hybrid merge cleanly (Ticket 161).
        hybrids = {
            "code-migrations",
            "code-security-review",
            "context-matrix-map",
            "doc-sync",
            "documentation-cleanup",
            "framework-agnostic-skill-creator",
            "project-standards-calibration",
            "quality-gates",
            "release-versioning",
            "resolving-merge-conflicts",
            "spec-to-tickets",
        }
        self.assertEqual({name for name in hybrids if kinds[name] == "hybrid"}, hybrids)
        others = {kind for name, kind in kinds.items() if name not in hybrids}
        self.assertEqual(others, {"judgment"})

    def test_documentation_cleanup_lists_its_script(self) -> None:
        entry = skill_entry(load_registry(REPO_ROOT), "documentation-cleanup")
        self.assertEqual(
            entry["scripts"],
            [
                {
                    "path": "scripts/inventory_docs.py",
                    "tier": "goated",
                    "writes": False,
                    "golden": GOLDEN,
                }
            ],
        )

    def test_the_real_registry_passes(self) -> None:
        self.assertEqual(run_with(no_change), [])

    def test_a_skill_without_a_kind_is_a_schema_violation(self) -> None:
        def change(root: Path, registry: dict) -> None:
            del skill_entry(registry, "tdd")["kind"]

        messages = run_with(change)
        self.assertEqual(len(messages), 1)
        self.assertIn("'kind' is a required property", messages[0])

    def test_the_schema_version_is_bumped(self) -> None:
        self.assertEqual(load_registry(REPO_ROOT)["schema_version"], "1.1.0")


def cleanup_script(registry: dict) -> dict:
    return skill_entry(registry, "documentation-cleanup")["scripts"][0]


def add_dry_run_case(root: Path) -> None:
    case = root / GOLDEN / "dry-run"
    case.mkdir()
    (case / "case.yaml").write_text("args: [--repo, .]\ndry_run: true\n", encoding="utf-8")
    (case / "expected.txt").write_text("", encoding="utf-8")


class ValidatorTests(unittest.TestCase):
    """Each R1 violation fails, beside the near miss that passes."""

    def assert_one(self, change: Callable[[Path, dict], None], *parts: str) -> None:
        messages = run_with(change)
        self.assertEqual(len(messages), 1, messages)
        for part in parts:
            self.assertIn(part, messages[0])

    def test_a_listed_script_that_is_missing_fails(self) -> None:
        def change(root: Path, registry: dict) -> None:
            (root / CLEANUP_DIR / "scripts" / "inventory_docs.py").unlink()

        self.assert_one(change, "listed script does not exist", "inventory_docs.py")

    def test_a_file_under_scripts_that_is_not_listed_fails(self) -> None:
        def change(root: Path, registry: dict) -> None:
            (root / CLEANUP_DIR / "scripts" / "helper.py").write_text("", encoding="utf-8")

        self.assert_one(change, "not listed in the registry", "helper.py")

    def test_bytecode_and_hidden_files_under_scripts_need_no_entry(self) -> None:
        def change(root: Path, registry: dict) -> None:
            scripts = root / CLEANUP_DIR / "scripts"
            (scripts / "__pycache__").mkdir()
            (scripts / "__pycache__" / "inventory_docs.cpython-313.pyc").write_bytes(b"")
            (scripts / ".DS_Store").write_bytes(b"")

        self.assertEqual(run_with(change), [])

    def test_a_script_whose_golden_folder_is_missing_fails(self) -> None:
        def change(root: Path, registry: dict) -> None:
            shutil.rmtree(root / GOLDEN)

        self.assert_one(change, "no golden fixture", "inventory_docs.py", GOLDEN)

    def test_a_golden_folder_with_a_malformed_case_fails(self) -> None:
        def change(root: Path, registry: dict) -> None:
            (root / GOLDEN / "json" / "expected.txt").unlink()

        self.assert_one(change, "no golden fixture", "expected.txt")

    def test_a_golden_folder_inside_a_skill_folder_is_a_schema_violation(self) -> None:
        def change(root: Path, registry: dict) -> None:
            cleanup_script(registry)["golden"] = f"{CLEANUP_DIR.as_posix()}/golden"

        self.assert_one(change, "registry schema violation")

    def test_a_judgment_skill_that_lists_scripts_fails(self) -> None:
        def change(root: Path, registry: dict) -> None:
            skill_entry(registry, "documentation-cleanup")["kind"] = "judgment"

        self.assert_one(change, "documentation-cleanup", "judgment", "lists scripts")

    def test_a_hybrid_or_deterministic_skill_without_scripts_fails(self) -> None:
        for kind in ("hybrid", "deterministic"):
            with self.subTest(kind=kind):
                def change(root: Path, registry: dict, kind: str = kind) -> None:
                    skill_entry(registry, "tdd")["kind"] = kind

                self.assert_one(change, "tdd", kind, "lists no scripts")

    def test_a_deterministic_skill_with_scripts_passes(self) -> None:
        def change(root: Path, registry: dict) -> None:
            skill_entry(registry, "documentation-cleanup")["kind"] = "deterministic"

        self.assertEqual(run_with(change), [])

    def test_a_goated_tier_script_importing_outside_the_standard_library_fails(self) -> None:
        def change(root: Path, registry: dict) -> None:
            script = root / CLEANUP_DIR / "scripts" / "inventory_docs.py"
            text = script.read_text(encoding="utf-8")
            script.write_text(text.replace("import json\n", "import json\nimport yaml\n"), encoding="utf-8")

        self.assert_one(change, "standard library", "'yaml'", "inventory_docs.py")

    def test_a_goated_tier_script_importing_a_module_beside_it_passes(self) -> None:
        def change(root: Path, registry: dict) -> None:
            scripts = root / CLEANUP_DIR / "scripts"
            (scripts / "doc_roles.py").write_text("ROLES = ()\n", encoding="utf-8")
            script = scripts / "inventory_docs.py"
            text = script.read_text(encoding="utf-8")
            script.write_text(text.replace("import json\n", "import json\nimport doc_roles\n"), encoding="utf-8")
            skill_entry(registry, "documentation-cleanup")["scripts"].append(
                {"path": "scripts/doc_roles.py", "tier": "goated", "writes": False, "golden": GOLDEN}
            )

        self.assertEqual(run_with(change), [])

    def test_a_writing_script_without_a_dry_run_case_fails(self) -> None:
        def change(root: Path, registry: dict) -> None:
            cleanup_script(registry)["writes"] = True

        self.assert_one(change, "writes", "dry-run", "inventory_docs.py")

    def test_a_writing_script_with_a_dry_run_case_passes(self) -> None:
        def change(root: Path, registry: dict) -> None:
            cleanup_script(registry)["writes"] = True
            add_dry_run_case(root)

        self.assertEqual(run_with(change), [])

    def test_a_toolchain_script_must_name_its_tool(self) -> None:
        def change(root: Path, registry: dict) -> None:
            cleanup_script(registry)["tier"] = "toolchain"

        self.assert_one(change, "registry schema violation", "'tool' is a required property")

    def test_a_toolchain_script_may_import_anything(self) -> None:
        def change(root: Path, registry: dict) -> None:
            cleanup_script(registry).update(tier="toolchain", tool="python")
            script = root / CLEANUP_DIR / "scripts" / "inventory_docs.py"
            text = script.read_text(encoding="utf-8")
            script.write_text(text.replace("import json\n", "import json\nimport yaml\n"), encoding="utf-8")

        self.assertEqual(run_with(change), [])


class CoreRegistryReaderTests(unittest.TestCase):
    """The enforcement core's registry reader and `kind` and `scripts` (spec
    R1, AC2; Ticket 154): its references are the same with or without them,
    its public `load_scripts` reads each skill's script paths as a full YAML
    parser does, and every field of them, `kind` included, stays inside the
    YAML subset it parses, read to the same values."""

    READER = REPO_ROOT / "adapters" / "core" / "goated_core" / "reference_reads.py"

    def setUp(self) -> None:
        spec = importlib.util.spec_from_file_location("_reader_under_test", self.READER)
        self.reader = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = self.reader
        self.addCleanup(sys.modules.pop, spec.name, None)
        spec.loader.exec_module(self.reader)

    def test_the_reader_reads_the_real_registry_with_its_new_fields(self) -> None:
        registry = REPO_ROOT / "stack" / "goated-stack.yaml"
        data = yaml.safe_load(registry.read_text(encoding="utf-8"))
        self.assertTrue(any("scripts" in skill for skill in data["skills"]))
        expected = [
            (skill["name"], entry["file"], entry["signal"])
            for skill in data["skills"]
            for entry in skill.get("references", []) if "signal" in entry
        ]

        found = [(r.skill, r.file, r.signal) for r in self.reader.load(registry)]

        self.assertEqual(found, expected)

    def test_the_new_fields_parse_as_yaml_parses_them(self) -> None:
        # The reader's public `load_scripts` reads each skill's scripts, and
        # must agree with a full YAML parser on them.
        text = (REPO_ROOT / "stack" / "goated-stack.yaml").read_text(encoding="utf-8")
        extra = (
            "  - name: demo\n    path: skills/engineering/demo/SKILL.md\n    kind: hybrid\n"
            "    scripts:\n      - path: scripts/apply.py\n        tier: toolchain\n"
            "        writes: true\n        golden: stack/fixtures/scripts/demo/apply\n"
            "        tool: ast-grep\n        ci: false\n"
        )
        for registry in (text, "skills:\n" + extra):
            with self.subTest(registry=registry[:20]), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "goated-stack.yaml"
                path.write_text(registry, encoding="utf-8")
                ours = self.reader.load_scripts(path)
                parsed = yaml.safe_load(registry)["skills"]
                theirs = {s["name"]: tuple(e["path"] for e in s["scripts"])
                          for s in parsed if s.get("scripts")}
                self.assertTrue(theirs)
                self.assertEqual(ours, theirs)
                # No public reader returns `kind` or a script's `tier`,
                # `writes`, `tool` or `ci`, so the private parse `load` runs
                # checks they read to YAML's values, for a later rule that
                # reads them.
                subset = self.reader._parse_yaml(registry)["skills"]
                pick = lambda skills: [(s.get("kind"), s.get("scripts")) for s in skills]
                self.assertEqual(pick(subset), pick(parsed))
        # Near miss: a script entry with no path is not the registry's shape.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "goated-stack.yaml"
            path.write_text("skills:\n" + extra.replace("path: scripts/apply.py", "tier2: x"),
                            encoding="utf-8")
            with self.assertRaises(self.reader.RegistryUnreadable):
                self.reader.load_scripts(path)

    def test_a_registry_with_scripts_gives_the_same_references_as_without(self) -> None:
        base = (
            "skills:\n  - name: tdd\n    path: skills/engineering/tdd/SKILL.md\n"
            "    kind: judgment\n    references:\n      - file: test-design.md\n"
            "        signal:\n          kind: edit-of-file-kind\n          file_kind: test\n"
        )
        scripts = (
            "  - name: demo\n    path: skills/engineering/demo/SKILL.md\n    kind: deterministic\n"
            "    scripts:\n      - path: scripts/check.py\n        tier: goated\n"
            "        writes: false\n        golden: stack/fixtures/scripts/demo/check\n"
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            plain, extended = Path(temporary_directory) / "a.yaml", Path(temporary_directory) / "b.yaml"
            plain.write_text(base, encoding="utf-8")
            extended.write_text(base + scripts, encoding="utf-8")
            self.assertEqual(self.reader.load(extended), self.reader.load(plain))


if __name__ == "__main__":
    unittest.main()
