# Bakeoff

Read this when one attempt could lock in the wrong shape and two or more
designs of the same module or interface are worth the cost. A bakeoff
produces several candidates for the same task, picks one as the base, and
grafts the strongest parts of the others into it by hand.

Run one only when the choice has at least two plausible shapes and a wrong
pick is costly to undo. Skip it when evidence already settles the choice, or
when one attempt and a review cost less.

## Steps

1. **Frame.** State the artifact every candidate produces and the question
   it answers. Every candidate gets the same task, grounding, and
   constraints: the task text is the contract.
2. **Write the rubric first.** Before any candidate starts, write three to
   six concrete criteria you can grade on this task, such as "callers need
   no knowledge of retry order". Keep the rubric out of every candidate's
   brief and context, so candidates solve the task and not the rubric.
   Record it where the picker reads it later: the work envelope or the
   verdict notes.
3. **Produce the candidates.** Give each its own output location. With
   subagents, start each from the same brief. With one agent, produce them
   in turn: finish each before starting the next, and do not revise an
   earlier one while writing a later one. Each candidate ends with a short
   rationale naming the options it considered and rejected. If a candidate
   produces nothing, go on with the rest and note the dropout; with fewer
   than two left, there is no bakeoff.
4. **Read every candidate whole, then judge the spread.**
   - **Converge:** the candidates reach the same shape. The agreement
     confirms it; take that shape, and graft only if a candidate adds a
     clear improvement.
   - **Diverge wildly:** the candidates disagree on the basic shape, such as
     different module splits or opposite answers to the question. The frame
     was under-specified. Do not pick a base and do not average them. Name
     the decision the frame left open, settle it from evidence or by asking
     the user, rewrite the frame, and run the bakeoff again. Record the
     reframe.
   - Differences in detail on a shared shape are not divergence; grafting
     handles them.
5. **Pick a base by the rubric.** Score each candidate criterion by
   criterion, not on overall feel. Pick the one a future maintainer could
   extend most easily without breaking its invariants. On a tie, prefer the
   smaller interface or the cleaner seam.
6. **Graft by hand.** Walk each other candidate once for the one or two
   parts worth taking. Rewrite each into the base so the result keeps one
   design and one set of names; never paste blocks across. Drop a part that
   would need a second mental model to understand.
7. **Verify the result** like any other output. If verification finds a
   problem a candidate had caught, return to step 6. If no candidate caught
   it, the frame missed it: return to step 1.

## In This Skill

- Each candidate is a blueprint draft, or the interface-level part of one,
  for the same clarified brief and evidence. Candidates stay design-only.
- The rubric grades the design: caller knowledge, depth, real seams, one
  owner per decision, and tests through the public interface.
- The chosen design goes into the blueprint. Losing shapes worth keeping go
  under deferred alternatives, and a bakeoff that leaves several viable
  interface designs is an RFC or ADR trigger.

## Report

Add to the blueprint's source evidence: the rubric, the candidates and any
dropout, the spread (converged, diverged and reframed, or neither), the base
with its rubric scores, each graft with its source candidate, the parts
rejected and why, and the verification result.
