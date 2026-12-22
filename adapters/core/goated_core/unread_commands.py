"""What holds a shell command whose reading failed (`shell.CommandUnread`).

A fault of the core's own must not stop all work, so it lets a call through
with a warning. The one exception is a command that looks like a commit or a
push, which cannot be taken back as easily (Ticket 179, ADR 0009). With no
reading to go by, this module searches the raw text for the words alone, so
it has little to fail at. It then holds under the gate the command would have
met, and it may hold text that only mentions a push.
"""

from __future__ import annotations

import re

from .events import SHELL_COMMAND, Call
from .gates import CHAINED_STEPS, STRICT, Hold
from .pushes import ANY_REMOTE, GATE

GIT_RE = re.compile(r"\bgit\b", re.IGNORECASE)
PUSH_RE = re.compile(r"\bpush\b", re.IGNORECASE)
COMMIT_RE = re.compile(r"\bcommit\b", re.IGNORECASE)
# What may force a push: a long option, `f` among short ones, or a `+` refspec.
FORCES_RE = re.compile(r"--(?:force|mirror|delete|prune)|\s-[a-z]*[fd]|\s[\"']?\+", re.IGNORECASE)

FAILED = ("GOATED's check failed while reading a shell command, this one or an earlier one it "
          "still goes by, so it cannot tell what this one does, and its text looks like {what}. "
          "A goated-skip line does not clear this hold.")
HAND_BACK = ("If it is held again, hand it back to the main agent in your report: no override "
             "applies to a subagent's call.")


def holds(call: Call, overrides: dict | None) -> list[Hold]:
    """The holds for `call`, about to run in a turn with a command that could
    not be read, which `overrides`, those the turn's person typed, do not
    clear. They are None for a subagent's call, which no person's prompt
    opens. No holds when it is no shell command that looks like a commit or
    push."""

    if call.kind != SHELL_COMMAND:
        return []
    git = GIT_RE.search(call.command)
    if git is None:
        return []
    by_subagent = overrides is None
    typed = overrides or {}
    found = []
    if PUSH_RE.search(call.command, git.end()) and not any(
            _asks_for(request, call.command) for request in typed.get("pushes", [])):
        found.append(_push_hold(by_subagent))
    if COMMIT_RE.search(call.command, git.end()) and not _commit_cleared(call.command, typed):
        found.append(_commit_hold(by_subagent))
    return found


def _asks_for(request: dict, command: str) -> bool:
    """Whether a person's push `request` (`push_requests.push_requests`) can be
    what `command` does: every branch and remote it names is in the text, and
    it says "force" if the text may force. Which branch a bare push sends
    cannot be read, so a request that names one needs it named there too."""

    if FORCES_RE.search(command) and not request["force"]:
        return False
    asked = [name.lower() for name in (request["branch"], request["to"]) if name]
    # `to` may be `<remote>/<branch>`, which a push writes as two words.
    return all(name in ANY_REMOTE or _names(command, name)
               or "/" in name and all(_names(command, part) for part in name.split("/", 1))
               for name in asked)


def _names(command: str, name: str) -> bool:
    return re.search(rf"(?<![\w./-]){re.escape(name)}(?![\w./-])", command, re.IGNORECASE) is not None


def _commit_cleared(command: str, typed: dict) -> bool:
    if "commit-message" in (typed.get("skills") or ()):
        return True
    subject = (typed.get("commit_message") or "").strip().split("\n", 1)[0]
    return bool(subject) and " ".join(subject.split()) in " ".join(command.split())


def _push_hold(by_subagent: bool) -> Hold:
    clears = HAND_BACK if by_subagent else (
        "If it is held again, ask the person, who allows it for one turn by asking for it in "
        'plain words in their own prompt, such as "push my-branch to origin". The command must '
        "then name the branch and remote they named, and a push that may force needs the word "
        '"force" in their request.')
    return Hold(GATE, STRICT, (
        f"{FAILED.format(what='a push')} Write it more simply first: the push alone, naming its "
        f"remote and branch, with nothing chained or quoted around it. {clears} {CHAINED_STEPS}"))


def _commit_hold(by_subagent: bool) -> Hold:
    # No backticks: they would name the skill as one to load, which clears nothing here.
    clears = HAND_BACK if by_subagent else (
        'If it is held again, ask the person, who allows it for one turn by typing "skip '
        'commit-message" in their own prompt, or the commit message itself, which the command '
        "must then show.")
    return Hold("commit", STRICT, (
        f"{FAILED.format(what='a commit')} Write it more simply first: the commit alone, with its "
        f"message in a file. {clears} {CHAINED_STEPS}"))
