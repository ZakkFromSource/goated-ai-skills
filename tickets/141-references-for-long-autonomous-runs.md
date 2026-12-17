# Ticket 141: References For Long Autonomous Runs

## Parent Spec

`docs/specs/2026-11-29-model-tiered-autonomy.md` (R7; AC6, AC10)

## Type

AFK. Decisions D12 and D17 (the maintainer, 2026-11-29).

## What To Build

Four Pstack playbooks rewritten as references, each with the skill that
already owns its job, loaded only when the tier or mode allows unattended
work.

| Reference | Owning skill | What it covers |
| --- | --- | --- |
| Pause safely | `handoff` | Stop at a safe boundary, start nothing new, and leave a resume note a fresh agent can use |
| Babysit | `receiving-code-review` | Drive a pull request to merge-ready by fixing conflicts, review threads and checks, without merging |
| Shipping | `verification-before-completion` | Verify a green set of branches independently before they land |
| Autonomous run | `using-goated-ai-skills` | Keep going without stopping, wake on a schedule only where the harness supports it, and point to the other three when the `autonomous` mode is active |

Each gets a `references` entry in `stack/goated-stack.yaml` with its signal
or an advisory reason. Each is written in GOATED's own words, without model
names or Cursor features, and respects the hard limits: no merge, no
force-push to a shared branch, no push to a protected branch.

## Recommended First Reads

- The parent spec: R7, D12 and D17.
- The policy text from Ticket 138 and the router changes from Ticket 139.
- The four owning skills, and `skills/README.md`: Reference Declarations.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`): the
  `skills/poteto-mode/playbooks/` files `autonomous-run.md`,
  `pause-safely.md`, `shipping.md` and `babysit.md`. Recheck the current
  source.

## Acceptance Criteria

- [x] The four references exist with their owning skills, are registered
      with signals or advisory reasons, and keep their skills under the soft
      line cap.
- [x] The router points to the other three only when the `autonomous` mode
      is active, and stays within its word budget.
- [x] No reference permits a merge or a push past the hard limits.
- [x] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, and fixtures for the reference signals.

## Closeout

- The four references are `handoff/references/pause-safely.md`,
  `receiving-code-review/references/babysit.md`,
  `verification-before-completion/references/shipping.md`, and
  `using-goated-ai-skills/references/autonomous-run.md`, rewritten from the
  Pstack playbooks, rechecked on 2026-12-17: unchanged between `4d5593e` and
  `cursor/plugins` `main` at `21fd23b`.
- Each is registered as advisory: no signal kind can observe the `autonomous`
  mode, which is session state no tool call shows. A new signal kind would
  need a schema and adapter change. `tests/test_reference_declarations.py`
  now pins the four entries as advisory, and the skill-usage registry fixture
  was regenerated.
- The router's pointer sits in Step 5 and applies only in `autonomous` mode.
  The router grew from 1,423 to 1,449 of its 1,600 words (ADR 0008).
- Where Pstack lands branches, Shipping stops at a verified run handed to a
  person, and Babysit stops at merge-ready. Babysit resolves a conflict only
  on a branch the run created and no one else pushed, by bringing the base in
  and pushing without force; on any other branch it reports and stops.
- `verification-before-completion` is at 1,496 words, under the report-only
  1,500-word decomposition threshold the validator's pinned output expects.
- After review, Babysit posts a thread reply only with the user's yes, since
  a reply is a message to people outside the run, and otherwise drafts it in
  the report; Autonomous Run says the same. Updating the run's own branch
  from its base is not the merge hard limit, and its push goes through the
  push guard and needs the `public-push` grant on a public remote.

## Hook Support

Decision: none. The ticket adds references to four existing skills and
changes no trigger, router gate, route, ticket order or script step. Each
reference is advisory in the registry, because the adapter cannot observe the
approval mode; the hard limits these references respect are already held by
Ticket 140's strict gate.

## Blocked By

- `tickets/139-the-trust-config-and-tier-resolution.md`.

## Scope Exclusions

- The other 18 Pstack playbooks.
- Syncing installed copies: the lead does that after merging.
