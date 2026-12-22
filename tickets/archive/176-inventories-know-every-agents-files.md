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

- [x] With an agent folder holding a skill's script, and a working copy with
      its own source, Makefile and docs, none of the three scripts lists
      them.
- [x] `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`,
      `.github/copilot-instructions.md` and a file under `.cursor/rules/`
      are listed as `ai-facing guide`. Each name was checked against that
      agent's own documentation.
- [x] A submodule and the existing CI sources still count.
- [x] New golden cases cover each point and were seen failing first. An
      existing case changes only with the reason given here. No existing case
      changed. The submodule point is covered by unit tests instead: see
      Implementation Notes.
- [x] Any reading limit is in the script's docstring and in this ticket.
- [x] The enforcement decision is recorded here (expected: advisory, as
      Ticket 156 recorded it).
- [x] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket. The
      full suite is deferred to the merge.

## Expected Proof

- The golden cases, and the three scripts run on a checkout that holds a
  working copy under an agent's folder.

## Enforcement And Hook Support Decision (R7)

Recorded at implementation (2026-12-22), unchanged from Ticket 156.

- **Enforcement: advisory.** Nothing holds an agent that lists the files by
  hand instead. No gate, notice, closeout item, hold text or
  enforcement-contract line changes.
- **Hook system: none beyond the existing usage data.** Each script keeps its
  path, tier and `kind`, so the registry is unchanged.
- **Changelog:** no line until `v2.0.0` is cut, per `AGENTS.md`.

## Implementation Notes

- **Second working copies are left out anywhere in the project,** not only in
  an agent's folder, since some people keep them in a folder of their own.
  This is wider than What To Build asks. The maintainer kept it after review
  on 2026-12-22, on condition that the output says so: a script that leaves
  out linked worktrees outside agents' folders ends with "Left out 2 linked
  worktrees. To read one, name it as the repo." In JSON the list ends with
  `{"linked_worktrees_left_out": 2}`. With none left out, nothing is added,
  so no golden case changed. No `SKILL.md` mentions the line, since it says
  what to do by itself.
- **Telling a worktree from a submodule.** Both have a `.git` file naming a
  Git folder. A submodule's leads through that folder's `modules`, whatever
  the Git folder is called, so a submodule counts in a worktree of a bare
  repository and with `--separate-git-dir` too. The path of a submodule is
  relative, so an absolute path is not judged by a `modules` folder that only
  happens to hold the project. A `.git` that is a symlink or cannot be read
  marks no worktree, and its folder counts.
- **Tests where a golden case cannot go.** Git will not track a file named
  `.git`, so no golden case can hold a real worktree or submodule.
  `tests/test_onboarding_inventories.py` has Git make them. The submodule test
  and the one that scans a worktree itself passed before the change; each was
  then seen failing against a broken copy of the scripts.
- **Nested instruction files get the role too.** `packages/web/AGENTS.md` was
  listed before, but as `unknown`: only the root file was marked.
- **Three copies of the folder list.** One test puts files in every known
  folder and runs all three scripts, so a script left out of an update fails.
- **Real checkout.** A clone of this repo with two worktrees under
  `.claude/worktrees/` and one under `copies/`: rows inside a copy went from
  288, 288 and 159 (sources, commands, docs) to none. The output equals what
  the old scripts printed with no copies there, except that two nested
  `AGENTS.md` files gained the `ai-facing guide` role.

## Reading Limits

- Agents' folders and instruction files are known by name alone. A folder
  that is not in a script's list counts as the project's.
- An instruction file named only in a project's agent settings, such as a
  Codex fallback name, gets no role for it.
- `.github/` counts in full, so agent skills kept there still count.
- A separate clone outside an agent's folder counts, and so does a worktree
  of a submodule or a folder whose `.git` file cannot be read.
- A folder that holds only linked worktrees, such as one built around a bare
  repository, lists none of them. The line about worktrees left out says so.

## Instruction Files Checked

Each agent's own documentation, read on 2026-12-22. Some addresses now
redirect; these are where they led.

| Agent | Files | Source |
| --- | --- | --- |
| Codex | `AGENTS.md`, `AGENTS.override.md`, `.agents/skills/`, `.codex/` | <https://learn.chatgpt.com/docs/agent-configuration/agents-md>, <https://learn.chatgpt.com/docs/build-skills> |
| Claude Code | `CLAUDE.md`, `CLAUDE.local.md`, `.claude/CLAUDE.md`, `.claude/rules/` | <https://code.claude.com/docs/en/memory> |
| Gemini CLI | `GEMINI.md` | <https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/gemini-md.md> |
| GitHub Copilot | `.github/copilot-instructions.md`, `.github/instructions/**/*.instructions.md` | <https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions> |
| Cursor and Grok Build | `.cursor/rules/` (`.mdc`, and `.md` in the terminal), `.grok/rules/` | <https://docs.grok.com/build/agents-window/rules>, where `cursor.com/docs/rules` leads |
| Devin Desktop, once Windsurf | `.devin/rules/`, `.devin/global_rules.md`, `.windsurf/rules/`, `.windsurf/global_rules.md`, `.windsurfrules`, `AGENTS.local.md`, `AGENT.md` | <https://docs.devin.ai/desktop/devin-local/customizations> |
| Cline | `.clinerules/`, `.cline/rules/` | <https://docs.cline.bot/customization/cline-rules> |
| Roo Code | `.roo/rules/`, `.roo/rules-<mode>/`, `.roorules`, `.roorules-<mode>` | <https://roocodeinc.github.io/Roo-Code/features/custom-instructions/> |
| Junie | `.junie/AGENTS.md`, `.junie/playbook.md`, `.junie/rules/`, `.junie/guidelines.md`, `.junie/guidelines/` | <https://junie.jetbrains.com/docs/guidelines-and-memory.html> |
| Kiro | `.kiro/steering/` | <https://kiro.dev/docs/steering/> |
| Continue | `.continue/rules/` | <https://docs.continue.dev/customize/deep-dives/rules> |
| Amazon Q | `.amazonq/rules/` | <https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/context-project-rules.html> |
| Hermes | `HERMES.md`, `.hermes.md`, `.cursorrules` | <https://hermesagent.com/docs/user-guide/features/context-files> |
| OpenCode | `AGENTS.md`, `.opencode/` | <https://opencode.ai/docs/instructions/>, <https://opencode.ai/docs/skills/> |

`.cursorrules` is no longer on Cursor's own page; Hermes still reads it. The
Gemini CLI page also names the project's `.gemini/` folder.

## Blocked By

- `tickets/163-more-command-sources.md`
- `tickets/164-wider-source-inventory.md`

## Scope Exclusions

- Reading `.gitignore`.
- Judging what an instruction file says.
- This repo's own validator and its folder list.
