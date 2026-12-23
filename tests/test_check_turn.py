"""The turn helper runs heavy commands one at a time, in order, on one computer.

Most tests start `tools/check_turn.py` as real, separate processes, because a
lock between processes is what they prove. Each test has a queue folder of its
own, short limits, and a made-up processor load, so nothing here waits for the
real computer to be quiet or makes it busy.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from collections.abc import Callable, Sequence
from pathlib import Path
from unittest import mock

from tools import check_turn

REPO_ROOT = Path(__file__).resolve().parents[1]
ON_WINDOWS = os.name == "nt"

# How long a test waits for something that should happen almost at once. It is
# generous, so a slow computer does not fail a test; a sound run never waits
# this long.
PATIENCE_SECONDS = 30

# Short limits for every test that does not pass in its own.
QUICK = {
    "wait_seconds": 20,
    "poll_seconds": 0.05,
    "keep_place_seconds": 20,
    # Generous, so that a slow computer does not make a waiter count as gone. The
    # tests about a caller that is gone pass in a shorter one.
    "present_seconds": 10,
    "tell_user_seconds": 1200,
}

# Runs the helper with limits and a processor load the test chose. The first
# argument is the limits as JSON, the second the load in percent, and the rest
# is what a user would type after `check_turn.py`.
START_HELPER = """\
import json, sys
from tools import check_turn
limits = check_turn.Limits(**json.loads(sys.argv[1]))
load = float(sys.argv[2])
sys.exit(check_turn.main(sys.argv[3:], limits=limits, processor_load=lambda: load))
"""

# A stand-in for a heavy command. It notes its name and "start" in a log, waits
# until the file `<name>.go` exists, notes "end", and exits with a chosen code.
STAND_IN = """\
import sys, time
from pathlib import Path
name, exit_code = sys.argv[1], int(sys.argv[2])
def note(event):
    with open("log.txt", "a") as log: log.write(f"{name} {event}\\n")
note("start")
end = time.monotonic() + 60
while not Path(f"{name}.go").exists() and time.monotonic() < end: time.sleep(0.02)
note("end")
sys.exit(exit_code)
"""

# Starts a child that keeps writing the time to `alive.txt`, then waits for it.
STARTS_A_CHILD = """\
import subprocess, sys
code = '''
import time
end = time.monotonic() + 60
while time.monotonic() < end:
    with open("alive.txt", "w") as file: file.write(str(time.time()))
    time.sleep(0.05)
'''
# A session of its own, as test runners give the programs they start.
subprocess.run([sys.executable, "-c", code], start_new_session=True)
"""


def python(code: str, *arguments: str) -> list[str]:
    """The command that runs `code` in a new Python process."""

    return [sys.executable, "-c", code, *arguments]


class HelperTestCase(unittest.TestCase):
    """Gives each test a queue folder, a project folder, and ways to use them."""

    def setUp(self) -> None:
        # The folder is deleted last, after every process in it has ended.
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.queue = Path(temporary.name) / "queue"
        self.project = Path(temporary.name) / "some-project"
        self.project.mkdir()

        environment = {
            **os.environ,
            check_turn.FOLDER_SETTING: str(self.queue),
            "PYTHONPATH": str(REPO_ROOT),
        }
        # This suite may itself be run through the helper.
        environment.pop(check_turn.HOLDER_VARIABLE, None)
        replaced = mock.patch.dict(os.environ, environment, clear=True)
        replaced.start()
        self.addCleanup(replaced.stop)

    def start(self, command: Sequence[str], *, load: float = 0,
              folder: Path | None = None, **limits: float) -> subprocess.Popen:
        """Start the helper on `command` and return its process at once."""

        limits_text = json.dumps({**QUICK, **limits})
        # A process group of its own, so a test can cancel this helper without
        # the cancel also reaching the process that runs the tests.
        own_group = ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
                     if ON_WINDOWS else {"start_new_session": True})
        process = subprocess.Popen(
            python(START_HELPER, limits_text, str(load), "--", *command),
            cwd=folder or self.project, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, **own_group)
        self.addCleanup(self.end, process)
        return process

    def end(self, process: subprocess.Popen) -> None:
        """Make sure nothing a test started outlives it."""

        if process.poll() is None:
            check_turn.end_process_tree(process)
        process.stdout.close()

    def finish(self, process: subprocess.Popen) -> tuple[int, str]:
        """Wait for a started helper; its exit code and all it printed."""

        printed, _ = process.communicate(timeout=PATIENCE_SECONDS)
        return process.returncode, printed

    def run_helper(self, command: Sequence[str], **options) -> tuple[int, str]:
        """Run the helper on `command` to its end."""

        return self.finish(self.start(command, **options))

    def start_stand_in(self, name: str, *, exit_code: int = 0, **options) -> subprocess.Popen:
        """Start the helper on a stand-in command that waits for `let_go(name)`."""

        return self.start(python(STAND_IN, name, str(exit_code)), **options)

    def let_go(self, name: str) -> None:
        """Let the stand-in command `name` finish, now or when it starts."""

        (self.project / f"{name}.go").touch()

    def log(self) -> list[str]:
        """What the stand-in commands noted so far, in order."""

        path = self.project / "log.txt"
        return path.read_text().splitlines() if path.exists() else []

    def wait_until(self, condition: Callable[[], object], what: str) -> None:
        """Wait until `condition` holds; fail, saying `what`, if it never does."""

        end = time.monotonic() + PATIENCE_SECONDS
        while not condition():
            if time.monotonic() > end:
                self.fail(f"never happened: {what}")
            time.sleep(0.02)

    def wait_for_log(self, line: str) -> None:
        self.wait_until(lambda: line in self.log(), f"{line!r} in the log")

    def show(self, **limits: float) -> str:
        """The status view, as a caller sees it."""

        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.assertEqual(
                check_turn.main([], limits=check_turn.Limits(**{**QUICK, **limits})), 0)
        return printed.getvalue()

    def wait_for_line(self, count: int) -> None:
        """Wait until `count` callers wait for the turn."""

        self.wait_until(lambda: f"Waiting: {count}" in self.show(), f"{count} waiting")


class RunningACommandTests(HelperTestCase):
    def test_the_commands_output_and_exit_code_come_through(self) -> None:
        code = "import sys; print('to stdout'); print('to stderr', file=sys.stderr); sys.exit(3)"

        status, printed = self.run_helper(python(code))

        self.assertEqual(status, 3)
        self.assertIn("to stdout\n", printed)
        self.assertIn("to stderr\n", printed)
        # So a reader can tell the command's own code from one of the helper's.
        self.assertIn("the command ended with exit code 3", printed)

    def test_the_code_of_a_crashed_command_comes_through_as_a_shell_gives_it(self) -> None:
        if ON_WINDOWS:
            # Windows' code for a program that touched memory it may not. Python
            # takes such a large number only in its negative form.
            crash, expected = "os._exit(0xC0000005 - 2**32)", 0xC0000005
        else:
            crash, expected = "os.kill(os.getpid(), 9)", 128 + 9

        status, _ = self.run_helper(python(f"import os; {crash}"))

        self.assertEqual(status, expected)

    def test_no_shell_reads_the_arguments(self) -> None:
        arguments = ["two words", "a&b", "$HOME", "%PATH%", "*", 'say "hi"', ""]

        status, printed = self.run_helper(
            python("import json, sys; print(json.dumps(sys.argv[1:]))", *arguments))

        self.assertEqual(status, 0, printed)
        self.assertIn(json.dumps(arguments), printed)

    @unittest.skipUnless(ON_WINDOWS, "only Windows has .cmd files")
    def test_a_command_installed_as_a_cmd_file_runs(self) -> None:
        # As `npm` is installed: a script for other shells beside the .cmd file.
        # The space in the folder's name is as in `Program Files`.
        installed = self.project / "installed tools"
        installed.mkdir()
        (installed / "tool").write_text("#!/bin/sh\nexit 9\n")
        (installed / "tool.cmd").write_text(
            f'@"{sys.executable}" -c "import json, sys; print(json.dumps(sys.argv[1:]))" %*\n'
            "@exit /b 4\n")
        os.environ["PATH"] = f"{installed}{os.pathsep}{os.environ['PATH']}"
        arguments = ["test", "two words", "a&b|c", "x=y", "C:\\with space\\", "wow!"]

        status, printed = self.run_helper(["tool", *arguments])

        self.assertEqual(status, 4, printed)
        self.assertIn(json.dumps(arguments), printed)

    @unittest.skipUnless(ON_WINDOWS, "only Windows has .cmd files")
    def test_text_a_cmd_file_would_change_is_refused(self) -> None:
        tool = self.project / "tool.cmd"
        tool.write_text("@echo it ran\n")
        for argument in ("%PATH%", 'say "hi"', "two\nlines"):
            with self.subTest(argument):
                status, printed = self.run_helper([str(tool), argument])
                self.assertEqual(status, check_turn.MISUSE)
                self.assertIn(".cmd file", printed)
                self.assertNotIn("it ran", printed)

    def test_misuse_is_refused_with_what_to_type(self) -> None:
        for arguments in (["pytest"], ["--"], ["--now", "--", "pytest"]):
            with self.subTest(arguments):
                printed = io.StringIO()
                with contextlib.redirect_stderr(printed):
                    self.assertEqual(check_turn.main(arguments), check_turn.MISUSE)
                self.assertIn("check_turn.py -- <command>", printed.getvalue())

    def test_a_command_that_does_not_exist_is_refused(self) -> None:
        status, printed = self.run_helper(["no-such-program-anywhere"])

        self.assertEqual(status, check_turn.MISUSE)
        self.assertIn("no-such-program-anywhere", printed)


class TakingTurnsTests(HelperTestCase):
    def test_two_runs_started_together_do_not_overlap(self) -> None:
        both = [self.start_stand_in("a"), self.start_stand_in("b")]
        self.wait_until(self.log, "a first run")
        self.wait_for_line(1)
        first = self.log()[0].split()[0]
        second = "b" if first == "a" else "a"
        self.assertEqual(self.log(), [f"{first} start"])

        self.let_go("a")
        self.let_go("b")

        for process in both:
            status, printed = self.finish(process)
            self.assertEqual(status, 0, printed)
        self.assertEqual(self.log(), [f"{first} start", f"{first} end",
                                      f"{second} start", f"{second} end"])

    def test_waiters_run_in_order_of_arrival(self) -> None:
        names = ["holder", "one", "two", "three"]
        processes = []
        for waiting, name in enumerate(names):
            processes.append(self.start_stand_in(name))
            if name == "holder":
                self.wait_for_log("holder start")
            else:
                self.wait_for_line(waiting)

        for name in reversed(names):
            self.let_go(name)

        for process in processes:
            self.assertEqual(self.finish(process)[0], 0)
        self.assertEqual([line for line in self.log() if line.endswith("start")],
                         ["holder start", "one start", "two start", "three start"])

    def test_after_a_failed_command_the_next_waiter_runs(self) -> None:
        failing = self.start_stand_in("failing", exit_code=7)
        self.wait_for_log("failing start")
        following = self.start_stand_in("following")
        self.wait_for_line(1)
        self.let_go("following")

        self.let_go("failing")

        self.assertEqual(self.finish(failing)[0], 7)
        self.assertEqual(self.finish(following)[0], 0)

    def test_two_callers_with_the_same_folder_and_command_run_one_at_a_time(self) -> None:
        twins = [self.start_stand_in("twin")]
        self.wait_for_log("twin start")
        twins.append(self.start_stand_in("twin"))
        self.wait_for_line(1)
        twins.append(self.start_stand_in("twin"))
        self.wait_for_line(2)
        self.assertEqual(self.log(), ["twin start"])

        self.let_go("twin")

        for twin in twins:
            self.assertEqual(self.finish(twin)[0], 0)
        self.assertEqual(self.log(), ["twin start", "twin end"] * 3)

    def test_after_the_helper_is_killed_the_next_waiter_runs(self) -> None:
        killed = self.start_stand_in("killed")
        self.wait_for_log("killed start")
        following = self.start_stand_in("following")
        self.wait_for_line(1)
        self.let_go("following")

        # Only the helper is killed. Its command runs on, which shows that the
        # command does not hold the turn.
        killed.kill()

        self.assertEqual(self.finish(following)[0], 0)
        self.assertNotIn("killed end", self.log())
        self.assertIn("The turn is free", self.show())
        self.let_go("killed")
        self.wait_for_log("killed end")

    def test_a_busy_processor_starts_nothing(self) -> None:
        self.let_go("job")

        status, printed = self.finish(self.start_stand_in("job", load=61, wait_seconds=0.3))

        self.assertEqual(status, check_turn.NOT_YOUR_TURN)
        self.assertEqual(self.log(), [])
        self.assertIn("The turn is free", printed)
        self.assertIn("61% busy", printed)


class LeavingAndReturningTests(HelperTestCase):
    """What becomes of a caller's place when its wait is over."""

    def start_holder(self) -> subprocess.Popen:
        """Start a run that holds the turn until `let_go("holder")`."""

        holder = self.start_stand_in("holder")
        self.wait_for_log("holder start")
        return holder

    def leave(self, name: str, **limits: float) -> str:
        """Let the caller `name` wait in vain once; what it was told."""

        status, printed = self.finish(self.start_stand_in(name, wait_seconds=0.2, **limits))
        self.assertEqual(status, check_turn.NOT_YOUR_TURN, printed)
        return printed

    def test_a_waiter_that_left_blocks_nobody(self) -> None:
        holder = self.start_holder()
        self.leave("left")
        present = self.start_stand_in("present")
        self.wait_for_line(2)
        self.let_go("present")

        self.let_go("holder")

        self.assertEqual(self.finish(holder)[0], 0)
        self.assertEqual(self.finish(present)[0], 0)

    def test_a_waiter_that_returns_in_time_has_its_place_back(self) -> None:
        self.start_holder()
        self.leave("early")
        late = self.start_stand_in("late")
        self.wait_for_line(2)

        early = self.start_stand_in("early")
        self.wait_until(lambda: "away" not in self.show(), "the return of the first waiter")
        for name in ("early", "late", "holder"):
            self.let_go(name)

        for process in (early, late):
            self.assertEqual(self.finish(process)[0], 0)
        self.assertEqual(self.log()[2:], ["early start", "early end", "late start", "late end"])

    def test_a_waiter_that_was_killed_and_returns_at_once_has_its_place_back(self) -> None:
        self.start_holder()
        killed = self.start_stand_in("early")
        self.wait_for_line(1)
        late = self.start_stand_in("late")
        self.wait_for_line(2)

        # The queue cannot yet know that the first caller is gone, so the new
        # call stands last until it does.
        killed.kill()
        early = self.start_stand_in("early", present_seconds=1)
        self.wait_for_line(3)
        self.wait_for_line(2)
        for name in ("early", "late", "holder"):
            self.let_go(name)

        for process in (early, late):
            self.assertEqual(self.finish(process)[0], 0)
        self.assertEqual(self.log()[2:], ["early start", "early end", "late start", "late end"])

    def test_a_waiter_that_returns_too_late_has_lost_its_place(self) -> None:
        self.start_holder()
        self.leave("early")
        late = self.start_stand_in("late", keep_place_seconds=1)
        self.wait_until(lambda: "away" not in self.show(), "the end of the kept place")
        self.wait_for_line(1)

        early = self.start_stand_in("early")
        self.wait_for_line(2)
        for name in ("early", "late", "holder"):
            self.let_go(name)

        for process in (early, late):
            self.assertEqual(self.finish(process)[0], 0)
        self.assertEqual(self.log()[2:], ["late start", "late end", "early start", "early end"])

    def test_a_present_caller_keeps_its_place_from_another_with_the_same_command(self) -> None:
        self.start_holder()
        self.leave("twin")  # A place that is free to return to.
        first = self.start_stand_in("twin")  # Returns to it.
        self.wait_until(lambda: "away" not in self.show(), "the return of the first twin")
        self.start_stand_in("other")
        self.wait_for_line(2)

        self.start_stand_in("twin")

        # The new twin stands behind both instead of in the first one's place.
        self.wait_for_line(3)
        self.assertIsNone(first.poll())

    def test_a_caller_that_leaves_keeps_its_place_from_a_twin_beside_it(self) -> None:
        self.start_holder()
        first = self.start_stand_in("twin", wait_seconds=1.5)
        self.wait_for_line(1)
        self.start_stand_in("twin")
        self.wait_for_line(2)

        self.finish(first)
        time.sleep(0.3)  # Several looks at the queue, in which the twin could move up.

        shown = self.show()
        self.assertRegex(shown, r"1\. some-project, .*away")
        self.assertRegex(shown, r"2\. some-project, .*\)\n")

    def test_a_place_from_before_the_clock_was_set_back_blocks_nobody(self) -> None:
        tomorrow = time.time() + 24 * 60 * 60
        stale = check_turn.Place("gone", "some-key", "some-project", check_turn.WAITING,
                                 arrived=tomorrow, last_heard=tomorrow)
        self.queue.mkdir()
        (self.queue / "queue.json").write_text(json.dumps([dataclasses.asdict(stale)]))

        status, printed = self.run_helper(python("pass"), wait_seconds=1)

        self.assertEqual(status, 0, printed)

    def test_a_caller_whose_place_was_taken_over_is_told(self) -> None:
        self.start_holder()
        # This one looks at the queue so seldom that it counts as away.
        slow = self.start_stand_in("twin", poll_seconds=2, wait_seconds=1)
        self.wait_for_line(1)
        self.wait_until(lambda: "away" in self.show(present_seconds=1),
                        "the slow caller to count as away")

        self.start_stand_in("twin", present_seconds=1)

        status, printed = self.finish(slow)
        self.assertEqual(status, check_turn.NOT_YOUR_TURN)
        self.assertIn("lost its place", printed)
        self.assertIn("2 of 2", printed)

    def test_the_message_says_who_when_which_place_and_what_next(self) -> None:
        self.start_holder()
        self.leave("ahead")

        printed = self.leave("caller")

        clock = r"since \d\d:\d\d \(\d+ s\)"
        self.assertIn("not your turn", printed)
        self.assertIn("The command was not run", printed)
        self.assertRegex(printed, f"held by some-project {clock}")
        self.assertRegex(printed, f"Your place: 2 of 2, {clock}")
        self.assertIn("Run the same command again now", printed)
        self.assertNotIn("Tell the user", printed)

    def test_a_long_wait_in_all_also_says_to_tell_the_user(self) -> None:
        self.start_holder()
        self.leave("caller", tell_user_seconds=0.5)
        time.sleep(0.5)  # The time in all is what this test is about.

        printed = self.leave("caller", tell_user_seconds=0.5)

        self.assertIn("Tell the user", printed)
        self.assertIn("held by some-project", printed)
        self.assertIn("Your place: 1 of 1", printed)


class CancellingTests(HelperTestCase):
    def cancel(self, helper: subprocess.Popen) -> None:
        """Ask the helper to stop, as Ctrl-C or a closing terminal does."""

        # Windows can send only Ctrl-Break to a chosen process group.
        helper.send_signal(signal.CTRL_BREAK_EVENT if ON_WINDOWS else signal.SIGTERM)

    def test_cancelling_ends_the_command_and_its_children_before_the_next_run(self) -> None:
        cancelled = self.start(python(STARTS_A_CHILD))
        alive = self.project / "alive.txt"
        self.wait_until(alive.exists, "a sign of life from the child")
        # The next command fails if the child still writes while it runs.
        following = self.start(python(
            "import sys, time; from pathlib import Path\n"
            "seen = Path('alive.txt').read_text(); time.sleep(0.4)\n"
            "sys.exit(5 if Path('alive.txt').read_text() != seen else 0)"))
        self.wait_for_line(1)

        self.cancel(cancelled)

        status, printed = self.finish(cancelled)
        self.assertGreater(status, 128)
        self.assertIn("cancelled", printed)
        self.assertEqual(self.finish(following)[0], 0)

    def test_a_caller_cancelled_while_it_waits_leaves_at_once_and_keeps_its_place(self) -> None:
        self.start_stand_in("holder")
        self.wait_for_log("holder start")
        waiter = self.start_stand_in("waiter")
        self.wait_for_line(1)

        cancelled_at = time.monotonic()
        self.cancel(waiter)

        status, printed = self.finish(waiter)
        self.assertLess(time.monotonic() - cancelled_at, QUICK["wait_seconds"] / 2)
        self.assertGreater(status, 128)
        self.assertIn("The command was not run", printed)
        self.assertRegex(self.show(), r"1\. some-project, .*away")
        self.assertEqual(self.log(), ["holder start"])


class NestedCallTests(HelperTestCase):
    def call_helper(self, command: Sequence[str]) -> list[str]:
        """A command that itself calls the helper, on a busy computer."""

        limits = json.dumps({**QUICK, "wait_seconds": 0.2})
        return python(START_HELPER, limits, "99", "--", *command)

    def test_a_command_that_calls_the_helper_again_runs_at_once(self) -> None:
        inner = self.call_helper(python("import sys; print('inner ran'); sys.exit(6)"))

        status, printed = self.run_helper(inner)

        self.assertEqual(status, 6)
        self.assertIn("inner ran", printed)

    def test_the_mark_of_an_ended_turn_opens_nothing(self) -> None:
        # As in a program that a command left running in the background, which
        # still has the environment of a turn that is over.
        os.environ[check_turn.HOLDER_VARIABLE] = "a-turn-that-ended"
        self.start_stand_in("holder")
        self.wait_for_log("holder start")

        status, printed = self.run_helper(python("print('it ran')"), wait_seconds=0.2)

        self.assertEqual(status, check_turn.NOT_YOUR_TURN)
        self.assertNotIn("it ran", printed)


class UnreadableQueueTests(HelperTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.queue.mkdir()

    def test_the_command_still_runs_with_a_warning(self) -> None:
        for content in ("{ half a fi", '[{"caller": 1}]', "7", '["\\ud800"]'):
            with self.subTest(content):
                (self.queue / "queue.json").write_text(content)
                status, printed = self.run_helper(python("print('it ran')"))
                self.assertEqual(status, 0, printed)
                self.assertIn("it ran", printed)
                self.assertEqual(printed.count("cannot be read"), 1)
                self.assertIn("queue.json", printed)

    def test_the_lock_and_the_load_check_still_hold(self) -> None:
        (self.queue / "queue.json").write_text("{ half a fi")
        self.start_stand_in("holder")
        self.wait_for_log("holder start")

        while_held = self.finish(self.start_stand_in("waiter", wait_seconds=0.2))
        self.let_go("holder")
        self.wait_until(lambda: "The turn is free" in self.show(), "the end of the first run")
        while_busy = self.finish(self.start_stand_in("waiter", wait_seconds=0.2, load=99))

        for status, printed in (while_held, while_busy):
            self.assertEqual(status, check_turn.NOT_YOUR_TURN)
            self.assertIn("The command was not run", printed)
            # Once for the whole wait, not at every look.
            self.assertEqual(printed.count("warning"), 1)
        self.assertIn("99% busy", while_busy[1])
        self.assertEqual(self.log(), ["holder start", "holder end"])

    def test_a_folder_that_cannot_hold_the_lock_stops_the_run(self) -> None:
        # A file stands where the folder should be.
        os.environ[check_turn.FOLDER_SETTING] = __file__

        status, printed = self.run_helper(python("print('it ran')"))

        self.assertEqual(status, check_turn.MISUSE)
        self.assertNotIn("it ran", printed)
        self.assertIn(check_turn.FOLDER_SETTING, printed)


class StatusAndStorageTests(HelperTestCase):
    def folder_contents(self) -> dict[str, tuple[bytes, int]]:
        """Each file of the queue: its bytes, and when it was last changed."""

        return {path.name: (path.read_bytes(), path.stat().st_mtime_ns)
                for path in self.queue.glob("*.json")} | {
                path.name: (b"", path.stat().st_mtime_ns) for path in self.queue.glob("*.lock")}

    def test_the_status_view_makes_no_queue_where_there_is_none(self) -> None:
        self.assertIn("The turn is free", self.show())
        self.assertIn("Waiting: 0", self.show())
        self.assertFalse(self.queue.exists())

    def test_the_status_view_shows_the_line_and_changes_nothing(self) -> None:
        holder = self.start_stand_in("holder")
        self.wait_for_log("holder start")
        other_project = self.project.parent / "other-project"
        other_project.mkdir()
        waiter = self.start(python("pass"), folder=other_project, wait_seconds=0.2)
        self.assertEqual(self.finish(waiter)[0], check_turn.NOT_YOUR_TURN)
        before = self.folder_contents()

        shown = self.show()

        self.assertRegex(shown, r"held by some-project since \d\d:\d\d")
        self.assertIn("Waiting: 1", shown)
        self.assertRegex(shown, r"1\. other-project, since \d\d:\d\d .*away")
        self.assertEqual(self.folder_contents(), before)
        self.assertIsNone(holder.poll())

    def test_the_stored_queue_holds_no_command_text_and_no_path(self) -> None:
        secret = "token-abc123"
        holder = self.start_stand_in("holder")
        self.wait_for_log("holder start")
        waiter = self.start(python("pass", secret), wait_seconds=0.2)
        self.finish(waiter)

        stored = b"".join((self.queue / name).read_bytes()
                          for name in os.listdir(self.queue) if name.endswith(".json"))

        self.assertIn(b"some-project", stored)
        for unwanted in (secret, "holder", "import", self.project.parent.name):
            self.assertNotIn(unwanted.encode(), stored)
        self.assertIsNone(holder.poll())

    def test_a_queue_folder_that_depends_on_where_you_are_is_refused(self) -> None:
        os.environ[check_turn.FOLDER_SETTING] = "queue"
        status, printed = self.run_helper(python("pass"))
        self.assertEqual(status, check_turn.MISUSE)
        self.assertIn(check_turn.FOLDER_SETTING, printed)


class ProcessorLoadTests(unittest.TestCase):
    def test_the_load_is_the_busy_share_of_the_last_seconds(self) -> None:
        # One reading each second: busy and total processor time so far.
        readings = iter([(500, 1000), (590, 1100), (610, 1200), (620, 1300)])
        seconds = iter([0, 1, 2, 3])
        load = check_turn.ProcessorLoad(
            2, read_times=lambda: check_turn.ProcessorTimes(*next(readings)),
            clock=lambda: next(seconds))

        # Unknown until two seconds are covered; then 110 of 200, then 30 of 200.
        self.assertEqual([load(), load(), load(), load()], [None, None, 55, 15])

    def test_the_real_reading_of_this_computer_is_a_percentage(self) -> None:
        load = check_turn.measure_processor_load(0.2)
        load()
        time.sleep(0.4)  # The load is measured over time.
        self.assertGreaterEqual(load(), 0)
        self.assertLessEqual(load(), 100)


if __name__ == "__main__":
    unittest.main()
