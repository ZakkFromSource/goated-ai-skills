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


class AgreementTests(unittest.TestCase):
    def assert_agree(self, root: Path) -> tuple[list[str], list[str]]:
        validator = validator_findings(root)
        self.assertEqual(check_findings(root), validator)
        return validator

    def test_check_and_validator_agree_on_every_golden_input(self) -> None:
        inputs = sorted(path for path in CHECK_GOLDEN.glob("*/input") if (path / "skills").is_dir())
        self.assertGreaterEqual(len(inputs), 2)
        saw_findings = saw_notes = False
        for folder in inputs:
            with self.subTest(case=folder.parent.name):
                errors, notes = self.assert_agree(folder)
                saw_findings |= bool(errors)
                saw_notes |= bool(notes)
        # The shared fixtures exercise findings and notes, not only clean skills.
        self.assertTrue(saw_findings)
        self.assertTrue(saw_notes)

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
            "",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(check.parse_frontmatter_yaml(sample), yaml.safe_load(sample))

    def test_check_reports_yaml_it_cannot_read_as_a_parse_error(self) -> None:
        check = load_check()
        for sample in ("name: {a: 1}", "name: a: b", "just words"):
            with self.subTest(sample=sample):
                with self.assertRaises(check.FrontmatterError):
                    check.parse_frontmatter_yaml(sample)


class ScaffoldTests(unittest.TestCase):
    def agree(self, root: Path) -> tuple[list[str], list[str]]:
        validator = validator_findings(root)
        self.assertEqual(check_findings(root), validator)
        return validator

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
