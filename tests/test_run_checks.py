"""The check command reports every way a run can go wrong, and only once.

Each test gives `scripts/run_checks.py` a small repository of its own, whose
test files pass, fail, hang, crash, or hold no test.
"""

from __future__ import annotations

import _thread
import contextlib
import io
import os
import re
import tempfile
import textwrap
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from scripts import run_checks

PASSES = """\
    import unittest
    class Sound(unittest.TestCase):
        def test_one(self): pass
        def test_two(self): pass
"""


class RunChecksTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        (self.repo / "tests").mkdir()

    def add_test_file(self, name: str, source: str) -> None:
        (self.repo / "tests" / f"test_{name}.py").write_text(
            textwrap.dedent(source), encoding="utf-8")

    def run_checks(self, *, checks=(), workers: int = 2, limit: float = 60) -> tuple[int, str]:
        """The exit status and everything printed."""

        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            status = run_checks.run(self.repo, checks=checks, workers=workers,
                                    test_limit_seconds=limit)
        return status, printed.getvalue()

    def kept_folder(self, printed: str) -> Path:
        """The folder the run says it kept, deleted again after the test."""

        folder = Path(re.search(r"kept in (.+)", printed)[1].strip())
        self.addCleanup(run_checks.delete_tree, folder)
        return folder

    def test_a_sound_run_counts_every_test_and_leaves_nothing_behind(self) -> None:
        self.add_test_file("sound", PASSES)
        self.add_test_file("other", """\
            import os, tempfile, unittest
            from pathlib import Path
            class Other(unittest.TestCase):
                def test_leaves_a_file(self):
                    folder = Path(tempfile.mkdtemp())
                    Path("where.txt").write_text(str(folder))
                @unittest.skip("not here")
                def test_skipped(self): pass
        """)

        status, printed = self.run_checks()

        self.assertEqual(status, 0, printed)
        self.assertIn("4 tests in 2 files passed, 1 skipped", printed)
        self.assertFalse(Path((self.repo / "where.txt").read_text()).exists())

    def test_compiled_code_is_kept_for_the_run_outside_the_repository(self) -> None:
        (self.repo / "tests" / "helper.py").write_text("VALUE = 1\n", encoding="utf-8")
        self.add_test_file("compiled", """\
            import importlib.util, subprocess, sys, unittest
            from pathlib import Path
            class Compiled(unittest.TestCase):
                def test_a_process_it_starts_finds_the_compiled_helper(self):
                    import helper
                    kept = Path(importlib.util.cache_from_source(helper.__file__))
                    self.assertTrue(kept.is_file())
                    code = "import importlib.util as u, sys; print(u.cache_from_source(sys.argv[1]))"
                    seen = subprocess.run([sys.executable, "-c", code, helper.__file__],
                                          capture_output=True, text=True).stdout.strip()
                    self.assertEqual(seen, str(kept))
                    Path("where.txt").write_text(str(kept))
        """)

        # As a shell that wants no compiled files in its projects sets it.
        with mock.patch.dict(os.environ, {"PYTHONDONTWRITEBYTECODE": "1"}):
            status, printed = self.run_checks()

        self.assertEqual(status, 0, printed)
        self.assertEqual(list(self.repo.rglob("__pycache__")), [])
        self.assertFalse(Path((self.repo / "where.txt").read_text()).exists())

    def test_a_failing_test_fails_the_run_and_is_shown_with_its_files_kept(self) -> None:
        self.add_test_file("broken", """\
            import tempfile, unittest
            from pathlib import Path
            class Broken(unittest.TestCase):
                def test_wrong(self):
                    (Path(tempfile.mkdtemp()) / "evidence.txt").write_text("x")
                    self.assertEqual("got this", "wanted that")
        """)
        self.add_test_file("sound", """\
            import tempfile, unittest
            from pathlib import Path
            class Sound(unittest.TestCase):
                def test_right(self):
                    (Path(tempfile.mkdtemp()) / "of-no-use.txt").write_text("x")
        """)

        status, printed = self.run_checks()

        self.assertEqual(status, 1)
        self.assertIn("test_broken.Broken.test_wrong", printed)
        self.assertIn("'got this' != 'wanted that'", printed)
        self.assertRegex(printed, r"ok +test_sound")
        kept = self.kept_folder(printed)
        self.assertTrue(list(kept.rglob("evidence.txt")))
        self.assertEqual(list(kept.rglob("of-no-use.txt")), [])

    def test_a_stuck_test_is_ended_with_what_it_started_and_named_once(self) -> None:
        self.add_test_file("stuck", """\
            import subprocess, sys, unittest
            class Stuck(unittest.TestCase):
                def test_waits_for_ever(self):
                    code = ("import pathlib, time\\n"
                            "while True: pathlib.Path('alive.txt').write_text(str(time.time())); time.sleep(.1)")
                    subprocess.run([sys.executable, "-c", code])
        """)
        self.add_test_file("sound", PASSES)

        status, printed = self.run_checks(limit=3)

        self.kept_folder(printed)
        self.assertEqual(status, 1)
        self.assertEqual(printed.count("test_stuck.Stuck.test_waits_for_ever ran longer than 3 s"), 1)
        self.assertIn("in test_waits_for_ever", printed)  # The traceback: where it stood.
        self.assertRegex(printed, r"ok +test_sound")
        alive = self.repo / "alive.txt"
        last = alive.read_text()
        time.sleep(1)
        self.assertEqual(alive.read_text(), last, "the process the test started still runs")

    def test_a_stuck_class_setup_is_ended_and_shown(self) -> None:
        self.add_test_file("stuck", """\
            import time, unittest
            class Stuck(unittest.TestCase):
                @classmethod
                def setUpClass(cls): time.sleep(600)
                def test_never_reached(self): pass
        """)

        status, printed = self.run_checks(limit=2)

        self.kept_folder(printed)
        self.assertEqual(status, 1)
        self.assertIn("ran longer than 2 s", printed)
        self.assertIn("in setUpClass", printed)

    def test_the_limit_is_for_each_test_not_for_the_file(self) -> None:
        self.add_test_file("slow", """\
            import time, unittest
            class Slow(unittest.TestCase):
                def test_a(self): time.sleep(2)
                def test_b(self): time.sleep(2)  # A clock for the file runs out in here.
                def test_c(self): time.sleep(2)
        """)

        status, printed = self.run_checks(limit=3)

        self.assertEqual(status, 0, printed)

    def test_ctrl_c_ends_what_runs_and_leaves_nothing_behind(self) -> None:
        self.add_test_file("long", """\
            import tempfile, time, unittest
            from pathlib import Path
            class Long(unittest.TestCase):
                def test_takes_long(self):
                    Path("where.new").write_text(tempfile.mkdtemp())
                    Path("where.new").rename("where.txt")
                    time.sleep(60)
        """)
        where = self.repo / "where.txt"

        def press_ctrl_c() -> None:
            while not where.exists():
                time.sleep(0.05)
            _thread.interrupt_main()

        started = time.monotonic()
        threading.Thread(target=press_ctrl_c, daemon=True).start()
        with self.assertRaises(KeyboardInterrupt):
            self.run_checks()

        self.assertLess(time.monotonic() - started, 30)
        run_folder = Path(where.read_text()).parents[1]
        self.assertTrue(run_folder.name.startswith("goated-checks-"))
        self.assertFalse(run_folder.exists())

    def test_a_file_that_ends_early_or_holds_no_test_fails_the_run(self) -> None:
        for name, source in (
            ("leaves", "import os, unittest\nclass T(unittest.TestCase):\n"
                       "    def test_leaves(self): os._exit(0)\n"),
            ("empty", "import unittest\n"),
            ("unreadable", "import no_such_module_anywhere\n"),
        ):
            with self.subTest(name):
                self.add_test_file(name, source)
                status, printed = self.run_checks()
                self.kept_folder(printed)
                (self.repo / "tests" / f"test_{name}.py").unlink()
                self.assertEqual(status, 1)
                self.assertRegex(printed, rf"FAIL +test_{name}")

    def test_a_repository_with_no_test_file_fails_the_run(self) -> None:
        status, printed = self.run_checks()
        self.assertEqual(status, 1)
        self.assertIn("no test file", printed)

    def test_the_other_checks_print_whole_and_fail_the_run_when_they_fail(self) -> None:
        self.add_test_file("sound", PASSES)
        lines = "".join(f"line {number}\n" for number in range(200))
        for exit_code in (0, 3):
            with self.subTest(exit_code):
                (self.repo / "check.py").write_text(
                    f"import sys\nprint({lines!r}, end='')\nsys.exit({exit_code})\n",
                    encoding="utf-8")
                status, printed = self.run_checks(checks=("check.py",))
                if exit_code:
                    self.kept_folder(printed)
                self.assertEqual(status, 1 if exit_code else 0)
                self.assertIn(lines, printed)

    def test_files_run_side_by_side_but_no_more_than_the_workers(self) -> None:
        # Each file waits until it has seen another running, so files run one
        # after the other would never pass; and each notes how many run.
        for number in range(6):
            self.add_test_file(f"side_{number}", f"""\
                import time, unittest
                from pathlib import Path
                class Side(unittest.TestCase):
                    def test_meets_another(self):
                        Path("met").mkdir(exist_ok=True)
                        mine = Path("running-{number}")
                        mine.mkdir()
                        try:
                            end = time.monotonic() + 30
                            while True:
                                running = len(list(Path(".").glob("running-*")))
                                (Path("met") / f"{{running}}").mkdir(exist_ok=True)
                                if len(list(Path("met").iterdir())) > 1 or running > 1: break
                                self.assertLess(time.monotonic(), end, "never met another")
                                time.sleep(.02)
                            time.sleep(.2)
                        finally:
                            mine.rmdir()
            """)

        status, printed = self.run_checks(workers=2)

        self.assertEqual(status, 0, printed)
        self.assertLessEqual({path.name for path in (self.repo / "met").iterdir()}, {"1", "2"})


class CommandTests(unittest.TestCase):
    def test_the_files_started_first_exist(self) -> None:
        tests = Path(__file__).resolve().parent
        for name in run_checks.SLOWEST_FIRST:
            with self.subTest(name):
                self.assertTrue((tests / f"{name}.py").is_file())

    def test_more_workers_than_the_limit_are_refused(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()) as printed:
            with self.assertRaises(SystemExit) as refused:
                run_checks.main(["--workers", str(run_checks.WORKERS + 1)])
        self.assertEqual(refused.exception.code, 2)
        self.assertIn("--workers", printed.getvalue())


if __name__ == "__main__":
    unittest.main()
