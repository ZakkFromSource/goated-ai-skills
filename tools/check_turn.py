"""Run heavy checks one at a time on a computer that several sessions share.

    python tools/check_turn.py -- <command>    run the command when it is your turn
    python tools/check_turn.py                 show who holds the turn and who waits

How it works, in short:

- The lock decides. A run takes an operating system lock on the file
  `turn.lock` and keeps it until its command has ended. The system frees the
  lock when the program holding it ends, also after a crash, so nothing is
  ever left to clean up.
- The queue only orders. `queue.json` lists the callers in order of arrival.
  Each one that waits notes there every second that it is still present. If the
  list is wrong, a run may start out of order, but never beside another.
- One call waits a few minutes and then gives up, because the tools that agents
  use end a command that takes too long. The caller's place is kept for a while,
  and running the same command again returns to it.

Exit codes: the command's own; 75 when it was not your turn and the command was
not run; 2 for misuse. A command can return 75 or 2 itself, so the printed
message says which case it is.

This file needs only Python 3.11 or later and works when copied elsewhere.
`tools/README.md` in the GOATED AI Skills repository describes it for users.
"""

from __future__ import annotations

import contextlib
import ctypes
import dataclasses
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import uuid
from collections import deque
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import NamedTuple

ON_WINDOWS = os.name == "nt"

# The two systems lock a file through different modules, and each has only its own.
if ON_WINDOWS:
    import msvcrt
else:
    import fcntl


class Limits(NamedTuple):
    """The helper's limits. A user cannot set them; tests pass in shorter ones."""

    # How long one call waits before it says "not your turn". Agent tools often
    # stop a command after 10 minutes, which must hold this wait and the run.
    wait_seconds: float = 4 * 60
    # How long a caller that left keeps its place in the line.
    keep_place_seconds: float = 3 * 60
    # After waiting this long in all, the message also says to tell the user.
    tell_user_seconds: float = 20 * 60
    # A command starts only while the processor is less busy than this, in percent...
    start_below_load: float = 60
    # ...on average over this many seconds.
    load_seconds: float = 5
    # How often a waiting caller looks whether it can start.
    poll_seconds: float = 1
    # A waiting caller that has not looked for this long counts as gone. It must
    # be a few times `poll_seconds`, since a busy computer can delay a look.
    present_seconds: float = 5


# --- Exit codes of the helper itself -----------------------------------------

NOT_YOUR_TURN = 75  # What Unix programs return for "failed for now, try again".
MISUSE = 2

# --- Environment variables ---------------------------------------------------

# The one setting: another folder for the queue.
FOLDER_SETTING = "GOATED_CHECK_TURN_FOLDER"
DEFAULT_FOLDER = "~/.goated/check-turn"

# Set by the helper for the command it runs: the `Caller.id` that holds the turn.
# A command that calls the helper again is recognized by it.
HOLDER_VARIABLE = "GOATED_CHECK_TURN_HOLDER"

USAGE = """\
usage: python check_turn.py -- <command>    run the command when it is your turn
       python check_turn.py                 show who holds the turn and who waits"""


class Misuse(Exception):
    """The helper was asked for something it cannot do; the text says what."""


def main(arguments: list[str], *, limits: Limits = Limits(),
         processor_load: Callable[[], float | None] | None = None) -> int:
    """Do what the command line asks and return the exit code for `sys.exit`.

    Tests pass in `limits` and a stand-in for `processor_load`, which gives how
    busy the processor is in percent, or None while that is not known yet.
    """

    try:
        folder = queue_folder()
        if not arguments:
            show_status(folder, limits)
            return 0
        if arguments in (["-h"], ["--help"]):
            print(USAGE)
            return 0
        if arguments[0] != "--" or not arguments[1:]:
            raise Misuse(f"put the command after two dashes.\n{USAGE}")
        command = arguments[1:]
        # Looked up before the wait, so a mistyped name is reported at once.
        startable = find_program(command)
        exit_code = run_in_turn(startable, Caller.for_command(command), folder, limits,
                                processor_load or measure_processor_load(limits.load_seconds))
    except Misuse as problem:
        say(f"nothing was run: {problem}")
        return MISUSE

    if exit_code >= 2**31:
        # Only Windows has codes this large, for programs that crashed. Python 3.11
        # turns them all into 4294967295 when it exits. The same code written as a
        # negative number arrives unchanged in every version.
        return exit_code - 2**32
    return exit_code


def queue_folder() -> Path:
    """The folder that holds the lock and the queue, which may not exist yet."""

    folder = Path(os.environ.get(FOLDER_SETTING) or DEFAULT_FOLDER).expanduser()
    if not folder.is_absolute():
        # It would be another folder, and so another queue, in every project.
        raise Misuse(f"{FOLDER_SETTING} must be a full path, not {str(folder)!r}.")
    return folder


def say(text: str) -> None:
    """Print a message of the helper, marked as its own.

    It goes to the error stream, which keeps the command's normal output clean,
    and is written at once, so it appears in order with that output.
    """

    print(f"check_turn: {text}", file=sys.stderr, flush=True)


# --- The lock ----------------------------------------------------------------


class FileLock:
    """A lock between processes, on a file. Only one process can hold it.

    The operating system frees it when its holder ends, however that happens.
    Programs the holder starts do not get a share in it, because Python does not
    pass open files on to them.
    """

    def __init__(self, path: Path) -> None:
        self._path = path
        # The number of the open, locked file; None while this object does not
        # hold the lock.
        self._file: int | None = None

    @property
    def is_mine(self) -> bool:
        """Whether this object holds the lock."""

        return self._file is not None

    def try_take(self) -> bool:
        """Take the lock if it is free; whether that worked. Never waits."""

        # 0o600: on Linux and macOS, only this user may open the file.
        file = os.open(self._path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            if ON_WINDOWS:
                # Locks 1 byte. LK_NBLCK means: fail at once if it is locked.
                msvcrt.locking(file, msvcrt.LK_NBLCK, 1)
            else:
                # LOCK_EX: one holder only. LOCK_NB: fail at once if it is locked.
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (PermissionError, BlockingIOError):
            # How Windows and the other systems say that another holds it.
            os.close(file)
            return False
        except BaseException:
            os.close(file)
            raise
        self._file = file
        return True

    def release(self) -> None:
        """Free the lock. Does nothing if this object does not hold it."""

        if self._file is None:
            return
        if ON_WINDOWS:
            # Closing would free it too, but Windows does not promise how soon.
            msvcrt.locking(self._file, msvcrt.LK_UNLCK, 1)
        os.close(self._file)
        self._file = None

    def is_held(self) -> bool:
        """Whether any process holds the lock now. Creates no file."""

        if self.is_mine:
            return True
        if not self._path.exists():
            return False
        # The system has no question "is it locked?", so take it and give it back.
        if self.try_take():
            self.release()
            return False
        return True


# --- The queue ---------------------------------------------------------------

# The states a place can have.
WAITING = "waiting"  # Its caller waits now, or was killed a moment ago.
LEFT = "left"  # Its caller gave up for now; the place is kept for a while.
RUNNING = "running"  # Its caller took the turn. True only while the lock is held.


@dataclasses.dataclass
class Place:
    """One caller's place in the line, as stored in the queue file."""

    caller: str  # `Caller.id` of the call this place belongs to.
    key: str  # `Caller.key`, by which a returning caller finds its place.
    project: str  # The name of the caller's folder, to show to people.
    state: str  # WAITING, LEFT or RUNNING.
    # Times are seconds since 1970, which every process on the computer shares.
    arrived: float  # When the caller first asked. A return does not change it.
    # When the caller was last heard from: its last look at the queue, the moment
    # it left, or the start of its turn.
    last_heard: float

    def silent_seconds(self) -> float:
        """How long ago the caller was last heard from."""

        # `abs`: if the clock was set back, a time in the future must not make a
        # place last for ever.
        return abs(time.time() - self.last_heard)

    def is_present(self, limits: Limits) -> bool:
        """Whether the caller waits right now, as far as the queue can tell."""

        return self.state == WAITING and self.silent_seconds() <= limits.present_seconds


class Caller(NamedTuple):
    """This run of the helper."""

    id: str  # Random, so no two runs share it.
    # The same for every run with this folder and this command. It is a hash: a
    # short code made from them, from which they cannot be read back. The command
    # itself is never stored, since it could contain a password.
    key: str
    project: str
    started: float  # When this run began, in seconds since 1970.

    @classmethod
    def for_command(cls, command: list[str]) -> Caller:
        """The caller that wants to run `command` in the current folder."""

        folder = os.getcwd()
        # JSON keeps `a b` as one argument apart from `a` and `b` as two, and
        # writes every letter in plain ASCII.
        text = json.dumps([folder, *command])
        key = hashlib.sha256(text.encode("ascii")).hexdigest()[:16]
        # A folder's name may hold control characters, which could confuse a
        # terminal when the name is printed.
        name = "".join(letter if letter.isprintable() else "?"
                       for letter in os.path.basename(folder) or folder)
        return cls(uuid.uuid4().hex, key, name, time.time())


class QueueUnreadable(Exception):
    """The queue file cannot be read or written; the text says why."""


class Queue:
    """The line of callers, first come first, kept in one small file.

    Every change happens under a lock of the queue's own, held for a moment, so
    two callers never change the line at the same time.
    """

    # How long to keep trying when the file cannot be used right now, for example
    # because a virus scanner has it open.
    PATIENCE_SECONDS = 5

    def __init__(self, folder: Path) -> None:
        self.path = folder / "queue.json"
        self._lock = FileLock(folder / "queue.lock")

    def look(self) -> list[Place]:
        """The places in the line. Changes nothing."""

        if not self.path.exists():
            return []
        with self._locked():
            return self._read()

    @contextlib.contextmanager
    def change(self) -> Iterator[list[Place]]:
        """Give the places as a list to change, and store it afterwards.

        No other process sees or changes the line inside the `with` block.
        """

        with self._locked():
            places = self._read()
            yield places
            self._write(places)

    @contextlib.contextmanager
    def _locked(self) -> Iterator[None]:
        """Hold the queue's own lock, waiting for it if needed."""

        if not self._keep_trying(self._lock.try_take):
            raise QueueUnreadable("another program does not let go of it")
        try:
            yield
        finally:
            self._lock.release()

    def _keep_trying(self, action: Callable[[], bool]) -> bool:
        """Repeat `action` until it returns true; whether it did in time."""

        end = time.monotonic() + self.PATIENCE_SECONDS
        while True:
            try:
                if action():
                    return True
                problem = None
            except PermissionError as error:
                problem = error  # On Windows, also "in use by another program".
            except OSError as error:
                raise QueueUnreadable(str(error)) from error
            if time.monotonic() > end:
                if problem:
                    raise QueueUnreadable(str(problem)) from problem
                return False
            time.sleep(0.02)

    def _read(self) -> list[Place]:
        """The places in the file; none if there is no file yet."""

        text = ""

        def read() -> bool:
            nonlocal text
            with contextlib.suppress(FileNotFoundError):
                text = self.path.read_text(encoding="utf-8")
            return True

        self._keep_trying(read)
        if not text:
            return []
        try:
            return [
                Place(caller=str(item["caller"]), key=str(item["key"]),
                      project=str(item["project"]), state=str(item["state"]),
                      arrived=float(item["arrived"]), last_heard=float(item["last_heard"]))
                for item in json.loads(text)]
        except (ValueError, TypeError, KeyError) as error:
            raise QueueUnreadable(f"its content makes no sense: {error!r}") from error

    def _write(self, places: list[Place]) -> None:
        """Store `places` in one step, so a crash never leaves half a file."""

        new = self.path.with_name("queue.new")

        def write() -> bool:
            text = json.dumps([dataclasses.asdict(place) for place in places], indent=1)
            new.write_text(text, encoding="utf-8")
            os.replace(new, self.path)
            return True

        self._keep_trying(write)


def claim_place(places: list[Place], caller: Caller, limits: Limits) -> Place:
    """The caller's place in the line, which it joins if it is not in it.

    Also notes that the caller is present, and removes places nobody came back to.
    """

    places[:] = [place for place in places
                 if place.state == RUNNING or place.silent_seconds() <= limits.keep_place_seconds]
    mine = next((place for place in places if place.caller == caller.id), None)

    # Look for an earlier place to return to: one for the same folder and command
    # that nobody has used since before this call began. The time matters. Without
    # it, a caller could take the place of a twin that waited beside it and has only
    # just left, and the twin would find its place gone when it returns.
    for place in places:
        if place is mine:
            break
        if (place.key == caller.key and place.state != RUNNING
                and not place.is_present(limits) and place.last_heard < caller.started):
            if mine is not None:
                places.remove(mine)
            mine = place
            mine.caller = caller.id
            break

    if mine is None:
        now = time.time()
        mine = Place(caller.id, caller.key, caller.project, WAITING, now, now)
        places.append(mine)
    mine.state = WAITING
    mine.last_heard = time.time()
    return mine


# --- Waiting for the turn and using it ---------------------------------------


def run_in_turn(startable: Startable, caller: Caller, folder: Path, limits: Limits,
                processor_load: Callable[[], float | None]) -> int:
    """Wait for the turn, run the command, pass the turn on; the exit code."""

    turn = FileLock(folder / "turn.lock")
    queue = Queue(folder)
    try:
        # 0o700: on Linux and macOS, only this user may look into the folder.
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Try the lock once, to learn now if this folder cannot hold one.
        if turn.try_take():
            turn.release()
    except OSError as error:
        # Without the lock two commands could run together, so do not go on.
        raise Misuse(f"the folder for the turn cannot be used: {error}\n"
                     f"Set {FOLDER_SETTING} to a folder you can write to.") from error

    stop = StopRequest()
    with stop.listen():
        if is_inside_a_turn(turn, queue):
            # The turn belongs to the command that called us. Waiting for it to
            # end would be waiting for ourselves.
            return run_command(startable, stop, holder=None)
        if not wait_for_turn(turn, queue, caller, limits, processor_load, stop):
            return stop.exit_code if stop.requested else NOT_YOUR_TURN
        try:
            say("it is your turn; the command starts.")
            exit_code = run_command(startable, stop, holder=caller.id)
        finally:
            pass_turn_on(turn, queue, caller)

    if stop.requested:
        say("cancelled; the command and everything it started were ended.")
    elif exit_code:
        say(f"the command ended with exit code {exit_code}.")
    return exit_code


def is_inside_a_turn(turn: FileLock, queue: Queue) -> bool:
    """Whether this run was started by the command that holds the turn now."""

    holder = os.environ.get(HOLDER_VARIABLE)
    if not holder or not turn.is_held():
        return False
    # The variable alone proves nothing: a program left running in the background
    # still has it when the turn is long over. So compare it with the queue.
    try:
        running = [place.caller for place in queue.look() if place.state == RUNNING]
    except QueueUnreadable:
        running = []
    # If the queue names no holder, believe the variable. Doubting it could make
    # a command wait for itself.
    return holder in running or not running


def wait_for_turn(turn: FileLock, queue: Queue, caller: Caller, limits: Limits,
                  processor_load: Callable[[], float | None], stop: StopRequest) -> bool:
    """Wait until this caller holds the turn; whether it does.

    If the wait takes too long or is cancelled, the caller leaves, keeps its
    place for a while, and is told how things stand.
    """

    give_up_at = time.monotonic() + limits.wait_seconds
    has_joined = False  # Whether this call has stood in the line before.
    has_warned = False  # Whether the warning about the queue was printed.
    while True:
        load = processor_load()
        gives_up = stop.requested or time.monotonic() >= give_up_at
        may_start = load is not None and load < limits.start_below_load and not stop.requested
        message = ""
        try:
            with queue.change() as places:
                if has_joined and not any(place.caller == caller.id for place in places):
                    say("this call lost its place: it was silent for too long, or another call "
                        "with the same folder and command took over. It joins the line again.")
                mine = claim_place(places, caller, limits)
                has_joined = True

                ahead = places[:places.index(mine)]
                is_first = not any(place.is_present(limits) for place in ahead)
                if is_first and may_start and turn.try_take():
                    # Whoever is still noted as running was killed: the lock was free.
                    places[:] = [place for place in places if place.state != RUNNING]
                    mine.state = RUNNING
                    return True

                if gives_up:
                    mine.state = LEFT
                    message = not_your_turn_message(turn, places, mine, load, limits)
        except QueueUnreadable as problem:
            if not has_warned:
                say(f"warning: {queue.path} cannot be read or written: {problem}\n"
                    "  Callers may run out of order, but still one at a time and only while "
                    "the processor is quiet. If this stays, delete that file.")
                has_warned = True
            # The lock may already be ours, if only storing the queue failed.
            if turn.is_mine or (may_start and turn.try_take()):
                return True
            message = not_your_turn_message(turn, [], None, load, limits)

        if gives_up:
            say(message)
            return False
        time.sleep(limits.poll_seconds)


def run_command(startable: Startable, stop: StopRequest, *, holder: str | None) -> int:
    """Run the command to its end, or end it when asked to stop; the exit code.

    `holder` is the `Caller.id` that holds the turn for this command, or None in
    a nested call, whose command belongs to the turn that is already held.
    """

    process = start(startable, holder)
    while process.poll() is None:
        if stop.requested:
            end_process_tree(process)
            return stop.exit_code
        with contextlib.suppress(subprocess.TimeoutExpired):
            # In short waits, because on Windows a wait without an end does not
            # let Ctrl-C through.
            process.wait(timeout=0.5)

    if process.returncode < 0:
        # Python's way to say that a signal ended the command, such as -9. Shells
        # report that as 128 plus the signal's number, here 137.
        return 128 - process.returncode
    return process.returncode


def pass_turn_on(turn: FileLock, queue: Queue, caller: Caller) -> None:
    """Take the caller out of the line and free the turn for the next one."""

    try:
        with queue.change() as places:
            places[:] = [place for place in places if place.caller != caller.id]
            # Freed inside the block, so nobody sees a held turn without a holder.
            turn.release()
    except QueueUnreadable:
        pass  # The next caller that takes the turn removes this one's place.
    finally:
        turn.release()  # Whatever happened to the queue, the turn must go on.


class StopRequest:
    """Whether someone asked this run to stop, for example with Ctrl-C.

    The signal only leaves a mark here. The loops that wait look at it at least
    every second or so. That way nothing is broken off halfway, such as the ending
    of the command's processes when Ctrl-C is pressed twice.
    """

    # Ctrl-C, a polite request to end, a closed terminal, and Windows' Ctrl-Break.
    # Each system has only some of them.
    SIGNALS = ("SIGINT", "SIGTERM", "SIGHUP", "SIGBREAK")

    def __init__(self) -> None:
        self._signal_number: int | None = None  # None until a request comes.

    @property
    def requested(self) -> bool:
        """Whether a request has come."""

        return self._signal_number is not None

    @property
    def exit_code(self) -> int:
        """The exit code shells use for a program that such a signal ended."""

        return 128 + (self._signal_number or 0)

    @contextlib.contextmanager
    def listen(self) -> Iterator[None]:
        """Note requests during the `with` block instead of ending at once."""

        def note(signal_number: int, _frame: object) -> None:
            self._signal_number = signal_number

        replaced = {}
        for name in self.SIGNALS:
            number = getattr(signal, name, None)
            # A signal that is ignored stays ignored, as under `nohup`.
            if number is not None and signal.getsignal(number) != signal.SIG_IGN:
                replaced[number] = signal.signal(number, note)
        try:
            yield
        finally:
            for number, handler in replaced.items():
                signal.signal(number, handler)


# --- What people read --------------------------------------------------------


def not_your_turn_message(turn: FileLock, places: list[Place], mine: Place | None,
                          load: float | None, limits: Limits) -> str:
    """How things stand for a caller whose wait is over, and what to do next.

    `mine` is the caller's place in `places`, or None if the queue is unreadable.
    """

    lines = ["not your turn yet. The command was not run.",
             f"  {describe_turn(turn, places)}"]
    if mine is None:
        lines.append("  Your place: unknown, because the queue cannot be read.")
    else:
        line = [place for place in places if place.state != RUNNING]
        lines.append(f"  Your place: {line.index(mine) + 1} of {len(line)}, "
                     f"{since(mine.arrived)}.")
    if load is not None and load >= limits.start_below_load:
        lines.append(f"  The processor is {load:.0f}% busy; a command starts only "
                     f"below {limits.start_below_load:.0f}%.")
    lines.append("  Next: Run the same command again now, in the same folder. Your place is "
                 f"kept for {duration(limits.keep_place_seconds)}.")
    if mine is not None and time.time() - mine.arrived >= limits.tell_user_seconds:
        lines.append("  This has taken long. Tell the user who holds the turn and since when, "
                     "and ask whether to go on waiting.")
    return "\n".join(lines)


def show_status(folder: Path, limits: Limits) -> None:
    """Print who holds the turn and who waits. Changes nothing."""

    queue = Queue(folder)
    try:
        places = queue.look()
    except QueueUnreadable as problem:
        print(f"{queue.path} cannot be read: {problem}")
        places = []
    line = [place for place in places if place.state != RUNNING
            and place.silent_seconds() <= limits.keep_place_seconds]
    print(describe_turn(FileLock(folder / "turn.lock"), places))
    print(f"Waiting: {len(line)}")
    for number, place in enumerate(line, 1):
        away = "" if place.is_present(limits) else ", away; its place is kept for now"
        print(f"  {number}. {place.project}, {since(place.arrived)}{away}")


def describe_turn(turn: FileLock, places: list[Place]) -> str:
    """One sentence on who holds the turn, and since when."""

    if not turn.is_held():
        return "The turn is free."
    for place in places:
        if place.state == RUNNING:
            return f"The turn is held by {place.project} {since(place.last_heard)}."
    return "The turn is held, but the queue does not say by whom."


def since(moment: float) -> str:
    """A time of day and how long ago it was, such as "since 14:05 (12 min)"."""

    clock = time.strftime("%H:%M", time.localtime(moment))
    return f"since {clock} ({duration(time.time() - moment)})"


def duration(seconds: float) -> str:
    """A length of time in whole seconds or minutes, such as "4 min"."""

    return f"{seconds:.0f} s" if seconds < 60 else f"{seconds / 60:.0f} min"


# --- How busy the processor is -----------------------------------------------


class ProcessorTimes(NamedTuple):
    """Time all processors have spent since the computer started, in any unit."""

    busy: float
    total: float


class ProcessorLoad:
    """How busy the processor was over the last few seconds, in percent.

    Call it again and again. It gives None until it has seen enough time pass.
    """

    def __init__(self, seconds: float, *, read_times: Callable[[], ProcessorTimes],
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._seconds = seconds
        self._read_times = read_times
        self._clock = clock
        # The readings so far, oldest first, each with the moment it was taken.
        self._readings: deque[tuple[float, ProcessorTimes]] = deque()

    def __call__(self) -> float | None:
        now, latest = self._clock(), self._read_times()
        self._readings.append((now, latest))
        # Keep one reading that is old enough, and everything after it.
        while len(self._readings) > 1 and now - self._readings[1][0] >= self._seconds:
            self._readings.popleft()

        taken, oldest = self._readings[0]
        passed = latest.total - oldest.total
        if now - taken < self._seconds or passed <= 0:
            return None
        return 100 * (latest.busy - oldest.busy) / passed


def measure_processor_load(seconds: float) -> Callable[[], float | None]:
    """The way to measure this computer's load, averaged over `seconds`."""

    if ON_WINDOWS:
        return ProcessorLoad(seconds, read_times=_windows_times)
    if os.path.exists("/proc/stat"):
        return ProcessorLoad(seconds, read_times=_linux_times)
    return _average_queue_load


def _windows_times() -> ProcessorTimes:
    """Windows' own count of processor time.

    The load worked out from it is lower than what Task Manager shows, which also
    counts how far the processor runs above its normal speed.
    """

    idle, kernel, user = ctypes.c_uint64(), ctypes.c_uint64(), ctypes.c_uint64()
    # `byref` lets the system write its answers into the three numbers.
    if not ctypes.windll.kernel32.GetSystemTimes(
            ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        raise ctypes.WinError()
    # Windows counts idle time as part of kernel time.
    total = kernel.value + user.value
    return ProcessorTimes(total - idle.value, total)


def _linux_times() -> ProcessorTimes:
    """Linux' own count of processor time, from the first line of /proc/stat."""

    with open("/proc/stat", encoding="ascii") as file:
        # The word "cpu", then: user, nice, system, idle, waiting for the drive,
        # two kinds of interrupts, and time taken by other virtual machines. What
        # follows is already part of the first two.
        times = [int(number) for number in file.readline().split()[1:9]]
    idle = times[3] + times[4]
    return ProcessorTimes(sum(times) - idle, sum(times))


def _average_queue_load() -> float:
    """The load for macOS, which has no such count in Python's reach.

    It is how many programs wanted a processor over the last minute, for each
    processor there is. After a heavy run it takes about a minute to come down.
    """

    wanting, _, _ = os.getloadavg()  # Over 1, 5 and 15 minutes.
    return min(100.0, 100 * wanting / (os.cpu_count() or 1))


# --- Starting and ending the command -----------------------------------------


class Startable(NamedTuple):
    """A command in the form the operating system can start."""

    program: str  # The full path of the program file.
    arguments: list[str] | str  # For a .cmd file, one ready-made line of text.


def find_program(command: list[str]) -> Startable:
    """Find the program `command` names. Raises `Misuse` if it cannot be run."""

    # On Windows this also finds names without their ending, such as `npm` for
    # `npm.cmd`, which starting a program by itself does not.
    program = shutil.which(command[0])
    if program is None:
        raise Misuse(f"there is no program called {command[0]!r}.")
    if ON_WINDOWS and program.lower().endswith((".cmd", ".bat")):
        return _for_cmd_file(program, command[1:])
    return Startable(program, command)


def _for_cmd_file(program: str, arguments: list[str]) -> Startable:
    """The command that makes Windows run a .cmd file with these arguments.

    Only Windows' own `cmd.exe` can run such a file, and it gives characters like
    `&` a meaning of their own. Quotes take that meaning away. Three things keep
    it even inside quotes, so an argument that holds one is refused rather than
    passed on changed.
    """

    line = [f'"{os.path.abspath(program)}"']
    for argument in arguments:
        if re.search(r'["%\r\n]', argument):
            raise Misuse(
                f"{os.path.basename(program)} is a .cmd file, and Windows would change an "
                'argument that has a ", a % or a line break in it. Call the program that '
                "the .cmd file starts instead.")
        # Programs read a backslash before a quote as part of the text, so the
        # ones at the end are doubled to leave the closing quote a quote.
        last_backslashes = "\\" * (len(argument) - len(argument.rstrip("\\")))
        line.append(f'"{argument}{last_backslashes}"')

    # /d skips commands a user has set to run first, /v:off leaves `!` alone, and
    # /s /c runs exactly what stands between the first and the last quote.
    cmd = os.environ.get("ComSpec", "cmd.exe")
    return Startable(cmd, f'cmd.exe /d /e:on /v:off /s /c "{" ".join(line)}"')


def start(startable: Startable, holder: str | None) -> subprocess.Popen:
    """Start the command. Its output goes straight to where the helper's goes.

    See `run_command` for `holder`.
    """

    options = {}
    if holder is not None:
        options["env"] = {**os.environ, HOLDER_VARIABLE: holder}
        # Put the command in a process group of its own. Ctrl-C then reaches only
        # the helper, which can end the whole tree while it is still in one piece.
        # A nested command stays in the group of the turn it belongs to.
        if ON_WINDOWS:
            options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            options["start_new_session"] = True
    try:
        return subprocess.Popen(startable.arguments, executable=startable.program, **options)
    except OSError as error:
        raise Misuse(f"{startable.program} could not be started: {error}") from error


def end_process_tree(process: subprocess.Popen) -> None:
    """End `process` and every process it started, and wait for it."""

    if ON_WINDOWS:
        # By full path, so a file of that name in the project is never run.
        taskkill = os.path.join(os.environ["SystemRoot"], "System32", "taskkill.exe")
        # /F: without asking; /T: also the processes it started.
        subprocess.run([taskkill, "/F", "/T", "/PID", str(process.pid)],
                       capture_output=True, check=False)
    else:
        # Two ways, since each misses some. The group holds processes whose parent
        # has already ended. The family tree holds those that made a group of their
        # own, as test runners do for the programs they start. It is read first,
        # because a process that ends drops out of it.
        family = _descendants(process.pid)
        with contextlib.suppress(ProcessLookupError):
            if os.getpgid(process.pid) == process.pid:
                os.killpg(process.pid, signal.SIGKILL)
        for process_id in family:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.kill(process_id, signal.SIGKILL)
    process.kill()  # In case none of that worked. Does nothing if it has ended.
    process.wait()


def _descendants(process_id: int) -> list[int]:
    """The processes that `process_id` started, and those they started, and so on.

    For Linux and macOS. Empty if the system cannot list its processes.
    """

    try:
        # Every process (-A) as two numbers without a heading: its own, its parent's.
        listing = subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True,
                                 text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    children: dict[int, list[int]] = {}
    for line in listing.splitlines():
        child, parent = line.split()
        children.setdefault(int(parent), []).append(int(child))

    # The list grows while it is walked, until no process adds a child any more.
    found = list(children.get(process_id, []))
    for descendant in found:
        found.extend(children.get(descendant, []))
    return found


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
