"""The `hard-limit` gate: a push past the shared policy's hard limits is held
at every trust tier (Ticket 140, spec R6, decisions D9, D15 and D16).

It holds a shell `git push`, not a dry run, that would

- force a shared branch: one with a remote-tracking ref that this session
  did not make by pushing it first, or
- push to a protected branch: the remote's default branch.

Only a person's prompt clears it, for its turn, by naming the branch
(`overrides.parse_overrides`, `pushes`). The gate needs no tier. It reads
local refs only, through one `git for-each-ref`, never the network; what it
cannot read errs toward holding. The enforcement contract states the rule
(Gates, Overrides, and Detection Detail's Pushes).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import NamedTuple

from . import shell
from .gates import CHAINED_STEPS, STRICT, Hold

GATE = "hard-limit"
# The names that count as the remote's default branch when the checkout does
# not record it (no `refs/remotes/<remote>/HEAD`), and the one a person's
# phrase may use for it whatever its real name ("push to main", spec R6).
FALLBACK_DEFAULTS = ("main", "master")
DEFAULT_ALIAS = "main"
FALLBACK_REMOTE = "origin"
HEADS = "refs/heads/"
REMOTES = "refs/remotes/"
REFS_FORMAT = "%(refname)%00%(HEAD)%00%(symref)%00%(push:remotename)%00%(push:remoteref)"

Git = Callable[[list[str]], "str | None"]


class Refs(NamedTuple):
    """What the checkout's local refs say: every ref name, the checked-out
    branch (None when detached), each remote-tracking `HEAD`'s target, and
    where each local branch pushes, as (remote, branch)."""

    names: frozenset[str]
    current: str | None
    heads: dict[str, str]
    push_to: dict[str, tuple[str, str]]

    def tracks(self, remote: str, branch: str) -> bool:
        return f"{REMOTES}{remote}/{branch}" in self.names

    def defaults(self, remote: str) -> tuple[str, ...]:
        head = self.heads.get(f"{REMOTES}{remote}/HEAD", "")
        prefix = f"{REMOTES}{remote}/"
        return (head[len(prefix):],) if head.startswith(prefix) else FALLBACK_DEFAULTS


def read_refs(git: Git) -> Refs | None:
    """The checkout's refs, by one `git for-each-ref`; None when git cannot say."""

    output = git(["for-each-ref", f"--format={REFS_FORMAT}", "refs/heads", "refs/remotes"])
    if output is None:
        return None
    names, heads, push_to, current = set(), {}, {}, None
    for line in output.splitlines():
        parts = line.split("\0")
        if len(parts) != 5:
            continue
        name, mark, symref, push_remote, push_ref = parts
        names.add(name)
        if symref:
            heads[name] = symref
        if name.startswith(HEADS):
            branch = name[len(HEADS):]
            current = branch if mark == "*" else current
            if push_remote and push_ref.startswith(HEADS):
                push_to[branch] = (push_remote, push_ref[len(HEADS):])
    return Refs(frozenset(names), current, heads, push_to)


class Target(NamedTuple):
    """One branch a push changes on `remote`: `branch` is None when it
    cannot be read; `force` says the push may discard the remote's commits."""

    remote: str
    branch: str | None
    force: bool


def targets(push: shell.Push, refs: Refs | None) -> list[Target]:
    """The branches `push` changes, as git would read its refspecs."""

    current = refs.current if refs else None
    pushed = refs.push_to.get(current) if refs and current else None  # (remote, branch)
    remote = push.remote or (pushed[0] if pushed else FALLBACK_REMOTE)
    locals_ = sorted(n[len(HEADS):] for n in (refs.names if refs else ()) if n.startswith(HEADS))
    if push.every:
        found = [Target(remote, branch, push.force) for branch in locals_]
        if push.force and refs:  # A mirror also deletes what the remote has and the checkout lacks.
            prefix = f"{REMOTES}{remote}/"
            found += [Target(remote, n[len(prefix):], True) for n in sorted(refs.names)
                      if n.startswith(prefix) and n != f"{prefix}HEAD"]
        return found or [Target(remote, None, push.force)]
    if not push.refspecs:
        branch = pushed[1] if pushed and pushed[0] == remote else current
        return [Target(remote, branch, push.force)]
    found = []
    for spec in push.refspecs:
        forced = push.force or push.delete or spec.startswith("+")
        source, colon, destination = spec.lstrip("+").partition(":")
        if colon and not source:
            forced = True  # `:branch` deletes it.
        name = destination if colon else source
        if name in ("HEAD", "@"):
            name = current
        if name is None:
            found.append(Target(remote, None, forced))
            continue
        if "*" in name:
            found += [Target(remote, branch, forced) for branch in locals_] or [
                Target(remote, None, forced)]
            continue
        name = name.removeprefix(HEADS)
        if name.startswith("refs/"):
            continue  # A tag or another kind of ref, not a branch.
        found.append(Target(remote, name, forced))
    return found


class FirstPushes:
    """The branches this session pushed first, as (remote, branch): it may
    force them, since nobody else had them (D15). `known` are those saved
    with the session's facts; `new` collects those the call now judged
    would push first, which the caller saves once the call is let through."""

    def __init__(self, known: Iterable[tuple[str, str]] = ()) -> None:
        self.known = set(known)
        self.new: list[tuple[str, str]] = []


class _Breach(NamedTuple):
    """A target past a hard limit: it pushes to a protected branch, forces a
    shared one, or, with neither set, names a branch that cannot be read."""

    target: Target
    protected: bool
    shared: bool


def check(pushes: list[shell.Push], git: Git, overrides: dict,
          first: FirstPushes | None = None) -> Hold | None:
    """Hold the call's pushes that pass a hard limit and no person's phrase
    allows; collect in `first` the branches they push first. `git` runs git
    in the checkout; it is called only when there is a push to judge.
    Without `first`, as for a subagent, which keeps no state, no branch
    counts as pushed first, so a force-push to any tracked branch holds."""

    if not pushes:
        return None
    refs = read_refs(git)
    known = first.known if first else set()
    allowed = [(p["branch"].lower(), p["force"]) for p in overrides.get("pushes", [])]
    breaches: list[_Breach] = []
    for push in pushes:
        for target in targets(push, refs):
            breach = _judge(target, refs, known)
            if breach is None:
                if (first is not None and target.branch and refs
                        and not refs.tracks(target.remote, target.branch)):
                    first.new.append((target.remote, target.branch))
                continue
            if not _allowed(breach, allowed, refs):
                breaches.append(breach)
    return _hold(breaches) if breaches else None


def _judge(target: Target, refs: Refs | None, known: set) -> _Breach | None:
    if target.branch is None:
        # Unreadable: err toward holding. `_hold` asks for the branch to be named.
        return _Breach(target, False, False)
    protected = target.branch in (refs.defaults(target.remote) if refs else FALLBACK_DEFAULTS)
    # With no refs read, a forced branch cannot be shown to be the session's own.
    tracked = refs.tracks(target.remote, target.branch) if refs else True
    shared = target.force and tracked and (target.remote, target.branch) not in known
    return _Breach(target, protected, shared) if protected or shared else None


def _allowed(breach: _Breach, allowed: list[tuple[str, bool]], refs: Refs | None) -> bool:
    """A person's phrase names the branch, with the force form for a shared one."""

    branch = breach.target.branch
    if branch is None:
        return False
    defaults = refs.defaults(breach.target.remote) if refs else FALLBACK_DEFAULTS
    names = {branch.lower()} | ({DEFAULT_ALIAS} if branch in defaults else set())
    return any(name in names and (force or not breach.shared) for name, force in allowed)


def _hold(breaches: list[_Breach]) -> Hold:
    # Branch names are quoted, not backticked: backticks name a skill to load.
    quoted = lambda name: '"' + name.replace("`", "'").replace('"', "'") + '"'
    reasons, phrases = [], []
    for breach in breaches:
        target = breach.target
        if target.branch is None:
            reasons.append(f"push a branch on {quoted(target.remote)} that cannot be read "
                           "from the checkout; name it in the command, as in git push "
                           "<remote> <branch>")
            continue
        branch = quoted(target.branch)
        if breach.shared:
            reasons.append(f"force-push to {branch} on {quoted(target.remote)}, a shared branch: "
                           "it was on the remote before this session first pushed it, so the "
                           "push may discard others' commits")
        if breach.protected:
            reasons.append(f"push to {branch} on {quoted(target.remote)}, a protected branch: "
                           "the remote's default branch")
        form = "force-push" if breach.shared else "push"
        phrase = f'"{form} to {target.branch}" or "allow {form} to {target.branch}"'
        if phrase not in phrases:
            phrases.append(phrase)
    clear = ("" if not phrases else
             " The person allows it for their turn by typing " + "; and ".join(phrases)
             + " in their prompt.")
    return Hold(
        GATE, STRICT,
        "Ask the person before this push, and wait for their answer: it would "
        + "; and it would ".join(reasons) + ". These are hard limits at every trust tier, so no "
        "grant, approval mode, or goated-skip line clears them." + clear
        + " Otherwise push a branch of your own and open a pull request. " + CHAINED_STEPS,
    )
