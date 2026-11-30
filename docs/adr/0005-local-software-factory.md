# ADR 0005: GOATED Builds A Local Software Factory

## Status

Accepted on 2026-11-30, after a grill-with-docs session with the maintainer.

When accepted, this ADR supersedes these exclusions that
[ADR 0003](0003-opt-in-framework-enforcement-adapters.md) left in force from
[ADR 0001](0001-v1-runtime-bootstrap-and-adapter-automation.md) and
[ADR 0002](0002-v2-integrated-stack-foundation.md):

- executable orchestration, for the opt-in factory layer only;
- installer automation, for installed-copy sync only.

It also supersedes these parts of the V2 spec
(`docs/specs/2026-07-25-goated-ai-skills-v2.md`):

- the non-goal "Implementing the GOATED AI Factory", and the plan for the
  Factory as a separate downstream product;
- the non-goals on worktrees and executable multi-agent orchestration, for
  the opt-in factory layer only.

This ADR does not reopen these exclusions:

- runtime bootstrap that a user did not opt into;
- generated plugin manifests;
- automatic framework detection;
- worker sandboxes, agent dashboards and persistent daemons, which wait for
  the remote stage or a later decision;
- model and provider routing, which stays with tiered-autonomy track 2.

## Context

V2 kept GOATED docs-first and planned the factory as a separate downstream
product under the principle "Factory-ready, not Factory-dependent". Since
then this repo has shipped opt-in enforcement adapters (ADR 0003), a portable
enforcement core (ADR 0004), and a skill-usage mod for Claude Code. The
maintainer counts the hooks and the mod as first steps toward a factory.

The maintainer already runs a local factory by hand. A lead session reads an
order file, starts one session per ready ticket in its own worktree, reviews
each with one reviewer, verifies, asks before merging, syncs the installed
copies, and moves to the next wave. That procedure lives in private notes, so
no other session or user can repeat it.

An upstream skill library's `software-factory` skill (`mattpocock/skills`,
MIT, commit `adadb05`) names the parts of such a system and argues for
building brakes before accelerators. This ADR adapts its vocabulary and that
principle in GOATED's own words.

## Decision

- **What a factory is.** GOATED builds toward a **software factory**: agents
  that turn tickets into reviewed, merged changes. The **local** stage comes
  first. **Remote** runs on disposable runners come later and reuse the same
  task definitions.
- **Where it lives.** The factory lives in this repo. Its portable skills and
  contracts sit in `skills/` and `stack/`. Its runnable parts (scripts, the
  wave lead's helpers, installed-copy sync, later runners) sit in an opt-in
  layer that follows ADR 0003's rules: opt-in only, enforce portable
  contracts and never define them, no free bypass, fail open visibly, and
  tested in this repo.
- **Portability.** The core is harness-neutral, following ADR 0004. Claude
  Code is the first host; other hosts get their own tickets.
- **Audience.** The factory is built from the maintainer's own use on this
  repo first. Only generic, sanitized parts are published; private settings
  stay in ignored `.local/` files or user config.
- **Sequencing.** Factory tickets start only after Tickets 128 to 149 have
  merged, so the brakes land first: trust tiers and hard limits (Tickets 138
  to 140), the bar guard (Ticket 145) and `quality-gates` (Ticket 146). The
  deterministic model in
  [ADR 0006](0006-deterministic-hybrid-and-judgment-skills.md) comes before
  the factory.
- **Brakes before accelerators.** Each new automated trigger starts
  throttled, and every retry loop is capped before a human.
- **Task definitions.** Each factory task answers five questions: what
  triggers it, what it does and which services it reads and writes, what it
  triggers next, where a human re-enters, and what stops two runs doing the
  same work.
- **Tracker.** In the local stage the tracker is `tickets/` and its order
  files. The tracker is a port, so a remote tracker such as GitHub Issues can
  plug in later. Issue triage and remote tracker publishing stay out of scope
  until a later decision reopens them.
- **Vocabulary.** These terms join `CONTEXT.md` with this ADR: **factory
  task**, **run trigger**, **run**, **runner**, **ticket tracker**, **ticket
  source**, **orchestrator**, and **brake**. Two carry a qualifier because
  `CONTEXT.md` already defines **trigger** as what makes an agent load a
  skill, and "task" is used loosely across the repo.
- **First pieces.** The factory spec starts from that vocabulary and a
  hybrid **wave-lead** skill. Its script steps (computing the ready frontier,
  checking blockers, validating tickets, syncing installed copies) use the
  order-file scripts from ADR 0006. Its judgment steps are the briefs,
  reviews, merge requests and wave decisions. Task contracts (explore,
  implement, review, rework, decompose) follow once two hosts or two kinds of
  run need them.
- **Installed-copy sync** is allowed as an opt-in script that runs as a dry
  run by default.
- **Standalone fallbacks stay.** No skill may depend on the factory layer.

## Considered Options

- **A separate factory repository**, as the V2 spec planned. Rejected because
  the adapters and the enforcement core already live here, and a second
  repository would split one product's contracts across two places.
- **A full merge that drops docs-first**, letting skills depend on the
  factory runtime. Rejected because standalone skill fallbacks are GOATED's
  core portability promise.
- **A remote factory first**, on CI runners, or both stages at once. Rejected
  for now because the local wave practice already works and can be made
  repeatable sooner.
- **Building natively on one host, or only on two hosts at once.** Rejected
  in favour of a portable core with one first host, as in ADR 0004.
- **Public users first, or a private fork only.** Rejected in favour of
  dogfooding, then publishing the generic parts.
- **Factory work in parallel with Tickets 128 to 149, or as soon as the
  brakes merge.** Rejected; the maintainer chose to wait for all three
  planned rounds.
- **GitHub Issues as the tracker now, or local files mirrored to Issues.**
  Rejected for the local stage; the tracker port keeps the option open.
- **Task contracts as the first piece.** Rejected as metadata with no
  consumer yet, the same objection as the 2026-07-27 NO-GO on
  invocation-topology metadata.

## Consequences

- `AGENTS.md`, `README.md`, `docs/install.md`, and the router's guardrail
  about Factory metrics need rewording in the first factory ticket.
- A second controller is still ruled out. The wave lead is a skill the router
  selects, not a router.
- The repo takes on more executable code and the tests that cover it.
- The factory spec is written after Tickets 128 to 149 merge. It also draws on
  the upstream `chief-of-staff` skill's delegate-and-remember pattern for the
  wave lead: brief with pointers, relay outcome first, and offer environment
  fixes after friction.
