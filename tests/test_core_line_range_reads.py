"""A `sed -n` that only prints line ranges is a plain read (Ticket 181).

`sed` can also edit files in place, write files, and run programs, so in a
posix command it counts only in one form: `-n` alone, then a script of line
numbers and ranges each printed with `p`, then files. Any other form, and
any text in doubt, is no plain read, and no form is one in PowerShell.
"""

from __future__ import annotations

import sys
import unittest

from enforcement_support import REPO_ROOT

CORE_DIR = REPO_ROOT / "adapters" / "core"
if str(CORE_DIR) not in sys.path:
    sys.path.insert(0, str(CORE_DIR))

from goated_core.shell import POSIX, POWERSHELL, analyze

LINE_RANGE_READS = [
    "sed -n 10,40p a.py",
    "sed -n '1,5p;9p' a.py b.py",
    'sed -n "10,40p;80p" a.py',
    "sed -n '1,40p' a.py | head",
    "sed -n 7p a.py",
    "cat a.py | sed -n 1,5p",
    "sed -n 1,5p < a.py",
    "cd sub && sed -n 1,5p a.py",
    "sed -n 1,5p a.py 2>/dev/null",
    "sed -n 1,5p a.py; sed -n 9p b.py",
    "sed -n 1,5p ./a.py ../b.py /tmp/c.py ~/d.py _e.py .f",
    "sed -n 1,5p src/*.py 'my notes.md'",
]

NO_PLAIN_READS = {
    "an option that edits in place": [
        "sed -i 1,5p a.py",
        "sed -i 's/a/b/' a.py",
        "sed -n -i 1,5p a.py",
        "sed -i -n 1,5p a.py",
        "sed -n 1,5p a.py -i",
        "sed -n 1,5p -i a.py",
        "sed -n 1,5p a.py -i.bak",
        "sed -n 1,5p a.py --in-place",
        "sed -n 1,5p a.py --in-pl=.bak",
        "sed -n 1,5p a.py '-i'",
    ],
    "options run together": [
        "sed -ni 1,5p a.py",
        "sed -in 1,5p a.py",
        "sed -nE 1,5p a.py",
        "sed -ne 1,5p a.py",
        "sed -n1,5p a.py",
        "sed -ni.bak 1,5p a.py",
    ],
    "another option, or `-n` in another place or spelling": [
        "sed 1,5p a.py",
        "sed 1,5p -n a.py",
        "sed 1,5p a.py -n",
        "sed -n -n 1,5p a.py",
        "sed -n -E 1,5p a.py",
        "sed -n -s 1,5p a.py",
        "sed --quiet 1,5p a.py",
        "sed --silent 1,5p a.py",
        "sed -n -- 1,5p a.py",
        "sed -n 1,5p -- a.py",
        "sed -n 1,5p -",
        "sed -n",
        "sed",
    ],
    "a second script, or one from a file": [
        "sed -n -e 1,5p a.py",
        "sed -n 1,5p a.py -e 'w out'",
        "sed -n 1,5p -e '1e ls' a.py",
        "sed -n 1,5p a.py --expression='w out'",
        "sed -n -f s.sed a.py",
        "sed -n 1,5p a.py -f s.sed",
        "sed -n 1,5p a.py --file=s.sed",
    ],
    "an address or command other than a printed line range": [
        "sed -n '/x/p' a.py",
        "sed -n '/x/,+5p' a.py",
        "sed -n '1,/x/p' a.py",
        "sed -n '1,+5p' a.py",
        "sed -n '1~2p' a.py",
        "sed -n '1,5!p' a.py",
        "sed -n '1,5w out' a.py",
        "sed -n '1,5p;w out' a.py",
        "sed -n '1,5pw out' a.py",
        "sed -n '1e ls' a.py",
        "sed -n '1,5p;e' a.py",
        "sed -n '1,5p;1r b.py' a.py",
        "sed -n 's/a/b/p' a.py",
        "sed -n 's/a/b/w out' a.py",
        "sed -n '1,5{p}' a.py",
        "sed -n '10,$p' a.py",
        "sed -n p a.py",
        "sed -n 1,5 a.py",
        "sed -n 1,5P a.py",
        "sed -n 1,5pp a.py",
        "sed -n '' a.py",
    ],
    "an unusual separator": [
        "sed -n '1,5p 9p' a.py",
        "sed -n '1,5p; 9p' a.py",
        "sed -n '1,5p;' a.py",
        "sed -n ';1,5p' a.py",
        "sed -n '1,5p;;9p' a.py",
        "sed -n '1,5p\n9p' a.py",
        "sed -n '1,5p\n' a.py",
        "sed -n '1, 5p' a.py",
        "sed -n '1,5 p' a.py",
        "sed -n ' 1,5p' a.py",
        "sed -n '1,5,9p' a.py",
        "sed -n '1,5p}' a.py",
        "sed -n '1,5p#n' a.py",
        "sed -n 1,5p;9p a.py",
        "sed -n '1,5p''w out' a.py",
        "sed -n '1,\u0665p' a.py",
    ],
    # The shell may turn one such word into several, an option among them.
    "a word the shell may expand into an option": [
        "sed -n 1,5p *",
        "sed -n 1,5p ?i",
        "sed -n 1,5p [-]i a.py",
        "sed -n 1,5p {-i,a.py}",
        "sed -n 1,5p a.py *",
        "sed -n {1,5p,-i} a.py",
        "sed -n [1-9]p a.py",
        "sed {-n,-i} 1,5p a.py",
        "sed -n 1,5p @(-i|a.py)",
        "sed -n 1,5p +(-i)",
        "sed -n 1,5p !(a.py)",
        "sed -n 1,5p $FLAGS a.py",
        "sed -n ${RANGE}p a.py",
        "sed -n 1,5p $(ls)",
        "sed -n 1,5p `ls`",
        r"sed -n 1,5p \-i a.py",
        "sed -n 1,5p $'-i' a.py",
    ],
    "output, a wrapper, or a joined command that is no read": [
        "sed -n 1,5p a.py > b.py",
        "sed -n 1,5p a.py >> b.py",
        "sed -n 1,5p a.py > /dev/null",
        "sed -n 1,5p a.py 2> errors.txt",
        "sed -n 1,5p a.py | tee b.py",
        "sed -n 1,5p a.py | sh",
        "sed -n 1,5p a.py && sed -i 1d a.py",
        "sed -n 1,5p a.py &",
        "(sed -n 1,5p a.py)",
        "sudo sed -n 1,5p a.py",
        "find . -name a.py | xargs sed -n 1,5p",
        "POSIXLY_CORRECT=1 sed -n 1,5p a.py",
        "/bin/sed -n 1,5p a.py",
        "./sed -n 1,5p a.py",
        "gsed -n 1,5p a.py",
        "sed -n 1,5p //host/share/a.py",
        "sed -n 1,5p <<'EOF'\na\nEOF",
        "sed -n 1,5p <(ls)",
    ],
    "another text tool, which stays out": [
        "awk 'NR<5' a.py",
        "jq . a.json",
    ],
}


class LineRangeReadsTests(unittest.TestCase):
    def test_a_printed_line_range_is_a_plain_read_in_a_posix_shell(self) -> None:
        for command in LINE_RANGE_READS:
            with self.subTest(command=command):
                self.assertTrue(analyze(command, POSIX).read_only)

    def test_no_other_form_is_a_plain_read(self) -> None:
        for why, commands in NO_PLAIN_READS.items():
            for command in commands:
                with self.subTest(why=why, command=command):
                    self.assertFalse(analyze(command, POSIX).read_only)

    def test_no_form_is_a_plain_read_in_powershell(self) -> None:
        for command in LINE_RANGE_READS:
            with self.subTest(command=command):
                self.assertFalse(analyze(command, POWERSHELL).read_only)

    def test_a_held_form_is_named_as_what_made_the_command_no_plain_read(self) -> None:
        """The routing hold quotes this, so an agent learns the form that passes."""

        for shell, command, named in (
            (POSIX, "sed 1,5p a.py", 'sed in a form other than "sed -n 1,40p a.py"'),
            (POSIX, "cat a.py | sed -n '/x/p'", 'sed in a form other than "sed -n 1,40p a.py"'),
            (POSIX, "sed -n 1,5p a.py > b.py", 'the redirect into "b.py"'),
            (POWERSHELL, "sed -n 1,5p a.py", "sed, which is a plain read only in a posix shell"),
        ):
            with self.subTest(command=command, shell=shell):
                self.assertEqual(analyze(command, shell).write_part, named)


if __name__ == "__main__":
    unittest.main()
