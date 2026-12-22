"""A redirect with no command before it (`> out.txt`) is read as the write it
is, and never stops the core from judging the rest of the command.

It once raised inside the core, which then allowed the whole command
unjudged, so `> out.txt; git push --force origin main` met no gate.
"""

from __future__ import annotations

import random
import tempfile
import unittest
from pathlib import Path

from claude_code_adapter_support import ROUTER, Session, context, decision, reason

from goated_core import shell
from goated_core.events import POSIX, POWERSHELL

# Pieces a generated command is made of: words, and every mark the shell
# reading treats specially, so that they meet in orders nobody writes.
PIECES = (
    "git", "commit", "echo", "a", "cat", "rm", "tee", "cd", "sudo", "env", "time", "x=1", "x=",
    "for", "in", "do", "done", "if", "then", "fi", "case", "esac", "!", "function", "()", "(", ")",
    "{", "}", "$(", "`", '"', "'", "&&", "||", "|", "|&", "&", ";", "\n", ">", ">>", ">x", "2>",
    "&>x", "<x", "<<EOF", "EOF", "<<<", '@"', '"@', "\\", "[[", "]]", "# c\n", "nul", "/dev/null",
)


class ReadingTests(unittest.TestCase):
    def test_it_writes_each_file_it_names(self) -> None:
        for command, targets in (
            ("> out.txt", ["out.txt"]), (">> out.txt", ["out.txt"]), ("2> err.txt", ["err.txt"]),
            ("> a.txt > b.txt", ["a.txt", "b.txt"]), ("> out.txt; ls", ["out.txt"]),
            ("ls; > out.txt", ["out.txt"]), ("cd /srv && > out.txt", ["/srv/out.txt"]),
            ("(ls) > out.txt", ["out.txt"]), ("{ ls; } > out.txt", ["out.txt"]),
            ("> a.txt; rm b.txt", ["a.txt", "b.txt"]),
        ):
            for kind in (POSIX, POWERSHELL):
                with self.subTest(command=command, kind=kind):
                    read = shell.analyze(command, kind)
                    self.assertEqual(read.write_targets, targets)
                    self.assertTrue(read.writes)
                    self.assertFalse(read.read_only)

    def test_a_null_device_is_no_write(self) -> None:
        for command, kind, writes in (
            ("> /dev/null", POSIX, False), ("> $null", POWERSHELL, False),
            ("> nul", POWERSHELL, False), ("> nul", POSIX, True),
        ):
            with self.subTest(command=command, kind=kind):
                self.assertEqual(shell.analyze(command, kind).writes, writes)

    def test_it_only_writes_the_files_it_names(self) -> None:
        for command, only in (("> out.txt", True), ("> out.txt && ls", True),
                              ("> out.txt; make docs", False), ("(make docs) > out.txt", False)):
            with self.subTest(command=command):
                self.assertEqual(shell.analyze(command, shell.POSIX).only_reads_and_writes_files, only)

    def test_a_check_before_or_inside_it_still_counts(self) -> None:
        for command, is_check in (("(cd app && pytest) > log.txt", True),
                                  ("> log.txt; pytest", True), ("make x || (pytest) > log", False)):
            with self.subTest(command=command):
                self.assertEqual(shell.analyze(command, shell.POSIX).is_check, is_check)

    def test_a_redirect_with_no_file_is_read_without_error(self) -> None:
        for command in (">", ">>", ">; ls", ">> && ls", "<", "< in.txt", "<<EOF\na\nEOF", "2>&1"):
            for kind in (POSIX, POWERSHELL):
                with self.subTest(command=command, kind=kind):
                    self.assertEqual(shell.analyze(command, kind).write_targets, [])

    def test_a_redirect_with_no_file_hides_nothing_after_it(self) -> None:
        # PowerShell runs what follows a lone `>`, which it takes for an
        # unknown command; both shells run what a `$( )` or `>( )` holds.
        for command, kind, writes in (
            (">; git push --force", POWERSHELL, False), (">\ngit push --force", POWERSHELL, False),
            ("echo a > $(git push --force)", POSIX, True),
            ("echo a > $(git push --force)", POWERSHELL, True),
            ("echo a > (git push --force)", POWERSHELL, True),
            ("echo a > >(git push --force)", POSIX, True),
            ("cat <<< $(git push --force)", POSIX, False),
        ):
            with self.subTest(command=command, kind=kind):
                read = shell.analyze(command, kind)
                self.assertEqual(len(read.pushes), 1)
                self.assertEqual(read.writes, writes)

    def test_no_generated_command_stops_the_reading(self) -> None:
        rng = random.Random(170)
        for _ in range(4000):
            command = "".join(rng.choice(PIECES) + rng.choice(("", " ", " "))
                              for _ in range(rng.randint(1, 9)))
            for kind in (POSIX, POWERSHELL):
                with self.subTest(command=command, kind=kind):
                    shell.analyze(command, kind)


class GateTests(unittest.TestCase):
    """The three commands the bypass was shown with."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.s = Session(Path(temporary.name))
        self.s.prompt("Tidy the notes.")

    def test_before_routing_the_whole_command_waits_for_the_router(self) -> None:
        for command in ("> out.txt; git commit -m x", "> out.txt; git push --force origin main",
                        "> out.txt; rm -rf src", "> out.txt", ">> out.txt"):
            for tool in ("Bash", "PowerShell"):
                with self.subTest(command=command, tool=tool):
                    held = self.s.call(tool, {"command": command})
                    self.assertEqual(decision(held), "deny")
                    self.assertIn("router-first", reason(held))

    def test_after_routing_what_follows_it_still_meets_its_own_gate(self) -> None:
        self.s.load(ROUTER)
        self.s.say("goated-route: direct")
        for bare, control in (
            ("> out.txt; git commit -m x", "echo a > out.txt; git commit -m x"),
            ("> out.txt; git push --force origin main",
             "echo a > out.txt; git push --force origin main"),
        ):
            with self.subTest(command=bare):
                held = self.s.call("Bash", {"command": bare})
                self.assertEqual(decision(held), "deny")
                self.assertEqual(reason(held).splitlines()[0],
                                 reason(self.s.call("Bash", {"command": control})).splitlines()[0])

    def test_a_scratch_file_needs_no_routing(self) -> None:
        scratch = (self.s.root / "scratch" / "notes.txt").as_posix()
        for command in (f"> {scratch}", f": > {scratch}"):
            with self.subTest(command=command):
                allowed = self.s.call("Bash", {"command": command})
                self.assertNotEqual(decision(allowed), "deny")
                self.assertNotIn("internal error", context(allowed))


if __name__ == "__main__":
    unittest.main()
