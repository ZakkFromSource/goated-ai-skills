"""`heavy-run-queue` works with any turn command, not only this repo's (Ticket 188).

ADR 0005 keeps every skill independent of `tools/`. This skill is the one most
likely to break that, because the repo also ships a turn command.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_FOLDER = REPO_ROOT / "skills" / "agent-workflows" / "heavy-run-queue"


class HeavyRunQueueSkillTests(unittest.TestCase):
    """What the installed skill's files may and may not say."""

    def test_the_skill_names_nothing_from_the_tools_folder(self) -> None:
        # The files under tools/, by name without the ending, so that both
        # `check_turn.py` and "the check_turn helper" are found.
        tool_names = {path.stem for path in (REPO_ROOT / "tools").glob("*.py")}
        self.assertIn("check_turn", tool_names)
        # The folder itself, and the settings and default folder of the helper.
        forbidden = re.compile(
            "|".join([*map(re.escape, sorted(tool_names)), r"\btools/", "GOATED_CHECK_TURN", "check-turn"]))

        files = [path for path in SKILL_FOLDER.rglob("*") if path.is_file()]
        self.assertIn(SKILL_FOLDER / "SKILL.md", files)
        for path in files:
            with self.subTest(file=path.name):
                self.assertNotRegex(path.read_text(encoding="utf-8"), forbidden)


if __name__ == "__main__":
    unittest.main()
