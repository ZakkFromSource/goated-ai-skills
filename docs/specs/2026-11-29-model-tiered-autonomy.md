# Model-Tiered Autonomy, Track 1

## Status

Approved, 2026-11-29, and sliced into Tickets 138 to 142
([order](../../tickets/model-tiered-autonomy-order.md)). The maintainer settled the
design in a grill on 2026-11-29, and a second grill the same day answered
every open question ([Decisions](#decisions)). Choosing models per
subagent role is a separate, later track that shares this spec's model
registry. Written beside
[Selective Pstack Skill Adoption](2026-11-29-pstack-selective-adoption.md),
which supplies the source of the autonomy ideas.

## Mode

Full.

## Problem

GOATED's shared policy sets consent the same way whatever model runs the
session. It offers four approval modes and a risk-adaptive default
(`stack/AGENTS.md`, Scope, Changes, And Approvals). A proven frontier model
on a long unattended run stops for consents it does not need, and a small
local model gets the same freedom as a frontier one.

Pstack's `poteto-mode` shows the other end: reversible work proceeds without
asking, and only irreversible actions pause. The maintainer wants that level
of trust for proven frontier models and tighter consent for weaker ones.

Two current rules stand in the way. The router keeps the work envelope free
of model and provider data
(`skills/agent-workflows/using-goated-ai-skills/SKILL.md`, Guardrails). The
enforcement event model carries no session model, and ADR 0004's table of
what each harness can supply has no row for one
(`docs/adr/0004-portable-enforcement-core.md`).

## Goals

- A session's model sets a ceiling on how much it may do without asking.
- Proven frontier models finish an unattended run with pushed branches and
  open pull requests, and no prompts.
- Small, local, and unknown models stop for batch approval.
- The hard limits hold at every tier, and the harness's own rules always win.
- The design works in any framework, before any adapter can detect the model.

## Non-Goals

- Choosing a model per subagent role, ranked fallback lists, and review
  panels. These are track 2.
- Detecting the session model through adapters. This needs research first.
- Changing tiers automatically from evidence.
- Changing a harness's own permission settings.
- Recording cost, provider, or resource metrics.
- A skill named `poteto-mode`.

## Requirements

### R1: Trust tiers

The shared policy defines three trust tiers. Each picks a default approval
mode. An approval mode the user selects explicitly still wins.

| Tier | Which models | Default approval mode |
| --- | --- | --- |
| `trusted` | Models the user has assigned this tier, when the harness states the exact model name | `autonomous` |
| `balanced` | Models assigned this tier, and any model capped by R4 | Risk-adaptive, as today |
| `guarded` | Small, local, and unknown models | `approve-batch` |

The tier is a ceiling. Risk flags still tighten consent for the action they
mark, at every tier.

### R2: The `autonomous` approval mode

The policy adds a fifth approval mode, `autonomous`. It lets the agent make
reversible project writes, make local commits on branches that are not
protected, push its own branches that are not protected, and open pull
requests, all without asking, then report what it did.

- **Push guard, on by default.** Before each push, the agent runs a secret
  and privacy check. A push to a public remote needs a grant for that
  project. Only the user-level config can turn the guard off for a project.
- **Grants.** Messages to people, tracker changes, and other external actions
  need a grant for the project. Without one, they need approval as today.
- **Hard limits.** Destructive operations, credentials, deploys, merges,
  force-pushes to shared branches, pushes to protected branches, and messages
  to people outside the run always need explicit approval.
- **Harness first.** A harness rule that needs approval, such as one about
  commits or messages, still applies. The policy says so, and says that a
  tier loosens only GOATED's own gates.

### R3: The user trust config

A user-level config holds tier assignments, grants, and guard settings. A
schema under `stack/schemas/` defines it.

- Tiers are assigned by model family pattern or exact model name, so a new
  release of a known family needs no edit.
- Grants and guard settings are keyed by project path or remote URL.
- A project-level file may only tighten: lower the tier, add a guard, or
  remove a grant. A project-level file that would loosen anything is
  rejected, and the session keeps the user-level value.
- The config is `~/.goated/trust.yaml` in the user's home folder, the same
  for every framework. An environment variable, `GOATED_TRUST_CONFIG`, may
  point to another path. It is kept apart from the installed stack, which
  syncing overwrites.

### R4: Tier resolution in version 1

1. A tier the user declares, in the config for the session or in a prompt,
   wins.
2. Otherwise the agent reads the model name the harness states and looks it
   up in the config.
3. Only an exact model name stated by the harness can reach `trusted`. A name
   the agent infers, or one that matches only a family pattern without the
   harness stating it, caps at `balanced`.
4. With no model name, or no config, the tier is `guarded`.

The work envelope records the resolved tier and its basis: declared,
harness-stated, capped, or unknown. It records no model name.

### R5: ADR and router change

A new ADR supersedes the router's no-model-metadata guardrail for this one
purpose: recording the resolved trust tier and its basis. It records
decisions D1, D2, D8, D10, and D11. The router's guardrail and Step 5 change
to match. Cost, provider, and resource metrics stay excluded.

### R6: Enforced hard limits

A new strict gate in the shared core holds, at every tier:

- a force-push to a shared branch;
- a push to a protected branch.

Protected branches are the repository's default branch plus any the config or
project names. A branch is shared when it had a remote-tracking ref before
this session first pushed it. The core reads local refs only, never the
network, and saves the branches the session pushed first with its session
facts. A branch an earlier session pushed counts as shared.

A person's prompt clears the hold for its turn with a phrase naming the
branch, in either form: `push to <branch>` or `allow push to <branch>` for a
push, and `force-push to <branch>` or `allow force-push to <branch>` for a
force-push. `push main` names the default branch. A negated phrase, such as
"don't push to main", does not count, as with the existing overrides.
Ticket 169 widens the phrases to any plain request for the push, as the
enforcement contract's Overrides section states. The
gate needs no tier, so it ships
before detection exists. `stack/enforcement-contract.md` states it, and
conformance scenarios under `stack/fixtures/enforcement/` cover holding,
each way it clears, and near misses: a push to an unprotected branch, a
force-push to a branch the session created, and a dry run.

The rest of R1 to R4 is advisory in version 1.

### R7: References for long autonomous runs

Four Pstack playbooks are rewritten as references, loaded only when the tier
or mode allows unattended work:

- autonomous run: keep going without stopping, and wake on a schedule only
  where the harness supports it;
- pause safely: stop at a safe boundary and leave a resume note;
- shipping: verify a green set of branches independently before landing;
- babysit: drive a pull request to merge-ready by fixing conflicts, review
  threads, and checks, without merging.

Each goes with the skill that already owns its job, registered as a
`references` entry with its signal:

| Reference | Owning skill |
| --- | --- |
| Pause safely | `handoff` |
| Babysit | `receiving-code-review` |
| Shipping | `verification-before-completion` |
| Autonomous run | `using-goated-ai-skills`, which also points to the other three when the `autonomous` mode is active |

### R8: `automate-me`

A new skill, reshaped from Pstack's `automate-me`, drafts the user's trust
config and memory notes from how they work.

- It runs only when the user asks.
- It reads history only for the current project, from a location the adapter
  or the user supplies.
- A habit is proposed only when it appears in at least two separate slices of
  history.
- It asks a few structured questions for what history cannot show.
- Rules such as tiers and grants go into a drafted config. Softer habits go
  into memory notes. Nothing is saved without the user's approval.

Unlike Pstack's original, it never writes a mode skill or a router.

## Acceptance Criteria

- [ ] AC1: `stack/AGENTS.md` defines the three tiers, the `autonomous` mode,
      the push guard, grants, the hard limits, and the harness-first rule.
- [ ] AC2: The trust-config schema exists, and tests show a valid config
      passing, a project file that loosens a value rejected, and a project
      file that tightens a value applied.
- [ ] AC3: Routing fixtures show each R4 case resolving to the right tier and
      basis: declared, harness-stated `trusted`, capped at `balanced`, and
      unknown resolving to `guarded`. No fixture's envelope contains a model
      name.
- [ ] AC4: The new ADR is accepted and indexed in `docs/adr/README.md`, and
      the router's guardrail matches it.
- [ ] AC5: The R6 gate is in the shared core, stated in the enforcement
      contract, and covered by conformance scenarios for holding, each clear
      way, and the named near misses.
- [ ] AC6: The four R7 references exist, are registered with signals, and
      keep their skills under the soft line cap.
- [ ] AC7: The R8 skill is implemented, registered, documented, and covered by
      fixtures showing a single-slice habit dropped and no write before
      approval.
- [ ] AC8: The install docs describe `~/.goated/trust.yaml` and
      `GOATED_TRUST_CONFIG`, and what each supported framework needs for the
      `autonomous` mode to work.
- [ ] AC9: `CONTEXT.md` defines trust tier, `autonomous` mode, push guard,
      and grant.
- [ ] AC10: `uv run python scripts/validate_skills.py`,
      `uv run python -m unittest discover -s tests -v`, and
      `uv run python scripts/compare_v1_v2_context.py` pass after each
      ticket.

## Proof Surface

The validator and unit tests for the schema, routing fixtures for tier
resolution, and the enforcement conformance scenarios for the R6 gate.

## Constraints

- Installed skills must not depend on this repository's root files.
- Everything works without an adapter, except the R6 gate.
- The config is user-level and never tracked in a target project.
- Track 1 must not block track 2: the config's model entries are written so
  that role lists can be added later.

## Decisions

From the maintainer's grill, 2026-11-29.

| # | Decision | Outcome |
| --- | --- | --- |
| D1 | What sets the tier | The model sets a ceiling; risk flags still tighten per action |
| D2 | Tiers and approval modes | The tier picks the default mode; an explicit mode wins; `autonomous` is a fifth mode |
| D3 | Who decides a model's tier | The user assigns tiers; evidence may later suggest changes for approval |
| D4 | Per-role model selection | A separate track 2, sharing the model registry |
| D5 | Number of tiers | Three, with unknown models in the lowest |
| D6 | What `autonomous` may do | Reversible writes, local commits, pushes of the agent's own unprotected branches, and pull requests; messages and tracker changes need a grant |
| D6b | Push guard default | On; turned off for a project only in the user config |
| D7 | Detection in version 1 | Declared tier first; adapter detection later, with declaration kept as fallback |
| D8 | Where config lives | User level; projects may only tighten |
| D9 | Enforcement in version 1 | Advisory, plus enforced hard limits at every tier |
| D10 | How a session learns its model | Self-report from the harness, with `trusted` only for an exact harness-stated name |
| D11 | Where grants live | User config, keyed by project |
| D12 | What to take from `poteto-mode` | No router or skill; its autonomy section and four playbooks |
| D13 | Where `automate-me` writes | Drafted config and memory notes, after approval |
| D14 | Config file | `~/.goated/trust.yaml`, the same for every framework, with `GOATED_TRUST_CONFIG` as an override |
| D15 | What makes a branch shared | A remote-tracking ref before the session's first push of it, read from local refs |
| D16 | R6 override phrases | Both `push to <branch>` and `allow push to <branch>`, and the force-push forms; negations do not count |
| D17 | Where the R7 references live | With the skill that owns each job; the router points to them |
| D18 | R8 skill name | `automate-me` |
| D19 | Tier names | `trusted`, `balanced`, `guarded`; `balanced` avoids a clash with the router's `standard` intensity |
| D20 | Glossary terms | trust tier, `autonomous` mode, push guard, and grant |

D14 to D20 come from a second grill on 2026-11-29. The environment
variable's name is the lead's detail.

## Architecture

- The trust config is the one owner of tiers, grants, and guard settings.
  The policy reads it; skills read only the resolved tier from the envelope.
- The R6 gate needs no tier, so the event model needs no new field in track 1.
  Detection later adds a session-model field, a version bump, and a new row in
  ADR 0004's table.

## Rollout

1. **Phase A:** the ADR, the policy text, and the config schema.
2. **Phase B:** the router's tier resolution and envelope fields.
3. **Phase C:** the R6 gate in the shared core, the contract, and fixtures.
4. **Phase D:** the R7 references.
5. **Phase E:** the R8 skill, once the schema has shipped.

## Risks

- **A model claims to be stronger than it is.** Small local models can
  misreport their identity. Mitigation: R4 caps any name the harness does not
  state at `balanced`.
- **A push publishes something private.** Mitigation: the push guard is on by
  default, and public remotes need a grant.
- **Advisory rules are skipped.** In version 1 only the hard limits are
  enforced. Mitigation: track the gap, and enforce more once detection
  exists.
- **The harness blocks what the tier allows.** Mitigation: the policy states
  that the harness wins, and the install docs say what each harness needs,
  such as a standing grant for commits.

## Deferred

- The evidence loop that suggests tier changes, and its thresholds. It waits
  for `measurement-vetting` and the eval-blinding upgrade in the Pstack spec.
- Track 2: models per subagent role.
- Adapter detection research.
- Push-guard details: which scanner, and what counts as a private remote.
- Whether a harness accepts a standing grant for commits, or needs a yes in
  the session.

## Open Questions

None. The second grill answered them (D14 to D20).

## Sources

- [Pstack](https://github.com/cursor/plugins/tree/main/pstack), commit
  `4d5593e`: `poteto-mode`'s Autonomy section, the autonomous-run,
  pause-safely, shipping, and babysit playbooks, `setup-pstack`'s model
  family matching, and `automate-me`.
- `stack/AGENTS.md`: the approval modes and risk-adaptive default.
- `skills/agent-workflows/using-goated-ai-skills/SKILL.md`: the envelope
  guardrail R5 supersedes.
- `docs/adr/0004-portable-enforcement-core.md`: the event model and harness
  capability table.
- `stack/enforcement-contract.md`: gates and overrides.
