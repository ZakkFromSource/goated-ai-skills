# Ticket 130: Delegation, Retrieval And Blind Evaluation

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R6, R7; AC6, AC7,
AC10)

## Type

AFK. Decision D1 (the maintainer, 2026-11-29).

## What To Build

Three upgrades from Pstack's delegation and evaluation practice.

- **`subagent-driven-development`**: declare a race's selection rule (first
  pass, rank all, or best of) before spawning. A result missing the commits
  or method its brief named is respawned once, then recorded as a gap, and a
  gap never counts as a pass. A worker lists every issue it can prove, not
  just the first. The brief's bar is the whole bar, so workers add no review
  rounds of their own.
- **`knowledge-retrieval`**: commit history and pull request discussion
  become a source family for questions about why something is built a
  certain way. Cite what the authors wrote, mark inference, and say what
  the record does not answer.
- **`framework-agnostic-skill-creator`**, in its skill-evaluation
  reference: keep evaluation words out of anything candidates see; use an
  organic user prompt; never ask candidates which skills they applied; the
  judge sees sanitized labels, not model names; grade skill-following from
  what was read and done, not self-report.

Record the R7 enforcement decision for each, including whether
`review-intake` or the spawn content check needs to know the new
`subagent-driven-development` rules. The spec's shared-policy line on
candor is in Ticket 138, which edits `stack/AGENTS.md` anyway.

## Recommended First Reads

- The parent spec: R6's rows for these three skills, and R7.
- `skills/engineering/subagent-driven-development/SKILL.md` and its
  implementer and reviewer prompts.
- `skills/productivity/knowledge-retrieval/SKILL.md`.
- `skills/agent-workflows/framework-agnostic-skill-creator/references/skill-evaluation.md`.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/swarm/SKILL.md`, `skills/why/SKILL.md`,
  `skills/poteto-mode/worker.md` and `skills/poteto-mode/playbooks/eval.md`.

## Acceptance Criteria

- [ ] Each of the three upgrades is present in its file.
- [ ] Fixtures show a worker result missing its named method recorded as a
      gap, not a pass, and a "why" question routed to the commit and pull
      request record.
- [ ] The R7 decisions are recorded, with contract and scenarios for any
      enforced change.
- [ ] Each changed skill stays under the soft line cap, and the repo checks
      in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, and the new fixtures.

## Blocked By

- None.

## Scope Exclusions

- Model routing for subagents (tiered-autonomy track 2).
- Syncing installed copies: the lead does that after merging.
