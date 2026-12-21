# Decision Log

Read this before writing the first row of a decision log, and again before
handing back work that kept one. The log is optional. Keep one for long,
multi-phase, or unattended work that a person will review after stepping
away, so they can see what was decided, why, and where the proof is. Skip it
for short work the handoff alone explains.

## Where It Lives

The log is session state, never a tracked file.

- Default: `.local/goated/decision-logs/<effort-slug>.tsv` in the target
  project, only after the same ignore check the handoff uses, such as
  `git check-ignore .local/`.
- Fallback: `<os-temp>/goated-handoffs/<project-name>/<effort-slug>-decisions.tsv`
  when `.local/` is not safely ignored or the project should not be
  modified. Resolve OS temp and `<project-name>` as the handoff does.
- Never write it under a tracked path. If a reviewer needs the trail, the
  handoff points to the log's absolute path; the user decides whether to
  promote a copy.

## Format

One tab-separated file with this header row, then one row per decision:

```
ts	run	phase	decision	why	evidence	result
```

- `ts`: an ISO 8601 UTC timestamp.
- `run`: a label for the run that wrote the row, such as a session or
  agent id. A run is one agent conversation, including its later turns; a
  pickup, a replacement agent, or a new chat is a new run.
- `phase`: the phase or workstream, or `start` (below).
- `decision`: what was chosen or done, in one plain line.
- `why`: the reason, in plain words.
- `evidence`: a pointer that proves it, such as a commit hash, `file:line`,
  a command and its exit status, or an artifact path. Never a paragraph.
- `result`: the outcome, such as `tests pass`, `reverted`, `open`, or
  `inconclusive`.

Keep each cell on one line: replace tabs and newlines with spaces. Prefix a
cell that starts with `=`, `+`, `-`, or `@` with a single quote, so a
spreadsheet does not run it. Keep credentials, private data, and client data
out of every cell.

## Rules

- **Log decision points and checkpoints, not every action.** A fork chosen, a unit finished with its
  check result, a pivot or revert with its trigger, a blocker found. For a
  loop, one row per iteration. Skip the trivial.
- **Append only.** Never edit or delete a row. A wrong call gets a new row
  that names the `ts` of the row it supersedes and says what is true.
- **Start rows.** A run's first row in a log that already has rows has
  phase `start`, and so does its first row after another run's `start` row.
  A run that returns to the log in a later turn first reads the last rows to
  see whether another run wrote since. A `start` row's `decision` names the
  `ts` range of the rows before it that this run did not write. Use `start`
  for nothing else.

## Audit Before Handback

Before handing work back, check that the log tells the truth. Walk this
run's rows, from each of its `start` rows (or the first row, if this run
created the log) to the next `start` row of another run, against what
happened: the conversation, commits, command output, and changed files.

- Each row maps to a real decision or action.
- Each evidence pointer resolves and shows what the row claims.
- A fork, pivot, or abandoned approach that shaped the work but has no row
  is a gap: add a row for it.

Correct the log by appending, never by editing. When a row is wrong or
records nothing real, add a row that supersedes it with what happened and a
pointer that resolves. Rows from other runs are outside this audit unless
this run's own work shows one is wrong; supersede that one the same way.

## In The Handoff

List the log's absolute path in Important References, say whether the audit
ran and what it added, and point to rows instead of copying them.
