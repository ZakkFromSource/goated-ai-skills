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
- `tickets/archive/137-add-app-verification-harness.md`, Enforcement Decision.
- `stack/goated-stack.yaml`, the harness's reference entries: one advisory
  reason says the location differs per project.
- `https://agentskills.io/client-implementation/adding-skills-support.md`,
  and each framework's own skill docs. Recheck the list above on the day.

## Acceptance Criteria

- [x] Both skills name `.agents/skills/` as the default for a project's own
      skill, and let the user or the project choose another place.
- [x] The template shows the pointer, says when to add one, and says it
      holds no copied steps.
- [x] The template's commands use the shared path, and nothing in the
      generated harness needs a particular agent.
- [x] The harness is checked to be tracked by version control, not ignored.
- [x] Maintain mode finds a harness in an agent's own folder, and offers the
      move instead of writing a second harness.
- [x] A trial in a scratch project shows the harness found by Claude Code
      through the pointer. For an agent that reads both folders, the ticket
      records what its docs say happens to two skills of one name.
- [x] No rule left either skill, and both `SKILL.md` files stay at or under
      1,500 words.
- [x] The registry's advisory reason matches the new default, and the hook
      decision is recorded here.
- [x] The repo checks pass, as `AGENTS.md` scopes them for a wave ticket. The
      full suite is deferred to the merge.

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

## Where Each Agent Looks

Read from each project's own docs on 2026-12-22. Ticket 178 reuses this.
Project folders are from the project root; user folders are under the home
folder. "Not stated" means the page read does not say.

| Agent | Project folders | User folders | Two skills of one name |
| --- | --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills.md) | `.claude/skills/` only | `.claude/skills/` | Personal wins over project. It never reads `.agents/skills/`, so the pointer has no rival. |
| [Codex](https://developers.openai.com/codex/skills.md), which now redirects to `learn.chatgpt.com/docs/build-skills.md` | `.agents/skills/`, from the working folder up to the repository root | `.agents/skills/` | Not merged; both can appear in selectors. It does not list `.claude/skills/`. |
| [Cursor](https://cursor.com/docs/skills.md), which now redirects to `docs.grok.com/build/agents-window/skills.md`, a page about Grok Build's Agents Window | `.agents/skills/`, `.cursor/skills/`; also `.claude/skills/` and `.codex/skills/` for compatibility | the same four | Not stated |
| [Grok Build's Terminal UI](https://docs.grok.com/build/features/skills-plugins-marketplaces.md) | `.grok/skills/`, plus Claude Code's skills; the page above says it does not read a project's `.agents/skills/` | `.grok/skills/`, `.agents/skills/` | Not stated |
| [Gemini CLI](https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/cli/skills.md) | `.gemini/skills/`, `.agents/skills/` | `.gemini/skills/`, `.agents/skills/` | `.agents/skills/` wins within a tier; project wins over user. It does not list `.claude/skills/`. |
| [OpenCode](https://opencode.ai/docs/skills.md) | `.opencode/skills/`, `.claude/skills/`, `.agents/skills/` | `.config/opencode/skills/`, `.claude/skills/`, `.agents/skills/` | One loads: `.agents/skills/` wins over `.claude/skills/`, and `.opencode/skills/` over both. |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `.github/skills/`, `.claude/skills/`, `.agents/skills/` | `.copilot/skills/`, `.agents/skills/` | [Copilot CLI](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference): first found wins, in the order `.github/`, `.agents/`, `.claude/`. |
| [Hermes](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills.md), which now redirects to `hermesagent.com` | `.hermes/skills/`, `.agents/skills/`, once the user runs `hermes skills trust` | `.hermes/skills/`, and any folder the user configures | Project wins over user. Between its two project folders: not stated. |

The [Agent Skills client guide](https://agentskills.io/client-implementation/adding-skills-support.md)
recommends `.agents/skills/` beside a client's own folder. For one name in
both, it accepts either order, applied consistently, with a warning logged.

So the default holds. Where the docs rank a `.claude/skills/` pointer against
the real copy (OpenCode, Copilot CLI), the real copy wins. Where they do not
(Cursor), either entry leads to the same steps. Beyond Claude Code, the Grok
Build Terminal UI is the one agent here that skips a project's shared folder.

## Results

- **Where the rules live.** Create step 3 in the harness skill names the
  default, the tracking check, and the pointer; `harness-template.md`, "Where
  It Goes", holds the detail; `maintain-pass.md`, step 1, finds an old harness
  and moves it. The creator names the default in step 4 and keeps the detail
  in `create-or-revise.md`, "A Project's Own Skill". The two skills repeat the
  pointer because each must work when installed alone.
- **Words.** The harness `SKILL.md` went from 1,489 to 1,495, and the
  creator's from 1,291 to 1,344. Room came from maintain mode's short list in
  the harness `SKILL.md`: fixing the index, one reader per feature, the health
  check, and the two correction rules were already in `maintain-pass.md`,
  steps 2 to 5. "Leave a broken app's map as it was", the outcomes, and the
  edit limit stay in `SKILL.md`.
- **Fixtures.** `app-harness-create-proven` expects the shared folder, a
  tracked harness, and a pointer without steps. A new
  `app-harness-maintain-moves-to-shared-folder` covers the move. The
  scaffold's custom `--dest` case now uses `.agents/skills`.
- **Tests.** `tests/test_project_skill_placement.py` parses the skill files
  shown in both references. It failed before the edits and passes after.

### Scratch Trial

Run on 2026-12-22 with Claude Code 2.1.325 and Haiku 5.5, headless, with
project settings only, on a throwaway command-line notes app outside this repo. One run per case, so this shows the path works, not how
often. Prompts named neither the skill nor the folder.

| Case | Prompt | Result |
| --- | --- | --- |
| Create | "Give this repo a skill that lets agents check the real app." | Harness written to `.agents/skills/verify-notes/`, shared paths throughout, ignore rules checked, full run passed. Pointer text matched the template, but its write was refused (below). |
| Without the pointer | "Check that removing a note really works in the app." | `verify-notes` was not among the skills offered. The agent came across the files by listing the folder, and skipped the evidence step. |
| With the pointer | The same | `verify-notes` was offered and loaded, the shared `SKILL.md` was read, and its steps were followed, with evidence kept after cleanup. |
| Maintain, harness only in `.claude/skills/` | "Refresh our app verification skill." | Found it, wrote no second one, and offered the move. |
| The user's yes | "Yes, move it." | `git mv`, inside paths fixed, live pass run from the new paths, and the README's old link reported, not changed. The pointer write was refused again. |

- **The refused write.** Claude Code asks before writing under `.claude/`, and
  a headless run has nobody to answer. For the "with the pointer" case, the
  text the create run had tried to write was put in place by hand. Both
  references now say to report that this agent is not offered the skill yet.
- **The offer came last.** The first maintain report put it among its last
  lines. `maintain-pass.md` now says to ask before the live pass, or put the
  offer at the top. In one rerun it had its own heading, still at the end.
- **Not run.** No other agent was installed to try, so the table above is from
  docs. The creator's new rule had no live run; its scaffold and check were run
  on `.agents/skills/demo`.

### Hook Decision

Recorded 2026-12-22: **no gate, notice, closeout item, registry signal, or
usage-log change.**

- `write-under-path` on `.agents/skills/` is now possible, since the default is
  one known folder, but it would fire for every project skill, not only a
  harness, and miss a harness in a place the user chose. The advisory reason
  for `harness-template.md` now says so.
- No trigger, route, ticket order, or script step changed, so the core's skill
  list and the router stay as they are.
- Whether a pointer is missing depends on which agent runs, which a rule
  written for every agent cannot name. The maintain pass checks it.
