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

- [x] Every prompt in the table behaves as its Wanted column says.
- [x] These still hold: "Should we push main to origin?", "Did you push to
      main?", "don't push to main", "what happens if I push to main?",
      "Before you push to main, run the tests", and a push phrase in quoted
      or pasted text.
- [x] A request that doesn't say "force" never clears a force-push to a
      shared branch, and a request naming one branch never clears another.
- [x] Only the person's own prompt counts, for that turn, as now.
- [x] The hold's message asks for a plain request and requires no exact
      phrase.
- [x] The contract, the adapter README and the scenarios state the new
      reading, with holding, clearing and near-miss cases.
- [x] `code-security-review`'s result is recorded in this ticket.
- [x] The three repo checks and the conformance runner pass.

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

## Hook Support

Decision: keep the strict `hard-limit` gate and widen how its override is
read, in the shared core. The reader is a new module,
`adapters/core/goated_core/push_requests.py`: it takes the person's typed
text and returns what each request names, and knows no checkout, harness or
tool. `pushes.py` settles those names against the checkout's branches and
remotes. No gate, notice, closeout item, registry reference signal or
usage-log entry is added, and no event changes. The conformance scenarios
gain one setup key, `stay_on_base`, so that a request naming no branch can be
tested with the protected branch checked out. The skill-usage mod's text
fixture is regenerated for the new hold message.

## Evidence

`bf124de` was replaced, not built on. It loosens the old phrase pattern, and
against the attack prompts written here it let through 99 of 185 unwanted
pushes (`main` let through 94, this change none).

- **The table and the 2026-12-21 message:** `PlainRequestTests` in
  `tests/test_core_pushes.py`, and the scenarios in
  `stack/fixtures/enforcement/pushes.yaml`, which run through the core, the
  Claude Code adapter and `scripts/run_conformance.py`.
- **Near misses:** questions, conditions, negations, reports, shown text,
  retractions, another branch or remote, and requests without "force" are
  tested in the same two places.
- **Failing first:** the new tests failed before the change (68 subtests),
  both on wanted requests refused and on unwanted ones let through, such as
  "The last push to main broke CI." Leaks found later by attack each got a
  failing test before the fix.
- **One turn, the person's prompt only:** unchanged code path; the existing
  turn and subagent tests still pass. A saved request without the new `to`
  field still loads.
- **Checks:** the full suite, one process per module, ran 1,729 tests in 63
  modules. Only `test_script_golden.py` failed, because that run had no
  `ast-grep` on its PATH; rerun with it, the module passes. Two later edits,
  line wrapping in the reader and a timing test moved to CPU time, were
  followed by reruns of the push, enforcement and adapter modules.
  `validate_skills.py`, `compare_v1_v2_context.py` and the conformance runner
  pass.

## Security Review

Static review gate against `51af9e1`; not a full audit.

- Trust path: the person's typed prompt, read by `push_requests`, saved as
  the turn's overrides, then `pushes.check`, which lets a push to a protected
  or shared branch through. Agent output, tool results and dialog answers
  still never reach the reader.
- Guards: wording the reader cannot place is no request; a request lasts one
  turn; a named branch or configured remote clears no other; a force-push
  needs "force" and the branch's name; each sentence's length is bounded, so
  a long prompt cannot stall the hook.
- An independent review of `3148d47` found that this section was wrong to
  call retractions fixed. A request still cleared main when the next words
  sent it elsewhere ("push it, but not to main") or a later sentence took it
  back ("Forget that", "Ask me first though"). Both are fixed, with tests and
  scenarios. No finding from that review is open.
- Residual risk: ordinary language is ambiguous, so some wording is misread.
  The limits are listed below.
- A request is matched to the branch pushed to, not to the commits pushed.

## Review Fixes

Changes after the review of `3148d47`; the design is unchanged.

- **Narrowing:** words right after a request that limit it or send it
  elsewhere mean it is not read as a request.
- **Taking back and putting off:** one table is read at the start of every
  later clause and sentence. Words about the next task ("Hold off on ticket
  170") leave the request standing.
- **Everyday wording:** the word lists take "thanks", "pls", "lgtm", "can u",
  "make sure to", "go ahead with the", smileys and one-line numbered lists.
- **Hold message:** when a request is held again, the agent says it was not
  understood and offers the example wording.
- **Speed:** a curly quote left open now runs to the end of its line, rather
  than being capped at a length, because a cap would let a push inside a long
  quote count. The timing test covers 80,000 of each curly quote.

The maintainer decided the wording that was open: "push what we have",
"don't bother with a PR, just push to main" and "push to main if you dare"
clear; "I want to push main" and "push to main. Is that ok?" stay held.

Against the reviewer's two prompt lists, unwanted prompts that clear fell
from 110 to 66 of 307, and ordinary ones that stay held from 72 to 50 of 219.

Known limits that remain:

- **Clears, though nobody asked:** text pasted with no quotes, fence or
  indent, such as log lines and commit messages; reported speech ("Per the
  docs, push to main"); titles, examples and plans ("For example, push to
  main.", "My next step: push to main"); steps joined to a noun ("Fix the
  merge and push to main"); a wait on someone else ("push to main once Dana
  signs off"); "Create a new branch and push it" with main still checked out;
  "push it, just leave main alone"; "push to main. Hmm, maybe not."
- **Held, though asked:** "time to push to main", "we can push to main now",
  "you forgot to push main", "git push origin main", "commit & push",
  "looks good push it", "would you mind pushing main?", "push to main and wait
  for my next message" and "push it to main, not feature". Some of these
  cleared at `51af9e1`.
- A sentence with more than 1,500 characters on one side of the push is not
  read.

Only the push, enforcement-contract, enforcement-scenario, conformance,
rule-purity and mod-fixture tests, the conformance runner and
`validate_skills.py` were rerun after these fixes, and pass. The full suite
is left to the merge.
