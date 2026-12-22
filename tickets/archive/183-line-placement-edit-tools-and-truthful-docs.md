# Ticket 183: Line Placement, Edit Tools First, And Truthful Docs

## Parent Spec

`docs/specs/2026-12-22-hook-friction-round-8.md` (R5 to R7; AC8, AC9, AC11)

## Type

AFK. The parent spec records R5 to R7 as lead decisions, approved with it on
2026-12-22.

## What To Build

Agents meet two rules before a hold teaches them, and the public docs stop
denying that the adapter exists. No core or adapter code changes.

- **Where a route line goes (R5).** The router's output contract says to write
  the line in a call's own field, such as its description or a skill load's
  arguments, and to use message text only where the framework is known to
  keep it.
- **Edit tools first (R6).** The shared policy says that where the framework
  has file edit tools, agents change code with them, even if the framework
  suggests shell edits, and use a script only for a mechanical rewrite across
  many files. `software-design-principles` keeps its own line and gains the
  same condition, so it still works alone.
- **Truthful public docs (R7).** `README.md`, `docs/install.md`, and
  `docs/how-to-use.md` say that the enforcement adapter and the tools exist,
  are opt-in, and are needed by no skill. The README's repo map lists
  `adapters/` and `tools/`. No page calls the shipped hooks out of scope.
  What is still excluded, such as framework detection and factory
  orchestration, stays listed.

The skill and policy text names no framework, tool, or model. Both the router
and the shared policy are near their size limits, so cut words that carry no
rule to make room.

Hook decision: none needed, so no new gate, notice, closeout item, registry
signal, or usage-log entry. The `scripted-edit` gate and the route-line gate
already enforce these rules, and no trigger, route order, or script step
changes.

## Recommended First Reads

- The parent spec: R5 to R7, and the Problem items on lost route lines,
  scripted edits, and the public docs.
- `skills/agent-workflows/using-goated-ai-skills/SKILL.md`: Output Contract.
- `stack/AGENTS.md`: the skip-line paragraph under Routing And Checkpoints,
  and Readability And Proof.
- `skills/engineering/software-design-principles/SKILL.md`: Guardrails.
- `adapters/README.md` and `tools/README.md`: what the public docs should say.
- `docs/adr/0003-opt-in-framework-enforcement-adapters.md` and
  `docs/adr/0005-local-software-factory.md`: what is opt-in, and what stays
  excluded.
- `docs/adr/0008-router-measured-apart-with-a-word-cap.md`: the router's cap.

## Acceptance Criteria

- [x] The router, the shared policy, and `software-design-principles` carry
      the new text, and it names no framework, tool, or model.
- [x] The router stays within its 1,600-word cap, and the shared policy is no
      longer than 1,508 words. No rule was dropped to make room, and the
      closeout lists each cut. (Router 1,585; shared policy 1,508.)
- [x] A search of the three public pages finds no statement that the repo
      ships no hooks, and none that calls the shipped hooks out of scope.
- [x] The README's repo map lists `adapters/` and `tools/`, and every link in
      the changed text resolves.
- [x] Registry entries and fixtures that quote changed text are updated. (A
      search found none that quote it.)
- [x] The repo checks in `AGENTS.md` pass. (The validator, the context
      comparison, and the test modules for the changed files pass. The full
      suite runs at the merge.)

## Expected Proof

- The repo checks in `AGENTS.md`, including the context comparison.
- A manual read of each changed paragraph against the spec, and of the shared
  policy before and after, to confirm no rule was lost.

## Blocked By

- None

## Scope Exclusions

- A general trim of the shared policy to its word target.
- New install steps, or a rewrite of the guides.
- The router's coverage of the onboarding skills.
- `verification-before-completion`, which is Ticket 182's.
