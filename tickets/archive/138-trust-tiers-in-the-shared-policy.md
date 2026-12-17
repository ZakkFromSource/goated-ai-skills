# Ticket 138: Trust Tiers In The Shared Policy

## Parent Spec

`docs/specs/2026-11-29-model-tiered-autonomy.md` (R1, R2, R5; AC1, AC4,
AC9, AC10). Also the shared-policy row of R6 in
`docs/specs/2026-11-29-pstack-selective-adoption.md` (AC6), since this
ticket edits `stack/AGENTS.md` anyway.

## Type

HITL. The maintainer accepts the new ADR before the ticket closes.
Decisions D1, D2, D5, D6, D6b, D8, D10, D11, D19 and D20 (the maintainer,
2026-11-29).

## What To Build

The decision record and the policy text for model-tiered autonomy.

- **A new ADR**, numbered after the last in `docs/adr/`, that supersedes
  the router's rule keeping model and provider data out of the work
  envelope, for one purpose only: recording the resolved trust tier and its
  basis. It records D1, D2, D8, D10 and D11, says cost, provider and
  resource metrics stay excluded, and is indexed in `docs/adr/README.md`.
- **`stack/AGENTS.md`**, in its approval section:
  - the three tiers, `trusted`, `balanced` and `guarded`, each picking a
    default approval mode, with an explicitly selected mode still winning
    and risk flags still tightening per action;
  - the fifth approval mode, `autonomous`: reversible writes, local commits,
    pushes of the agent's own unprotected branches, and pull requests,
    without asking;
  - the push guard, on by default, and grants for messages, tracker changes
    and other external actions;
  - the hard limits that always need approval, and the rule that harness
    and platform rules outrank the tier.
- **`stack/AGENTS.md`**, under Communication, from the Pstack spec: a
  recommendation is a judgment, so decline scope that does not earn its
  place.
- **`CONTEXT.md`** defines trust tier, `autonomous` mode, push guard and
  grant.

The router's own text changes in Ticket 139, not here.

## Recommended First Reads

- The tiered-autonomy spec: R1, R2, R5, Decisions and Constraints.
- `docs/adr/README.md`, `docs/adr/0004-portable-enforcement-core.md`, and
  how earlier ADRs mark superseding.
- `stack/AGENTS.md`: Scope, Changes, And Approvals, and Communication And
  Closeout.
- `skills/agent-workflows/using-goated-ai-skills/SKILL.md`: Guardrails.
- `CONTEXT.md`.

## Acceptance Criteria

- [x] The ADR exists, is indexed, records the five decisions, and limits
      the superseding to the tier and its basis.
- [x] `stack/AGENTS.md` defines the three tiers, the `autonomous` mode, the
      push guard, grants, the hard limits and the harness-first rule, and
      carries the candor line.
- [x] `CONTEXT.md` defines the four terms.
- [x] The maintainer has accepted the ADR.
- [x] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, including the context comparison.
- The maintainer's acceptance of the ADR, noted in the closeout.

## Closeout

- The maintainer accepted ADR 0007 on 2026-12-17.
- The shared policy grew from 1,200 to 1,402 words, above its 800-1,200
  report-only target. The maintainer accepted the overage, and the two tests
  that pin the count and the validator's report line now expect 1,402.
- The hard limits now sit in the existing approval paragraph. After review,
  it again covers external publication in every mode (only an `autonomous`
  project grant can stand in for it) and pushes to or rewrites of protected
  branches. It also states the fallback tiers, and says that a grant never
  covers a hard limit.
- Until Ticket 139 lands, the router's guardrail still says to keep model
  data out of the envelope; ADR 0007 supersedes it for the tier and its basis.

## Hook Support

Decision: none in this ticket. It adds, renames or retriggers no skill and
changes no route, ticket order or script step; it adds policy text, an ADR
and glossary terms. The tiers and grants are advisory in version 1, and the
one enforced part, the hold on force-pushes to shared branches and pushes to
protected branches, is a strict shared-core gate that Ticket 140 adds with
its contract text and conformance scenarios. The router's tier resolution
and any registry signal for it belong to Ticket 139.

## Blocked By

- None.

## Scope Exclusions

- The config and the router (Ticket 139) and the push hold (Ticket 140).
- Syncing installed copies: the lead does that after merging.
