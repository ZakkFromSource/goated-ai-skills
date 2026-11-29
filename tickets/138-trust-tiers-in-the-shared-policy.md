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

- [ ] The ADR exists, is indexed, records the five decisions, and limits
      the superseding to the tier and its basis.
- [ ] `stack/AGENTS.md` defines the three tiers, the `autonomous` mode, the
      push guard, grants, the hard limits and the harness-first rule, and
      carries the candor line.
- [ ] `CONTEXT.md` defines the four terms.
- [ ] The maintainer has accepted the ADR.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, including the context comparison.
- The maintainer's acceptance of the ADR, noted in the closeout.

## Blocked By

- None.

## Scope Exclusions

- The config and the router (Ticket 139) and the push hold (Ticket 140).
- Syncing installed copies: the lead does that after merging.
