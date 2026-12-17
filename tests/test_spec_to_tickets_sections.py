"""The ticket check and the Delivery Ticket template agree (Ticket 151).

The template's "Required sections:" paragraph owns the list;
`check_tickets.py` keeps a copy it can run without reading the template.
"""

from __future__ import annotations

import importlib.util
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "engineering" / "spec-to-tickets"


class RequiredSectionsTests(unittest.TestCase):
    def test_the_check_requires_exactly_the_templates_required_sections(self) -> None:
        template = (SKILL / "references" / "ticket-slicing-templates.md").read_text(encoding="utf-8")
        match = re.search(r"Required sections: (.+?)\. The\s+others", template, re.DOTALL)
        self.assertIsNotNone(match, "the template has no 'Required sections:' paragraph")
        names = re.split(r",\s*(?:and\s+)?|\s+and\s+", " ".join(match.group(1).split()))

        spec = importlib.util.spec_from_file_location("check_tickets", SKILL / "scripts" / "check_tickets.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        self.assertEqual(sorted(names), sorted(module.REQUIRED_SECTIONS))


if __name__ == "__main__":
    unittest.main()
