"""Golden cases pin every registered script's output (Ticket 150, spec R2).

`test_every_registered_script_matches_its_golden_cases` is the harness: it
runs each case of each script the registry lists. The other tests build
small scripts and cases in a temporary repo to show what the harness
catches, and that an expected output changes only through the update
command.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import textwrap
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from scripts.validation.golden import run_golden
from shared_tree import borrowed_tree


REPO_ROOT = Path(__file__).resolve().parents[1]
UPDATE_COMMAND = REPO_ROOT / "scripts" / "update_golden.py"
SKILL = "skills/engineering/demo"
GOLDEN = "stack/fixtures/scripts/demo/echo"


class RegisteredScriptTests(unittest.TestCase):
    def test_every_registered_script_matches_its_golden_cases(self) -> None:
        registry = yaml.safe_load(
            (REPO_ROOT / "stack" / "goated-stack.yaml").read_text(encoding="utf-8"))
        skills = [skill["name"] for skill in registry["skills"] if skill.get("scripts")]
        self.assertTrue(skills, "the registry lists no script with golden cases")
        with ThreadPoolExecutor(max_workers=4) as pool:
            by_skill = dict(zip(skills, pool.map(
                lambda skill: run_golden(REPO_ROOT, only={skill}), skills)))
        for skill, results in by_skill.items():
            self.assertTrue(results, f"no golden case ran for {skill}")
            for result in results:
                with self.subTest(case=result.case):
                    if result.skipped:
                        self.skipTest(result.skipped)
                    self.assertEqual(result.problems, [])


class DemoRepo:
    """A temporary repo with one skill, one script and its golden cases."""

    def __init__(self, root: Path, script: str, *, writes: bool = False,
                 extra: str = "") -> None:
        self.root = root
        (root / SKILL / "scripts").mkdir(parents=True)
        (root / SKILL / "scripts" / "demo.py").write_text(
            textwrap.dedent(script), encoding="utf-8"
        )
        (root / "stack").mkdir()
        (root / "stack" / "goated-stack.yaml").write_text(
            "skills:\n"
            "  - name: demo\n"
            f"    path: {SKILL}/SKILL.md\n"
            "    kind: deterministic\n"
            "    scripts:\n"
            "      - path: scripts/demo.py\n"
            "        tier: goated\n"
            f"        writes: {'true' if writes else 'false'}\n"
            f"        golden: {GOLDEN}\n"
            + extra,
            encoding="utf-8",
        )

    def case(self, name: str, *, args: str = "[]", expected: bytes = b"",
             inputs: dict[str, str] | None = None, dry_run: bool = False,
             expected_tree: dict[str, str] | None = None) -> Path:
        folder = self.root / GOLDEN / name
        folder.mkdir(parents=True)
        lines = [f"args: {args}"] + (["dry_run: true"] if dry_run else [])
        (folder / "case.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
        (folder / "expected.txt").write_bytes(expected)
        for subfolder, files in (("input", inputs), ("expected-tree", expected_tree)):
            for path, text in (files or {}).items():
                target = folder / subfolder / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(text.encode("utf-8"))
        return folder

    def problems(self) -> list[str]:
        return [problem for result in run_golden(self.root) for problem in result.problems]


ECHO = """\
    import sys
    sys.stdout.reconfigure(newline="\\n")
    print(" ".join(sys.argv[1:]))
"""


class HarnessTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_matching_output_passes(self) -> None:
        repo = DemoRepo(self.root, ECHO)
        repo.case("hello", args="[hello]", expected=b"hello\n")
        self.assertEqual(repo.problems(), [])

    def test_a_changed_output_fails(self) -> None:
        repo = DemoRepo(self.root, ECHO)
        repo.case("hello", args="[hello]", expected=b"goodbye\n")
        problems = repo.problems()
        self.assertEqual(len(problems), 1)
        self.assertIn("expected.txt", problems[0])

    def test_crlf_output_fails_on_every_platform(self) -> None:
        crlf = 'import sys\nsys.stdout.buffer.write(b"hello\\r\\n")\n'
        repo = DemoRepo(self.root, crlf)
        repo.case("hello", expected=b"hello\n")
        problems = repo.problems()
        self.assertEqual(len(problems), 1)
        self.assertIn("CRLF", problems[0])

    def test_an_unexpected_exit_code_fails(self) -> None:
        repo = DemoRepo(self.root, "raise SystemExit(2)\n")
        repo.case("misuse")
        problems = repo.problems()
        self.assertEqual(len(problems), 1)
        self.assertIn("exit code 2", problems[0])

    def test_a_read_only_case_that_changes_a_file_fails(self) -> None:
        touch = 'from pathlib import Path\nPath("notes.md").write_text("changed")\n'
        repo = DemoRepo(self.root, touch)
        repo.case("touch", inputs={"notes.md": "original"})
        problems = repo.problems()
        self.assertEqual(len(problems), 1)
        self.assertIn("notes.md", problems[0])

    def test_a_writing_case_matches_its_expected_tree(self) -> None:
        touch = 'from pathlib import Path\nPath("notes.md").write_text("changed")\n'
        repo = DemoRepo(self.root, touch, writes=True)
        repo.case("apply", inputs={"notes.md": "original"},
                  expected_tree={"notes.md": "changed"})
        self.assertEqual(repo.problems(), [])

    def test_a_read_only_script_cannot_expect_changed_files(self) -> None:
        touch = 'from pathlib import Path\nPath("notes.md").write_text("changed")\n'
        repo = DemoRepo(self.root, touch)
        repo.case("touch", inputs={"notes.md": "original"},
                  expected_tree={"notes.md": "changed"})
        problems = " | ".join(repo.problems())
        self.assertIn("expected-tree/", problems)
        self.assertIn("notes.md", problems)

    def test_a_script_that_is_not_python_fails_loudly(self) -> None:
        repo = DemoRepo(self.root, ECHO)
        registry = self.root / "stack" / "goated-stack.yaml"
        registry.write_text(
            registry.read_text(encoding="utf-8").replace("scripts/demo.py", "scripts/demo.sh"),
            encoding="utf-8",
        )
        (self.root / SKILL / "scripts" / "demo.py").rename(self.root / SKILL / "scripts" / "demo.sh")
        repo.case("hello", args="[hello]", expected=b"hello\n")
        problems = repo.problems()
        self.assertEqual(len(problems), 1)
        self.assertIn("Python", problems[0])

    def test_a_toolchain_script_without_its_tool_fails_where_ci_runs_it(self) -> None:
        repo = DemoRepo(self.root, ECHO)
        registry = self.root / "stack" / "goated-stack.yaml"
        registry.write_text(
            registry.read_text(encoding="utf-8").replace("tier: goated", "tier: toolchain")
            + "        tool: no-such-tool-goated-test\n",
            encoding="utf-8",
        )
        repo.case("hello", args="[hello]", expected=b"hello\n")
        problems = repo.problems()
        self.assertEqual(len(problems), 1)
        self.assertIn("no-such-tool-goated-test", problems[0])

    def test_a_toolchain_script_that_cannot_run_in_ci_is_skipped_without_its_tool(self) -> None:
        repo = DemoRepo(self.root, ECHO)
        registry = self.root / "stack" / "goated-stack.yaml"
        registry.write_text(
            registry.read_text(encoding="utf-8").replace("tier: goated", "tier: toolchain")
            + "        tool: no-such-tool-goated-test\n        ci: false\n",
            encoding="utf-8",
        )
        repo.case("hello", args="[hello]", expected=b"hello\n")
        [result] = run_golden(self.root)
        self.assertEqual(result.problems, [])
        self.assertIn("no-such-tool-goated-test", result.skipped)


class UpdateCommandTests(unittest.TestCase):
    def test_a_changed_output_fails_until_the_update_command_runs(self) -> None:
        skill = "documentation-cleanup"
        with borrowed_tree() as root:
            golden = root / "stack" / "fixtures" / "scripts" / skill
            expected = next(golden.rglob("expected.txt"))
            original = expected.read_bytes()
            expected.write_bytes(original + b"a deliberate change\n")
            # Only this skill's cases: `RegisteredScriptTests` runs them all.
            self.assertNotEqual(
                [p for r in run_golden(root, only={skill}) for p in r.problems], []
            )

            command = subprocess.run(
                [sys.executable, str(UPDATE_COMMAND), "--repo", str(root), skill],
                capture_output=True, text=True, check=False,
            )

            self.assertEqual(command.returncode, 0, command.stderr)
            self.assertIn("updated", command.stdout)
            self.assertEqual(expected.read_bytes(), original)
            results = run_golden(root, only={skill})
            self.assertTrue(results)
            self.assertEqual([p for r in results for p in r.problems], [])

    def test_the_update_command_refuses_an_unknown_script(self) -> None:
        command = subprocess.run(
            [sys.executable, str(UPDATE_COMMAND), "--repo", str(REPO_ROOT), "no-such-skill"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(command.returncode, 2)
        self.assertIn("no-such-skill", command.stderr)


if __name__ == "__main__":
    unittest.main()
