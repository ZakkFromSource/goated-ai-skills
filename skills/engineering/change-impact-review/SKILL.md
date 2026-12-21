---
name: change-impact-review
description: Use when asked what a change could break elsewhere, for its blast radius, or before landing a small diff you do not trust, especially one that touches stored data, a wire format, a feature flag, a shared data shape, or a pinned library.
metadata:
  goated-category: engineering
---

# Change Impact Review

## Purpose

Find what a change can break outside its own diff before it lands, and prove
the one fact it is safe because of.

Listing callers is not the job; a symbol search does that in seconds. The job
is the breakage a symbol search does not show: a stored column, a payload
another service parses, a flag that turns on later, a library's internal
behavior at the pinned version, or code that now runs at a different time.

A write-up that sounds right reads the same whether or not it is true, so the
skill takes the fact the change's safety rests on as far up the evidence
ladder as is cheap, and says where it stopped.

Scope against neighbors:

- `standards-and-spec-review` checks the diff against standards and the
  originating spec. This skill looks outside the diff.
- `code-security-review` owns trust boundaries and sensitive surfaces. Hand a
  security-shaped risk to it rather than grading it here.
- `verification-before-completion` gates the final done claim. This skill
  feeds it the safety fact and its rung.
- `adversarial-review` sends independent reviewers to break a change. This
  skill is one reviewer's impact map, not a multi-reviewer review.

## Inputs

- The change: diff, branch, pull request, or described edit, with its commits.
- What the change now does differently, including behavior the diff does not
  spell out.
- Access to the repository, lockfiles, pinned dependency sources, schemas,
  migrations, and any other reader of the same data.
- Whether code can be run here: a test runner, a script interpreter, or the
  running app. If nothing can be run, the safety fact stays unproven.

## Dependencies

Hard: None.

Soft:

- `verification-before-completion`, which carries the same evidence ladder and
  turns the result into a completion claim.
- `code-security-review` for a risk that crosses a trust boundary.
- `software-design-principles` for the migration rule behind expand/contract.
- `deslop` for the write-up when it is going somewhere public.

Fallback: Without those skills, use the ladder and the remedy as stated here.
Without a way to run code, do every step but the run, and report the safety
fact as unproven with the cheapest run that would prove it.

## Workflow

1. **Read the change.** Read the diff and the symbols it adds, changes, and
   removes. Write one or two sentences on what it now does differently,
   including the part a reader of the diff would miss. Done when that
   sentence exists and names any changed data shape, format, flag, timing, or
   dependency version.

2. **Name the one fact it is safe because of.** Most changes that look risky
   are safe because of a single fact, such as "this only removes cache
   entries that are already expired" or "every reader of this column ships in
   the same deploy". Find that fact; when it holds, most risky cases clear at
   once. Spend effort here, not on a long list of maybes. If no single fact
   carries the change, say so and name the two or three that do. Done when
   the fact is written as a checkable claim.

3. **Look where a symbol search stops.** Read
   [Where A Symbol Search Stops](references/where-symbol-search-stops.md)
   for what to check on each surface the change reaches: wire formats,
   stored data, feature flags, other readers of the same bytes, pinned
   library internals (read the source at the locked version, not the docs),
   timing, and code a few hops downstream. Done when each reached surface is
   checked or recorded as unchecked.

4. **Grade each risk honestly.** For each risk, state how it breaks, where
   (`file:line` or the library's own source), how likely it is, and what it
   costs if it happens. Keep confirmed risks apart from risks checked and
   cleared. A search that finds nothing is still a result; report it. Never
   invent a caller, an API, or a line. Done when every risk is confirmed or
   cleared with its evidence.

5. **Climb the evidence ladder for the safety fact.** Take the fact as far up
   this ladder as is cheap, and report the rung it reached:

   | Rung | Meaning |
   | --- | --- |
   | stated | Asserted with no pointer. Worth nothing alone. |
   | pointed at a line | A real `file:line`, or the library's own source, that shows it. |
   | reasoned through | The failure case walked step by step and shown not to occur. |
   | run | A script or test that calls the real code and fails loudly if the fact is false, run here, with its output. |
   | reproduced in the app | The behavior observed in the running application. |

   The cheapest `run` is usually a short script that imports the library the
   app ships and calls the exact function in question. A fact below `run` is
   reported as **unproven**, whatever its rung; pointing and reasoning are
   evidence, not proof. Suspect a run that passes too easily, such as one
   with no assertion, before trusting it. Done when the fact has a rung and a
   verdict: proven (run or reproduced) or unproven. In
   `verification-before-completion`'s terms, proven is verified, and
   unproven is not verified, or inconclusive when the evidence is mixed;
   neither is a pass.

6. **Name the remedy when the fact concerns stored data or a wire format.**
   If the change is safe only when every reader and writer of a stored shape
   or a wire format moves at once, and they do not all ship together, name
   expand/contract as the remedy: add the new shape, write both, move
   existing data, switch readers, stop writing the old shape, and remove it
   last, in a later release. Each phase ships alone with a way back, and the
   destructive step comes last and alone. When every reader and writer ships
   in the same change, migrating callers in one change is enough; do not
   prescribe phases there. Done when the remedy, or the reason none is
   needed, is in the report.

7. **Pick the cheapest check before merging.** Name the smallest test,
   script, or reproduction that would catch the real bug, including any
   script written in step 5. Done when it is named with the command to run.

## Output Contract

```markdown
## Change Impact

- What it does: <the change, including the part the diff does not spell out>
- Safety fact: <the one fact> | Rung: <stated | pointed at a line | reasoned through | run | reproduced in the app> | Verdict: <proven | unproven>
- Proof: <command and output, file:line, or "none: <why it could not be run>">
- Confirmed risks:
  - <how it breaks> | <file:line> | likelihood: <low | medium | high> | cost: <what breaks> | check: <how to confirm>
- Checked and cleared:
  - <surface or risk> | <why it is fine, with evidence>
- Remedy: <expand/contract phases | one-change migration | none needed, because ...>
- Before merging: <cheapest check, with its command>
- Hand-offs: <security risk to code-security-review, claim to verification-before-completion; omit when none>
```

Omit empty lines except the safety fact, its rung, and its verdict, which are
always reported. An unproven fact is never written as safe.

## Delegation

The main agent owns the safety fact, the verdicts, and the report. It may
delegate bounded surface scans, such as "find every reader of this column" or
"read this library's source at the pinned version for this call", or writing
and running the proof script. A delegate returns paths, commands, outputs,
searches that found nothing, assumptions, and status: `DONE`,
`DONE_WITH_CONCERNS`, `NEEDS_CONTEXT`, or `BLOCKED`. On `NEEDS_CONTEXT` or
`BLOCKED`, the main agent narrows the question or records the surface as
unchecked. Rerun a delegate's proof command before reporting it as `run`.
Without delegation, scan the surfaces in sequence.

## Guardrails

- Never report a fact as proven without a run or a reproduction in this
  session; say "unproven" plainly.
- Never invent a caller, an API, a line, or a library behavior.
- Do not grade every caller a symbol search finds as a risk; grade what can
  break.
- Run proofs only against local or test data. Never run a proof that writes
  to shared or production data; name it as the check to run instead.
- Strip private names, data, and credentials from a write-up that leaves the
  session.

## References

- [Where A Symbol Search Stops](references/where-symbol-search-stops.md):
  read at step 3 for what to check on each surface, and at step 6 for the
  expand/contract phases with an example.

Sources: Pstack `blast-radius` (`cursor/plugins`, MIT, commit `4d5593e`), and
agent-skills `deprecation-and-migration` (MIT, commit e997ac5), restated in
GOATED's words.
