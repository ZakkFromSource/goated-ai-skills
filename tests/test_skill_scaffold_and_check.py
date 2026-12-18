"""The skill creator's scaffold and check agree with the repo validator (Ticket 152).

`check.py` runs a subset of `scripts/validate_skills.py`'s skill-package
rules with only the standard library, so a project without this repo can
check its skills. These tests hold the two to the same findings on shared
fixtures: the check's golden inputs, a fresh scaffold, and this repo's own
skills. `scaffold.py`'s output passes the validator once its description is
filled in.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from scripts.validation.skill_packages import validate_skill_packages


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL = REPO_ROOT / "skills" / "agent-workflows" / "framework-agnostic-skill-creator"
CHECK = SKILL / "scripts" / "check.py"
SCAFFOLD = SKILL / "scripts" / "scaffold.py"
CHECK_GOLDEN = REPO_ROOT / "stack" / "fixtures" / "scripts" / "framework-agnostic-skill-creator" / "check"


def run(script: Path, cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=False,
    )


def load_check():
    spec = importlib.util.spec_from_file_location("skill_check", CHECK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_findings(root: Path) -> tuple[list[str], list[str]]:
    """The check's errors and notes for `root/skills`, in the validator's form."""

    result = run(CHECK, root, "skills", "--json")
    if result.returncode == 2:
        raise AssertionError(result.stderr)
    report = json.loads(result.stdout)

    def form(item: dict) -> str:
        location = item["path"] if item["line"] is None else f"{item['path']}:{item['line']}"
        return f"{location}: {item['message']}"

    return sorted(map(form, report["findings"])), sorted(map(form, report["notes"]))


def validator_findings(root: Path) -> tuple[list[str], list[str]]:
    result = validate_skill_packages(root)
    return (
        sorted(finding.format() for finding in result.errors),
        sorted(finding.format() for finding in result.review_notes),
    )


PARSE_ERROR = "frontmatter YAML parse error"


def same_rule(findings: list[str]) -> list[str]:
    """Findings with each parse error's detail dropped: the check and PyYAML
    agree that a file does not parse, not on how they word why."""

    return [
        finding.split(PARSE_ERROR, 1)[0] + PARSE_ERROR if PARSE_ERROR in finding else finding
        for finding in findings
    ]


def assert_check_agrees(test: unittest.TestCase, root: Path) -> tuple[list[str], list[str]]:
    errors, notes = validator_findings(root)
    check_errors, check_notes = check_findings(root)
    test.assertEqual((same_rule(check_errors), check_notes), (same_rule(errors), notes))
    return errors, notes


# Written at test time, not kept as a fixture file: the validator's docs
# drift scan reports legacy keys found in any tracked text file.
LEGACY_KEYS_SKILL = """---
name: legacy-keys
description: Use when a skill still carries legacy and experimental keys.
category: engineering
classification: x
status: draft
triggers: x
outputs: x
depends_on: x
adapters: x
allowed-tools: Read
metadata:
  goated-category: engineering
---

## Dependencies

## Output Contract
"""


class AgreementTests(unittest.TestCase):
    def test_check_and_validator_agree_on_every_golden_input(self) -> None:
        inputs = sorted(path for path in CHECK_GOLDEN.glob("*/input") if (path / "skills").is_dir())
        self.assertGreaterEqual(len(inputs), 3)
        seen: list[str] = []
        for folder in inputs:
            with self.subTest(case=folder.parent.name):
                errors, notes = assert_check_agrees(self, folder)
                seen += errors + notes
        # Every copied rule the golden inputs can carry fires at least once.
        for rule in (
            "missing YAML frontmatter", "unterminated YAML frontmatter", PARSE_ERROR,
            "frontmatter must be a mapping", "VS Code-only frontmatter key",
            "experimental frontmatter key", "unexpected frontmatter key",
            "optional frontmatter key requires human review", "must be a non-empty string",
            "frontmatter 'metadata' must be a mapping", "metadata contains unexpected key",
            "is not one of", "must match category folder", "missing required body section",
            "relative Markdown link target does not exist",
        ):
            self.assertTrue(any(rule in finding for finding in seen), rule)

    def test_check_and_validator_agree_on_legacy_and_experimental_keys(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            skill = root / "skills" / "engineering" / "legacy-keys" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(LEGACY_KEYS_SKILL, encoding="utf-8")
            errors, _ = assert_check_agrees(self, root)
        self.assertEqual(sum("banned GOATED legacy frontmatter key" in error for error in errors), 7)
        self.assertTrue(any("experimental frontmatter key is not allowed: allowed-tools" in e for e in errors))

    def test_check_copies_the_validators_rule_sets(self) -> None:
        from scripts.validation import skill_packages

        check = load_check()
        self.assertEqual(check.PUBLIC_CATEGORIES, skill_packages.PUBLIC_CATEGORIES)
        self.assertEqual(check.REQUIRED_SECTIONS, skill_packages.REQUIRED_SECTIONS)
        self.assertEqual(check.REQUIRED_KEYS, skill_packages.REQUIRED_FRONTMATTER_KEYS)
        self.assertEqual(check.REVIEW_KEYS, skill_packages.OPTIONAL_REVIEW_KEYS)
        self.assertEqual(check.BANNED_KEYS, skill_packages.BANNED_TOP_LEVEL_KEYS)
        self.assertEqual(check.VSCODE_ONLY_KEYS, skill_packages.VSCODE_ONLY_KEYS)
        self.assertEqual(check.EXPERIMENTAL_KEYS, skill_packages.EXPERIMENTAL_KEYS)

    def test_a_skill_with_no_relative_path_is_shown_absolute(self) -> None:
        check = load_check()
        path = Path(__file__)
        with mock.patch.object(check.os.path, "relpath", side_effect=ValueError("path is on mount 'D:'")):
            self.assertEqual(check.display_path(path), path.resolve().as_posix())

    def test_check_finds_nothing_in_this_repos_skills(self) -> None:
        result = run(CHECK, REPO_ROOT, "skills")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("no findings", result.stdout)

    def test_check_reads_every_real_frontmatter_as_yaml_does(self) -> None:
        check = load_check()
        for path in sorted((REPO_ROOT / "skills").glob("*/*/SKILL.md")):
            lines = path.read_text(encoding="utf-8").splitlines()
            text = "\n".join(lines[1:lines.index("---", 1)])
            with self.subTest(skill=path.parent.name):
                self.assertEqual(check.parse_frontmatter_yaml(text), yaml.safe_load(text))

    def test_check_reads_the_scalar_forms_skills_use_as_yaml_does(self) -> None:
        check = load_check()
        samples = [
            "name: demo\ndescription: Use when x.\nmetadata:\n  goated-category: engineering",
            "name: 'it''s'\ndescription: \"quoted \\\"text\\\"\"",
            "name: 12\ndescription: true\nmetadata:",
            "name: ~\ndescription: null\nlicense: MIT # trailing comment",
            "# a comment\nname: demo\n\nmetadata:\n  goated-category: engineering\n  extra: 1.5",
            "name: demo\nallowed-tools:\n  - Read\n  - Write",
            "name: demo\ndescription: >-\n  Folded\n  text",
            "name: demo\ndescription: |\n  Literal\n  text",
            "description: |-\n  Kept\nname: demo\ndetail: >\n  Folded\n\n  paragraph\nlast: x",
            "name: demo\ndescription: Use when a\n  wrapped line\n    goes on\nmetadata:\n  goated-category: engineering",
            "description: a\n\n  b\n\n\n  c\nk: v",
            "description:\n  Use when\n  wrapped\nname: demo",
            "d: 12\n  34",
            'description: "two\n  lines"\nname: demo',
            'description: "a\n\n  b \\"q\\""',
            "description: 'it''s\n  fine'  # c\nk: v",
            "description: 'it''s fine'  # c",
            'description: "x" # c',
            "allowed-tools:\n  - Read  # c\n  - 'Write'",
            "just words",
            "just\nwords",
            "",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(check.parse_frontmatter_yaml(sample), yaml.safe_load(sample))

    def test_check_reports_yaml_it_cannot_read_as_a_parse_error(self) -> None:
        check = load_check()
        for sample in (
            "name: {a: 1}", "name: a: b", "name: &a x", "name: 'open",
            "name: 'closed' trailing", "description: a\n  # comment\n  b",
            "description: a # comment\n  b",
            # Valid YAML this reader does not copy, documented in check.py.
            "description: >\n  a\n    more\n  b",
        ):
            with self.subTest(sample=sample):
                with self.assertRaises(check.FrontmatterError):
                    check.parse_frontmatter_yaml(sample)


class ScaffoldTests(unittest.TestCase):
    def agree(self, root: Path) -> tuple[list[str], list[str]]:
        return assert_check_agrees(self, root)

    def test_a_scaffold_fails_only_on_its_description_until_filled_in(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            result = run(SCAFFOLD, root, "demo-skill", "--category", "engineering", "--write")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            skill_file = root / "skills" / "engineering" / "demo-skill" / "SKILL.md"

            errors, notes = self.agree(root)
            self.assertEqual(
                errors,
                ["skills/engineering/demo-skill/SKILL.md: frontmatter 'description' must be a non-empty string"],
            )
            self.assertEqual(notes, [])

            text = skill_file.read_text(encoding="utf-8")
            skill_file.write_text(
                text.replace('description: ""', "description: Use when a demo needs a skill."),
                encoding="utf-8",
            )
            self.assertEqual(self.agree(root), ([], []))
            self.assertEqual(run(CHECK, root, "skills").returncode, 0)

    def test_a_scaffold_has_every_body_section_and_support_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            run(SCAFFOLD, root, "demo-skill", "--category", "productivity", "--write")
            folder = root / "skills" / "productivity" / "demo-skill"
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            for heading in ("# Demo Skill", "## Purpose", "## Inputs", "## Dependencies",
                            "## Workflow", "## Output Contract", "## Delegation",
                            "## Guardrails", "## References"):
                self.assertIn(f"\n{heading}\n", text)
            for support in ("references", "scripts", "assets"):
                self.assertTrue((folder / support).is_dir(), support)

    def test_a_rerun_never_overwrites_an_edited_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            run(SCAFFOLD, root, "demo-skill", "--category", "engineering", "--write")
            skill_file = root / "skills" / "engineering" / "demo-skill" / "SKILL.md"
            skill_file.write_text("edited\n", encoding="utf-8")
            result = run(SCAFFOLD, root, "demo-skill", "--category", "engineering", "--write")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(skill_file.read_text(encoding="utf-8"), "edited\n")


if __name__ == "__main__":
    unittest.main()
