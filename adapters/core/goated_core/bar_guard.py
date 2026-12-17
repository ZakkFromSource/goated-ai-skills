"""Which lowerings of the bar one file write adds: a suppression comment, in
any code file, or a skip marker, in a test file.

A bar is lowered five ways (agent-skills spec R4): a threshold lowered or a
check moved out of a stage, a test made easier, a checker silenced,
unfinished work, and an exception nobody agreed to. Only the second and
third show plainly in one write, as a skip marker or a suppression comment,
so the `bar-guard` gate holds on those two (R7); the other three stay with
`standards-and-spec-review`, which reads the whole diff.

The rules lean toward finding nothing, so the hold is rare and real. A
marker counts only where its tool reads it: a suppression at the start of a
comment, a skip in code, and neither inside a string. And it counts only
when the write's text holds more of that marker than the text it replaces
(`design_reads.replaced_texts`), so moving or rewording a line that already
carried one adds nothing. The tables are the contract's ("Bar Guard").
"""

from __future__ import annotations

import os
import re
from collections import Counter
from typing import NamedTuple

from . import design_reads
from .events import Call

SUPPRESSION = "suppression"
SKIP = "skip"

# Where a suppression marker starts: the start of a comment's text, or a
# further comment marker inside it (`# note  # noqa`), then any of the marks
# a block comment's lines open with.
_COMMENT_START = r"(?:^|#|//|--)[\s*!]*"
# A suppression comment switches off a check for the lines it covers: a
# linter's, a type checker's, a coverage tool's, or a security scanner's.
SUPPRESSIONS: tuple[tuple[str, re.Pattern], ...] = tuple(
    (name, re.compile(_COMMENT_START + pattern)) for name, pattern in (
        ("noqa", r"(?i:noqa)\b"),
        ("type: ignore", r"type:\s*ignore\b"),
        ("pyright: ignore", r"pyright:\s*ignore\b"),
        ("mypy: ignore-errors", r"mypy:\s*ignore-errors\b"),
        ("pylint: disable", r"pylint:\s*disable\b"),
        ("pragma: no cover", r"pragma:\s*no\s*(?:cover|branch)\b"),
        ("nosec", r"nosec\b"),
        ("nosemgrep", r"nosemgrep\b"),
        ("gitleaks:allow", r"gitleaks:allow\b"),
        ("NOSONAR", r"NOSONAR\b"),
        ("@ts-ignore", r"@ts-ignore\b"),
        ("@ts-nocheck", r"@ts-nocheck\b"),
        ("@ts-expect-error", r"@ts-expect-error\b"),
        ("eslint-disable", r"eslint-disable\b"),
        ("biome-ignore", r"biome-ignore\b"),
        ("deno-lint-ignore", r"deno-lint-ignore\b"),
        ("istanbul ignore", r"istanbul\s+ignore\b"),
        ("c8 ignore", r"c8\s+ignore\b"),
        ("v8 ignore", r"v8\s+ignore\b"),
        ("Stryker disable", r"Stryker\s+disable\b"),
        ("nolint", r"(?i:nolint)\b"),
        ("rubocop:disable", r"rubocop:\s*disable\b"),
        ("shellcheck disable", r"shellcheck\s+disable\b"),
    )
)
# A skip marker makes a test runner pass over a test, or count its failure
# as expected, read in code. A `.todo` test or `.only` is not one.
SKIPS: tuple[tuple[str, re.Pattern], ...] = tuple(
    (name, re.compile(pattern)) for name, pattern in (
        ("@pytest.mark.skip", r"@pytest\.mark\.skip(?:if)?\b"),
        ("@pytest.mark.xfail", r"@pytest\.mark\.xfail\b"),
        ("pytest.skip(", r"\bpytest\.(?:skip|xfail)\s*\("),
        ("@unittest.skip", r"@(?:unittest\.)?skip(?:If|Unless)?\s*\("),
        ("@expectedFailure", r"@(?:unittest\.)?expectedFailure\b"),
        ("skipTest(", r"\.skipTest\s*\("),
        ("SkipTest", r"\braise\s+(?:unittest\.)?SkipTest\b"),
        (".skip(", r"\b(?:it|test|describe|context|suite|bench)\.skip(?:If)?\s*\("),
        ("xit(", r"(?<![\w.$])x(?:it|test|describe|context)\s*\("),
        ("t.Skip(", r"\b[tb]\.Skip(?:f|Now)?\s*\("),
        ("@Disabled", r"@(?:Disabled|Ignore)\b"),
        ("#[ignore]", r"#\[ignore\b"),
    )
)

# Line comment markers by file extension: the design reads' table, with the
# `--` of SQL and Lua. A file of another language may use any of these.
_LINE_MARKS = {
    **{ext: (syntax.line,) for ext, syntax in design_reads.COMMENT_SYNTAX.items()},
    "sql": ("--",), "lua": ("--",),
}
_ANY_LINE_MARKS = ("#", "//")
_NO_BLOCKS = frozenset(ext for ext, syntax in design_reads.COMMENT_SYNTAX.items()
                       if not syntax.blocks)
# Strings that may span lines: Python's three quotes, JavaScript's backtick.
_LONG_QUOTES = {
    **dict.fromkeys(("py", "pyi"), ('"""', "'''")),
    **dict.fromkeys(("js", "jsx", "mjs", "cjs", "ts", "tsx"), ("`",)),
}
# In Rust a lone `'` starts a lifetime, not a string; a char literal closes at once.
_RUST_CHAR_RE = re.compile(r"'(?:\\.|[^\\'])'")


class Lowering(NamedTuple):
    """One kind of marker a write adds: its `kind`, `SUPPRESSION` or `SKIP`,
    and the `marker`'s name, as the contract's tables give it."""

    kind: str
    marker: str


def lowered(path: str, write: Call, *, is_test: bool, cwd: str | None) -> list[Lowering]:
    """Each marker a file write of `path` adds, once, suppressions first, each
    in its table's order. A write adds a marker when its text holds more of
    it than the text it replaces does; text a write does not show adds
    nothing. Skip markers count only when `is_test`. Which files are judged
    at all, such as only code files, is the caller's choice; the file's
    extension picks its comment syntax. A whole-file write is compared with
    the file on disk, a relative path taken from `cwd`."""

    extension = os.path.splitext(path)[1].lstrip(".").lower()
    before, after = Counter(), Counter()
    for old, new in design_reads.replaced_texts(path, write, cwd):
        before += _markers(old, extension)
        after += _markers(new, extension)
    added = lambda kind, table: [Lowering(kind, name) for name, _ in table
                                 if after[kind, name] > before[kind, name]]
    return added(SUPPRESSION, SUPPRESSIONS) + (added(SKIP, SKIPS) if is_test else [])


def _markers(text: str, extension: str) -> Counter:
    """How many times `text` holds each marker where its tool reads it, by
    (kind, name): a suppression in a comment, a skip in code."""

    found: Counter = Counter()
    for code, comments in _read(text, extension):
        for comment in comments:
            found.update((SUPPRESSION, name) for name, pattern in SUPPRESSIONS
                         if pattern.search(comment))
        found.update((SKIP, name) for name, pattern in SKIPS if pattern.search(code))
    return found


def _read(text: str, extension: str) -> list[tuple[str, list[str]]]:
    """Each line of `text` as its code, with every string's text blanked, and
    the text of each comment on it. A string or block comment may open on
    one line and close on a later one; the text is read as starting outside
    both, as an edit's fragment usually does. A one-line string left open at
    the line's end ends there."""

    line_marks = _LINE_MARKS.get(extension, _ANY_LINE_MARKS)
    blocks = extension not in _NO_BLOCKS
    long_quotes = _LONG_QUOTES.get(extension, ())
    # What ends the string or block comment open across lines: `*/` for a
    # block comment, whose text is a comment, or a long string's quote.
    closer: str | None = None
    lines = []
    for line in text.split("\n"):
        code: list[str] = []
        comments: list[str] = []
        i = 0
        while i < len(line):
            if closer is not None:
                end = line.find(closer, i)
                if closer == "*/":
                    comments.append(line[i:] if end < 0 else line[i:end])
                if end < 0:
                    break
                closer, i = None, end + len(closer)
                continue
            rest = line[i:]
            quote = next((q for q in long_quotes if rest.startswith(q)), None)
            if quote is not None:
                closer, i = quote, i + len(quote)
                code.append('""')
            elif any(rest.startswith(mark) for mark in line_marks):
                comments.append(rest)
                break
            elif blocks and rest.startswith("/*"):
                closer, i = "*/", i + 2
            elif rest[0] == "'" and extension == "rs":
                literal = _RUST_CHAR_RE.match(rest)
                code.append('""' if literal else "'")
                i += literal.end() if literal else 1
            elif rest[0] in "\"'":
                i = _string_end(line, i)
                code.append('""')
            else:
                code.append(rest[0])
                i += 1
        lines.append(("".join(code), comments))
    return lines


def _string_end(line: str, start: int) -> int:
    """Where the one-line string opening at `start` in `line` ends: just past
    its closing quote, a backslash escaping the character after it, or the
    line's end when it does not close."""

    quote, i = line[start], start + 1
    while i < len(line):
        if line[i] == "\\":
            i += 2
        elif line[i] == quote:
            return i + 1
        else:
            i += 1
    return len(line)
