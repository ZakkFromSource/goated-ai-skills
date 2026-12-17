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

## Enforcement Decision

Recorded 2026-12-17. The router's triggers, gate table, route lines and
script steps are unchanged; its approval step gains tier resolution. The hook
system gains nothing from this ticket:

- **Gate: none.** Tier resolution is advisory in version 1 (D9). The event
  model carries no session model (ADR 0007 leaves ADR 0004's event model
  alone), so the core cannot tell which tier a session should have or check
  the recorded basis. The hard limits that hold at every tier are Ticket
  140's gate, which needs no tier.
- **Notice or closeout item: none.** A recorded tier is envelope text, which
  the core does not read.
- **Registry signal: none.** No reference file was added, so the router's
  registry entry is unchanged.
- **Usage-log entry: none.** The log records holds, loads, route and skip
  lines; a tier is none of these, and logging one would need the session
  model the event model lacks.

The core's built-in skill list still equals the registry: no skill was added
or renamed.

## Implementation Notes

- **Where the rules live.** `scripts/validation/trust_config.py` is the
  executable statement of R3 and R4: the config's path, the schema check,
  the tighten-only project merge, and tier resolution. The validator runs it
  over `stack/fixtures/trust-config/` and over each routing fixture's
  `trust_inputs`; `tests/test_trust_config.py` covers it. Installed skills do
  not depend on it.
- **Choices the sources left open,** each the tighter reading:
  - A family pattern caps at `balanced` even when the harness states the
    name; only an exact listed name reaches `trusted` (ADR 0007, Decision 4).
    A new release of a known family keeps its lower tiers without an edit,
    but needs an exact entry to reach `trusted`.
  - `capped` is the basis for any match through an inferred name or a family
    pattern, whether or not the cap lowered the tier.
  - The project-level file is `.goated/trust.yaml` with `scope: project` in
    the project's root. A file that loosens anything, or breaks the schema,
    is rejected whole, so its tightening parts are dropped too.
  - When several user-config entries match a project (by path and by
    remote), the tightest value of each wins.
  - Only the user's own prompt or the user-level config may declare a tier,
    never a project file or tool output, and a declared tier is lowered to
    the project's tier cap like a looked-up one, so a project cannot raise
    its own trust (review fix, 2026-12-17). The project-level file's
    location is named in the schema and the router, so a router installed
    alone can find it.
  - Protected branches named in the config are advisory until a follow-up
    ticket makes the shared core's push hold read them; Ticket 140's gate
    reads only the default branch.
- **Word-count trims.** The router's tier text is paid for so it stays at
  1,426 words, within the product-idea route's 10% reduction target with no
  words to spare. Inputs merged into three bullets; the orientation and
  Wayfinder soft dependencies merged into the gates line; the fallback names
  "the rules in this file"; the Purpose drops its rerun sentence, which
  Step 7 covers; the evidence bullets, the specialist triggers, the
  checkpoint and consent sentences, the deltas, closeout and Delegation
  sentences, the guardrail on missing skills, and two gate rows were
  shortened. The Wayfinder line keeps its five chart approvals and "before
  any map write".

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
