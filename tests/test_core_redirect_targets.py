"""A redirect's target is one whole shell word, however it is spelled, and
hides nothing that comes after it.

The spellings were run in real bash and Windows PowerShell with `git`
replaced by a stub: each command below is one whose last part the shell runs.
A spelling the reading ends too early, or too late, takes the next command
with it, so `cat < 'a b'; git push --force origin main` once met no gate.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from claude_code_adapter_support import ROUTER, Session, decision, reason

from goated_core import shell
from goated_core.events import POSIX, POWERSHELL

BASH_OPERATORS = ("<", ">", ">>", "2>", "2>>", "&>", "&>>", ">|", "<>", ">&", "<&", "3<", "<<<")
BASH_TARGETS = (
    "ab", "'a b'", '"a b"', "a\\ b", "a' 'b", "$'a b'", "$'a\\'b'", '$"a b"', "''", '""',
    '"a\\"b"', "a\\;b", "a\\'b", "'a'\\''b'", "'a;b'", "a'b;c'd", "a#b", "a\\\nb", "${x:-a b}",
    "$(echo ab)", "$(echo a)b", "a$(echo b)c", "$(echo a)' b'", "$(echo a)#b", "`echo ab`",
    '"$(echo ab)"', '"$(echo "a b")"', "a{b}c", "a}b", "{a}", "@'\nb'",
    "${x:-'}'}", '${x:-"}"}', "${x:-${y}}", '"${x:-"a\'b"}"', '"${x:-it\'s}"', '"`echo "a\'b"`"',
    '"$(echo "a\'b")"',
)
POWERSHELL_OPERATORS = (">", ">>", "2>", "2>>", "3>", "*>", "*>>")
POWERSHELL_TARGETS = (
    "ab", "'a b'", '"a b"', "a` b", "a`;b", "a`'b", 'a`"b', "a' 'b", "'a''b'", '"a""b"',
    '"a`"b"', "a\\", "'a\\'", '"a b\\"', "\u2018a b\u2019", "\u2018a'", "\u201ca'b\u201d",
    "$('ab')", "('ab')", "$('a')b",
)
HEREDOC_DELIMITERS = (
    ("<<EOF", "EOF"), ("<< EOF", "EOF"), ("<<-EOF", "\tEOF"), ("<<'EOF'", "EOF"),
    ("<<\\EOF", "EOF"), ("<<'A B'", "A B"), ('<<"A B"', "A B"), ("<<A\\ B", "A B"),
    ("<<E'O'F", "EOF"), ("<<$'EOF'", "EOF"), ("<<1", "1"), ("<<!", "!"),
)


class ReadingTests(unittest.TestCase):
    def assert_seen(self, before: str, kind: str) -> None:
        """What `before` precedes is read as it is when it stands alone."""

        with self.subTest(before=before, kind=kind):
            read = shell.analyze(f"{before}git push --force; git commit -m x; rm -rf src", kind)
            self.assertEqual(len(read.pushes), 1)
            self.assertTrue(read.commit)
            self.assertIn("src", read.write_targets)

    def test_no_bash_target_hides_the_next_command(self) -> None:
        for operator in BASH_OPERATORS:
            for target in BASH_TARGETS:
                for space in ("", " "):
                    self.assert_seen(f"echo x {operator}{space}{target}; ", POSIX)
                    self.assert_seen(f"echo x {operator}{space}{target}\n", POSIX)

    def test_no_bash_target_hides_the_command_it_comes_before(self) -> None:
        for operator in BASH_OPERATORS:
            for target in BASH_TARGETS:
                self.assert_seen(f"{operator} {target} ", POSIX)

    def test_no_powershell_target_hides_the_next_command(self) -> None:
        for operator in POWERSHELL_OPERATORS:
            for target in POWERSHELL_TARGETS:
                for space in ("", " "):
                    self.assert_seen(f"echo x {operator}{space}{target}; ", POWERSHELL)
                    self.assert_seen(f"echo x {operator}{space}{target}\n", POWERSHELL)

    def test_a_heredoc_ends_at_its_delimiter_however_that_is_quoted(self) -> None:
        for opener, end in HEREDOC_DELIMITERS:
            self.assert_seen(f"cat {opener}\nit's\n{end}\n", POSIX)

    def test_the_file_named_is_the_one_the_shell_writes(self) -> None:
        for command, kind, target in (
            ("> 'a b'", POSIX, "a b"), ('> "a b"', POSIX, "a b"), ("> a\\ b", POSIX, "a b"),
            ("> a' 'b", POSIX, "a b"), ("> $'a b'", POSIX, "a b"), ("> $'a\\'b'", POSIX, "a'b"),
            ("> a{b}c", POSIX, "a{b}c"), ("> a\\\nb", POSIX, "ab"),
            ("> 'a b'", POWERSHELL, "a b"), ("> a` b", POWERSHELL, "a b"),
            ("> 'a''b'", POWERSHELL, "a'b"), ("> a\\b", POWERSHELL, "a\\b"),
        ):
            with self.subTest(command=command, kind=kind):
                self.assertEqual(shell.analyze(command, kind).write_targets, [target])

    def test_an_input_file_is_no_write(self) -> None:
        for command in ("cat < 'a b'", "cat < a.py", "cat 0< a", "cat <&3", "cat < $(echo a)b"):
            with self.subTest(command=command):
                self.assertFalse(shell.analyze(command).writes)


class GateTests(unittest.TestCase):
    COMMANDS = ("git push --force origin main", "git commit -m x", "rm -rf src")
    BEFORE = (
        ("Bash", "cat < 'a b'; "), ("Bash", 'cat < "a b"; '), ("Bash", "echo a > $'a\\'b'; "),
        ("Bash", "cat <<\\EOF\nit's\nEOF\n"), ("Bash", "cat <<< $'a\\'b'; "),
        ("Bash", "< a\\ b "), ("Bash", "> $(echo a)b "),
        ("PowerShell", "echo a > C:\\out\\; "), ("PowerShell", 'echo a > "C:\\my out\\"; '),
        ("PowerShell", "echo a > a`'b; "),
    )

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.s = Session(Path(temporary.name))
        self.s.prompt("Tidy the notes.")

    def test_before_routing_each_is_held_as_the_bare_command_is(self) -> None:
        for tool, before in self.BEFORE:
            for command in self.COMMANDS:
                with self.subTest(before=before, command=command):
                    held = self.s.call(tool, {"command": before + command})
                    self.assertEqual(decision(held), "deny")
                    self.assertIn("router-first", reason(held))

    def test_after_routing_a_push_or_commit_still_meets_its_own_gate(self) -> None:
        self.s.load(ROUTER)
        self.s.say("goated-route: direct")
        for command in self.COMMANDS[:2]:
            bare = reason(self.s.call("Bash", {"command": command})).splitlines()[0]
            for tool, before in self.BEFORE:
                with self.subTest(before=before, command=command):
                    held = self.s.call(tool, {"command": before + command})
                    self.assertEqual(decision(held), "deny")
                    self.assertEqual(reason(held).splitlines()[0], bare)


if __name__ == "__main__":
    unittest.main()
