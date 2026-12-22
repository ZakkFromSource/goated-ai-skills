# Ticket 149: Trigger-Collision Check

## Parent Spec

`docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R5; AC6, AC11)

Also `docs/specs/2026-11-30-deterministic-skills.md` (R5; AC6).

## Type

AFK. Decision D12 (the maintainer, 2026-11-30).

## What To Build

First record whether any supported framework routes from skill descriptions
alone. If none does, record that and stop, keeping only the ledger below.

Otherwise, a check under `scripts/validation/` that scores each skill
description against positive and negative sample prompts kept under
`stack/fixtures/routing/`, and prints a warning naming the skill and prompt
when a skill misses its own prompts or outranks the right one. Warnings do
not change the validator's exit code; this is its first warning class.

**Amended after review (approved by the maintainer, 2026-12-21):** the
validator prints setup faults, such as a skill with no sample prompts, in full,
and only counts the score warnings. `--trigger-warnings` lists each one with
its skill and prompt. The exit code stays unchanged either way.

Either way, add a short ledger of description edits rejected on evaluation
evidence, with column headings.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** The check is
maintainer tooling, not a skill script, so it has no registry `kind`. Its
scoring is deterministic: the same descriptions and prompts give the same
ranking, pinned by its tests.

## Recommended First Reads

- The parent spec: R5 and AC6.
- `scripts/validate_skills.py`, `scripts/validation/routing.py` and
  `stack/fixtures/routing/`.
- `skills/agent-workflows/framework-agnostic-skill-creator/references/skill-evaluation.md`.
- In agent-skills (MIT, commit `e997ac5`): `evals/README.md` (Tier 2) and
  `evals/skill-impact.md`.

## Acceptance Criteria

- [ ] The framework finding is recorded.
- [ ] Either the check is skipped with that reason, or each skill's positive
      prompts rank it first or a warning counts it, `--trigger-warnings`
      names each warning's skill and prompt, setup faults print in full by
      default, and the exit code is unchanged.
- [ ] The rejected-edit ledger exists with its column headings.
- [ ] The three repo checks pass.
- [ ] If the check is built, tests show the same descriptions and prompts
      give the same ranking on repeated runs (deterministic-skills R5).

## Expected Proof

- The validator run showing warnings or none, and the repo checks.

## Blocked By

- Pstack Tickets 133, 134, 135 and 136, and Tickets 143, 146 and 147, so
  every new skill is in the catalog.

## Outcome

- **Framework finding (2026-12-21):** Claude Code and OpenCode list each
  skill's name and description to the model before it reads any body, so the
  check was built. Codex has listed names only by default since CLI 0.176.0,
  and Hermes shows the first 60 characters. Sources and the ledger are in
  `docs/agents/skill-descriptions.md`.
- **Name and description:** the check scores both, because that is what those
  frameworks list.
- **First run:** 49 warnings over 245 prompts for 49 skills. 38 of the 147
  positive prompts miss their skill, and 11 of the 98 negative prompts rank it
  above the owner. No description or prompt was changed to clear one.
- **Review (2026-12-21):** the 49 warnings were 9,190 of the validator's
  12,004 bytes of output. Of 17 the reviewer sampled, 13 were word
  coincidences, 2 were real description gaps and 2 were arguable. More stop
  words barely helped, so the output changed, not the scoring.
- **Follow-ups, not done here:** two descriptions lack words people use.
  `receiving-code-review` lacks "PR", "comments" and "reviewer".
  `write-a-spec` lacks "PRD" and "requirements".
- **Enforcement decision:** none. The check is maintainer tooling and changes
  no skill, trigger or route.

## Scope Exclusions

- Making warnings fail the build.
