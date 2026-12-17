# ADR 0007: Model-Tiered Autonomy

## Status

Accepted on 2026-12-17 by the maintainer, with the spec
[Model-Tiered Autonomy, Track 1](../specs/2026-11-29-model-tiered-autonomy.md)
and Ticket 138. The maintainer settled its decisions in two grills on
2026-11-29.

This ADR supersedes, for one purpose only, the rule that keeps
model data out of the work envelope. That rule appears in:

- the router's Guardrails
  (`skills/agent-workflows/using-goated-ai-skills/SKILL.md`): "Keep the
  envelope free of model, provider, cost, resource-tier, or Factory metrics";
- the V2 spec (`docs/specs/2026-07-25-goated-ai-skills-v2.md`), which
  [ADR 0002](0002-v2-integrated-stack-foundation.md) accepted: its non-goal
  on model tiering, and its exclusion of model capability from the work
  profile and envelope.

The one purpose is recording the session's resolved **trust tier** and its
basis. Everything else in those rules stays in force:

- the envelope records no model name, provider, cost, price, resource tier,
  runtime metric, model ranking, or Factory metric;
- choosing a model or provider per subagent role stays with tiered-autonomy
  track 2, as [ADR 0005](0005-local-software-factory.md) also says.

This ADR does not change [ADR 0004](0004-portable-enforcement-core.md)'s
event model. Track 1 adds no session-model field. Adapter detection, the
event-model version bump it needs, and a new row in ADR 0004's capability
table wait for later research.

## Context

GOATED's shared policy sets consent the same way whatever model runs the
session: four approval modes and a risk-adaptive default
(`stack/AGENTS.md`, Scope, Changes, And Approvals). A proven frontier model
on a long unattended run stops for consents it does not need, while a small
local model gets the same freedom as a frontier one.

Pstack's `poteto-mode` (`cursor/plugins`, commit `4d5593e`) shows the other
end: reversible work proceeds without asking, and only irreversible actions
pause. The maintainer wants that trust for proven frontier models and tighter
consent for weaker ones.

The router's guardrail stands in the way: a tier that depends on the model
must be recorded where skills can read it, and the envelope is that place.

## Decision

1. **The model sets a ceiling (D1).** A session's model sets a ceiling on how
   much the agent may do without asking. Risk flags still tighten consent for
   the action they mark, at every tier.
2. **Tiers pick a default approval mode (D2).** Three tiers, `trusted`,
   `balanced` and `guarded`, pick the default approval modes `autonomous`,
   risk-adaptive, and `approve-batch`. An approval mode the user selects
   explicitly still wins. `autonomous` is a fifth approval mode beside the
   existing four. Small, local and unknown models are `guarded`.
3. **The config is user-level; projects only tighten (D8).** Tier
   assignments, grants and guard settings live in one user-level config,
   outside any target project and outside the installed stack. A
   project-level file may lower the tier, add a guard, or remove a grant. One
   that would loosen anything is rejected, and the user-level value stands.
4. **The session learns its model from the harness (D10).** In version 1 a
   tier the user declares wins. Otherwise the agent reads the model name the
   harness states and looks it up in the config. Only an exact model name the
   harness states can reach `trusted`. A name the agent infers, or one that
   matches only a family pattern, caps at `balanced`. With no name or no
   config, the tier is `guarded`.
5. **Grants live in the user config, keyed by project (D11).** Under
   `autonomous`, messages to people, tracker changes, pushes to public
   remotes, and other external actions need a grant for the project, keyed
   by project path or remote URL. Without one, they need approval as today.
6. **What the envelope records.** The envelope records the resolved tier and
   its basis: `declared`, `harness-stated`, `capped`, or `unknown`. It
   records no model name. Skills read only the resolved tier; the config is
   the one owner of tiers, grants and guard settings.
7. **Hard limits and the harness come first.** Destructive operations,
   credentials, deploys, merges, force-pushes to shared branches, pushes to
   protected branches, and messages to people outside the run always need
   explicit approval. A harness or platform rule that needs approval still
   applies; a tier loosens only GOATED's own gates.

## Considered Options

- **One consent policy for every model.** Rejected: it either slows proven
  models on unattended runs or gives weak models too much freedom.
- **Tiers that replace approval modes.** Rejected (D2): an explicit mode the
  user picks must still win, and risk flags must still tighten.
- **Recording the model name in the envelope.** Rejected: the tier and its
  basis are all a skill needs, and a model name invites the routing and
  ranking fields that stay excluded.
- **Config in each target project.** Rejected (D8): a project, or anyone who
  can edit it, could raise its own trust.
- **Trusting a model name the agent infers.** Rejected (D10): small local
  models can misreport their identity, so only an exact harness-stated name
  reaches `trusted`.
- **Grants in the shared policy or per session.** Rejected (D11): grants are
  personal and per project, so they belong in the user config.
- **Adopting `poteto-mode` as a skill or router.** Rejected (D12): GOATED
  keeps one router; only the autonomy ideas and playbooks are adapted.

## Consequences

- `stack/AGENTS.md` gains the tiers, the `autonomous` mode, the push guard,
  grants, the hard limits and the harness-first rule, and `CONTEXT.md`
  gains trust tier, `autonomous` mode, push guard and grant (Ticket 138).
- The router's guardrail and Step 5 change to match this ADR, the trust
  config gets a schema under `stack/schemas/`, and the install docs say what
  each harness needs (Ticket 139).
- A strict shared-core gate holds force-pushes to shared branches and pushes
  to protected branches at every tier (Ticket 140). It needs no tier, so it
  ships before detection exists.
- Everything else in version 1 is advisory: an agent can skip an advisory
  rule. Enforcement grows once adapters can detect the model.
- A harness may still block what a tier allows; the harness wins.
