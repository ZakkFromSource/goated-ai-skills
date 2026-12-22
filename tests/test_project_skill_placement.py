"""A project's own skill goes where every agent looks (Ticket 175).

Two skills write a skill into a target project. Both must put the one real
copy in the shared folder by default, and the pointer they show for an agent
that reads only its own folder must hold no steps of its own.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
HARNESS = REPO_ROOT / "skills" / "engineering" / "app-verification-harness"
CREATOR = REPO_ROOT / "skills" / "agent-workflows" / "framework-agnostic-skill-creator"
TEMPLATE = HARNESS / "references" / "harness-template.md"
CREATE = CREATOR / "references" / "create-or-revise.md"

SHARED = ".agents/skills/"
# A folder or variable that only one agent knows.
ONE_AGENT_ONLY = re.compile(r"\.(claude|cursor|gemini|github|opencode|codex|grok|hermes)/|\$\{?CLAUDE", re.I)
FENCE = re.compile(r"^(`{3,})(\w*)\n(.*?)^\1$", re.M | re.S)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def skill_blocks(path: Path) -> list[tuple[dict, str]]:
    """Each fenced skill file in a reference, as its frontmatter and body."""

    blocks = []
    for _, _, content in FENCE.findall(read(path)):
        if content.startswith("---\n"):
            _, frontmatter, body = content.split("---\n", 2)
            blocks.append((yaml.safe_load(frontmatter), body.strip()))
    return blocks


class ProjectSkillPlacementTests(unittest.TestCase):
    def test_both_skills_name_the_shared_folder_and_allow_another(self) -> None:
        for skill in (HARNESS, CREATOR):
            with self.subTest(skill=skill.name):
                text = " ".join(read(skill / "SKILL.md").split())
                self.assertIn(SHARED, text)
                self.assertRegex(text, r"unless the user or the project's instructions name another place")

    def test_the_pointer_holds_one_instruction_and_no_steps(self) -> None:
        for reference in (TEMPLATE, CREATE):
            with self.subTest(reference=reference.name):
                pointers = [block for block in skill_blocks(reference) if "\n#" not in f"\n{block[1]}"]
                self.assertEqual(len(pointers), 1)
                frontmatter, body = pointers[0]
                self.assertEqual(set(frontmatter), {"name", "description"})
                self.assertRegex(body, r"`\.agents/skills/[^`]+/SKILL\.md`")
                self.assertEqual(len(re.findall(r"\.(?:\s|$)", body)), 1, body)

    def test_the_generated_harness_needs_no_particular_agent(self) -> None:
        harnesses = [block for block in skill_blocks(TEMPLATE) if "## Launch" in block[1]]
        self.assertEqual(len(harnesses), 1)
        frontmatter, body = harnesses[0]
        self.assertEqual(set(frontmatter), {"name", "description"})
        self.assertNotRegex(body, ONE_AGENT_ONLY)
        self.assertIn(f"`{SHARED}verify-<app>/features/README.md`", body)

    def test_the_place_is_checked_against_version_control(self) -> None:
        for reference in (TEMPLATE, CREATE):
            with self.subTest(reference=reference.name):
                self.assertIn("git check-ignore", read(reference))

    def test_maintain_mode_looks_in_agents_own_folders_and_offers_the_move(self) -> None:
        text = read(HARNESS / "references" / "maintain-pass.md")
        find = text.split("## 1. Find The Harness", 1)[1].split("\n## 2.", 1)[0]
        self.assertIn(SHARED, find)
        self.assertIn(".claude/skills/", find)
        self.assertRegex(find, r"[Oo]ffer (?:the|to) move")


if __name__ == "__main__":
    unittest.main()
