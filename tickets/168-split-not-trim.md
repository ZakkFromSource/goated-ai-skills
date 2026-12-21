# Ticket 168: Word Room Comes From Splitting, Not Trimming Rules

## Parent Spec

None. The Wave 26 retrospective (2026-12-21), proposal 5, accepted by the
maintainer.

## Type

AFK.

## What To Build

The maintainer's standing rule is that a `SKILL.md` over 1,500 words is
split into a reference, never justified. The router alone may reach 1,600
words, and is then pinned on the validator's over-threshold list (decided
2026-12-21). The rule isn't written in the repo; it lives only in a
maintainer handoff.

In Wave 26, two sessions stayed under the limit by cutting rules instead of
splitting:

- Ticket 148 removed three guardrails and a Purpose sentence from
  `standards-and-spec-review`, which ended at 1,498 words.
- Ticket 156 removed a guardrail and a Purpose sentence from
  `project-standards-calibration`, which ended at 1,496.

A reviewer had to check by hand that every removed rule still lived
somewhere else.

Write the rule down where reviewers read it, `docs/agents/project-standards.md`,
as a review-enforced row:
- a `SKILL.md` that would pass 1,500 words is split into a directly linked
  reference, never justified;
- the router's 1,600-word exception, and that it is pinned;
- room under the limit comes from moving a section to a reference, and a
  change that removes a rule names where that rule still lives.

Add a report-only validator line naming skills within 25 words of the
limit, so a ticket can plan a split before it writes.

## Recommended First Reads

- `docs/agents/project-standards.md`, the rule table.
- `scripts/validation/reporting.py`, the word-budget report lines.
- `AGENTS.md`, Editing Rules (the soft 300-line cap and references).
- `tickets/archive/148-review-hygiene-and-stale-docs.md` and
  `tickets/archive/156-onboarding-inventories.md`, the two cases.

## Acceptance Criteria

- [x] The standards profile states the split rule, the router exception,
      and the split-not-trim rule, as review-enforced.
- [x] The validator reports skills within 25 words of 1,500 (report-only,
      never failing). With today's tree it names `standards-and-spec-review`
      and `project-standards-calibration`.
- [x] The compatibility test's expected output is updated through its
      pins; the three repo checks pass.

## Near-Limit Skills On 2026-12-21

The line covers 1,475 to 1,500 words, both ends included. It names the two
expected skills and seven others:

| Skill | Words |
| --- | --- |
| `standards-and-spec-review` | 1,498 |
| `project-standards-calibration` | 1,496 |
| `verification-before-completion` | 1,496 |
| `writing-plans` | 1,496 |
| `review-codebase-architecture` | 1,491 |
| `prototype` | 1,483 |
| `grill-me` | 1,482 |
| `subagent-driven-development` | 1,481 |
| `change-impact-review` | 1,477 |

The line names skills without their counts, so the compatibility test
changes only when a skill enters or leaves the range.

## Older Wording Replaced

The V2 spec's Compression Policy allowed a "recorded justification" above
1,500 words. It now points to the standards profile's row, which owns the
rule. ADR 0008 repeats the old wording and stays as written: accepted ADRs
aren't rewritten, and its decision hasn't changed.

## Expected Proof

- The validator output on `main`, and the repo checks.

## Blocked By

- None

## Scope Exclusions

- Splitting any skill now.
- Making the near-limit line fail.
