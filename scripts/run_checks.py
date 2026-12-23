"""Run every repository check: the validator, the V1/V2 comparison, and all tests.

    uv run python scripts/run_checks.py

Whole test files run side by side, each in its own process and its own
temporary folder; a free worker takes the next file. A test that takes
longer than `TEST_LIMIT_SECONDS` is ended, named, and shown with where it
stood, and its file is not tried again. The temporary folder of a file that
passed is deleted; those of files that failed are kept, and the run says
where.

Exit codes: 0 when everything passed, 1 when anything did not, 2 for misuse.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Sequence
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path
from typing import NamedTuple

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_FILE_RUNNER = Path(__file__).resolve().parent / "run_test_file.py"

# The most processes this command runs side by side. The maintainer set it, to
# leave the machine room for other work; some tests start more of their own.
WORKERS = 4
# Several times the slowest single step on a busy machine.
TEST_LIMIT_SECONDS = 300
OTHER_CHECKS = ("scripts/validate_skills.py", "scripts/compare_v1_v2_context.py")
# The files that take longest, slowest first: one started late would run on
# alone at the end. An outdated order costs time, never a result.
SLOWEST_FIRST = (
    "test_claude_code_adapter_actions",
    "test_enforcement_core",
    "test_enforcement_scenarios",
    "test_adapter_conformance",
    "test_check_turn",
    "test_core_pushes",
    "test_reference_declarations",
    "test_claude_code_adapter_review",
    "test_sync_installed_copies",
    "test_trigger_prompts",
    "test_run_checks",
    "test_onboarding_inventories",
    "test_validate_skills",
    "test_merge_conflict_inventory",
    "test_script_golden",
    "test_skill_scripts",
    "test_validator_compatibility",
)

_RAN = re.compile(r"^Ran (\d+) tests? in ", re.M)
_SKIPPED = re.compile(r"^OK \(.*?skipped=(\d+)", re.M)
_FIRST_FAILURE = "\n" + "=" * 70 + "\n"
# How `faulthandler` opens the stacks it writes when a step's time is up.
_STUCK = re.compile(r"^Timeout \(", re.M)


class _Job(NamedTuple):
    """One process to run: a test file, or another check."""

    name: str
    command: list[str]
    is_test_file: bool


class _Outcome(NamedTuple):
    job: _Job
    seconds: float
    problem: str | None  # What went wrong, in a line; None when it passed.
    output: str  # What to show: every check's output, and a failure's.
    tests: int = 0
    skipped: int = 0


def run(repo: Path, *, checks: Sequence[str] = OTHER_CHECKS, workers: int = WORKERS,
        test_limit_seconds: float = TEST_LIMIT_SECONDS) -> int:
    """Run the Python scripts `checks` and every `tests/test_*.py` of `repo`,
    `workers` at a time, and print the results. Returns the exit code."""

    folder = Path(tempfile.mkdtemp(prefix="goated-checks-"))
    jobs = _jobs(repo, checks, test_limit_seconds, folder)
    if not any(job.is_test_file for job in jobs):
        delete_tree(folder)
        print(f"FAILED: no test file under {repo / 'tests'}")
        return 1

    started = time.monotonic()
    interrupted = threading.Event()
    outcomes = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        waiting = {pool.submit(_run_job, job, repo, folder / f"{number:02}", interrupted)
                   for number, job in enumerate(jobs)}
        try:
            while waiting:
                # A wait without an end would keep Ctrl-C from being seen on Windows.
                done, waiting = wait(waiting, timeout=1, return_when=FIRST_COMPLETED)
                for finished in done:
                    outcomes.append(finished.result())
                    print(_progress(outcomes[-1]), flush=True)
        except BaseException:
            # Ctrl-C, or a fault here: end what runs and start nothing more.
            interrupted.set()
            pool.shutdown(cancel_futures=True)
            with contextlib.suppress(OSError):  # The interruption is the news.
                delete_tree(folder)
            raise
    return _report(outcomes, folder, time.monotonic() - started)


def _jobs(repo: Path, checks: Sequence[str], limit_seconds: float, folder: Path) -> list[_Job]:
    jobs = [_Job(check, [sys.executable, check], False) for check in checks]
    order = {name: place for place, name in enumerate(SLOWEST_FIRST)}
    names = sorted((path.stem for path in (repo / "tests").glob("test_*.py")),
                   key=lambda name: (order.get(name, len(order)), name))
    for name in names:
        jobs.append(_Job(name, [sys.executable, str(TEST_FILE_RUNNER), f"{name}.py",
                                str(limit_seconds), str(_watch_file(folder, name))], True))
    return jobs


def _watch_file(folder: Path, name: str) -> Path:
    """Where the test file `name` says which step it is at."""

    return folder / f"{name}.watch"


def _compiled_code(folder: Path) -> Path:
    """Where every process of the run keeps and finds compiled Python code.

    The tests start thousands of processes, most of which import the
    enforcement core; compiling it costs each some 75 ms. Kept here, it is
    compiled once, also where the shell turns compiled files off to keep
    them out of its projects."""

    return folder / "compiled"


def _run_job(job: _Job, repo: Path, temp: Path, interrupted: threading.Event) -> _Outcome:
    """Run `job` with the new folder `temp` as its temporary folder, deleted
    again if it passes."""

    temp.mkdir()
    log = temp.with_suffix(".log")
    environment = {**os.environ, "TMPDIR": str(temp), "TEMP": str(temp), "TMP": str(temp),
                   "PYTHONPYCACHEPREFIX": str(_compiled_code(temp.parent))}
    environment.pop("PYTHONDONTWRITEBYTECODE", None)
    started = time.monotonic()
    stuck = None
    with log.open("wb") as output:
        process = subprocess.Popen(
            job.command, cwd=repo, env=environment, stdin=subprocess.DEVNULL,
            stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
        while process.poll() is None:
            try:
                process.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                stuck = _stuck_step(job, temp.parent)
                if stuck or interrupted.is_set():
                    _end_process_tree(process)
    seconds = time.monotonic() - started

    # As the process wrote it: in this machine's own encoding.
    text = log.read_text(errors="replace")
    outcome = _judge(job, seconds, process.returncode, text, stuck)
    if outcome.problem is None:
        # Another program, such as a virus scanner, can hold a file for a
        # moment; `_report` deletes what is left, and says so if it cannot.
        with contextlib.suppress(OSError):
            delete_tree(temp)
            log.unlink()
    return outcome


def _stuck_step(job: _Job, folder: Path) -> tuple[str, str] | None:
    """The step whose time ran out and the stacks saying where it stood."""

    if not job.is_test_file:
        return None
    try:
        text = _watch_file(folder, job.name).read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None  # Not started yet.
    found = _STUCK.search(text)
    if found is None:
        return None
    time.sleep(0.5)  # The stacks may still be being written.
    text = _watch_file(folder, job.name).read_text(encoding="utf-8", errors="replace")
    return text[:found.start()].strip(), text[found.start():]


def _end_process_tree(process: subprocess.Popen) -> None:
    """End `process` and every process it started, and wait for it."""

    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)],
                       capture_output=True, check=False)
    else:
        os.killpg(process.pid, signal.SIGKILL)  # Its own group: a new session.
    process.wait()


def _judge(job: _Job, seconds: float, exit_code: int, text: str,
           stuck: tuple[str, str] | None) -> _Outcome:
    if not job.is_test_file:
        problem = f"exit code {exit_code}" if exit_code else None
        return _Outcome(job, seconds, problem, text)
    if stuck:
        step, stacks = stuck
        limit = job.command[-2]
        return _Outcome(job, seconds, f"{step} ran longer than {float(limit):g} s and was ended",
                        stacks)
    # The runner's own last lines, so a file that ended early does not pass.
    ran = _RAN.findall(text)
    tests = int(ran[-1]) if ran else 0
    if exit_code or not tests:
        problem = (f"exit code {exit_code}" if exit_code else
                   "ran no test" if ran else "ended before its tests were done")
        # From the first failure on, or all of it when the file did not get that far.
        shown = text[max(text.find(_FIRST_FAILURE), 0):].lstrip("\n")
        return _Outcome(job, seconds, problem, shown, tests)
    skipped = _SKIPPED.findall(text)
    return _Outcome(job, seconds, None, "", tests, int(skipped[-1]) if skipped else 0)


def _progress(outcome: _Outcome) -> str:
    state = "ok  " if outcome.problem is None else "FAIL"
    tests = f"{outcome.tests} tests, " if outcome.tests else ""
    return f"{state} {outcome.job.name} ({tests}{outcome.seconds:.0f} s)"


def _report(outcomes: list[_Outcome], folder: Path, seconds: float) -> int:
    """Print each other check's whole output, each failure, and the totals."""

    failed = [outcome for outcome in outcomes if outcome.problem is not None]
    for outcome in outcomes:
        if not outcome.job.is_test_file or outcome.problem is not None:
            verdict = "passed" if outcome.problem is None else outcome.problem
            print(f"\n--- {outcome.job.name}: {verdict}\n")
            print(outcome.output, end="" if outcome.output.endswith("\n") else "\n")

    files = [outcome for outcome in outcomes if outcome.job.is_test_file]
    tests = sum(outcome.tests for outcome in files)
    skipped = sum(outcome.skipped for outcome in files)
    print()
    if failed:
        shutil.rmtree(_compiled_code(folder), ignore_errors=True)  # Shows nothing about a failure.
        print(f"FAILED in {seconds:.0f} s: {', '.join(outcome.job.name for outcome in failed)}")
        print(f"The failed files' logs and temporary files are kept in {folder}")
        return 1
    try:
        delete_tree(folder)
    except OSError as error:
        print(f"Could not delete the temporary folder {folder}: {error}")
    print(f"{tests} tests in {len(files)} files passed, {skipped} skipped, "
          f"with {len(outcomes) - len(files)} other checks, in {seconds:.0f} s")
    return 0


def delete_tree(folder: Path) -> None:
    """Delete `folder`, also the files in it that are read-only, as Git makes
    its objects, which stops a delete on Windows."""

    def make_writable(function, path, _excinfo) -> None:
        os.chmod(path, stat.S_IWRITE)
        function(path)

    shutil.rmtree(folder, onerror=make_writable)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the validator, the V1/V2 comparison, and every test file.")
    parser.add_argument("--workers", type=int, choices=range(1, WORKERS + 1), default=WORKERS,
                        help=f"How many to run side by side; default and most: {WORKERS}.")
    args = parser.parse_args(argv)
    # Piped output on Windows uses a narrow code page; a character it lacks
    # should print as an escape, not stop the report.
    sys.stdout.reconfigure(errors="backslashreplace")
    return run(REPO_ROOT, workers=args.workers)


if __name__ == "__main__":
    raise SystemExit(main())
