"""The `hard-limit` gate: a push past the shared policy's hard limits is held
at every trust tier (Ticket 140, spec R6, decisions D9, D15 and D16).

It holds a shell `git push`, not a dry run, that would

- force a shared branch: one with a remote-tracking ref that this session
  did not make by pushing it first, or
- push to a protected branch: the remote's default branch.

Only a person's prompt clears it, for its turn, by asking for the push
(`push_requests.push_requests`); this module settles which branch and remote
the request names. The gate needs no tier. It reads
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
# What a person may call the remote, whatever its name: "push it to GitHub".
ANY_REMOTE = ("github", "gitlab", "bitbucket", "remote", "repo", "repository")
HEADS = "refs/heads/"
REMOTES = "refs/remotes/"
REFS_FORMAT = "%(refname)%00%(HEAD)%00%(symref)%00%(push:remotename)%00%(push:remoteref)"
# The settings that change what a push with no refspec sends, and each
# remote's URL, so a push to a URL is judged as that remote.
CONFIG_PATTERN = r"^(push\.default|remote\..*\.(push|mirror|url))$"
MATCHING = ":"  # git's "matching" refspec: every branch both sides have.
TRUE_WORDS = frozenset({"true", "yes", "on", "1", ""})

Git = Callable[[list[str]], "str | None"]


class Refs(NamedTuple):
    """What the checkout says: every ref name, the checked-out branch (None
    when detached), each remote-tracking `HEAD`'s target, where each local
    branch pushes, as (remote, branch), and the push settings
    (`CONFIG_PATTERN`) from every config scope, each key's values in order."""

    names: frozenset[str]
    current: str | None
    heads: dict[str, str]
    push_to: dict[str, tuple[str, str]]
    config: dict[str, list[str]]

    def tracks(self, remote: str, branch: str) -> bool:
        return f"{REMOTES}{remote}/{branch}" in self.names

    def defaults(self, remote: str) -> tuple[str, ...]:
        head = self.heads.get(f"{REMOTES}{remote}/HEAD", "")
        prefix = f"{REMOTES}{remote}/"
        return (head[len(prefix):],) if head.startswith(prefix) else FALLBACK_DEFAULTS

    def remotes(self) -> set[str]:
        """The remotes the settings or the remote-tracking refs name."""

        return {key[len("remote."):].rpartition(".")[0] for key in self.config
                if key.startswith("remote.")} | {
            name[len(REMOTES):].partition("/")[0] for name in self.names if name.startswith(REMOTES)}


def read_refs(git: Git) -> Refs | None:
    """The checkout's refs and push settings, by `git for-each-ref` and one
    `git config --get-regexp`; None when git cannot read the refs. Settings
    git cannot list count as none, since git also exits non-zero when no
    setting matches."""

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
    config: dict[str, list[str]] = {}
    for entry in (git(["config", "-z", "--get-regexp", CONFIG_PATTERN]) or "").split("\0"):
        key, _, value = entry.partition("\n")
        if key:
            config.setdefault(_config_key(key), []).append(value)
    return Refs(frozenset(names), current, heads, push_to, config)


def _config_key(key: str) -> str:
    """`key` as git compares it: section and name in any case, a subsection
    (a remote's name) exactly."""

    section, _, rest = key.partition(".")
    subsection, dot, name = rest.rpartition(".")
    return f"{section.lower()}.{subsection}{dot}{name.lower()}" if dot else \
        f"{section.lower()}.{rest.lower()}"


def _settings(push: shell.Push, refs: Refs | None) -> dict[str, list[str | None]]:
    """The push settings in force: the checkout's, then the command line's,
    which git reads last, so its value of a key wins."""

    settings: dict[str, list[str | None]] = {k: list(v) for k, v in (refs.config if refs else {}).items()}
    for key, value in push.config:
        settings.setdefault(_config_key(key), []).append(value)
    return settings


class Target(NamedTuple):
    """One branch a push changes on `remote`: `branch` is None when it
    cannot be read; `force` says the push may discard the remote's commits."""

    remote: str
    branch: str | None
    force: bool


def targets(push: shell.Push, refs: Refs | None) -> list[Target]:
    """The branches `push` changes, as git would read its refspecs and, for
    a push with none, the push settings (`_settings`): a remote's `mirror`
    or `push` refspecs, else `push.default`. A setting whose value the
    command hides (`--config-env`) is read as the widest, `matching`."""

    settings = _settings(push, refs)
    current = refs.current if refs else None
    pushed = refs.push_to.get(current) if refs and current else None  # (remote, branch)
    remote = push.remote or (pushed[0] if pushed else FALLBACK_REMOTE)
    # A URL a configured remote fetches from is judged as that remote, whose refs say what it has.
    remote = next((key[len("remote."):-len(".url")] for key, urls in settings.items()
                   if key.startswith("remote.") and key.endswith(".url") and remote in urls),
                  remote)
    locals_ = sorted(n[len(HEADS):] for n in (refs.names if refs else ()) if n.startswith(HEADS))
    mirrors = settings.get(f"remote.{remote}.mirror")
    mirror = bool(mirrors) and not push.refspecs and (
        mirrors[-1] is None or mirrors[-1].lower() in TRUE_WORDS)
    if push.every or mirror:
        force = push.force or mirror
        found = [Target(remote, branch, force) for branch in locals_]
        if force and refs:  # A mirror also deletes what the remote has and the checkout lacks.
            prefix = f"{REMOTES}{remote}/"
            found += [Target(remote, n[len(prefix):], True) for n in sorted(refs.names)
                      if n.startswith(prefix) and n != f"{prefix}HEAD"]
        return found or [Target(remote, None, force)]
    refspecs = push.refspecs or [MATCHING if s is None else s
                                 for s in settings.get(f"remote.{remote}.push", []) if s != ""]
    if not refspecs:
        default = (settings.get("push.default") or [""])[-1]
        if default is None or default.lower() == "matching":
            refspecs = [MATCHING]
        elif default.lower() == "nothing":
            return []
        else:
            branch = pushed[1] if pushed and pushed[0] == remote else current
            return [Target(remote, branch, push.force)]
    found = []
    for spec in refspecs:
        forced = push.force or push.delete or spec.startswith("+")
        source, colon, destination = spec.lstrip("+").partition(":")
        if colon and not source and not destination:
            # Matching: each local branch the remote also has, as far as its refs show.
            found += [Target(remote, branch, forced) for branch in locals_
                      if refs.tracks(remote, branch)] if refs else [Target(remote, None, forced)]
            continue
        if colon and not source:
            forced = True  # `:branch` deletes it.
        name = destination if colon else source
        if name in ("HEAD", "@"):
            name = current
        if not name:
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
    """Hold the call's pushes that pass a hard limit and no person's request
    allows; collect in `first` the branches they push first. `git` runs git
    in the checkout; it is called only when there is a push to judge.
    Without `first`, as for a subagent, which keeps no state, no branch
    counts as pushed first, so a force-push to any tracked branch holds."""

    if not pushes:
        return None
    refs = read_refs(git)
    known = first.known if first else set()
    requests = overrides.get("pushes", [])
    breaches: list[_Breach] = []
    for push in pushes:
        for target in targets(push, refs):
            breach = _judge(target, refs, known)
            if breach is None:
                if (first is not None and target.branch and refs
                        and not refs.tracks(target.remote, target.branch)):
                    first.new.append((target.remote, target.branch))
                continue
            if not any(_clears(request, breach, refs) for request in requests):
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


def _clears(request: dict, breach: _Breach, refs: Refs | None) -> bool:
    """Whether a person's `request` (`push_requests.push_requests`) asks for
    this push: to the branch it names, or to the checked-out branch when it
    names none, on the remote it names, if any. Forcing a shared branch needs
    a request that says so and names the branch."""

    remote, branch, _ = breach.target
    if branch is None or (breach.shared and not request["force"]):
        return False
    defaults = refs.defaults(remote) if refs else FALLBACK_DEFAULTS
    names = {branch.lower()} | ({DEFAULT_ALIAS} if branch in defaults else set())
    named, to = ((request.get(key) or "").lower() for key in ("branch", "to"))
    if to:
        remotes = {name.lower() for name in refs.remotes()} if refs else {FALLBACK_REMOTE}
        # A remote's name may hold a slash, so the longest that fits is meant.
        to_remote = next((name for name in sorted({*remotes, *ANY_REMOTE}, key=len, reverse=True)
                          if to == name or to.startswith(f"{name}/")), None)
        if to in names and not (named and to_remote == to):
            return True  # A branch called what a remote is called, and the one pushed.
        if to_remote in remotes and to_remote != remote.lower():
            return False
        # "push main to feature" pushes to `feature`: the destination wins.
        named = to if to_remote is None else to[len(to_remote) + 1:] or named
    if named:
        return named in names
    return not request["force"] and refs is not None and branch == refs.current


def _hold(breaches: list[_Breach]) -> Hold:
    # Branch names are quoted, not backticked: backticks name a skill to load.
    quoted = lambda name: '"' + name.replace("`", "'").replace('"', "'") + '"'
    reasons, examples, forced = [], [], []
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
        example = f'"{form} {target.branch} to {target.remote}"'
        if example not in examples:
            examples.append(example)
        if breach.shared and branch not in forced:
            forced.append(branch)
    clear = ""
    if examples:
        clear = (" The person allows it for one turn by asking for it in plain words in their own "
                 "prompt, such as " + " and ".join(examples) + ". Take any wording that asks for "
                 "this push, and never ask them to type a set phrase; a bare yes or a picked "
                 "option names no push, so it does not count. If they did ask and the push is "
                 "held again, tell them it was not understood, and offer that example wording.")
    if forced:
        clear += f' To force, the request must say "force" and name {" and ".join(forced)}.'
    return Hold(
        GATE, STRICT,
        "Ask the person before this push, and wait for their answer: it would "
        + "; and it would ".join(reasons) + ". These are hard limits at every trust tier, so no "
        "grant, approval mode, or goated-skip line clears them." + clear
        + " Otherwise push a branch of your own and open a pull request. " + CHAINED_STEPS,
    )
