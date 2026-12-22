# Install And Adapt GOATED AI Skills

GOATED AI Skills supports an integrated V2 installation and individual skill
installation. Both remain docs-first: copy or adapt
the files into the agent framework you already use.

The integrated stack is the recommended V2 mode. Individual installation
remains supported when you need one specialist workflow or cannot apply shared
instructions.

## Integrated Stack Installation

Registry `path` values are portable package paths resolved from one GOATED
distribution root. That root contains sibling `skills/` and `stack/`
directories.

1. Create or choose a distribution root such as `<goated-root>/`.
2. Copy `stack/` and the selected complete folders under `skills/` into that
   root without changing their package-relative paths. For example,
   `<goated-root>/skills/engineering/tdd/SKILL.md` matches the registry path
   `skills/engineering/tdd/SKILL.md`.
3. Configure your framework to discover skills from `<goated-root>/skills`, or
   add a thin framework adapter that maps the registry's package paths to the
   framework's installed skill locations, listed in
   [Where Each Agent Looks For Skills](#where-each-agent-looks-for-skills).
4. Use `<goated-root>/stack/AGENTS.md` as the shared GOATED
   policy. Merge it into active framework instructions, or explicitly instruct
   the agent to load that installed file once when GOATED applies. Verify the
   selected loading path; a Markdown link alone does not apply its contents.
   Use a merge if the framework cannot reliably perform the explicit load.
5. Keep stronger user, organization, and target-project instructions when
   merging the shared policy.
6. Run `uv run python scripts/validate_skills.py` in this source checkout before
   distributing a changed catalog.

The integrated policy owns shared behavior, the registry owns cross-skill
metadata, and each installed `SKILL.md` owns its specialist procedure. The
registry is data for routing and validation; it is not an installer or runtime.
Its paths describe the portable distribution layout, not a universal
framework-native filesystem location.

Reusable instructions should discover the installed distribution through the
host's skill catalog, configuration, or installation metadata, then resolve
package-relative paths from that root. Use supported configuration variables
where appropriate; do not embed a machine's username, drive, or absolute home
directory. If the shared distribution is unavailable, state the gap and use
the selected skills' standalone instructions within the authorized scope.
When metadata exposes only a skill root, a bounded inspection of nearby
installation directories can locate a distribution containing both
`stack/AGENTS.md` and `stack/goated-stack.yaml`; avoid a machine-wide search.

When refreshing an installation, compare the complete selected skill folders
and `stack/` against the intended source revision. If the framework also uses a
flat discovery copy, refresh both layouts from that same revision. Back up
overwritten files, preserve unrelated personal additions, and verify content
and required references after copying. Clearly label any intentionally pinned
snapshot so the agent does not treat it as the current distribution.

### Refresh With Installed-Copy Sync

Copying by hand stays supported. To refresh from a checkout of this repo
instead, use the opt-in sync tool in `tools/`. List your install targets in
`~/.goated/sync.yaml`: a distribution root, a flat discovery copy, the stack
files, or the shared policy as one file.

After a change to `skills/` or `stack/` reaches your checkout, preview the sync
from the checkout's root folder:

```powershell
uv run python tools/sync_installed_copies.py
```

The preview writes nothing, so you can run it at any time. What it shows tells
you what to do next:

- **Every target says "up to date".** You are done. Don't run `--write`; there
  is nothing to copy.
- **A target lists changes.** Read the diff. If you want the changes, run the
  same command again with `--write`:

  ```powershell
  uv run python tools/sync_installed_copies.py --write
  ```

If your config is not at `~/.goated/sync.yaml`, add `--config <path>` to both
commands. Always sync from the same checkout. Another checkout can have
different line endings, and then files are listed as updates with no visible
diff.

`--write` copies new and changed files to the configured targets only.
Installed files the source no longer has are listed and kept unless you also
pass `--delete`. The tool keeps no backup, so back up first if you may want the
old copies. [tools/README.md](../tools/README.md) documents the config format,
its layouts, and what the tool refuses, and
[tools/sync.example.yaml](../tools/sync.example.yaml) is a starting config.
No skill depends on the tool.

## Individual Skill Installation

1. Choose one folder under `skills/<category>/<skill-name>/`.
2. Copy the whole folder, including `SKILL.md` and any `references/`,
   `scripts/`, or `assets/`.
3. Put it where your framework discovers skills. See
   [Where Each Agent Looks For Skills](#where-each-agent-looks-for-skills).
4. Invoke it directly or route to it from a thin framework instruction.

An individual skill remains usable without `stack/AGENTS.md`,
`stack/goated-stack.yaml`, or this repository's root files. V2 skill folders
retain compact standalone behavior for this mode.

### Skill Name Clashes

Another skill pack may ship a skill with the same name as a GOATED skill.
Cursor's `cursor-team-kit` plugin also has a skill named `deslop`.
GOATED's `deslop` edits prose only, never code. If your framework loads
both, keep one, or rename the GOATED copy you install (its folder and its
`name`) and use that name wherever you invoke it.

The agent-skills pack also has a skill named `idea-refine`. GOATED's
`idea-refine` adapts its ideas, gives its brief in the conversation, and saves
a file only when asked, in the project's own location. The same choice
applies: keep one, or rename the GOATED copy.

## Three Layers

Layer 0: Skill Pack Distribution

- Clone, download, copy, or install skill folders from this repo.
- Put them where your chosen agent framework discovers skills, commands, prompts, or workflow files.
- Do not treat this repo as a template that must be cloned into every target project.

Layer 1: Target Project Onboarding

- Choose a lightweight, standard, or full onboarding artifact budget from one
  discovery pass. Create or refresh only artifacts that solve a demonstrated
  retrieval, terminology, standards, architecture, or routing need.
- Lightweight projects may stop after shared-policy merge and thin framework
  routing. `CONTEXT.md`, a context matrix, and a standards profile are
  optional.
- For resumable work, use `.local/goated/work-envelopes/` and
  `.local/goated/handoffs/` only after verifying `.local/` is ignored.
- Use OS temp `goated-handoffs/<project-name>/` when project-local state is
  inappropriate or cannot be stored safely.
- Create tracked `docs/wayfinding/<effort-slug>/` maps only after Wayfinder's
  destination, location, visible frontier, action reach, and initial write
  scope are approved. This is the portable fallback when no configured tracker
  is used.

Layer 2: Target Project Delivery

- Use the installed delivery skills inside the target project for specs,
  Wayfinder decision maps, architecture plans, tickets, prototypes,
  just-in-time implementation plans, TDD, review, security checks, docs, commit
  messages, and handoffs.

## Generic Adaptation Pattern

1. Keep each copied skill folder intact.
2. If your framework reads a project instruction file, add a short section that
   points to the installed skills and the project's own artifacts. Do not paste
   skill bodies or the full GOATED workflow into it.
   `agent-instructions-integrator` helps write this section.
3. For integrated installs, apply the shared policy once through a verified
   merge or explicit load. Keep specialist procedures in their skill packages.
4. Do not require copied skills to load this repo's root `AGENTS.md`,
   `README.md`, or `CONTEXT.md`.

Installed skills should retain a compact standalone fallback. They may
reference files inside their own skill folder, but should not depend on this
source repo at runtime.

Use `using-goated-ai-skills` as the portable router when an installed stack needs to choose the right GOATED workflow. It is docs-first guidance for skill selection, not runtime bootstrap, hook installation, automatic loading, or adapter manifest generation.

## Next: How To Use The Stack

After the skill folders are copied or adapted into your agent framework, read [how-to-use.md](how-to-use.md) for the human operator manual. It explains the onboarding and delivery pipelines, what each current skill does, and how to prompt the stack during real project work.

## Where Each Agent Looks For Skills

Project folders start at the project root, and home folders at your home
folder (`~`). Every row was checked against the linked docs on 2026-12-22.
"Unverified" means those docs don't say.

| Agent | Project folders | Home folders | Reads the shared `.agents/skills/`? | If it finds one skill twice |
| --- | --- | --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `.claude/skills/` | No | The home copy wins. |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `.agents/skills/` | `.agents/skills/` | Yes | It may list both. |
| [Cursor](https://docs.grok.com/build/agents-window/skills), now the Grok Build desktop app | `.agents/skills/`, `.cursor/skills/`, `.claude/skills/`, `.codex/skills/` | The same four | Yes | Unverified |
| [Grok Build Terminal UI](https://docs.grok.com/build/features/skills-plugins-marketplaces) | `.grok/skills/` | `.grok/skills/`, `.agents/skills/` | Home only. It also reads Claude Code's skills, but from which folders is unverified. | Unverified |
| [Gemini CLI](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/skills.md) | `.agents/skills/`, `.gemini/skills/` | `.agents/skills/`, `.gemini/skills/` | Yes | Project wins over home, then `.agents/` over `.gemini/`. |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `.github/skills/`, `.agents/skills/`, `.claude/skills/` | `.copilot/skills/`, `.agents/skills/` | Yes | [Copilot CLI](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference) loads the first it finds: project folders, then home folders, in the order shown. Other Copilot tools: unverified. |
| [OpenCode](https://opencode.ai/docs/skills/) | `.opencode/skills/`, `.agents/skills/`, `.claude/skills/` | `.config/opencode/skills/`, `.agents/skills/`, `.claude/skills/` | Yes | An `.opencode/` or `.config/opencode/` copy wins, then `.agents/`, then `.claude/`. Within each, project wins over home. |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/HEAD/packages/skill/skill-filesystem/README.md) | `.dsh/skills/`, `.agents/skills/` | `.dsh/skills/`, `.agents/skills/` | Yes | Project wins over home, then `.dsh/` over `.agents/`. |
| [Hermes](https://hermesagent.com/docs/user-guide/features/skills) | `.hermes/skills/`, `.agents/skills/` | `.hermes/skills/` | Only once you allow it; see [Hermes Notes](#hermes-notes) | Project wins over home. Between the two project folders: unverified. |

One copy in the shared folder serves every agent marked "Yes": use
`~/.agents/skills/` for all your projects, or a project's `.agents/skills/`
for everyone who works on it. Claude Code needs its own copy, and Hermes needs
a setting. Some agents read both the shared folder and Claude Code's, so they
find a skill twice when you fill both. Refresh every copy from the same
revision, and it won't matter which one loads.

[Orca](https://orca.dev/docs/agents/supported) has no row because it launches
other agents instead of being one. Install skills for each agent you run in it.

Copy each skill as `<skills-folder>/<skill-name>/SKILL.md`, with the rest of
its folder. The `flat-skills` layout of
[installed-copy sync](#refresh-with-installed-copy-sync) writes this shape.

## Codex Notes

From CLI 0.176.0, Codex shows the model only each skill's name and location by
default, not its description, so name the skill you want when a request does
not make it obvious. To list descriptions again, set
`omit_skill_descriptions = false` under `[features]` in
`~/.codex/config.toml` and restart Codex
([Build skills](https://learn.chatgpt.com/docs/build-skills), checked
2026-12-22).

## Claude Code Notes

### Load The Shared Policy In Claude Code

Claude Code v2.1.277 and later reads a project's `AGENTS.md` directly, with no
`CLAUDE.md` needed, as long as no `CLAUDE.md`, `.claude/CLAUDE.md`, or
`CLAUDE.local.md` exists in the working directory or above it. Adding any of
those three stops Claude Code from reading `AGENTS.md` unless its **Project
instructions** setting is `claude-md-and-agents-md`. A user-level
`~/.claude/CLAUDE.md` does not count and loads alongside `AGENTS.md`.

The shared policy is a separate installed file, so load it one of two ways:

- **Per project, for every tool:** merge `stack/AGENTS.md` into the project's
  own `AGENTS.md`. Every `AGENTS.md`-aware tool then reads it. Do not rely on
  an `@path` import here: other tools read it as plain text, and Claude Code
  loads an import from outside the project only if external imports were
  already approved for that project.
- **Every project on this machine, for Claude Code:** copy `stack/AGENTS.md` to
  `~/.claude/rules/goated-stack.md`. User-level rules load in every session,
  alongside the project's `AGENTS.md`, with no approval prompt. Copy rather than
  symlink, because Cowork desktop sessions skip a symlinked rule that points
  outside the working directory, and refresh the copy with the rest of the
  distribution.

Verify the load in a fresh session. An interactive session reports the
project file it read, such as `no CLAUDE.md found; AGENTS.md loaded: ...`. To
check the policy itself, ask the agent to quote the policy's
`## Routing And Checkpoints` heading without reading the file. If the policy
is not loaded, the router still runs from its standalone fallback. On older
Claude Code versions, or where `AGENTS.md` support is turned off, a `CLAUDE.md`
containing only `@AGENTS.md` makes Claude Code read the shared file.

### Optional Enforcement Adapter

Skills and the shared policy are advisory text. To have Claude Code hold
writes and commands until the router and the route's required skills have
loaded, and commits, pull requests, spawns, and the end of a code-changing
turn until the skill that owns each has been applied, install the opt-in adapter in `adapters/claude-code/`. Its
[README](../adapters/claude-code/README.md) covers installing, disabling, and
removing it. Nothing else in the distribution depends on it.

To see how the adapter's holds and the skills are used, install the optional
skill-usage mod in `adapters/claude-code/skill-usage/`. Its
[README](../adapters/claude-code/skill-usage/README.md) covers installing,
disabling, and removing it.

## Hermes Notes

Hermes reads the shared folders only once you allow it
([Skills System](https://hermesagent.com/docs/user-guide/features/skills),
checked 2026-12-22):

- **A project's skills:** run `hermes skills trust` inside the project.
- **`~/.agents/skills/`:** add it to `skills.external_dirs` in
  `~/.hermes/config.yaml`. Hermes can edit skills in a folder listed there if
  the folder is writable, which changes them for every agent that shares it.

If Hermes uses a central skill registry or index, add the installed skills there without making them depend on this source repo.

By default, Hermes shows the model only the first 60 characters of each
skill's description when it picks a skill. To show more, raise
`skills.index_desc_limit` in `~/.hermes/config.yaml`, up to 1,024
([Skills System](https://hermesagent.com/docs/user-guide/features/skills),
checked 2026-12-22). The full skill still loads when it is used.

## The Trust Config

The trust config sets how much an agent may do without asking, by the model
that runs the session (ADR 0007). It is optional: without it every session is
`guarded`, which asks for one approval per batch of writes.

- **Location.** `~/.goated/trust.yaml` in your home folder, the same for every
  framework. Set `GOATED_TRUST_CONFIG` to use another path. Keep it outside
  the distribution root, since refreshing an installation overwrites that.
- **Format.** `stack/schemas/trust-config.schema.json` defines it, and
  `stack/fixtures/trust-config/` holds examples. Assign tiers by exact model
  name or by family pattern; set a tier cap, the push guard, extra protected
  branches, and grants (`public-push`, `messages`, `tracker-changes`,
  `external-actions`) per project path or remote URL. Protected branches you
  name are advisory for now: the enforcement adapter's push hold reads only
  the repository's default branch until a follow-up ticket makes it read them.
- **Projects only tighten.** A project's own `.goated/trust.yaml`, with
  `scope: project`, may lower the tier cap, turn the push guard on, add
  protected branches, or keep fewer grants. A file that would loosen anything
  is rejected whole, and your user-level values stand.

```yaml
schema_version: 1.0.0
scope: user
models:
  - name: example-frontier-4.1   # exact name: can reach trusted
    tier: trusted
  - family: example-local-*      # family pattern: capped at balanced
    tier: guarded
projects:
  - path: /srv/projects/storefront
    grants: [tracker-changes]
```

The router resolves the tier once per session. A tier you declare in your
own prompt or in the user config wins, up to the project's tier cap. A
project's files and a tool's output cannot declare one, so a project cannot
raise its own trust. Otherwise only an exact model name the harness states
reaches `trusted`; a name the agent infers, or one that matches only a family
pattern, caps at `balanced`; no config or no stated name means `guarded`. The work
envelope records the tier and its basis, never the model name.

`trusted` defaults to the `autonomous` approval mode: reversible writes, local
commits, pushes of the agent's own unprotected branches, and pull requests
without asking. A harness rule that asks still wins, so each framework needs:

- **A stated model name.** Without one, declare the tier in your prompt or the
  session stays `guarded`. Claude Code states the exact model in its system
  prompt; check what your framework states before relying on it.
- **Standing consent for commits and pushes, where the harness asks for it.**
  Claude Code's built-in guidance commits and pushes only when the user asks:
  say so once in the prompt or the project's instructions, and allow
  `git commit`, `git push` and your pull-request command in its permission
  settings. In Codex, choose an approval policy and sandbox that let these
  commands, and the network access a push needs, run without asking. In
  Hermes, OpenCode, or another framework, allow the same commands in its
  permission settings.
- **No change for hard limits.** Destructive operations, credentials,
  deploys, merges, force-pushes to shared branches, and pushes to protected
  branches still need your approval at every tier.

## Target Project Artifacts

Installed skills should use these defaults around a target project:

```text
CONTEXT.md                         optional tracked project context and language
docs/agents/context-matrix.md      optional tracked context map
docs/agents/project-standards.md   optional tracked standards profile
docs/agents/external-docs/         optional dated, attributed external-doc lookup notes
docs/specs/                        tracked specs only when product scope, roadmap intent, or acceptance criteria need durable capture
docs/agents/architecture-plan.md   tracked project-wide architecture blueprint when useful
docs/architecture/                 tracked feature-specific architecture blueprints when useful
.local/goated/work-envelopes/      ignored resumable work state after ignore verification
.local/goated/handoffs/            ignored resumable handoffs after ignore verification
<os-temp>/goated-handoffs/<project-name>/ fallback temporary handoff notes
.local/scratch/                    ignored temporary notes or experiments
```

Durable project facts should be tracked. Session-private state should remain
ignored; use OS temp when a safe ignored project-local path is unavailable.

## Out Of Scope For V2

- Installer scripts. The opt-in installed-copy sync in `tools/` refreshes
  targets you configure; it does not choose them for you.
- Automatic framework detection.
- Generated skill indexes.
- Compatibility testing across every agent framework.
- Adapter repair automation.
- Automatic skill loading. The opt-in
  [enforcement adapter](#optional-enforcement-adapter) adds hooks that hold
  actions until the required skills have loaded; it does not load them.
- Factory orchestration.

If upgrading an existing installation, follow
[Migrate From V1 To V2](migration-v1-to-v2.md). Release-candidate proof and
residual risk are recorded in
[GOATED AI Skills V2 Acceptance Report](v2-acceptance-report.md).
