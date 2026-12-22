"""The folder a shell write would land in had its folder changes succeeded
(`ShellCommand.assumed_folders`, Ticket 162), which the closeout uses to
place a relative write the shell reading left unplaced.

Each case is a command and the folder its `mv a.py b.py` is assumed to run
in, or None when the reading must not guess.
"""

from __future__ import annotations

import unittest

# Imported for its side effect: it puts the shared core on the import path.
import claude_code_adapter_support

from goated_core import shell

CASES = [
    # Followed: a `cd` certain to run, past the separator after it.
    ('cd "/scratch/review" && git merge f; mv a.py b.py', "/scratch/review"),
    ('W="/scratch/review"; cd "$W"; mv a.py b.py', "/scratch/review"),
    ("W=/scratch/review; cd ${W}; mv a.py b.py", "/scratch/review"),
    # Not followed: a `cd` or assignment that may not run, or a value that
    # something else may have set since.
    ("git fetch && cd /scratch/review; mv a.py b.py", None),
    ("git fetch || cd /scratch/review; mv a.py b.py", None),
    ("true && W=/scratch/review; cd \"$W\"; mv a.py b.py", None),
    ("W=/scratch/review; W+=/sub; cd \"$W\"; mv a.py b.py", None),
    ("W=/scratch/review; read W; cd \"$W\"; mv a.py b.py", None),
    ("W=/scratch/review; for f in 1; do W=/other; done; cd \"$W\"; mv a.py b.py", None),
    ("sudo cd /scratch/review; mv a.py b.py", None),
    ("env cd /scratch/review; mv a.py b.py", None),
    ("cd /scratch/review | cat; mv a.py b.py", None),
    ("(cd /scratch/review); mv a.py b.py", None),
    ('cd "$UNSET"; mv a.py b.py', None),
]


class AssumedFolderTests(unittest.TestCase):
    def test_each_unplaced_write_gets_the_folder_its_certain_cd_named(self) -> None:
        for command, folder in CASES:
            with self.subTest(command=command):
                facts = shell.analyze(command, shell.POSIX)
                self.assertEqual(facts.unplaced_targets, ["a.py", "b.py"])
                expected = {"a.py": folder, "b.py": folder} if folder else {}
                self.assertEqual(facts.assumed_folders, expected)

    def test_a_write_the_reading_already_placed_gets_no_assumed_folder(self) -> None:
        facts = shell.analyze("cd /scratch/review && mv a.py b.py", shell.POSIX)
        self.assertEqual(facts.unplaced_targets, [])
        self.assertEqual(facts.assumed_folders, {})


if __name__ == "__main__":
    unittest.main()
