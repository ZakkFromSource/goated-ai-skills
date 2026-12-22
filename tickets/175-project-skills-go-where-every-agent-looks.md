# Ticket 175: Project Skills Go Where Every Agent Looks

## Parent Spec

None. Found by the maintainer on 2026-12-22, when a harness built by
`app-verification-harness` landed in one agent's own folder in a project
meant to be open sourced.

## Type

AFK.

## What To Build

`app-verification-harness` writes `verify-<app>/` in "the framework's project
skill location". The wording names no framework, but the result depends on
the agent that ran it: under Claude Code the harness goes to
`.claude/skills/`, and its own commands then spell out that path. Someone who
opens the project in Codex or Gemini CLI, which don't read that folder, is
never offered it.

`.agents/skills/` is the shared project folder. On 2026-12-22 the official
docs of Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot and Hermes (once
the user trusts the project), and the Agent Skills client guide, all listed
it. Claude Code's listed only `.claude/skills/`.

Make a skill that belongs to a project portable by default:

- **One real copy, in the shared folder.** The harness goes to
  `.agents/skills/verify-<app>/`, unless the user or the project's
  instructions name another place.
- **A pointer for an agent that doesn't look there.** When the agent in use
  reads only its own folder, add a skill of the same name there that holds
  the frontmatter and one instruction: read and follow the shared
  `SKILL.md`. It holds no copied steps, so there is nothing to keep in step.
  Not a symlink: a Windows checkout often can't create one.
- **Paths that don't depend on the agent.** Commands in the harness use the
  shared folder's path from the project root.
- **It must be tracked.** Check that version control doesn't ignore the
  chosen folder, and say so if it does. `.local/` is wrong for a harness: it
  is ignored, so nobody who clones the project gets it.
- **Maintain mode finds an old one.** It looks in the shared folder and in
  agents' own folders. For a harness that lives only in an agent's own
  folder, it offers the move, fixes the paths inside, and proves the result
  with the live pass.
- **`framework-agnostic-skill-creator` follows the same default** when the
  skill it creates belongs to the target project rather than to a skill
  library.

`app-verification-harness/SKILL.md` is at 1,489 words, so the detail belongs
in its references (Ticket 168's split rule).

## Recommended First Reads

- `skills/engineering/app-verification-harness/SKILL.md`, create step 3, and
  its `references/harness-template.md` and `references/maintain-pass.md`.
- `skills/agent-workflows/framework-agnostic-skill-creator/SKILL.md`, step 4,
  and what `scripts/scaffold.py` says about `--dest`.
- `tickets/archive/137-app-verification-harness.md`, Enforcement Decision.
- `stack/goated-stack.yaml`, the harness's reference entries: one advisory
  reason says the location differs per project.
- `https://agentskills.io/client-implementation/adding-skills-support.md`,
  and each framework's own skill docs. Recheck the list above on the day.

## Acceptance Criteria

- [ ] Both skills name `.agents/skills/` as the default for a project's own
      skill, and let the user or the project choose another place.
- [ ] The template shows the pointer, says when to add one, and says it
      holds no copied steps.
- [ ] The template's commands use the shared path, and nothing in the
      generated harness needs a particular agent.
- [ ] The harness is checked to be tracked by version control, not ignored.
- [ ] Maintain mode finds a harness in an agent's own folder, and offers the
      move instead of writing a second harness.
- [ ] A trial in a scratch project shows the harness found by Claude Code
      through the pointer. For an agent that reads both folders, the ticket
      records what its docs say happens to two skills of one name.
- [ ] No rule left either skill, and both `SKILL.md` files stay at or under
      1,500 words.
- [ ] The registry's advisory reason matches the new default, and the hook
      decision is recorded here.
- [ ] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket.

## Expected Proof

- The validator, the tests for the files touched, and the scratch trial's
  result.

## Blocked By

- None

## Scope Exclusions

- Moving a harness that already exists in a real project. The maintainer runs
  maintain mode there after this ticket is merged.
- Where users install the GOATED skills themselves, which is Ticket 178.
- Changing `scaffold.py`'s default folder, which is this library's layout.
