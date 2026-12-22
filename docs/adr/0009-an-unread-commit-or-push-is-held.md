# ADR 0009: An Unread Commit Or Push Is Held

## Status

Accepted on 2026-12-22 by the maintainer, through Ticket 179.

This ADR supersedes two rules, for one case only: a failure while the core
reads a shell command.

- [ADR 0003](0003-opt-in-framework-enforcement-adapters.md), point 4, "Fail
  open, visibly";
- [ADR 0004](0004-portable-enforcement-core.md), the "Fail open, visibly"
  consequence.

Both stand for every other failure. Neither file is changed.

## Context

When the enforcement core hits an error of its own, it lets the call through
with a warning. The rule keeps one fault in GOATED from stopping all of a
person's work, and it is right for almost every call: a file edit that slips
past a gate can be reviewed and undone.

A push can't. Until Ticket 170, a redirect with no command before it made the
reader raise, so `> out.txt; git push --force origin main` went past every
gate with a warning nobody may read. That fault is fixed, but the reader has
grown since, and the next fault would open the same hole. A commit is easier
to undo, but it is the last point where the closeout can hold a change.

## Decision

- **Only the reading counts.** The rule applies when reading a shell command
  of the turn raises. A request, a transcript, or state that can't be read, a
  fault in a gate, and a fault at any event but a call about to run still
  fail open. A prompt's overrides are recorded all the same, since they are
  what clears the hold.
- **What looks like a commit or push is held.** The raw text of the call
  about to run is searched for the word `git` and, after it, `push` or
  `commit`, and for nothing else, since a check this simple has little to
  fail at. It holds text that only mentions a push. After a failure, that is
  accepted.
- **It holds under the gates the plain command meets,** `hard-limit` and
  `commit`. There is no new gate to learn, log, or skip.
- **The hold says that the core failed,** and asks for the command written
  more simply, which may be all it takes.
- **A person's typed override clears it:** a request for the push, or
  `skip commit-message` or the commit message itself. The core can't tell
  what an unread push would do, so the text must name what the person named,
  and forcing needs the word "force".
- **Every other call goes through with the warning,** as before.

The [enforcement contract](../../stack/enforcement-contract.md#failing-open)
states the exact rule.

## Considered Options

- **Keep failing open for every call.** One rule with no exception, but a
  push can slip out on a fault, as it did. Rejected.
- **Hold every call after a failure.** Nothing slips out, but one fault could
  stop all work until GOATED is fixed or removed. Rejected.
- **A gate of its own for unread commands.** Its name would say what
  happened, but every harness, log reader, and person would have a new gate
  to learn for a case that should never happen. The hold's text says it
  instead. Rejected.

## Consequences

- A fault in the reader now costs a person a typed sentence when they commit
  or push, where it used to cost a warning.
- The core reads every command of the turns it is given, not only the call
  about to run. A command it can't read stays in those turns, so each later
  commit or push meets the hold until a compaction drops it. An override
  clears it each time, for the turn it was typed in.
- Until then the core takes in nothing new from those turns: open holds stay
  open, and other calls go through unjudged, each with its warning.
- An adapter needs no change: the decision is an ordinary hold.
- No conformance scenario can make the core fail, so the core's own tests
  prove this rule. An adapter for another harness gets it from the core.
- A fault that raises nothing, such as a wrong reading, is not covered. The
  contract lists the known gaps.
