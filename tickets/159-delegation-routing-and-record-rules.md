# Ticket 159: Delegation, Routing And Record Rules

## Parent Spec

`docs/specs/2026-11-30-pocock-round-3-adoption.md` (R2, R4; AC2, AC4, AC5,
AC6)

## Type

AFK. Decision D1 (the maintainer, 2026-11-30).

## What To Build

Five small rules, each in the place that owns its job. They share one
ticket because each is a few lines, and together they fit one session.

- **Fresh context for delegated agents.** In `stack/AGENTS.md`, Ownership
  And Delegation: start a delegated agent from a brief and a fresh context,
  and give it the whole conversation only when the brief cannot carry what
  the task needs. A copied conversation passes on the parent's assumptions,
  which defeats independent review and blind evaluation.
- **Read before describing or skipping a skill.** In `stack/AGENTS.md`,
  Routing And Checkpoints, and in `using-goated-ai-skills`: before stating
  what a skill does, or writing a `goated-skip` for it, read that skill's own
  instructions. Registry descriptions are for routing only.
- **Related glossary terms.** In `project-context-calibration`: when a
  definition uses another defined term, mark it as that term and say how
  the two relate.
- **Durable notes as dated history.** In `learning-capture`: a claim about
  code names the date and the commit it held at, with no bare "currently".
  A changed fact gets a new dated claim, and the old one is marked
  superseded, not rewritten.
- **Real ids only.** In `pr-description` and `commit-message`: write an
  issue or pull-request reference only with a real id from that tracker,
  and write a local ticket as "Ticket 128", never "#128".

Wording stays host-neutral. Record the enforcement decision for each rule,
including whether the adapter's skip-line handling or spawn content check
should know the new rules; if any hold text changes, update
`stack/enforcement-contract.md` and its conformance scenarios. Add the
`Unreleased` changelog line.

## Recommended First Reads

- The parent spec: R2 and R4.
- `stack/AGENTS.md`, Ownership And Delegation and Routing And Checkpoints,
  as Ticket 138 left it.
- `skills/agent-workflows/using-goated-ai-skills/SKILL.md`, as Tickets 141
  and 147 left it.
- `skills/agent-workflows/project-context-calibration/SKILL.md` and
  `skills/productivity/learning-capture/SKILL.md`.
- `skills/engineering/pr-description/SKILL.md` and
  `skills/engineering/commit-message/SKILL.md`, as Ticket 132 left them.
- `stack/enforcement-contract.md`, for the skip line and the spawn checks.
- In `mattpocock/skills` (MIT, commit `adadb05`): `ask-matt`, the
  domain-modeling glossary format, `chief-of-staff` ("Write history, not
  the present"), and `wayfinder` (real ids in references).

## Acceptance Criteria

- [ ] Each of the five rules is present in its owner.
- [ ] Fixtures show a `goated-skip` written only after the skipped skill
      was read, and a pull-request body that writes a local ticket as
      "Ticket NNN", each with a near miss.
- [ ] The enforcement decisions are recorded, with contract text and
      conformance scenarios for any changed hold.
- [ ] No host, model or tool name appears as a requirement.
- [ ] Each touched skill stays under the soft line cap; the changelog line
      is added; the three repo checks pass.

## Expected Proof

- The repo checks and the new fixtures, and conformance scenarios if a rule
  changed.

## Blocked By

- `tickets/138-trust-tiers-in-the-shared-policy.md`, which edits
  `stack/AGENTS.md`.
- `tickets/132-sharper-writing-and-clarification-rules.md`, which edits
  `pr-description` and `commit-message`.
- `tickets/141-references-for-long-autonomous-runs.md` and
  `tickets/147-add-idea-refine.md`, which edit the router.
- `tickets/144-goated-adopts-versioned-releases.md`, which creates
  `CHANGELOG.md` for the changelog line.

## Scope Exclusions

- A new skill, or a second router.
- Changes to `subagent-driven-development` beyond what Ticket 130 already
  makes.
