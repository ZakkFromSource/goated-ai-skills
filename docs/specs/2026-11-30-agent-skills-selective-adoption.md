# Selective agent-skills Adoption

## Status

Approved, 2026-11-30, and sliced into Tickets 143 to 149
([order](../../tickets/agent-skills-selective-adoption-order.md)), with riding
upgrades added to Pstack Tickets 131 to 135 and 137. Written from a maintainer
review of
[addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) and two
grills the same day. It extends, and does not reopen, the
[Pstack adoption spec](2026-11-29-pstack-selective-adoption.md) and the
[tiered autonomy spec](2026-11-29-model-tiered-autonomy.md). One part of the
review already landed in the Pstack spec as its decision D11 (Ticket 129).
In this spec, "Pstack D11" means that decision; bare D-numbers mean this
spec's own decisions.

## Mode

Full.

## Problem

agent-skills is an MIT-licensed pack of 26 skills, read at commit `e997ac5`
(23 Nov 2026). Most of it overlaps GOATED, which is often stricter. The review
found three gaps no GOATED skill covers, and the maintainer confirmed each:

1. **Releases.** GOATED has commit and pull request skills, but nothing for
   versions, tags, changelogs, deprecation or undoing pushed work. GOATED
   itself has one tag, `v1-baseline`, no changelog, and about 140 merged
   branches never deleted, while other people copy its skills from GitHub.
2. **Quality gates.** `project-standards-calibration` records a project's
   checks and `setup-scribe` records setup, but no skill chooses, installs,
   wires or proves the automated checks, and nothing notices an agent
   switching a check off to reach green.
3. **Divergent ideation.** Every GOATED clarification skill narrows. A
   request to brainstorm options has no skill to route to.

The review also found smaller techniques that sharpen existing skills and
planned Pstack tickets. The V2 spec kept release readiness out of the initial
V2 optimization only; this spec takes it up now.

## Goals

- Close the three gaps with three new portable skills, each with a
  standalone fallback.
- Fold the smaller techniques into the skills and planned tickets that own
  them, without new routes.
- Give GOATED itself versioned releases, starting from its own history.
- Decide, for every new skill and upgrade, how the enforcement adapter
  supports it, and ship that support in the same change.

## Non-Goals

- Do not adopt `using-agent-skills` or any second router, the five personas,
  the slash commands, or the session-start hook.
- Do not adopt `frontend-ui-engineering`, `accessibility-engineering`,
  `observability-and-instrumentation`, `performance-optimization`,
  `security-and-hardening`, `browser-testing-with-devtools` or the remaining
  overlapping skills as skills. The review's report gives the reason for each.
- Do not make any stack's tooling a requirement. GitHub Actions, npm and
  similar tools appear only as examples. Host-specific tool names and paths in
  the source skills do not carry over.
- Do not add a `CONSTRAINTS.md`: a project's bar has one owner,
  `docs/agents/project-standards.md`.
- Do not add an adapter hold on pushing tags (D14). `release-versioning`
  asks before every tag push.
- Do not change the Pstack or tiered-autonomy decisions. Upgrades that ride on
  their tickets are added to those tickets' scope.

## Requirements

### R1: `release-versioning`

A new `engineering` skill for cutting versioned releases of any project that
others consume: a library, CLI, plugin, app or skill pack.

- **Version numbers.** Semantic versioning, where the project records what
  counts as breaking in its standards profile. When unsure, a change is
  treated as breaking.
- **Tags.** An annotated tag is the source of truth for a version. Version
  fields that describe the release follow the tag; components that ship on
  their own keep their own versions, and the release states them. A pushed
  tag is never moved or reused; a bad release is fixed by the next patch.
- **Changelog.** A Keep a Changelog file whose `Unreleased` section gains a
  user-facing line with each change, in the change that causes it. A breaking
  entry carries migration steps.
- **Cutting a release.** Check that the default branch is clean, its checks
  pass and its docs are current; choose the bump from the Unreleased entries;
  finalize the changelog; sync version fields; commit; tag locally; then stop
  and ask before pushing the commit or tag, and ask again before publishing a
  hosted release. The previous release is the rollback. After release, check
  it from a user's side.
- **References**, each loaded only on its signal:
  - deprecation: advisory by default, compulsory only with a stated cause; a
    notice names status, replacement, removing version, reason and migration
    steps; the owner migrates its users or keeps the old shape working; a
    deprecation window of at least one minor release before removal. For a
    skill pack, a rename ships in a minor version with a stub folder under
    the old name that names its replacement, so nothing breaks yet; removing
    the stub is the breaking change and waits for the next major (D13).
  - recovery: pushed work is undone with `git revert` (`-m 1` for a merge),
    never by rewriting history; amend and reset only for unpushed work; reflog
    to rescue lost work; bisect to find a breaking commit. The agent asks
    before any history rewrite and never force-pushes the default branch.
  - branch cleanup: after a verified merge, offer to delete the branch and
    remove its worktree, listing exactly what goes; use the safe delete only;
    never touch unmerged branches without a per-branch decision.
  - deploying a live service: feature flags with an owner and expiry, staged
    rollout with advance, hold and roll-back thresholds, rollback triggers
    written before deploying, a first-hour check, and an error-budget gate.
    Loaded only when the project deploys a running service.

Boundaries: `commit-message` and `pr-description` keep message wording;
`resolving-merge-conflicts` keeps conflict resolution. Source:
`git-workflow-and-versioning`, the release half of `shipping-and-launch`, and
`deprecation-and-migration`.

### R2: `quality-gates`

A new `engineering` skill that sets up a project's automated checks and keeps
them honest.

- **Decide the bar** in at most four questions, each with a default: which
  dimensions beyond a basic floor, block or warn, a target number or today's
  value, and the slowest acceptable check. Read before asking.
- **Ratchets.** With no target, record today's value and refuse to get worse.
- **Circularity.** Rank each check as external (a vulnerability database, a
  standard), project (rules a human owns) or suite (tests the agent wrote),
  and include at least one external check where one exists.
- **Placement by cost.** Each check runs after an edit, at task end, or in CI,
  cheapest first, scoped to the diff where the tool allows.
- **One list of commands.** CI runs the same commands as local checks, listed
  once in the standards profile's Commands And Checks table.
- **Proof.** Each gate is shown to fail on a known violation and pass a clean
  control before it counts as enforced.
- **Reach.** The skill proposes the checks, tools and placement; after one yes
  it installs checkers, adds check scripts and writes CI config. Changing
  branch protection or other hosted settings gets its own ask. Its writes to
  dependency manifests and CI config fall under the adapter's existing
  `security` gate, so the skill loads `code-security-review` as a soft
  dependency for those writes.
- **Upkeep.** A failing gate is fixed, not disabled; a flaky test is fixed,
  not rerun; production secrets stay out of CI; CI failures go back to the
  agent as input.

Source: `ci-cd-and-automation` and `constraint-driven-development`.

### R3: `idea-refine`

A new `productivity` skill for widening options before a spec narrows them.
It keeps the source skill's name by maintainer choice (D10).

- Restate the idea as a "how might we" problem.
- Ask three to five sharpening questions: who it is for, what success looks
  like, the constraints, what was tried, why now.
- Generate five to eight variations through named lenses: inversion,
  constraint removal, simplification, audience shift, combination, a much
  larger scale, an expert's view. These follow the source's lenses in GOATED's
  words.
- Cluster them into two or three directions and test each for user value
  (painkiller or vitamin), feasibility and difference.
- Name each direction's assumptions and what would kill it.
- End with a one-page brief in the conversation: problem, chosen direction,
  assumptions to test, and a Not Doing list. It feeds `write-a-spec`: Not
  Doing becomes non-goals, assumptions become risks. Save a file only on
  request, in the project's own location.

It differs from `grill-me`, which challenges one idea, and from the Pstack
bakeoff, which compares built candidates.

### R4: Upgrades

Each upgrade adds a technique to one skill or planned ticket without adding a
route.

| Target | Upgrade | Source |
| --- | --- | --- |
| `standards-and-spec-review`, adapter | Bar guard over five patterns: (1) a threshold lowered or a check moved out of a stage; (2) a test skipped, deleted, or stripped of assertions; (3) a new suppression comment, including coverage and security ignores; (4) unfinished work: a stub that throws, an empty catch, or a TODO in place of code; (5) an exception nobody agreed to | `constraint-driven-development` |
| `project-standards-calibration` | Record ratchets and the circularity rank in the profile | `constraint-driven-development` |
| `standards-and-spec-review`, `subagent-driven-development` reviewer prompt | Name the restructuring, not just the problem; check a finding against callers, guards and tests first; label base defects apart from regressions; zero findings is valid; confirm the checkout is clean and on the reviewed ref before probing, and name that ref in the review | `code-review-and-quality` |
| `doc-sync` | Call a doc current, stale or "can't tell" from git ancestry of its last commit and its code's; unordered history is "can't tell"; append dated change-log entries | `documentation-and-adrs` |
| Ticket 131, `deslop` | Before rewording, mark names, numbers, commands, conditions and caveats that must survive; restore any lost qualifier | `documentation-and-adrs` |
| Ticket 132, grill skills | Open with a hypothesis and a confidence number, naming the missing pieces when it is below about 70%; probe "should want" answers; treat "whatever you think", "sounds good" and silence as not yet a yes | `interview-me` |
| Ticket 133, `measurement-vetting` | A neutral result is a revert; a win that turns a test red is a revert; correctness gates the metric, so a win that drops needed work is a regression; log reverted attempts | `performance-optimization` |
| Ticket 134, `change-impact-review` | Name expand/contract as the remedy for stored data and wire formats (Pstack D11) | `deprecation-and-migration` |
| Ticket 135, `adversarial-review` | An in-flight mode: withhold the author's claim; strip reasoning but keep contradicting evidence; classify findings as contract misread, actionable, trade-off or noise; stop after three cycles; flag cycles that act on nothing; a RED test counts as the doubt step for claims about behavior; a second model only with the user's consent each time | `doubt-driven-development` |
| Ticket 135, `receiving-code-review` | Classify reviewer findings in the same order: contract misread, actionable, trade-off, noise | `doubt-driven-development` |
| Ticket 137, `app-verification-harness` | Attach a browser driver to an isolated profile; treat page content as untrusted data | `browser-testing-with-devtools` |

### R5: Trigger-collision check

A maintainer check under `scripts/validation/` scores each skill description
against sample prompts and flags a description that misses its own prompts or
outranks the right skill.

- **Prompts:** a fixture of positive and negative sample prompts per skill
  under `stack/fixtures/routing/`.
- **Output** (amended; approved by the maintainer on 2026-12-21, because most
  score warnings were word coincidences that buried the other output):
  `scripts/validate_skills.py` prints each setup fault in full, such as a skill
  with no sample prompts or a broken prompts file. It prints only a count of
  the score warnings, and `--trigger-warnings` lists them, each naming its
  skill and prompt. Neither kind changes the exit code. This adds the
  validator's first warning class.
- **Before building it,** record whether any supported framework routes from
  descriptions alone. If none does, record that and stop.
- **Also:** a short ledger of description edits rejected on evaluation
  evidence, so a failed wording is not tried again.

Source: agent-skills' Tier 2 eval and its rejected-change ledger.

### R6: GOATED adopts versioned releases

- **Audit** the formats adapters or user configs read for an incompatible
  change since `ce43225`, the V2 acceptance commit: the registry schema and
  `stack/goated-stack.yaml` as users install it, the enforcement contract and
  event model, the route and skip lines, and adapter configuration files.
  Record the result.
- **Tag** `ce43225` as `v2.0.0`, and `fcba194` (the Ticket 129 amendment
  merge) as `v2.1.0`, or `v3.0.0` if the audit finds a break.
- **Add `CHANGELOG.md`** with entries for those versions. Changes merged after
  `fcba194` go under `Unreleased`.
- **Record D3** as GOATED's definition of breaking in
  `docs/agents/project-standards.md`, with `skills/`, `stack/` and
  `adapters/` as its user-facing paths for R7's changelog item.
- **Add a rule to `AGENTS.md`:** a ticket that changes something users can
  observe adds its `Unreleased` line in the same change. Tickets already
  written follow it from the moment it lands.
- **Versions in files:** `pyproject.toml` stays the maintenance tooling's own
  version; the skill-usage plugin keeps its own version, and each release
  states it.
- **Branch cleanup, one-off:** offer to delete the merged branches, listing
  them, keeping `archive/` branches and every unmerged branch.
- Pushing tags and publishing a hosted release need the maintainer's yes.

### R7: Enforcement for every new skill and upgrade

Each ticket records an enforcement decision: a new gate, a change to an
existing gate or closeout item, a notice, a registry reference signal, or none
with a reason. Each candidate below names how it is detected, or is advisory:

- bar guard: an adapter notice, or a justified-skip gate, when a write adds a
  suppression comment or a skip marker in a test file. The other three
  patterns stay review-only;
- `release-versioning`: a closeout item asking for an `Unreleased` line when a
  change touches a path the project lists as user-facing and leaves
  `CHANGELOG.md` untouched, active only once `CHANGELOG.md` exists and the
  standards profile lists those paths. GOATED lists `skills/`, `stack/` and
  `adapters/`. Force-pushes to shared branches and pushes to the default
  branch are already held by tiered R6's hard-limit gate (Ticket 140), so no
  new hold is needed;
- `quality-gates`: a notice when a project has no recorded checks; its
  manifest and CI writes meet the existing `security` gate;
- `idea-refine`: a conditional gate in the router's table in
  `using-goated-ai-skills` (not an adapter gate) for requests to brainstorm
  or compare options before a spec, covered by routing fixtures.

A changed enforced rule updates `stack/enforcement-contract.md` and adds
conformance scenarios for holding, each way it clears, and a near miss, once,
in the shared core.

### R8: Existing boundaries hold

New skills follow the lean schema in `skills/README.md`, stay under the soft
300-line cap, state each dependency as hard, soft or fallback, and are
registered in `stack/goated-stack.yaml` with fixtures and catalog entries in
the same change. Ideas are rewritten in GOATED's words; a closely copied
passage carries agent-skills' MIT notice. The install docs note that
`idea-refine` shares its name with the agent-skills skill.

## Acceptance Criteria

- [ ] AC1: `release-versioning` is implemented, registered, documented and
      covered by fixtures showing: a breaking change chosen as major; a pushed
      tag never moved; the agent stopping before a push; a pushed mistake
      undone by revert; a rename shipped with a stub in a minor; and the
      branch-cleanup offer listing what goes.
- [ ] AC2: `quality-gates` is implemented, registered, documented and covered
      by fixtures showing a gate counted as enforced only after failing on a
      known violation, and a branch-protection change asked for separately.
- [ ] AC3: `idea-refine` is implemented, registered, documented and covered
      by fixtures showing a brainstorm request routed to it, its brief given
      in chat with no file written, and the brief handed to `write-a-spec`.
- [ ] AC4: each R4 upgrade is present in its skill or ticket; every touched
      skill stays under the soft line cap; the install docs note the name
      clash; and any closely copied passage carries the MIT notice.
- [ ] AC5: `standards-and-spec-review` fixtures cover all five bar-guard
      patterns and a near miss; the adapter's conformance scenarios cover the
      detected patterns (suppression comment, skip marker) holding, clearing
      and a near miss.
- [ ] AC6: the trigger-collision check either is skipped with its recorded
      reason, or runs in the validator, where each skill's positive prompts
      rank it first or a warning counts it, `--trigger-warnings` names each
      warning's skill and prompt, setup faults always print in full, and the
      exit code is unchanged (output amended with the maintainer's approval,
      2026-12-21). In either case the rejected-edit ledger exists with its
      column headings.
- [ ] AC7: GOATED has `CHANGELOG.md`, the audit's result is recorded, D3 is in
      `docs/agents/project-standards.md`, the changelog rule is in
      `AGENTS.md`, and the two tags exist locally; pushing them waits on the
      maintainer.
- [ ] AC8: each ticket records its R7 decision, and every new or changed rule
      has contract text and conformance scenarios.
- [ ] AC9: skill evaluation per `framework-agnostic-skill-creator` runs for
      each new skill, or its plan and residual risk are recorded.
- [ ] AC10: no tracked file added by this work names a host-specific tool as
      a requirement, contains a host-specific path such as `.cursor/`, or
      carries private context.
- [ ] AC11: `uv run python scripts/validate_skills.py`,
      `uv run python -m unittest discover -s tests -v`, and
      `uv run python scripts/compare_v1_v2_context.py` pass after each ticket.

## Proof Surface

The validator, unit tests and conformance fixtures, the context comparison,
skill evaluation runs, and for R6 the repository's own tags and changelog.

## Constraints

- Installed skills must not depend on this repository's root files.
- New skills work in any framework and without the adapter.
- Recheck agent-skills at ticket time; it releases often.

## Rollout

1. **Phase A: `release-versioning`, then R6.** Runs beside Pstack Waves 24
   and 25, so the Pstack round can ship as a versioned release.
2. **Phase B: the bar guard,** after Pstack Ticket 128 and tiered Ticket 140
   merge, since all three touch the shared core and contract; it also
   overlaps Pstack Ticket 131 if `deslop` changes the core. Then
   `quality-gates`.
3. **Phase C: `idea-refine`, the `doc-sync` upgrade, and the review hygiene
   upgrade.** Review hygiene edits the reviewer prompt Ticket 130 also edits,
   so it joins Ticket 130 if that ticket has not started, and otherwise
   follows it; it also follows the bar guard, since both edit
   `standards-and-spec-review`.
4. **Riding upgrades** join Pstack Tickets 131 to 137 before each starts:
   each ticket's What To Build gains its row, its Parent Spec section cites
   this spec too, and the Pstack order file's Coverage notes the addition.
5. **The trigger-collision check** after Pstack Wave 26 and this spec's three
   skills land.

Each new skill touches the registry and catalogs, so merge them one at a time
beside the Pstack skills.

## Risks

- **Skill count grows by three more.** Mitigation: router-table gates,
  routing fixtures and the R5 check.
- **Name clash with agent-skills' `idea-refine`.** Mitigation: the install
  docs note it, as for `deslop`.
- **The audit finds a break.** Then `fcba194` is `v3.0.0`; the changelog says
  what broke and how to migrate.
- **New gates add friction.** Mitigation: the bar guard starts as a notice or
  justified-skip gate, and covers only the two patterns a diff shows plainly.

## Open Questions

None.

## Decisions

| Decision | Outcome | Source |
| --- | --- | --- |
| D1 | Adopt `release-versioning`, `quality-gates` and `idea-refine` as new skills | Maintainer, 2026-11-30 |
| D2 | Releases serve other people; one library-wide version | Maintainer grill, 2026-11-30 |
| D3 | For GOATED, major is a removed skill, including a renamed skill's stub (D13), or a changed format that adapters or user configs read; behavior shifts are minor | Maintainer grill, 2026-11-30; rename wording per D13 |
| D4 | A changelog line with each change, under Unreleased | Maintainer grill, 2026-11-30 |
| D5 | Offer branch and worktree deletion after a verified merge | Maintainer grill, 2026-11-30 |
| D6 | Prepare and tag locally; ask before pushing or publishing | Maintainer grill, 2026-11-30 |
| D7 | Revert pushed work; rewrite only unpushed work | Maintainer grill, 2026-11-30 |
| D8 | First tags `v2.0.0` at `ce43225` and `v2.1.0` at `fcba194` on main, subject to the format audit; amended 2026-12-17, see the note below | Maintainer grill, 2026-11-30; amended by the maintainer, 2026-12-17 |
| D9 | `quality-gates` writes after one yes; hosted settings get their own ask | Maintainer, 2026-11-30 |
| D10 | `idea-refine` keeps its name and gives a brief in chat by default | Maintainer, 2026-11-30 |
| D11 | GOATED adopts versioned releases in this spec (R6) | Maintainer, 2026-11-30 |
| D12 | All upgrades and the trigger-collision check are in scope | Maintainer, 2026-11-30 |
| D13 | A skill rename ships in a minor with a stub; removing the stub is the major | Maintainer, 2026-11-30, after spec review |
| D14 | Tag pushes rely on the skill's ask; no adapter hold | Maintainer, 2026-11-30, after spec review |

**D8 amendment, 2026-12-17.** The maintainer replaced D8's tag placement.
Nothing is versioned until every active ticket has merged (Waves 25 to 27,
everything except the held 084 and 085). That merge point is tagged `v2.0.0`,
and version tracking starts there. History before it is not back-filled, and
there is no `v2.1.0`. Until then the standards profile lists no user-facing
paths, so the Changelog closeout item stays off; the change that cuts
`v2.0.0` adds that line with `skills/`, `stack/` and `adapters/`. R6's audit
still runs and is kept as evidence. Where R6 and AC7 name the earlier tags,
this note governs.

## Sources

- [agent-skills](https://github.com/addyosmani/agent-skills), MIT, commit
  `e997ac5`, read 2026-11-30: the skills named in each requirement.
- [Pstack adoption spec](2026-11-29-pstack-selective-adoption.md): Pstack D11
  and the tickets R4 rides on.
- [Tiered autonomy spec](2026-11-29-model-tiered-autonomy.md): R6's hard-limit
  gate (Ticket 140), which already holds force-pushes and default-branch
  pushes.
- `AGENTS.md`: registry, fixture, catalog and enforcement update rules.
- `skills/README.md`: the lean schema and reference declarations.
- `stack/enforcement-contract.md`: the existing `security` gate.
