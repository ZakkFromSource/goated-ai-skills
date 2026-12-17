# Pause Safely

Read this when the `autonomous` approval mode is active and the run must
stop cleanly: the user asks for a pause, the session is near its context or
time limit, or the run waits on an event it cannot wake for. The goal is a
clean stop that a fresh agent can resume from.

Pause only on an explicit request or a real limit. "Keep going", "don't
stop", or "I'm away, carry on" means do not pause.

## Steps

1. **Stop at a safe boundary.** Finish the current small step, or back out
   of it. Start nothing new. Stop any agents or background tasks the run
   started, or record each one that must keep running and why.
2. **Take no irreversible action to pause.** Pausing opens no pull request,
   pushes nothing new, merges nothing, and sends no message. A branch that
   was already pushed stays as it is.
3. **Make the work durable.** Commit uncommitted edits locally as one clear
   work-in-progress commit on the current branch, so nothing is lost. Never
   commit to a protected branch: when the run is on one, leave the edits
   uncommitted and list them. If the tree is broken, say so in one line of
   the commit message.
4. **Write the resume note outside the conversation.** Use this skill's
   storage rules and template. Capture the goal and exit condition, what the
   run was doing, progress and what is verified, the current state, the next
   steps, the key files, and the traps. Point to an existing run trail
   instead of copying it.

## Report

Report where the run stopped, what is on disk and what was only in the
conversation (paths, no pasted diffs), the commits made and whether the tree
is clean, the resume note's absolute path, and the first action on resume.
This is a pause, not a completion claim.
