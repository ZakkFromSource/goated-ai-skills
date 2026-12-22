# Ticket 180: Prototype One Hook System For Any Harness

## Parent Spec

`docs/specs/2026-11-17-portable-enforcement-core.md` (Goals, R7 and R9; AC10)

That spec's non-goals stop at Pi Agent and OpenCode. On 2026-12-22 the
maintainer asked for research and a prototype aimed at any harness and any
model. This ticket is that research. A follow-up spec records any wider
scope before production work starts.

## Type

HITL. The maintainer installs DeepSeek Harness and Orca, gives DeepSeek
Harness a model to use, takes part in the live sessions, and accepts the
verdict. The agent never enters an API key.

## Problem

The rules are already portable: one core judges every call over a
harness-neutral event model, and 307 conformance scenarios check an adapter
against it. The adapters are not. Only Claude Code has one, and it rebuilds
each turn by reading Claude Code's transcript file. That does not carry over:

- Codex says its transcript format is not a stable interface for hooks [H1].
- DeepSeek Harness runs Claude Code hooks through a bridge, but always sends
  an empty transcript path [H2]. Today's adapter would allow every call there
  with a warning.
- A Claude Code update can change the transcript and switch enforcement off.

Meanwhile the hooks themselves have grown alike. Codex, Gemini CLI, GitHub
Copilot, Cursor, and DeepSeek Harness all run a command that receives an
event as JSON and can refuse a tool call with a reason.

## Question To Answer

Can one adapter enforce the contract in any harness that has hooks, by
keeping its own record of the session's events instead of reading a
transcript, with only a small description of each harness?

## What To Build

1. **A support matrix**, checked against current official docs and the
   versions tested, in `docs/agents/external-docs/`. For each harness: can a
   hook refuse a call, hold a turn's end, and see prompts, results, skill
   loads, subagents, and compactions; which tools skip the hooks; and what
   happens when a hook fails. Start from the table below, and add Hermes,
   which it does not cover.
2. **A disposable prototype** with three parts:
   - a recorder that saves each hook event to a private local file per
     session and builds the event model's turns from it;
   - one entry command that calls the existing core and answers in the
     harness's own format;
   - a data-only profile per harness: event names, tool names mapped to call
     kinds, field names, and the answer format.
3. **A comparison with today's adapter.** In Claude Code, the recorder and
   the transcript reader judge the same events, and every difference is
   explained.
4. **Three live trials**, chosen by the maintainer on 2026-12-22:
   - **DeepSeek Harness**, through its Claude Code hook bridge. It sends no
     transcript path, so it tests the recorder directly.
   - **Pi Agent**, whose extensions are code instead of command hooks.
   - **Orca**, running Claude Code and DeepSeek Harness in separate
     worktrees. This shows whether each agent's hooks still work when
     another program launches it.

   Codex gets no live trial here, because no account is available for it. Its
   profile is checked only against documented events and is reported as
   unproven.
5. **A verdict** for the maintainer: build it, build a narrower version, or
   keep one adapter per harness. It says what happens to the held Tickets
   084 and 085, and what the follow-up spec must settle.

## Starting Evidence

Read from official docs on 2026-12-22, and not yet tested live.

| Harness | Refuse a call | Hold a turn's end | Known limits |
| --- | --- | --- | --- |
| Codex [H1] | Yes | Yes, by continuing the turn | Hosted tools skip hooks; the docs call hooks a guardrail, not a full boundary |
| Gemini CLI [H3] | Yes | Yes, by a retry | The compaction event is advisory |
| GitHub Copilot [H4] | Yes | Yes, up to 8 times in a row | A crashing pre-call hook refuses the call |
| Cursor [H5] | Yes | Yes, by a follow-up message | Loads a user's Claude Code hooks by default, but maps their reason to the user's message, so the agent may not see it |
| Grok Build terminal [H6] | Yes | No: output is ignored there | Also reads Claude Code hook files |
| DeepSeek Harness [H2] | Yes, through a bridge | Yes, by another step | No compaction event; empty transcript path |
| OpenCode [H7] | Yes, in the permission hook | None found | Plugins, not commands; skipped when a configured rule already denies |
| Pi Agent [H8] | Yes | Partly: it can ask for one more request | Extensions, not commands |

Orca needs no profile of its own: it launches other agents, DeepSeek Harness
among them [H9], and runs their hooks, as
[ADR 0004](../docs/adr/0004-portable-enforcement-core.md) records.

DeepSeek Harness's bridge leaves out fields the closeout may rely on: it
never says that a turn was already continued by a hook, and it does not send
the last reply. A hold that repeats without its own limit would keep the
agent running [H2].

## Safety For The Live Trials

- DeepSeek Harness is an experimental preview with no security audit, and
  its own notice advises a disposable environment. Use a throwaway project
  with no secrets in it.
- Orca starts agents with their permission prompts switched off by default
  [H9]. Switch that setting to Manual before the first run.
- Hold the closeout only with a limit on repeats, so a trial cannot loop and
  spend tokens.

## Design Questions The Prototype Must Settle

- **Where a route or skip line goes** when shell calls have no description
  field and reply text reaches a hook only at the turn's end.
- **What counts as loading a skill** when the harness has no skill tool and
  the agent simply reads `SKILL.md`.
- **What the recorder does about gaps:** a session resumed on another
  machine, hooks installed mid-session, a compaction nobody reports, and
  calls that run at the same time.
- **Who wrote a prompt.** Where a harness does not say, no typed override
  counts, so what can a person do about a wrong hold?
- **How to avoid judging a call twice** where a harness also loads the
  user's Claude Code hooks.
- **Who is judged when one agent runs another.** An experimental DeepSeek
  Harness provider hands tasks to the installed Claude Code or Codex [H10].
  Is that a spawn, a separate session, or both?
- **What is left for a harness with no hooks.** Compare Git hooks, which work
  under any agent but see only commits and pushes, with written instructions
  alone.

## Recommended First Reads

- `stack/enforcement-contract.md`: What An Adapter May Leave Out, and Calling
  The Core.
- `adapters/writing-an-adapter.md` and `adapters/example/`: the current guide
  and the smallest working adapter.
- `docs/adr/0004-portable-enforcement-core.md`: the event model and the 2026-11
  comparison of harnesses.
- `docs/adr/0003-opt-in-framework-enforcement-adapters.md`: the rules every
  adapter keeps.
- `tickets/084-pi-agent-adapter.md` and `tickets/085-opencode-adapter.md`.

## Relevant Source Links

- [H1] Codex hooks: <https://learn.chatgpt.com/docs/hooks>
- [H2] DeepSeek Harness, Claude Code hook bridge:
  <https://github.com/deepseek-ai/deepseek-harness/tree/HEAD/packages/experimental/hooks-claude-code>
- [H3] Gemini CLI hooks reference:
  <https://geminicli.com/docs/hooks/reference/>
- [H4] GitHub Copilot hooks reference:
  <https://docs.github.com/en/copilot/reference/hooks-reference>
- [H5] Cursor, third-party hooks:
  <https://cursor.com/docs/reference/third-party-hooks>
- [H6] Grok Build terminal hooks:
  <https://docs.x.ai/build/features/hooks>
- [H7] OpenCode server plugins:
  <https://opencode.ai/docs/build/plugins/server>
- [H8] Pi Agent extensions: <https://docs.pi.dev/latest/extensions>
- [H9] Orca, supported agents: <https://orca.dev/docs/agents/supported>
- [H10] DeepSeek Harness, delegation to Codex and Claude Code:
  <https://github.com/deepseek-ai/deepseek-harness/tree/HEAD/packages/experimental/subagent-oar>

## Acceptance Criteria

- [ ] The support matrix covers every harness above plus Hermes. Each claim
      has a source and a date, and says whether it was tested live or only
      read.
- [ ] Through the recorder, the prototype runs all the conformance scenarios
      and reports each pass, each failure, and why.
- [ ] In Claude Code, the recorder and today's adapter are compared on the
      same sessions, with every differing decision listed and explained.
- [ ] DeepSeek Harness and Pi Agent each show a hold and its clearing in a
      live session. A trial that could not run is reported as unproven.
- [ ] In Orca, Claude Code and DeepSeek Harness each show the same hold and
      its clearing in their own worktree, and neither session's record mixes
      with the other's.
- [ ] A closeout hold in DeepSeek Harness stops repeating at its limit.
- [ ] Adding a harness's profile changed no rule and no code in the recorder,
      or the report says what had to change.
- [ ] Each design question has an answer backed by the prototype, or is named
      as open.
- [ ] No decision depends on which model is running.
- [ ] The added time per tool call is measured against today's adapter, with
      run counts and spread.
- [ ] The maintainer's verdict is recorded in this ticket's closeout.

## Expected Proof

- The conformance runner's report, through a translator for the prototype.
- The comparison report from Claude Code, with private details removed.
- The live sessions, run by the maintainer.
- The repo checks in `AGENTS.md` for the tracked documents.

## Blocked By

- `tickets/archive/083-adapter-guide-and-worked-example.md`

## Scope Exclusions

- Production code. The prototype stays out of `adapters/` and is deleted or
  rebuilt after the verdict.
- Replacing or changing the installed Claude Code adapter.
- New rules, or changes to the core, the contract, or the event model. A
  needed change is reported as a finding.
- Recording the model and harness version in the usage log, which is separate
  work.
- An installer or automatic harness detection, which ADR 0002 excludes.
- Saving session content outside the user's machine. The recorder's files are
  private and temporary.
