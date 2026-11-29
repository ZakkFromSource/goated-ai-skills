# Ticket 139: The Trust Config And Tier Resolution

## Parent Spec

`docs/specs/2026-11-29-model-tiered-autonomy.md` (R3, R4, R5; AC2, AC3,
AC4, AC8, AC10)

## Type

AFK. Decisions D3, D7, D8, D10, D11, D14 and D19 (the maintainer,
2026-11-29).

## What To Build

The user-level trust config, and the router that reads it. They are one
ticket because the router's resolution is the config's only reader in
version 1.

- **The schema**, under `stack/schemas/`, for `~/.goated/trust.yaml`: tier
  assignments by model family pattern or exact model name; grants and push
  guard settings keyed by project path or remote URL. Model entries leave
  room for track 2's per-role lists. `GOATED_TRUST_CONFIG` points to
  another path when set.
- **Tighten-only projects.** A project-level file may lower the tier, add a
  guard, or remove a grant. One that would loosen anything is rejected, and
  the session keeps the user-level value. The validator checks the schema,
  and tests cover a valid config, a loosening project file and a tightening
  one.
- **Tier resolution in `using-goated-ai-skills`:**
  1. A tier the user declares, in the config for the session or in a
     prompt, wins.
  2. Otherwise the agent reads the model name the harness states and looks
     it up in the config.
  3. Only an exact model name stated by the harness can reach `trusted`. A
     name the agent infers, or one that matches only a family pattern
     without the harness stating it, caps at `balanced`.
  4. With no model name, or no config, the tier is `guarded`.
- **The envelope** records the resolved tier and its basis (declared,
  harness-stated, capped, or unknown), and never a model name. The router's
  guardrail and approval step change to match the ADR from Ticket 138, and
  the router stays within its word budget.
- **`docs/install.md`** describes the config, its location and the
  variable, and what each supported framework needs for the `autonomous`
  mode to work, such as a standing grant for commits where a harness
  requires one.

## Recommended First Reads

- The parent spec: R3, R4, R5, Constraints, Architecture and the first risk.
- The ADR and policy text from Ticket 138.
- `stack/schemas/` and how `scripts/validate_skills.py` loads schemas.
- `skills/agent-workflows/using-goated-ai-skills/SKILL.md`: Workflow steps
  2 and 5, Output Contract and Guardrails.
- `stack/fixtures/routing/` and how the router's word budget is checked.
- `docs/install.md`: Integrated Stack Installation and the framework notes.

## Acceptance Criteria

- [ ] The schema exists, and tests show a valid config passing, a project
      file that loosens a value rejected, and a project file that tightens a
      value applied. `GOATED_TRUST_CONFIG` is honored.
- [ ] Routing fixtures show each case resolving to the right tier and basis:
      declared, harness-stated `trusted`, capped at `balanced`, and unknown
      resolving to `guarded`. No fixture's envelope contains a model name.
- [ ] The router's guardrail matches the ADR, and the router stays within
      its word budget.
- [ ] `docs/install.md` describes `~/.goated/trust.yaml`,
      `GOATED_TRUST_CONFIG`, and each framework's needs.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The schema tests, the routing fixtures, and the repo checks in
  `AGENTS.md`, including the context comparison.

## Blocked By

- `tickets/138-trust-tiers-in-the-shared-policy.md`.

## Scope Exclusions

- Detecting the model through an adapter (deferred).
- The evidence loop that suggests tier changes (deferred).
- The autonomy references the router will point to (Ticket 141).
- Syncing installed copies: the lead does that after merging.
