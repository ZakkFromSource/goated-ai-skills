# Maintain Pass

Read this for maintain mode. The unit of coverage is the feature: every mapped
feature gets a source read and at least one live drive. Not every sentence
needs its own proof.

## Contents

- [1. Find The Harness](#1-find-the-harness)
- [2. Check The Index](#2-check-the-index)
- [3. Read Source, One Reader Per Feature](#3-read-source-one-reader-per-feature)
- [4. Drive Every Feature Live](#4-drive-every-feature-live)
- [5. Sort Each Mismatch](#5-sort-each-mismatch)
- [6. Ship Or Stop](#6-ship-or-stop)

## 1. Find The Harness

Look for a skill with launch and drive sections and a feature map in
`.agents/skills/`, in any place the project names for its skills, and in
agents' own project folders, such as `.claude/skills/`, `.cursor/skills/`,
`.gemini/skills/`, `.github/skills/`, or `.opencode/skills/`. A skill that only
sends you to another `SKILL.md` is a pointer: follow it to the harness.

- **None:** stop and offer create mode.
- **Several:** ask which one is right. Do not merge or delete one unasked.
- **In the shared folder, or a place the user or project chose:** continue. If
  the agent in use does not look there and has no pointer, add the one in
  [Where It Goes](harness-template.md#where-it-goes).
- **Only in one agent's own folder:** offer to move it, as below. Ask before
  the live pass, so that one pass proves the move too; if nobody can answer,
  put the offer at the top of the report. If the user says no, maintain it
  where it is; never write a second harness.

### Move It To The Shared Folder

1. Check that the new place will be tracked, as in
   [Where It Goes](harness-template.md#where-it-goes), and holds nothing yet.
2. Move the whole folder to `.agents/skills/`, with `git mv` when Git tracks
   it, so that no copy stays behind.
3. Fix the old path inside the harness: commands, feature files, helper
   scripts, and any helper that finds the project root by its own depth.
   Replace frontmatter, variables, and tool names that only one agent knows.
4. Put a pointer in the old folder if its agent does not read the shared one.
5. Search the rest of the project for the old path, such as instructions,
   docs, and CI. List what you find, and change it only if the user agrees.
6. Do the rest of this pass from the new place. The move is proven when the
   live pass has run from the new paths; until then, report it as unproven.

## 2. Check The Index

Compare the index with the feature files. Fix missing, extra, duplicate, or
dead entries. If there is a pointer, check that its `name` and `description`
match the harness's and that it holds no steps of its own.

## 3. Read Source, One Reader Per Feature

Use one read-only reader per feature file, in parallel when subagents are
available and allowed, else one at a time. Give each this brief:

> From source, explain how a user reaches and uses <feature>, starting from
> <feature file>. Do not run the app or edit files. Return: a short summary,
> source entry points, likely drift with `path:line` or "none", one recipe for
> checking it live, and a status: `DONE`, `DONE_WITH_CONCERNS`,
> `NEEDS_CONTEXT`, or `BLOCKED`.

Then:

- confirm that every feature file has a result, and check each cited drift;
- on `NEEDS_CONTEXT` or `BLOCKED`, supply what is missing or read that feature
  yourself;
- combine recipes that share an app state;
- look through recent changes for user-facing features missing from the map,
  naming a source path for each before adding it.

## 4. Drive Every Feature Live

Do this even when the source looks clean. Follow the harness's own launch
model: one instance driven in series, or a fresh session per drive for
short-lived commands.

First compare the harness with
[Stop What You Started](driving-and-isolation.md#stop-what-you-started) and,
when it sends real input,
[Shared Mouse, Keyboard, And Screen](driving-and-isolation.md#shared-mouse-keyboard-and-screen).
A missing rule is a harness gap: correct it before driving.

- Run the health check before the first drive, on each new session, and after
  any failed drive. If the app looks stuck while the check passes, return to a
  known state or relaunch.
- If the health check fails because the harness is out of date, correct it and
  retry once before reporting `blocked`.
- A correction to the harness makes earlier drives through the corrected part
  stale. Drive those features again with the final version.
- After each cleanup, check that earlier evidence is still at its location.
- Remove what a failed attempt left behind before the next one, but keep its
  evidence.
- A feature is `unreachable` only with a named prerequisite, such as an
  account, licence, or operating system, and the route tried. If the map does
  not mention that prerequisite, add it.

## 5. Sort Each Mismatch

| What you saw | Kind | Action |
| --- | --- | --- |
| The app works as intended; the map says otherwise | Map drift | Correct the map |
| The app works by hand; the harness cannot drive it | Harness gap | Correct the harness, then drive it again |
| The app does not do what it is meant to | Broken behavior | Report it with evidence; leave the map as it was |
| You cannot tell which is intended | Open question | Look for the change that did it, in history, specs, or tests; else ask |

Editing the map to match a broken app removes the only record of what should
happen.

## 6. Ship Or Stop

Tear down after the last drive, including repeat drives, and confirm that
evidence remains and nothing is left running. Reread every changed file.

- `clean`: every feature had a source read and a live drive, or is recorded as
  unreachable, and nothing needed correcting. Change nothing.
- `changed`: ship one set of corrections, each backed by this pass. A
  correction without live proof is reported, not shipped.
- `blocked`: coverage could not finish. Say what blocked it and which features
  were not covered.

Any outcome can also carry broken behavior; list it first.

Keep run notes in a scratch location, out of version control.
