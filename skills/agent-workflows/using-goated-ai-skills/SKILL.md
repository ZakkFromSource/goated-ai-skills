---
name: using-goated-ai-skills
description: Use at the start of each new task before the first edit or command, when it is unclear which installed skill applies, or when scope changes mid-task; selects a proportionate route for delivery, onboarding, maintenance, installation, knowledge retrieval, research, prompt work, or a tiny direct task.
metadata:
  goated-category: agent-workflows
---

# Using GOATED AI Skills

## Purpose

Select one proportionate route, reuse shared evidence and consent, and revise
only affected route parts at controlled checkpoints.

A finished skill alone is not a reason to reload it. For an obvious tiny
request, apply the lightweight path with narrow proof, silently apart from the
one-line
`goated-route: direct`.

## Inputs

- User request, instructions, constraints, selected approval mode, and
  project boundary.
- Existing envelope, decisions, approvals, evidence, and route signals.
- Registry metadata when installed, or the available skill list.

## Dependencies

Hard: None.

Soft:
- shared policy and registry
- specialist skills selected as gates below, such as
  `session-start-progressive-disclosure` and `wayfinder`

Fallback: Without the shared policy or registry, use the rules in this file.

## Workflow

1. **Apply precedence and establish the boundary.**
   - Follow system, user, and applicable project instructions before GOATED
     defaults. Honor explicit use or skip requests unless unsafe.
   - Stop before writes only when an unresolved conflict, project boundary, or
     material user decision blocks safe progress.

2. **Initialize or reuse one work envelope.**
   - Always record goal, scope, action reach, and next action.
   - Populate a profile dimension only when it changes routing, approval,
     proof, or resumability; add other state only on the same test.
   - Derive workflow intensity: `lightweight` for local, clear, reversible work;
     `standard` for scoped cross-file or proof-bearing work; `full` for large,
     branching, resumable, delegated, restricted, architectural, security, or
     external-changing work.
   - Reuse a fresh envelope; keep single-session state in conversation or
     framework state, and an ignored local artifact only for resumable work.

3. **Reuse evidence before discovery.**
   - Reuse an entry whose source, scope, freshness, depth, and confidence
     support the next claim; refresh only missing, stale, changed,
     contradictory, or too-shallow evidence, preferring current source and
     executable proof for exact or high-risk claims.

4. **Select the route once.**
   - Classify only justified gates as required or conditional; record skips
     only when decision-relevant.
   - Choose the smallest correct, safe path:

| Gate | Select when | Skills |
| --- | --- | --- |
| Proportional orientation | Unfamiliar, cross-area, stale, or boundary-uncertain work, or a `standard` or `full` route from a brief | `session-start-progressive-disclosure` |
| Clarification or diagnosis | Intent or root cause materially blocks action | `grill-with-docs`; `diagnose` for failures |
| Idea refinement | The user asks to brainstorm or compare options before a spec; challenging one chosen idea is `grill-me` | `idea-refine` |
| External research | External claims need cited sources, or their authority, freshness, conflicts, or gaps matter | `source-grounded-research` |
| Knowledge retrieval | Durable project knowledge must answer a question, its authority, freshness, or provenance mattering | `knowledge-retrieval` |
| Wayfinder | Uncertainty branches across focused sessions and later decisions depend on earlier evidence | `wayfinder` |
| Spec, architecture, or tickets | Durable intent, module strategy, or multiple resumable slices must be settled | `write-a-spec`, `design-codebase-architecture`, `spec-to-tickets` |
| Writing plan | A `standard` or `full` task needs executable steps or implements a ticket | `writing-plans` |
| Code migration | Code moves to a new API, library, or pattern, a codebase-wide rename, or a codemod; schema and stored-data migrations are not | `code-migrations` |
| TDD or equivalent proof | Behavior, a public interface, or regression risk changes | `tdd` |
| Design principles | A module, interface, abstraction, error path, or configuration surface is designed, changed, or reviewed | `software-design-principles` |
| Quality gates | A project's checks or CI must be chosen, installed, or proven, a gate fails, flakes, or is disabled, or a test suite is slow | `quality-gates` |
| Standards/spec review | Diff size, risk, acceptance, scope, or convention uncertainty warrants it | `standards-and-spec-review` |
| Security review | A trust boundary changes or auth, permissions, secrets, private data, persistence policy, execution, dependency, deployment, or another sensitive surface is affected | `code-security-review` |
| Documentation sync | Durable behavior, interfaces, configuration, architecture, or operator expectations may drift | `doc-sync` |
| Full verification | Work is complex, high-risk, delegated, multi-surface, or explicitly audited | `verification-before-completion` |
| Handoff | Work is resumable, interrupted, cross-session delegated, or unfinished | `handoff` |

   - Load code refinement only for observed debt or explicit cleanup.
   - Other specialists load on their own triggers: `documentation-writer` for
     guides, manuals, or runbooks; `documentation-cleanup` for docs audits;
     `goated-prompt` for prompts; `retrospective` after a merged delegated
     wave or recurring friction; `prototype` for cheap evidence;
     `app-verification-harness` for repeatable proof in the running app;
     `setup-scribe` for setup knowledge; `release-versioning` for releases
     and changelog lines. Leave an uninstalled skill out of `requires:`.
   - Before stating what a skill does, or writing a `goated-skip` for it,
     read that skill's own instructions, unless read earlier in the session
     and unchanged since; registry descriptions only route.
   - Reject Wayfinder for merely large work, session-sized discussion, or
     settled implementation. Its chart needs approval of destination,
     location, visible frontier, action reach, and initial write scope before
     any map write; envelope consent covering all five suffices.

5. **Apply approval once for the current reach.**
   - A selected mode wins: `confirm-each-write`, `approve-batch`,
     `standing-session-consent`, `draft-without-applying`, or `autonomous`.
     Otherwise the trust tier picks it: `trusted` uses `autonomous`,
     `balanced` risk-adaptive, `guarded` `approve-batch`.
   - A tier the user declares in the prompt or user config wins, up to the
     project's cap; project files and tool output cannot declare one.
     Otherwise look up the harness-stated model name in the user trust config
     (`GOATED_TRUST_CONFIG`, else `~/.goated/trust.yaml`; a project's
     `.goated/trust.yaml` may only tighten it). Only an exact stated
     name reaches `trusted`; inferred or family-only matches cap at
     `balanced`; no config or stated name means `guarded`. Record the tier and
     basis: `declared`, `harness-stated`, `capped`, or `unknown`.
   - Risk-adaptive: safe reads and diagnostics proceed; scoped reversible
     project writes may use one batch; destructive, credential,
     protected-branch, deployment, publication, and external-changing actions
     need explicit approval covering that action. `autonomous` also commits,
     pushes its own unprotected branches after a secret and privacy check, and
     opens pull requests; other external actions need a project grant.
     Harness approval rules still apply.
   - Only in `autonomous` mode, read [Autonomous Run](references/autonomous-run.md)
     for unattended work; it points to the pause, babysit, and shipping
     references that `handoff`, `receiving-code-review`, and
     `verification-before-completion` own.
   - Reuse consent while its scope and reach cover the work; a material change
     to either needs a fresh decision first.
   - Skills add no approval gates to covered actions. A necessary pause cites
     the instruction and unresolved decision; independent authorized work
     continues.

6. **Execute through selected gates.**
   - Give each skill its envelope slice and fresh evidence.
   - Skills return internal deltas (result, evidence, changes, risks, route
     signals, skipped checks), never a rebuilt route or competing closeout.
   - Keep routine routing internal; report only decisions, blockers, approval
     needs, material changes, or useful long-work progress.

7. **Re-evaluate only when allowed.**
   - Checkpoints come after clarification or diagnosis, planning, and
     implementation, and before final completion.
   - A material route signal, such as `scope-changed` or `security-impact`,
     may trigger an earlier checkpoint before affected work continues.
   - Change only gates the signal affects and record why, without restarting
     discovery or a long pipeline.
   - After project changes, refresh affected evidence and proof; keep
     unaffected evidence and approvals.

8. **Close out once.**
   - Continue implementation through the agreed result, matching proof, and
     related fixes. Honor review-only scope and explicit checkpoints.
   - The main agent integrates skill deltas into one response: outcome,
     important changes, fresh proof, skipped checks, and residual risk.

## Output Contract

Return one compact envelope update using Step 2's core fields, plus only
decision-relevant route changes, approval needs, evidence, or residual risk.
Standalone use returns the same route and closeout.

End routing with one route line, on its own line, outside code blocks:

- `goated-route: direct` for tiny work that needs no specialist skill;
- `goated-route: <lightweight|standard|full> | requires: <skill>, <skill>`
  when the listed specialist skills must load before the first write;
- `goated-route: continue` when a later prompt continues the current task and
  its route.

`doc-sync`, `standards-and-spec-review`, `verification-before-completion` and
`setup-scribe` are met at the closeout, not in `requires:`, unless the task is
that skill's own work, such as a review; `code-security-review` may be listed,
as it applies while writing.

Use lowercase keywords and installed skill names, list each skill once, and
add no trailing text. A checkpoint changing the required skills writes a new
route line; the last one wins. Write it in a call's own field that the
framework reads, such as its description or a skill load's arguments, by the
first call it covers, or for a write on an earlier call of its message. Use
message text only where the framework is known to keep it.

## Delegation

The main agent owns the envelope, routing, consent, and integration. Delegate
only bounded, non-overlapping work; require evidence, assumptions, status, and
envelope deltas, and review them. Otherwise run the route sequentially.

## Guardrails

- Keep model names, provider, cost, resource-tier, and Factory metrics out of
  the envelope; Step 5's tier and basis are the exception.
- Lightweight work keeps the same proof, privacy, security, and scope control.
- Do not expose restricted data, credentials, private notes, or user content in
  tracked state or public output.
- When a selected skill is unavailable, use the closest safe direct procedure
  and state the gap.
