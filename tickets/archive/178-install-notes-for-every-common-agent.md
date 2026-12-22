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
- `tickets/archive/175-project-skills-go-where-every-agent-looks.md`, for the same
  facts about project folders.

## Acceptance Criteria

- [x] The table covers Claude Code, Codex, Cursor, Gemini CLI, GitHub
      Copilot, OpenCode and Hermes, each row checked against that agent's
      own documentation on the day of the change.
- [x] A fact the documentation doesn't settle is marked unverified, not
      guessed.
- [x] No install step is lost, and Ticket 173's notes remain.
- [x] `agent-instructions-integrator` still picks the instruction file from
      evidence, and names no agent as the default.
- [x] The hook decision is recorded here (expected: none).
- [x] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket. The
      full suite is deferred to the merge.

## Expected Proof

- The linked documentation for each row, and the validator.

## Blocked By

- `tickets/archive/173-descriptions-use-the-words-people-use.md`
- `tickets/archive/175-project-skills-go-where-every-agent-looks.md`

## Scope Exclusions

- Testing the skills in every agent.
- Installer scripts, and new enforcement adapters.

## Results

The table is in `docs/install.md`, "Where Each Agent Looks For Skills". Each
row was read from the linked docs again on 2026-12-22. No test was added: the
proof is the linked docs, and a test of the wording would only repeat the
table.

### What The Recheck Changed

Against the table in Ticket 175:

- **Cursor.** Its docs address still leads to the Grok Build docs, and that is
  now explained: [Cursor is now Grok Build](https://grok.com/news/cursor-is-now-grok-build)
  (30 November 2026) says Cursor becomes the Grok Build desktop app, and
  `cursor.com` carries the same notice. So the page is Cursor's own current
  documentation, and the row says so.
- **Grok Build Terminal UI** has its own row, because the announcement makes
  it the desktop app's companion, and it skips a project's `.agents/skills/`.
  Its docs say it reads Claude Code's skills, but not from which folders.
- **OpenCode.** `~/.config/opencode/skills/` also wins over `.agents/skills/`,
  including a project's.
- **Hermes.** Its home `~/.agents/skills/` works once added to
  `skills.external_dirs`; Hermes may then edit the skills there.
- **Codex, Claude Code, Gemini CLI and GitHub Copilot:** no change.

Added afterwards at the maintainer's request, checked the same day:

- **DeepSeek Harness** has a row. Its skill package's README gives the folders,
  their order, and the default home paths, which `DSH_HOME` and
  `DSH_AGENTS_HOME` can move.
- **Orca** (`stablyai/orca`) has a note, not a row. Its docs say it launches any
  command-line agent as a process in a terminal. That each agent then reads its
  own folders is inferred from this, not stated there.

Marked unverified: which copy wins in Cursor, the Grok Build Terminal UI, and
Copilot tools other than its CLI; Hermes's order between its two project
folders; and the Terminal UI's Claude Code folders. No agent was run.

### Where Each Removed Line Went

| Removed from `docs/install.md` | Now |
| --- | --- |
| Codex: copy into the configured or project skill folder | The table |
| Codex: keep the folder name and `SKILL.md` together | The paragraph on folder shape below the table |
| Codex: a thin adapter that routes to installed skills and project artifacts; don't paste the full workflow | Generic Adaptation Pattern, step 2, for every agent |
| Claude Code: adapt each skill into a supported command, skill, or instruction format | The table: Claude Code reads the skill folder as it is |
| Claude Code: keep the instruction file short and route to installed skills | Generic Adaptation Pattern, step 2 |
| Claude Code: the two skill paths | The table |
| Claude Code: copy each folder there as a flat copy, and refresh both layouts from one revision | The two paragraphs below the table; "When refreshing an installation" already covers both layouts |
| Claude Code: use `agent-instructions-integrator` | Generic Adaptation Pattern, step 2 |
| Hermes: copy into the Hermes skill location | The table, and the two settings in Hermes Notes |
| Hermes: preserve the skill body and references | Individual Skill Installation, step 2, and Generic Adaptation Pattern, step 1 |
| OpenCode: place skills where OpenCode expects them | The table |
| OpenCode: keep a single instruction file as a router, not a copy of skill bodies | Generic Adaptation Pattern, step 2 |

OpenCode Notes had nothing left that the table doesn't say, so the heading is
gone. Ticket 173's notes on Codex and Hermes descriptions are unchanged.

### Hook Decision

Recorded 2026-12-22: **no gate, notice, closeout item, registry signal, or
usage-log change.** This changes install guidance and the wording of one
route inside `agent-instructions-integrator`. Its triggers, router gate,
place in a route, and references stay the same, so its registry entry does
too.
