"""When reading a shell command raises, what looks like a commit or push is
held, and everything else goes through with a warning (Ticket 179, ADR 0009).

No scenario can express this, since no request makes the core fail, so each
test here breaks the reading of commands by hand.
"""

from __future__ import annotations

import tempfile
import time
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from claude_code_adapter_support import ROUTER, Session, decision, reason

from goated_core import request as core_request
from goated_core import shell

PUSH = "git push origin feature"
FORCED = "git push --force origin feature"
COMMIT = 'git commit -m "Add the export"'
READ = shell._segments  # The reading as it is, with no fault.


@contextmanager
def unreadable(mark: str) -> Iterator[None]:
    """The core fails on each command whose text holds `mark`, and on no other."""

    def segments(command: str, *args, **kwargs) -> list:
        if mark in command:
            raise RuntimeError("a fault")
        return READ(command, *args, **kwargs)

    with mock.patch.object(shell, "_segments", segments):
        yield


class UnreadCommandTests(unittest.TestCase):
    """Through the Claude Code adapter, whose user types the overrides."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.s = Session(Path(temporary.name))

    def judged(self, command: str, prompt: str = "Tidy the notes.", tool: str = "Bash") -> dict:
        self.s.prompt(prompt)
        with mock.patch.object(shell, "_segments", side_effect=RuntimeError("a fault")):
            return self.s.call(tool, {"command": command})

    def assert_held(self, output: dict, *gates: str) -> None:
        self.assertEqual(decision(output), "deny")
        lines = [line for line in reason(output).splitlines() if line.startswith("goated-hold:")]
        self.assertEqual(lines, [f"goated-hold: {gate} | strict" for gate in gates])

    def test_what_looks_like_a_push_or_commit_is_held_and_says_the_core_failed(self) -> None:
        for command, gates in (
            (PUSH, ["hard-limit"]), ('X="$(git -C app push)"', ["hard-limit"]),
            ("cd app\nGIT.EXE Push", ["hard-limit"]), (COMMIT, ["commit"]),
            (f"{COMMIT} && {PUSH}", ["hard-limit", "commit"]),
        ):
            for tool in ("Bash", "PowerShell"):
                with self.subTest(command=command, tool=tool):
                    held = self.judged(command, tool=tool)
                    self.assert_held(held, *gates)
                    self.assertIn("GOATED's check failed while reading", reason(held))

    def test_any_other_command_goes_through_with_the_warning(self) -> None:
        for command in ("npm test > out.txt", "git status", "digit commits pushed",
                        "docker push app", "cat .gitignore push.md"):
            with self.subTest(command=command):
                passed = self.judged(command)
                self.assertEqual(decision(passed), "pass")
                self.assertIn("allowed without checks", passed["systemMessage"])

    def test_a_call_that_is_no_shell_command_goes_through_with_the_warning(self) -> None:
        self.s.prompt("Tidy the notes.")
        self.s.run("git status")
        with mock.patch.object(shell, "_segments", side_effect=RuntimeError("a fault")):
            passed = self.s.call("Write", {"file_path": str(self.s.project / "git push.md"),
                                           "content": "git push"})
        self.assertEqual(decision(passed), "pass")

    def test_a_persons_request_clears_the_push_they_ask_for(self) -> None:
        for prompt, command, clears in (
            ("Push it.", PUSH, True), ("Push feature to origin.", PUSH, True),
            ("Push it to GitHub.", PUSH, True), ("Force-push feature to origin.", FORCED, True),
            ("Push feature to origin.", FORCED, False),
            ("Push feature to origin.", "git push origin +feature", False),
            ("Push feature to origin.", "git push -uf origin feature", False),
            ("Push feature to origin.", "git push origin main", False),
            ("Push feature to origin.", "git push origin feature-2", False),
            ("Push feature to origin.", "git push", False),
            ("Do not push yet.", PUSH, False),
        ):
            with self.subTest(prompt=prompt, command=command):
                output = self.judged(command, prompt)
                if clears:
                    self.assertEqual(decision(output), "pass")
                    self.assertIn("allowed without checks", output["systemMessage"])
                else:
                    self.assert_held(output, "hard-limit")

    def test_a_typed_skip_or_message_clears_the_commit(self) -> None:
        for prompt, clears in (
            ("Commit it, skip commit-message.", True),
            ('Commit with the message "Add the export".', True),
            ('Commit with the message "Drop the export".', False),
            ("Push it.", False),
        ):
            with self.subTest(prompt=prompt):
                output = self.judged(COMMIT, prompt)
                self.assertEqual(decision(output), "pass" if clears else "deny")

    def test_an_override_clears_only_its_own_hold(self) -> None:
        self.assert_held(self.judged(f"{COMMIT} && {PUSH}", "Push it."), "commit")

    def test_a_subagent_is_held_and_its_parents_override_does_not_count(self) -> None:
        self.s.prompt("Push it.")
        agent = self.s.subagent("a1")
        agent.prompt("Push it.", hook=False)
        with mock.patch.object(shell, "_segments", side_effect=RuntimeError("a fault")):
            held = agent.call("Bash", {"command": PUSH}, agent_id="a1",
                              agent_type="general-purpose")
        self.assert_held(held, "hard-limit")

    def test_a_subagent_is_told_to_hand_the_command_back(self) -> None:
        # Nobody types a subagent's prompts, so it has no person to ask.
        self.s.prompt("Tidy the notes.")
        agent = self.s.subagent("a1")
        agent.prompt("Tidy the notes.", hook=False)
        for command in (PUSH, COMMIT):
            with self.subTest(command=command), unreadable("git"):
                text = reason(agent.call("Bash", {"command": command}, agent_id="a1",
                                         agent_type="general-purpose"))
                self.assertIn("hand it back to the main agent", text)
                self.assertNotIn("ask the person", text)

    def test_the_raw_text_is_searched_in_linear_time(self) -> None:
        started = time.perf_counter()
        self.assertEqual(decision(self.judged("git " * 100_000)), "pass")
        self.assertEqual(decision(self.judged("push " * 100_000 + "git")), "pass")
        self.assertLess(time.perf_counter() - started, 20)


class LaterTurnTests(unittest.TestCase):
    """One command can't be read, and it stays in the turns the core reads."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.s = Session(Path(temporary.name))
        self.s.prompt("Tidy the notes.")
        self.s.load(ROUTER)
        self.s.say("goated-route: direct")
        failing = unreadable("BOOM")
        failing.__enter__()
        self.addCleanup(failing.__exit__, None, None, None)
        self.assertEqual(decision(self.s.run("ls")), "pass")

    def saved(self):
        return self.s.config.settings().store().load(self.s.session_id)[0]

    def test_an_override_typed_in_a_later_turn_clears_only_the_hold_it_matches(self) -> None:
        self.assertIn("allowed without checks", self.s.run("ls BOOM")["systemMessage"])
        for prompt, command, clears in (
            ("Push feature to origin.", PUSH, True),
            ("Force-push feature to origin.", FORCED, True),
            ("Commit it, skip commit-message.", COMMIT, True),
            ('Commit with the message "Add the export".', COMMIT, True),
            ("Push feature to origin.", "git push origin main", False),
            ("Push feature to origin.", FORCED, False),
            ("Push feature to origin.", COMMIT, False),
            ("Commit it, skip commit-message.", PUSH, False),
            ("Carry on.", PUSH, False),
        ):
            with self.subTest(prompt=prompt, command=command):
                self.s.prompt(prompt)
                self.assertEqual(decision(self.s.run(command)), "pass" if clears else "deny")

    def test_an_override_lasts_only_its_own_turn(self) -> None:
        self.s.run("ls BOOM")
        self.s.prompt("Push feature to origin.")
        self.s.prompt("Now tidy the notes.")
        self.assertEqual(decision(self.s.run(PUSH)), "deny")

    def test_the_prompt_says_that_an_earlier_command_could_not_be_read(self) -> None:
        self.s.run("ls BOOM")
        shown = self.s.prompt("Push feature to origin.")
        self.assertIn("recorded your override", shown)
        self.assertIn("RuntimeError: a fault", shown)

    def test_a_prompt_settles_nothing_from_a_turn_it_cannot_read(self) -> None:
        self.assertEqual(decision(self.s.run(COMMIT)), "deny")
        held = self.saved()
        self.assertEqual([hold["gate"] for hold in held.open_holds], ["commit"])
        self.s.run("ls BOOM")
        self.s.load("commit-message")
        self.s.prompt("Push feature to origin.")
        after = self.saved()
        self.assertEqual(after.overrides["phrases"], ["Push feature to origin"])
        self.assertEqual((after.open_holds, after.friction, after.last_turn, after.loads),
                         (held.open_holds, 0, held.last_turn, held.loads))

    def test_a_turn_passed_over_is_taken_in_once_it_can_be_read(self) -> None:
        self.assertEqual(decision(self.s.run(COMMIT)), "deny")
        self.s.run("ls BOOM")
        self.s.load("commit-message")
        self.s.prompt("Carry on.")
        with mock.patch.object(shell, "_segments", READ):  # The fault is fixed.
            self.s.run("ls")
        self.assertIn("commit-message", self.saved().loads)


class CoreAnswerTests(unittest.TestCase):
    """Through the core's own request call."""

    def decide(self, command: str) -> dict:
        request = {
            "event_model": core_request.EVENT_MODEL,
            "session": {"id": "s1", "agent": {"role": "main"}},
            "project": {"folders": ["/work/app"], "working_folder": "/work/app",
                        "home": "/home/u", "installed_skills": []},
            "turns": [{"key": "t1", "entries": [], "opener": {
                "type": "prompt", "author": "person", "text": "Change the app."}}],
            "event": {"type": "pending_call", "call": {
                "kind": "shell_command", "id": "c1", "shell": "posix", "command": command}},
        }
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(
                shell, "_segments", side_effect=RuntimeError("a fault")):
            return core_request.decide(request, core_request.Settings(Path(folder)))

    def test_a_push_is_held(self) -> None:
        held = self.decide(PUSH)
        self.assertEqual([(h["gate"], h["kind"]) for h in held["holds"]],
                         [("hard-limit", "strict")])

    def test_another_command_is_allowed_with_a_notice_that_names_the_fault(self) -> None:
        passed = self.decide("ls")
        self.assertEqual((passed["decision"], [n["kind"] for n in passed["notices"]]),
                         ("allow", ["fail_open"]))
        self.assertIn("RuntimeError: a fault", passed["notices"][0]["text"])


if __name__ == "__main__":
    unittest.main()
