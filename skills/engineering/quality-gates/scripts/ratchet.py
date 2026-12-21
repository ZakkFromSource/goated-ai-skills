"""Check measured values against a project's ratchets, or record a new one.

For the quality-gates skill: a ratchet holds a measured value that has no
agreed target, such as coverage, a warning count, or a bundle size, at where
it stands today, and refuses to let it get worse. The recorded values live in
one place, the `Ratchets` table of the project's standards profile
(`docs/agents/project-standards.md` by default):

    | Measure | Recorded value | Direction | Command | Recorded on |
    | --- | --- | --- | --- | --- |
    | coverage | 81.5% | must not fall | `npm run coverage` | 2026-11-02 |

Columns are found by their heading, so their order may differ. A recorded
value is a number with optional unit text after it (`81.5%`, `212 KB`); the
direction is `must not fall` or `must not grow`. A measure may be written in
backticks.

    ratchet.py check NAME=VALUE...
        Compare each measured value with its recorded one: `held`,
        `improved` (a better value, worth recording), `regressed`,
        `unrecorded`, or `unreadable`. Exit 1 when any is regressed,
        unrecorded, or unreadable.

    ratchet.py record NAME=VALUE --date YYYY-MM-DD [--direction D --command C]
        Plan to record one value: tighten an existing ratchet, or add a new
        one, which needs --direction and --command. Nothing changes without
        --write. A value worse than the recorded one is refused (exit 1):
        loosening a ratchet takes the user's yes and a hand edit stating why.
        Recording the value already held changes nothing, so a rerun is safe.

The script never runs the measuring command and never reads the clock: the
agent passes the value it measured and the date. Output is plain text, UTF-8
with LF line endings; the profile keeps its own line endings. Exit codes: 0
for success, 1 for a finding, 2 for misuse, such as a value that is not a
number.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path
from typing import NamedTuple

DEFAULT_PROFILE = "docs/agents/project-standards.md"
SECTION = "## Ratchets"
COLUMNS = ("measure", "recorded value", "direction", "command", "recorded on")
# Each direction a profile may record, and which way is better.
DIRECTIONS = {"must not fall": "higher", "must not grow": "lower"}
NUMBER = r"-?(?:\d+(?:\.\d*)?|\.\d+)"
NUMBER_RE = re.compile(rf"^{NUMBER}$")
VALUE_CELL_RE = re.compile(rf"^({NUMBER})(.*)$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
UNESCAPED_PIPE_RE = re.compile(r"(?<!\\)\|")


class Misuse(Exception):
    """Arguments the script cannot act on: exit 2."""


class Finding(Exception):
    """Profile state the user must resolve before the script can act: exit 1."""


class Measured(NamedTuple):
    """One `NAME=VALUE` argument: the value as typed, and as a number."""

    name: str
    text: str
    value: float


class Ratchet(NamedTuple):
    """One row of the Ratchets table. `value` or `better` is None when the
    row's recorded value or direction cannot be read."""

    line: int
    cells: list[str]
    recorded: str
    direction: str
    value: float | None
    unit: str
    better: str | None


class Table(NamedTuple):
    """The Ratchets table: column positions, its width, its rows by measure,
    and the line a new row goes before."""

    columns: dict[str, int]
    width: int
    rows: dict[str, Ratchet]
    end: int


def parse_measured(text: str) -> Measured:
    name, sep, value = text.partition("=")
    name, value = name.strip(), value.strip()
    if not sep or not name:
        raise Misuse(f"{text!r} is not NAME=VALUE")
    if not NUMBER_RE.match(value) or not math.isfinite(float(value)):
        raise Misuse(f"{name}'s value {value!r} is not a number")
    return Measured(name, value, float(value))


def split_cells(line: str) -> list[str]:
    """A Markdown table row's cells, stripped; an escaped `\\|` stays in its cell."""

    body = line.strip().removeprefix("|")
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return [cell.strip() for cell in UNESCAPED_PIPE_RE.split(body)]


def join_cells(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def code_cell(text: str) -> str:
    """Return text as a Markdown code span that is safe inside a table cell.

    The fence is one backtick longer than the longest run of backticks in the
    text, padded with a space when the text starts or ends with a backtick, so
    a backtick in the command cannot close the span early. Pipes are escaped
    so they do not split the cell.
    """
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return fence + pad + text.replace("|", "\\|") + pad + fence


def find_table(lines: list[str]) -> Table | None:
    """The Ratchets table under its heading, or None when the profile has no
    such section. Raises Finding when the section has no usable table."""

    start = next((i for i, line in enumerate(lines) if line.rstrip() == SECTION), None)
    if start is None:
        return None
    stop = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    header = next((i for i in range(start + 1, stop) if lines[i].lstrip().startswith("|")), None)
    if header is None:
        raise Finding("its Ratchets section has no table")
    names = [cell.lower() for cell in split_cells(lines[header])]
    missing = [name for name in COLUMNS if name not in names]
    if missing:
        raise Finding(f"its Ratchets table has no {', '.join(repr(m) for m in missing)} column")
    columns = {name: names.index(name) for name in COLUMNS}

    rows: dict[str, Ratchet] = {}
    index = header + 2
    while index < stop and lines[index].lstrip().startswith("|"):
        cells = split_cells(lines[index])
        cells += [""] * (len(names) - len(cells))
        recorded = cells[columns["recorded value"]]
        direction = cells[columns["direction"]].lower()
        match = VALUE_CELL_RE.match(recorded)
        measure = cells[columns["measure"]].strip("`").strip()
        if measure in rows:
            raise Finding(f"its Ratchets table lists {measure} twice; keep one row")
        rows[measure] = Ratchet(index, cells, recorded, direction,
                                float(match.group(1)) if match else None,
                                match.group(2) if match else "", DIRECTIONS.get(direction))
        index += 1
    return Table(columns, len(names), rows, index)


def compare(row: Ratchet, value: float) -> str:
    """`held`, `improved`, or `regressed` for a readable row."""

    if value == row.value:
        return "held"
    gained = value > row.value if row.better == "higher" else value < row.value
    return "improved" if gained else "regressed"


class Profile:
    """A standards profile file, read once, whose lines can be changed and
    written back with the file's own line endings."""

    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise Finding("there is no such file; record the project's checks there first")
        with path.open(encoding="utf-8", newline="") as handle:
            text = handle.read()
        self.path = path
        self.newline = "\r\n" if "\r\n" in text else "\n"
        self.final_newline = text.endswith("\n")
        self.lines = text.splitlines()
        self.table = find_table(self.lines)

    def write(self) -> None:
        text = self.newline.join(self.lines) + (self.newline if self.final_newline else "")
        with self.path.open("w", encoding="utf-8", newline="") as handle:
            handle.write(text)


def check(path: Path, arguments: list[str]) -> tuple[list[str], int]:
    measured = [parse_measured(argument) for argument in arguments]
    profile = Profile(path)
    rows = profile.table.rows if profile.table else {}
    out = [f"Ratchets in {path.as_posix()}:"]
    regressed = unchecked = 0
    for item in measured:
        row = rows.get(item.name)
        if row is None:
            out.append(f"{'unrecorded':<10} {item.name}: {item.text}; record a value before checking it")
            unchecked += 1
        elif row.value is None or row.better is None:
            out.append(f"{'unreadable':<10} {item.name}: recorded {row.recorded!r}, "
                       f"direction {row.direction!r}; fix the row by hand")
            unchecked += 1
        else:
            status = compare(row, item.value)
            line = f"{status:<10} {item.name}: {item.text} (recorded {row.recorded}, {row.direction})"
            if status == "improved":
                line += "; record it to tighten the ratchet"
            regressed += status == "regressed"
            out.append(line)
    if regressed:
        out.append(f"{regressed} of {len(measured)} measures regressed.")
    elif unchecked:
        out.append(f"{unchecked} of {len(measured)} measures could not be checked.")
    else:
        out.append(f"All {len(measured)} measures held or improved.")
    return out, 1 if regressed or unchecked else 0


def record(path: Path, argument: str, date: str, direction: str | None, command: str | None,
           write: bool) -> tuple[list[str], int]:
    item = parse_measured(argument)
    if not DATE_RE.match(date):
        raise Misuse(f"--date {date!r} is not YYYY-MM-DD")
    if direction is not None:
        direction = direction.lower()
        if direction not in DIRECTIONS:
            raise Misuse(f"--direction must be one of {', '.join(repr(d) for d in DIRECTIONS)}")
    profile = Profile(path)
    table = profile.table
    row = table.rows.get(item.name) if table else None
    out = [f"Ratchet {item.name} in {path.as_posix()}:"]

    if row is None:
        if direction is None or not command:
            raise Misuse(f"{item.name} has no recorded value; a new ratchet needs --direction and --command")
        values = {"measure": item.name, "recorded value": item.text, "direction": direction,
                  "command": code_cell(command), "recorded on": date}
        if table is None:
            while profile.lines and not profile.lines[-1].strip():
                profile.lines.pop()
            profile.lines += ["", SECTION, "",
                              join_cells(["Measure", "Recorded value", "Direction", "Command", "Recorded on"]),
                              join_cells(["---"] * len(COLUMNS)),
                              join_cells([values[name] for name in COLUMNS])]
            profile.final_newline = True
            where = ", in a new Ratchets section"
        else:
            cells = [""] * table.width
            for name, position in table.columns.items():
                cells[position] = values[name]
            profile.lines.insert(table.end, join_cells(cells))
            where = ""
        out.append(f"{'add':<10} {item.name}: {item.text} ({direction}), recorded on {date}{where}")
    else:
        if row.value is None or row.better is None:
            raise Finding(f"{item.name}'s row is unreadable (recorded {row.recorded!r}, "
                          f"direction {row.direction!r}); fix it by hand")
        if direction is not None and direction != row.direction:
            raise Misuse(f"{item.name} is recorded as {row.direction}; changing a ratchet's "
                         f"direction is a hand edit")
        status = compare(row, item.value)
        if status == "held":
            out.append(f"{'unchanged':<10} {item.name}: {row.recorded} ({row.direction}) already holds {item.text}")
            out.append("Nothing to write.")
            return out, 0
        if status == "regressed":
            out.append(f"{'refused':<10} {item.name}: {row.recorded} -> {item.text} would loosen "
                       f"the ratchet ({row.direction})")
            out.append("Loosening a ratchet takes the user's yes and a hand edit that states why.")
            return out, 1
        new_value = item.text + row.unit
        cells = list(row.cells)
        cells[table.columns["recorded value"]] = new_value
        cells[table.columns["recorded on"]] = date
        profile.lines[row.line] = join_cells(cells)
        out.append(f"{'tighten':<10} {item.name}: {row.recorded} -> {new_value} ({row.direction}), "
                   f"recorded on {date}")

    if write:
        profile.write()
        out.append(f"Wrote {path.as_posix()}.")
    else:
        out.append("Dry run: no file changed. Rerun with --write to apply.")
    return out, 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(
        description="Check measured values against the Ratchets table of a project's standards "
                    "profile, or record a value there.")
    parser.add_argument("--profile", default=DEFAULT_PROFILE,
                        help=f"the standards profile (default {DEFAULT_PROFILE})")
    commands = parser.add_subparsers(dest="action", required=True)
    check_parser = commands.add_parser("check", help="compare measured values with recorded ones")
    check_parser.add_argument("measured", nargs="+", metavar="NAME=VALUE")
    record_parser = commands.add_parser("record", help="tighten or add one ratchet; a dry run without --write")
    record_parser.add_argument("measured", metavar="NAME=VALUE")
    record_parser.add_argument("--date", required=True, help="the date measured, YYYY-MM-DD")
    record_parser.add_argument("--direction", help="for a new ratchet: 'must not fall' or 'must not grow'")
    record_parser.add_argument("--command", dest="measure_command",
                               help="for a new ratchet: the command that measures it")
    record_parser.add_argument("--write", action="store_true", help="apply the change")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)

    path = Path(args.profile)
    try:
        if args.action == "check":
            out, code = check(path, args.measured)
        else:
            out, code = record(path, args.measured, args.date, args.direction,
                               args.measure_command, args.write)
    except Misuse as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Finding as exc:
        print(f"Ratchets in {path.as_posix()}: {exc}.")
        return 1
    print("\n".join(out))
    return code


if __name__ == "__main__":
    sys.exit(main())
