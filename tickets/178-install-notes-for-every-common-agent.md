# Ticket 178: Install Notes Say Where Each Agent Looks

## Parent Spec

None. Found by the agent-neutrality check of 2026-12-22, which the
maintainer asked for.

## Type

AFK.

## What To Build

`docs/install.md` gives exact skill folders for Claude Code only. The Codex,
Hermes and OpenCode sections say to use "the configured skills directory" or
similar, and Cursor, Gemini CLI and GitHub Copilot have no section. A reader
on any of those has to find the folder themselves, although most now share
one.

- Add one table: each common agent, the project folder and the home folder
  it reads skills from, and whether it reads the shared `.agents/skills/`.
  Give the date it was checked and a link to each agent's own docs.
- Say in one short paragraph that one copy in the shared folder serves every
  agent that reads it, which agents need their own copy or setting, and what
  happens where an agent finds the same skill twice.
- Shorten the per-agent sections to what the table can't say. Keep the notes
  Ticket 173 adds.
- `agent-instructions-integrator` names Codex, Claude Code, Hermes and
  OpenCode, then a generic route. Make clear that the generic route covers
  any other agent that reads `AGENTS.md`, without adding a rule per agent.

## Recommended First Reads

- `docs/install.md`, from Codex Notes to OpenCode Notes.
- `tools/README.md`, the layout table, since `flat` copies go to one of
  these folders.
- `skills/agent-workflows/agent-instructions-integrator/SKILL.md`, steps 2
  and 3.
- `tickets/175-project-skills-go-where-every-agent-looks.md`, for the same
  facts about project folders.

## Acceptance Criteria

- [ ] The table covers Claude Code, Codex, Cursor, Gemini CLI, GitHub
      Copilot, OpenCode and Hermes, each row checked against that agent's
      own documentation on the day of the change.
- [ ] A fact the documentation doesn't settle is marked unverified, not
      guessed.
- [ ] No install step is lost, and Ticket 173's notes remain.
- [ ] `agent-instructions-integrator` still picks the instruction file from
      evidence, and names no agent as the default.
- [ ] The hook decision is recorded here (expected: none).
- [ ] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- The linked documentation for each row, and the validator.

## Blocked By

- `tickets/173-descriptions-use-the-words-people-use.md`
- `tickets/175-project-skills-go-where-every-agent-looks.md`

## Scope Exclusions

- Testing the skills in every agent.
- Installer scripts, and new enforcement adapters.
