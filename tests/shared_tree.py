"""One copy of the repository's `stack/` and `skills/`, lent to one test at a time.

A test that changes the registry, a skill, or a fixture and validates the
result needs a tree of its own. Copying it takes over a second and writes
some 1,500 small files, so a test process makes one copy, on first use, and
`borrowed_tree` puts back whatever a borrower changed.
"""

from __future__ import annotations

import atexit
import os
import shutil
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

REPO_ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("stack", "skills")


class _Listing(NamedTuple):
    """What a tree holds, by path relative to its root."""

    folders: frozenset[str]
    files: dict[str, tuple[int, int]]  # Size and modification time, in nanoseconds.


class _Copy(NamedTuple):
    root: Path
    listing: _Listing


_copy: _Copy | None = None
_borrowed = False


@contextmanager
def borrowed_tree() -> Iterator[Path]:
    """The root of a tree holding the repository's `stack/` and `skills/`,
    to change freely until the block ends.

    Every change under the root is undone at the end, also when the block
    raises. Raises RuntimeError when the tree is already lent, since two
    borrowers would see each other's changes, and when a change could not be
    undone; the next borrower then gets a new copy.
    """

    global _copy, _borrowed
    if _borrowed:
        raise RuntimeError("the shared tree is already borrowed")
    if _copy is None:
        _copy = _new_copy()
    root, pristine = _copy
    _borrowed = True
    try:
        yield root
    finally:
        _borrowed = False
        _copy = None  # Until the restore is shown to have worked.
        _restore(root, pristine)
        left = _differences(pristine, _list(root))
        if left:
            raise RuntimeError(f"the shared tree could not be restored: {', '.join(left[:5])}")
        _copy = _Copy(root, pristine)


def _new_copy() -> _Copy:
    root = Path(tempfile.mkdtemp(prefix="goated-tree-"))
    atexit.register(shutil.rmtree, root, ignore_errors=True)
    for name in FOLDERS:
        shutil.copytree(REPO_ROOT / name, root / name)
    return _Copy(root, _list(root))


def _list(root: Path) -> _Listing:
    folders, files, waiting = set(), {}, [""]
    while waiting:
        inside = waiting.pop()
        with os.scandir(root / inside) as entries:
            for entry in entries:
                path = f"{inside}/{entry.name}" if inside else entry.name
                if entry.is_dir(follow_symlinks=False):
                    folders.add(path)
                    waiting.append(path)
                else:
                    # On Windows this comes with the folder listing, which is
                    # up to date for every file no process still has open.
                    found = entry.stat(follow_symlinks=False)
                    files[path] = (found.st_size, found.st_mtime_ns)
    return _Listing(frozenset(folders), files)


def _differences(pristine: _Listing, found: _Listing) -> list[str]:
    """The paths that are new, missing, or changed, sorted."""

    changed = {path for path in pristine.files.keys() | found.files.keys()
               if pristine.files.get(path) != found.files.get(path)}
    return sorted(changed | (pristine.folders ^ found.folders))


def _restore(root: Path, pristine: _Listing) -> None:
    found = _list(root)
    for path in found.files.keys() - pristine.files.keys():
        (root / path).unlink()
    for path in sorted(found.folders - pristine.folders, reverse=True):
        (root / path).rmdir()  # Deepest first, and emptied above.
    for path in sorted(pristine.folders - found.folders):
        (root / path).mkdir()
    for path, state in pristine.files.items():
        if found.files.get(path) != state:
            shutil.copy2(REPO_ROOT / path, root / path)
