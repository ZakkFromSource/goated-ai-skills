"""Behavior tests for the warning-only trigger-collision check (Ticket 149)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.validation.trigger_prompts import (
    PROMPTS_PATH,
    DescriptionIndex,
    TriggerFindings,
    find_trigger_collisions,
)


REPO_ROOT = Path(__file__).resolve().parents[1]

# A small catalog with obvious owners, so expected ranks need no calculation.
CATALOG = {
    "bake": "Use when baking bread or cakes in an oven.",
    "brew": "Use when brewing coffee or tea.",
    "clean": "Use when cleaning the kitchen, not baking.",
}
# Prompts that fit CATALOG without a collision; tests replace one skill's entry.
FITTING_PROMPTS = {
    "bake": {
        "positive": ["bake a loaf of bread"],
        "negative": [{"prompt": "clean the kitchen after dinner", "owner": "clean"}],
    },
    "brew": {
        "positive": ["brew some tea"],
        "negative": [{"prompt": "bake a cake", "owner": "bake"}],
    },
    "clean": {
        "positive": ["clean the kitchen"],
        "negative": [{"prompt": "bake a cake", "owner": "bake"}],
    },
}


class DescriptionIndexTests(unittest.TestCase):
    """The order is the promise; a score matters only as zero or not zero."""

    def test_the_skill_whose_description_covers_the_prompt_ranks_first(self) -> None:
        ranking = DescriptionIndex(CATALOG).rank("How do I brew a strong coffee?")

        self.assertEqual(ranking[0].skill, "brew")

    def test_word_endings_do_not_hide_a_match(self) -> None:
        catalog = {**CATALOG, "plan": "Use when planning trips."}

        self.assertEqual(DescriptionIndex(catalog).rank("plan one trip")[0].skill, "plan")

    def test_a_closing_not_clause_does_not_count_towards_a_skill(self) -> None:
        scores = dict(DescriptionIndex(CATALOG).rank("baking"))

        self.assertGreater(scores["bake"], 0)
        self.assertEqual(scores["clean"], 0)

    def test_a_not_inside_a_condition_keeps_the_words_after_it(self) -> None:
        catalog = {**CATALOG, "impact": "Use before a diff you do not trust, such as a schema."}

        self.assertEqual(DescriptionIndex(catalog).rank("this schema")[0].skill, "impact")

    def test_a_word_every_description_shares_decides_nothing(self) -> None:
        catalog = {skill: f"Kitchen work. {text}" for skill, text in CATALOG.items()}

        self.assertEqual({row.score for row in DescriptionIndex(catalog).rank("work")}, {0.0})

    def test_catalog_order_does_not_change_the_ranking_even_on_ties(self) -> None:
        # "tea" is only in brew, so bake and clean tie at zero.
        for catalog in (CATALOG, dict(reversed(CATALOG.items()))):
            ranking = DescriptionIndex(catalog).rank("make tea")

            self.assertEqual([row.skill for row in ranking], ["brew", "bake", "clean"])

    def test_every_process_gives_the_same_scores(self) -> None:
        # Set order follows the hash seed. Many words of many different
        # weights make a sum that depends on order show up in the last digits.
        script = (
            "from scripts.validation.trigger_prompts import DescriptionIndex\n"
            "catalog = {f'skill{i}': ' '.join(f'w{j}' for j in range(90) if j % (i % 9 + 2) == 0)\n"
            "           for i in range(40)}\n"
            "print(DescriptionIndex(catalog).rank(' '.join(f'w{j}' for j in range(0, 90, 2))))\n"
        )
        outputs = set()
        for seed in ("0", "1", "2"):
            result = subprocess.run(
                [sys.executable, "-c", script],
                cwd=REPO_ROOT,
                env={**os.environ, "PYTHONHASHSEED": seed},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            outputs.add(result.stdout)

        self.assertEqual(len(outputs), 1)


class FindTriggerCollisionsTests(unittest.TestCase):
    """Each finding names what to look at, and its kind says why it is there."""

    def collisions(self, prompts: object, catalog: dict[str, str] = CATALOG) -> list[str]:
        """The formatted score warnings, for prompts that have no setup fault."""

        findings = self.findings(prompts, catalog)
        self.assertEqual(findings.setup_faults, [])
        return [finding.format() for finding in findings.score_warnings]

    def setup_faults(self, prompts: object) -> list[str]:
        """The formatted setup faults, for prompts that otherwise fit."""

        findings = self.findings(prompts, CATALOG)
        self.assertEqual(findings.score_warnings, [])
        return [finding.format() for finding in findings.setup_faults]

    def findings(self, prompts: object, catalog: dict[str, str]) -> TriggerFindings:
        """Check a small repository with these files."""

        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            for skill, description in catalog.items():
                skill_file = repo / "skills" / "engineering" / skill / "SKILL.md"
                skill_file.parent.mkdir(parents=True)
                skill_file.write_text(
                    f"---\nname: {skill}\ndescription: {json.dumps(description)}\n---\n",
                    encoding="utf-8",
                )
            if prompts is not None:
                prompts_file = repo / PROMPTS_PATH
                prompts_file.parent.mkdir(parents=True)
                prompts_file.write_text(json.dumps({"skills": prompts}), encoding="utf-8")
            return find_trigger_collisions(repo)

    def test_prompts_that_fit_their_skills_give_no_warning(self) -> None:
        self.assertEqual(self.collisions(FITTING_PROMPTS), [])

    def test_a_skill_another_one_beats_on_its_own_prompt_is_named(self) -> None:
        prompts = {**FITTING_PROMPTS, "brew": {
            **FITTING_PROMPTS["brew"], "positive": ["brew some tea", "warm bread"],
        }}

        self.assertEqual(self.collisions(prompts), [
            'skills/engineering/brew/SKILL.md: brew misses its own prompt "warm bread": '
            "bake scores at least as high",
        ])

    def test_a_tie_on_a_skills_own_prompt_is_a_miss(self) -> None:
        same = "Use when toasting nuts."
        catalog = {**CATALOG, "grill": same, "pan": same}
        entry = {"positive": ["toast it"], "negative": FITTING_PROMPTS["brew"]["negative"]}
        prompts = {**FITTING_PROMPTS, "grill": entry, "pan": entry}

        self.assertEqual(self.collisions(prompts, catalog), [
            'skills/engineering/grill/SKILL.md: grill misses its own prompt "toast it": '
            "pan scores at least as high",
            'skills/engineering/pan/SKILL.md: pan misses its own prompt "toast it": '
            "grill scores at least as high",
        ])

    def test_a_skills_name_counts_because_frameworks_list_it_too(self) -> None:
        catalog = {**CATALOG, "juicer": "Use when the fruit is ripe."}
        prompts = {**FITTING_PROMPTS, "juicer": {
            "positive": ["run the juicer"],
            "negative": [{"prompt": "bake a cake", "owner": "bake"}],
        }}

        self.assertEqual(self.collisions(prompts, catalog), [])

    def test_an_own_prompt_no_description_covers_is_named(self) -> None:
        prompts = {**FITTING_PROMPTS, "brew": {
            **FITTING_PROMPTS["brew"], "positive": ["I am thirsty"],
        }}

        self.assertEqual(self.collisions(prompts), [
            'skills/engineering/brew/SKILL.md: brew misses its own prompt "I am thirsty": '
            "no description shares a word with it",
        ])

    def test_a_skill_that_outranks_the_owner_of_a_prompt_is_named(self) -> None:
        prompts = {**FITTING_PROMPTS, "bake": {
            **FITTING_PROMPTS["bake"],
            "negative": [{"prompt": "scrub the oven", "owner": "clean"}],
        }}

        self.assertEqual(self.collisions(prompts), [
            'skills/engineering/bake/SKILL.md: bake outranks clean on "scrub the oven", '
            "a prompt for clean",
        ])

    def test_a_prompt_is_quoted_in_ascii_so_that_any_console_can_print_it(self) -> None:
        # A console that cannot encode a character would stop the validator,
        # and a warning would then fail the build.
        prompts = {**FITTING_PROMPTS, "brew": {
            **FITTING_PROMPTS["brew"], "positive": ["caf\u00e9 \u2192 now"],
        }}

        self.assertEqual(self.collisions(prompts), [
            'skills/engineering/brew/SKILL.md: brew misses its own prompt '
            '"caf\\u00e9 \\u2192 now": no description shares a word with it',
        ])

    def test_a_skill_without_sample_prompts_is_named(self) -> None:
        prompts = {skill: FITTING_PROMPTS[skill] for skill in ("bake", "clean")}

        self.assertEqual(self.setup_faults(prompts), [
            f"skills/engineering/brew/SKILL.md: brew has no sample prompts in {PROMPTS_PATH}",
        ])

    def test_faults_in_the_prompts_file_are_named(self) -> None:
        fitting = FITTING_PROMPTS["brew"]
        unknown_owner = [{"prompt": "bake a cake", "owner": "baker"}]
        for prompts, expected in (
            (None, "missing required file"),
            ([], "skills must map each skill to its prompts"),
            ({**FITTING_PROMPTS, "fry": fitting}, "'fry' is not an implemented skill"),
            # Escaped, so that a console that cannot encode it still prints it.
            ({**FITTING_PROMPTS, "\u2192": fitting}, "'\\u2192' is not an implemented skill"),
            ({**FITTING_PROMPTS, "brew": ["tea"]}, "brew needs a list of positive prompts"),
            (
                {**FITTING_PROMPTS, "brew": {**fitting, "positive": []}},
                "brew needs a list of positive prompts",
            ),
            (
                {**FITTING_PROMPTS, "brew": {**fitting, "negative": ["bake a cake"]}},
                "brew needs a list of negative prompts, each with a prompt and the other "
                "skill that owns it",
            ),
            (
                {**FITTING_PROMPTS, "brew": {**fitting, "negative": unknown_owner}},
                "brew needs a list of negative prompts, each with a prompt and the other "
                "skill that owns it",
            ),
        ):
            with self.subTest(expected=expected, prompts=prompts):
                self.assertEqual(self.setup_faults(prompts), [f"{PROMPTS_PATH}: {expected}"])

    def test_a_repository_without_skills_has_nothing_to_compare(self) -> None:
        self.assertEqual(self.collisions(None, {}), [])

    def test_the_shipped_prompts_file_has_no_faults(self) -> None:
        faults = [
            finding for finding in find_trigger_collisions(REPO_ROOT).setup_faults
            if finding.path == PROMPTS_PATH
        ]

        self.assertEqual(faults, [])


class ValidatorCommandTests(unittest.TestCase):
    """What the command prints by default and on request; neither can fail it."""

    def setUp(self) -> None:
        # The real catalog, with prompts for tdd alone. No description has
        # these made-up words, so tdd misses every one of them. Both kinds
        # pass the 30 lines at which other finding groups are cut short.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        for name in ("adapters", "skills", "stack"):
            shutil.copytree(REPO_ROOT / name, self.repo / name)
        self.missed_prompts = [f"zqx{number}" for number in range(31)]
        entry = {
            "positive": self.missed_prompts,
            "negative": [{"prompt": "zqx", "owner": "diagnose"}],
        }
        (self.repo / PROMPTS_PATH).write_text(
            json.dumps({"skills": {"tdd": entry}}), encoding="utf-8"
        )

    def run_validator(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "validate_skills.py"),
                "--repo",
                str(self.repo),
                *arguments,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_score_warnings_are_only_counted_by_default(self) -> None:
        result = self.run_validator()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(
            result.stdout.endswith(
                "\nTrigger-collision warnings: 31 (list them with --trigger-warnings)\n"
            ),
            result.stdout,
        )
        self.assertNotIn("misses its own prompt", result.stdout)

    def test_the_flag_lists_every_score_warning(self) -> None:
        result = self.run_validator("--trigger-warnings")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("\nTrigger-collision warnings: 31\n", result.stdout)
        for prompt in self.missed_prompts:
            self.assertIn(f'/tdd/SKILL.md: tdd misses its own prompt "{prompt}": ', result.stdout)

    def test_setup_faults_are_listed_in_full_by_default(self) -> None:
        skills = {path.parent.name for path in self.repo.glob("skills/*/*/SKILL.md")} - {"tdd"}
        result = self.run_validator()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertGreater(len(skills), 30)
        self.assertIn(f"\nTrigger-prompt setup faults: {len(skills)}\n", result.stdout)
        for skill in skills:
            self.assertIn(f"/{skill}/SKILL.md: {skill} has no sample prompts", result.stdout)

    def test_the_flag_does_not_hide_a_blocking_error(self) -> None:
        (self.repo / "skills" / "engineering" / "tdd" / "SKILL.md").write_text(
            "no frontmatter\n", encoding="utf-8"
        )

        self.assertEqual(self.run_validator("--trigger-warnings").returncode, 1)


if __name__ == "__main__":
    unittest.main()
