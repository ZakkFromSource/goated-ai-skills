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

- [ ] The four references exist with their owning skills, are registered
      with signals or advisory reasons, and keep their skills under the soft
      line cap.
- [ ] The router points to the other three only when the `autonomous` mode
      is active, and stays within its word budget.
- [ ] No reference permits a merge or a push past the hard limits.
- [ ] The repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, and fixtures for the reference signals.

## Blocked By

- `tickets/139-the-trust-config-and-tier-resolution.md`.

## Scope Exclusions

- The other 18 Pstack playbooks.
- Syncing installed copies: the lead does that after merging.
