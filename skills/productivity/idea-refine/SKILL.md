---
name: idea-refine
description: Use when the user wants to brainstorm, ideate, widen, or compare options for a rough idea before a spec, or asks to refine an idea into a few distinct directions to choose from.
metadata:
  goated-category: productivity
---

# Idea Refine

## Purpose

Widen a rough idea into distinct options, then narrow them to one direction
the user chooses, before a spec fixes the shape of the work.

The result is a one-page brief in the conversation: the problem, the chosen
direction, the assumptions to test, and what the work will not do. It feeds
`write-a-spec` when the user wants a durable contract.

This skill is for opening options. Use `grill-me` instead to challenge one
idea or decision the user has already chosen, and `grill-with-docs` when
project docs, code, or standards must answer the questions.

## Inputs

- The user's idea, problem, or rough goal, and any notes they share.
- Constraints they state: audience, time, budget, technology, appetite for
  risk.
- When the idea lives in a project: the smallest relevant source, docs, or
  prior art that constrains or enables it.

## Dependencies

Hard: None.

Soft:
- `write-a-spec` when the user wants the brief turned into a spec
- `grill-me` when the user has already chosen and wants it challenged
- `grill-with-docs` when project evidence must settle the open questions
- `prototype` when one cheap experiment would separate two directions

Fallback: Without companion skills, end with the brief in the conversation and
name the next step the user can take.

## Workflow

1. **Frame the problem.**
   - Restate the idea as one "how might we" problem: a desired outcome, for a
     specific person, under a named constraint. Keep any solution out of it.
   - When the user is anchored on one solution, offer a second framing of the
     same problem so they can see the choice.
   - Done when the user accepts a framing or corrects it.

2. **Ask three to five sharpening questions, no more.**
   - Cover who it is for, what success looks like, the real constraints, what
     was tried before, and why now. Skip any the conversation already answers.
   - Ask them as one numbered round. A question form may collect the answers,
     but each question still says what it decides.
   - Do not generate variations until you know who it is for and what success
     looks like. If the user declines to answer, state your assumption for
     each and label it provisional.
   - In a project, read the smallest relevant evidence before asking, and
     never ask the user for a fact the source shows.

3. **Generate five to eight variations through named lenses.**
   - Pick the lenses that fit the idea, not all of them: inversion, constraint
     removal, simplification, audience shift, combination with a nearby idea,
     a much larger scale, and how an expert in the field would see it.
   - Give each variation its lens, one or two sentences, and the reason it is
     worth considering. Fewer considered variations beat many shallow ones.
   - In a project, ground variations in what exists and name the files or
     patterns that make one easier or harder.
   - Read [Lenses And Framings](references/lenses-and-framings.md) when the
     variations come out as small tweaks of one idea, or a lens needs
     prompting questions.
   - Done when the user says which variations interest them, pushes back, or
     asks you to choose.

4. **Cluster and test two or three directions.**
   - Group the variations the user reacted to into two or three directions
     that differ in kind, not only in degree.
   - Test each direction for user value (a painkiller for a frequent, felt
     problem, or a vitamin that is merely nice), feasibility (the hardest part
     and the smallest team and time that could try it), and difference (what it
     does that the current workaround does not).
   - Read [Direction Tests](references/direction-tests.md) when choosing
     between close directions, or when a test needs its questions and red
     flags.
   - Say plainly when a direction is weak and why. Agreement is not the goal.

5. **Name assumptions and kill conditions.**
   - For each direction, list what must be true for it to work, how the user
     could check it cheaply, and the finding that would kill it.
   - Name what the direction deliberately ignores for now and why that is
     acceptable.
   - Done when every surviving direction has at least one testable assumption
     and one kill condition.

6. **Let the user choose, then write the brief.**
   - Recommend one direction with its main tradeoff, and let the user choose.
     A recommendation is not their decision.
   - Write the brief in the conversation, using the Output Contract shape.
   - Save it as a file only when the user asks, in the location they name or
     the project's own convention for such notes. Never create a fixed ideas
     folder by default.

7. **Hand off.**
   - When the user wants a spec, pass the brief to `write-a-spec`: the problem
     becomes its problem statement, the Not Doing list its non-goals, the
     assumptions its risks or open questions.
   - When one cheap experiment would settle an assumption, recommend
     `prototype` with the question it must answer.
   - Otherwise stop with the brief and the next step.

## Output Contract

The final brief, in the reply, about one page:

```markdown
## Idea Brief: <short name>

- Problem: How might we <outcome> for <person> without <constraint>?
- For: <specific person or group>; Success: <observable outcome>

### Chosen Direction

<the direction the user chose, why, and its main tradeoff; two short paragraphs at most>

### Assumptions To Test

| Assumption | Cheap check | Kills the direction if |
| --- | --- | --- |

### Smallest First Version

<the least that tests the riskiest assumption: what is in, what is out>

### Not Doing

- <option or feature left out> - <why>

### Open Questions

- <question to answer before building>

Next: <write-a-spec | prototype | stop here>
```

The Not Doing list is required; it is where the tradeoffs become explicit.

In integrated use, report the brief and the chosen next step as a delta to the
shared envelope; do not add a second task closeout.

## Delegation

Main owns the framing, the questions, the recommendation, and the brief.
Delegate only bounded work: drafting variations for one lens, scanning a
project for prior art that bears on the idea, or stress-testing one direction.
Delegates return their inputs, the variations or findings, assumptions, and
uncertainty, not a choice. Without delegation, run the same steps in order.

## Guardrails

- Keep the brief in the conversation unless the user asks for a file.
- Treat the user's choice of direction as theirs; label your own preference
  as a recommendation.
- Stay between five and eight variations, each with a lens and a reason.
- Do not skip assumptions and kill conditions to reach the brief sooner; an
  untested assumption is the usual way a good-looking idea fails.
- Push back on weak value, needless complexity, or a "for everyone" audience
  with a specific reason, kindly.
- Do not start a spec, plan, or code before the user chooses a direction and
  asks for that next step.

## References

- [Lenses And Framings](references/lenses-and-framings.md) - read when
  variations come out as small tweaks of one idea, or a lens needs prompting
  questions.
- [Direction Tests](references/direction-tests.md) - read when choosing
  between close directions, or when a value, feasibility, or difference test
  needs its questions and red flags.
