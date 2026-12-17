# Habit Mining

Read this before mining the current project's history.

## Slicing

- Use only the current project's history, at the location the adapter or the
  user supplied.
- Split it into at least two slices that do not overlap. Prefer slices by
  time, such as one per week over the last two to four weeks, so a habit
  seen in two slices held over time.
- Give each slice enough material to show a pattern. With too little history
  for two slices, draft only from the user's answers and say so.
- In update mode, slice only history newer than the last change to the
  config or notes.

## Signals

Look for these in each slice. Each maps to a destination.

| Signal | Example evidence | Destination |
| --- | --- | --- |
| Approval habits | The user approves pushes of feature branches without comment, or always stops before a push | Config: tier question, `push_guard` |
| Protected work | The user refuses changes to a release branch | Config: `protected_branches` |
| External actions | The user lets the agent open pull requests, post comments, or update tickets | Config: `grants`, asked, never inferred |
| Model choice | The user runs one model for long unattended work and another for quick checks | Config: tier question for each model |
| Reply style | Corrections about length, tone, or format | Memory note |
| Verification posture | What "done" means: tests, a live check, a reviewer | Memory note |
| Delegation habits | Subagent use, parallel work, reviewers | Memory note |
| Process habits | Worktrees, commit style, when to ask | Memory note, or a project convention |

A habit that every contributor to the project should follow is a project
convention, not a personal one: route it to `project-standards-calibration`.

## Candidate Record

Keep one record per candidate, per slice:

```markdown
- Habit: <one operational sentence>
- Slice: <slice id and date range>
- Evidence: <session date and kind of moment, such as "correction after a long reply">
- Contradicted: <slice id, or none>
```

Evidence points to a moment; it never quotes a private passage, a secret, or
another person's details.

## Cross-Check

- Kept: seen in two or more slices, not contradicted.
- Asked: seen in two or more slices but contradicted in another.
- Dropped: seen in one slice only. List it as dropped in the report.

Example: "prefers tables when comparing options" appears in slices 1 and 3,
so it is kept as a memory note. "Wants the agent to merge its own pull
requests" appears once, in slice 2, so it is dropped, and the draft grants
nothing for it.
