"""The phrases a user can type to stand a hold down for one turn.

It reads a prompt a person typed, as the event model holds it: the adapter
has removed the blocks its harness inserts and moved pasted text out, so
neither is read. The gates apply the result only to a turn whose opener a
person wrote, so an agent's or another session's text never produces an
override (spec R8). The enforcement contract's Overrides section states the
phrase set; change both together.
"""

from __future__ import annotations

import re

SKILL = r"[a-z0-9]+(?:-[a-z0-9]+)*"
ROUTING_RE = re.compile(r"\bskip\s+(?:the\s+)?(?:routing|router)\b", re.IGNORECASE)
# A closing backtick ends the name itself: requiring a word boundary after it
# failed at the end of "skip `doc-sync`" and dropped the backtick from the match.
SKILL_SKIP_RE = re.compile(
    rf"\bskip\s+(?:the\s+)?`?({SKILL})(?:`|\b)(?:\s+skill\b)?", re.IGNORECASE
)
# A directive negated just before it ("don't skip routing", "never skip tdd",
# "no need to skip doc-sync") asks for the opposite. One adverb may sit between,
# as in "do not ever skip".
NEGATION_RE = re.compile(
    r"(?:\bdon[’']?t|\bdo\s+not|\bnever|\bno\s+need\s+to)\s+(?:\w+\s+)?$", re.IGNORECASE
)
# "commit message: <text>", "commit it with the message "<text>"", or a fenced
# block right after such a phrase. The words between "commit" and "message"
# stay on one line and short, so prose that merely mentions both is not read,
# and neither is the skill name `commit-message`.
COMMIT_MESSAGE_RE = re.compile(
    r"\bcommit\b(?!-)[^\n]{0,40}?\bmessage\b(?:[ \t]+(?:is|of))?[ \t]*[:=]?[ \t]*", re.IGNORECASE
)
# "push to <branch>", "allow push to <branch>", and the force-push forms
# (spec R6, D16), and "push main", which drops the "to" for the default
# branch alone, so "push the branch" names no branch "the". The branch may be
# backticked or quoted; a full stop or comma after it ends the name, as git
# forbids a name ending in one. The force form is tried at the same place
# first, so "force-push to x" is never also read as "push to x".
PUSH_RE = re.compile(
    r"\b(?:allow\s+)?(?P<force>force[- ]?)?push\s+(?:to\s+[`\"']?"
    r"(?P<branch>[A-Za-z0-9][\w./-]*?)|[`\"']?(?P<main>main))[`\"']?(?=[.,;:!?)]*(?:\s|$))",
    re.IGNORECASE,
)
# A push phrase clears a hard limit, so only a plain request counts (Ticket
# 140 review). These spans are text the person shows, not asks: fenced code
# (an unclosed fence runs to the end), blockquote lines, and quoted spans
# that hold the word "push" (a backticked branch name alone stays).
PUSH_SHOWN_RES = (
    re.compile(r"```.*?(?:```|\Z)", re.DOTALL),
    re.compile(r"^[ \t]*>.*$", re.MULTILINE),
)
QUOTED_SPAN_RE = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”|`[^`\n]*`|(?<!\w)'[^'\n]*'(?!\w)")
# A sentence ends at a full stop, "!" or "?" before a space or the end, or
# at a line break; a clause also at a comma, semicolon or colon.
SENTENCE_END_RE = re.compile(r"[.!?](?=\s|$)|\n")
SENTENCE_STARTS = ".!?\n"
CLAUSE_STARTS = SENTENCE_STARTS + ",;:"
# Anywhere earlier in its sentence, any of these makes a push phrase no
# request: "do NOT, under any circumstances, push to main", or a log's
# "failed to push to main".
PUSH_NEGATION_RE = re.compile(
    r"\b(?:don[’']?t|do\s+not|does\s+not|doesn[’']?t|never|no\s+need|not|"
    r"mustn[’']?t|shouldn[’']?t|can[’']?t|cannot|won[’']?t|avoid|"
    r"failed|unable|couldn[’']?t|could\s+not|rejected|refused|error)\b",
    re.IGNORECASE,
)
# Earlier in its clause, any of these makes it a condition or a time, not a
# request: "Before you push to main, run the tests".
PUSH_CONDITION_RE = re.compile(
    r"\b(?:before|after|until|till|without|unless|if|when|whether|once)\b", re.IGNORECASE)
FENCED_RE = re.compile(r"\n?[ \t]*```[^\n]*\n(.*?)\n[ \t]*```", re.DOTALL)
QUOTED_RES = (
    re.compile(r'"([^"\n]+)"'),
    re.compile(r"\u201c([^\u201d\n]+)\u201d"),
    re.compile(r"`([^`\n]+)`"),
    re.compile(r"'([^'\n]+)'"),
)
NOT_SKILLS = frozenset({"routing", "router"})
# The GOATED registry's skill names (`stack/goated-stack.yaml`), used when no
# installed skill can be found. A test keeps this list equal to the registry.
GOATED_SKILLS = frozenset(
    {
        "adversarial-review", "agent-instructions-integrator", "app-verification-harness",
        "architecture-design-map",
        "automate-me", "caveman", "change-impact-review",
        "code-migrations", "code-refinement", "code-security-review", "commit-message", "context-matrix-map",
        "deslop", "design-codebase-architecture", "diagnose", "doc-sync", "documentation-cleanup",
        "documentation-writer", "framework-agnostic-skill-creator", "goated-prompt",
        "grill-me", "grill-with-docs", "handoff", "idea-refine", "knowledge-retrieval",
        "learning-capture", "measurement-vetting",
        "pr-description", "project-context-calibration", "project-standards-calibration",
        "prototype", "quality-gates", "receiving-code-review", "release-versioning",
        "resolving-merge-conflicts", "retrospective",
        "review-codebase-architecture", "session-start-progressive-disclosure",
        "setup-scribe", "software-design-principles", "source-grounded-research",
        "spec-to-tickets", "standards-and-spec-review", "subagent-driven-development",
        "tdd", "using-goated-ai-skills", "verification-before-completion", "wayfinder",
        "write-a-spec", "writing-plans",
    }
)


def parse_overrides(prompt: str, known_skills: frozenset[str] = GOATED_SKILLS) -> dict:
    """Return the overrides a typed prompt's own text (`Prompt.text`) asks for.

    The result has `routing` (stand down router-first, route-line, and pipeline
    holds), `skills` (skills whose holds stand down), `commit_message` (the
    commit message the user supplied, or None), `pushes` (each branch a
    phrase allows a push to, `{"branch", "force"}`, the force form also
    allowing a force-push; `pushes.check`), and `phrases` (the matched
    text, for the record). `skip <name>` counts only when `<name>` is in
    `known_skills`, so "skip line" or "skip the first two lines" is not an
    override. Negated phrases are ignored.
    """

    text = prompt or ""
    routing = [m.group(0) for m in ROUTING_RE.finditer(text) if not _negated(text, m.start())]
    phrases = list(routing)
    skills: list[str] = []
    for match in SKILL_SKIP_RE.finditer(text):
        skill = match.group(1).lower()
        if (
            skill in NOT_SKILLS or skill not in known_skills or skill in skills
            or _negated(text, match.start())
        ):
            continue
        skills.append(skill)
        # Recorded without backticks, so "skip `tdd`" counts as "skip tdd".
        phrases.append(match.group(0).replace("`", ""))
    message = _commit_message(text)
    if message is not None:
        # The phrase names the override; the message text stays out of the record.
        phrases.append("commit message")
    pushes = _push_requests(text)
    phrases += [phrase for _, phrase in pushes]
    pushes = [push for push, _ in pushes]
    return {
        "routing": bool(routing),
        "skills": skills,
        "commit_message": message,
        "pushes": pushes,
        "phrases": phrases,
    }


def _push_requests(text: str) -> list[tuple[dict, str]]:
    """Each push phrase (`PUSH_RE`) the person plainly asks for, once, with
    its text: not in a span they only show (`PUSH_SHOWN_RES`, a quoted span
    holding "push"), not in a sentence that ends with "?", not after a
    negation earlier in its sentence (`PUSH_NEGATION_RE`), and not after a
    condition word earlier in its clause (`PUSH_CONDITION_RE`)."""

    masked = text
    blank = lambda match: " " * len(match.group(0))
    for shown in PUSH_SHOWN_RES:
        masked = shown.sub(blank, masked)
    masked = QUOTED_SPAN_RE.sub(
        lambda m: blank(m) if "push" in m.group(0).lower() else m.group(0), masked)
    found: list[tuple[dict, str]] = []
    for match in PUSH_RE.finditer(masked):
        start = match.start()
        sentence = masked[max(masked.rfind(c, 0, start) for c in SENTENCE_STARTS) + 1:start]
        clause = masked[max(masked.rfind(c, 0, start) for c in CLAUSE_STARTS) + 1:start]
        end = SENTENCE_END_RE.search(masked, match.end())
        if ((end and end.group(0) == "?") or PUSH_NEGATION_RE.search(sentence)
                or PUSH_CONDITION_RE.search(clause)):
            continue
        push = {"branch": match.group("branch") or match.group("main"),
                "force": bool(match.group("force"))}
        if push not in [p for p, _ in found]:
            found.append((push, match.group(0).replace("`", "")))
    return found


def _commit_message(text: str) -> str | None:
    """Return the commit message the user typed, if a phrase supplies one."""

    for match in COMMIT_MESSAGE_RE.finditer(text):
        if _negated(text, match.start()):
            continue
        rest = text[match.end() :]
        fenced = FENCED_RE.match(rest)
        if fenced:
            return fenced.group(1).strip() or None
        for quoted in QUOTED_RES:
            found = quoted.match(rest)
            if found:
                return found.group(1).strip() or None
        line = rest.split("\n", 1)[0].strip()
        if match.group(0).rstrip().endswith((":", "=")) and line:
            return line
    return None


def _negated(text: str, start: int) -> bool:
    return bool(NEGATION_RE.search(text[max(0, start - 40) : start]))
