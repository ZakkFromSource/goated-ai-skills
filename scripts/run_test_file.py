"""Run one test file for `scripts/run_checks.py`, watching for a stuck step.

`python scripts/run_test_file.py <file name> <seconds> <watch file>`, from
the repository root. It finds and runs the file's tests as `python -m
unittest discover -s tests -p <file name> -v` does. The watch file names the
step now running; when one step takes longer than the seconds given, the
stack of every thread is added below that name. This process does not end
itself then: whoever started it ends it, with every process it started.
"""

from __future__ import annotations

import faulthandler
import os
import sys
import unittest
from typing import BinaryIO


class _Watch:
    """Names the running step in the watch file and restarts its clock."""

    def __init__(self, file: BinaryIO, limit_seconds: float) -> None:
        self._file = file
        self._limit_seconds = limit_seconds

    def step(self, name: str) -> None:
        self._file.seek(0)
        self._file.truncate()
        self._file.write(f"{name}\n".encode("utf-8", "replace"))
        # Written by a thread that needs no Python, so also when a test is
        # stuck inside one call that never lets another Python thread run.
        faulthandler.dump_traceback_later(self._limit_seconds, file=self._file)


def main() -> None:
    name, limit_seconds, watch_file = sys.argv[1:]
    # The repository root, as `python -m` puts it there, not this folder.
    sys.path[0] = os.getcwd()

    # Unbuffered, and open until the process has ended: the clock keeps
    # running to the end, as a process can also be stuck on its way out.
    watch = _Watch(open(watch_file, "wb", buffering=0), float(limit_seconds))
    watch.step(f"loading {name}")

    class WatchedResult(unittest.TextTestResult):
        def startTest(self, test: unittest.TestCase) -> None:
            watch.step(test.id())
            super().startTest(test)

        def stopTest(self, test: unittest.TestCase) -> None:
            super().stopTest(test)
            # A class's or module's own set-up and tear-down run between tests.
            watch.step(f"the step after {test.id()}")

    unittest.main(module=None, argv=["unittest", "discover", "-s", "tests", "-p", name, "-v"],
                  testRunner=unittest.TextTestRunner(verbosity=2, resultclass=WatchedResult))


if __name__ == "__main__":
    main()
