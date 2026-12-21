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
    """Each warning names the skill and the prompt a maintainer should look at."""

    def collisions(self, prompts: object, catalog: dict[str, str] = CATALOG) -> list[str]:
        """The formatted warnings for a small repository with these files."""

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
            return [finding.format() for finding in find_trigger_collisions(repo)]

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

        self.assertEqual(self.collisions(prompts), [
            f"skills/engineering/brew/SKILL.md: brew has no sample prompts in {PROMPTS_PATH}",
        ])

    def test_faults_in_the_prompts_file_are_warnings_too(self) -> None:
        fitting = FITTING_PROMPTS["brew"]
        unknown_owner = [{"prompt": "bake a cake", "owner": "baker"}]
        for prompts, expected in (
            (None, "missing required file"),
            ([], "skills must map each skill to its prompts"),
            ({**FITTING_PROMPTS, "fry": fitting}, "fry is not an implemented skill"),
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
                self.assertEqual(self.collisions(prompts), [f"{PROMPTS_PATH}: {expected}"])

    def test_a_repository_without_skills_has_nothing_to_compare(self) -> None:
        self.assertEqual(self.collisions(None, {}), [])

    def test_the_shipped_prompts_file_has_no_faults(self) -> None:
        faults = [
            finding for finding in find_trigger_collisions(REPO_ROOT)
            if finding.path == PROMPTS_PATH
        ]

        self.assertEqual(faults, [])


class ValidatorCommandTests(unittest.TestCase):
    """The command prints the warnings and keeps its exit code."""

    def test_warnings_are_printed_in_full_and_leave_the_exit_code_at_zero(self) -> None:
        # The whole catalog without its prompts gives one warning per skill,
        # which is more than the 30 lines other finding groups stop at.
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            for name in ("adapters", "skills", "stack"):
                shutil.copytree(REPO_ROOT / name, repo / name)
            (repo / PROMPTS_PATH).write_text("skills: {}\n", encoding="utf-8")
            skills = sorted(path.parent.name for path in repo.glob("skills/*/*/SKILL.md"))
            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "validate_skills.py"), "--repo", folder],
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertGreater(len(skills), 30)
        self.assertIn(f"\nTrigger-collision warnings: {len(skills)}\n", result.stdout)
        for skill in skills:
            self.assertIn(f"/{skill}/SKILL.md: {skill} has no sample prompts", result.stdout)


if __name__ == "__main__":
    unittest.main()
