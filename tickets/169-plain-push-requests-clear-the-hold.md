# Ticket 169: A Plain Push Request Clears The Push Hold

## Parent Spec

None. Requested by the maintainer (2026-12-21): the push hold is far too
rigid. When the person asks in plain words for a push, the hold should
understand them, not ask for one exact phrase.

It revises the push phrases that Ticket 140 added (tiered-autonomy spec R6,
D16). The `hard-limit` gate itself stays.

## Type

AFK. It changes the shared core, the enforcement contract and its
conformance scenarios, and what clears a safety gate.

## What To Build

The `hard-limit` gate holds a push to a protected branch until the person
asks for it in their own prompt. The parser that reads those requests misses
ordinary wording. On 2026-12-21 the maintainer typed:

> push main to origin, and can you just confirm that these 6 suggested tasks
> ... can they all be worked on now in parallel, or should I start them in a
> particular order?

The push was held, because any push phrase in a sentence ending with `?` is
ignored. The question was about something else.

The branch `claude/push-hold-looser-phrases` (`bf124de`) is an earlier,
unreviewed start. It accepts "push it", "yes, push" and "Can you push main to
origin?". Build on it or replace it, but it isn't enough. A probe of both
parsers found:

| Prompt | `main` | `bf124de` | Wanted |
| --- | --- | --- | --- |
| push main to origin, and can you confirm the order? | held | held | clears `main` |
| push it, then can you check the tickets? | held | held | clears the checked-out branch |
| go ahead and push, and what's next? | held | held | clears the checked-out branch |
| push to origin | reads a branch named `origin` | that, and the checked-out branch | clears the checked-out branch |
| push everything to origin main | held | reads a branch named `origin` | clears `main` |
| push the main branch; push our main branch to github | held | held | clears `main` |
| Can you push main to origin? | held | clears `main` | clears `main` |
| yes, push | held | clears the checked-out branch | clears the checked-out branch |

A question later in the sentence must not cancel a request made before it. A
question about the push itself still asks for nothing. A remote's name is a
remote, not a branch, unless a branch of that name is the one being pushed.

The hold's message should tell the agent to ask for the push in plain words.
It should not make the person type a set phrase.

## Recommended First Reads

- `adapters/core/goated_core/overrides.py`: the push phrases and
  `_push_requests`.
- `adapters/core/goated_core/pushes.py`: `_allowed`, which knows the
  checkout's remotes and branches, and the hold's message.
- `stack/enforcement-contract.md`: the override table, the paragraph after
  it, and Pushes.
- `stack/fixtures/enforcement/pushes.yaml` and `tests/test_core_pushes.py`.
- `tickets/archive/140-a-hold-on-pushes-past-the-hard-limits.md`, for the
  review findings behind the strict reading.
- `AGENTS.md`, the enforced-rule and harness-neutral rules.

## Acceptance Criteria

- [ ] Every prompt in the table behaves as its Wanted column says.
- [ ] These still hold: "Should we push main to origin?", "Did you push to
      main?", "don't push to main", "what happens if I push to main?",
      "Before you push to main, run the tests", and a push phrase in quoted
      or pasted text.
- [ ] A request that doesn't say "force" never clears a force-push to a
      shared branch, and a request naming one branch never clears another.
- [ ] Only the person's own prompt counts, for that turn, as now.
- [ ] The hold's message asks for a plain request and requires no exact
      phrase.
- [ ] The contract, the adapter README and the scenarios state the new
      reading, with holding, clearing and near-miss cases.
- [ ] `code-security-review`'s result is recorded in this ticket.
- [ ] The three repo checks and the conformance runner pass.

## Expected Proof

- Core unit tests and conformance scenarios for every prompt above, a replay
  of the 2026-12-21 message, and the repo checks.

## Blocked By

- None

## Scope Exclusions

- Removing the hold, or letting an agent push to a protected branch unasked.
- Clearing the hold on a bare "yes" to the agent's question, or on a dialog
  answer: neither names a push in the person's own words.
- Which branches count as protected.
