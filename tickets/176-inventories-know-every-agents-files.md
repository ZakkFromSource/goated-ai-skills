# Ticket 176: Inventories Leave Agent Folders Out And Know Every Agent's Files

## Parent Spec

None. Found by the agent-neutrality check of 2026-12-22, which the
maintainer asked for.

## Type

AFK.

## What To Build

Three read-only scripts list what a project holds: `inventory_sources.py`
(`context-matrix-map`), `detect_commands.py`
(`project-standards-calibration`) and `inventory_docs.py`
(`documentation-cleanup`). They misread agent files in two ways.

**They read agents' folders as the project's own.** An agent may keep skills,
settings and whole working copies of the project inside it, such as
`.claude/worktrees/<name>/`. On this repo at `7d9566a`, with two such copies,
the three scripts printed 311, 172 and 265 lines from `.claude/`. In a
scratch project, `.agents` and `.claude` were listed as source roots, and a
Makefile in a working copy gave a second `make test`. Shared skills in
`.agents/skills/` (Ticket 175) would add more.

**The docs inventory knows two agents' instruction files.** `AGENTS.md` and
`CLAUDE.md` are marked `ai-facing guide`. `.github/copilot-instructions.md`,
which the skill's own taxonomy names, came out as `unknown`. A root
`GEMINI.md` and the rules under `.cursor/rules/` were not listed at all.

Change the scripts so that:

- files in an agent's folder, or in a second working copy of the project
  inside it, never count as the project's source, tests, commands, config or
  docs;
- the docs inventory lists the instruction files of the common agents, and
  marks each `ai-facing guide`, including those that sit in an agent's
  folder;
- the known folders and files are data in one place per script, so adding an
  agent is one entry. Each skill stays self-contained, so the scripts don't
  share a module.

`.github/` and CI folders keep counting as they do today. A Git submodule is
part of the project and keeps counting too.

## Recommended First Reads

- The three scripts, their `SKIPPED_DIR_NAMES`, and `ROOT_DOC_NAMES` and
  `role_hints` in the docs one.
- `skills/engineering/documentation-cleanup/references/doc-role-taxonomy.md`.
- The golden cases under `stack/fixtures/scripts/` for each script.
- `skills/README.md`, Script Steps.

## Acceptance Criteria

- [ ] With an agent folder holding a skill's script, and a working copy with
      its own source, Makefile and docs, none of the three scripts lists
      them.
- [ ] `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`,
      `.github/copilot-instructions.md` and a file under `.cursor/rules/`
      are listed as `ai-facing guide`. Each name was checked against that
      agent's own documentation.
- [ ] A submodule and the existing CI sources still count.
- [ ] New golden cases cover each point and were seen failing first. An
      existing case changes only with the reason given here.
- [ ] Any reading limit is in the script's docstring and in this ticket.
- [ ] The enforcement decision is recorded here (expected: advisory, as
      Ticket 156 recorded it).
- [ ] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- The golden cases, and the three scripts run on a checkout that holds a
  working copy under an agent's folder.

## Blocked By

- `tickets/163-more-command-sources.md`
- `tickets/164-wider-source-inventory.md`

## Scope Exclusions

- Reading `.gitignore`.
- Judging what an instruction file says.
- This repo's own validator and its folder list.
