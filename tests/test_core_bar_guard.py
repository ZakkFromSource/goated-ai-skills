"""What lowers the bar in one file write: a suppression comment, or a skip
marker in a test file (Ticket 145, agent-skills spec R4 and R7).

Each test calls `bar_guard.lowered`, the one question the `bar-guard` gate
asks of a write, with an event-model call as an adapter would send it.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import core_scenarios  # noqa: F401 - puts the shared core on the import path
from goated_core import bar_guard
from goated_core.events import FILE_WRITE, Call, Edit


def edit(removed: str | None, added: str) -> Call:
    return Call(FILE_WRITE, path="src/export.py", edits=(Edit(removed, added),))


def markers(path: str, call: Call, *, is_test: bool = False, cwd: str | None = None) -> list:
    return [(found.kind, found.marker)
            for found in bar_guard.lowered(path, call, is_test=is_test, cwd=cwd)]


class SuppressionTests(unittest.TestCase):
    def test_a_trailing_noqa_comment_is_a_suppression(self) -> None:
        self.assertEqual(markers("src/export.py", edit("x = f()", "x = f()  # noqa: E501")),
                         [("suppression", "noqa")])

    def test_coverage_and_security_ignores_are_suppressions(self) -> None:
        added = ("/* istanbul ignore next */\n"
                 "// eslint-disable-next-line no-eval\n"
                 "const key = load();  // gitleaks:allow")
        self.assertEqual(
            markers("src/export.ts", Call(FILE_WRITE, path="src/export.ts",
                                          edits=(Edit("const key = load();", added),))),
            [("suppression", "gitleaks:allow"), ("suppression", "eslint-disable"),
             ("suppression", "istanbul ignore")])

    def test_a_marker_on_a_line_inside_a_block_comment_is_a_suppression(self) -> None:
        added = "/*\n * c8 ignore next\n */\nrun();"
        self.assertEqual(
            markers("src/run.ts", Call(FILE_WRITE, path="src/run.ts", edits=(Edit("run();", added),))),
            [("suppression", "c8 ignore")])

    def test_a_marker_inside_a_string_is_no_suppression(self) -> None:
        self.assertEqual(markers("src/export.py", edit("x = 1", 'x = "# noqa"')), [])

    def test_a_docstring_that_names_a_marker_is_no_suppression(self) -> None:
        added = 'def strip():\n    """Drop each\n    # noqa marker.\n    """'
        self.assertEqual(markers("src/export.py", edit("def strip():", added)), [])

    def test_a_comment_that_only_mentions_a_marker_is_no_suppression(self) -> None:
        self.assertEqual(
            markers("src/export.py", edit("x = 1", "# Read why eslint-disable is banned.\nx = 1")),
            [])

    def test_a_fragment_inside_a_long_string_reads_as_code_a_known_false_hold(self) -> None:
        # Pinned, accepted: an edit's text is read as starting outside any string,
        # so a "# noqa" line added inside a long string it does not open reads as
        # a comment. One skip line clears the hold.
        self.assertEqual(markers("src/export.py", edit("SELECT 1", "SELECT 1\n# noqa")),
                         [("suppression", "noqa")])

    def test_rewording_a_line_that_kept_its_marker_adds_none(self) -> None:
        self.assertEqual(markers("src/export.py",
                                 edit("x = f(a)  # noqa: E501", "x = f(b)  # noqa: E501")), [])

    def test_a_whole_file_write_adds_only_what_the_file_on_disk_lacked(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "export.py").write_text("x = f()  # noqa\n", encoding="utf-8")
            rewrite = Call(FILE_WRITE, path="export.py", whole_file=True,
                           edits=(Edit(None, "x = g()  # noqa\n"),))
            self.assertEqual(markers("export.py", rewrite, cwd=folder), [])
            created = Call(FILE_WRITE, path="new.py", whole_file=True,
                           edits=(Edit(None, "import os  # noqa\n"),))
            self.assertEqual(markers("new.py", created, cwd=folder), [("suppression", "noqa")])


class SkipTests(unittest.TestCase):
    def test_a_skip_decorator_in_a_test_file_is_a_skip(self) -> None:
        added = '@pytest.mark.skip(reason="flaky")\ndef test_total():\n    assert total() == 3'
        self.assertEqual(
            markers("tests/test_export.py", edit("def test_total():\n    assert total() == 3",
                                                 added), is_test=True),
            [("skip", "@pytest.mark.skip")])

    def test_javascript_and_go_skips_are_skips(self) -> None:
        js = Call(FILE_WRITE, path="src/export.test.js",
                  edits=(Edit("it('totals', run)", "it.skip('totals', run)\nxit('rounds', run)"),))
        go = Call(FILE_WRITE, path="export_test.go",
                  edits=(Edit("total()", 't.Skip("slow")\ntotal()'),))
        self.assertEqual(markers("src/export.test.js", js, is_test=True),
                         [("skip", ".skip("), ("skip", "xit(")])
        self.assertEqual(markers("export_test.go", go, is_test=True), [("skip", "t.Skip(")])

    def test_a_skip_marker_outside_a_test_file_is_not_judged(self) -> None:
        self.assertEqual(markers("src/export.py", edit("x = 1", "pytest.skip('no db')")), [])

    def test_a_skip_decorator_on_an_environment_condition_is_no_skip(self) -> None:
        added = ('@unittest.skipIf(os.name == "nt", "no symlinks")\n'
                 '@unittest.skipUnless(shutil.which("git"), "needs git")\n'
                 '@pytest.mark.skipif(sys.platform == "win32", reason="posix")\n'
                 "def test_link():")
        self.assertEqual(markers("tests/test_link.py", edit("def test_link():", added),
                                 is_test=True), [])

    def test_a_skip_decorator_whose_condition_tests_no_environment_is_a_skip(self) -> None:
        # Only a condition on the environment exempts a skip; any other
        # condition, or none, is a lowered bar (Ticket 145 re-review).
        cases = {
            '@unittest.skipIf(True, "flaky")': "@unittest.skipIf",
            '@unittest.skipIf(1 == 1, "flaky")': "@unittest.skipIf",
            '@unittest.skipIf(not False, "flaky")': "@unittest.skipIf",
            '@pytest.mark.skipif(FLAKY, reason="flaky")': "@pytest.mark.skipif",
            '@pytest.mark.skipif(condition=True, reason="flaky")': "@pytest.mark.skipif",
            '@pytest.mark.skipif(reason="flaky")': "@pytest.mark.skipif",
            '@pytest.mark.skipif(\n    True,\n    reason="flaky",\n)': "@pytest.mark.skipif",
            "it.skipIf(FLAKY)('totals', run)": ".skipIf(",
        }
        for decorator, name in cases.items():
            with self.subTest(decorator=decorator):
                added = f"{decorator}\ndef test_link():"
                self.assertEqual(markers("tests/test_link.py", edit("def test_link():", added),
                                         is_test=True), [("skip", name)])

    def test_a_skip_decorator_whose_condition_keyword_tests_the_environment_is_no_skip(self) -> None:
        added = ('@pytest.mark.skipif(condition=sys.platform == "win32", reason="posix")\n'
                 '@unittest.skipUnless(os.name == "nt", "windows only")\n'
                 '@pytest.mark.skipif(\n    not shutil.which("git"),\n    reason="needs git",\n)\n'
                 "def test_link():")
        self.assertEqual(markers("tests/test_link.py", edit("def test_link():", added),
                                 is_test=True), [])

    def test_a_skip_call_under_an_environment_condition_is_no_skip(self) -> None:
        python = ("def test_link(self):\n"
                  '    if shutil.which("git") is None:\n'
                  '        self.skipTest("git missing")\n'
                  "    run()")
        go = ('func TestLink(t *testing.T) {\n\tif runtime.GOOS == "windows" {\n'
              '\t\tt.Skip("posix only")\n\t}\n\trun()')
        self.assertEqual(markers("tests/test_link.py",
                                 edit("def test_link(self):\n    run()", python), is_test=True), [])
        self.assertEqual(markers("link_test.go", Call(FILE_WRITE, path="link_test.go", edits=(
            Edit("func TestLink(t *testing.T) {\n\trun()", go),)), is_test=True), [])

    def test_an_unconditional_skip_call_or_one_on_another_condition_is_a_skip(self) -> None:
        bare = 'def test_link(self):\n    self.skipTest("flaky")'
        flaky = 'def test_link(self):\n    if FLAKY:\n        self.skipTest("flaky")'
        for added in (bare, flaky):
            with self.subTest(added=added):
                self.assertEqual(markers("tests/test_link.py",
                                         edit("def test_link(self):", added), is_test=True),
                                 [("skip", "skipTest(")])

    def test_an_expected_failure_is_a_skip_whatever_its_condition(self) -> None:
        added = '@pytest.mark.xfail(sys.platform == "win32", reason="posix")\ndef test_link():'
        self.assertEqual(markers("tests/test_link.py", edit("def test_link():", added),
                                 is_test=True), [("skip", "@pytest.mark.xfail")])

    def test_a_skip_marker_inside_a_string_or_comment_is_no_skip(self) -> None:
        added = "# @pytest.mark.skip was here\nNOTE = '@pytest.mark.skip'"
        self.assertEqual(markers("tests/test_export.py", edit("NOTE = ''", added), is_test=True),
                         [])


if __name__ == "__main__":
    unittest.main()
