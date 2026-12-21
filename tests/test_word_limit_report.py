"""Prove the report-only line that names skills close to the word limit."""

from __future__ import annotations

import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import yaml

from scripts.validation.registry import registry_summary, skills_near_word_limit
from scripts.validation.reporting import (
    build_validation_report,
    render_validation_report,
)


NEAR_LIMIT_LABEL = "Skills within 25 words of the 1,500-word threshold: "


def write_skills(repo: Path, word_counts: dict[str, int]) -> None:
    """Write a registry and one SKILL.md of the given length per skill."""

    entries = []
    for name, words in word_counts.items():
        path = f"skills/engineering/{name}/SKILL.md"
        skill_file = repo / path
        skill_file.parent.mkdir(parents=True)
        skill_file.write_text("word " * words, encoding="utf-8")
        entries.append({"path": path})
    registry = repo / "stack" / "goated-stack.yaml"
    registry.parent.mkdir()
    registry.write_text(yaml.safe_dump({"skills": entries}), encoding="utf-8")


def render(repo: Path, near_limit: list[str]) -> tuple[int, str]:
    """Render an error-free report and return its exit code and output."""

    report = build_validation_report(
        repo,
        errors=[],
        review_notes=[],
        drift=[],
        skill_count=1,
        registry_summary=(1, 1000, []),
        skills_near_limit=near_limit,
    )
    output = StringIO()
    with redirect_stdout(output):
        exit_code = render_validation_report(report)
    return exit_code, output.getvalue()


class WordLimitReportTests(unittest.TestCase):
    def test_skills_from_25_words_below_up_to_the_limit_are_near_it(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            repo = Path(temporary_directory)
            write_skills(
                repo,
                {"roomy": 1474, "close": 1475, "full": 1500, "over": 1501},
            )

            near_limit = skills_near_word_limit(repo)
            _, _, over_limit = registry_summary(repo)

        self.assertEqual(
            near_limit,
            [
                "skills/engineering/close/SKILL.md",
                "skills/engineering/full/SKILL.md",
            ],
        )
        self.assertEqual(over_limit, ["skills/engineering/over/SKILL.md"])

    def test_near_limit_skills_are_named_without_failing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            exit_code, output = render(
                Path(temporary_directory), ["a/SKILL.md", "b/SKILL.md"]
            )

        self.assertEqual(exit_code, 0)
        self.assertIn(NEAR_LIMIT_LABEL + "a/SKILL.md, b/SKILL.md\n", output)

    def test_no_near_limit_skills_reports_zero(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            _, output = render(Path(temporary_directory), [])

        self.assertIn(NEAR_LIMIT_LABEL + "0\n", output)


if __name__ == "__main__":
    unittest.main()
