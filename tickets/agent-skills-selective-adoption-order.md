# Selective agent-skills Adoption Delivery Order

Source spec: `docs/specs/2026-11-30-agent-skills-selective-adoption.md`

The maintainer approved the spec on 2026-11-30. Its waves share the numbers
of [the Pstack order](pstack-selective-adoption-order.md) and
[the tiered-autonomy order](model-tiered-autonomy-order.md), so tickets from
all three can run in the same wave where they do not overlap. The spec's
riding upgrades are not tickets here: they were added to Pstack Tickets 131 to
135 and 137, whose Parent Spec sections now cite this spec too.

1. `tickets/143-add-release-versioning.md`
   - Status: Completed, merged and archived on 2026-12-17.
   - Blocked by: `tickets/150-script-foundation.md`
   - Why: deterministic-skills spec R5.
   - Overlaps: the registry and catalogs with Pstack Ticket 131 in Wave 24.
   - Enables: Ticket 144, and a versioned release of the Pstack round.
2. `tickets/147-add-idea-refine.md`
   - Status: Completed, merged and archived on 2026-12-18.
   - Blocked by: `tickets/150-script-foundation.md`.
   - Overlaps: the registry, catalogs and router table with any ticket adding
     a skill in the same wave.
   - Enables: Ticket 149.
3. `tickets/144-goated-adopts-versioned-releases.md`
   - Status: Completed, merged and archived on 2026-12-18.
   - Blocked by: `tickets/143-add-release-versioning.md`
   - HITL: branch deletions. No tags under amended D8.
   - Overlaps: `AGENTS.md` and `docs/agents/project-standards.md` with any
     ticket editing them in the same wave.
   - Enables: the `v2.0.0` cut after the last active ticket merges.
4. `tickets/145-guard-the-bar.md`
   - Status: Completed, merged and archived on 2026-12-18.
   - Blocked by: `tickets/128-proof-that-can-fail-and-lessons-that-stick.md`,
     `tickets/140-a-hold-on-pushes-past-the-hard-limits.md`
   - Overlaps: the shared core, contract and scenarios with Pstack Ticket 131
     if `deslop` changes the core.
   - Enables: Tickets 146 and 148.
5. `tickets/146-add-quality-gates.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/145-guard-the-bar.md`, `tickets/150-script-foundation.md`
   - Overlaps: the registry and catalogs with Pstack Wave 26.
   - Enables: Ticket 149.
6. `tickets/148-review-hygiene-and-stale-docs.md`
   - Status: Completed, merged and archived on 2026-12-21.
   - Blocked by: `tickets/130-delegation-retrieval-and-blind-evaluation.md`,
     `tickets/145-guard-the-bar.md`, `tickets/150-script-foundation.md`
   - Overlaps: none once those merge.
   - Enables: final delivery.
7. `tickets/149-trigger-collision-check.md`
   - Status: Completed, merged on 2026-12-21 and archived on 2026-12-22.
   - Blocked by: `tickets/133-add-measurement-vetting.md`,
     `tickets/134-add-change-impact-review.md`,
     `tickets/135-add-adversarial-review.md`,
     `tickets/136-bakeoffs-and-decision-logs.md`,
     `tickets/143-add-release-versioning.md`, `tickets/146-add-quality-gates.md`,
     `tickets/147-add-idea-refine.md`
   - Overlaps: `stack/fixtures/routing/` with any ticket adding routing
     fixtures in the same wave.
   - Enables: final delivery.

## Waves

- Wave 24: 143, beside Pstack 131, tiered 139 and 140, and deterministic-skills
  151 to 153.
- Wave 25: 144, 145 and 147, beside Pstack 132 and tiered 141 and 142.
- Wave 26: 146 and 148, beside Pstack 133 to 136 and deterministic-skills 154
  to 158.
- Wave 27: 149, beside Pstack 137.

## Merge Notes

- Tickets adding a skill (143, 146, 147, and Pstack 131, 133, 134, 135)
  merge one at a time, keeping each skill's registry entry, fixtures and
  catalog lines.
- Tickets 143 and 145 change enforced rules: regenerate the adapter's text
  fixture after merging and run the skill-usage mod's tests.
- After each merge, sync the installed copies of the changed skills and stack
  files.
- Under amended D8 (2026-12-17), no ticket adds a changelog line before
  `v2.0.0`. After the last active ticket merges (Waves 25 to 27, everything
  except the held 084 and 085), cut `v2.0.0` at that merge with
  `release-versioning`, and in the same change add the user-facing paths
  line, listing `skills/`, `stack/` and `adapters/`, to the `Releases`
  section of `docs/agents/project-standards.md`. Every later change follows
  the changelog rule in `AGENTS.md`.

## Ready Frontier

- None. Every ticket here is completed and archived.

## Coverage

- AC1 (`release-versioning`) → 143
- AC2 (`quality-gates`) → 146
- AC3 (`idea-refine`) → 147
- AC4 (R4 upgrades, name note, MIT notice) → 145, 148, 147, and Pstack 131,
  132, 133, 134, 135 and 137
- AC5 (bar-guard fixtures and scenarios) → 145
- AC6 (trigger-collision check and ledger) → 149
- AC7 (GOATED's changelog, audit, standards entry, rule and tags) → 144
- AC8 (an enforcement decision per ticket) → every ticket
- AC9 (skill evaluation) → 143, 146 and 147
- AC10 (no host-specific requirements or private context) → 143, 146 and 147
- AC11 (repo checks) → every ticket
- Added by the deterministic-skills spec
  (`docs/specs/2026-11-30-deterministic-skills.md`, R5, AC6): scripts and
  golden cases in Tickets 143, 146 and 148, deterministic scoring in 149, and
  a `kind` for 147. See [its order](deterministic-skills-order.md).
