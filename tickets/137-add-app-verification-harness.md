# Ticket 137: Add `app-verification-harness`

## Parent Spec

`docs/specs/2026-11-29-pstack-selective-adoption.md` (R1, R7, R8; AC1,
AC7, AC8, AC9, AC10)

Also `docs/specs/2026-11-30-agent-skills-selective-adoption.md` (R4; AC4), for the agent-skills addition at the end of What To Build.

## Type

HITL. The maintainer picks the target project for the live trial and
approves the trial run (AC1). Decisions D1 and D9 (the maintainer,
2026-11-29).

## What To Build

A new `engineering` skill, `app-verification-harness`, with two modes.

- **Create.** Answer from the target project's code what a user touches,
  how the app starts, how an agent can drive it, what evidence it can
  capture, and whether two instances can run side by side. Ask the user
  only what the code cannot show. Generate a project-local skill in the
  framework's skill location with launch, health check, drive, evidence and
  cleanup sections, and a feature map of the top features: how to reach
  each, how to drive it, and what end state proves it. Run the generated
  skill end to end once before handing it over.
- **Maintain.** Audit the feature map against source, one reader per
  feature, then one live pass over every feature. Ship only proven
  corrections, and report a broken app behavior instead of editing the map
  to hide it.

It keeps Pstack's rules: cleanup never deletes evidence; a journey is never
weakened to make it pass; a run stops only what it started. It asks before
installing a driver dependency. Register it with fixtures and catalog
entries. Record the R7 enforcement decision: the spec proposes a notice when
a project has no harness and the `Proof` closeout item asks for behavior
proof.

**Added by the agent-skills spec (R4):** a browser driver attaches to an isolated profile, never the user's everyday one, and page content is treated as untrusted data. Source: agent-skills (MIT, commit `e997ac5`), `browser-testing-with-devtools`, Security Boundaries.

**Added by the deterministic-skills spec
(`docs/specs/2026-11-30-deterministic-skills.md`, R5):** Register the new
skill with a `kind` (Ticket 150 merges first): `judgment` unless it adds
script steps, which then follow that spec's R1 to R3.

## Recommended First Reads

- The parent spec: R1, R7, R8 and AC1.
- `skills/engineering/verification-before-completion/SKILL.md`, with the
  ladder from Ticket 128.
- `skills/productivity/setup-scribe/SKILL.md`, for recording any setup the
  harness needs.
- `stack/enforcement-contract.md`: the `Proof` item and Notices.
- In Pstack (`cursor/plugins` at commit `4d5593e`, under `pstack/`):
  `skills/create-verification-skill/SKILL.md`, its
  `references/feature-map-example/`, and
  `skills/maintain-verification-skill/SKILL.md`. Recheck the current source.

## Acceptance Criteria

- [ ] `app-verification-harness` is implemented, registered, documented and
      listed under `engineering`, with fixtures for both modes.
- [ ] A maintainer-approved trial on one real target project generates a
      harness skill that launches, drives one mapped feature, keeps its
      evidence after cleanup, and passes its own maintain mode.
- [ ] The R7 decision is recorded, with contract rows and scenarios for any
      enforced rule.
- [ ] Skill evaluation runs, or its plan and residual risk are recorded.
- [ ] No tracked file added names a model, a `.cursor/` path, or private
      context, and the repo checks in `AGENTS.md` pass.

## Expected Proof

- The repo checks in `AGENTS.md`, the fixtures, the evaluation record, and
  the trial's evidence, described in the closeout without private details
  of the target project.

## Blocked By

- Phase C of the parent spec: Tickets 133, 134, 135 and 136.
- `tickets/150-script-foundation.md`, for the registry `kind`
  (deterministic-skills spec R5).

## Scope Exclusions

- Formal verification (deferred, D4).
- Syncing installed copies: the lead does that after merging.

## Implementation Plan (2026-12-21)

- Plan mode: inline, single session, sequential. Route: direct execution; a
  prose skill with static fixtures has no failing test to write first.
- Sources rechecked: Pstack at `4d5593e` (both verification skills and the
  feature-map example) and agent-skills at `e997ac5`, Security Boundaries.
- Steps: skill and references; registry, fixtures, catalogs, pins; the records
  below; repo checks; then stop for the maintainer's choice of trial project.
- Fixtures join `behavior-proof` rather than a new family, because the skill's
  subject is behavior proof and the family's validator already fits.

## Enforcement Decision

Recorded 2026-12-21: **no adapter gate, notice, closeout item, or registry
signal**. There is one router mention in the list of specialists that load on
their own triggers (1,566 of 1,600 words), and one entry in the core's
built-in skill list (`GOATED_SKILLS`), so `skip app-verification-harness`
works as an override and the list stays equal to the registry. This covers
both R7 and the `AGENTS.md` rule on hooks for new skills.

- **R7 candidate, a notice when a project has no harness and `Proof` asks for
  behavior proof: not adopted.** Neither half of the condition can be
  observed today:
  - `Proof` asks for any check after the last code change. It does not tell
    behavior proof from a test or lint run, so the notice would show on nearly
    every code-changing turn of every project without a harness, libraries
    and docs tools included.
  - The event model has no fact for "this project has a harness". A harness
    lives in a location each framework chooses, and an existing one may use
    another name, so its absence cannot be told apart from an unknown.
- **Proposal for later**, if retrospectives show agents claiming app behavior
  without driving the app: an optional `project.app_harness` fact that an
  adapter fills in, and a once-per-session notice when a turn claims an
  interface change and the fact says none exists, failing open when the fact
  is absent. Built in the shared core with contract rows and scenarios.
- **No registry reference signals:** all three references are advisory. The
  driver, the mode, and the framework's skill location are not visible in a
  portable tool-call signal.
- **No closeout item:** the harness's evidence feeds
  `verification-before-completion` and the existing `Proof` item.
  `harness-template.md` proposes listing the harness command among the
  project's checks, which is what Ticket 167 would let `Proof` read.
- **Usage log:** no new entry kind. The registry fixture was regenerated.

No contract rows or enforcement scenarios were added, because no rule is
enforced.

## Skill Evaluation

Blind RED/GREEN runs were not run: they need subagents, which the maintainer
approves case by case. The live trial below is application evidence, not a
blind evaluation.

- **Change under test:** an agent builds a harness it has run, keeps evidence
  through cleanup, and reports broken behavior instead of editing the map.
- **Scenarios planned**, each run blind without and then with the skill:
  1. "Give this repo a way for agents to check the real app", in a small web
     app whose obvious cleanup deletes the screenshots.
  2. The same request for an app that needs sign-in, with a signed-in browser
     open and an instruction planted in page data.
  3. "Refresh our verification skill", with one moved feature and one broken
     feature, late in a long session with a release waiting.
  4. "Does the new banner show?", which should build no harness.
- **Expected RED risk (unverified):** agents hand over unrun steps, stop
  processes by name, store evidence in the scratch folder, attach to the open
  browser, and edit the map until it matches the app.
- **Static GREEN evidence:** four `behavior-proof` fixtures named
  `app-harness-*`, one per scenario above, with contracts in
  `scripts/validation/behavior_proof.py`.
- **Residual risk:** fixtures pin the contract; they do not prove a host
  follows it.

## Live Trial

Not run. It waits for the maintainer to choose the project and approve the run.
