# In-Flight Mode

Read when the target is a decision, plan, or claim made before there is code
to run: an interface choice, a migration plan, "this is thread-safe", "this
matches the spec". It replaces steps 3 to 5 of the skill's workflow. Use it
for non-trivial decisions only: branching logic, a module or service boundary,
a property the compiler cannot check, or an effect that cannot be undone. A
rename or a one-line change with obvious correctness does not need it.

## The Cycle

1. **Claim.** Write down, for yourself, the decision and why it matters in two
   or three lines. If it does not fit, it is not yet a decision; settle it
   first. The reviewer never sees this claim.
2. **Extract.** Cut the smallest unit a reviewer can hold in one read: the
   function or diff hunk, or the proposal in three to five sentences, plus the
   contract it must satisfy. Strip your reasoning, but keep any caller, guard,
   or test that contradicts the claim. A unit too large to read at once is
   split before review.
3. **Doubt.** Brief the reviewer from [Reviewer Brief](reviewer-brief.md) with
   `Mode: in-flight`, the contract, and the artifact. Where a finding is about
   existing code, the reviewer still proves it with a probe. For a claim about
   behavior, a failing test written first, the RED step of `tdd`, is the doubt
   step: it disproves or survives the claim by itself, and no reviewer is
   needed for that claim.
4. **Reconcile.** Reread the artifact against each finding yourself, then
   classify it in this order; the first class that fits wins:
   1. **Contract misread**: the reviewer flagged it because the contract was
      unclear or incomplete. Fix the contract, and classify the finding again
      next cycle.
   2. **Valid and actionable**: a real problem that needs the artifact
      changed. Change it, and run another cycle.
   3. **Valid trade-off**: real, but fixing it costs more than accepting it.
      Write the trade-off down where the user will see it.
   4. **Noise**: correct under context the reviewer lacked. Note it, and ask
      whether adding that context to the contract would have prevented it.
5. **Stop.** Stop when a cycle returns only trivial or already-classified
   findings, when the user says to proceed, or after three cycles. After
   three cycles with real findings still coming, stop and escalate to the
   user: the artifact may not be ready, or may need splitting. Never lift the
   bound.

## Red Flags

- **Doubt theater.** Two or more cycles in which the reviewer raised real
  findings and none was classified valid and actionable. Flag it in the
  report and escalate; you are validating, not doubting.
- The claim or your reasoning reached the reviewer.
- A finding was accepted or dismissed without rereading the artifact.
- The same unchanged artifact was sent for another cycle.

## A Second Model

A reviewer on a different model can catch blind spots a single model shares
with itself. Use one only when the user has configured it, and ask the user
before each run: the artifact, the brief, and the command change between
runs, so one yes does not cover the next. Send only the contract, the
artifact, and the brief, never session context or the claim, and run the tool
read-only. When the user declines, or the run cannot ask, say in the report
that the review used one model.

## Report

Use the skill's Output Contract with `Mode: in-flight`, and in place of
Verified Findings list each finding with its class, the artifact text it was
checked against, and the action taken. Add:

- Cycles: <count> of 3, and why the loop stopped.
- Second model: <used, with consent | declined | not configured | not asked: non-interactive>.
- Doubt theater: <none | flagged, with the cycles>.
