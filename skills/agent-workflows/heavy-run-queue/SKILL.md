---
name: heavy-run-queue
description: Use when the user asks who is running heavy tests, whose turn it is, who is next in line, or whether the queue is stuck. Not for starting a run.
metadata:
  goated-category: agent-workflows
---

# Heavy-Run Queue

## Purpose

Tell the user, in plain words, who holds the turn for heavy runs on this
computer and who waits. It only looks: it takes no turn and changes nothing.

A **turn command** goes in front of a heavy command, such as a whole test
suite, so that sessions on one computer run them one at a time. Its **status
view** shows the queue without running anything.

Use it only when the user asks. An agent told that it is not its turn follows
its own instructions instead, usually by running its command again.

## Inputs

- The user's question.
- The turn command that the user's instructions name.

## Dependencies

Hard: None.

Soft: a turn command, named in the user's instructions, that has a status view.

Fallback: without one, run nothing and say so, as step 1 describes.

## Workflow

1. **Find the turn command in your instructions.** Look only in the
   instructions this session already has. If the user's own and the project's
   name different commands, use the user's.
   - If none is named, stop here and run nothing. Say that your instructions
     name no turn command, so there is no queue you can look at, and that one
     must be installed and named there first. Do not search the computer for
     one, even if you know of a likely place.

2. **Run its status view, once.** This is the same command without the part
   that runs a check: leave out the separator, such as `--`, and everything
   after it. For `<turn command> -- <command>`, run `<turn command>` alone.
   - Keep the program, path and quotes exactly as the instructions give them.
   - If the instructions describe another way to see the queue, use that.
   - If you cannot tell which part to leave out, run nothing. Show the user
     the command you found and ask how to see its queue.

3. **Read the result as it is.**
   - The queue could not be read: who waits is unknown, even if the output
     also shows an empty line. Still pass on whether the turn is free or held,
     if it says so.
   - The turn is held, but not by whom: say exactly that. Do not guess.
   - Someone is away: they stopped waiting for now and keep their place for a
     while. They are still in the line.
   - The turn is free while someone waits: the first in line may be about to
     start, or away.
   - The command failed: give its error. Do not report a free turn.

4. **Answer**, as the output contract says. If the user thinks something is
   stuck, or the output gives a reason to, add what they can do:
   - Look at the session that holds the turn, by the name shown. A long run is
     not a stuck one, so check there whether it still makes progress.
   - If it hangs, stop it there. Its owner decides that, not this skill.
   - For a queue that cannot be read, follow the turn command's own
     instructions for a reset.

## Output Contract

A few plain sentences or a short list, not the raw output:

- **The turn**: free, or who holds it and since when.
- **The line**: who waits, in order, each with since when, and who is away with
  a place kept. Say so if nobody waits, or if this is unknown.
- **Next step**: only when something looks stuck or could not be read.
- **Its limit**: one short sentence that this shows the queue only, and is not
  proof that any test ran or passed.

## Delegation

None. It is one command, so the main agent runs it.

## Guardrails

- Run the status view only. Never start a check through the turn command, not
  even a harmless one to see what happens: that takes a turn.
- Never edit or delete a queue or lock file, end a process, or tell another
  session to stop, even when the turn looks stuck. Give the user the next step
  instead.
- Do not count the status view as a check of your own work, even if a tool or
  hook does.
